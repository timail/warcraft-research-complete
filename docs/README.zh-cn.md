<p align="center">
  <img src="../assets/logo.svg" alt="Warcraft Research Complete" width="84" height="84" />
</p>

<h1 align="center">Warcraft Research Complete</h1>

<p align="center">
  <strong>《魔兽争霸 III》巴别塔模式（Babylon Mode）完成提示音</strong> — 零后台进程原生钩子，支持
  <strong>OpenCode</strong>（开源模型）、<strong>T3 Code</strong>、<strong>Claude Code</strong>、<strong>Codex</strong>、<strong>Cursor</strong>、<strong>Antigravity</strong> 与 <strong>zsh/fish</strong>。<br/>
  每当 AI Agent 完成一轮回复，即自动用<strong>不同随机语言的原版《魔兽争霸 III》语音</strong>播报完成提示，绝不连续重复同一语言。
</p>

<p align="center">
  <a href="https://timail.github.io/warcraft-research-complete/"><img src="https://img.shields.io/badge/%F0%9F%8E%B2_%E5%B7%B4%E5%88%AB%E5%A1%94%E9%9F%B3%E6%95%88%E6%9D%BF_%C2%B7_4%E5%A4%9A%E4%BB%A3%E7%90%86%E7%BE%A4_%C2%B7_%E7%9B%B2%E5%90%AC%E6%B5%8B%E9%AA%8C-f5b942?style=for-the-badge&amp;logoColor=080d1a" alt="在线试听巴别塔音效板" /></a>
</p>

<p align="center">
  <a href="https://github.com/timail/warcraft-research-complete/actions/workflows/ci.yml"><img src="https://github.com/timail/warcraft-research-complete/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/timail/warcraft-research-complete/actions/workflows/link-check.yml"><img src="https://github.com/timail/warcraft-research-complete/actions/workflows/link-check.yml/badge.svg" alt="Audio Links" /></a>
  <a href="https://github.com/timail/warcraft-research-complete/releases/latest"><img src="https://img.shields.io/github/v/release/timail/warcraft-research-complete?color=f5b942" alt="Latest Release" /></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <strong>简体中文</strong>
</p>

---

> **🇨🇳 OpenCode + DeepSeek / Qwen / GLM 玩家专属亮点：**
> 内置 **8 条国服重制版原配无损 WAV 完成语音**（人族骑士/兽族步兵/亡灵巫师/暗夜哨兵/娜迦 + 苦工「搞定了！」/ 农民「建好了！」/ 侍僧「召唤完毕。」），原生支持 **OpenCode v1 & v2**（Ollama、DeepSeek、Qwen、GLM、OpenRouter）与 **T3 Code**。只想给 OpenCode 开纯中文？一条命令搞定：
> ```bash
> ./scripts/install.sh --only opencode --langs zh-cn
> ```

---

## 一条命令安装（开箱即享巴别塔模式）

```bash
# Homebrew（macOS / Linux 推荐，自动将 `warcraft-sound` 加入 PATH）：
brew install timail/tap/warcraft-sound
warcraft-sound install

# 或免克隆使用 uvx：
uvx --from git+https://github.com/timail/warcraft-research-complete warcraft-sound install

# 或源码安装：
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete && ./scripts/install.sh

# 国内网络若遇 raw.githubusercontent.com 超时，请挂终端代理（加 --langs zh-cn 仅下 8 条中文更快）：
HTTPS_PROXY=http://127.0.0.1:7890 warcraft-sound install --langs zh-cn

# 可选：安全静音 T3 Code 默认提示音（仅当所有已启用的 T3 引擎均已接入钩子时执行）：
warcraft-sound install --mute-t3
```

自动检测并接入 **OpenCode、T3 Code、Claude Code、Codex、Cursor 与 Antigravity**，下载 **7 种语言共 30 条 SHA-256 校验原版完成语音**，开会/语音通话时自动静音（`quietOnCalls`，macOS 零麦克风权限弹窗）。开启新会话即可生效！（在线音效板现已支持 `⚡ 4-Agent Swarm` 多代理齐鸣、`🎯 Blind Quiz` 盲听配音测验以及 `#zh-cn/peon` 直达分享链接。）

---

## 支持的 AI Agent 与引擎（零后台常驻进程）

| 引擎 / 工具 | 支持范围 | 原生接入方式 |
| :--- | :--- | :--- |
| **OpenCode** *(DeepSeek / Qwen / GLM / Ollama)* | T3 Code & CLI | 双兼容 v1/v2 插件 (`plugins/`) |
| **Claude Code** | T3 Code & CLI | 原生 `Stop` 钩子 (`~/.claude/settings.json`) |
| **Codex** | T3 Code & CLI | 原生 `Stop` 钩子 (`~/.codex/hooks.json`，不碰 `config.toml`) |
| **Cursor** | T3 Code & IDE | 原生 `stop` 钩子 (`~/.cursor/hooks.json`，v1) |
| **Antigravity** | T3 Code & CLI | 原生 `Stop` 插件 (`hooks.json` + `/warcraft-sound`) |
| **耗时命令行** *(cargo / docker / pytest)* | `zsh` / `fish` | 可选 `warcraft-sound shell-hook zsh\|fish` |
| **通用 CLI** *(Pi / Gemini CLI / 脚本)* | 任意环境 | `warcraft-sound play` |

随时管理：

```bash
warcraft-sound test                  # 立即试听巴别塔随机语音
warcraft-sound snooze 1h             # 暂停播报 1 小时，到期自动恢复（`snooze off` 取消）
warcraft-sound play                  # 通用单次触发（自动避开会议麦克风与冷却期）
warcraft-sound list                  # 查看全部语言、台词与下载状态
warcraft-sound sync                  # 日后新增引擎时一键同步接入（无需重新 clone）
warcraft-sound doctor                # 检查 Python、音频后端、缓存、钩子与 T3 覆盖情况
warcraft-sound shell-hook zsh        # 输出耗时命令 (>=30s) 的 zsh/fish 钩子（不自动改 rc）
warcraft-sound import ~/wc3-audio    # 离线按 SHA-256 导入本地魔兽语音目录
warcraft-sound volume 0.5            # 调节音量（0.0 – 1.0）
warcraft-sound mute                  # 临时静音（`warcraft-sound enable` 恢复）
```

---

## 低调选项：自定义语言池（或仅选中文）

不想 7 种语言全开？一条命令即可缩小语言池，或锁定为纯国服重制版中文语音：

```bash
# 仅在中文 / 英文 / 俄文之间随机切换：
warcraft-sound langs zh-cn,en,ru
./scripts/install.sh --langs zh-cn,en,ru

# 特例 — 仅使用国服中文（可选指定种族语音）：
warcraft-sound langs zh-cn
warcraft-sound faction undead
./scripts/install.sh --lang zh-cn --faction human

# 随时恢复完整巴别塔模式：
warcraft-sound babylon
```

---

## 独家 8 条国服重制版原配无损 WAV（共 7 语言 30 条完成语音）

默认巴别塔池仅包含真正的**完成提示语音**（零 TTS 合成），按语言均匀随机抽取：

- **🇨🇳 `zh-cn` 简体中文（8 条国服重制版无损 WAV）**：`human` 人族骑士 / `orc` 兽族步兵 / `undead` 亡灵巫师 / `naga` 娜迦（*「研究完成。」*）、`nightelf` 暗夜精灵哨兵（*「研究完毕。」*）、`peon` 兽族苦工（*「搞定了！」*）、`peasant` 人族农民（*「建好了！」*）、`acolyte` 亡灵侍僧（*「召唤完毕。」*）
- **🇬🇧 `en` English（8 条）**：*"Research complete."* · *"Research finished."* · *"Work complete."* · *"Job's done!"* · *"Summoning is complete."*
- **🇷🇺 `ru` Русский（8 条）**：*«Исследование завершено.»* · *«Дело сделано!»* · *«Готово!»* · *«Постройка завершена.»*
- **🇩🇪 `de` Deutsch（2 条）**：*"Forschung abgeschlossen."* · *"Die Beschwörung ist abgeschlossen."*
- **🇫🇷 `fr` Français（2 条）**：*"Travail terminé."* · *"Travail terminé !"*
- **🇨🇿 `cs` Čeština（1 条）**：*"Jsem hotov!"*
- **🇧🇷 `pt-br` Português (BR)（1 条）**：*"Tarefa cumprida!"*

> **附加待命语音（7 条）**（`ko`、`es`、`pl`、`de/orc`、`cs/orc`）标记为 `"event": "ready"`，默认不混入完成语音池，可用 `warcraft-sound include-ready on` 或 `warcraft-sound lang ko` 手动开启。

## 说明与已知限制

- **系统支持：** 当前聚焦 **macOS 与 Linux**（WSL2 开箱即用；原生 Windows 版本后续推出）。
- **零守护进程 & 蓝牙友好：** 不运行 `fswatch`/`watchdog`，不轮询 T3 的 `statev2.sqlite`（规避类似 [`t3code#58198`](https://github.com/pingdotgg/t3code/pull/58198) 的锁库风险）；独立 `afplay` 播放完毕立刻释放 Core Audio（规避 [`t3code#54495`](https://github.com/pingdotgg/t3code/issues/54495) 蓝牙 30 秒占用 bug）。
- **T3 `delegate_task`（Claude / Codex）：** 原生子代理会自动过滤；T3 跨线程委派由默认 `2.0s` 冷却锁防重叠播报。
- **关闭 OpenCode v2 内置提示音：** 如需避免重复响铃，请新建/编辑 **`~/.config/opencode/cli.json`**（**切勿写进模型配置文件 `opencode.json`，会触发 schema 校验报错！**），加入 `"attention": { "sound": false }`（或 `"plugins": ["*", "-opencode.notifications"]`），然后重启 OpenCode / T3 Code。
- **仅启用 Antigravity 时的提示（PR `#39082`）：** 上游 [`t3code#39082`](https://github.com/pingdotgg/t3code/pull/39082) 合并后，若 T3 中仅启用了 Antigravity，全局 `hooks.json` 可能暂停标题自动生成（同时启用任意第二个引擎或改用 `--workspace <dir>` 即可规避）。

欢迎通过 [Issue 表单](https://github.com/timail/warcraft-research-complete/issues/new?template=new-voice.yml) 补充繁体中文（`zh-tw`）、韩语、西班牙语、波兰语或意大利语的原版完成语音！

## 定向安装与卸载

```bash
# 仅接入指定引擎 / 强制静音 T3 / 预览操作 / 仅装 CLI：
./scripts/install.sh --only opencode
./scripts/install.sh --only claude,codex --mute-t3=force
./scripts/install.sh --dry-run
./scripts/install.sh --cli-only

# 仅安装至单个项目 (.agents/plugins/) 或 Antigravity CLI URL 安装：
./scripts/install.sh --workspace /path/to/project
agy plugin install https://github.com/timail/warcraft-research-complete

# 卸载并恢复 T3 默认提示音：
warcraft-sound uninstall --restore-t3
```

## 开源许可与音频归属

插件源码采用 **MIT** 协议开源（[`LICENSE`](../LICENSE)）。本仓库不提交任何暴雪音频文件；[`scripts/fetch.py`](../scripts/fetch.py) 仅在本地按固定 commit SHA 从开源社区归档（含 [`PeonPing/og-packs`](https://github.com/PeonPing/og-packs) 等）下载并执行严格 SHA-256 校验。《魔兽争霸 III》音频资产版权归 © Blizzard Entertainment 所有。
