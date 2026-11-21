"""Recuperación híbrida (Fase 2).

Combina búsqueda vectorial (semántica) y léxica (identificadores exactos como
'Acuerdo 008' o 'artículo 14'), fusiona por Reciprocal Rank Fusion, y expande
el contexto trayendo los artículos referenciados por los fragmentos recuperados.
"""
from __future__ import annotations

from app import config, db, embeddings


# Peso de cada lista en la fusión. El embedding local (hash) es ruidoso, así
# que la búsqueda léxica (BM25 con raíces) pesa más. Si se cambia a embeddings
# neuronales reales, conviene volver a pesos parejos y medir con eval/.
PESO_VECTORIAL = 1.0
PESO_LEXICO = 3.0


def _rrf(listas: list[list[dict]], k: int = 60,
         pesos: list[float] | None = None) -> list[dict]:
    """Reciprocal Rank Fusion (ponderado) de varias listas rankeadas."""
    pesos = pesos or [1.0] * len(listas)
    puntajes: dict[int, float] = {}
    por_id: dict[int, dict] = {}
    for lista, peso in zip(listas, pesos):
        for rank, hit in enumerate(lista):
            fid = hit["fragmento_id"]
            puntajes[fid] = puntajes.get(fid, 0.0) + peso / (k + rank + 1)
            por_id[fid] = hit
    fusion = []
    for fid, p in sorted(puntajes.items(), key=lambda x: x[1], reverse=True):
        hit = dict(por_id[fid])
        hit["score_fusion"] = p
        fusion.append(hit)
    return fusion


def recuperar(pregunta: str, top_k: int = config.TOP_K,
              ambito: str | None = None, nivel: str | None = None) -> list[dict]:
    qvec = embeddings.embed(pregunta)
    vec_hits = db.search_vector(qvec, top_k * 2)
    lex_hits = db.search_lexical(pregunta, top_k * 2)
    fusion = _rrf([vec_hits, lex_hits], pesos=[PESO_VECTORIAL, PESO_LEXICO])

    # Filtros por ámbito/nivel (si se especifican).
    def pasa(h: dict) -> bool:
        if ambito and h["ambito"] not in (ambito, "nacional"):
            return False
        if nivel and h["nivel"] not in (nivel, "ambos"):
            return False
        return True

    fusion = [h for h in fusion if pasa(h)]
    top = fusion[:top_k]

    # Expansión de contexto: traer artículos referenciados por los top hits,
    # siempre dentro de la MISMA norma (el 'artículo 15' de otra norma es otra cosa).
    refs: dict[int, set[str]] = {}
    ya = {(h["documento_id"], h["articulo"]) for h in top}
    for h in top:
        for r in h["metadatos"].get("referencias", []):
            if (h["documento_id"], r) not in ya:
                refs.setdefault(h["documento_id"], set()).add(r)
    extra: list[dict] = []
    for doc_id, arts in refs.items():
        extra += db.fragmentos_por_articulos(doc_id, arts)
    for e in extra:
        e["score_fusion"] = 0.0
        e["expandido"] = True
    top = top + extra[:top_k // 2]  # acotado

    return top
