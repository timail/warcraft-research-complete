#!/usr/bin/env bash
# Downloads and SHA-256 verifies Warcraft III completion voice lines from scripts/catalog.json.
# Usage:
#   fetch-sounds.sh                   # fetch default language (en)
#   fetch-sounds.sh ru                # fetch Russian pack (8 voices)
#   fetch-sounds.sh en zh-cn de fr    # fetch multiple languages
#   fetch-sounds.sh --all             # fetch all 10 languages (37 verified clips — great for Babylon mode!)
#   fetch-sounds.sh --dest <dir> ru   # custom destination directory
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CATALOG="$SCRIPT_DIR/catalog.json"
DEST_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/warcraft-research-complete/sounds"
TARGETS=()

while [ $# -gt 0 ]; do
  case "$1" in
    --all|all|babylon|babel|вавилон) TARGETS+=("all"); shift ;;
    --dest) DEST_DIR="${2:?Missing destination directory}"; shift 2 ;;
    -h|--help)
      echo "Usage: fetch-sounds.sh [--dest <dir>] [all | babylon | <lang> ...]"
      echo "Languages: en, ru, zh-cn, de, fr, cs, ko, es, pt-br, pl"
      exit 0
      ;;
    *) TARGETS+=("$1"); shift ;;
  esac
done

if [ "${#TARGETS[@]}" -eq 0 ]; then
  TARGETS=("en")
fi

mkdir -p "$DEST_DIR"

python3 - "$CATALOG" "$DEST_DIR" "${TARGETS[@]}" <<'PY'
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

catalog_path = Path(sys.argv[1])
dest_root = Path(sys.argv[2])
raw_targets = sys.argv[3:]

catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
languages = catalog["languages"]
aliases = catalog.get("aliases", {})

selected: list[str] = []
for t in raw_targets:
    key = t.strip().lower().replace("_", "-")
    if key in ("all", "babylon", "babel", "вавилон"):
        selected = list(languages.keys())
        break
    resolved = key if key in languages else aliases.get(key)
    if not resolved or resolved not in languages:
        print(f"Unknown language '{t}'. Supported: {', '.join(languages.keys())}, all", file=sys.stderr)
        sys.exit(1)
    if resolved not in selected:
        selected.append(resolved)

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

print(f"Sound cache directory: {dest_root}")
total = 0
for lcode in selected:
    lmeta = languages[lcode]
    lang_dir = dest_root / lcode
    lang_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n[{lcode}] {lmeta['name']} ({lmeta['nativeName']}):")
    for vkey, vmeta in lmeta["voices"].items():
        out = lang_dir / vmeta["file"]
        expected = vmeta["sha256"]
        if out.is_file() and sha256_file(out) == expected:
            print(f"  [ok] {vmeta['file']:14} ({vmeta['label']} — \"{vmeta['quote']}\")")
            total += 1
            continue
        tmp = out.with_suffix(out.suffix + ".tmp")
        print(f"  [dl] {vmeta['file']:14} ({vmeta['label']} — \"{vmeta['quote']}\")...")
        req = urllib.request.Request(vmeta["url"], headers={"User-Agent": "warcraft-research-complete/1.2"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            tmp.write_bytes(resp.read())
        actual = sha256_file(tmp)
        if actual != expected:
            tmp.unlink(missing_ok=True)
            print(f"  [err] SHA-256 mismatch for {lcode}/{vmeta['file']} (got {actual})", file=sys.stderr)
            sys.exit(1)
        tmp.replace(out)
        total += 1

print(f"\nDone! Verified {total} audio file(s) across {len(selected)} language(s).")
PY
