# Chatbot de normativa estudiantil · UNAL Sede Manizales

## Qué es
Asistente web (RAG) que responde dudas de estudiantes de la Universidad Nacional de Colombia,
Sede Manizales, sobre trámites estudiantiles, citando la norma y el artículo que respaldan cada
respuesta. Es un proyecto de la asignatura Sistemas Inteligentes. Se evalúa también el PROCESO de
Vibe Coding (ver "Bitácora de prompts").

La mascota es **Berraquito** (el barranquero, ave símbolo de Manizales). Siempre se escribe
"Berraquito". "El barranquero" solo se menciona una vez, en el saludo del chat.

## Stack y estructura
- Python 3.11+ con FastAPI. LLM elegible en `.env` con `LLM_PROVIDER`: `ollama` (local,
  `OLLAMA_MODEL`; es el valor por defecto si falta) o `claude` (`ANTHROPIC_API_KEY`,
  `CLAUDE_MODEL`). Cada integrante debe escribirlo explícito en su `.env`.
- `app/`: `main.py` (API), `agent.py` (prompt y validación de citas), `retriever.py` (búsqueda
  híbrida), `db.py` (SQLite + sqlite-vec + FTS5), `embeddings.py`, `config.py`.
- `ingestion/`: `fetch.py`, `parse.py` (divide por artículo), `run.py` (lista SEED de normas),
  `manual.py` (importa normas guardadas a mano).
- `web/`: interfaz en HTML, CSS y JS, sin paso de compilación. Recursos de Berraquito en `web/assets/`.
- `eval/` y `tests/`: evaluación y pruebas. `data/`: base y caché, NO se versiona.
- `plan.md` y `README.md` explican el diseño y las decisiones.

## Comandos (PowerShell en Windows, con el entorno .venv activado)
- Servidor: `python -m uvicorn app.main:app --reload --port 8077`
- Interfaz sin backend: abrir `http://127.0.0.1:8077/?demo=1`
- Pruebas: `python -m pytest -q`
- Ingesta: `python -m ingestion.run`
- Normas pendientes: `python -m ingestion.manual --enlaces`, luego `python -m ingestion.manual`
- Evaluación: `python -m eval.run_eval`

## Reglas del proyecto
1. **Nunca evadir el reCAPTCHA** de legal.unal.edu.co: ni resolverlo automáticamente, ni reutilizar
   cookies del navegador, ni usar navegadores automatizados para saltarlo. Las normas se guardan a
   mano en `data/manual/` y se importan con `ingestion.manual`.
2. El bot responde SOLO con base en los fragmentos recuperados. Nunca inventar acuerdos, artículos,
   fechas ni enlaces. Cada respuesta cita norma, artículo y enlace. Si no hay base, se abstiene y
   remite a la Secretaría de Facultad o a la Oficina de Registro y Matrículas.
3. La vigencia de una norma se deriva del grafo de relaciones. Si está modificada o derogada, se
   advierte al estudiante.
4. El bot informa lo que dice la norma; no da consejo personalizado ni garantiza resultados.
5. Tono: español de Colombia, cercano y respetuoso, frases cortas, tutea.
6. Secretos: `.env`, `data/*.db`, `data/cache/` y `data/manual/*.html` están en `.gitignore`.
   Nunca subir ni imprimir la API key.
7. Identidad visual UNAL: no redibujar el escudo. Los colores viven como variables en `:root` de
   `web/styles.css`. Falta el aval de Unimedios antes de publicar.
8. Cambios pequeños y verificables. Correr `python -m pytest -q` después de cada cambio. Para
   cambios en `web/`, probar en el navegador. Preguntar antes de borrar archivos de `data/`.

## Bitácora de prompts (obligatorio)
Al terminar cada tarea que el usuario pida, crea un archivo en `docs/prompts/` llamado
`AAAA-MM-DD_tema.md` siguiendo `docs/prompts/PLANTILLA.md`: copia el prompt del usuario
TEXTUALMENTE, resume lo que hiciste, lista los archivos modificados y anota qué quedó pendiente o
falló. No inventes resultados: si algo no se probó, dilo. La sección "Qué revisamos o corregimos
nosotros" la completa el equipo.

## Pendientes conocidos
- Ingesta: las 30 normas del SEED ya se importaron (447 fragmentos), pero data/ no se versiona;
  cada integrante debe tener los HTML en data/manual/ y correr python -m ingestion.manual, o
  recibir la base por otro medio.
- `app/embeddings.py` usa un hash local, no semántico: cambiar por un proveedor real.
- `validar_atribucion()` en `app/agent.py` reemplaza respuestas buenas por un texto fijo cuando una
  cita no coincide exactamente: hacerlo menos rígido (corregir o reintentar una vez).
- Falta el escudo oficial en `web/assets/escudo-unal.png` y la paleta oficial de Unimedios.
- Ampliar `eval/preguntas.json` (hoy 15 preguntas).
- Las normas transitorias de 2021–2022 figuran como vigentes o modificadas y el bot podría
  presentarlas como aplicables hoy.

## Definición de terminado
Pruebas en verde, probado en el navegador si tocó `web/`, y entrada nueva en `docs/prompts/`.
