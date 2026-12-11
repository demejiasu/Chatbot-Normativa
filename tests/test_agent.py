"""Pruebas de la validación de atribución y sanitización (Fase 2b)."""
from app import agent


def _hits():
    return [
        {"fragmento_id": 1, "articulo": "14", "titulo": "ACUERDO 008 DE 2008",
         "url_origen": "http://x", "estado_vigencia": "vigente",
         "texto": "...", "capitulo": "I", "metadatos": {}},
        {"fragmento_id": 2, "articulo": "16", "titulo": "ACUERDO 008 DE 2008",
         "url_origen": "http://x", "estado_vigencia": "modificada",
         "texto": "...", "capitulo": "I", "metadatos": {}},
    ]


def test_atribucion_valida_cuando_cita_articulo_recuperado():
    ok, fuentes = agent.validar_atribucion(
        "Según el artículo 14, la matrícula...", _hits())
    assert ok is True
    assert any(f["articulo"] == "14" for f in fuentes)


def test_atribucion_falla_cuando_cita_articulo_no_recuperado():
    # El artículo 99 NO está entre los fragmentos recuperados -> fallo.
    ok, fuentes = agent.validar_atribucion(
        "De acuerdo con el artículo 99, procede...", _hits())
    assert ok is False


def test_atribucion_sin_citas_no_bloquea():
    # Una respuesta de aclaración sin citas no se considera fallo de atribución.
    ok, _ = agent.validar_atribucion(
        "¿Podrías indicarme tu programa y semestre?", _hits())
    assert ok is True


# --- Citas en plural: cada artículo se valida por separado -----------------

def test_atribucion_plural_valida_cada_articulo_recuperado():
    ok, fuentes = agent.validar_atribucion(
        "Lo dicen los artículos 14 y 16 del Acuerdo 008 de 2008.", _hits())
    assert ok is True
    assert {f["articulo"] for f in fuentes} == {"14", "16"}


def test_atribucion_plural_abreviado_arts():
    ok, fuentes = agent.validar_atribucion("Ver arts. 14 y 16.", _hits())
    assert ok is True
    assert {f["articulo"] for f in fuentes} == {"14", "16"}


def test_atribucion_plural_con_articulos_inexistentes_falla():
    # Antes pasaba como (True, []): la regex no veía el plural.
    ok, fuentes = agent.validar_atribucion(
        "Debes mantener 3 créditos (Acuerdo 008 de 2008, artículos 99 y 100).", _hits())
    assert ok is False
    assert fuentes == []


def test_atribucion_plural_con_un_articulo_inexistente_falla_igual_que_singular():
    plural = agent.validar_atribucion("Según los artículos 14 y 99, procede...", _hits())
    singular = agent.validar_atribucion(
        "Según el artículo 14 y el artículo 99, procede...", _hits())
    assert plural[0] is False
    assert plural == singular  # mismo resultado y mismas fuentes (solo el 14)
    assert [f["articulo"] for f in plural[1]] == ["14"]


def test_sanitizar_pii_correo_y_documento():
    s = agent.sanitizar_pii("mi correo es juan@unal.edu.co y mi cédula 1053812345")
    assert "juan@unal.edu.co" not in s
    assert "1053812345" not in s
    assert "[correo]" in s and "[documento]" in s


# --- Registro de fallos de Claude en el log del servidor -------------------
import logging  # noqa: E402

CLAVE_FALSA = "clave-falsa-solo-para-pruebas"


class _ErrorAPI(Exception):
    """Imita un error de la API de Anthropic (status_code y request_id)."""
    status_code = 401
    request_id = "req_prueba123"


def _preparar_fallo(monkeypatch, excepcion, proveedor="claude"):
    # Fija el proveedor: el valor por defecto (ollama) no debe depender del .env.
    monkeypatch.setattr(agent.config, "LLM_PROVIDER", proveedor)
    monkeypatch.setattr(agent.config, "ANTHROPIC_API_KEY", CLAVE_FALSA)
    monkeypatch.setattr(agent.retriever, "recuperar", lambda *a, **k: _hits())

    def falla(*a, **k):
        raise excepcion
    monkeypatch.setattr(agent, f"_llamar_{proveedor}", falla)


def test_error_http_de_ollama_se_registra_en_una_linea(monkeypatch, caplog):
    import httpx
    req = httpx.Request("POST", "http://localhost:11434/api/chat")
    resp = httpx.Response(404, request=req)
    err = httpx.HTTPStatusError("model 'llama3' not found", request=req, response=resp)
    _preparar_fallo(monkeypatch, err, proveedor="ollama")
    with caplog.at_level(logging.ERROR, logger="uvicorn.error.agent"):
        r = agent.responder("¿Cómo cancelo una asignatura?")
    assert r["respuesta"].startswith("Hubo un problema")
    registros = [x for x in caplog.records if x.name == "uvicorn.error.agent"]
    assert len(registros) == 1
    msg = registros[0].getMessage()
    assert "(ollama)" in msg and "HTTP 404" in msg
    assert registros[0].exc_info is None


def test_ollama_apagado_se_registra_sin_traceback(monkeypatch, caplog):
    import httpx
    _preparar_fallo(monkeypatch, httpx.ConnectError("Connection refused"), proveedor="ollama")
    with caplog.at_level(logging.ERROR, logger="uvicorn.error.agent"):
        agent.responder("¿Cómo cancelo una asignatura?")
    registros = [x for x in caplog.records if x.name == "uvicorn.error.agent"]
    assert len(registros) == 1
    msg = registros[0].getMessage()
    assert "ConnectError" in msg and agent.config.OLLAMA_URL in msg
    assert registros[0].exc_info is None


def test_error_de_api_se_registra_en_el_log(monkeypatch, caplog):
    _preparar_fallo(monkeypatch, _ErrorAPI("Invalid bearer token"))
    with caplog.at_level(logging.ERROR, logger="uvicorn.error.agent"):
        r = agent.responder("¿Cómo cancelo una asignatura?")
    assert r["respuesta"].startswith("Hubo un problema")  # el estudiante no ve el error
    registros = [x for x in caplog.records if x.name == "uvicorn.error.agent"]
    assert len(registros) == 1
    msg = registros[0].getMessage()
    assert registros[0].levelno == logging.ERROR
    assert "_ErrorAPI" in msg and "HTTP 401" in msg
    assert "req_prueba123" in msg and "Invalid bearer token" in msg
    assert registros[0].exc_info is None  # error de API: una línea, sin traceback
    assert CLAVE_FALSA not in caplog.text


def test_error_sin_status_se_registra_con_traceback(monkeypatch, caplog):
    _preparar_fallo(monkeypatch, ConnectionError("sin red"))
    with caplog.at_level(logging.ERROR, logger="uvicorn.error.agent"):
        agent.responder("¿Cómo cancelo una asignatura?")
    registros = [x for x in caplog.records if x.name == "uvicorn.error.agent"]
    assert len(registros) == 1
    assert "ConnectionError" in registros[0].getMessage()
    assert registros[0].exc_info is not None  # red/bug propio: con traceback
    assert CLAVE_FALSA not in caplog.text
