"""Prueba de integración de la recuperación híbrida contra la BD real (Fase 2).

Requiere que la ingesta se haya ejecutado (python -m ingestion.run).
Si la BD está vacía, la prueba se omite.
"""
import pytest

from app import config, db, retriever


@pytest.fixture(scope="module", autouse=True)
def _requiere_datos():
    if db.contar_fragmentos() == 0:
        pytest.skip("BD vacía: ejecuta 'python -m ingestion.run' primero")


def test_recupera_algo_para_pregunta_comun():
    hits = retriever.recuperar("cancelación de asignatura")
    assert len(hits) > 0
    assert all("articulo" in h for h in hits)


def test_hits_traen_metadatos_de_norma():
    hits = retriever.recuperar("matrícula")
    assert hits[0]["titulo"]
    assert hits[0]["url_origen"].startswith("http")
    assert hits[0]["estado_vigencia"] in {"vigente", "modificada", "derogada", "desconocida"}


def test_busqueda_lexica_encuentra_identificador_exacto():
    # La búsqueda léxica debe reaccionar a un término presente en el corpus.
    hits = db.search_lexical("matrícula", top_k=5)
    assert len(hits) > 0


def test_busqueda_lexica_tolera_conjugaciones_y_tildes():
    # 'cancelo' (verbo, sin tilde) debe encontrar 'Cancelación de asignaturas'.
    hits = db.search_lexical("cancelo", top_k=5)
    assert any("ancelaci" in h["texto"] for h in hits)


def test_recupera_articulo_de_cancelacion():
    hits = retriever.recuperar("¿Cómo cancelo una asignatura?")
    # Con el corpus completo compiten normas transitorias (pandemia); basta con que
    # el artículo llegue al contexto que recibe el LLM (TOP_K).
    assert any("Cancelación de asignaturas" in h["texto"] for h in hits[:config.TOP_K])
