# Diagnóstico: el Artículo 15 del Acuerdo 008 sale 4.º en la búsqueda · 2026-12-03 · Sneyder

**Objetivo:** entender por qué falla `test_recupera_articulo_de_cancelacion`. El Artículo 15 del Acuerdo 008 de 2008 ("Cancelación de asignaturas") sale 4.º para "¿Cómo cancelo una asignatura?" y la prueba exige que esté entre los 3 primeros. Solo diagnóstico: sin modificar el repositorio, la base ni la prueba.

**Prompt (textual):**
> La prueba test_recupera_articulo_de_cancelacion falla: el Artículo 15 del Acuerdo 008 de 2008 ("Cancelación de asignaturas") sale 4.º y la prueba exige top 3. Sin modificar archivos del repositorio ni la base, investiga por qué. Muéstrame los 5 primeros resultados del retriever para esa consulta, con norma, artículo, las primeras líneas del texto y el puntaje de cada componente de la búsqueda híbrida (texto y embedding). Dime si los que quedan por delante también tratan la cancelación de asignaturas (por ejemplo, porque modifican ese artículo) o si son ruido. Separa lo que comprobaste de lo que supones. No cambies la prueba.

**Qué hizo Claude Code:**
- Leyó `app/retriever.py`, `app/db.py` y `app/embeddings.py`. `recuperar()` funciona así:
  1. Toma los 12 mejores fragmentos de la búsqueda vectorial (coseno sobre el embedding por hash) y los 12 mejores de la léxica (FTS5/BM25), que además descarta los que no llegan al 35 % del mejor puntaje.
  2. Los combina con RRF ponderado: cada fragmento suma `peso / (60 + puesto)` por cada lista en la que aparece, con peso 1 para la vectorial y 3 para la léxica.
- Calculó cada componente con scripts en el scratchpad, sobre una **copia** de `data/normativa.db`. Ni la base real ni la prueba se modificaron.

Consulta: "¿Cómo cancelo una asignatura?". La búsqueda léxica la convierte en `cancel* OR asigna*`. Fusión = 3/(60 + puesto léxico) + 1/(60 + puesto vectorial).

| # | Norma · artículo | Primeras líneas | Léxico (BM25) | Vector (coseno) | Fusión |
|---|---|---|---|---|---|
| 1 | Acuerdo 340 de 2020 · art 4 | "Créditos cursados, calificaciones y cancelación automática de asignaturas. Únicamente se tendrán como créditos cursados… en el primer período del año 2021…" | puesto 5, \|bm25\| 4.947 → 0.04615 | puesto 5, 0.1705 → 0.01538 | **0.06154** |
| 2 | Acuerdo 340 de 2020 · art 8 | "Cancelaciones de asignaturas. Autorizar excepción a los artículos 15 y 16 del Acuerdo 8 de 2008… hasta la octava semana del primer periodo académico de 2021" | puesto 1, 6.552 → 0.04918 | fuera del top 12 → 0 | 0.04918 |
| 3 | Acuerdo 001 de 2022 · art 2 | "Créditos cursados, calificaciones y cancelación automática de asignaturas. Las asignaturas… en el periodo académico 2022-1S que obtengan una calificación menor a 3.0…" | puesto 2, 6.434 → 0.04839 | fuera del top 12 → 0 | 0.04839 |
| **4** | **Acuerdo 008 de 2008 · art 15** | "Cancelación de asignaturas. Los estudiantes podrán cancelar asignaturas libremente, sin requisito alguno, antes de completarse el cincuenta por ciento (50%)…" | puesto 3, 5.549 → 0.04762 | **puesto 237 de 447**, 0.0655 → 0 | 0.04762 |
| 5 | Acuerdo 008 de 2008 · art 18 | "Cancelación del período académico. En casos de fuerza mayor…" | puesto 4, 5.230 → 0.04688 | fuera del top 12 → 0 | 0.04688 |

**Lo comprobado:**
1. **Por qué queda 4.º.** Solo con la búsqueda léxica, el Artículo 15 quedaría 3.º. Lo desplaza el art 4 del Acuerdo 340 de 2020, que es 5.º en la lista léxica pero también 5.º en la vectorial: ese aporte (0.01538) lo sube al 1.º lugar. Sin él tendría 0.04615 y quedaría debajo del Artículo 15 (0.04762).
2. **El embedding no ayuda al Artículo 15.** En la lista vectorial queda en el puesto 237 de 447, a mitad de tabla, con coseno 0.0655.
3. **La lista vectorial es mayormente ruido para esta pregunta.** Los primeros puestos son los artículos 21, 25, 29, 33, 22 y 27 del 008 (desarrollo de actividades, evaluaciones, pruebas de validación), el art 1 del 033 (agentes), los arts 12 y 6 del 044 (representación estudiantil, deberes) y el art 8 de la Resolución 035 de 2014 (examen de admisión). El único de los 12 que trata el tema es el art 4 del 340.
4. **En la lista léxica hay dos fragmentos por encima del Artículo 15.** El Artículo 15 tiene más coincidencias que ellos, pero también es más largo (conteo de palabras):

   | Fragmento | Palabras | `cancel*` | `asigna*` |
   |---|---|---|---|
   | 340 art 8 | 71 | 2 | 2 |
   | 001/2022 art 2 | 133 | 3 | 3 |
   | 008 art 15 | 298 | 4 | 4 |
   | Promedio del corpus | 103.6 | | |

   Casi la mitad del texto del Artículo 15 son notas de vigencia: excepciones de la Comisión Delegataria y del CSU para 2020-1, 2020-2, 2023-2, 2025-1 y 2025-2.
5. **De qué tratan los que quedan por delante** (se leyó su texto completo):
   - **340 art 8:** sí trata la cancelación de asignaturas y hace una excepción a los artículos 15 y 16 del 008, pero **solo para el primer periodo de 2021**: cancelación libre hasta la octava semana, sin descuento de créditos. Es una medida transitoria.
   - **340 art 4 y 001/2022 art 2:** tratan otra cosa. Es la *cancelación automática* que hace la DNINFOA de las asignaturas con nota menor a 3.0, **solo en 2021-1 y 2022-1S**. Comparten vocabulario con la pregunta, pero no explican cómo cancela un estudiante.
6. **Cómo quedó la vigencia del 340 en la base:** figura como "modificada", por sus relaciones con el Acuerdo 056 de 2012 y el 354 de 2021. Nada en la base indica que sus medidas eran solo para un periodo. El Acuerdo 001 de 2022 también figura como "modificada".

**Lo supuesto (no comprobado):**
- **BM25 castiga al Artículo 15 por su longitud.** Es lo que predice la normalización por longitud de BM25, porque los términos de la consulta son los mismos y el Artículo 15 tiene más coincidencias. No se recalculó la fórmula término a término.
- **El embedding por hash diluye el Artículo 15.** Se supone que las notas de vigencia, más el título y el epígrafe que se agregan al texto al calcular el embedding, lo diluyen. No se aisló ese efecto.
- **Los que quedan por delante no son ruido puro, pero tampoco responden la pregunta.** El 340 art 8 es relevante como excepción histórica al Artículo 15. Los otros dos son de un tema vecino. Los tres son normas transitorias de 2021–2022, y como el modelo de vigencia no distingue "transitoria y ya vencida", el bot podría presentarlas como aplicables hoy.

**Propuestas (no aplicadas):**
1. **Separar las notas de vigencia del texto del artículo** al partir por artículos, para que no alarguen el fragmento ni diluyan el embedding.
2. **Marcar como vencidas las normas transitorias** ("únicamente para el primer período de 2021") en el modelo de vigencia, o bajarles el puntaje.
3. **Reemplazar el embedding por hash por uno semántico.** Ya era un pendiente de `CLAUDE.md` y probablemente sea la causa de fondo de que el componente vectorial no aporte.

**Qué revisamos o corregimos nosotros:** (lo completa el equipo)

**Archivos modificados:** `docs/prompts/2026-12-03_diagnostico-ranking-cancelacion.md` (nuevo) y `CLAUDE.md` (nuevo pendiente sobre las normas transitorias de 2021–2022). El diagnóstico no modificó código, pruebas ni la base. Sin commit.

**Resultado:** funcionó. La causa quedó identificada, pero `test_recupera_articulo_de_cancelacion` **sigue fallando**: no se cambió ni la prueba ni el retriever. Pendiente: decidir cuál de las tres propuestas aplicar y volver a medir con la prueba y con `eval/`.
