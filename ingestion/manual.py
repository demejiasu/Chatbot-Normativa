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
    """Encuentra la entrada del SEED a la que corresponde el documento.

    El preámbulo suele citar otras normas en sus considerandos ("Que el Acuerdo
    008 de 2008..."), así que no basta con que el título aparezca: gana la norma
    cuyo título aparece PRIMERO en el encabezado. La entidad emisora solo
    desempata cuando el mismo tipo/número/año coincide en la misma posición
    (p. ej. un Acuerdo 001 de 2009 del CSU y otro del Consejo Académico).
    """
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
        # Acepta "ACUERDO 044", "ACUERDO No. 044", "ACUERDO Nº 044" y
        # "ACUERDO NÚMERO 044" (_normaliza ya quitó la tilde: NUMERO).
        patron = (rf"{tipo}\s+(?:(?:NUMERO|N[OUº°.]*)\s*)?"
                  rf"0*{num}\s+DE\s+{entry['anio']}")
        m = re.search(patron, encabezado)
        if m:
            entidad = _normaliza(entry.get("entidad", ""))
            menciona_entidad = bool(entidad) and entidad in encabezado
            candidatos.append((m.start(), not menciona_entidad, entry))
    if not candidatos:
        return None
    # Menor posición primero; a igual posición, la entidad mencionada primero.
    candidatos.sort(key=lambda c: (c[0], c[1]))
    return candidatos[0][2]


def enlaces() -> None:
    faltan = [e for e in SEED if not (config.CACHE_DIR / f"doc_{e['d_i']}.html").exists()]
    print(f"Normas pendientes de descargar ({len(faltan)}):\n")
    for e in faltan:
        print(f"- {titulo_de(e)}\n  {fetch.url_de(e['d_i'])}")


def _mismo_contenido(destino: Path, html: str) -> bool:
    """Compara ignorando saltos de línea (write_text en Windows escribe \\r\\n)."""
    previo = destino.read_bytes().decode("utf-8", errors="replace")
    return previo.replace("\r", "") == html.replace("\r", "")


def importar() -> None:
    MANUAL_DIR.mkdir(parents=True, exist_ok=True)
    archivos = sorted(p for p in MANUAL_DIR.iterdir()
                      if p.suffix.lower() in {".html", ".htm"})
    if not archivos:
        print(f"No hay archivos .html en {MANUAL_DIR}")
        return
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    importados = 0
    conflictos = 0
    vistos: dict[str, str] = {}  # d_i -> nombre del archivo que ya lo ocupó en esta corrida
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
        if entry["d_i"] in vistos:
            conflictos += 1
            print(f"  [conflicto] {p.name} y {vistos[entry['d_i']]} se identifican como "
                  f"{titulo_de(entry)}. Se conserva {vistos[entry['d_i']]}; "
                  f"revisa cuál es el correcto.")
            continue
        if destino.exists() and not _mismo_contenido(destino, html):
            conflictos += 1
            print(f"  [conflicto] {p.name} -> {titulo_de(entry)}: ya existe {destino.name} "
                  f"en el caché con otro contenido. No se sobrescribe; si el nuevo es el "
                  f"correcto, borra {destino.name} a mano y vuelve a importar.")
            continue
        vistos[entry["d_i"]] = p.name
        destino.write_text(html, encoding="utf-8")
        importados += 1
        print(f"  [ok] {p.name} -> {titulo_de(entry)}")
    if conflictos:
        print(f"\nConflictos sin resolver: {conflictos} (no se sobrescribió nada).")
    print(f"\nImportados: {importados}/{len(archivos)}. Re-ingiriendo...\n")
    if importados:
        ingerir_todo()


if __name__ == "__main__":
    enlaces() if "--enlaces" in sys.argv else importar()
