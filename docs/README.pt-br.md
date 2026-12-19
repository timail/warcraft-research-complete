<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.es.md">Español</a> ·
  <strong>Português (BR)</strong> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — Plugin para T3 Code e Antigravity

Plugin nativo do **Google Antigravity** para **T3 Code**, **Antigravity CLI** e **Antigravity App** que reproduz falas clássicas de **Warcraft III** (*"Tarefa cumprida!"*) em **10 idiomas** quando um agente conclui a resposta.

> **Babylon Mode:** 10 idiomas (37 clipes) + modo Babilônia (`./scripts/configure.sh babylon`)

## Destaques

- **Sem processos em segundo plano** — usa o hook nativo `Stop` do Antigravity (~45 ms, reprodução sem bloqueio).
- **Seguro para o T3 Code** — instala em `<profile>/config/plugins/` preservando a geração de títulos do T3 Code e ignorando subagentes (`rootConversationId`).
- **10 idiomas disponíveis** — `pt-br` (*"Tarefa cumprida!"*), `en`, `ru`, `de`, `fr`, `cs`, `es`, `pl`, `ko`.

## Instalação rápida (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang pt-br --mute-t3
```

## Configuração e teste

```bash
./scripts/configure.sh list
./scripts/configure.sh lang pt-br
./scripts/configure.sh volume 0.6
./scripts/configure.sh test pt-br human
```

## Desinstalação

```bash
./scripts/install-t3.sh --uninstall
```
