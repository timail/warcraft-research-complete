<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <strong>Polski</strong> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — wtyczka dla T3 Code i Antigravity

Natywna wtyczka **Google Antigravity** dla **T3 Code**, **Antigravity CLI** i **Antigravity App**, odtwarzająca kultowe kwestie z **Warcraft III** (*„Ja to zrobię!“*) w **9 językach**, gdy agent zakończy turę.

> **Babylon Mode:** 10 języków (37 klipów) + tryb Babilon (`./scripts/configure.sh babylon`)

## Zalety

- **Bez procesów w tle** — korzysta z natywnego hooka `Stop` w Antigravity (~45 ms, nie blokuje odpowiedzi).
- **Bezpieczna dla T3 Code** — instaluje się w `<profile>/config/plugins/`, nie psuje automatycznego nazywania wątków T3 Code i pomija subagentów (`rootConversationId`).
- **10 języków** — `pl`, `en`, `ru`, `de`, `fr`, `cs`, `pt-br`, `es`, `ko`.

## Szybka instalacja (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang pl --mute-t3
```

## Konfiguracja i test

```bash
./scripts/configure.sh list
./scripts/configure.sh lang pl
./scripts/configure.sh volume 0.6
./scripts/configure.sh test pl orc
```

## Odinstalowanie

```bash
./scripts/install-t3.sh --uninstall
```
