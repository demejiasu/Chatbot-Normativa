# Corrección de identificar() e importar() · 2026-12-03 · Sneyder

**Objetivo:** que `identificar()` no confunda una norma con otra que cita en sus considerandos (el Acuerdo 044 de 2009 se identificaba como el 008 de 2008), y que `importar()` no sobrescriba entradas de `data/cache/` sin avisar.

**Prompt (textual):**

Ronda 1:
> En este proyecto, `identificar()` en ingestion/manual.py asigna acuerdo_044.html a "Acuerdo 008 de 2008" porque los considerandos del 044 mencionan al 008 y gana el primero del SEED. Debe ganar la norma cuyo propio título aparece primero en el encabezado (usa la posición del match; la entidad solo desempata). Además, `importar()` sobrescribe entradas de data/cache/ sin avisar: si dos archivos se identifican como la misma norma, avísalo y no sobrescribas. Agrega una prueba con un texto en el que una norma cita a otra en sus considerandos. No ejecutes la ingesta ni borres nada. Muéstrame el diff antes de aplicar. No hagas commit; yo lo hago después de revisar.

Ronda 2:
> Sí, mantén el chequeo del caché. Antes de aplicar, haz un ajuste: que el patrón de identificar() también reconozca "NÚMERO" y "NUMERO" entre el tipo y el número, por ejemplo "ACUERDO NÚMERO 044 DE 2009". Agrega una prueba donde el 044 usa ese formato y cita al 008 en sus considerandos. Muéstrame el diff de ese cambio y el contenido completo de tests/test_manual.py antes de aplicar. No hagas commit.

Ronda 3:
> Sí, aplícalo. Corre python -m pytest -q y crea la entrada en docs/prompts/. En "Qué revisamos o corregimos nosotros" incluye que revisamos el diff antes de aplicarlo, que mantuvimos el chequeo del caché y por qué, y que pedimos una segunda ronda para reconocer "NÚMERO", porque el formato real del 044 no está verificado. No hagas commit.

**Qué hizo Claude Code:**
- `identificar()`: guarda la posición de cada coincidencia (`m.start()`) y ordena por `(posición, no menciona la entidad)`. Gana el título que aparece primero en el encabezado, y la entidad solo desempata cuando dos coincidencias están en la misma posición.
- El patrón ahora acepta `NUMERO` además de `No.`, `Nº` y nada entre el tipo y el número. Como `_normaliza()` ya pasa el texto a mayúsculas y le quita las tildes, eso cubre "NÚMERO", "NUMERO" y "número".
- `importar()` avisa con `[conflicto]` y no sobrescribe en dos casos:
  1. Dos archivos de la misma corrida se identifican como la misma norma. Se conserva el primero en orden alfabético.
  2. Ya existe un `doc_<d_i>.html` en el caché con otro contenido. El mensaje explica que hay que borrarlo a mano si el nuevo es el correcto.
- El contenido se compara ignorando los `\r` (función nueva `_mismo_contenido()`). En Windows, `write_text` escribe `\r\n`, así que sin esto se marcaría como conflicto un archivo idéntico que se reimporta.
- Al final de `importar()` se imprime cuántos conflictos quedaron sin resolver.
- Archivo nuevo `tests/test_manual.py` con 9 pruebas: el 044 citando al 008, el mismo caso con "NÚMERO", "NUMERO" y "número" (las tres variantes de una prueba con `parametrize`), el 008 sin citas, el desempate por entidad, dos archivos con la misma norma, un caché previo con otro contenido y reimportar el mismo archivo. Las pruebas usan `tmp_path` y `monkeypatch`, así que no tocan `data/` ni ejecutan la ingesta.
- Antes de aplicar, probó cada ronda en una copia aislada fuera del repositorio. Con el código original fallan las 3 pruebas que reproducen los bugs. Con la primera propuesta fallan los 3 casos de "NÚMERO". Con la versión final pasan todas.

**Qué revisamos o corregimos nosotros:**
- Revisamos el diff antes de aplicarlo. Claude Code no tocó el repositorio hasta que lo aprobamos.
- Mantuvimos el chequeo del caché, aunque es más estricto de lo que habíamos pedido: también impide sobrescribir un `doc_*.html` de una corrida anterior. Preferimos un aviso a perder sin darnos cuenta un archivo bueno o dejar uno mal identificado. El costo es que corregir una entrada exige borrarla a mano, lo que coincide con la regla de preguntar antes de borrar en `data/`.
- Pedimos una segunda ronda para que el patrón reconozca "NÚMERO" porque no hemos verificado el formato real del encabezado del 044 en legal.unal.edu.co. Si usa "ACUERDO NÚMERO 044 DE 2009", el patrón anterior no lo habría reconocido.

**Archivos modificados:** `ingestion/manual.py`, `tests/test_manual.py` (nuevo), `docs/prompts/2026-12-03_identificar-normas-citadas.md` (nuevo). Sin commit.

**Resultado:** funcionó a medias. `python -m pytest -q` da 23 pasadas y 5 errores. Los 5 errores son de `tests/test_retriever.py` (`no such table: fragmentos`), ya estaban antes de este cambio y corresponden al pendiente de que la app no crea las tablas con la base vacía. Pendiente:
- No se ejecutó la ingesta ni se probó con el `acuerdo_044.html` real. El arreglo solo está probado con textos de ejemplo.
  - **Actualización:** se confirmó con los archivos reales al importar (ver `2026-12-03_importacion-y-re-articulo.md`). `python -m ingestion.manual` identificó bien los 30 archivos de `data/manual/`, sin `[conflicto]` ni `[?]`, y "Acuerdo 044 de 2009.html" quedó como el Acuerdo 044 de 2009 del CSU, no como el 008.
- Falta verificar el formato real del encabezado del 044 y de las demás normas, por ejemplo si alguna usa "No." pegado al número o "NÚM.".
- Si alguna página guardada trae antes del título un menú o encabezado del sitio que cita otra norma, la regla de la posición elegiría mal. Hay que revisarlo cuando se importen las normas reales.
