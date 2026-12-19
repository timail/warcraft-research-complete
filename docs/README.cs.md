<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <strong>Čeština</strong> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — plugin pro T3 Code a Antigravity

Nativní plugin pro **Google Antigravity** (**T3 Code**, **Antigravity CLI**, **Antigravity App**), který po dokončení odpovědi agenta přehraje legendární hlášky z **Warcraft III** (*„Jsem hotov!“*) v **9 jazycích**.

> **Babylon Mode:** 10 jazyků (37 klipů) + režim Babylon (`./scripts/configure.sh babylon`)

## Výhody

- **Žádný démon na pozadí** — využívá nativní `Stop` hook Antigravity (~45 ms, neblokuje smyčku agenta).
- **Bezpečný pro T3 Code** — instaluje se do `<profile>/config/plugins/`, nenarušuje generování názvů vláken a ignoruje subagenty (`rootConversationId`).
- **10 jazyků** — `cs` (*„Jsem hotov!“*), `en`, `ru`, `de`, `fr`, `pt-br`, `es`, `pl`, `ko`.

## Rychlá instalace (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang cs --mute-t3
```

## Nastavení a test

```bash
./scripts/configure.sh list
./scripts/configure.sh lang cs
./scripts/configure.sh volume 0.6
./scripts/configure.sh test cs human
```

## Odinstalace

```bash
./scripts/install-t3.sh --uninstall
```
