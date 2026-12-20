#!/usr/bin/env python3
"""Parallel, SHA-256 verified, partial-failure-resilient Warcraft III audio fetcher."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
CATALOG_PATH = SCRIPT_DIR / "catalog.json"
PLUGIN_NAME = "warcraft-research-complete"
MAX_BYTES = 5 * 1024 * 1024  # 5 MiB safety cap per clip
USER_AGENT = "warcraft-research-complete/2.2.0"


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_download_url(url: str) -> str:
    """Strictly validate download URL via urlsplit; allow HTTPS or loopback HTTP for local tests only."""
    if not url or any(ord(c) < 33 or ord(c) == 127 for c in url):
        raise RuntimeError(f"refusing unsafe URL: {url!r}")
    parsed = urllib.parse.urlsplit(url)
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise RuntimeError(f"refusing unsafe URL: {url}")
    host = parsed.hostname.lower()
    if parsed.scheme == "https":
        return "https"
    if parsed.scheme == "http" and host in ("127.0.0.1", "localhost", "::1"):
        return "http"
    raise RuntimeError(f"refusing non-HTTPS URL: {url}")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, initial_scheme: str) -> None:
        super().__init__()
        self._initial_scheme = initial_scheme

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target_scheme = validate_download_url(newurl)
        if self._initial_scheme == "https" and target_scheme != "https":
            raise RuntimeError(f"refusing HTTPS-to-HTTP redirect: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _resolve_curl() -> str | None:
    # Prefer macOS system /usr/bin/curl so enterprise MDM / Keychain root CAs are honored automatically.
    if platform.system() == "Darwin" and os.access("/usr/bin/curl", os.X_OK):
        return "/usr/bin/curl"
    return shutil.which("curl")


def download_bytes(url: str, dest_tmp: Path, *, timeout: int = 20) -> None:
    scheme = validate_download_url(url)

    curl = _resolve_curl()
    if curl:
        cmd = [
            curl,
            "-fsSL",
            "--connect-timeout",
            "10",
            "--max-time",
            str(timeout),
            "--max-filesize",
            str(MAX_BYTES),
            "-A",
            USER_AGENT,
            "-o",
            str(dest_tmp),
        ]
        if scheme == "https":
            cmd.extend(["--proto", "=https", "--proto-redir", "=https"])
        cmd.extend(["--", url])
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout + 10)
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or f"curl exited {res.returncode}")
        if dest_tmp.stat().st_size > MAX_BYTES:
            raise RuntimeError(f"clip exceeds {MAX_BYTES} bytes cap")
        return

    opener = urllib.request.build_opener(_SafeRedirectHandler(scheme))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with opener.open(req, timeout=timeout) as resp:
        total = 0
        with dest_tmp.open("wb") as out:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise RuntimeError(f"clip exceeds {MAX_BYTES} bytes cap")
                out.write(chunk)


def fetch_clip(
    lcode: str,
    vkey: str,
    vmeta: dict[str, Any],
    sounds_dir: Path,
    *,
    retries: int = 3,
) -> tuple[str, str, str, str]:
    """Returns (status, lcode, vkey, detail) where status in {'ok', 'dl', 'err'}."""
    fname = str(vmeta.get("file") or "")
    if not fname or "/" in fname or "\\" in fname or fname in (".", ".."):
        return "err", lcode, vkey, f"unsafe filename: {fname!r}"

    ldir = sounds_dir / lcode
    dest = ldir / fname
    expected = str(vmeta["sha256"]).lower()
    urls: list[str] = [str(vmeta["url"]).strip()]
    raw_fallbacks = vmeta.get("fallbackUrls")
    if isinstance(raw_fallbacks, list):
        for fb in raw_fallbacks:
            if isinstance(fb, str) and fb.strip() and fb.strip() not in urls:
                urls.append(fb.strip())

    try:
        ldir.mkdir(parents=True, exist_ok=True)
        if dest.is_file() and sha256_file(dest) == expected:
            return "ok", lcode, vkey, vmeta["quote"]
    except OSError as exc:
        return "err", lcode, vkey, f"fs error: {exc}"

    last_err = "unknown error"
    for attempt in range(1, retries + 1):
        for candidate_url in urls:
            tmp_path: Path | None = None
            try:
                fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=str(ldir))
                os.close(fd)
                tmp_path = Path(tmp_name)
                download_bytes(candidate_url, tmp_path)
                actual = sha256_file(tmp_path)
                if actual != expected:
                    raise RuntimeError(f"SHA-256 mismatch (expected {expected[:12]}..., got {actual[:12]}...)")
                try:
                    os.chmod(tmp_path, 0o644)
                except OSError:
                    pass
                os.replace(tmp_path, dest)
                return "dl", lcode, vkey, vmeta["quote"]
            except Exception as exc:
                last_err = str(exc)
                if tmp_path is not None:
                    try:
                        tmp_path.unlink(missing_ok=True)
                    except OSError:
                        pass
        if attempt < retries:
            time.sleep(0.4 * attempt)

    return "err", lcode, vkey, last_err


def resolve_targets(
    raw_args: list[str],
    catalog: dict[str, Any],
    *,
    include_ready: bool,
) -> list[tuple[str, str, dict[str, Any]]]:
    languages = catalog["languages"]
    aliases = catalog.get("aliases", {})

    def norm(tok: str) -> str:
        t = tok.strip().lower().replace("_", "-")
        if t in ("babylon", "babel", "random", "вавилон", "--babylon"):
            return "babylon"
        if t in ("all", "--all"):
            return "all"
        if t in languages:
            return t
        if t in aliases and aliases[t] in languages:
            return aliases[t]
        prefix = t.split("-", 1)[0]
        if prefix in languages:
            return prefix
        if prefix in aliases and aliases[prefix] in languages:
            return aliases[prefix]
        raise SystemExit(f"Unsupported language '{tok}'. Available: babylon, all, {', '.join(languages.keys())}")

    tokens: list[str] = []
    for a in raw_args:
        for part in a.split(","):
            if part.strip():
                tokens.append(norm(part))
    if not tokens:
        tokens = ["babylon"]

    selected: list[tuple[str, str, dict[str, Any]]] = []
    seen: set[tuple[str, str]] = set()

    def add_lang(lcode: str, allow_ready: bool) -> None:
        lmeta = languages[lcode]
        for vkey, vmeta in lmeta["voices"].items():
            if not allow_ready and vmeta.get("event", "complete") != "complete":
                continue
            key = (lcode, vkey)
            if key not in seen:
                seen.add(key)
                selected.append((lcode, vkey, vmeta))

    for tok in tokens:
        if tok == "all":
            for lc in languages:
                add_lang(lc, allow_ready=True)
        elif tok == "babylon":
            for lc in languages:
                add_lang(lc, allow_ready=include_ready)
        else:
            add_lang(tok, allow_ready=True)

    return selected


def default_sounds_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")).expanduser()
    return base / PLUGIN_NAME / "sounds"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    quiet = False
    strict = False
    include_ready = False
    dest_dir = default_sounds_dir()
    pos: list[str] = []

    i = 0
    end_of_opts = False
    while i < len(args):
        a = args[i]
        if end_of_opts:
            pos.append(a)
        elif a == "--":
            end_of_opts = True
        elif a in ("-q", "--quiet"):
            quiet = True
        elif a == "--strict":
            strict = True
        elif a == "--include-ready":
            include_ready = True
        elif a == "--all":
            pos.append("all")
        elif a == "--dest" and i + 1 < len(args):
            dest_dir = Path(args[i + 1]).expanduser()
            i += 1
        elif a in ("-h", "--help"):
            print("Usage: fetch.py [--quiet] [--strict] [--include-ready] [--dest DIR] [--] [babylon|all|lang1,lang2...]")
            return 0
        else:
            pos.append(a)
        i += 1

    catalog = load_catalog()
    clips = resolve_targets(pos, catalog, include_ready=include_ready)
    if not clips:
        if not quiet:
            print("No clips matched requested languages.", file=sys.stderr)
        return 1

    dest_dir.mkdir(parents=True, exist_ok=True)
    if not quiet:
        lang_count = len({c[0] for c in clips})
        print(f"Syncing {len(clips)} Warcraft III clips across {lang_count} language(s) -> {dest_dir}")

    ok_count = 0
    dl_count = 0
    err_items: list[tuple[str, str, str]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(fetch_clip, lc, vk, vm, dest_dir) for lc, vk, vm in clips]
        for fut in concurrent.futures.as_completed(futures):
            status, lc, vk, detail = fut.result()
            if status == "ok":
                ok_count += 1
            elif status == "dl":
                dl_count += 1
                if not quiet:
                    print(f"  [dl] {lc}/{vk}: {detail}")
            else:
                err_items.append((lc, vk, detail))
                if not quiet:
                    print(f"  [err] {lc}/{vk}: {detail}", file=sys.stderr)

    verified = ok_count + dl_count
    if not quiet:
        print(f"Done: {verified}/{len(clips)} verified ({dl_count} downloaded, {ok_count} cached, {len(err_items)} failed).")
        if err_items:
            if verified > 0:
                print(f"Warning: {len(err_items)} clip(s) could not be fetched (partial cache still usable).", file=sys.stderr)
            else:
                print("Error: 0 clips could be fetched or verified. Check network access and retry.", file=sys.stderr)

    if verified == 0:
        return 1
    if strict and err_items:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
