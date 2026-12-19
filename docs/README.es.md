<p align="center">
  <a href="../README.md">English</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh-cn.md">简体中文</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.fr.md">Français</a> ·
  <strong>Español</strong> ·
  <a href="README.pt-br.md">Português (BR)</a> ·
  <a href="README.cs.md">Čeština</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# Warcraft Research Complete — Plugin para T3 Code y Antigravity

Plugin nativo de **Google Antigravity** para **T3 Code**, **Antigravity CLI** y **Antigravity App** que reproduce voces clásicas de **Warcraft III** (*«¡Listo para la acción!»*) en **10 idiomas** cuando un agente termina su turno.

> **Babylon Mode:** 10 idiomas (37 clips) + modo Babilonia (`./scripts/configure.sh babylon`)

## Características

- **Sin demonios en segundo plano** — usa el hook nativo `Stop` de Antigravity (~45 ms, reproducción asíncrona).
- **Compatible con T3 Code** — se instala en `<profile>/config/plugins/` sin desactivar la generación de títulos de T3 Code e ignora subagentes (`rootConversationId`).
- **10 idiomas** — `es`, `en`, `ru`, `de`, `fr`, `cs`, `pt-br`, `pl`, `ko`.

## Instalación rápida (T3 Code)

```bash
git clone https://github.com/timail/warcraft-research-complete.git
cd warcraft-research-complete

./scripts/install-t3.sh --lang es --mute-t3
```

## Configuración y prueba

```bash
./scripts/configure.sh list
./scripts/configure.sh lang es
./scripts/configure.sh volume 0.6
./scripts/configure.sh test es orc
```

## Desinstalación

```bash
./scripts/install-t3.sh --uninstall
```
