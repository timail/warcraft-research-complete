<p align="center">
  <img src="../assets/logo.svg" alt="Warcraft Research Complete" width="84" height="84" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  <strong>Режим «Вавилон» по умолчанию</strong> для <strong>T3 Code</strong> и <strong>Google Antigravity</strong>.<br/>
  Каждый раз, когда агент заканчивает ответ, аутентичный голос из <strong>Warcraft III</strong> объявляет завершение на <strong>новом случайном языке</strong> — без повторов подряд.
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><strong>🎲 Потыкать интерактивный Babylon Soundboard прямо в браузере</strong></a>
</p>

<p align="center">
  <a href="../README.md">English</a> ·
  <strong>Русский</strong> ·
  <a href="README.zh-cn.md">简体中文</a>
</p>

---

## Быстрая установка (30 секунд — «Вавилон» сразу из коробки)

> **Совместимость:** работает с провайдером **Google Antigravity** внутри **T3 Code**, а также в **Antigravity CLI** и **Antigravity App** на **macOS и Linux** (есть fallback для WSL; нативный установщик под Windows в планах). *Если в T3 Code используешь Claude Code или Codex — плагин пока вешается только на хук `Stop` Antigravity.*

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Скачает 7 честных языков завершения (30 клипов с проверкой SHA-256),
# поставит плагин в профиль T3 Code в режиме «Вавилон» и выключит стандартный звук T3:
./scripts/install-t3.sh --mute-t3
```

Открой новый тред в T3 Code — готово! После установки управлять можно из любой папки командой `warcraft-sound` (склонированную репу можно даже удалить):

```bash
warcraft-sound test                  # Крутануть «Вавилон» прямо сейчас
warcraft-sound list                  # Список всех языков, цитат и переводов
warcraft-sound volume 0.5            # Громкость (0.0 – 1.0)
warcraft-sound mute                  # Выключить звук (enable — включить обратно)
```

> **Важно про `--mute-t3`:** если T3 Code Desktop был открыт во время установки, перезапусти его (или переключи **Settings → General → Thread notifications → Off**), т.к. Electron кэширует `client-settings.json` в памяти. Если в T3 Code включены ещё Claude Code / Codex, общий мут отключит звук и для них.

---

## Ненавязчивая опция: выбрать свои языки (или оставить один)

Хочешь «Вавилон» только из 2–3 любимых языков или классическую озвучку на одном русском? Одна команда:

```bash
# Подмножество языков для «Вавилона»:
warcraft-sound langs ru,en,zh-cn
./scripts/install-t3.sh --langs ru,en,zh-cn --mute-t3

# Частный случай — только один русский (и, при желании, конкретная фракция):
warcraft-sound langs ru
warcraft-sound faction undead
./scripts/install-t3.sh --lang ru --faction undead --mute-t3

# Вернуться в полный «Вавилон»:
warcraft-sound вавилон
```

Также работает прямо из чата через встроенный скилл `/warcraft-sound`.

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

> **Бонусные реплики готовности** (`ko`, `es`, `pl`, `de/orc`, `cs/orc`) помечены как `"event": "ready"` и не мешают завершению по умолчанию (можно включить через `warcraft-sound include-ready on`). Если у тебя есть оригинальные WC3-рипы *«Исследование завершено»* на **испанском, польском, корейском, итальянском или традиционном китайском** — [присылай через Issue Form](https://github.com/timail/warcraft-research-complete/issues/new?template=new-voice.yml)!

## Почему так, а не через `app.asar` или фоновый демон?

* В T3 Code штатные звуки зашиты в подписанный `app.asar` ([Discussion #29374](https://github.com/pingdotgg/t3code/discussions/29374), [#6686](https://github.com/pingdotgg/t3code/discussions/6686)), а Electron Web Audio ещё и держит Core Audio 30 секунд, ломая Bluetooth-наушники ([`t3code#54495`](https://github.com/pingdotgg/t3code/issues/54495)).
* Наш нативный `Stop`-хук отрабатывает за **~45 мс** без фоновых демонов, ставится в `<profile>/config/plugins/` (не ломает автогенерацию названий тредов в T3 Code), сам пропускает `t3-antigravity-text-*` и сабагентов (`rootConversationId`), а отвязанный `afplay` сразу отпускает аудио-устройство.
* В Git-репозитории нет бинарных файлов Blizzard — все клипы скачиваются с пинованных по commit SHA URL с проверкой SHA-256.

## Удаление и восстановление звука T3

```bash
./scripts/install-t3.sh --uninstall --restore-t3
```
