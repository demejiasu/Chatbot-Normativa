"""Extracción de artículos citados (compartida por la ingesta y el agente)."""
import pytest

from app.citas import articulos_citados


@pytest.mark.parametrize("texto, esperado", [
    ("según el artículo 15", ["15"]),
    ("en los Artículos 9 y 10 de este estatuto", ["9", "10"]),
    ("los artículos 9, 10 y 11", ["9", "10", "11"]),
    ("ver arts. 9 y 10", ["9", "10"]),
    ("artículos 99 y 100", ["99", "100"]),
    ("ARTÍCULOS 4 y 5", ["4", "5"]),
    ("articulo 7", ["7"]),  # sin tilde
])
def test_reconoce_singular_plural_y_listas(texto, esperado):
    assert articulos_citados(texto) == esperado


def test_la_lista_termina_en_la_primera_palabra_que_no_es_numero():
    # Ni el parágrafo ni el número/año de la norma son artículos.
    assert articulos_citados("(Acuerdo 008 de 2008, artículos 9 y 15, parágrafo 2)") == ["9", "15"]
    assert articulos_citados("el artículo 15 y el Acuerdo 8 de 2008") == ["15"]
    assert articulos_citados("artículos 15 y 16 del Acuerdo 8 de 2008") == ["15", "16"]


def test_no_confunde_otras_palabras():
    assert articulos_citados("articulado de 2008, parte 3 y 4") == []
