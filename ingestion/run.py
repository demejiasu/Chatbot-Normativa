"""Orquestador de ingesta (Fase 1).

Uso:  python -m ingestion.run

Puebla la base con el seed normativo. El seed está curado manualmente (el plan
exige un dueño humano del corpus): cada entrada declara metadatos de ámbito,
nivel y tipo, que no se pueden inferir de forma fiable solo del texto.
"""
from __future__ import annotations

from datetime import date

from app import config, db, embeddings
from ingestion import fetch, parse

# Seed curado. d_i es el identificador del documento en el repositorio legal
# (atributo data-nroid del buscador avanzado de legal.unal.edu.co).
# Sólo normas que aplican a la sede Manizales: nacionales (todas las sedes) y
# las propias de la sede. Se excluyen deliberadamente las de otras sedes.
CSU = "Consejo Superior Universitario"
CA = "Consejo Académico"
RECT = "Rectoría"
VRA = "Vicerrectoría Académica"
SG = "Secretaría General"


def _n(d_i, tipo, numero, anio, entidad, nivel="ambos", ambito="nacional"):
    return {"d_i": d_i, "tipo": tipo, "numero": numero, "anio": anio,
            "entidad": entidad, "ambito": ambito, "nivel": nivel}


SEED = [
    # Estatuto Estudiantil (académico) y normas que lo modifican/reglamentan.
    _n("34983", "estatuto", "008", 2008, CSU),
    _n("47352", "acuerdo", "040", 2012, CSU),
    _n("34725", "acuerdo", "033", 2008, CSU),
    _n("69337", "acuerdo", "155", 2014, CSU),
    _n("48526", "acuerdo", "059", 2012, CSU),
    _n("48527", "acuerdo", "060", 2012, CSU),
    _n("48852", "acuerdo", "062", 2012, CSU),
    _n("35465", "acuerdo", "037", 2009, CSU),
    _n("38986", "acuerdo", "027", 2010, CSU),
    _n("97347", "acuerdo", "340", 2020, CSU),
    _n("98050", "acuerdo", "350", 2021, CSU),
    _n("98468", "acuerdo", "355", 2021, CSU),
    _n("99859", "acuerdo", "001", 2022, CSU),
    _n("105923", "acuerdo", "019", 2023, CSU),
    _n("110190", "acuerdo", "028", 2024, CSU),
    _n("112906", "acuerdo", "011", 2025, CSU),
    # Estatuto Estudiantil de Bienestar y Convivencia.
    _n("37192", "acuerdo", "044", 2009, CSU),
    # Consejo Académico.
    _n("35443", "acuerdo", "070", 2009, CA),
    _n("34127", "acuerdo", "014", 2008, CA),
    _n("34492", "acuerdo", "001", 2009, CA),
    _n("50626", "acuerdo", "054", 2012, CA),
    _n("66330", "acuerdo", "089", 2014, CA),
    # Resoluciones reglamentarias.
    _n("116451", "resolucion", "785", 2026, RECT),
    _n("36920", "resolucion", "037", 2010, RECT),
    _n("69990", "resolucion", "035", 2014, VRA),
    _n("113211", "resolucion", "011", 2025, VRA),
    _n("34645", "resolucion", "235", 2009, VRA),
    _n("37581", "resolucion", "279", 2009, VRA),
    _n("62849", "resolucion", "012", 2014, VRA),
    _n("92372", "resolucion", "047", 2018, SG),
]

# Normas propias de la sede Manizales (seleccionadas del Consejo de Sede y
# facultades). Se completan en ingestion/seed_manizales.py.
try:
    from ingestion.seed_manizales import SEED_MANIZALES
    SEED += SEED_MANIZALES
except ImportError:
    pass


def titulo_de(entry: dict) -> str:
    """Título inequívoco para citar: tipo + número + año + entidad emisora."""
    tipo = {"estatuto": "Acuerdo", "acuerdo": "Acuerdo",
            "resolucion": "Resolución", "circular": "Circular"}[entry["tipo"]]
    entidad = entry.get("entidad")
    de = ""
    if entidad:
        art = "de la" if entidad.split()[0].endswith(("ía", "ia")) else "del"
        de = f" {art} {entidad}"
    return f"{tipo} {entry['numero']} de {entry['anio']}{de}"


def _vigencia_desde_relaciones(relaciones: list[dict], preambulo: str = "") -> str:
    """Deriva el estado de vigencia a partir del grafo de relaciones.

    Regla conservadora: si otras normas la modifican/reglamentan, queda
    'modificada'; si la derogan, 'derogada'; si no hay señales, 'vigente'.
    Ante ambigüedad real preferimos 'modificada' a 'vigente' para no dar
    falsa seguridad.
    """
    # Sólo se considera derogada TODA la norma si la nota de derogatoria está en
    # el encabezado (antes del primer artículo); una derogatoria de un artículo
    # suelto deja la norma como 'modificada'.
    if parse.extraer_relaciones(preambulo) and any(
            r["tipo"] == "deroga" for r in parse.extraer_relaciones(preambulo)):
        return "derogada"
    tipos = {r["tipo"] for r in relaciones}
    if "deroga" in tipos:
        return "modificada"
    if {"modifica", "reglamenta", "adiciona", "suspende"} & tipos:
        return "modificada"
    return "vigente"


def ingerir_documento(entry: dict) -> None:
    html = fetch.fetch_documento(entry["d_i"])
    texto = parse.extraer_texto(html)
    titulo = titulo_de(entry)
    epigrafe = parse.extraer_epigrafe(texto)
    relaciones = parse.extraer_relaciones(texto)
    vigencia = _vigencia_desde_relaciones(relaciones, parse.preambulo(texto))

    doc = {
        "tipo": entry["tipo"],
        "numero": entry["numero"],
        "anio": entry["anio"],
        "titulo": titulo,
        "url_origen": fetch.url_de(entry["d_i"]),
        "ambito": entry["ambito"],
        "nivel": entry["nivel"],
        "estado_vigencia": vigencia,
        "fecha_consulta": date.today().isoformat(),
        "hash_contenido": fetch.hash_contenido(html),
        "texto_completo": texto,
    }
    doc_id = db.insert_documento(doc)

    # Grafo de relaciones.
    for rel in relaciones:
        db.insert_relacion(
            doc_id, rel["texto_destino"], rel["tipo"],
            rel["alcance_articulo"], rel["fecha_efecto"],
        )

    # Fragmentos + embeddings.
    chunks = parse.chunk_por_articulo(texto)
    for ch in chunks:
        meta = {
            "norma": titulo,
            "articulo": ch["articulo"],
            "capitulo": ch["capitulo"],
            "url": doc["url_origen"],
            "referencias": ch["referencias"],
            "estado_vigencia": vigencia,
        }
        vec = embeddings.embed(f"{titulo} {epigrafe} {ch['capitulo']} {ch['texto']}")
        db.insert_fragmento(doc_id, ch["articulo"], ch["capitulo"],
                            ch["texto"], meta, vec)

    print(f"  {titulo} — {epigrafe[:90]}")
    print(f"    vigencia derivada: {vigencia}")
    print(f"    relaciones: {len(relaciones)} | fragmentos: {len(chunks)}")


def main() -> None:
    print("Inicializando base de datos...")
    db.init_db()
    print(f"sqlite-vec disponible: {db.vec_available()}")
    print("Ingiriendo seed normativo...")
    for entry in SEED:
        try:
            ingerir_documento(entry)
        except Exception as e:  # una norma caída no tumba toda la ingesta
            print(f"  ERROR en d_i={entry['d_i']}: {e}")
    print(f"\nListo. Fragmentos totales en BD: {db.contar_fragmentos()}")


if __name__ == "__main__":
    main()
