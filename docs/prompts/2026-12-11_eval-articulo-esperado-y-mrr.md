# Evaluación por artículo esperado: top 3 y MRR · 2026-12-11 · Equipo

**Objetivo:** que `eval/run_eval.py` distinga entre variantes del retriever. Hasta ahora solo revisaba si aparecía una palabra del tema (todas las variantes del 2026-12-10 daban 15/15). Ahora cada pregunta trae su artículo esperado (norma + número), y la evaluación reporta en qué puesto queda y, en total, los aciertos en el top 3 y el MRR. No se cambió el retriever.

**Prompts (textuales):**

1. Propuesta:
> Lee docs/prompts/2026-12-10_opciones-ranking-cancelacion.md. eval/run_eval.py no distingue entre variantes del retriever porque solo busca una palabra del tema. Propón cómo agregar a cada pregunta de eval/preguntas.json el artículo esperado (norma + número) y haz que run_eval reporte, por pregunta, el puesto de ese artículo en recuperar() y, en total, aciertos en el top 3 y el MRR. Para llenar los artículos esperados, muéstrame tu propuesta pregunta por pregunta con el texto del artículo, para que yo la valide; no los inventes. No cambies el retriever, no borres nada y no hagas commit. Muéstrame el diff antes de aplicar.

2. Aplicación:
> Aplica los cambios con los esperados de la tabla, con estos ajustes: en la #13 no pongas esperados (no hay un artículo que la responda directamente; anótalo como hallazgo); en la #2 deja los dos (028/2024 a14 y 008 a14); en la #9 deja solo 008 a52. Deja db._connect() como está. Corre python -m pytest -q y python -m eval.run_eval, escribe la bitácora con lo que validamos y por qué, y muéstrame el resultado. No hagas commit.

**Qué hizo Claude Code:**
- Buscó artículos candidatos en una **copia** de `data/normativa.db` en el scratchpad (FTS por tema y listado de los artículos del Acuerdo 008 de 2008). Mostró el texto de cada candidato para que el equipo lo validara antes de aplicar nada.
- Probó la propuesta desde el scratchpad sobre la copia de la base y mostró el diff. Después de la validación, la aplicó al repo.
- **Formato:** cada pregunta tiene una lista `esperados` con `{"norma": <título completo de documentos.titulo>, "articulo": "<n>"}`.
  - Se usa el título y no el id porque los ids cambian cuando cada integrante vuelve a hacer la ingesta.
  - Si hay varios esperados, cuenta el primero que aparezca. Si un artículo está en varios fragmentos, cualquiera cuenta.
  - El mismo número de artículo en otra norma no cuenta.
- **`eval/run_eval.py`:**
  - `puesto_esperado()` da el puesto del esperado dentro de la lista que devuelve `recuperar()` con su configuración por defecto (6 resultados más la expansión). Si el esperado no está en esa lista, se reporta "fuera" y aporta 0 al MRR. Si entró solo por la expansión, se marca "(expansión)".
  - `resumen_puestos()` calcula los aciertos en el top 3 y el MRR.
  - `esperados_inexistentes()` avisa si un esperado no existe en la base.
  - Las preguntas sin `esperados` se muestran como "sin esperado" y no cuentan en el MRR.
  - El recall por temas y su umbral del 70 % no cambian.
- **`tests/test_eval.py`:** 6 pruebas de las funciones puras, sin base de datos.

## Esperados validados

Si no se indica otra cosa, la norma es el Acuerdo 008 de 2008 del CSU.

| # | Pregunta | Esperados | Por qué | Puesto hoy |
|---|---|---|---|---|
| 1 | ¿Cómo se adquiere la calidad de estudiante? | 008 a1, a13 | a1: "se adquiere mediante la matrícula inicial". a13: la matrícula inicial es el acto por el que se adquiere. | 1 |
| 2 | ¿Qué pasos sigue la matrícula en cada período? | 028/2024 a14, 008 a14 | Renovación de matrícula (pagar, estar a paz y salvo, inscribir). Quedan los dos: el 008 a14 dice estar exceptuado por el 028/2024, pero es el texto del Estatuto. | 5 |
| 3 | ¿Puedo cancelar una asignatura…? | 008 a15 | Cancelación libre antes del 50 % del período. | 4 |
| 4 | ¿Qué es la reserva de cupo? | 008 a19 | Definición de reserva de cupo. | 1 |
| 5 | ¿Cómo funciona el reingreso? | 008 a46, Res. 012/2014 VRA a1 | La regla (PAPA ≥ 2.7, una única vez) y el trámite de la solicitud. | 1 |
| 6 | ¿Cuándo pierdo la calidad de estudiante? | 008 a44, a45 | Causales en pregrado y en posgrado. | 5 |
| 7 | ¿Qué son las calificaciones y cómo se registran? | 008 a30, a33 | a30: escala de 0.0 a 5.0 y nota aprobatoria de 3.0. a33: la nota definitiva "deberá publicarse en el sistema de información". | fuera |
| 8 | ¿Cómo presento un reclamo sobre una calificación? | 008 a34 | Revisión y reclamo dentro de los 5 días hábiles. | 1 |
| 9 | ¿Qué requisitos existen para grado? | 008 a52 | Es el único que enumera los requisitos. La Res. 047/2018 a2 solo remite al 008, por eso no se incluyó. | fuera |
| 10 | ¿Puedo cambiar de programa o de plan de estudios? | 008 a39, 089/2014 CA a2, a3 | Traslados: la regla del Estatuto, la solicitud y el estudio por el Comité Asesor. | 1 |
| 11 | ¿Qué es el promedio aritmético ponderado? | 008 a42 | Definición y cálculo del PAPA. | 1 |
| 12 | ¿Cuántos créditos debo inscribir por semestre? | 008 a10, a9 | Mínimo de 10 créditos en pregrado y de 3 en posgrado (el error del 2026-12-04). | fuera |
| 13 | ¿Qué pasa si repruebo una asignatura obligatoria? | *(sin esperados)* | Ver hallazgo 1. | — |
| 14 | ¿Cómo se homologan asignaturas de otra institución? | 008 a35 | Homologación por el Consejo de Facultad. | 1 |
| 15 | ¿Qué derechos y deberes tiene un estudiante? | 044/2009 CSU a5, a6 | Artículos de derechos y deberes de los estudiantes. | 6 |

## Resultado de las pruebas (comprobado)
- `python -m pytest -q`: **59 aprobadas y 1 fallida**. La fallida es `test_recupera_articulo_de_cancelacion`, la misma de las bitácoras del 2026-12-03 y el 2026-12-10, porque el retriever no se cambió. Las 6 pruebas nuevas de `tests/test_eval.py` pasan.
- `python -m eval.run_eval`, sobre la base real:
  - Recall por temas: 15/15 (100 %), como antes.
  - Artículo esperado, sobre 14 preguntas: **top 3 en 7 de 14, MRR 0.558**.
  - No hubo ningún AVISO de esperados inexistentes.

## Hallazgos
1. **#13, "¿Qué pasa si repruebo una asignatura obligatoria?":** no hay en la base un artículo que la responda directamente. Lo más cercano es el 008 a42 (las notas de cada vez que se cursa una asignatura cuentan en el PAPA) y el a33 (créditos cursados frente a aprobados). El retriever trae artículos de becas, idiomas, cursos nivelatorios y recibos de pago. La pregunta queda sin esperados hasta que se ingiera una norma que la cubra o se reformule.
2. **Fuera del contexto (puesto 0 en el MRR):**
   - #7: trae normas de cursos nivelatorios en lugar de los arts 30 y 33 del 008.
   - #9: trae la Res. 047/2018, sobre el trámite del grado, en lugar del art 52.
   - #12: trae el art 11 (cupo de créditos) y un máximo transitorio de 2022, pero no los arts 9 ni 10. Es la misma falla que produjo el error de los 3 contra 10 créditos.
3. **Ya hay una línea base para comparar las opciones del 2026-12-10 (A, B y C):** top 3 en 7 de 14 y MRR 0.558.

## Lo supuesto (no comprobado)
- Que el MRR calculado sobre una lista de 6 a 9 resultados sea suficiente para comparar variantes. Si un artículo pasa del puesto 7 al 12, la métrica no lo ve porque en los dos casos queda "fuera".
- Que los esperados validados sean los únicos artículos correctos. Puede haber otros válidos en normas que no se revisaron una por una.

**Qué revisamos o corregimos nosotros:**
- Validamos los esperados pregunta por pregunta, con el texto del artículo a la vista.
- **#13:** sin esperados, porque ningún artículo la responde directamente.
- **#2:** dejamos el 028/2024 a14 y el 008 a14.
- **#9:** dejamos solo el 008 a52 y descartamos la Res. 047/2018 a2, que solo remite al 008.
- Mantuvimos `db._connect()` en `run_eval` en lugar de crear una función pública en `db.py`.

**Archivos modificados:**
- `eval/run_eval.py`
- `eval/preguntas.json`
- `tests/test_eval.py` (nuevo)
- `docs/prompts/2026-12-11_eval-articulo-esperado-y-mrr.md` (nuevo)

No se modificó el retriever, `db.py` ni `data/`. Sin commit.

**Resultado:** funcionó. La evaluación ya distingue variantes del retriever. Sigue pendiente:
- Aplicar y medir las opciones A, B o C del 2026-12-10 contra esta línea base.
- `test_recupera_articulo_de_cancelacion` sigue fallando.
