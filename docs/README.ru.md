<p align="center">
  <img src="../assets/logo.svg" alt="Warcraft Research Complete" width="84" height="84" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  <strong>«Исследование завершено» и «Дело сделано!» в режиме «Вавилон»</strong> — нативные хуки без демонов для
  <strong>T3 Code</strong>, <strong>OpenCode</strong> (open-модели), <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Cursor</strong>, <strong>Antigravity</strong> и <strong>zsh/fish</strong>.<br/>
  Агент закончил ответ — и родная озвучка <strong>Warcraft III</strong> объявляет готовность на <strong>новом случайном языке</strong> без повторов подряд.
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><img src="https://img.shields.io/badge/%F0%9F%8E%B2_Soundboard_%C2%B7_4--Agent_Swarm_%C2%B7_%D0%9A%D0%B2%D0%B8%D0%B7-f5b942?style=for-the-badge&amp;logoColor=080d1a" alt="Потыкать Babylon Soundboard" /></a>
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

## Быстрая установка в 1 команду («Вавилон» из коробки)

```bash
# Homebrew (macOS / Linux — сразу добавляет `warcraft-sound` в PATH):
brew install timail/tap/warcraft-sound
warcraft-sound install

# Или без клонирования через uvx:
uvx --from git+https://github.com/timail/warcraft-research-complete warcraft-sound install

# Или из исходников:
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete && ./scripts/install.sh

# Опционально: заглушить штатный «дзынь» T3 (сработает, только если покрыты все активные провайдеры T3):
warcraft-sound install --mute-t3
```

Сам найдёт и подключит **T3 Code, OpenCode, Claude Code, Codex, Cursor и Antigravity**, скачает **7 языков (30 реальных реплик с проверкой SHA-256)** и поставит CLI `warcraft-sound`. Автоматически молчит на созвонах (`quietOnCalls: true`, 0 запросов прав микрофона в macOS). Открой новую сессию или тред — готово! *(На [саундборде](https://timail.github.io/warcraft-research-complete/) есть кнопка `⚡ 4-Agent Swarm`, угадайка озвучек `🎯 Blind Quiz` и прямые ссылки на реплики вроде `#ru/undead`.)*

---

## Поддерживаемые провайдеры (0 фоновых демонов)

| Провайдер | Где работает | Нативный хук |
| :--- | :--- | :--- |
| **OpenCode** *(Ollama, DeepSeek, Qwen, GLM)* | T3 Code и CLI | Двойной v1/v2 плагин (`plugins/`) |
| **Claude Code** | T3 Code и CLI | `Stop` (`~/.claude/settings.json`) |
| **Codex** | T3 Code и CLI | `Stop` (`~/.codex/hooks.json`, `config.toml` не трогаем) |
| **Cursor** | T3 Code и IDE | `stop` (`~/.cursor/hooks.json`, version 1) |
| **Antigravity** | T3 Code и CLI | `Stop`-плагин (`hooks.json` + `/warcraft-sound`) |
| **Долгие сборки** *(cargo, docker, pytest)* | `zsh` и `fish` | `warcraft-sound shell-hook zsh\|fish` (opt-in) |
| **Любой CLI** *(Pi, Gemini CLI, скрипты)* | Везде | `warcraft-sound play` |

Управление из любой папки:

```bash
warcraft-sound test                  # Крутануть «Вавилон» прямо сейчас (игнорирует cooldown и созвоны)
warcraft-sound snooze 1h             # Поставить на паузу на 1 час (проснётся сам; `snooze off` — отменить)
warcraft-sound play                  # Универсальный триггер (учитывает созвоны, snooze и cooldown)
warcraft-sound list                  # Все языки, реплики и статус загрузки
warcraft-sound sync                  # Подцепить новых провайдеров позже без git clone
warcraft-sound doctor                # Проверка Python, плеера, кэша, хуков и провайдеров T3
warcraft-sound shell-hook zsh        # Сниппет для долгих команд >= 30с (без автоправок .zshrc)
warcraft-sound import ~/wc3-audio    # Оффлайн-импорт локальных клипов по SHA-256
warcraft-sound volume 0.5            # Громкость (0.0 – 1.0)
warcraft-sound mute                  # Выключить звук (`warcraft-sound enable` — вернуть)
```

---

## Слишком шумно? Оставь пару языков или чистую классику

```bash
# Свой набор языков для «Вавилона»:
warcraft-sound langs ru,en,zh-cn
./scripts/install.sh --langs ru,en,zh-cn

# Классика — только русский (и, при желании, конкретный юнит):
warcraft-sound langs ru
warcraft-sound faction undead
./scripts/install.sh --lang ru --faction undead

# Вернуть полный «Вавилон»:
warcraft-sound babylon               # (алиас: вавилон)
```

---

## Без мусора: 7 языков, 30 реальных реплик из Warcraft III

В «Вавилоне» по умолчанию звучат **только настоящие реплики готовности** из Warcraft III / Reforged (никакого TTS и никакого *«Опять работа?»* в конце задачи), с **равномерной рулеткой по языкам**:

| Флаг | Код | Язык | Юниты | Реплики |
| :---: | :--- | :--- | :--- | :--- |
| 🇷🇺 | `ru` | Русский | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *«Исследование завершено.»* · *«Дело сделано!»* · *«Готово!»* · *«Постройка завершена.»* |
| 🇬🇧 | `en` | English | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."* |
| 🇨🇳 | `zh-cn` | 简体中文 *(Reforged WAV)* | `human`, `orc`, `undead`, `nightelf`, `naga`, `peon`, `peasant`, `acolyte` | *「研究完成。」* · *「研究完毕。」* · *「搞定了！」* · *「建好了！」* · *「召唤完毕。」* |
| 🇩🇪 | `de` | Deutsch | `undead`, `acolyte` | *"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."* |
| 🇫🇷 | `fr` | Français | `human`, `orc` | *"Travail terminé."* · *"Travail terminé !"* |
| 🇨🇿 | `cs` | Čeština | `human` | *"Jsem hotov!"* |
| 🇧🇷 | `pt-br` | Português (BR) | `human` | *"Tarefa cumprida!"* |

> **Бонусные реплики готовности юнитов** (`ko`, `es`, `pl`, `de/orc`, `cs/orc` — 7 клипов) помечены `"event": "ready"` и не мешают по умолчанию (можно включить через `warcraft-sound include-ready on`). Есть оригинальные рипы *«Исследование завершено»* на **испанском, польском, корейском, итальянском или традиционном китайском**? [Присылай через Issue Form](https://github.com/timail/warcraft-research-complete/issues/new?template=new-voice.yml)!

## Честные ограничения и заметки

* **ОС:** фокус на **macOS и Linux** (WSL2 работает из коробки через Windows `MediaPlayer`; нативный Windows-установщик — следующим релизом).
* **0 демонов и без чтения `statev2.sqlite`:** не запускаем `fswatch`/`watchdog` и не трогаем БД T3 (без `SQLITE_BUSY`-конфликтов бэкапа как в `t3code#58198`); `afplay` в фоне сразу отпускает Core Audio (без 30-сек бага Bluetooth из `t3code#54495`).
* **Делегированные треды T3 (`delegate_task`) в Claude / Codex:** нативные сабагенты фильтруются, а параллельные T3-делегаты сглаживает общий `cooldownSec` (`2.0с`).
* **Звук в OpenCode v2:** чтобы отключить встроенный «дзынь» OpenCode v2, добавь `"attention": { "sound": false }` (или `"plugins": ["*", "-opencode.notifications"]`) в `~/.config/opencode/cli.json` *(именно `cli.json`, не `opencode.json`!)* и перезапусти OpenCode / T3 Code.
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

Исходный код открыт под лицензией **MIT** ([`LICENSE`](../LICENSE)). Аудиофайлы Blizzard **не хранятся в репозитории**: [`scripts/fetch.py`](../scripts/fetch.py) скачивает их локально по ссылкам с жёстким commit SHA из открытых архивов сообщества (включая [`PeonPing/og-packs`](https://github.com/PeonPing/og-packs)) с проверкой SHA-256. Права на аудиоресурсы Warcraft III принадлежат © Blizzard Entertainment.
