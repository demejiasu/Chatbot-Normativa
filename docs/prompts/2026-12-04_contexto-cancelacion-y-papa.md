# Qué contexto recibió Claude en dos preguntas reales · 2026-12-04 · Sneyder

**Objetivo:** revisar qué fragmentos le pasó el retriever a Claude en dos preguntas que dieron respuestas problemáticas, y verificar contra la norma el error de los créditos mínimos. Solo diagnóstico: sin modificar el repositorio ni `data/normativa.db`, y sin llamar a la API de Claude.

**Prompt (textual):**
> Probé /chat con la clave activa. Sin modificar archivos del repositorio ni data/normativa.db, para estas dos preguntas muéstrame los fragmentos que el retriever le pasó a Claude (norma, artículo, estado de vigencia y las primeras líneas):
> 1. "¿Cómo cancelo una asignatura y hasta cuándo puedo hacerlo?" La respuesta dijo "mínimo 3 créditos" citando los artículos 9 y 15 del Acuerdo 008, pero el 9 es para posgrado y el 10 (10 créditos) para pregrado. Dime si el Artículo 10 llegó al contexto. Además, fuentes solo incluyó el artículo 15 aunque la respuesta citó el 9: explica por qué.
> 2. "¿Qué pasa si mi PAPA queda por debajo de 3.0?" Respondió pidiendo datos, con fuentes vacías, y mencionó normas de 2020-2 y 2021. Dime qué fragmentos recibió y si la regla general vigente estaba en la base.
> No llames a la API de Claude, usa solo el retriever. Separa lo comprobado de lo supuesto. Crea la entrada de bitácora con las dos preguntas, las respuestas reales y el error de los créditos verificado contra la norma. No hagas commit.

**Qué hizo Claude Code:**
- Copió `data/normativa.db` al scratchpad y trabajó solo sobre la copia.
- Leyó las respuestas reales de la tabla `mensajes`. Cada respuesta del asistente guarda sus `fuentes` y los `fragmentos_usados`.
- Reconstruyó el contexto con `retriever.recuperar(pregunta, ambito="sede_manizales")`. **Los ids coinciden exactamente con los guardados**, así que este es el contexto que recibió Claude.
- Pasó la respuesta real por `validar_atribucion()`, que es una función local y no llama a la API.

## Pregunta 1: "¿Cómo cancelo una asignatura y hasta cuándo puedo hacerlo?"

Hay 9 sesiones con esta pregunta. Las primeras 8 (msg 2 a msg 18) respondieron "Hubo un problema al generar la respuesta…" porque la clave de API no era válida (ver `2026-12-03_error-api-claude-y-logging.md`). La respuesta con la clave activa es la del msg 20.

**Respuesta real (msg 20):**
> Te cuento cómo funciona la cancelación de asignaturas:
>
> **Plazo general:**
> Puedes cancelar asignaturas **libremente, sin requisito alguno, antes de completarse el 50% del período académico** (Acuerdo 008 de 2008 del CSU, artículo 15).
>
> **Después del 50%:**
> Una vez pasado ese punto, el Consejo de Facultad puede autorizar cancelaciones, pero debes presentar una solicitud justificada (Acuerdo 008 de 2008 del CSU, artículo 15, parágrafo 1).
>
> **Importante:**
> Cuando canceles, tienes que mantener inscritas al menos **3 créditos mínimo** en el semestre (Acuerdo 008 de 2008 del CSU, artículos 9 y 15, parágrafo 2). Esto significa que no puedes cancelar todas tus asignaturas; si lo necesitas, habría que evaluar si es caso de **cancelación de período académico** (que es diferente y requiere causas como fuerza mayor).
>
> **¿En qué momento estás del semestre?** Eso es importante para saber si aún estás en el plazo libre o si necesitarías solicitar autorización al Consejo de Facultad.

Fuentes devueltas: solo Acuerdo 008 de 2008, artículo 15.

**Fragmentos que recibió Claude:**

| # | Norma | Art | Vigencia | Primeras líneas |
|---|---|---|---|---|
| 1 | Acuerdo 001 de 2022 CSU | 2 | modificada | "Créditos cursados, calificaciones y cancelación automática de asignaturas… periodo académico 2022-1S…" |
| 2 | Acuerdo 340 de 2020 CSU | 4 | modificada | "Créditos cursados, calificaciones y cancelación automática… primer período del año 2021…" |
| 3 | Acuerdo 340 de 2020 CSU | 8 | modificada | "Cancelaciones de asignaturas. Autorizar excepción a los artículos 15 y 16 del Acuerdo 8 de 2008…" |
| 4 | Acuerdo 008 de 2008 CSU | 15 | modificada | "Cancelación de asignaturas. Los estudiantes podrán cancelar asignaturas libremente… antes de completarse el cincuenta por ciento (50%)…" |
| 5 | Resolución 011 de 2025 VRA | 13 | vigente | "Modificado por el artículo 1 de la Resolución 23 de 2026… El aspirante admitido deberá hacer uso del derecho de matrícula inicial…" |
| 6 | Acuerdo 008 de 2008 CSU | 18 | modificada | "Cancelación del período académico. En casos de fuerza mayor…" |
| 7 | Acuerdo 340 de 2020 CSU | 15 | modificada | *(expansión)* "Las asignaturas que quedaron abiertas en el período académico 2020-2…" |
| 8 | Acuerdo 008 de 2008 CSU | **9** | modificada | *(expansión)* "…los estudiantes o admitidos a un programa de **posgrado** deberán inscribir… **tres (3) créditos** como mínimo." |
| 9 | Resolución 011 de 2025 VRA | 1 | vigente | *(expansión)* "El proceso de admisión de aspirantes iniciará con la publicación de la convocatoria…" |

**El error de los créditos, verificado contra la norma (texto del Acuerdo 008 de 2008 en la base):**
- **Art 9:** "En cada período académico los estudiantes o admitidos a un programa de **posgrado** deberán inscribir asignaturas o actividades académicas que sumen **tres (3) créditos** como mínimo."
- **Art 10:** "En cada período académico los estudiantes o admitidos a un programa de **pregrado** deberán inscribir asignaturas que sumen **diez (10) créditos** como mínimo." Tiene un parágrafo: los Consejos de Facultad pueden autorizar menos créditos, previa solicitud justificada.
- **Art 15, parágrafo 2:** "Los estudiantes que cancelen asignaturas deben mantener inscritas al menos las asignaturas o actividades académicas con el número mínimo de créditos establecidos en los **Artículos 9 y 10** de este estatuto."
- **Conclusión:** la respuesta generalizó a todos los estudiantes el mínimo de posgrado (3 créditos). Para pregrado el mínimo general es 10 créditos (art 10), y el bot no preguntó el nivel.
- **Matiz:** la nota de vigencia del art 10 en la base dice que fue exceptuado, junto con su parágrafo, "únicamente para el segundo período académico de 2026" por la Resolución 30 de 2026 de la Comisión Delegataria, y antes para otros periodos. Esa resolución no está en la base, así que no se sabe qué mínimo aplica en 2026-2.

## Pregunta 2: "¿Qué pasa si mi PAPA queda por debajo de 3.0?"

Hay dos sesiones con esta pregunta y **el mismo contexto** (mismos ids).

**Respuesta real (msg 22), fuentes: Acuerdo 340 de 2020, art 4:**
> Eso depende de si eres estudiante de **pregrado o posgrado**, y de **cuándo cursaste las asignaturas** que afectaron tu PAPA. Cuéntame:
>
> - ¿Qué nivel estás cursando (pregrado o posgrado)?
> - ¿En qué período académico obtuviste las calificaciones bajas?
>
> Con esa info te explico qué dice la norma en tu caso.
>
> Lo que sí te adelanto: hay situaciones especiales. Por ejemplo, si estudiaste en el primer período de 2021 y reprobaste asignaturas, esas **no se cuentan para el cálculo del PAPA** (Acuerdo 340 de 2020 del CSU, artículo 4). Pero necesito saber tu contexto para darte la respuesta completa.

**Respuesta real (msg 24), fuentes vacías:**
> Esa es una pregunta importante, pero la respuesta depende de varios datos que me faltan:
>
> - ¿Eres estudiante de **pregrado o posgrado**?
> - ¿En qué **período académico** te quedó el PAPA bajo 3.0? (porque hay normas especiales para 2020-2 y 2021)
> - ¿Ya has cursado varios semestres o es tu **primer período académico**?
>
> Con esa info podré decirte exactamente qué dice la norma sobre tu situación. Los fragmentos que tengo tratan casos específicos (estudiantes en nivelación, primer semestre, período 2021) y necesito saber en cuál encajas para orientarte bien.
>
> ¿Me das esos datos?

**Fragmentos que recibió Claude:**

| # | Norma | Art | Vigencia | Primeras líneas |
|---|---|---|---|---|
| 1 | Acuerdo 340 de 2020 CSU | 15 | modificada | "Las asignaturas que quedaron abiertas en el período académico 2020-2…" |
| 2 | Resolución 037 de 2010 Rectoría | 5 | modificada | "Los Cursos Nivelatorios serán calificados… formarán parte del Promedio Aritmético Ponderado Acumulado (PAPA)…" |
| 3 | Resolución 035 de 2014 VRA | 9 | modificada | "Características de los componentes del examen de admisión… posgrado…" |
| 4 | Acuerdo 037 de 2009 CSU | 1 | **derogada** | "Adicionar transitoriamente un parágrafo al artículo 44 del Acuerdo 008 de 2008…" |
| 5 | Acuerdo 340 de 2020 CSU | 4 | modificada | "Créditos cursados, calificaciones y cancelación automática… primer período del año 2021…" |
| 6 | Acuerdo 070 de 2009 Consejo Académico | 3 | modificada | "…la Secretaría de cada Facultad expedirá… un listado ordenado… de los Promedios Aritméticos Ponderados Acumulados…" |
| 7 | Resolución 035 de 2014 VRA | 3 | modificada | *(expansión)* "Reglamentación específica…" |

**¿Estaba la regla general en la base? Sí, pero no llegó al contexto.**
- **Pregrado:** el Acuerdo 008 de 2008, art 44, numeral 3, dice que se pierde la calidad de estudiante por "Presentar un Promedio Aritmético Ponderado Acumulado menor que tres punto cero (3.0)".
- **Posgrado:** el art 45, numeral 3, pone el umbral en 3.5.
- **El cálculo del PAPA:** está en el art 42, modificado por el Acuerdo 040 de 2012.

## Lo comprobado
1. **El Artículo 10 no llegó al contexto, y la expansión ni siquiera lo pidió.** Las referencias que se guardaron del art 15 son `['9']`. La regex de referencias cruzadas (`RE_REF_CRUZADA` en `ingestion/parse.py`) solo captura el primer número después de "Artículos": sobre "Artículos 9 y 10" devuelve `['9']`. El recorte de la expansión a 3 fragmentos (`extra[:top_k // 2]`) no influyó, porque solo había 3 pedidos.
2. **Por qué `fuentes` solo trae el artículo 15.** La regex de `validar_atribucion()` es `[Aa]rt[íi]culo\s+(\d+)` y exige un espacio justo después de "artículo". En el plural "artículos 9 y 15" eso no se cumple, así que sobre la respuesta real devuelve `['15', '15']`, que salen de las dos citas en singular. El 9 nunca se validó ni se listó, aunque sí estaba en el contexto por la expansión.
3. **El hueco permite citas sin respaldo.** Una respuesta que solo cite en plural pasa la validación aunque los artículos no existan: `validar_atribucion("…(Acuerdo 008 de 2008, artículos 99 y 100).", …)` devuelve `(True, [])`. Con "artículo 99", en singular, devuelve `(False, [])`.
4. **Por qué el art 44 no entró en la pregunta del PAPA.** La consulta léxica quedó como `pasa* OR papa* OR queda* OR debajo* OR "3" OR "0"`, porque "3.0" se parte en "3" y "0". El art 44 no contiene "PAPA" ni "debajo": dice "Promedio Aritmético Ponderado Acumulado menor que tres punto cero (3.0)". Queda en el **puesto léxico 25**, con |bm25| 4.29, debajo del umbral 4.36 (0.35 × 12.47) y fuera de los 12 primeros, y en el **puesto vectorial 268 de 447**. En cambio, la Resolución 037 de 2010 art 5 sí usa la sigla "(PAPA)" y quedó primera.
5. **El contexto de la pregunta 2 tenía normas de excepción.** Incluía normas transitorias de 2020-2 y 2021, una derogada (Acuerdo 037 de 2009) y fragmentos de otros temas (examen de admisión de posgrado). Eso coincide con lo que dijo la respuesta del msg 24.

## Lo supuesto (no comprobado)
- **Por qué Claude dijo "3 créditos":** probablemente porque el art 9 era el único con un número de créditos en el contexto, y no notó que es de posgrado. No se puede verificar sin repetir la llamada.
- **Si el art 10 hubiera llegado al contexto, la respuesta habría distinguido pregrado y posgrado o habría preguntado el nivel.** Es plausible, pero no se probó.
- **Un embedding semántico habría acercado "PAPA … debajo de 3.0" al texto del art 44.** Es plausible por el desajuste de vocabulario (sigla contra nombre completo, "debajo" contra "menor que"), pero no se midió.

**Qué revisamos o corregimos nosotros:**
- Verificamos la respuesta contra el texto oficial de los arts 9, 10 y 15 del 008 y encontramos el error de 3 vs 10 créditos.
- Pedimos revisar los fragmentos reales antes de cambiar código.
- Detectamos que el validador de citas dejaba pasar citas en plural sin verificarlas.

**Archivos modificados:** `docs/prompts/2026-12-04_contexto-cancelacion-y-papa.md` (nuevo). No se modificó código, pruebas, `CLAUDE.md` ni `data/normativa.db`. No se llamó a la API de Claude. Sin commit.

**Resultado:** funcionó, como diagnóstico. Quedan problemas sin corregir:
- `RE_REF_CRUZADA` solo toma el primer número en "Artículos 9 y 10", así que la expansión pierde artículos.
- `validar_atribucion()` ignora las citas en plural, tanto para listar fuentes como para bloquear citas sin respaldo.
- La búsqueda no relaciona "PAPA" con "Promedio Aritmético Ponderado Acumulado" (falta una expansión de siglas o un embedding semántico), y "3.0" se parte en "3" y "0".
- El bot dio un dato de posgrado como regla general sin preguntar el nivel.
- La Resolución 30 de 2026, que exceptúa el art 10 en 2026-2, no está en la base.
