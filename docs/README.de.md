<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <strong>Deutsch</strong> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — Plugin für T3 Code & Antigravity

Natives **Google Antigravity**-Plugin für **T3 Code**, **Antigravity CLI** und **Antigravity App**, das klassische **Warcraft III**-Sprachausgaben (*„Forschung abgeschlossen.“* / *„Die Beschwörung ist abgeschlossen.“*) in **10 Sprachen** abspielt, sobald ein Agent einen Durchlauf beendet.

> **Babylon Mode:** 10 Sprachen (37 Clips) + Babylon-Modus (`./scripts/configure.sh babylon`)

## Vorteile

- **Kein Hintergrund-Daemon** — nutzt den nativen `Stop`-Lifecycle-Hook von Antigravity (~45 ms, nicht-blockierend).
- **Kompatibel mit T3 Code** — installiert sich unter `<profile>/config/plugins/`, lässt T3 Codes integrierte Textgenerierung (Thread-Titel usw.) intakt und filtert Subagents (`rootConversationId`) sowie interne Hilfsaufrufe heraus.
- **10 Sprachen integriert** — `de` (*„Forschung abgeschlossen.“*, *„Die Beschwörung ist abgeschlossen.“*), `en`, `ru`, `fr`, `cs`, `pt-br`, `es`, `pl`, `ko`.

## Schnellinstallation (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang de --mute-t3
```

## Konfiguration & Test

```bash
./scripts/configure.sh list
./scripts/configure.sh lang de
./scripts/configure.sh faction undead      # undead | acolyte | random
./scripts/configure.sh volume 0.6
./scripts/configure.sh test de undead
```

## Deinstallation

```bash
./scripts/install-t3.sh --uninstall
```
