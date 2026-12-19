<p align="center">
  <a href="../README.md">English</a> ·
  <strong>Русский</strong> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — плагин для T3 Code и Antigravity

Нативный плагин для **Google Antigravity** (работает в **T3 Code**, **Antigravity CLI** и **Antigravity App**), который проигрывает культовые фразы завершения из **Warcraft III** (*«Исследование завершено»*, *«Дело сделано!»*, *«Постройка завершена»*) на **9 языках**, когда агент заканчивает ответ.

## Зачем этот плагин

- В **T3 Code** стандартный звук уведомления зашит в подписанный бандл `app.asar` и пока не меняется через настройки (см. [`pingdotgg/t3code#376`](https://github.com/pingdotgg/t3code/issues/376)).
- Старый адаптер `peon-ping` для Antigravity требует фонового демона (`fswatch` / Python `watchdog` + таймер тишины) и следит за папкой старой Antigravity IDE, а не за изолированным ACP-профилем T3 Code.
- Этот плагин использует **нативный `Stop`-хук Antigravity**:
  - **Никаких фоновых демонов и поллинга** — срабатывает мгновенно и запускает звук в отдельном процессе (~45 мс, не тормозит интерфейс).
  - **Безопасен для T3 Code** — ставится в `<profile>/config/plugins/` (не трогает `config/hooks.json`, поэтому автогенерация названий тредов и коммитов продолжает работать) и сам пропускает служебные вызовы `t3-antigravity-text-*`.
  - **Без спама от сабагентов** — проверяет `rootConversationId`, не срабатывает при отмене (`USER_CANCELED`) и защищён cooldown-таймером от наложения звука.
  - **Чистый репозиторий (MIT)** — аудиофайлы Blizzard не лежат в Git; скрипт `fetch-sounds.sh` скачивает нужный язык локально с проверкой SHA-256.

## Доступные русские голоса (и ещё 8 языков)

В русском пакете (`ru`) доступны 7 голосов:
- `human` — Рыцарь Альянса (*«Исследование завершено.»*)
- `orc` — Бугай Орды (*«Исследование завершено.»*)
- `undead` — Некромант Нежити (*«Исследование завершено.»*, lossless WAV)
- `nightelf` — Часовая Ночных эльфов (*«Исследование завершено.»*)
- `naga` — Наги (*«Исследование завершено.»*)
- `peon` — Орк-батрак (*«Дело сделано!»*)
- `acolyte` — Послушник Нежити (*«Постройка завершена.»*)
- `random` — случайный голос при каждом завершении

Также поддерживаются языки: `en`, `de`, `fr`, `cs`, `pt-br`, `es`, `pl`, `ko` и `random`.

## Быстрая установка в T3 Code

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Скачает русскую озвучку, поставит плагин в профиль T3 Code и выключит стандартный звук T3:
./scripts/install-t3.sh --lang ru --mute-t3
```

Сразу с выбором фракции или со всеми 9 языками:

```bash
./scripts/install-t3.sh --lang ru --faction undead --mute-t3
./scripts/install-t3.sh --lang all --mute-t3
```

Открой новый тред в T3 Code — готово!

## Настройка и проверка

Конфиг хранится в `~/.config/warcraft-research-complete/config.json`. Управлять можно из терминала или прямо из чата через скилл `/warcraft-sound`:

```bash
./scripts/configure.sh list                 # список всех 9 языков и голосов
./scripts/configure.sh lang ru              # переключить язык (автоматически докачает пакет)
./scripts/configure.sh faction undead       # сменить голос / фракцию
./scripts/configure.sh volume 0.5           # громкость (0.0 – 1.0)
./scripts/configure.sh test                 # проверить текущий звук
./scripts/configure.sh test ru nightelf     # послушать конкретный язык и голос
./scripts/configure.sh disable              # временно выключить звук
./scripts/configure.sh enable               # включить обратно
```

## Удаление

```bash
./scripts/install-t3.sh --uninstall
```
