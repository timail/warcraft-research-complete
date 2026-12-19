<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <strong>简体中文</strong> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — T3 Code 与 Antigravity 插件

适用于 **T3 Code**、**Antigravity CLI** 和 **Antigravity App** 的原生 **Google Antigravity** 插件：当 AI 代理完成一轮回复时，自动播放原版 **《魔兽争霸 III》** 经典完成语音（*「研究完成。」*、*「研究完毕。」*、*「搞定了！」*、*「建好了！」*、*「召唤完毕。」*），支持 **10 种语言（37 条原版语音）** 以及每轮随机切换语言的 **巴别塔模式（Babylon Mode）**。

## 核心特性

- **原版《魔兽争霸 III：重制版》中文无损 WAV（8 个语音）**：
  - `human`（人族骑士）：*「研究完成。」*
  - `orc`（兽族步兵）：*「研究完成。」*
  - `undead`（亡灵巫师）：*「研究完成。」*
  - `nightelf`（暗夜精灵哨兵）：*「研究完毕。」*
  - `naga`（娜迦）：*「研究完成。」*
  - `peon`（兽族苦工）：*「搞定了！」*
  - `peasant`（人族农民）：*「建好了！」*
  - `acolyte`（亡灵侍僧）：*「召唤完毕。」*
- **巴别塔模式（`babylon`）**：每次回复完成时从 10 种语言中均匀随机抽取一种语音，且不会连续两次重复同一语言。
- **零后台常驻进程**：直接使用 Antigravity 原生 `Stop` 生命周期钩子（约 45ms，异步播放不阻塞界面）。
- **T3 Code 原生兼容**：安装至 `<profile>/config/plugins/`，不影响 T3 Code 自动生成对话标题，并自动过滤子代理（`rootConversationId`）与内部辅助调用。

## 快速安装（T3 Code）

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

# 安装中文语音并静音 T3 Code 默认提示音：
./scripts/install-t3.sh --lang zh-cn --mute-t3

# 或直接开启 10 语言巴别塔随机模式：
./scripts/install-t3.sh --babylon --mute-t3
```

## 配置与测试

```bash
./scripts/configure.sh list                 # 查看全部 10 种语言与 37 条语音
./scripts/configure.sh lang zh-cn           # 切换为简体中文
./scripts/configure.sh faction undead       # 切换种族语音（或 random）
./scripts/configure.sh babylon              # 开启巴别塔随机语言模式
./scripts/configure.sh test zh-cn human     # 立即试听语音
./scripts/configure.sh volume 0.6           # 调节音量（0.0 – 1.0）
```

## 卸载

```bash
./scripts/install-t3.sh --uninstall
```
