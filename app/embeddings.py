"""Generación de embeddings.

Por defecto usa un embedding LOCAL determinista (hashing de n-gramas de
caracteres y palabras) que no requiere API ni red, para que el RAG sea
ejecutable y verificable en cualquier entorno. Para producción, sustituir
`embed()` por una llamada a un proveedor real (Voyage/OpenAI) manteniendo
la misma firma y la dimensión declarada en config.EMBED_DIM.

El embedding local no es semánticamente tan potente como uno neuronal, por eso
la recuperación es HÍBRIDA (vectorial + léxica), lo que compensa en el dominio
legal donde los identificadores exactos pesan mucho.
"""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata

from app import config


def _normaliza(texto: str) -> str:
    texto = texto.lower()
    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    return texto


def _tokens(texto: str) -> list[str]:
    t = _normaliza(texto)
    palabras = re.findall(r"[a-z0-9]+", t)
    toks = list(palabras)
    # Bigramas de palabras: capturan "cancelacion asignatura", "reserva cupo".
    toks += [f"{palabras[i]}_{palabras[i+1]}" for i in range(len(palabras) - 1)]
    # Trigramas de caracteres sobre el texto compacto: robustez a variantes.
    compacto = "".join(palabras)
    toks += [compacto[i:i + 3] for i in range(len(compacto) - 2)]
    return toks


def embed(texto: str) -> list[float]:
    """Vector denso determinista normalizado a norma unitaria."""
    dim = config.EMBED_DIM
    vec = [0.0] * dim
    for tok in _tokens(texto):
        h = hashlib.md5(tok.encode("utf-8")).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        signo = 1.0 if h[4] & 1 else -1.0
        vec[idx] += signo
    norma = math.sqrt(sum(x * x for x in vec))
    if norma:
        vec = [x / norma for x in vec]
    return vec
