"""Pruebas de la identificación e importación manual de normas.

No tocan data/: usan carpetas temporales y no ejecutan la ingesta.
"""
import pytest

from ingestion import manual

# El Acuerdo 044 de 2009 cita al 008 de 2008 en sus considerandos. El 008 va
# antes en el SEED, pero el título propio (044) aparece primero en el encabezado.
HTML_044 = """<html><body>
<p>ACUERDO 044 DE 2009</p>
<p>(1 de diciembre)</p>
<p>"Por el cual se adopta el Estatuto Estudiantil en sus disposiciones de Bienestar y Convivencia"</p>
<p>EL CONSEJO SUPERIOR UNIVERSITARIO</p>
<p>CONSIDERANDO:</p>
<p>Que el Acuerdo 008 de 2008 del Consejo Superior Universitario adoptó el
Estatuto Estudiantil en sus disposiciones académicas.</p>
<p>ACUERDA:</p>
<p>ARTÍCULO 1. Objeto. El presente acuerdo regula el bienestar y la convivencia.</p>
</body></html>"""

HTML_008 = """<html><body>
<p>ACUERDO 008 DE 2008</p>
<p>"Por el cual se adopta el Estatuto Estudiantil de la Universidad Nacional de Colombia"</p>
<p>EL CONSEJO SUPERIOR UNIVERSITARIO</p>
<p>ARTÍCULO 1. Ámbito. El presente estatuto rige para los estudiantes.</p>
</body></html>"""


def test_identificar_ignora_norma_citada_en_considerandos():
    entry = manual.identificar(HTML_044)
    assert entry is not None
    assert (entry["numero"], entry["anio"]) == ("044", 2009)


@pytest.mark.parametrize("palabra", ["NÚMERO", "NUMERO", "número"])
def test_identificar_formato_numero_con_cita_en_considerandos(palabra):
    # Título y cita usan "NÚMERO": ambos coinciden, debe ganar el título (044).
    html = (HTML_044
            .replace("ACUERDO 044 DE 2009", f"ACUERDO {palabra} 044 DE 2009")
            .replace("Acuerdo 008 de 2008", f"Acuerdo {palabra} 008 de 2008"))
    assert f"{palabra} 044" in html and f"{palabra} 008" in html
    entry = manual.identificar(html)
    assert entry is not None
    assert (entry["numero"], entry["anio"]) == ("044", 2009)


def test_identificar_norma_sin_citas_sigue_funcionando():
    entry = manual.identificar(HTML_008)
    assert (entry["numero"], entry["anio"]) == ("008", 2008)


def test_identificar_entidad_desempata_mismo_numero(monkeypatch):
    seed = [
        manual.SEED[0] | {"d_i": "1", "tipo": "acuerdo", "numero": "001", "anio": 2009,
                          "entidad": "Consejo Superior Universitario"},
        manual.SEED[0] | {"d_i": "2", "tipo": "acuerdo", "numero": "001", "anio": 2009,
                          "entidad": "Consejo Académico"},
    ]
    monkeypatch.setattr(manual, "SEED", seed)
    html = "<p>ACUERDO 001 DE 2009</p><p>EL CONSEJO ACADÉMICO</p><p>ARTÍCULO 1. X.</p>"
    assert manual.identificar(html)["d_i"] == "2"


def _preparar(monkeypatch, tmp_path):
    manual_dir, cache_dir = tmp_path / "manual", tmp_path / "cache"
    manual_dir.mkdir()
    monkeypatch.setattr(manual, "MANUAL_DIR", manual_dir)
    monkeypatch.setattr(manual.config, "CACHE_DIR", cache_dir)
    monkeypatch.setattr(manual, "ingerir_todo", lambda: None)  # no re-ingerir
    return manual_dir, cache_dir


def test_importar_no_sobrescribe_si_dos_archivos_son_la_misma_norma(
        monkeypatch, tmp_path, capsys):
    manual_dir, cache_dir = _preparar(monkeypatch, tmp_path)
    (manual_dir / "a.html").write_text(HTML_008, encoding="utf-8")
    (manual_dir / "b.html").write_text(HTML_008.replace("Ámbito", "OTRA VERSIÓN"),
                                       encoding="utf-8")
    manual.importar()
    salida = capsys.readouterr().out
    assert "[conflicto] b.html y a.html" in salida
    guardado = (cache_dir / "doc_34983.html").read_text(encoding="utf-8")
    assert "Ámbito" in guardado and "OTRA VERSIÓN" not in guardado


def test_importar_no_sobrescribe_cache_previo_distinto(monkeypatch, tmp_path, capsys):
    manual_dir, cache_dir = _preparar(monkeypatch, tmp_path)
    cache_dir.mkdir()
    previo = cache_dir / "doc_34983.html"
    previo.write_text("contenido anterior", encoding="utf-8")
    (manual_dir / "a.html").write_text(HTML_008, encoding="utf-8")
    manual.importar()
    assert "[conflicto]" in capsys.readouterr().out
    assert previo.read_text(encoding="utf-8") == "contenido anterior"


def test_importar_dos_veces_el_mismo_archivo_no_es_conflicto(monkeypatch, tmp_path, capsys):
    manual_dir, _ = _preparar(monkeypatch, tmp_path)
    (manual_dir / "a.html").write_text(HTML_008, encoding="utf-8")
    manual.importar()
    manual.importar()
    assert "[conflicto]" not in capsys.readouterr().out
