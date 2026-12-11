# Top 10 del retriever para cancelación y opciones de arreglo · 2026-12-10 · Equipo

**Objetivo:** volver a medir por qué falla `test_recupera_articulo_de_cancelacion` y simular opciones de arreglo dentro del retriever, con su efecto en `eval/preguntas.json`. Solo diagnóstico: sin cambiar código, sin borrar nada y sin commit.

**Prompt (textual):**
> Lee docs/prompts/2026-12-03_diagnostico-ranking-cancelacion.md y 2026-12-04_contexto-cancelacion-y-papa.md. La prueba test_recupera_articulo_de_cancelacion sigue fallando: para "¿Cómo cancelo una asignatura?" el artículo de "Cancelación de asignaturas" no queda entre los 3 primeros. Sin cambiar código todavía, muéstrame los 10 primeros resultados de retriever.recuperar() con su puntaje léxico, su puntaje vectorial y su puntaje final, y en qué posición queda el artículo esperado. Luego propón dos o tres opciones de arreglo dentro del retriever (por ejemplo, darle más peso al título del artículo o normalizar "cancelo"/"cancelación"), con su riesgo para otras preguntas de eval/preguntas.json. No apliques nada, no borres nada y no hagas commit.

**Qué hizo Claude Code:**
- Copió `data/normativa.db` al scratchpad y corrió todo sobre la copia (`DB_PATH` apuntando a ella). La base real no se tocó.
- Reprodujo la fusión de `recuperar()` con `top_k=6` (12 candidatos por lista), que es lo que usa la prueba. `recuperar()` solo devuelve 6 + expansión, así que el top 10 sale de la misma fusión antes de recortar.
- Simuló tres opciones con un script en el scratchpad. Para la opción A creó una tabla FTS de prueba (`diag_fts`) **en la copia**.

## Top 10 para "¿Cómo cancelo una asignatura?"

Consulta léxica: `cancel* OR asigna*`. Fusión = 3/(60 + puesto léxico) + 1/(60 + puesto vectorial).

| # | Norma · art | Léxico (puesto, \|bm25\|) | Vectorial (puesto, coseno) | Final |
|---|---|---|---|---|
| 1 | Acuerdo 340/2020 · 4 | 5, 4.947 | 5, 0.1705 | 0.06154 |
| 2 | Acuerdo 340/2020 · 8 | 1, 6.552 | — | 0.04918 |
| 3 | Acuerdo 001/2022 · 2 | 2, 6.434 | — | 0.04839 |
| **4** | **Acuerdo 008/2008 · 15** | 3, 5.549 | — (puesto 237/447, 0.0655) | **0.04762** |
| 5 | Acuerdo 008/2008 · 18 | 4, 5.230 | — | 0.04688 |
| 6 | Acuerdo 340/2020 · 12 | 6, 4.760 | — | 0.04545 |
| 7 | Acuerdo 001/2022 · 10 | 7, 4.760 | — | 0.04478 |
| 8 | Acuerdo 008/2008 · 16 | 8, 4.450 | — | 0.04412 |
| 9 | Acuerdo 001/2022 · 8 | 9, 4.308 | — | 0.04348 |
| 10 | Acuerdo 340/2020 · 10 | 10, 4.105 | — | 0.04286 |

El artículo esperado queda **4.º**, igual que el 2026-12-03. `recuperar()` devuelve esos 6 primeros más la expansión: 008 art 9, art 10 y art 10 otra vez (el art 10 llega duplicado).

## Lo comprobado
1. **La normalización "cancelo" → "cancelación" ya existe.** `_consulta_fts` convierte "cancelo" en `cancel*`, y el art 15 es 3.º en la lista léxica. No es la causa.
2. **Solo un fragmento del top 10 recibe aporte vectorial:** el 340 art 4, que pasa del 5.º léxico al 1.º final. Del 2 al 10 el orden es puramente léxico.
3. **Opción A (título del artículo con más peso, FTS de 2 columnas, peso 3 o 5 al título):** el objetivo pasa al 3.º, con margen 0.04839 vs 0.04688. El 340 art 8 baja porque su texto empieza por una nota ("Texto original subrayado fue…") y no por el título. Solo 191 de 447 fragmentos tienen un título corto detectable.
4. **Opción B (bajar el peso vectorial):** con 0.5 el objetivo sigue 4.º. Con 0 queda 3.º, pero cambia el top 6 de varias preguntas de eval (créditos: 3 de 6 iguales; calificaciones, reingreso, promedio y cambio de programa: 4 de 6).
5. **Opción C (penalizar ×0.5 los fragmentos con "únicamente para el … período"):** el objetivo **baja al 9.º**, porque las notas de vigencia del propio art 15 contienen "únicamente para el primer período académico de 2020 (2020-1)".
6. **`eval.run_eval` no distingue estas variantes:** las cinco dan 15/15 con el top 6 sin expansión. Ese criterio solo busca una palabra del tema en cualquier fragmento.
7. **Efectos de A en otras preguntas de eval:**
   - "¿Cuándo pierdo la calidad de estudiante?": sube el 008 art 44 ("Pérdida de la calidad de estudiante") al top 3. Es una mejora.
   - "¿Cuántos créditos debo inscribir?": el 001/2022 art 5, transitorio, pasa por encima del 008 art 11.
   - "Homologación" y "derechos y deberes": cambian 1 o 2 fragmentos del top 6.

## Lo supuesto (no comprobado)
- Que la opción A se pueda aplicar igual en `db.py` sin reingesta. Hay que recrear `fragmentos_fts` con dos columnas o agregar una tabla nueva, y eso exige reconstruir el índice (no se borra nada de `data/`).
- Que el título se extraiga bien en producción. La regex del script es heurística; lo correcto sería guardarlo en `parse.py`.

## Opciones propuestas (no aplicadas)
| Opción | Efecto en la prueba | Riesgo |
|---|---|---|
| A. Título en columna FTS aparte con peso 3 | 4.º → 3.º | Medio-bajo. Solo ayuda al 43 % de fragmentos que tienen título. Sube a la vez los transitorios con títulos parecidos. Exige reconstruir el FTS. |
| B. `PESO_VECTORIAL = 0` | 4.º → 3.º | Medio. Arregla esta prueba por eliminación del vectorial y cambia varias respuestas de eval. Conviene solo como paso temporal hasta tener un embedding semántico. |
| C. Penalizar normas transitorias por texto | 4.º → 9.º | Alto. Castiga artículos vigentes por sus notas de vigencia. Solo serviría si antes se separan las notas del cuerpo (propuesta 1 del 2026-12-03) o si la marca se guarda por norma y no por texto. |

**Qué revisamos o corregimos nosotros:** (lo completa el equipo)

**Archivos modificados:** solo este archivo (nuevo). No se modificó código, pruebas ni `data/normativa.db`. Los scripts y la copia de la base están en el scratchpad de la sesión. Sin commit.

**Resultado:** funcionó, como diagnóstico. `test_recupera_articulo_de_cancelacion` sigue fallando porque no se aplicó ningún cambio. Pendientes:
- Elegir la opción.
- Endurecer `eval` para que mida el puesto del artículo esperado y no solo la presencia de una palabra.
- Revisar por qué la expansión trae el art 10 dos veces.
