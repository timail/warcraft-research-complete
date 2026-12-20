# Contributing to Warcraft Research Complete

Contributions — especially **authentic Warcraft III completion voice lines** in missing languages — are warmly welcomed!

## Submitting a New Authentic Language or Voice

We keep a strict authenticity rule: **only genuine Blizzard Warcraft III / Reforged localized voice clips** (no AI TTS, no non-Warcraft games, no English fallbacks pretending to be another language).

1. **Audio format:** `.wav` or `.mp3` (native `afplay` / Linux / Web Audio compatible; avoid `.ogg`).
2. **Immutable URL:** Pin GitHub raw URLs to a full **40-character commit SHA** (never mutable `/main/` or `/master/`).
3. **SHA-256 checksum:** Compute via `shasum -a 256 <file>` and add to [`scripts/catalog.json`](scripts/catalog.json).
4. **Honest event tagging:**
   - `"event": "complete"` + `"tier": "research"` for *"Research complete"* announcers.
   - `"event": "complete"` + `"tier": "work"` for *"Job's done!"* / *"Work complete."* / *"Building complete."* workers.
   - `"event": "ready"` + `"tier": "ready"` for unit-spawn / order-ack lines (excluded from default Babylon completions).
5. **Never commit Blizzard audio binaries** to this repository — only metadata, URLs, and SHA-256 hashes go into `scripts/catalog.json`.

## Running Checks Locally

```bash
python3 -m unittest discover -s tests -v
shellcheck scripts/*.sh
agy plugin validate --strict .
```
