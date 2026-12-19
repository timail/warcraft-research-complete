<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <strong>한국어</strong>
</p>

# Warcraft Research Complete — T3 Code 및 Antigravity 플러그인

**T3 Code**, **Antigravity CLI**, **Antigravity App**에서 에이전트 응답이 끝날 때 **워크래프트 III** 완료 음성(*"준비 완료!"*)을 **10개 언어**로 재생하는 네이티브 **Google Antigravity** 플러그인입니다.

> **Babylon Mode:** 10개 언어 (37개 음성) + 바빌론 모드 (`./scripts/configure.sh babylon`)

## 주요 특징

- **백그라운드 데몬 없음** — Antigravity의 네이티브 `Stop` 훅을 사용해 ~45ms 내에 비동기 재생합니다.
- **T3 Code 안전 설치** — `<profile>/config/plugins/`에 설치되어 T3 Code의 스레드 제목 자동 생성 기능을 유지하고 서브에이전트(`rootConversationId`)를 자동으로 제외합니다.
- **10개 언어 지원** — `ko` (*"준비 완료!"*), `en`, `ru`, `de`, `fr`, `cs`, `pt-br`, `es`, `pl`.

## 빠른 설치 (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang ko --mute-t3
```

## 설정 및 테스트

```bash
./scripts/configure.sh list
./scripts/configure.sh lang ko
./scripts/configure.sh volume 0.6
./scripts/configure.sh test ko orc
```

## 제거

```bash
./scripts/install-t3.sh --uninstall
```
