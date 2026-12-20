# Security Policy

## Supply-Chain Protections

- No audio binaries are committed to this repository; every downloaded file in `scripts/catalog.json` is pinned to an immutable 40-character Git commit SHA and verified against its exact SHA-256 hash before replacing any cached file.
- Downloads enforce a strict 5 MiB size cap and use atomic temp-file writes.
- Runtime hook state is stored in a user-private (`0700`) state directory under `~/.local/state/warcraft-research-complete` rather than world-writable `/tmp`.

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories or by opening an issue without disclosing exploit details publicly.
