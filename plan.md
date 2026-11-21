# Plan de construcción: Chatbot de normatividad estudiantil UNAL Manizales

Asistente web con IA (RAG) que orienta a estudiantes sobre trámites estudiantiles
citando la normatividad de la Universidad Nacional de Colombia, sede Manizales.

---

## 1. Revisión del prompt y decisiones de diseño

El prompt original estaba bien encaminado. Estos ajustes se incorporan al plan:

1. **Vigencia normativa como ciudadano de primera clase.** En lo legal, citar una norma
   derogada como vigente es un error grave. Cada fragmento lleva un campo `estado_vigencia`
   (`vigente` | `modificada` | `derogada` | `desconocida`) y el agente debe advertirlo.
2. **Ámbito de aplicación.** El repositorio legal es nacional. Cada documento se etiqueta con
   `ambito` (`nacional` | `sede_manizales`) y `nivel` (`pregrado` | `posgrado` | `ambos`) para
   filtrar en la recuperación.
3. **Scraping respetuoso.** Cachear documentos descargados localmente, registrar
   `fecha_consulta`, respetar `robots.txt` y aplicar límites de tasa. No re-descargar sin necesidad.
4. **Privacidad.** No almacenar datos personales del estudiante más allá de lo necesario para la
   sesión. El historial de chat se asocia a un `session_id` anónimo, no a identidad.
5. **Manejo de fallos.** Respuestas de degradación elegante cuando Claude o la BD no responden.
6. **Evaluación de calidad.** Set de preguntas de prueba con fuentes esperadas para medir el RAG.
7. **Supuesto sobre el punto 4 del prompt (quedó cortado).** La interfaz de chat incluye:
   historial de conversación, botones de preguntas sugeridas, indicador de "escribiendo",
   y panel de fuentes citadas con enlace a la norma.

### Correcciones tras revisión adversaria

Una revisión adversaria (red team) identificó que la versión inicial del plan confiaba la
corrección legal al prompting y a una ingesta no validada. Se incorporan estos cambios:

8. **La citación verificable NO se garantiza solo con prompting.** Se añade una capa de
   **validación de atribución post-generación** (Fase 2b): tras la respuesta de Claude, el
   sistema verifica programáticamente que cada cita (norma + artículo) corresponde a un
   fragmento realmente recuperado y que el texto citado existe literalmente. Si falla, se
   bloquea o reescribe la respuesta. Así "cero citas inventadas" pasa de aspiración a garantía.
9. **La vigencia se deriva de un grafo de relaciones entre normas**, no de un campo poblado a
   mano. Se modela `relaciones_normas` (deroga / modifica / adiciona / suspende, con alcance
   por artículo y fecha). Sin esto, el bot citaría el texto original de artículos ya reformados.
10. **Recuperación híbrida, no solo vectorial.** Los usuarios citan identificadores exactos
    ("Acuerdo 008", "Artículo 14") y los embeddings son malos con ellos. Se combina búsqueda
    vectorial (pgvector) + léxica (full-text `tsvector` de Postgres) + re-ranking + expansión
    de contexto (traer artículos referenciados y el encabezado de capítulo).
11. **La viabilidad de la ingesta se valida ANTES de diseñar el parser** (nueva Fase 0.5):
    ¿el repositorio es HTML estático o JS?, ¿`robots.txt` lo permite?, ¿los PDFs son texto o
    escaneados (requerirían OCR)? El plan de Fase 1 depende por completo de estas respuestas.
12. **Blindaje legal e institucional.** Dueño humano del corpus (validación del seed por la
    dependencia responsable), términos de uso, auditoría de qué versión de norma usó cada
    respuesta, y separación explícita entre "qué dice la norma" (informar) y "qué debes hacer"
    (no aconsejar).
13. **Guardrails y PII.** Defensa contra inyección de prompt y fuga del system prompt, límite
    temático, y sanitización de PII en la entrada antes de persistir conversaciones.

### Stack propuesto (abierto a tu preferencia)

| Capa          | Tecnología                                   | Motivo |
|---------------|----------------------------------------------|--------|
| Backend/API   | Python 3.11 + FastAPI                        | Ecosistema maduro para scraping, PDF y RAG |
| Base de datos | PostgreSQL 16 + extensión `pgvector`         | Búsqueda vectorial + relacional en un solo motor |
| Embeddings    | A elegir por evaluación empírica en español jurídico (Voyage / OpenAI) | La dimensión del vector se decide tras el spike; no fijarla a ciegas |
| LLM           | API de Claude (Anthropic); modelo configurable (Haiku/Sonnet/Opus) | Requisito del proyecto; el modelo se elige por costo/latencia/calidad |
| Recuperación  | pgvector (vectorial) + `tsvector` (léxica/BM25) + re-ranking | Híbrida: los identificadores legales exactos exigen búsqueda léxica |
| Ingesta       | `httpx` + `BeautifulSoup` (+ Playwright si es JS) + `pypdf`/`pdfplumber` (+ OCR si hay escaneos) | Se confirma en el spike de Fase 0.5 |
| Frontend      | React + Vite + TypeScript + Tailwind         | SPA responsive en español |
| Orquestación  | Docker Compose (db + api + web)              | Entorno reproducible |

> Si prefieres Node/TypeScript en todo el stack, el plan se adapta sin cambios estructurales.

---

## 2. Arquitectura

```
┌──────────────┐     ┌─────────────────┐     ┌──────────────────┐
│  Frontend    │────▶│   API FastAPI   │────▶│  PostgreSQL +    │
│  React (chat)│◀────│   /chat /health │◀────│  pgvector        │
└──────────────┘     └────────┬────────┘     └──────────────────┘
                              │
                              ▼
                     ┌─────────────────┐     ┌──────────────────┐
                     │  Pipeline RAG   │────▶│  API de Claude   │
                     │  retrieve+prompt│◀────│  (Anthropic)     │
                     └─────────────────┘     └──────────────────┘
                              ▲
                              │ (offline, batch)
                     ┌─────────────────┐
                     │ Ingesta/ETL     │  scraping → chunking → embeddings
                     └─────────────────┘
```

---

## 3. Modelo de datos

```sql
-- Documentos normativos originales
documentos(
  id, tipo,            -- acuerdo | resolucion | circular | estatuto
  numero, anio,
  titulo, url_origen,
  ambito,              -- nacional | sede_manizales
  nivel,               -- pregrado | posgrado | ambos
  estado_vigencia,     -- vigente | modificada | derogada | desconocida
  fecha_consulta,
  hash_contenido,      -- para detectar cambios y evitar re-descargas
  texto_completo
)

-- Fragmentos (chunk por artículo/capítulo)
fragmentos(
  id, documento_id,
  articulo, capitulo,
  texto,
  metadatos JSONB,     -- redundancia útil para el prompt de citación
  embedding VECTOR(N), -- dimensión N definida tras elegir modelo en el spike
  texto_tsv TSVECTOR   -- índice léxico para búsqueda híbrida (identificadores exactos)
)
CREATE INDEX ON fragmentos USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON fragmentos USING gin (texto_tsv);

-- Grafo de relaciones entre normas: la vigencia se DERIVA de aquí, no se escribe a mano
relaciones_normas(
  id,
  documento_origen_id,   -- la norma que actúa
  documento_destino_id,  -- la norma afectada
  tipo,                  -- deroga | modifica | adiciona | suspende
  alcance_articulo,      -- artículo(s) afectado(s), null = toda la norma
  fecha_efecto
)

-- Conversaciones (anónimas; PII sanitizada en la entrada)
conversaciones(id, session_id, creada_en)
mensajes(
  id, conversacion_id, rol, contenido,
  fuentes JSONB,          -- citas emitidas, validadas contra fragmentos recuperados
  fragmentos_usados JSONB,-- ids + scores recuperados (auditoría/observabilidad)
  version_corpus,         -- qué versión del corpus respondió (auditoría legal)
  creado_en
)
```

> La dimensión `VECTOR(N)` se deja sin fijar a propósito: acoplar la BD a una dimensión concreta
> obliga a re-embeddings y migración si se cambia de modelo. Se decide tras la evaluación del spike.

---

## 4. Fases de implementación

### Fase 0 — Andamiaje del proyecto
- Estructura de carpetas (`backend/`, `frontend/`, `ingestion/`, `docker-compose.yml`).
- `docker-compose` con PostgreSQL + pgvector.
- Variables de entorno (`.env.example`): `ANTHROPIC_API_KEY`, `VOYAGE_API_KEY`, `DATABASE_URL`.
- Migraciones de BD (Alembic) con el esquema de la sección 3.
- **Entregable:** `docker compose up` levanta la BD; migraciones aplican.

### Fase 0.5 — Spike de viabilidad de ingesta (bloqueante, 1-3 días)
Validar supuestos del sistema fuente ANTES de diseñar el parser. Nada de Fase 1 se construye
hasta cerrar esto.
- ¿El repositorio (`doc.jsp?d_i=...`) sirve HTML estático o renderiza con JavaScript?
- ¿Qué permite `robots.txt`? Si prohíbe el scraping, cambiar a carga manual/semi-manual del seed.
- ¿Los PDFs son texto seleccionable o imágenes escaneadas? (Lo segundo exige OCR y cambia esfuerzo.)
- Elegir modelo de embeddings evaluándolo en español jurídico con 5-10 preguntas reales; fijar `N`.
- **Entregable:** informe corto con las respuestas y el diseño de parser confirmado.

### Fase 1 — Pipeline de ingesta
- Cliente HTTP con rate limiting y caché en disco de los documentos crudos.
- Parser del repositorio legal confirmado en el spike (HTML estático o Playwright; PDF o OCR).
- Extracción de texto (HTML y PDF) y normalización.
- Chunking por artículo/capítulo con política de tamaño máximo (split de artículos largos) y
  conservación del encabezado de capítulo/sección en cada fragmento.
- Extracción de referencias cruzadas entre artículos para la expansión de contexto en recuperación.
- Poblado del grafo `relaciones_normas` (deroga/modifica/adiciona/suspende) a partir del seed;
  `estado_vigencia` se DERIVA de este grafo.
- Semilla inicial: Estatuto Estudiantil (Acuerdo 008 de 2008) + normas que lo modifican,
  **validada por un dueño humano** (dependencia responsable) antes de publicar.
- Clasificación de `ambito` y `nivel` (reglas + revisión manual; marcar `desconocida` ante duda,
  nunca asumir `vigente` por defecto).
- Generación de embeddings y `tsvector`; carga en la BD.
- **Entregable:** comando `python -m ingestion.run` que puebla la BD; Estatuto + modificaciones
  cargados y enlazados en el grafo.

### Fase 2 — Núcleo RAG + API
- `/health` y `/chat` (SSE o streaming) en FastAPI.
- **Recuperación híbrida:** vectorial (coseno) + léxica (`tsvector`, para identificadores exactos),
  fusión de resultados, re-ranking y expansión de contexto (artículos referenciados + encabezado
  de capítulo). Filtros por `ambito`/`nivel`.
- Expansión de consulta con sinónimos del vocabulario estudiantil ("cancelar materia" ↔
  "cancelación de asignatura") para mejorar el recall.
- Resolución de contradicciones usando el grafo: si dos fragmentos se contradicen, prevalece el
  vigente según `relaciones_normas`.
- Construcción del prompt a Claude con instrucciones estrictas:
  - Responder solo con base en los fragmentos recuperados; prohibido usar conocimiento propio.
  - Citar siempre norma + artículo + enlace.
  - Advertir si una norma no está vigente o fue modificada.
  - Decir explícitamente cuando la información no está y sugerir la dependencia
    (Secretaría de Facultad / Oficina de Registro y Matrículas).
  - Pedir aclaración cuando falten datos (programa, nivel, semestre).
  - Informar qué dice la norma; no aconsejar qué debe hacer el estudiante.
- Guardrails: defensa contra inyección de prompt, límite temático, sanitización de PII de entrada.
- Persistencia de conversación anónima con `fragmentos_usados` y `version_corpus` (auditoría).
- Degradación elegante ante fallos de Claude/BD.
- **Entregable:** `POST /chat` responde con recuperación híbrida y auditoría registrada.

### Fase 2b — Validación de atribución (grounding check)
Capa que convierte "cero citas inventadas" de aspiración en garantía.
- Tras la respuesta de Claude, verificar programáticamente cada cita emitida:
  - La norma + artículo citados corresponden a un fragmento realmente recuperado.
  - El texto citado aparece literalmente (o con alta similitud) en ese fragmento.
- Si una cita no se valida, bloquear o reescribir la respuesta (no mostrarla al usuario).
- Registrar tasa de validación para la evaluación.
- **Entregable:** ninguna respuesta con cita no verificada llega al usuario.

### Fase 3 — Interfaz de chat
- SPA React responsive en español.
- Historial de conversación, indicador de "escribiendo", streaming de respuesta.
- Panel de fuentes citadas con enlace a la norma.
- Botones de preguntas sugeridas (cancelación, reingreso, grados, etc.).
- Aviso visible: "Información orientativa; verifica siempre con tu facultad."
- **Entregable:** chat funcional de extremo a extremo.

### Fase 4 — Evaluación y calidad
- Set de 15-25 preguntas con respuesta y fuente esperadas (crece con las fallas reales de producción).
- Métricas **operacionalizadas**:
  - Recall de recuperación (¿se trajo el fragmento correcto?).
  - Precisión de citación = artículo recuperado **y** texto literal coincidente (no solo el número).
  - Tasa de abstención correcta (se calla cuando no hay fuente) vs. falsa.
  - Tasa de validación de atribución (Fase 2b).
- Umbrales mínimos que **bloquean el despliegue** si la calidad cae tras una re-ingesta
  (prueba de regresión del RAG en CI).
- Pruebas: unitarias (chunking, parsers, grafo), integración (API+BD), e2e (chat).
- **Entregable:** reporte de evaluación, umbrales en CI y suite de pruebas en verde.

### Fase 5 — Despliegue y operación
- Dockerización de api y web; `docker compose` completo.
- **Observabilidad:** tracing de la cadena RAG (recuperados + scores + prompt final) y panel de
  costos con presupuesto y alertas por sesión/día.
- **Detección de cambios en la fuente:** job programado que descubre normas nuevas o modificadas y
  dispara re-ingesta; `hash_contenido` evita trabajo redundante.
- **Blindaje legal:** términos de uso, dueño humano del corpus, retención y borrado de
  conversaciones.
- Logging, manejo de secretos, control de costos de API (límites de tokens/tasa).
- Documentación: README de setup, runbook de re-ingesta, guía de actualización normativa.
- **Entregable:** app desplegable con observabilidad, detección de cambios y documentación operativa.

---

## 5. Requisitos no funcionales

- **Precisión legal:** cero citas inventadas; toda cita verificable contra la BD.
- **Latencia:** respuesta inicial en streaming < 3 s percibidos.
- **Costos:** límite de tokens por petición; caché de embeddings; top-k acotado.
- **Privacidad:** sin PII persistente; sesiones anónimas.
- **Mantenibilidad:** re-ingesta idempotente mediante `hash_contenido`.
- **Accesibilidad:** HTML semántico, navegación por teclado, contraste adecuado.

---

## 6. Riesgos y mitigaciones

| Riesgo | Mitigación |
|--------|-----------|
| Scraping inviable (JS, anti-bots, PDF escaneado) | Spike bloqueante (Fase 0.5); plan B de carga manual; OCR si aplica |
| Cita bien el número pero altera el texto | Validación de atribución post-generación (Fase 2b) |
| Normas derogadas/modificadas citadas como vigentes | Vigencia derivada del grafo `relaciones_normas` + advertencia del agente |
| Identificadores exactos mal recuperados | Recuperación híbrida (vectorial + léxica) + re-ranking |
| Artículos con referencias cruzadas incompletas | Expansión de contexto en recuperación |
| Alucinación del LLM | RAG estricto + abstención forzada + validación de atribución |
| Desactualización silenciosa del corpus | Detección de cambios en la fuente + re-ingesta programada |
| Responsabilidad legal por consejo incorrecto | Dueño humano del corpus, aviso, auditoría de versión, informar ≠ aconsejar |
| Inyección de prompt / fuga de PII | Guardrails de prompt + sanitización de entrada |
| Costos de API no controlados | Límites de tokens, caché, top-k acotado, panel de costos con alertas |
| Ámbito nacional vs. Manizales | Etiquetado `ambito`/`nivel` + filtro en recuperación |

---

## 7. Decisiones abiertas (confirmar contigo)

1. Stack: Python/FastAPI (recomendado, cerrar aquí salvo que prefieras Node/TypeScript).
2. Modelo de embeddings: se elige por **evaluación empírica en español jurídico** durante el
   spike (Fase 0.5), no por preferencia de marca. La dimensión `N` se fija entonces.
3. Modelo de Claude (Haiku/Sonnet/Opus): configurable; definir el predeterminado por
   costo/latencia/calidad.
4. Dueño humano del corpus: ¿qué dependencia valida y aprueba el seed normativo?
5. Dependencias oficiales de respaldo además de Secretaría de Facultad y Oficina de Registro
   y Matrículas.
6. El punto 4 del prompt quedó cortado: confirmar los requisitos finales de la interfaz.

---

## 8. Orden recomendado de ejecución (prioridad por impacto)

Derivado de la revisión adversaria, los tres cambios que más mueven la aguja son bloqueantes:

- **P0:** Spike de viabilidad de ingesta (Fase 0.5) · Validación de atribución (Fase 2b) ·
  Grafo de relaciones normativas (en modelo de datos y Fase 1).
- **P1:** Recuperación híbrida + re-ranking + expansión de contexto · Abstención forzada ·
  Métricas operacionalizadas con umbrales en CI.
- **P2:** Blindaje legal/institucional · Detección de cambios + re-ingesta · Guardrails y PII ·
  Observabilidad (tracing RAG + costos).
- **P3:** Cierre de decisiones abiertas y de los requisitos de interfaz.
