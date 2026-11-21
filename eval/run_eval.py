"""Evaluación del RAG (Fase 4).

Mide, sin necesidad de llamar a Claude, la calidad de la RECUPERACIÓN:
para cada pregunta del set, verifica si los fragmentos recuperados contienen
los términos/temas esperados (proxy de recall). Reporta la tasa de aciertos.

Uso:  python -m eval.run_eval
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from app import db, retriever

PREGUNTAS = Path(__file__).resolve().parent / "preguntas.json"


def _norm(s: str) -> str:
    s = s.lower()
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def evaluar() -> dict:
    casos = json.loads(PREGUNTAS.read_text(encoding="utf-8"))
    total = len(casos)
    aciertos = 0
    detalle = []
    for caso in casos:
        hits = retriever.recuperar(caso["pregunta"])
        blob = _norm(" ".join(h["texto"] for h in hits))
        encontrados = [t for t in caso["temas"] if _norm(t) in blob]
        acierto = len(encontrados) > 0
        aciertos += int(acierto)
        detalle.append({
            "pregunta": caso["pregunta"],
            "hits": len(hits),
            "temas_encontrados": encontrados,
            "acierto": acierto,
        })
    return {
        "total": total,
        "aciertos": aciertos,
        "recall": round(aciertos / total, 3) if total else 0.0,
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
        print(f"{marca}[{d['hits']} hits] {d['pregunta']}")
        if not d["acierto"]:
            print(f"       (sin temas esperados en los fragmentos recuperados)")
    # Umbral de regresión: útil para CI.
    umbral = 0.70
    print(f"\nUmbral mínimo de recall: {umbral:.0%} -> "
          f"{'PASA' if r['recall'] >= umbral else 'FALLA'}")


if __name__ == "__main__":
    main()
