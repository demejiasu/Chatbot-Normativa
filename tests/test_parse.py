"""Pruebas del parser y chunking (Fase 1)."""
from ingestion import parse

TEXTO = """ACUERDO 008 DE 2008
"Por el cual se adopta el Estatuto Estudiantil"
CAPÍTULO I
DISPOSICIONES GENERALES
ARTÍCULO 1. La calidad de estudiante se adquiere mediante matrícula.
ARTÍCULO 2. En los casos del artículo 1, el estudiante conserva derechos.
Modificado por el Acuerdo 033 de 2008 del Consejo Superior Universitario.
CAPÍTULO II
DE LA MATRÍCULA
ARTÍCULO 3. La matrícula se realiza cada período académico.
Reglamentado por la Resolución 035 de 2014 de la Vicerrectoría Académica.
"""


def test_extraer_titulo():
    assert "ACUERDO 008 DE 2008" in parse.extraer_titulo(TEXTO)


def test_chunk_por_articulo_cuenta():
    chunks = parse.chunk_por_articulo(TEXTO)
    articulos = {c["articulo"] for c in chunks}
    assert articulos == {"1", "2", "3"}


def test_chunk_conserva_capitulo():
    chunks = parse.chunk_por_articulo(TEXTO)
    por_art = {c["articulo"]: c for c in chunks}
    # El artículo 3 debe quedar bajo el CAPÍTULO II.
    assert "II" in por_art["3"]["capitulo"]
    # El artículo 1 bajo el CAPÍTULO I.
    assert "I" in por_art["1"]["capitulo"]


def test_chunk_detecta_referencias_cruzadas():
    chunks = parse.chunk_por_articulo(TEXTO)
    art2 = next(c for c in chunks if c["articulo"] == "2")
    assert "1" in art2["referencias"]


def test_extraer_relaciones_tipo_y_destino():
    rels = parse.extraer_relaciones(TEXTO)
    tipos = {r["tipo"] for r in rels}
    assert "modifica" in tipos
    assert "reglamenta" in tipos
    # El año de efecto se captura.
    assert any(r["fecha_efecto"] == "2008" for r in rels)
    assert any(r["fecha_efecto"] == "2014" for r in rels)


def test_chunk_divide_articulos_largos():
    largo = "ARTÍCULO 9. " + "Esta es una frase de prueba. " * 200
    chunks = parse.chunk_por_articulo(largo, max_chars=500)
    assert len(chunks) > 1
    assert all(c["articulo"] == "9" for c in chunks)
