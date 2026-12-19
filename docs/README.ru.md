<p align="center">
  <a href="../README.md">English</a> ·
  <strong>Русский</strong> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — плагин для T3 Code и Antigravity

Нативный плагин для **Google Antigravity** (работает в **T3 Code**, **Antigravity CLI** и **Antigravity App**), который проигрывает аутентичные фразы завершения из **Warcraft III** (*«Исследование завершено»*, *«Дело сделано!»*, *«Готово!»*, *«Постройка завершена»*) на **10 языках** — плюс **режим «Вавилон»**, где каждый раз звучит новый случайный язык!

## Главные фишки

- **Режим «Вавилон» (`babylon` / `вавилон`)**: равномерно выбирает случайный язык на каждый завершённый ход (языки с 8 клипами не перебивают языки с 1 клипом) и **никогда не повторяет один и тот же язык два раза подряд**. Можно ограничить набор языков: `./scripts/configure.sh babylon en,ru,zh-cn,de,fr`.
- **Только 100% аутентичная озвучка Warcraft III** — **37 проверенных клипов на 10 языках** (никакого синтеза речи, никаких заглушек).
- **Никаких фоновых демонов** — работает через нативный `Stop`-хук Antigravity (~45 мс, звук стартует в отдельном процессе).
- **Безопасен для T3 Code** — ставится в `<profile>/config/plugins/` (не ломает автогенерацию названий тредов), пропускает служебные вызовы `t3-antigravity-text-*` и сабагентов (`rootConversationId`), защищён cooldown-таймером от наложения звука.

## Доступные языки (10 языков, 37 клипов)

- **`ru` (Русский, 8 голосов)**: `human`, `orc`, `undead`, `nightelf`, `naga` (*«Исследование завершено.»*), `peon` (*«Дело сделано!»*), `peasant` (*«Готово!»*), `acolyte` (*«Постройка завершена.»*)
- **`en` (English, 8 голосов)**: *"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."*
- **`zh-cn` (简体中文, 8 голосов — Reforged WAV)**: *「研究完成。」* · *「研究完毕。」* · *「搞定了！」* · *「建好了！」* · *「召唤完毕。」*
- **`de` (Deutsch, 3 голоса)**: *"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."* · *"Bereit zur Arbeit."*
- **`fr` (Français, 2 голоса)**: *"Travail terminé."* · *"Travail terminé !"*
- **`cs` (Čeština, 2 голоса)**: *"Jsem hotov!"* · *"Můžu se do toho pustit."*
- **`ko` (한국어, 2 голоса)**: *"작업 준비 끝."* · *"준비 완료!"*
- **`es` (Español, 2 голоса)**: *"¡Listo para la acción!"* · *"¡A trabajar!"*
- **`pt-br` (Português BR)**: *"Tarefa cumprida!"*
- **`pl` (Polski)**: *"Ja to zrobię!"*

## Быстрая установка в T3 Code

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# Режим «Вавилон» (скачает все 10 языков и выключит стандартный звук T3 Code):
./scripts/install-t3.sh --babylon --mute-t3

# Или только русский:
./scripts/install-t3.sh --lang ru --mute-t3
```

Открой новый тред в T3 Code — готово!

## Настройка и проверка

Конфиг хранится в `~/.config/warcraft-research-complete/config.json`. Управлять можно из терминала или прямо из чата через скилл `/warcraft-sound`:

```bash
./scripts/configure.sh вавилон                  # включить режим «Вавилон» на все 10 языков
./scripts/configure.sh babylon en,ru,zh-cn,de   # «Вавилон» только на выбранных языках
./scripts/configure.sh test babylon             # протестировать случайный язык прямо сейчас
./scripts/configure.sh list                     # список всех 10 языков и 37 голосов
./scripts/configure.sh lang ru                  # переключить на конкретный язык
./scripts/configure.sh faction undead           # сменить голос / фракцию
./scripts/configure.sh volume 0.5               # громкость (0.0 – 1.0)
./scripts/configure.sh disable                  # выключить звук / enable — включить
```

## Удаление

```bash
./scripts/install-t3.sh --uninstall
```
