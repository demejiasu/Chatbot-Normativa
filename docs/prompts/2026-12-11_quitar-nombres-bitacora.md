# Quitar los nombres de personas de la bitácora · 2026-12-11 · Equipo

**Objetivo:** que las entradas de `docs/prompts/` y la plantilla no lleven nombres de integrantes del equipo, sino "Equipo".

**Prompt (textual):**
> En todas las entradas de docs/prompts/ (incluida PLANTILLA.md) quita los nombres de personas del equipo. Por ejemplo, el encabezado "· 2026-12-11 · Sneyder" debe quedar "· 2026-12-11 · Equipo", y cualquier "Sneyder pidió…" o similar debe quedar como "el equipo". Si CLAUDE.md indica poner el autor en la bitácora, ajústalo para que diga "Equipo". No cambies los prompts textuales, salvo un nombre de persona que aparezca dentro de ellos; tampoco cambies los resultados ni las menciones a Claude Code. Antes de editar, lista con grep cada línea donde aparezca un nombre de persona y muéstrame el diff. No borres archivos y no hagas commit.

**Qué hizo Claude Code:**
- Buscó con grep el nombre del encabezado en `docs/prompts/`, `CLAUDE.md`, `README.md` y `plan.md`. Solo apareció en la línea 1 de las 11 entradas fechadas, no en el cuerpo ni dentro de los prompts textuales.
- Listó las palabras con mayúscula inicial de todas las entradas para encontrar otros nombres:
  - Encontró uno más en `2026-12-03_mascota-e-interfaz-retroactivo.md`, línea 133 ("Primera parte del proyecto, de …"), fuera de la cita del prompt. Quedó como "del equipo".
  - "Ancízar" es la tipografía institucional y "Pixar" un estudio, así que no se cambiaron.
- Cambió el encabezado de las 11 entradas a "· Equipo".
- En `PLANTILLA.md`, el encabezado `[Nombre del integrante]` pasó a "Equipo".
- `CLAUDE.md` no pide poner el autor en la bitácora: solo menciona "cada integrante" en un pendiente de ingesta, así que no se modificó.
- No se tocaron prompts textuales, resultados ni menciones a Claude Code. El diff de los archivos versionados es de 11 líneas.

**Qué revisamos o corregimos nosotros:** (lo completa el equipo)

**Archivos modificados:**
- Los 11 archivos `docs/prompts/2026-12-*.md` (encabezado; en `2026-12-03_mascota-e-interfaz-retroactivo.md` también la línea 133).
- `docs/prompts/PLANTILLA.md`
- `docs/prompts/2026-12-11_quitar-nombres-bitacora.md` (nuevo)

Sin commit. No se borraron archivos.

**Resultado:** funcionó. Al final, grep no encuentra ninguno de los dos nombres en `docs/prompts/`.

**Decisiones posteriores:**
- `2026-12-03_mascota-e-interfaz-retroactivo.md` decía "a partir del prompt de la compañera" (línea 138) y "La compañera exigió…" (línea 144). Por decisión del equipo, ahora dicen "del equipo" y "El equipo exigió…".
- El historial de git conserva los nombres en las versiones anteriores de los archivos ya versionados. Por decisión del equipo, no se reescribe.
