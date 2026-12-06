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
    # 1) Lo más fiable: el navegador anota la URL de origen al guardar la página
    #    ("<!-- saved from url=(NN)https://...doc.jsp?d_i=NNN -->").
    m = re.search(r"saved from url=\(\d+\)\S*?[?&]d_i=(\d+)", html[:2000])
    if m:
        por_id = {e["d_i"]: e for e in SEED}
        if m.group(1) in por_id:
            return por_id[m.group(1)]
    # 2) Respaldo: el título de la norma en el encabezado. Muchas normas citan
    #    otras (p. ej. el Acuerdo 008 de 2008) en su preámbulo, así que gana la
    #    mención que aparece PRIMERO, no la primera entrada del SEED que coincida.
    encabezado = _normaliza(parse.preambulo(parse.extraer_texto(html))[:3000])
    candidatos = []
    for entry in SEED:
        tipo = "RESOLUCION" if entry["tipo"] == "resolucion" else "ACUERDO"
        num = str(int(entry["numero"]))
        patron = rf"{tipo}\s+(?:N[OUº°.]*\s*)?0*{num}\s+DE\s+{entry['anio']}"
        hallado = re.search(patron, encabezado)
        if hallado:
            entidad = _normaliza(entry.get("entidad", ""))
            # Si el mismo número/año existe en varias entidades, gana la que aparece.
            candidatos.append((hallado.start(), not (entidad and entidad in encabezado), entry))
    if not candidatos:
        return None
    candidatos.sort(key=lambda c: (c[0], c[1]))
    return candidatos[0][2]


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
