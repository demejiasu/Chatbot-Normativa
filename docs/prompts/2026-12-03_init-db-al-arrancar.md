# Crear las tablas al arrancar y /chat sin corpus · 2026-12-03 · Sneyder

**Objetivo:** que la app cree las tablas al arrancar, para que `/health` y `/chat` no fallen con la base vacía, y que `/chat` responda con un mensaje claro cuando no hay normas cargadas.

**Prompt (textual):**

Ronda 1:
> Haz que la aplicación cree las tablas al arrancar (llamando a `db.init_db()` en el arranque de app/main.py) para que `/health` y `/chat` no fallen con la base vacía. Si hay 0 fragmentos, `/chat` debe responder con un mensaje claro. Agrega una prueba. La prueba debe usar una base de datos temporal y no tocar data/normativa.db. Confirma también que init_db() no borra ni reemplaza datos de una base que ya tiene tablas. No hagas commit. Muéstrame el diff antes de aplicar.

Ronda 2:
> Sí, aplícalo y mantén que /chat sin corpus no guarde el mensaje. Un ajuste: test_las_pruebas_no_tocan_la_base_real debe saltarse (pytest.skip) si data/normativa.db no existe, para que no falle en un clon nuevo. Luego corre python -m pytest -q y sí, arranca el servidor contra una base temporal vacía para probar /health y /chat de verdad. Crea la entrada de bitácora con los prompts textuales y la decisión de no registrar mensajes sin corpus. No hagas commit.

**Qué hizo Claude Code:**
- `app/main.py`:
  - Agregó un `lifespan` que llama a `db.init_db()` al arrancar. Usó `lifespan` porque `on_event` está deprecado en esta versión (FastAPI 0.165, Starlette 1.10).
  - Si `db.contar_fragmentos() == 0`, `/chat` devuelve el mensaje `SIN_CORPUS` con `fuentes: []`, sin llamar a Claude y sin guardar nada en la base. El mensaje remite a los contactos de `config.CONTACTOS_RESPALDO`.
- Revisó el código de `init_db()`: solo ejecuta `CREATE TABLE IF NOT EXISTS` y `CREATE VIRTUAL TABLE IF NOT EXISTS`, sin `DROP`, `DELETE` ni `INSERT`.
- Para confirmarlo con datos reales, corrió `init_db()` dos veces sobre una copia de `data/normativa.db`. Quedaron iguales los conteos y el hash del contenido de las 6 tablas (30 documentos, 447 fragmentos, 447 embeddings, 64 relaciones), el esquema y el índice FTS.
- Archivo nuevo `tests/test_main.py` con 4 pruebas. Todas usan una base en `tmp_path`, porque `config.DB_PATH` se reemplaza con `monkeypatch`:
  - Al arrancar se crean las tablas y `/health` responde 200 con `fragmentos: 0`.
  - `/chat` sin corpus devuelve `SIN_CORPUS` y no llama a `agent.responder`, que se reemplaza por una función que falla si se llama.
  - `init_db()`, llamado directamente y al arrancar la app, no borra un documento ni un fragmento que ya existían.
  - `data/normativa.db` mantiene su tamaño y fecha de modificación. Si el archivo no existe (clon nuevo), la prueba se salta con `pytest.skip`.
- Con el `main.py` anterior fallaban 3 de las 4 pruebas con `no such table: fragmentos`. La de `init_db()` ya pasaba, porque esa función nunca fue destructiva.
- Comprobó el `skip` en una copia sin carpeta `data/`: 3 pasadas y 1 saltada.
- Arrancó uvicorn en el puerto 8078 con `DB_PATH` apuntando a una base nueva en el scratchpad. La variable de entorno tiene prioridad sobre la de `.env`.
  - `/health` → `{"status":"ok","fragmentos":0,...}` (200)
  - `/chat` con "¿Cómo cancelo una asignatura?" → el mensaje `SIN_CORPUS`, `fuentes: []` (200)
  - `/` → 200
  - La base temporal quedó con las 7 tablas y 0 mensajes y 0 conversaciones. Luego detuvo el servidor.

**Qué revisamos o corregimos nosotros:**
- Revisamos el diff antes de aplicarlo.
- **Decidimos que `/chat` sin corpus no guarde el mensaje** en `conversaciones` ni en `mensajes`. Sin normas cargadas no hay respuesta basada en la normativa que auditar. La tabla `mensajes` existe para saber qué fragmentos y qué versión del corpus respaldaron cada respuesta, y registrar preguntas que el bot no pudo contestar solo llenaría la auditoría de ruido. Además guardaríamos preguntas de estudiantes sin necesidad.
- Pedimos que `test_las_pruebas_no_tocan_la_base_real` se salte con `pytest.skip` si `data/normativa.db` no existe, para que no falle en un clon nuevo.

**Archivos modificados:** `app/main.py`, `tests/test_main.py` (nuevo), `docs/prompts/2026-12-03_init-db-al-arrancar.md` (nuevo). `data/normativa.db` no se tocó: su hash es igual antes y después de las pruebas y de la verificación. Sin commit.

**Resultado:** funcionó. `python -m pytest -q` da 33 pasadas y 1 fallida. La fallida es `test_recupera_articulo_de_cancelacion`, el pendiente ya anotado en `2026-12-03_importacion-y-re-articulo.md`, que no tiene relación con este cambio. Pendiente:
- No se abrió la interfaz en un navegador. Solo se comprobó que `/` responde 200, pero este cambio no tocó `web/`.
- No se probó `/chat` con corpus contra la API de Claude, porque el cambio no afecta ese camino.
- ~~El pendiente "La app no crea las tablas al arrancar con la base vacía" de `CLAUDE.md` queda resuelto; falta quitarlo de esa lista.~~ Hecho en una ronda posterior, con el prompt textual: "Sí, quita de CLAUDE.md el pendiente de las tablas al arrancar, y no cambies nada más en ese archivo. Muéstrame el diff de CLAUDE.md." Solo se borró esa línea de "Pendientes conocidos".
