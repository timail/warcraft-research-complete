<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <strong>Français</strong> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — Plugin pour T3 Code & Antigravity

Plugin natif **Google Antigravity** pour **T3 Code**, **Antigravity CLI** et **Antigravity App** qui joue les répliques cultes de **Warcraft III** (*« Travail terminé ! »*) en **10 langues** dès qu'un agent termine sa tâche.

> **Babylon Mode:** 10 langues (37 clips) + mode Babylone (`./scripts/configure.sh babylon`)

## Points forts

- **Aucun démon en arrière-plan** — utilise le hook natif `Stop` d'Antigravity (~45 ms, lecture audio détachée).
- **Sûr pour T3 Code** — s'installe dans `<profile>/config/plugins/` sans casser la génération de titres de fils T3 Code, et ignore les sous-agents (`rootConversationId`).
- **10 langues disponibles** — `fr` (*« Travail terminé. »* — Paysan & Péon Orc), `en`, `ru`, `de`, `cs`, `pt-br`, `es`, `pl`, `ko`.

## Installation rapide (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang fr --mute-t3
```

## Configuration & test

```bash
./scripts/configure.sh list
./scripts/configure.sh lang fr
./scripts/configure.sh faction orc         # human | orc | random
./scripts/configure.sh volume 0.6
./scripts/configure.sh test fr human
```

## Désinstallation

```bash
./scripts/install-t3.sh --uninstall
```
