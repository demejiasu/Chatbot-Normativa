"""Parseo y chunking de documentos normativos.

- Extrae texto plano del HTML.
- Divide por ARTÍCULO conservando el CAPÍTULO/TÍTULO vigente (encabezado de
  contexto), con una política de tamaño máximo para artículos muy largos.
- Extrae referencias cruzadas (menciones a otros artículos) para la expansión
  de contexto en la recuperación.
- Extrae relaciones normativas (Modificado/Reglamentado/Derogado/Adicionado por
  Acuerdo/Resolución N de AAAA) para poblar el grafo del que se deriva la vigencia.
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

# Encabezado de artículo, siempre al inicio de línea para no confundirlo con
# referencias inline como "del artículo 1". Dos formas:
# - "ARTÍCULO N" en mayúsculas (formato del Acuerdo 008 de 2008);
# - "Artículo N." en tipo oración, que exige el punto (o ':' '-') tras el número
#   para no tomar líneas como "Artículo 1 del Acuerdo ...". El número puede venir
#   en la línea siguiente ("Artículo\n56.") por cómo el navegador guarda la página.
RE_ARTICULO = re.compile(
    r"(?:^|\n)\s*(?:ART[ÍI]CULO\s+(\d+[A-Za-z]?)\s*\.?"
    r"|Art[íi]culo\s+(\d+[A-Za-z]?)\s*[°º]?(?=\s*[.:\-–])\s*[.:\-–]?)",
    re.MULTILINE,
)
RE_CAPITULO = re.compile(r"\b(CAP[ÍI]TULO|T[ÍI]TULO)\s+([IVXLC]+|\d+)\b", re.IGNORECASE)
RE_REF_CRUZADA = re.compile(r"art[íi]culos?\s+(\d+[A-Za-z]?)", re.IGNORECASE)

RE_RELACION = re.compile(
    r"(Modificad[oa]|Reglamentad[oa]|Derogad[oa]|Adicionad[oa]|Suspendid[oa]|Sustituid[oa])"
    r"\s+por\s+(?:la\s+|el\s+|los\s+|las\s+)?"
    r"((?:arts?\.\s*[\d\sa,y-]+,?\s*)?"
    r"(?:Acuerdo|Resoluci[óo]n|Circular)[^.;]{0,90}?\d{4})",
    re.IGNORECASE,
)

TIPO_RELACION = {
    "modificad": "modifica", "reglamentad": "reglamenta",
    "derogad": "deroga", "adicionad": "adiciona",
    "suspendid": "suspende", "sustituid": "modifica",
}


def extraer_texto(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    texto = soup.get_text("\n")
    # Normalizar espacios y líneas en blanco múltiples.
    lineas = [ln.strip() for ln in texto.splitlines()]
    lineas = [ln for ln in lineas if ln]
    return "\n".join(lineas)


def extraer_titulo(texto: str) -> str:
    for ln in texto.splitlines():
        if re.match(r"(ACUERDO|RESOLUCI[ÓO]N|CIRCULAR)\s+\d+", ln, re.IGNORECASE):
            return ln.strip()
    return texto.splitlines()[0] if texto else "Documento normativo"


def preambulo(texto: str) -> str:
    """Texto antes del primer 'ARTÍCULO N' (encabezado, epígrafe, considerandos)."""
    m = RE_ARTICULO.search(texto)
    return texto[: m.start()] if m else texto[:1500]


def extraer_epigrafe(texto: str) -> str:
    """Objeto de la norma: '"Por el cual se ..."' del encabezado."""
    m = re.search(r"[\"“]?\s*(Por (?:el|la|medio de)[^\"”]{10,400})", preambulo(texto),
                  re.IGNORECASE)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def chunk_por_articulo(texto: str, max_chars: int = 2000) -> list[dict]:
    """Devuelve lista de {articulo, capitulo, texto, referencias}."""
    chunks: list[dict] = []
    capitulo_actual = ""
    # Partir en las fronteras de 'ARTÍCULO N': [preambulo, (num1, cuerpo1), ...]
    encabezados = list(RE_ARTICULO.finditer(texto))
    preambulo = texto[: encabezados[0].start()] if encabezados else texto
    piezas = [""]
    for k, m in enumerate(encabezados):
        fin = encabezados[k + 1].start() if k + 1 < len(encabezados) else len(texto)
        piezas += [m.group(1) or m.group(2), texto[m.end():fin]]
    m_cap = list(RE_CAPITULO.finditer(preambulo))
    if m_cap:
        capitulo_actual = m_cap[-1].group(0)

    i = 1
    while i < len(piezas) - 1:
        num = piezas[i]
        cuerpo = piezas[i + 1]
        # Actualizar capítulo si aparece dentro del cuerpo.
        caps = list(RE_CAPITULO.finditer(cuerpo))
        cap_local = caps[-1].group(0) if caps else capitulo_actual
        if caps:
            capitulo_actual = cap_local

        cuerpo_limpio = cuerpo.strip()
        referencias = sorted(set(RE_REF_CRUZADA.findall(cuerpo_limpio)) - {num})

        texto_frag = f"ARTÍCULO {num}. {cuerpo_limpio}"
        # Política de tamaño: dividir artículos largos por parágrafos/frases.
        for sub in _dividir(texto_frag, max_chars):
            chunks.append({
                "articulo": num,
                "capitulo": capitulo_actual,
                "texto": sub,
                "referencias": referencias,
            })
        i += 2
    return chunks


def _dividir(texto: str, max_chars: int) -> list[str]:
    if len(texto) <= max_chars:
        return [texto]
    partes, actual = [], ""
    for frase in re.split(r"(?<=[.;])\s+", texto):
        if len(actual) + len(frase) > max_chars and actual:
            partes.append(actual.strip())
            actual = ""
        actual += frase + " "
    if actual.strip():
        partes.append(actual.strip())
    return partes


def extraer_relaciones(texto: str) -> list[dict]:
    relaciones = []
    for m in RE_RELACION.finditer(texto):
        verbo = m.group(1).lower()
        tipo = next((v for k, v in TIPO_RELACION.items() if verbo.startswith(k)), "modifica")
        destino = re.sub(r"\s+", " ", m.group(2)).strip().rstrip(".,")
        anio = re.search(r"(\d{4})", destino)
        alcance = re.search(r"arts?\.\s*([\d\sa,y-]+)", destino, re.IGNORECASE)
        relaciones.append({
            "tipo": tipo,
            "texto_destino": destino,
            "fecha_efecto": anio.group(1) if anio else None,
            "alcance_articulo": alcance.group(1).strip() if alcance else None,
        })
    return relaciones
