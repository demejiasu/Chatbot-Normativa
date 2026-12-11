"""Extracción de números de artículo citados en un texto.

La comparten la ingesta (referencias cruzadas para expandir el contexto) y el
agente (validación de las citas de la respuesta), para que ambos entiendan
igual una cita. Reconoce singular y plural, y listas de artículos:

    "artículo 15"             -> ["15"]
    "Artículos 9 y 10"        -> ["9", "10"]
    "artículos 9, 10 y 11"    -> ["9", "10", "11"]
    "arts. 9 y 10"            -> ["9", "10"]

La lista termina en la primera palabra que no sea un número, "," o "y"/"e":
en "artículo 15, parágrafo 2" solo se toma el 15.
"""
from __future__ import annotations

import re

_NUM = r"\d+[A-Za-z]?"
RE_CITA_ARTICULOS = re.compile(
    rf"(?:\bart[íi]culos?\b|\barts\.)\s*({_NUM}(?:\s*(?:,|\by\b|\be\b)\s*{_NUM})*)",
    re.IGNORECASE,
)
_RE_NUM = re.compile(_NUM)


def articulos_citados(texto: str) -> list[str]:
    """Números de artículo citados, en orden de aparición (con repetidos)."""
    numeros: list[str] = []
    for m in RE_CITA_ARTICULOS.finditer(texto):
        numeros += _RE_NUM.findall(m.group(1))
    return numeros
