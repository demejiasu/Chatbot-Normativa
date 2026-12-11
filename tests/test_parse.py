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


# Formato real de normas que daban 0 fragmentos (044 de 2009, 040 de 2012,
# R037 de 2010...): "Artículo" con mayúscula inicial, a veces con el número
# separado por un ancla HTML. Las líneas que empiezan en minúscula son
# continuación de texto, no encabezados.
HTML_ARTICULO_TITULO = """<html><body>
<P align=center>ACUERDA:</P>
<P align=justify><B>Artículo 1. Campo de aplicación.</B> Rige para los estudiantes.</P>
<P align=justify><B>Artículo&nbsp;<A id=sp1 name=2>&nbsp;</A>2.</B> Modificar el parágrafo del
artículo <A href="../normas/Norma1.jsp?i=34983#42">42</A> del Acuerdo 008 de 2008.</P>
<P>Lo anterior, conforme al</P>
<P>artículo 33 y el 34 del Estatuto.</P>
<P align=justify><B>Artículo 3.</B> El presente acuerdo rige a partir de su publicación.</P>
</body></html>"""


def test_chunk_reconoce_articulo_con_mayuscula_inicial():
    texto = parse.extraer_texto(HTML_ARTICULO_TITULO)
    chunks = parse.chunk_por_articulo(texto)
    assert [c["articulo"] for c in chunks] == ["1", "2", "3"]
    # La línea "artículo 33 y el 34" queda dentro del artículo 2, no lo parte.
    art2 = next(c for c in chunks if c["articulo"] == "2")
    assert "artículo 33 y el 34" in art2["texto"]


def test_preambulo_corta_en_articulo_con_mayuscula_inicial():
    texto = parse.extraer_texto(HTML_ARTICULO_TITULO)
    assert parse.preambulo(texto).strip() == "ACUERDA:"


# --- Referencias cruzadas: plural, y solo las de la MISMA norma -------------

def _refs(texto):
    return {c["articulo"]: set(c["referencias"]) for c in parse.chunk_por_articulo(texto)}


def test_referencias_internas_en_plural_008_art_15():
    texto = ("ARTÍCULO 15. Cancelación de asignaturas.\n"
             "PARÁGRAFO 2. Los estudiantes que cancelen asignaturas deben mantener inscritas "
             "al menos las asignaturas con el número mínimo de créditos establecidos en los "
             "Artículos 9 y 10 de este estatuto.\n")
    assert _refs(texto)["15"] == {"9", "10"}


def test_referencias_internas_listas_y_arts():
    texto = ("ARTÍCULO 3. Según los artículos 1 y 2 del presente Acuerdo, los artículos "
             "4, 5 y 6, y los arts. 7 y 8.\n")
    assert _refs(texto)["3"] == {"1", "2", "4", "5", "6", "7", "8"}


def test_referencias_externas_se_descartan_340_art_8():
    texto = ("ARTÍCULO 8. Cancelaciones de asignaturas. Autorizar excepción a los artículos "
             "15 y 16 del Acuerdo 8 de 2008 del Consejo Superior Universitario - Estatuto "
             "Estudiantil y, en consecuencia, permitir la cancelación libre de asignaturas.\n")
    assert _refs(texto)["8"] == set()


def test_referencias_de_nota_con_rango_y_otra_norma_se_descartan():
    # El rango "1 a 9" no se resuelve (pendiente); basta con no traer el 1.
    texto = ("ARTÍCULO 57. Distinciones. Ver arts. 1 a 9, Acuerdo CA 070 de 2009. "
             "Ver arts. 10 a 17, Acuerdo CA 070 de 2009.\n")
    assert _refs(texto)["57"] == set()


def test_referencias_mezcladas_conservan_solo_las_internas():
    texto = ("ARTÍCULO 4. Lo dispuesto en los artículos 1 y 3 de la Resolución de Rectoría "
             "121 de 2010 se aplica junto con el artículo 2 de este Acuerdo.\n")
    assert _refs(texto)["4"] == {"2"}
