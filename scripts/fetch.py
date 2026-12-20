#!/usr/bin/env python3
"""Resilient, SHA-256 verified downloader for Warcraft III voice lines."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
CATALOG_PATH = SCRIPT_DIR / "catalog.json"
MAX_AUDIO_BYTES = 5 * 1024 * 1024  # 5 MiB safety cap
USER_AGENT = "warcraft-research-complete/1.3"
BABYLON_TOKENS = {"babylon", "babel", "random", "вавилон"}


def default_sounds_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "warcraft-research-complete" / "sounds"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def download_to_file(url: str, dest: Path, timeout: int = 20) -> None:
    curl = shutil.which("curl")
    if curl:
        res = subprocess.run(
            [
                curl,
                "-fsSL",
                "--max-time",
                str(timeout),
                "--max-filesize",
                str(MAX_AUDIO_BYTES),
                "-A",
                USER_AGENT,
                "-o",
                str(dest),
                url,
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        if res.returncode == 0 and dest.is_file() and dest.stat().st_size > 0:
            return
        raise RuntimeError(f"curl failed (rc={res.returncode}): {res.stderr.strip()}")

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    total = 0
    with urllib.request.urlopen(req, timeout=timeout) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_AUDIO_BYTES:
                raise RuntimeError(f"Audio file exceeded {MAX_AUDIO_BYTES} bytes cap")
            out.write(chunk)


def fetch_clip(
    lcode: str,
    vkey: str,
    vmeta: dict[str, Any],
    dest_root: Path,
    retries: int = 3,
) -> tuple[str, str, str, str]:
    """Returns (status, lcode, file, message) where status in {'ok','dl','err'}."""
    lang_dir = dest_root / lcode
    lang_dir.mkdir(parents=True, exist_ok=True)
    out = lang_dir / vmeta["file"]
    expected = vmeta["sha256"]
    label = f'{vmeta["label"]} — "{vmeta["quote"]}"'

    if out.is_file() and sha256_file(out) == expected:
        return ("ok", lcode, vmeta["file"], label)

    last_err = ""
    for attempt in range(1, retries + 1):
        fd, tmp_name = tempfile.mkstemp(prefix=f".{vmeta['file']}.", suffix=".tmp", dir=str(lang_dir))
        os.close(fd)
        tmp = Path(tmp_name)
        try:
            download_to_file(vmeta["url"], tmp)
            actual = sha256_file(tmp)
            if actual != expected:
                raise RuntimeError(f"SHA-256 mismatch (got {actual[:12]}, expected {expected[:12]})")
            os.replace(tmp, out)
            return ("dl", lcode, vmeta["file"], label)
        except Exception as exc:
            last_err = str(exc)
            tmp.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(0.4 * attempt)
        finally:
            tmp.unlink(missing_ok=True)

    return ("err", lcode, vmeta["file"], last_err)


def resolve_targets(
    raw_targets: list[str],
    catalog: dict[str, Any],
    include_ready: bool,
) -> tuple[list[str], bool]:
    """Returns (language_codes, include_ready_clips)."""
    languages = catalog["languages"]
    aliases = catalog.get("aliases", {})

    if not raw_targets:
        raw_targets = ["babylon"]

    # Check if user explicitly asked for 'all'
    lowered = [t.strip().lower().replace("_", "-") for t in raw_targets if t.strip()]
    if "all" in lowered:
        return list(languages.keys()), True

    if any(t in BABYLON_TOKENS for t in lowered):
        # Babylon fetches all languages with authentic completion clips (or all if --include-ready)
        if include_ready:
            return list(languages.keys()), True
        complete_langs = [
            lcode
            for lcode, lmeta in languages.items()
            if any(v.get("event", "complete") == "complete" for v in lmeta["voices"].values())
        ]
        return complete_langs, False

    selected: list[str] = []
    for raw in lowered:
        resolved = raw if raw in languages else aliases.get(raw)
        if not resolved or resolved not in languages:
            prefix = raw.split("-", 1)[0]
            resolved = prefix if prefix in languages else aliases.get(prefix)
        if not resolved or resolved not in languages:
            valid = ", ".join(languages.keys())
            raise SystemExit(f"Unknown language '{raw}'. Supported: babylon, all, {valid}")
        if resolved not in selected:
            selected.append(resolved)

    # If user explicitly asked for a language that only has 'ready' clips (e.g. ko/es/pl), include them
    return selected, True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fetch.py",
        description="Download & SHA-256 verify Warcraft III voice lines from catalog.json.",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=default_sounds_dir(),
        help="Destination directory for cached sounds",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Fetch all 10 languages including bonus unit-ready clips",
    )
    parser.add_argument(
        "--include-ready",
        action="store_true",
        help="Also fetch unit-ready / order-ack clips alongside completion clips",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if ANY single clip fails to download or verify",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress per-file progress output",
    )
    parser.add_argument(
        "targets",
        nargs="*",
        help="Language codes (en, ru, zh-cn, de, fr, cs, pt-br, ko, es, pl), 'babylon', or 'all'",
    )
    args = parser.parse_args(argv)

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    raw_targets = ["all"] if args.all else list(args.targets)
    selected_langs, allow_ready = resolve_targets(raw_targets, catalog, args.include_ready)

    dest_root: Path = args.dest.expanduser()
    dest_root.mkdir(parents=True, exist_ok=True)

    jobs: list[tuple[str, str, dict[str, Any]]] = []
    for lcode in selected_langs:
        lmeta = catalog["languages"][lcode]
        has_complete = any(v.get("event", "complete") == "complete" for v in lmeta["voices"].values())
        for vkey, vmeta in lmeta["voices"].items():
            if not allow_ready and has_complete and vmeta.get("event", "complete") != "complete":
                continue
            jobs.append((lcode, vkey, vmeta))

    if not args.quiet:
        print(f"Sound cache: {dest_root}")

    results: list[tuple[str, str, str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(fetch_clip, lc, vk, vm, dest_root) for lc, vk, vm in jobs]
        for fut in futs:
            results.append(fut.result())

    ok_count = 0
    err_count = 0
    by_lang: dict[str, list[tuple[str, str, str]]] = {}
    for status, lcode, fname, msg in results:
        by_lang.setdefault(lcode, []).append((status, fname, msg))
        if status in ("ok", "dl"):
            ok_count += 1
        else:
            err_count += 1

    if not args.quiet:
        for lcode in selected_langs:
            if lcode not in by_lang:
                continue
            lmeta = catalog["languages"][lcode]
            print(f"\n[{lcode}] {lmeta['name']} ({lmeta['nativeName']}):")
            for status, fname, msg in by_lang[lcode]:
                tag = "[ok]" if status == "ok" else ("[dl]" if status == "dl" else "[warn]")
                print(f"  {tag:6} {fname:14} ({msg})")

        print(f"\nDone: {ok_count}/{len(jobs)} verified across {len(selected_langs)} language(s).")
        if err_count:
            print(f"Warning: {err_count} clip(s) could not be downloaded (partial cache still usable).", file=sys.stderr)

    if ok_count == 0 or (args.strict and err_count > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
