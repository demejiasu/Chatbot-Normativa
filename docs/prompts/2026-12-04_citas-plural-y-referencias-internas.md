# Citas en plural y referencias cruzadas solo internas · 2026-12-04 · Sneyder

**Objetivo:** corregir los dos fallos del diagnóstico `2026-12-04_contexto-cancelacion-y-papa.md`:
1. La expansión de contexto no traía el Artículo 10 porque la regex de referencias cruzadas solo tomaba el primer número de "Artículos 9 y 10".
2. `validar_atribucion()` ignoraba las citas en plural, así que "artículos 99 y 100" pasaba como válido.

**Prompt (textual):**

Ronda 1:
> Sí, propón el diff de los dos arreglos sin aplicarlo: (1) RE_REF_CRUZADA debe capturar todos los números en "Artículos 9 y 10", "artículos 9, 10 y 11" y "arts. 9 y 10"; (2) validar_atribucion() debe reconocer citas en plural y validar cada artículo por separado. Una cita en plural con un artículo inexistente debe fallar como falla hoy una cita singular. Agrega pruebas para esos casos, incluido "artículos 99 y 100". No toques el retriever ni las siglas del PAPA todavía. Muéstrame el diff antes de aplicar.

Ronda 2:
> Opción 2. Agrega el filtro solo en parse.py: descarta las referencias seguidas de "del Acuerdo", "de la Resolución", ", Acuerdo" o similares, pero conserva las internas ("de este estatuto", "del presente Acuerdo"). La R035 art 18, que es ambigua, déjala como está y anótala. Agrega pruebas para un caso externo (340 art 8), uno interno (008 art 15 → 9 y 10) y uno con nota del tipo "arts. 1 a 9, Acuerdo CA 070 de 2009". Los rangos ("1 a 9") no los resuelvas: anótalos como pendiente. Aplica, corre python -m pytest -q, vuelve a ingerir y confirma que el art 15 del 008 tiene las referencias 9 y 10 y que el art 8 del 340 ya no tiene la 15 ni la 16. Crea la bitácora con las tres opciones y por qué elegimos la 2. No hagas commit.

**Qué hizo Claude Code:**
- **Nuevo `app/citas.py`.** Tiene `RE_CITA_ARTICULOS` y `articulos_citados()`, que reconocen "artículo 15", "Artículos 9 y 10", "artículos 9, 10 y 11" y "arts. 9 y 10". La lista de números termina en la primera palabra que no sea un número, "," o "y"/"e", así que en "artículos 9 y 15, parágrafo 2" toma `[9, 15]`. Lo comparten la ingesta y el agente, para que los dos entiendan igual una cita.
- **`app/agent.py`.** `validar_atribucion()` usa `articulos_citados()`. El resto de la función no cambió: ya validaba cada número por separado y marcaba fallo si alguno no estaba en el contexto. Por eso una cita en plural con un artículo inexistente ahora falla igual que una singular.
- **`ingestion/parse.py`.**
  - Se eliminó `RE_REF_CRUZADA`.
  - Nueva función `referencias_internas()`. Descarta una cita si justo después viene otra norma, detectada con `RE_NORMA_EXTERNA`: "del Acuerdo", "de la Resolución", ", Acuerdo CA…", "del Decreto", "Ley" o "Circular". Conserva las internas ("de este estatuto", "del presente Acuerdo", "de la presente Resolución"), porque no casan con ese patrón.
  - Para reconocer las notas del tipo "arts. 1 a 9, Acuerdo CA 070", el patrón salta un " a N" opcional antes de buscar la norma. **No resuelve el rango**: no genera los números del 2 al 8.
- **Pruebas nuevas:**
  - **`tests/test_citas.py` (nuevo):** los formatos pedidos, "artículos 99 y 100", mayúsculas, "articulo" sin tilde y el corte de la lista antes del parágrafo y del número o año de la norma.
  - **`tests/test_parse.py`:**
    - Interno: 008 art 15 → {9, 10}.
    - Listas y "arts." internos.
    - Externo: 340 art 8 → ninguna.
    - Nota con rango: "arts. 1 a 9, Acuerdo CA 070 de 2009" → ninguna.
    - Mixto: solo se conserva la interna.
  - **`tests/test_agent.py`:**
    - El plural válido ("artículos 14 y 16", "arts. 14 y 16") lista las dos fuentes.
    - "artículos 99 y 100" → `(False, [])`. Antes daba `(True, [])`.
    - "artículos 14 y 99" da el mismo resultado que "artículo 14 y el artículo 99".
- **Verificación previa** en una copia del código: con el código anterior fallaban las pruebas nuevas que reproducen los dos fallos, y con la propuesta pasan todas.

**Las tres opciones que se evaluaron.** Con solo el arreglo de la regex, la simulación sobre los 30 documentos daba 21 referencias nuevas en 17 artículos. La mayoría apuntaba a **otra norma**: 9 llevaban "del Acuerdo…" o "de la Resolución…" justo después, y 5 eran notas del 008 del tipo "arts. 1 a 9, Acuerdo CA 070 de 2009". Solo 5 eran internas y hubo una ambigua. Como la expansión busca la referencia **dentro de la misma norma**, una referencia externa trae un artículo equivocado.
1. **Aplicar tal cual.** Se ganaban las referencias en plural, pero se sumaban unas 14 externas que traerían artículos equivocados.
2. **Agregar un filtro solo en `parse.py`** que descarte las referencias seguidas de otra norma y conserve las internas.
3. **Aplicar solo el arreglo del validador** y dejar las referencias para después.

**Por qué elegimos la 2:**
- **Resuelve el caso que motivó el cambio:** el art 10 llega al contexto.
- **No suma referencias equivocadas, y además corrige las que ya había.** Por ejemplo, el art 15 del 340 llegaba al contexto de la pregunta sobre cancelación por el "artículos 15 y 16 del Acuerdo 8" de su art 8, y no tenía relación con la pregunta.
- **Toca solo la ingesta.** El validador sigue aceptando citas con "del Acuerdo 008", que es justamente el formato correcto en las respuestas.
- La opción 1 empeoraba un problema que ya existía. La 3 dejaba sin resolver la mitad del diagnóstico.

**Efecto sobre los datos reales:**
- **Simulación antes de aplicar:** el filtro agrega 7 referencias y descarta 59 en 56 artículos. De las citas descartadas, 73 van seguidas de "Acuerdo", 12 de "Resolución" y 2 de una norma sin número reconocible.
- **No se pierden referencias propias.** Se buscaron autocitas (la norma citada es la misma que se parte): las 9 que aparecieron son notas de vigencia en las que un artículo se cita a sí mismo ("exceptuó el artículo 10 del Acuerdo 008"), y esas ya se excluían porque se resta el propio número.
- **Después de reingerir** (`python -m ingestion.run`): 30 documentos, sin duplicados, y 447 fragmentos.
  - **008 art 15:** referencias `['10', '9']` ✔
  - **340 art 8:** referencias `[]` ✔ (antes `['15']`; la 16 nunca llegó a guardarse)
  - **R035 art 18 (ambigua, sin tratamiento especial):** `['10', '13', '21']`. Antes era `['10']`. El texto es "artículos 10, 13 y 21 ." sin una norma reconocible después, así que el filtro la deja como interna. **No se verificó si se refiere a la misma resolución.**
- **Contexto real de la pregunta 1** ("¿Cómo cancelo una asignatura y hasta cuándo puedo hacerlo?"), consultado solo con el retriever, sin llamar a Claude: ahora llegan por expansión el **art 9 y el art 10 del 008**, este último en sus dos fragmentos. El art 15 del 340 y el art 1 de la Resolución 011 de 2025, que no tenían relación con la pregunta, ya no entran.
- **Validador sobre la respuesta real del msg 20:** `fuentes` pasa a listar el art 15 y el art 9. Las respuestas de los msg 22 y 24 no cambian.

**Qué revisamos o corregimos nosotros:** (lo completa el equipo)

**Archivos modificados:** `app/citas.py` (nuevo), `app/agent.py`, `ingestion/parse.py`, `tests/test_citas.py` (nuevo), `tests/test_agent.py`, `tests/test_parse.py`, `docs/prompts/2026-12-04_citas-plural-y-referencias-internas.md` (nuevo). Datos no versionados: se volvió a ingerir `data/normativa.db`. Sin commit.

**Resultado:** funcionó. `python -m pytest -q` da 53 pasadas y 1 fallida. La fallida es `test_recupera_articulo_de_cancelacion`, un pendiente anterior: el ranking no cambió porque no se tocó el retriever. Pendiente:
- **Rangos de artículos** ("arts. 1 a 9", "artículos 10 a 17"). No se resuelven: hoy solo se reconoce el primer número, y aquí se descarta porque la cita apunta a otra norma. Si aparece un rango interno, se perderían los números intermedios.
- **R035 art 18, cita ambigua:** "artículos 10, 13 y 21" sin una norma después. Hay que revisar si se refiere a la misma resolución.
- **Referencias externas descartadas:** no se resuelven hacia la otra norma. Se podría usar el grafo de relaciones para traer, por ejemplo, el art 15 del 008 cuando el 340 lo exceptúa.
- **Auditoría rota al reingerir:** los `fragmentos_usados` de los mensajes guardados quedan huérfanos. Los 14 ids citados en los 24 mensajes ya no existen (los fragmentos ahora tienen ids del 717 al 1163). Esto no lo causa este cambio, pero conviene guardar en los mensajes un identificador estable (norma + artículo) o versionar el corpus.
- **No se probó `/chat` contra Claude** con el contexto nuevo.
