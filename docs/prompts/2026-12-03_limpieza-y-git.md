# Limpieza del estado viejo y punto de partida en git · 2026-12-03 · Sneyder

**Objetivo:** borrar la base y la caché de pruebas anteriores y dejar una rama `ingesta` con un punto de partida limpio, antes de corregir `identificar()`.

**Prompt (textual):**
> No aplica. Tarea hecha a mano en PowerShell, siguiendo los pasos 1 y 2 del documento de traspaso, guiada paso a paso por un asistente.

**Qué hizo Claude Code:** nada en esta tarea.

**Qué revisamos o corregimos nosotros:**
- Listamos `data\` antes de borrar. Solo existía `normativa.db` (100 KB); la caché ya estaba vacía y `data\manual` tenía solo `PENDIENTES.txt`. Borramos únicamente la base.
- `git status` mostró más cambios de los esperados: la interfaz de Berraquito, `PENDIENTES.txt` modificado y `.vscode/`. Revisamos el diff antes de hacer commit.
- `PENDIENTES.txt` se había regenerado para incluir el Acuerdo 008, que faltaba (29 a 30 normas). Se versionó aparte.
- `.vscode/` solo tiene una preferencia local de VS Code (`python.terminal.useEnvFile`). Se dejó fuera de git.
- Dividimos el trabajo en tres commits para que cada cambio se entienda por separado.
- Revisamos el tamaño del video de Berraquito antes de versionarlo (89 KB, sin riesgo).

**Archivos modificados:** se borró `data/normativa.db` (no versionado). Commits en `ingesta`: `60d5ad5` CLAUDE.md y plantilla; `b900b71` interfaz de Berraquito (`web/`, `README_INTERFAZ.md`); `c246860` `PENDIENTES.txt`.

**Resultado:** funcionó. Sigue el Prompt 1, corrección de `identificar()`.