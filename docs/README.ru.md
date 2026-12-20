<p align="center">
  <img src="../assets/logo.svg" alt="Warcraft Research Complete" width="84" height="84" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  <strong>«Исследование завершено» из Warcraft III в режиме «Вавилон»</strong> — нативные zero-daemon хуки для
  <strong>T3 Code</strong>, <strong>OpenCode</strong> (open-модели), <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Antigravity</strong> и любого CLI.<br/>
  Каждый раз, когда агент заканчивает ответ, аутентичный голос из <strong>Warcraft III</strong> объявляет завершение на <strong>новом случайном языке</strong> — без повторов подряд.
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><strong>🎲 Потыкать интерактивный Babylon Soundboard прямо в браузере (2 секунды!)</strong></a>
</p>

<p align="center">
  <a href="https://github.com/timail/warcraft-research-complete/actions/workflows/ci.yml"><img src="https://github.com/timail/warcraft-research-complete/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/timail/warcraft-research-complete/actions/workflows/link-check.yml"><img src="https://github.com/timail/warcraft-research-complete/actions/workflows/link-check.yml/badge.svg" alt="Audio Links" /></a>
  <a href="https://github.com/timail/warcraft-research-complete/releases/latest"><img src="https://img.shields.io/github/v/release/timail/warcraft-research-complete?color=f5b942" alt="Latest Release" /></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="../README.md">English</a> ·
  <strong>Русский</strong> ·
  <a href="README.zh-cn.md">简体中文</a>
</p>

---

## Быстрая установка (30 секунд — «Вавилон» сразу из коробки)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Автоматически найдёт и подключит T3 Code, OpenCode, Claude Code, Codex и Antigravity,
# скачает 7 честных языков завершения (30 клипов с проверкой SHA-256)
# и поставит независимую CLI-команду `warcraft-sound` (~/.local/bin/warcraft-sound):
./scripts/install.sh

# Опционально: безопасно заглушить стандартный «дзынь» T3 (сработает, только если покрыты все включённые провайдеры T3):
./scripts/install.sh --mute-t3
```

Открой новую сессию или тред — готово! После установки управлять можно из любой папки через `warcraft-sound` (убедись, что `~/.local/bin` есть в `PATH`; склонированную папку можно удалить):

```bash
warcraft-sound test                  # Крутануть «Вавилон» прямо сейчас (игнорирует cooldown)
warcraft-sound play                  # Универсальный триггер (для Pi, Cursor, скриптов)
warcraft-sound list                  # Список всех языков, цитат и переводов
warcraft-sound sync                  # Подключить новых провайдеров позже без повторного git clone
warcraft-sound doctor                # Диагностика Python, плеера, кэша, хуков и покрытия T3
warcraft-sound volume 0.5            # Громкость (0.0 – 1.0)
warcraft-sound mute                  # Выключить звук (`warcraft-sound enable` — вернуть)
```

---

## Поддерживаемые провайдеры (0 фоновых демонов)

| Провайдер | Где работает | Нативная интеграция | Автодетект |
| :--- | :--- | :--- | :---: |
| **OpenCode** *(Ollama, DeepSeek, Qwen, GLM, OpenRouter)* | T3 Code и Standalone | Двойной v1 (`session.idle`) + v2 (`session.execution.succeeded`) плагин в `~/.config/opencode/plugins/` | Да |
| **Claude Code** | T3 Code и Standalone | Нативный `Stop`-хук в `~/.claude/settings.json` *(учитывает кастомный `homePath` / `CLAUDE_CONFIG_DIR` из T3)* | Да |
| **Codex** | T3 Code и Standalone | Нативный `Stop`-хук в `~/.codex/hooks.json` *(симлинкается в shadow-home T3, `config.toml` не трогаем)* | Да |
| **Antigravity** | T3 Code и Standalone | Нативный `Stop`-плагин (`plugin.json` + `hooks.json` + скилл `/warcraft-sound`) | Да |
| **Универсальный CLI** *(Pi, Cursor, Gemini CLI, `zsh`, скрипты)* | Везде | `warcraft-sound play` (с общим `cooldownSec` и защитой от повторов) | Всегда |

---

## Ненавязчивая опция: выбрать свои языки (или оставить один)

Хочешь «Вавилон» только из 2–3 любимых языков или классическую озвучку на одном русском? Одна команда:

```bash
# Подмножество языков для «Вавилона»:
warcraft-sound langs ru,en,zh-cn
./scripts/install.sh --langs ru,en,zh-cn

# Частный случай — только один русский (и, при желании, конкретная фракция):
warcraft-sound langs ru
warcraft-sound faction undead
./scripts/install.sh --lang ru --faction undead

# Вернуться в полный «Вавилон»:
warcraft-sound вавилон
```

---

## Честный пул завершения (7 языков, 30 проверенных клипов)

В «Вавилоне» по умолчанию звучат **только настоящие фразы завершения** из Warcraft III / Reforged (никакого TTS и никаких «Готов вкалывать!» при окончании задачи), с **равномерной выборкой по языкам**:

| Флаг | Код | Язык | Голоса завершения | Проверенные цитаты |
| :---: | :--- | :--- | :--- | :--- |
| 🇷🇺 | `ru` | Русский | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *«Исследование завершено.»* · *«Дело сделано!»* · *«Готово!»* · *«Постройка завершена.»* |
| 🇬🇧 | `en` | English | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."* |
| 🇨🇳 | `zh-cn` | 简体中文 *(Reforged WAV)* | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *「研究完成。」* · *「研究完毕。」* · *「搞定了！」* · *「建好了！」* · *「召唤完毕。」* |
| 🇩🇪 | `de` | Deutsch | `undead`, `acolyte` | *"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."* |
| 🇫🇷 | `fr` | Français | `human`, `orc` | *"Travail terminé."* · *"Travail terminé !"* |
| 🇨🇿 | `cs` | Čeština | `human` | *"Jsem hotov!"* |
| 🇧🇷 | `pt-br` | Português (BR) | `human` | *"Tarefa cumprida!"* |

> **Бонусные реплики готовности** (`ko`, `es`, `pl`, `de/orc`, `cs/orc` — 7 клипов) помечены как `"event": "ready"` и не мешают завершению по умолчанию (можно включить через `warcraft-sound include-ready on`). Если у тебя есть оригинальные WC3-рипы *«Исследование завершено»* на **испанском, польском, корейском, итальянском или традиционном китайском** — [присылай через Issue Form](https://github.com/timail/warcraft-research-complete/issues/new?template=new-voice.yml)!

## Честные ограничения и заметки

* **ОС:** фокус на **macOS и Linux** (есть fallback для WSL; нативный установщик под Windows — следующим релизом).
* **Без демонов и без чтения `statev2.sqlite`:** мы не вешаем `fswatch`/`watchdog` и не трогаем SQLite-базу T3 (`t3code#58198`), а отвязанный `afplay` сразу отпускает Core Audio (без 30-секундного бага Bluetooth из `t3code#54495`).
* **Делегированные треды T3 (`delegate_task`) в Claude / Codex:** нативные сабагенты отфильтровываются, а параллельные T3-делегаты сглаживает наш общий `cooldownSec` (`2.0с`).
* **Звук в OpenCode v2:** чтобы отключить встроенный «дзынь» OpenCode v2, добавь `"attention": { "sound": false }` (или `"plugins": ["*", "-opencode.notifications"]`) в `~/.config/opencode/cli.json` и перезапусти OpenCode / T3 Code.
* **Заметка для Antigravity-only (PR `#39082`):** грядущий PR [`t3code#39082`](https://github.com/pingdotgg/t3code/pull/39082) может отключать автогенерацию заголовков тредов, если Antigravity — единственный включённый провайдер в T3 (при наличии второго провайдера T3 сам переключится, либо используй `--workspace <dir>`).

## Точечная установка и удаление

```bash
# Подключить только выбранных провайдеров:
./scripts/install.sh --only opencode
./scripts/install.sh --only claude,codex --mute-t3=force

# Посмотреть все шаги без изменений на диске / поставить только CLI `warcraft-sound play`:
./scripts/install.sh --dry-run
./scripts/install.sh --cli-only

# Отдельный проект (.agents/plugins/) или установка Antigravity CLI по URL:
./scripts/install.sh --workspace /path/to/project
agy plugin install https://github.com/timail/warcraft-research-complete

# Аккуратное удаление (и восстановление стандартного звука T3):
warcraft-sound uninstall --restore-t3
```

## Лицензия и атрибуция аудио

Исходный код распространяется под лицензией **MIT** ([`LICENSE`](../LICENSE)). Аудиофайлы Blizzard **не хранятся в этом репозитории**: [`scripts/fetch.py`](../scripts/fetch.py) скачивает их локально по пинованным commit-SHA ссылкам из открытых архивов сообщества с проверкой SHA-256. Права на аудиоресурсы Warcraft III принадлежат © Blizzard Entertainment.
