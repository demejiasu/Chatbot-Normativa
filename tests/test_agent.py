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


def test_sanitizar_pii_correo_y_documento():
    s = agent.sanitizar_pii("mi correo es juan@unal.edu.co y mi cédula 1053812345")
    assert "juan@unal.edu.co" not in s
    assert "1053812345" not in s
    assert "[correo]" in s and "[documento]" in s
