# Importación manual de las 30 normas y ajuste de RE_ARTICULO · 2026-12-03 · Sneyder

**Objetivo:** importar las 30 normas guardadas a mano en `data/manual/` y confirmar que el Acuerdo 044 de 2009 se identifica como el 044. Además, corregir que 10 normas quedaran con 0 fragmentos.

**Prompt (textual):**

Ronda 1:
> Ejecuta `python -m ingestion.manual` y dime, por cada norma importada, el título identificado, el estado de vigencia y el número de fragmentos. Si alguna da 0 fragmentos, ANTES de cambiar el parser muéstrame líneas reales de su HTML donde aparece "artículo" y propón el ajuste a `RE_ARTICULO` en ingestion/parse.py. No borres nada. Agrega una prueba con el formato que falló. Confirma en especial que "Acuerdo 044 de 2009.html" se identificó como el 044 y no como el 008, y reporta cualquier [conflicto] o [?]. No hagas commit.

Ronda 2:
> Sí, aplica el ajuste a RE_ARTICULO y las dos pruebas. Corre python -m pytest -q. Luego vuelve a ingerir y repórtame la tabla final de fragmentos por norma y el total. No corrijas todavía los epígrafes del 033 y el 355 ni la vigencia del 033: anótalos como pendientes. Después crea la entrada de bitácora de esta tarea con los prompts textuales, el ajuste que rechazaste (IGNORECASE) y por qué, y el riesgo de que el texto citado de una norma modificada se tome como artículo propio. No hagas commit.

**Qué hizo Claude Code:**
- Antes de ejecutar, revisó que la ingesta no borrara datos existentes. `normativa.db` estaba vacía, `init_db()` solo hace `CREATE TABLE IF NOT EXISTS` y el caché estaba vacío.
- Ejecutó `python -m ingestion.manual`. Se importaron 30 de 30 normas, sin `[conflicto]`, sin `[?]` y sin descargas de legal.unal.edu.co. "Acuerdo 044 de 2009.html" se identificó como el **Acuerdo 044 de 2009 del CSU** (no como el 008) y quedó en `doc_37192.html`. La primera ingesta dejó 269 fragmentos y **10 normas con 0 fragmentos**: Acuerdos 040/2012, 037/2009, 019/2023, 044/2009, 070/2009 y 014/2008, y Resoluciones 037/2010, 035/2014, 235/2009 y 279/2009.
- Mostró las líneas reales de esas 10 normas. Usan "Artículo 1." con mayúscula inicial, y `RE_ARTICULO` solo aceptaba `ARTÍCULO`. El caso del 040 (`Artículo&nbsp;<A …>&nbsp;</A>1.`, que queda en dos líneas) no era otro problema: `\s+` ya cruza el salto de línea, como en el 008.
- Propuso y aplicó (tras nuestra aprobación) este patrón:
  `A(?:RT[ÍI]CULO|rt[íi]culo)`. Acepta `ARTÍCULO` y `Artículo`, siempre al inicio de línea y con la "A" mayúscula.
- Antes de aplicarlo, simuló el cambio sobre los 30 HTML. Las 10 normas recuperan fragmentos, las otras 20 no cambian, y la identificación, la vigencia y el epígrafe quedan iguales en las 30. Revisó la vigencia y el epígrafe porque `preambulo()` también usa `RE_ARTICULO`.
- Agregó 2 pruebas en `tests/test_parse.py` con el formato que falló: "Artículo 1." con mayúscula inicial, el número separado por un ancla HTML y una línea de continuación que empieza por "artículo 33 y el 34". Con el parser anterior fallaban las 2.
- Volvió a ingerir con `python -m ingestion.run`. Quedaron 30 documentos (sin duplicados) y **447 fragmentos**.

Tabla final:

| Norma | Vigencia | Fragmentos |
|---|---|---|
| Acuerdo 008 de 2008 CSU | modificada | 66 |
| Acuerdo 040 de 2012 CSU | vigente | 2 |
| Acuerdo 033 de 2008 CSU | derogada | 22 |
| Acuerdo 155 de 2014 CSU | modificada | 10 |
| Acuerdo 059 de 2012 CSU | vigente | 4 |
| Acuerdo 060 de 2012 CSU | vigente | 2 |
| Acuerdo 062 de 2012 CSU | vigente | 4 |
| Acuerdo 037 de 2009 CSU | derogada | 3 |
| Acuerdo 027 de 2010 CSU | vigente | 8 |
| Acuerdo 340 de 2020 CSU | modificada | 18 |
| Acuerdo 350 de 2021 CSU | modificada | 6 |
| Acuerdo 355 de 2021 CSU | modificada | 6 |
| Acuerdo 001 de 2022 CSU | modificada | 13 |
| Acuerdo 019 de 2023 CSU | vigente | 7 |
| Acuerdo 028 de 2024 CSU | vigente | 15 |
| Acuerdo 011 de 2025 CSU | modificada | 8 |
| Acuerdo 044 de 2009 CSU | modificada | 61 |
| Acuerdo 070 de 2009 Consejo Académico | modificada | 35 |
| Acuerdo 014 de 2008 Consejo Académico | vigente | 8 |
| Acuerdo 001 de 2009 Consejo Académico | derogada | 5 |
| Acuerdo 054 de 2012 Consejo Académico | vigente | 4 |
| Acuerdo 089 de 2014 Consejo Académico | modificada | 9 |
| Resolución 785 de 2026 Rectoría | vigente | 10 |
| Resolución 037 de 2010 Rectoría | modificada | 23 |
| Resolución 035 de 2014 VRA | modificada | 26 |
| Resolución 011 de 2025 VRA | vigente | 27 |
| Resolución 235 de 2009 VRA | vigente | 4 |
| Resolución 279 de 2009 VRA | vigente | 9 |
| Resolución 012 de 2014 VRA | modificada | 10 |
| Resolución 047 de 2018 Secretaría General | vigente | 22 |
| **Total** | | **447** |

**Qué revisamos o corregimos nosotros:**
- Pedimos ver líneas reales del HTML antes de tocar el parser y revisamos la propuesta antes de aplicarla.
- **Ajuste rechazado: `re.IGNORECASE`.** Era la solución más corta, pero en el corpus hay líneas que empiezan con "artículo" en minúscula y son continuación de un párrafo, no encabezados. Por ejemplo, `'artículo 33 y el'` en el Acuerdo 340 de 2020 y `'artículo causará los derechos…'` en la Resolución 047 de 2018. Con IGNORECASE esas líneas partirían el artículo en el que están. Por eso solo se acepta la "A" mayúscula, y una de las pruebas cubre ese caso.
- **Riesgo: el texto citado de una norma modificada puede tomarse como artículo propio.** Cuando una norma modifica a otra ("…el cual quedará así:"), transcribe el artículo modificado, y si esa transcripción empieza con "ARTÍCULO N" o "Artículo N" al inicio de línea, el parser la toma como artículo de la norma que modifica. El bot podría entonces citar el artículo equivocado. **Hay al menos un caso real en la base:** el Acuerdo 028 de 2024 tiene un fragmento "artículo 20" que en realidad es el texto del Artículo 20 transcrito después de un "quedará así:" de su artículo 7. Ese caso ya ocurría con el patrón anterior, porque el texto citado está en mayúsculas; el ajuste amplía el riesgo a las normas con "Artículo" en mayúscula inicial. Solo se buscó el patrón "quedará así:" al final de un fragmento, así que puede haber más casos con otras fórmulas.
- Aprobamos volver a ingerir, aunque reemplaza las filas de cada norma en `normativa.db`.

**Archivos modificados:** `ingestion/parse.py` (`RE_ARTICULO` y su comentario), `tests/test_parse.py` (2 pruebas nuevas), `docs/prompts/2026-12-03_importacion-y-re-articulo.md` (nuevo). Datos no versionados: se llenaron `data/cache/` (30 archivos `doc_*.html`) y `data/normativa.db` (30 documentos, 447 fragmentos). No se borró ningún archivo. Sin commit.

**Resultado:** funcionó a medias. `python -m pytest -q` da **29 pasadas y 1 fallida**. Antes de llenar la base, las 5 de `test_retriever.py` daban error por la base vacía; ahora corren contra los datos reales y 4 pasan. La que falla es `test_recupera_articulo_de_cancelacion`: el Artículo 15 del Acuerdo 008 ("Cancelación de asignaturas") sale 4.º y la prueba exige que esté entre los 3 primeros. Por delante quedan los artículos 4 y 8 del Acuerdo 340 de 2020 y el 2 del Acuerdo 001 de 2022, que ya estaban en la base antes del ajuste. Ya fallaba antes de reingerir, así que no la causa este cambio. Lo más probable es que influya el embedding por hash (no semántico), pero no se comprobó.

Pendientes:
- Epígrafe mal extraído del Acuerdo 033 de 2008 (*"por el artículo 4 del Acuerdo 9 de 2024…"*) y del Acuerdo 355 de 2021 (*"por la Vicerrectoría Académica, mediante concepto…"*). `extraer_epigrafe` toma una nota en vez del "Por el cual…".
- Vigencia del Acuerdo 033 de 2008: sale "derogada" por una nota que cita el Acuerdo 9 de 2024, que no está en el SEED. Hay que verificarlo contra la fuente.
- Texto citado tomado como artículo propio (caso confirmado: Acuerdo 028 de 2024, "artículo 20"). Habría que detectar los bloques transcritos después de "quedará así:" o entre comillas y no partirlos como artículos.
- `test_recupera_articulo_de_cancelacion` fallando.
- No se probó el bot en el navegador con los datos nuevos.
