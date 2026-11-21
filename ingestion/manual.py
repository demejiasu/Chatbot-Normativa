"""Importación manual de normas guardadas desde el navegador.

El repositorio legal (legal.unal.edu.co) exige reCAPTCHA para ver el texto de
cada norma, así que la descarga automática no es posible ni deseable. Flujo:

1. Abre cada enlace de `python -m ingestion.manual --enlaces` en tu navegador,
   resuelve la verificación y guarda la página (Ctrl+S, "Página web, solo HTML")
   en la carpeta data/manual/. El nombre del archivo da igual.
2. Ejecuta `python -m ingestion.manual`. Cada archivo se identifica por su
   contenido (tipo, número y año de la norma), se copia al caché como
   doc_<d_i>.html y luego se re-ejecuta la ingesta completa.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from charset_normalizer import from_bytes

from app import config
from ingestion import fetch, parse
from ingestion.run import SEED, main as ingerir_todo, titulo_de

MANUAL_DIR = config.ROOT / "data" / "manual"


def _leer(path: Path) -> str:
    raw = path.read_bytes()
    mejor = from_bytes(raw).best()
    return str(mejor) if mejor else raw.decode("latin-1", errors="replace")


def _normaliza(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s.upper())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def identificar(html: str) -> dict | None:
    """Encuentra la entrada del SEED a la que corresponde el documento."""
    encabezado = _normaliza(parse.preambulo(parse.extraer_texto(html))[:3000])
    candidatos = []
    for entry in SEED:
        tipo = "RESOLUCION" if entry["tipo"] == "resolucion" else "ACUERDO"
        num = str(int(entry["numero"]))
        patron = rf"{tipo}\s+(?:N[OUº°.]*\s*)?0*{num}\s+DE\s+{entry['anio']}"
        if re.search(patron, encabezado):
            entidad = _normaliza(entry.get("entidad", ""))
            candidatos.append((entidad and entidad in encabezado, entry))
    if not candidatos:
        return None
    # Si el mismo número/año existe en varias entidades, gana la que aparece.
    candidatos.sort(key=lambda c: c[0], reverse=True)
    return candidatos[0][1]


def enlaces() -> None:
    faltan = [e for e in SEED if not (config.CACHE_DIR / f"doc_{e['d_i']}.html").exists()]
    print(f"Normas pendientes de descargar ({len(faltan)}):\n")
    for e in faltan:
        print(f"- {titulo_de(e)}\n  {fetch.url_de(e['d_i'])}")


def importar() -> None:
    MANUAL_DIR.mkdir(parents=True, exist_ok=True)
    archivos = sorted(p for p in MANUAL_DIR.iterdir()
                      if p.suffix.lower() in {".html", ".htm"})
    if not archivos:
        print(f"No hay archivos .html en {MANUAL_DIR}")
        return
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    importados = 0
    for p in archivos:
        html = _leer(p)
        if fetch.es_captcha(html):
            print(f"  [captcha] {p.name}: se guardó la página de verificación, no la norma")
            continue
        entry = identificar(html)
        if entry is None:
            print(f"  [?] {p.name}: no corresponde a ninguna norma del seed")
            continue
        destino = config.CACHE_DIR / f"doc_{entry['d_i']}.html"
        destino.write_text(html, encoding="utf-8")
        importados += 1
        print(f"  [ok] {p.name} -> {titulo_de(entry)}")
    print(f"\nImportados: {importados}/{len(archivos)}. Re-ingiriendo...\n")
    if importados:
        ingerir_todo()


if __name__ == "__main__":
    enlaces() if "--enlaces" in sys.argv else importar()
