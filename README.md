# Chatbot de Normatividad Estudiantil · UNAL Manizales

Asistente web con IA (RAG) que orienta a estudiantes de la Universidad Nacional
de Colombia, sede Manizales, sobre trámites estudiantiles, citando la norma y el
artículo que respaldan cada respuesta.

El plan completo (arquitectura, fases, riesgos) está en [`plan.md`](plan.md).

## Estado

| Fase | Descripción | Estado |
|------|-------------|--------|
| 0    | Andamiaje del proyecto | hecho |
| 0.5  | Spike de viabilidad de ingesta | hecho |
| 1    | Pipeline de ingesta (scraping, chunking, grafo de relaciones, embeddings) | hecho |
| 2    | Núcleo RAG híbrido + API FastAPI | hecho |
| 2b   | Validación de atribución (grounding check) | hecho |
| 3    | Interfaz de chat web | hecho |
| 4    | Pruebas + set de evaluación | hecho |
| 5    | Despliegue/operación | parcial (local; falta Docker/Postgres) |

## Requisitos

- Python 3.11+
- [Ollama](https://ollama.com) con un modelo descargado (por defecto `llama3`), o
  bien una clave de API de Anthropic (`LLM_PROVIDER=claude`).

## Instalación

```powershell
python -m pip install -r requirements.txt
```

## Configuración

```powershell
Copy-Item .env.example .env
```

Por defecto el chat usa Ollama en local (`LLM_PROVIDER=ollama`, `OLLAMA_MODEL=llama3`).
Asegúrate de que Ollama esté corriendo (`ollama list`). En CPU, un modelo de 8B puede
tardar minutos por respuesta; un modelo de 3B (p. ej. `qwen2.5:3b`) es bastante más rápido.
Para usar Claude, pon `LLM_PROVIDER=claude` y tu clave en `ANTHROPIC_API_KEY`.
Nunca subas `.env` a git (ya está en `.gitignore`).

> Seguridad: si una clave se expone (por ejemplo, pegada en un chat), revócala en
> console.anthropic.com y genera una nueva.

## Ingesta

Puebla la base con el seed normativo (Estatuto Estudiantil, Acuerdo 008 de 2008):

```powershell
python -m ingestion.run
```

### Normas protegidas por reCAPTCHA (importación manual)

Desde 2026 el repositorio legal muestra un reCAPTCHA a los clientes automáticos al
abrir el texto de una norma. La ingesta no intenta evadirlo: si una norma no está en
caché, se registra el error y se continúa con las demás. Para incorporarlas:

```powershell
python -m ingestion.manual --enlaces   # lista los enlaces pendientes
# Abre cada enlace en el navegador, resuelve la verificación y guarda la página
# (Ctrl+S, "Página web, solo HTML") en data/manual/. El nombre no importa.
python -m ingestion.manual             # identifica cada archivo y re-ingiere
```

El buscador avanzado (`avz-ajx.jsp`) sí responde sin verificación y sirvió para
obtener los identificadores `d_i` del seed (`ingestion/run.py`).

Nota: la descarga desde el repositorio legal requiere acceso de red saliente. El
cliente envía User-Agent (el servidor responde 403 sin él) y corrige el encoding
(declara UTF-8 pero el contenido es Latin-1). Los documentos se cachean en
`data/cache/` para re-ingesta idempotente.

## Ejecutar la app

```powershell
python -m uvicorn app.main:app --reload --port 8077
```

Abre http://127.0.0.1:8077

- `GET /health` — estado, número de fragmentos, modelo, si hay clave.
- `POST /chat` — `{ "pregunta": "...", "session_id": "...", "nivel": "pregrado" }`

Sin clave de API, el chat recupera y muestra las fuentes normativas pero no genera
la redacción final.

## Pruebas y evaluación

```powershell
python -m pytest -q
python -m eval.run_eval
```

La evaluación mide el recall de recuperación sobre un set de preguntas y aplica un
umbral mínimo (útil como prueba de regresión en CI).

## Decisiones de implementación (desviaciones del plan)

El entorno de construcción no tenía Docker ni Node, así que:

- **Almacén:** SQLite + `sqlite-vec` (y FTS5 para la búsqueda léxica) en lugar de
  PostgreSQL + pgvector. La capa de datos (`app/db.py`) está aislada para migrar a
  Postgres sin tocar el resto. El esquema y la estrategia híbrida son equivalentes.
- **Embeddings:** embedding local determinista (`app/embeddings.py`) para que el RAG
  sea ejecutable sin red ni API. Para producción, sustituir `embed()` por un proveedor
  real (Voyage/OpenAI), ajustar `EMBED_DIM` y re-indexar.
- **Frontend:** HTML/CSS/JS servido por FastAPI, sin build step (sin Node).

Estas son desviaciones de implementación, no de arquitectura: RAG híbrido, citación
verificable, grafo de relaciones y vigencia derivada se mantienen intactos.

## Migración a PostgreSQL + pgvector (producción)

1. Levantar Postgres con pgvector (Docker).
2. Reimplementar las funciones de `app/db.py` usando `psycopg` + `pgvector`,
   manteniendo las firmas.
3. Cambiar la búsqueda léxica de FTS5 a `tsvector`/`ts_rank`.
4. Reemplazar el embedding local por el proveedor elegido y re-ejecutar la ingesta.
