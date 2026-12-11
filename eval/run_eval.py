"""Evaluación del RAG (Fase 4).

Mide, sin necesidad de llamar a Claude, la calidad de la RECUPERACIÓN:
- Recall por temas (proxy): si los fragmentos recuperados contienen alguno de
  los términos esperados.
- Puesto del artículo esperado: para cada pregunta con "esperados" (norma +
  artículo), en qué posición de la lista de recuperar() aparece el primero de
  ellos. Con eso reporta aciertos en el top 3 y el MRR.

Uso:  python -m eval.run_eval
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from app import db, retriever

PREGUNTAS = Path(__file__).resolve().parent / "preguntas.json"
TOP_ACIERTO = 3


def _norm(s: str) -> str:
    s = s.lower()
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def puesto_esperado(hits: list[dict], esperados: list[dict]) -> int | None:
    """Posición (desde 1) del primer hit que sea uno de los artículos esperados.

    Un artículo puede estar partido en varios fragmentos: cuenta cualquiera.
    Devuelve None si ninguno aparece en la lista.
    """
    claves = {(e["norma"], str(e["articulo"])) for e in esperados}
    for i, h in enumerate(hits, 1):
        if (h["titulo"], str(h["articulo"])) in claves:
            return i
    return None


def resumen_puestos(puestos: list[int | None], top: int = TOP_ACIERTO) -> dict:
    """Aciertos en el top `top` y MRR (1/puesto; 0 si no aparece)."""
    n = len(puestos)
    if n == 0:
        return {"evaluadas": 0, "aciertos_top": 0, "mrr": 0.0}
    return {
        "evaluadas": n,
        "aciertos_top": sum(1 for p in puestos if p is not None and p <= top),
        "mrr": round(sum(1 / p for p in puestos if p) / n, 3),
    }


def esperados_inexistentes(casos: list[dict]) -> list[str]:
    """Esperados que no existen en la base (errata en la norma o el artículo)."""
    conn = db._connect()
    faltan = []
    try:
        for caso in casos:
            for e in caso.get("esperados", []):
                fila = conn.execute(
                    """SELECT 1 FROM fragmentos f JOIN documentos d ON d.id = f.documento_id
                       WHERE d.titulo = ? AND f.articulo = ? LIMIT 1""",
                    (e["norma"], str(e["articulo"]))).fetchone()
                if not fila:
                    faltan.append(f'{e["norma"]} · art {e["articulo"]} '
                                  f'({caso["pregunta"]})')
    finally:
        conn.close()
    return faltan


def evaluar() -> dict:
    casos = json.loads(PREGUNTAS.read_text(encoding="utf-8"))
    total = len(casos)
    aciertos = 0
    puestos: list[int | None] = []
    detalle = []
    for caso in casos:
        hits = retriever.recuperar(caso["pregunta"])
        blob = _norm(" ".join(h["texto"] for h in hits))
        encontrados = [t for t in caso["temas"] if _norm(t) in blob]
        acierto = len(encontrados) > 0
        aciertos += int(acierto)
        puesto = None
        expandido = False
        if caso.get("esperados"):
            puesto = puesto_esperado(hits, caso["esperados"])
            puestos.append(puesto)
            expandido = bool(puesto and hits[puesto - 1].get("expandido"))
        detalle.append({
            "pregunta": caso["pregunta"],
            "hits": len(hits),
            "temas_encontrados": encontrados,
            "acierto": acierto,
            "tiene_esperados": bool(caso.get("esperados")),
            "puesto": puesto,
            "expandido": expandido,
        })
    return {
        "total": total,
        "aciertos": aciertos,
        "recall": round(aciertos / total, 3) if total else 0.0,
        "articulo": resumen_puestos(puestos),
        "faltan_en_base": esperados_inexistentes(casos),
        "detalle": detalle,
    }


def main() -> None:
    if db.contar_fragmentos() == 0:
        print("BD vacía. Ejecuta primero: python -m ingestion.run")
        return
    r = evaluar()
    print(f"\n=== Evaluación de recuperación RAG ===")
    print(f"Preguntas: {r['total']} | Aciertos: {r['aciertos']} | "
          f"Recall (proxy): {r['recall']:.1%}\n")
    for d in r["detalle"]:
        marca = "OK " if d["acierto"] else "-- "
        if not d["tiene_esperados"]:
            puesto = "sin esperado"
        elif d["puesto"] is None:
            puesto = f"fuera ({d['hits']} hits)"
        else:
            puesto = f"puesto {d['puesto']}" + (" (expansión)" if d["expandido"] else "")
        print(f"{marca}[{puesto:>18}] {d['pregunta']}")
        if not d["acierto"]:
            print(f"       (sin temas esperados en los fragmentos recuperados)")
    a = r["articulo"]
    print(f"\nArtículo esperado ({a['evaluadas']} preguntas): "
          f"top {TOP_ACIERTO}: {a['aciertos_top']}/{a['evaluadas']} | MRR: {a['mrr']:.3f}")
    for f in r["faltan_en_base"]:
        print(f"  AVISO: no está en la base: {f}")
    # Umbral de regresión: útil para CI.
    umbral = 0.70
    print(f"\nUmbral mínimo de recall: {umbral:.0%} -> "
          f"{'PASA' if r['recall'] >= umbral else 'FALLA'}")


if __name__ == "__main__":
    main()
