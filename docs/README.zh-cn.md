<p align="center">
  <img src="../assets/logo.svg" alt="Warcraft Research Complete" width="84" height="84" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  适用于 <strong>T3 Code</strong> 与 <strong>Google Antigravity</strong> 的原生插件，<strong>默认开启巴别塔模式（Babylon Mode）</strong>。<br/>
  每当 AI 代理完成一轮回复，即自动用<strong>不同随机语言的原版《魔兽争霸 III》语音</strong>播报完成提示，且绝不连续重复同一语言。
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><strong>🎲 在线试听交互式巴别塔音效板（2 秒体验！）</strong></a>
</p>

<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <strong>简体中文</strong>
</p>

---

## 快速安装（30 秒 — 开箱即享巴别塔模式）

> **兼容性：** 适用于 **T3 Code**、**Antigravity CLI** 与 **Antigravity App** 中的 **Google Antigravity** 引擎，支持 **macOS 与 Linux**（含 WSL 回退；原生 Windows 安装器计划中）。

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# 自动下载 7 种语言共 30 条经 SHA-256 校验的原版完成语音（含 8 条《魔兽争霸 III：重制版》中文无损 WAV），
# 安装至 T3 Code 的 Antigravity 配置并静音 T3 默认提示音：
./scripts/install-t3.sh --mute-t3
```

在 T3 Code 中打开新对话即可生效。安装后会注册全局命令 `warcraft-sound`（随时可删除克隆目录）：

```bash
warcraft-sound test                  # 立即试听巴别塔随机语音
warcraft-sound list                  # 查看全部语言、台词与下载状态
warcraft-sound volume 0.5            # 调节音量（0.0 – 1.0）
warcraft-sound mute                  # 临时静音（enable 恢复）
```

---

## 低调选项：自定义语言池（或仅选中文）

不想 7 种语言全开？一条命令即可缩小语言池，或锁定为单一语言（如全套中文重制版语音）：

```bash
# 仅在中文 / 英文 / 俄文之间随机切换：
warcraft-sound langs zh-cn,en,ru
./scripts/install-t3.sh --langs zh-cn,en,ru --mute-t3

# 特例 — 仅使用简体中文（可选指定种族语音）：
warcraft-sound langs zh-cn
warcraft-sound faction undead
./scripts/install-t3.sh --lang zh-cn --faction human --mute-t3

# 随时恢复完整巴别塔模式：
warcraft-sound babylon
```

---

## 独家完整中文《魔兽争霸 III：重制版》无损语音（共 7 语言 30 条完成语音）

默认巴别塔池仅包含真正的**完成提示语音**（零 TTS 合成），按语言均匀随机抽取：

- **🇨🇳 `zh-cn` 简体中文（8 条重制版无损 WAV）**：`human` 人族骑士 / `orc` 兽族步兵 / `undead` 亡灵巫师 / `naga` 娜迦（*「研究完成。」*）、`nightelf` 暗夜精灵哨兵（*「研究完毕。」*）、`peon` 兽族苦工（*「搞定了！」*）、`peasant` 人族农民（*「建好了！」*）、`acolyte` 亡灵侍僧（*「召唤完毕。」*）
- **🇬🇧 `en` English（8 条）**：*"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."*
- **🇷🇺 `ru` Русский（8 条）**：*«Исследование завершено.»* · *«Дело сделано!»* · *«Готово!»* · *«Постройка завершена.»*
- **🇩🇪 `de` Deutsch（2 条）**：*"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."*
- **🇫🇷 `fr` Français（2 条）**：*"Travail terminé."* · *"Travail terminé !"*
- **🇨🇿 `cs` Čeština（1 条）**：*"Jsem hotov!"*
- **🇧🇷 `pt-br` Português (BR)（1 条）**：*"Tarefa cumprida!"*

> 零后台常驻进程（约 45ms 原生 `Stop` 钩子）、不修改 `app.asar`、不破坏 T3 Code 标题自动生成、自动过滤子代理（`rootConversationId`）并规避 Electron 蓝牙音频 30 秒占用问题（[`t3code#54495`](https://github.com/pingdotgg/t3code/issues/54495)）。欢迎通过 [Issue 表单](https://github.com/timail/warcraft-research-complete/issues/new?template=new-voice.yml) 补充繁体中文（`zh-tw`）、韩语、西班牙语、波兰语或意大利语的原版完成语音！

## 卸载并恢复 T3 默认提示音

```bash
./scripts/install-t3.sh --uninstall --restore-t3
```
