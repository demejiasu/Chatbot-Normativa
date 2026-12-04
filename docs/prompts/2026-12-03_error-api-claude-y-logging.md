# Diagnóstico del error de /chat y registro en el log · 2026-12-03 · Sneyder

**Objetivo:** averiguar por qué `/chat` respondía "Hubo un problema al generar la respuesta" con 200 OK sin dejar rastro en el servidor, y hacer que ese error quede registrado en el log.

**Prompt (textual):**

Ronda 1 (diagnóstico; se envió dos veces con el mismo texto):
> /chat devuelve "Hubo un problema al generar la respuesta" con 200 OK y el servidor no registra ningún error. Sin modificar archivos del repositorio, encuentra en app/agent.py dónde se captura esa excepción y haz una llamada mínima de prueba a la API de Anthropic con la misma configuración de .env (modelo y clave) para ver el error real: tipo de excepción, código HTTP y mensaje. No imprimas la clave ni ninguna parte de ella. Dime la causa y propón, sin aplicarlo, cómo registrar ese error en el log del servidor para que no se pierda.

Ronda 2:
> Sí, aplica el registro del error en app/agent.py con la prueba que propusiste usando caplog. Corre python -m pytest -q. Crea la entrada de bitácora con los dos prompts textuales, el diagnóstico (401, clave que no es de Anthropic) y por qué /health decía api_key_configurada: true. No hagas commit.

**Qué hizo Claude Code:**
- **Dónde se perdía el error.** `responder()` en `app/agent.py` envuelve `_llamar_claude()` en un `except Exception as e`, devuelve el texto genérico y guarda `str(e)` en la clave `"error"` del diccionario. `app/main.py` no usa esa clave, porque `ChatResponse` solo lleva `respuesta`, `fuentes` y `session_id`, y en `app/` no había `logging`. Resultado: 200 OK sin rastro.
- **Diagnóstico.** Hizo una llamada mínima con el SDK `anthropic` 2.14.0, el modelo `claude-haiku-4-5-20251001` y la clave de `.env`. El script estaba en el scratchpad y reemplazaba la clave por `***` en cualquier texto impreso; nunca se imprimió la clave ni partes de ella, solo comprobaciones de verdadero o falso.
  - Resultado: `anthropic.AuthenticationError`, **HTTP 401**, `authentication_error: "Invalid bearer token"`. Se repitió dos veces con el mismo resultado; un request_id fue `req_011ChfyWSZvy8sRdPtyfatbN`.
  - **La clave no era de Anthropic:** no empezaba por `sk-ant-` ni coincidía con prefijos de OpenAI, Google u OpenRouter. No tenía espacios, saltos de línea, comillas ni caracteres raros, y no había otra variable `ANTHROPIC_*` en el entorno.
  - No se pudo validar el modelo, porque la autenticación falla antes.
- **Registro en el log (`app/agent.py`).** Logger `uvicorn.error.agent`, hijo de `uvicorn.error`, para que salga en la consola del servidor con el mismo formato:
  - Si la excepción trae `status_code` (error de la API), registra una línea `ERROR` con el tipo, el código HTTP, el `request_id` y el mensaje, sin traceback.
  - Si no trae `status_code` (red, timeout o bug propio), usa `log.exception`, que incluye el traceback.
  - El estudiante sigue viendo el mismo texto genérico.
- **Pruebas (`tests/test_agent.py`, 2 nuevas, con `caplog`).** Reemplazan `retriever.recuperar` y `_llamar_claude` con `monkeypatch`, sin llamadas reales a la API:
  - Un error con `status_code=401` produce un único registro `ERROR` con "HTTP 401", el request_id y el mensaje, sin traceback.
  - Un `ConnectionError` produce un registro con traceback.
  - Las dos verifican que la clave falsa de prueba no aparece en el log.
  - Con el `agent.py` anterior, las 2 fallan.
- **Prueba con el servidor real.** Arrancó uvicorn en el puerto 8078 contra una **copia** de `data/normativa.db`, para no escribir en la base real. Con `/chat` la consola mostró:
  `ERROR:    Fallo al llamar a Claude: AuthenticationError (HTTP 401, request_id=req_011ChfzgFZXibSoLQ4H91vCB): Error code: 401 - {... 'invalid x-api-key' ...}`
  Se comprobó que la clave no aparece en el log y que el hash de `data/normativa.db` no cambió. Luego detuvo el servidor.

**Por qué `/health` decía `api_key_configurada: true`:** `/health` calcula ese campo con `bool(config.ANTHROPIC_API_KEY)`, que solo comprueba que la variable no esté vacía. No valida el formato ni consulta a la API, así que cualquier texto en `ANTHROPIC_API_KEY`, aunque sea una clave de otro servicio o una revocada, da `true`. El nombre del campo sugiere más de lo que comprueba.

**Observación durante la ronda 2:** `.env` se modificó a las 22:37. La clave nueva **sí tiene el prefijo `sk-ant-`**, pero la API la sigue rechazando: HTTP 401, ahora con el mensaje `invalid x-api-key` (por ejemplo, `req_011ChfzigTJbFtLwns3J7pPm`). El cambio de mensaje, de "bearer token" a "x-api-key", indica que el SDK ya la envía como clave de API de Anthropic, pero la clave en sí no es válida.

**Qué revisamos o corregimos nosotros:**
- Notamos que /chat respondía 200 con un texto genérico y la consola no mostraba nada: el error se perdía.
- Pedimos diagnosticar sin modificar código antes de cambiar nada.
- Descubrimos que /health daba un falso positivo: solo verifica que la clave no esté vacía.
- Aprobamos el log con dos ramas y exigimos que la clave nunca aparezca en él.
- Causa final: la clave compartida por el profesor para experimentar fue desactivada. No era un error del código.

**Archivos modificados:** `app/agent.py` (logger y registro en el `except`), `tests/test_agent.py` (2 pruebas nuevas), `docs/prompts/2026-12-03_error-api-claude-y-logging.md` (nuevo). `.env` lo cambió el equipo, no Claude Code. Sin commit.

**Resultado:** funcionó a medias. El registro funciona: `python -m pytest -q` da 35 pasadas y 1 fallida, y el log del servidor muestra el error real. La fallida es `test_recupera_articulo_de_cancelacion`, un pendiente anterior sin relación con este cambio. **`/chat` sigue sin generar respuestas** porque la clave actual es rechazada (401 `invalid x-api-key`). Pendiente:
- Conseguir una clave válida. Comprobar en console.anthropic.com que la clave esté activa y completa (que no se haya copiado cortada) y que la cuenta tenga crédito, y reiniciar uvicorn después de cambiar `.env`.
- Cuando la clave funcione, comprobar que el modelo `claude-haiku-4-5-20251001` responde.
- Opcional: hacer que `/health` distinga "clave configurada" de "clave válida", o renombrar el campo, para que no dé una falsa señal.