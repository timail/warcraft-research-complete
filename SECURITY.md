# Security Policy

## Privacy & Hook Payload Handling

- **Zero prompt or transcript capture:** Hook scripts (`scripts/play-sound.py`, `scripts/wrc_adapters.py`, `adapters/opencode/warcraft-research-complete.js`) **never** read, log, persist, or transmit user prompts, `last_assistant_message`, `transcript_path`, source code, or raw session titles.
- **Minimal in-memory lifecycle checks only:** On hook stdin (strictly capped at 2 MiB with a 0.5 s non-blocking read timeout), only lifecycle control keys (`cwd`, `workspacePaths`, `terminationReason`, `fullyIdle`, `conversationId`, `rootConversationId`, `stop_hook_active`, `hook_event_name`, `agent_id`, `turn_id`) are checked in memory and immediately discarded. The OpenCode adapter stores only boolean flags (`hasParent`, `titleChecked`, `isT3Title`, `hasNonEmptyTitle`, `deleted`) in RAM, never raw session titles.
- **Zero telemetry, zero background daemons:** No analytics, no crash reporters, no `fswatch`/`watchdog` processes, and no reading of T3 Code's `statev2.sqlite`.
- **Air-gapped / corporate proxy support:** Installing with `--offline` or `--skip-fetch` writes `"autoFetch": false` to `config.json` so hooks never initiate outbound network requests on completion. On macOS, `scripts/fetch.py` prefers system `/usr/bin/curl` so MDM / Keychain corporate root CAs work automatically.

## Supply-Chain Protections

- **Immutable commit-pinned audio + SHA-256 verification:** No audio binaries are committed to this repository. Every clip URL in `scripts/catalog.json` is pinned to an immutable 40-character Git commit SHA and verified against its exact SHA-256 digest before atomically replacing any cached file.
- **Browser Soundboard CSP & Fetch SRI:** The GitHub Pages Soundboard enforces a strict `<meta http-equiv="Content-Security-Policy">` restricting network requests to `'self'` and `https://raw.githubusercontent.com`, uses DOM-only rendering (zero `innerHTML`), and verifies every streamed audio clip in-browser via Fetch Subresource Integrity (`integrity: "sha256-..."`).
- **Hardened downloads & runtime state:** `scripts/fetch.py` enforces HTTPS-only transfers (`--proto =https --proto-redir =https`), strict `urlsplit` validation, a 5 MiB size cap, `--` option termination, and atomic temp-file writes. Runtime hook state lives in a user-private (`0700`) directory under `~/.local/state/warcraft-research-complete` rather than world-writable `/tmp`.
- **Hardened Python & config handling:** Installer Python resolution skips world-writable and untrusted PATH directories. One-time config backups use `O_CREAT | O_EXCL | O_NOFOLLOW` with preserved file permissions; dotfile symlinks (GNU Stow / chezmoi) are preserved and corrupt JSON is never overwritten.
- **Pinned CI workflows:** All GitHub Actions workflows pin third-party actions to full 40-character commit SHAs with `persist-credentials: false` and least-privilege permissions.

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories or by opening an issue without disclosing exploit details publicly.
