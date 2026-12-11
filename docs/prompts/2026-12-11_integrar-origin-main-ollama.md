# Integrar origin/main (Ollama) en ingesta: conflictos y merge · 2026-12-11 · Equipo

**Objetivo:** fusionar `origin/main` (ddb52c1, PR #1: Ollama como LLM local y carga de normas) en `ingesta` conservando el trabajo de las dos ramas, con el proveedor de LLM elegible en `.env`. Primero hubo una ronda de solo diagnóstico, sin merge y sin commit; después, el merge con las resoluciones validadas.

**Prompt 1, diagnóstico (textual):**
> Necesito integrar origin/main (commit ddb52c1, de un compañero: usa Ollama como LLM local y cambia la carga de normas) en la rama ingesta. Primero, sin cambiar nada, muéstrame el diff de origin/main en app/agent.py, app/config.py, app/main.py, ingestion/manual.py e ingestion/parse.py, y explícame qué hace cada cambio y dónde choca con lo nuestro (identificar(), citas en plural, referencias internas, init_db al arrancar, logging de errores). Luego propón cómo resolver cada conflicto conservando las dos cosas: el proveedor de LLM debe poder elegirse en .env (Ollama o Claude). No hagas el merge todavía, no borres nada y no hagas commit.

**Qué hizo Claude Code:**
- Comparó los dos lados desde la base común `9c83608`: `origin/main` tiene 2 commits (4177c37 y el merge ddb52c1) y `ingesta` tiene 14.
- Simuló el merge con `git merge-tree --write-tree`. Ese comando calcula el resultado en memoria: no toca el árbol de trabajo, el índice ni las ramas, aunque sí guarda objetos sin referencia en `.git`.
- Armó resoluciones candidatas en el scratchpad y corrió nuestras pruebas contra ellas, cargando los módulos en memoria. No se escribió nada en el repo.
- Con los HTML reales (`data/cache/` y `data/manual/`, solo lectura), comparó los fragmentos y la identificación de normas que produce cada versión.

## Resultado de la simulación (comprobado)
- **Con conflicto:** `app/agent.py`, `ingestion/manual.py`, `ingestion/parse.py` y `data/manual/PENDIENTES.txt`.
- **Sin conflicto:** `app/config.py`, `app/main.py` (conserva nuestro `lifespan`/`init_db` y `SIN_CORPUS` y toma su `/health` con proveedor y modelo), `.env.example`, `.gitignore`, `README.md` y `tests/test_retriever.py`.

| Archivo | Qué cambia en origin/main | Choque con lo nuestro | Propuesta |
|---|---|---|---|
| `app/config.py` | Agrega `LLM_PROVIDER` (por defecto `ollama`), `OLLAMA_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SEG`, `llm_disponible()` y `modelo_activo()`. `CLAUDE_MODEL` pasa por defecto a `claude-haiku-4-5-20251001`. | Sin conflicto de texto. Nuestro `.env` no define `LLM_PROVIDER`, así que después del merge el servidor usaría Ollama sin avisar. | Tomar lo de ellos y poner `LLM_PROVIDER=claude` en nuestro `.env` (lo hace cada integrante; no se versiona). |
| `app/agent.py` | Separa `_construir_mensajes()`, agrega `_llamar_ollama()` (httpx a `/api/chat`, temperatura 0.1) y `_llamar_llm()`, que elige según `LLM_PROVIDER`. | El bloque `try/except` de `responder()` choca con nuestro logging de errores. Si se resuelve juntando las dos versiones, **fallan nuestras 2 pruebas de logging**: simulan `_llamar_claude`, pero el proveedor por defecto es Ollama y la llamada va al servidor local. | Su `_llamar_llm()` y nuestro logging en una función nueva, `_registrar_fallo_llm(e)`, que nombra el proveedor y lee el código HTTP de Anthropic y de httpx. Ollama apagado o un tiempo agotado se registran en una línea con la URL. En las pruebas, `_preparar_fallo` fija `LLM_PROVIDER`, y se agregan 2 pruebas de Ollama (HTTP 404 y conexión rechazada). La validación de citas en plural (`articulos_citados`) no choca. |
| `ingestion/manual.py` | `identificar()` primero busca el `d_i` en el comentario "saved from url" del HTML guardado y, si no lo encuentra, gana la mención que aparece primero en el encabezado. | Es el mismo arreglo que hicimos nosotros (gana la primera mención, la entidad desempata). Nosotros además aceptamos "ACUERDO NÚMERO 044" y no sobrescribimos el caché (`_mismo_contenido`, que entra sin conflicto). | Nuestro docstring y nuestro patrón con `NUMERO`, más su paso 1 por URL. En nuestros 30 HTML ninguno trae "saved from url", y la identificación da igual en los 30. |
| `ingestion/parse.py` | Nueva `RE_ARTICULO` de dos ramas: "ARTÍCULO N" en mayúsculas o "Artículo N" con `.`, `:` o `-` después. Parte el texto con `finditer`. | Choca con nuestra `RE_ARTICULO` y con el import de `app.citas`. Si se toma solo su versión, se pierde el import y fallan 10 pruebas. | Su regex, nuestro import y aceptar también `(` después del número: el Acuerdo 070 de 2009 tiene "Artículo 33 (sic).". Con eso, los 447 fragmentos salen idénticos a los actuales y pasan nuestras 22 pruebas de parse y manual. Evita además el falso corte en "Artículo 1 del Acuerdo…". `referencias_internas()` no choca. |
| `data/manual/PENDIENTES.txt` | Lo regeneraron: 0 pendientes. | Nuestra versión lista 30 pendientes y está desactualizada. | Tomar la de ellos. |
| `tests/test_retriever.py` | Relaja `test_recupera_articulo_de_cancelacion` del top 3 a `TOP_K` (6). | Entra sin conflicto y haría pasar la prueba que nosotros dejamos fallando a propósito (puesto 4). | Decisión del equipo (ver Pendientes). |

## Lo comprobado
- Con la resolución propuesta para agent, parse y manual, y config y main tal como quedan en el merge, pasan 57 pruebas: agent (con los cambios de arriba), main, citas, parse, manual, eval y embeddings.
- `test_retriever` con nuestra versión de la prueba sigue fallando en cancelación (puesto 4), igual que antes.

## Lo supuesto (no comprobado)
- Que llama3 (8B) por Ollama respete el formato de citas que exige `validar_atribucion()`. No se probó ninguna llamada real a Ollama ni a Claude.
- Que el merge real se comporte igual que `git merge-tree` con git 2.54.

## Aplicación del merge

**Prompt 2, merge (textual):**
> Sí, haz el merge de origin/main en ingesta con las resoluciones 1 a 6 que propusiste, incluido el ajuste de ( en RE_ARTICULO y PENDIENTES.txt de ellos. Conserva nuestra prueba de cancelación con top 3, pero márcala con pytest.mark.xfail(reason=...) citando el diagnóstico de docs/prompts/2026-12-10_opciones-ranking-cancelacion.md. Actualiza la línea de stack de CLAUDE.md y agrega LLM_PROVIDER con una explicación en .env.example. No toques mi .env. Corre python -m pytest -q y python -m eval.run_eval, completa la bitácora y muéstrame el resultado antes de hacer el commit del merge. No hagas push.

**Qué hizo Claude Code:**
- Corrió `git merge --no-ff --no-commit origin/main`. Los tres archivos de código en conflicto salieron idénticos a los de la simulación, así que se aplicaron las resoluciones ya probadas:
  - `app/agent.py`: su `_llamar_llm()` más nuestro logging, en `_registrar_fallo_llm()`.
  - `ingestion/manual.py`: nuestro patrón con `NUMERO` más su paso por URL de origen.
  - `ingestion/parse.py`: su `RE_ARTICULO` con `(` aceptado después del número, más nuestro import de `app.citas`.
  - `data/manual/PENDIENTES.txt`: la versión de ellos.
- `tests/test_agent.py`: `_preparar_fallo` fija `LLM_PROVIDER`, y hay 2 pruebas nuevas de Ollama (HTTP 404 y conexión rechazada).
- `tests/test_retriever.py`: se conserva nuestra exigencia del top 3 en la prueba de cancelación, marcada con `pytest.mark.xfail(reason=…)` que cita el diagnóstico del 2026-12-10. Es un xfail no estricto: si un día pasa, se reporta como XPASS sin romper la suite. Se quitó el import de `config` que solo usaba la versión de ellos.
- `.env.example`: `LLM_PROVIDER` quedó arriba, con una explicación:
  - qué hace cada valor (`ollama` / `claude`);
  - que si falta en `.env` se usa `ollama`, y que conviene escribirlo explícito;
  - cómo ver el proveedor activo en `/health`.

  La clave de Anthropic ahora dice "solo se usa con LLM_PROVIDER=claude", y las variables `OLLAMA_*` tienen su propio comentario.
- `CLAUDE.md`: la línea de stack describe `LLM_PROVIDER` (ollama por defecto, o claude) y pide escribirlo explícito en el `.env`.
- `app/main.py`: el comentario de `SIN_CORPUS` dice "al LLM" en lugar de "a Claude".
- No se tocó el `.env` del integrante. No se reingirió `data/`.

**Resultado de las pruebas (comprobado):**
- `python -m pytest -q`: **61 aprobadas y 1 xfail** (`test_recupera_articulo_de_cancelacion`, con el motivo citado).
- `python -m eval.run_eval`: recall por temas 15/15 y artículo esperado en el top 3 en 7 de 14, MRR 0.558. Son los mismos números que antes del merge, como se esperaba: la base no cambió y el parse fusionado produce los mismos 447 fragmentos.

**Qué revisamos o corregimos nosotros:**
- Aprobamos las resoluciones 1 a 6, incluido aceptar `(` después del número en `RE_ARTICULO` y tomar `PENDIENTES.txt` de origin/main.
- Decidimos conservar la prueba de cancelación con top 3, marcada como xfail, en lugar de relajarla a `TOP_K`.
- Pedimos ver el resultado antes del commit del merge. No se hace push.

**Archivos modificados en el merge:**
- De origin/main, sin conflicto: `app/config.py`, `app/main.py`, `.gitignore`, `README.md`.
- Resueltos: `app/agent.py`, `ingestion/manual.py`, `ingestion/parse.py`, `data/manual/PENDIENTES.txt`.
- Ajustados: `tests/test_agent.py`, `tests/test_retriever.py`, `.env.example`, `app/main.py` (comentario), `CLAUDE.md`.
- Nuevo: este archivo.

**Resultado:** funcionó. El merge quedó listo y pendiente de commit; no hay push. Pendientes:
- Cada integrante debe agregar `LLM_PROVIDER` a su `.env`. Hoy el `.env` local no lo tiene, así que `/chat` usará Ollama.
- No se probó ninguna llamada real a Ollama ni a Claude después del merge, ni la interfaz en el navegador (el merge no tocó `web/`).
- Falta verificar con llamadas reales que llama3 respete el formato de citas.
