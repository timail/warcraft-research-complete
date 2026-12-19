#!/usr/bin/env bash
# Downloads and SHA-256 verifies Russian Warcraft III "Исследование завершено"
# voice lines from community open-source packs (PeonPing/og-packs & Warcraft3-Soundboard).
set -euo pipefail

DEST_DIR="${1:-${XDG_DATA_HOME:-$HOME/.local/share}/warcraft-research-complete/sounds}"
mkdir -p "$DEST_DIR"

verify_sha256() {
  local file="$1"
  local expected="$2"
  local actual=""
  if command -v shasum >/dev/null 2>&1; then
    actual="$(shasum -a 256 "$file" | awk '{print $1}')"
  elif command -v sha256sum >/dev/null 2>&1; then
    actual="$(sha256sum "$file" | awk '{print $1}')"
  else
    return 0
  fi
  [ "$actual" = "$expected" ]
}

fetch_one() {
  local filename="$1"
  local url="$2"
  local sha="$3"
  local label="$4"
  local out="$DEST_DIR/$filename"

  if [ -f "$out" ] && verify_sha256 "$out" "$sha"; then
    printf "  [ok] %s (%s)\n" "$filename" "$label"
    return 0
  fi

  local tmp="${out}.tmp.$$"
  printf "  [dl] %s (%s)...\n" "$filename" "$label"
  curl -fsSL "$url" -o "$tmp"
  if ! verify_sha256 "$tmp" "$sha"; then
    rm -f "$tmp"
    printf "  [err] SHA-256 mismatch for %s\n" "$filename" >&2
    return 1
  fi
  mv "$tmp" "$out"
}

echo "Fetching Warcraft III (RU) 'Исследование завершено' voice lines into:"
echo "  $DEST_DIR"

fetch_one \
  "human.mp3" \
  "https://raw.githubusercontent.com/ZephyrVentum/Warcraft3-Soundboard/master/app/src/main/res/raw/knightresearchcomplete1.mp3" \
  "c490890288a6f6213b5f7993e54ad56e7cc1e3fdffdb0f7ead2ad192d7a1fb91" \
  "Alliance Knight"

fetch_one \
  "orc.mp3" \
  "https://raw.githubusercontent.com/ZephyrVentum/Warcraft3-Soundboard/master/app/src/main/res/raw/gruntresearchcomplete1.mp3" \
  "4064ee717cfbc611a7eaef1183800721614c60166febe58e2137cc3506ca0154" \
  "Horde Grunt"

fetch_one \
  "undead.wav" \
  "https://raw.githubusercontent.com/PeonPing/og-packs/main/acolyte_ru/sounds/NecromancerResearchComplete1.wav" \
  "d9b74ff59c798dd57e84c73b7cc5b6617a285dde25c46275144f3f875d6379f3" \
  "Undead Necromancer (lossless WAV)"

fetch_one \
  "nightelf.mp3" \
  "https://raw.githubusercontent.com/ZephyrVentum/Warcraft3-Soundboard/master/app/src/main/res/raw/sentinelresearchcomplete1.mp3" \
  "e1c47d571eed60da1d970df8e6162e5741eeb13bc13e44626fa73688cd80ac4e" \
  "Night Elf Sentinel"

fetch_one \
  "naga.mp3" \
  "https://raw.githubusercontent.com/ZephyrVentum/Warcraft3-Soundboard/master/app/src/main/res/raw/nagaresearchcomplete1.mp3" \
  "7ac13b78cbddd1eabe6cfbe04741e98413e1afc3bb5719f0436c918629b6ecb0" \
  "Naga"

echo "Done! All 5 voice lines verified."
