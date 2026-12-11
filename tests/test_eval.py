"""Pruebas de las métricas de eval/run_eval.py (sin base de datos)."""
from eval.run_eval import puesto_esperado, resumen_puestos

N008 = "Acuerdo 008 de 2008 del Consejo Superior Universitario"
N340 = "Acuerdo 340 de 2020 del Consejo Superior Universitario"


def _hit(norma, art):
    return {"titulo": norma, "articulo": art}


def test_puesto_del_primer_esperado():
    hits = [_hit(N340, "4"), _hit(N008, "18"), _hit(N008, "15")]
    assert puesto_esperado(hits, [{"norma": N008, "articulo": "15"}]) == 3


def test_puesto_con_varios_esperados_toma_el_mejor():
    hits = [_hit(N008, "45"), _hit(N008, "44")]
    esperados = [{"norma": N008, "articulo": "44"}, {"norma": N008, "articulo": "45"}]
    assert puesto_esperado(hits, esperados) == 1


def test_mismo_articulo_de_otra_norma_no_cuenta():
    hits = [_hit(N340, "15")]
    assert puesto_esperado(hits, [{"norma": N008, "articulo": "15"}]) is None


def test_articulo_numerico_en_json_casa_con_texto():
    assert puesto_esperado([_hit(N008, "15")], [{"norma": N008, "articulo": 15}]) == 1


def test_resumen_top3_y_mrr():
    r = resumen_puestos([1, 4, None, 2])
    assert r["evaluadas"] == 4
    assert r["aciertos_top"] == 2
    # (1 + 1/4 + 0 + 1/2) / 4 = 0.4375
    assert r["mrr"] == 0.438


def test_resumen_vacio():
    assert resumen_puestos([]) == {"evaluadas": 0, "aciertos_top": 0, "mrr": 0.0}
