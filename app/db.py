"""Capa de datos.

Almacén relacional + vectorial sobre SQLite. Intenta usar la extensión
`sqlite-vec` para la búsqueda vectorial nativa; si no está disponible en el
entorno, recae en una búsqueda por coseno en Python (correcta, solo más lenta).

El esquema refleja el modelo del plan: documentos, fragmentos, el grafo
`relaciones_normas` del que se DERIVA la vigencia, y conversaciones anónimas
con auditoría de qué fragmentos y versión de corpus respondieron.
"""
from __future__ import annotations

import json
import math
import sqlite3
import struct
from pathlib import Path
from typing import Iterable

from app import config

_VEC_OK = False


def _connect() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    global _VEC_OK
    try:
        conn.enable_load_extension(True)
        import sqlite_vec  # type: ignore

        sqlite_vec.load(conn)
        _VEC_OK = True
    except Exception:
        _VEC_OK = False
    return conn


def vec_available() -> bool:
    return _VEC_OK


def init_db() -> None:
    conn = _connect()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS documentos (
            id INTEGER PRIMARY KEY,
            tipo TEXT,              -- acuerdo | resolucion | circular | estatuto
            numero TEXT,
            anio INTEGER,
            titulo TEXT,
            url_origen TEXT UNIQUE,
            ambito TEXT,            -- nacional | sede_manizales
            nivel TEXT,             -- pregrado | posgrado | ambos
            estado_vigencia TEXT,   -- vigente | modificada | derogada | desconocida
            fecha_consulta TEXT,
            hash_contenido TEXT,
            texto_completo TEXT
        );

        CREATE TABLE IF NOT EXISTS fragmentos (
            id INTEGER PRIMARY KEY,
            documento_id INTEGER REFERENCES documentos(id),
            articulo TEXT,
            capitulo TEXT,
            texto TEXT,
            metadatos TEXT          -- JSON
        );

        -- Índice léxico para la parte de búsqueda híbrida (identificadores exactos).
        -- remove_diacritics: 'cancelacion' == 'cancelación' (búsqueda en español).
        CREATE VIRTUAL TABLE IF NOT EXISTS fragmentos_fts
            USING fts5(texto, content='fragmentos', content_rowid='id',
                       tokenize='unicode61 remove_diacritics 2');

        CREATE TABLE IF NOT EXISTS embeddings (
            fragmento_id INTEGER PRIMARY KEY REFERENCES fragmentos(id),
            vector BLOB
        );

        -- Grafo de relaciones entre normas: la vigencia se deriva de aquí.
        CREATE TABLE IF NOT EXISTS relaciones_normas (
            id INTEGER PRIMARY KEY,
            documento_origen_id INTEGER REFERENCES documentos(id),
            texto_destino TEXT,     -- norma afectada tal como aparece citada
            tipo TEXT,              -- deroga | modifica | adiciona | reglamenta | suspende
            alcance_articulo TEXT,
            fecha_efecto TEXT
        );

        CREATE TABLE IF NOT EXISTS conversaciones (
            id INTEGER PRIMARY KEY,
            session_id TEXT,
            creada_en TEXT
        );

        CREATE TABLE IF NOT EXISTS mensajes (
            id INTEGER PRIMARY KEY,
            conversacion_id INTEGER REFERENCES conversaciones(id),
            rol TEXT,
            contenido TEXT,
            fuentes TEXT,           -- JSON: citas validadas
            fragmentos_usados TEXT, -- JSON: ids + scores (auditoría)
            version_corpus TEXT,
            creado_en TEXT
        );
        """
    )
    conn.commit()
    conn.close()


def _pack(vec: list[float]) -> bytes:
    return struct.pack(f"{len(vec)}f", *vec)


def _unpack(blob: bytes) -> list[float]:
    n = len(blob) // 4
    return list(struct.unpack(f"{n}f", blob))


def borrar_documento(url_origen: str) -> None:
    """Elimina un documento y todo lo derivado (re-ingesta idempotente)."""
    conn = _connect()
    row = conn.execute(
        "SELECT id FROM documentos WHERE url_origen = ?", (url_origen,)
    ).fetchone()
    if row is not None:
        doc_id = row[0]
        frag_ids = [r[0] for r in conn.execute(
            "SELECT id FROM fragmentos WHERE documento_id = ?", (doc_id,))]
        for fid in frag_ids:
            texto = conn.execute("SELECT texto FROM fragmentos WHERE id = ?", (fid,)).fetchone()[0]
            conn.execute(
                "INSERT INTO fragmentos_fts (fragmentos_fts, rowid, texto) VALUES ('delete', ?, ?)",
                (fid, texto),
            )
            conn.execute("DELETE FROM embeddings WHERE fragmento_id = ?", (fid,))
        conn.execute("DELETE FROM fragmentos WHERE documento_id = ?", (doc_id,))
        conn.execute("DELETE FROM relaciones_normas WHERE documento_origen_id = ?", (doc_id,))
        conn.execute("DELETE FROM documentos WHERE id = ?", (doc_id,))
        conn.commit()
    conn.close()


def insert_documento(doc: dict) -> int:
    borrar_documento(doc["url_origen"])
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO documentos
           (tipo, numero, anio, titulo, url_origen, ambito, nivel,
            estado_vigencia, fecha_consulta, hash_contenido, texto_completo)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (
            doc["tipo"], doc["numero"], doc["anio"], doc["titulo"],
            doc["url_origen"], doc["ambito"], doc["nivel"],
            doc["estado_vigencia"], doc["fecha_consulta"],
            doc["hash_contenido"], doc["texto_completo"],
        ),
    )
    conn.commit()
    doc_id = cur.execute(
        "SELECT id FROM documentos WHERE url_origen = ?", (doc["url_origen"],)
    ).fetchone()[0]
    conn.close()
    return doc_id


def insert_fragmento(documento_id: int, articulo: str, capitulo: str,
                     texto: str, metadatos: dict, vector: list[float]) -> int:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO fragmentos (documento_id, articulo, capitulo, texto, metadatos)
           VALUES (?,?,?,?,?)""",
        (documento_id, articulo, capitulo, texto, json.dumps(metadatos, ensure_ascii=False)),
    )
    frag_id = cur.lastrowid
    cur.execute("INSERT INTO fragmentos_fts (rowid, texto) VALUES (?,?)", (frag_id, texto))
    cur.execute(
        "INSERT OR REPLACE INTO embeddings (fragmento_id, vector) VALUES (?,?)",
        (frag_id, _pack(vector)),
    )
    conn.commit()
    conn.close()
    return frag_id


def insert_relacion(origen_id: int, texto_destino: str, tipo: str,
                    alcance: str | None, fecha: str | None) -> None:
    conn = _connect()
    conn.execute(
        """INSERT INTO relaciones_normas
           (documento_origen_id, texto_destino, tipo, alcance_articulo, fecha_efecto)
           VALUES (?,?,?,?,?)""",
        (origen_id, texto_destino, tipo, alcance, fecha),
    )
    conn.commit()
    conn.close()


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def search_vector(query_vec: list[float], top_k: int) -> list[dict]:
    """Búsqueda por similitud coseno (Python puro, sin dependencia de sqlite-vec)."""
    conn = _connect()
    rows = conn.execute(
        """SELECT e.fragmento_id, e.vector, f.documento_id, f.articulo, f.capitulo, f.texto,
                  f.metadatos, d.titulo, d.url_origen, d.estado_vigencia,
                  d.ambito, d.nivel
           FROM embeddings e
           JOIN fragmentos f ON f.id = e.fragmento_id
           JOIN documentos d ON d.id = f.documento_id"""
    ).fetchall()
    conn.close()
    scored = []
    for r in rows:
        score = _cosine(query_vec, _unpack(r["vector"]))
        scored.append((score, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [_row_to_hit(r, score) for score, r in scored[:top_k]]


def search_lexical(query: str, top_k: int) -> list[dict]:
    """Búsqueda léxica (FTS5) para identificadores exactos como 'Acuerdo 008'.

    Normaliza la consulta (minúsculas, sin tildes), descarta palabras vacías y
    aplica un "stemming" ligero por prefijo: 'cancelo' -> cancel*, que casa con
    'cancelación', 'cancelar', 'cancelaciones'. Los números se buscan exactos.
    """
    match = _consulta_fts(query)
    if not match:
        return []
    conn = _connect()
    try:
        rows = conn.execute(
            """SELECT f.id AS fragmento_id, f.documento_id, f.articulo, f.capitulo, f.texto,
                      f.metadatos, d.titulo, d.url_origen, d.estado_vigencia,
                      d.ambito, d.nivel,
                      bm25(fragmentos_fts) AS rank
               FROM fragmentos_fts
               JOIN fragmentos f ON f.id = fragmentos_fts.rowid
               JOIN documentos d ON d.id = f.documento_id
               WHERE fragmentos_fts MATCH ?
               ORDER BY rank LIMIT ?""",
            (match, top_k),
        ).fetchall()
    except sqlite3.OperationalError:
        rows = []
    conn.close()
    # bm25 de SQLite es negativo (más negativo = mejor). Usamos |bm25| como
    # puntaje y descartamos coincidencias marginales (palabras muy comunes como
    # "asignatura" aparecen en casi todos los artículos y no discriminan).
    if not rows:
        return []
    mejor = max(abs(r["rank"]) for r in rows)
    return [_row_to_hit(r, abs(r["rank"])) for r in rows
            if abs(r["rank"]) >= UMBRAL_LEXICO_RELATIVO * mejor]


# Fracción del mejor puntaje BM25 que debe alcanzar un fragmento para contar.
UMBRAL_LEXICO_RELATIVO = 0.35


STOPWORDS = set("""
de la que el en y a los del se las por un para con no una su al lo como mas pero
sus le ya o este si porque esta entre cuando muy sin sobre tambien me hasta hay
donde quien desde todo nos durante todos uno les ni contra otros ese eso ante
ellos e esto mi antes algunos que unos yo otro otras otra tanto esa estos mucho
cual poco ella estar estas algunas algo nosotros puedo puede pueden debo debe
hacer hago tengo tiene tienen como cuanto cuantos cuantas cual cuales que quiero
saber necesito favor hola gracias seria ser es son fue soy estoy estudiante
universidad nacional norma normatividad
""".split())


def _normaliza(texto: str) -> str:
    import unicodedata
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _consulta_fts(query: str) -> str:
    terms = []
    for t in "".join(c if c.isalnum() else " " for c in _normaliza(query)).split():
        if t in STOPWORDS:
            continue
        if t.isdigit():
            terms.append(f'"{t}"')
            # '008' también debe casar con '8' y viceversa.
            if t.lstrip("0") and t.lstrip("0") != t:
                terms.append(f'"{t.lstrip("0")}"')
        elif len(t) > 2:
            raiz = t[:6] if len(t) > 6 else t
            terms.append(f"{raiz}*")
    return " OR ".join(dict.fromkeys(terms))


def _row_to_hit(r: sqlite3.Row, score: float) -> dict:
    return {
        "fragmento_id": r["fragmento_id"],
        "documento_id": r["documento_id"],
        "articulo": r["articulo"],
        "capitulo": r["capitulo"],
        "texto": r["texto"],
        "metadatos": json.loads(r["metadatos"]) if r["metadatos"] else {},
        "titulo": r["titulo"],
        "url_origen": r["url_origen"],
        "estado_vigencia": r["estado_vigencia"],
        "ambito": r["ambito"],
        "nivel": r["nivel"],
        "score": score,
    }


def fragmentos_por_articulos(documento_id: int, articulos: Iterable[str]) -> list[dict]:
    """Trae fragmentos por número de artículo DENTRO de una misma norma
    (expansión de contexto: 'artículo 15' sólo tiene sentido en su norma)."""
    arts = list(articulos)
    if not arts:
        return []
    conn = _connect()
    q = ",".join("?" for _ in arts)
    rows = conn.execute(
        f"""SELECT f.id AS fragmento_id, f.documento_id, f.articulo, f.capitulo, f.texto,
                   f.metadatos, d.titulo, d.url_origen, d.estado_vigencia,
                   d.ambito, d.nivel
            FROM fragmentos f JOIN documentos d ON d.id = f.documento_id
            WHERE f.documento_id = ? AND f.articulo IN ({q})""",
        [documento_id, *arts],
    ).fetchall()
    conn.close()
    return [_row_to_hit(r, 0.0) for r in rows]


def contar_fragmentos() -> int:
    conn = _connect()
    n = conn.execute("SELECT COUNT(*) FROM fragmentos").fetchone()[0]
    conn.close()
    return n


def historial(session_id: str, limite: int = 6) -> list[dict]:
    """Últimos mensajes de la conversación (más antiguo primero)."""
    conn = _connect()
    rows = conn.execute(
        """SELECT m.rol, m.contenido FROM mensajes m
           JOIN conversaciones c ON c.id = m.conversacion_id
           WHERE c.session_id = ? ORDER BY m.id DESC LIMIT ?""",
        (session_id, limite),
    ).fetchall()
    conn.close()
    return [{"rol": r["rol"], "contenido": r["contenido"]} for r in reversed(rows)]


def guardar_mensaje(session_id: str, rol: str, contenido: str,
                    fuentes: list | None = None, fragmentos_usados: list | None = None,
                    version_corpus: str = "") -> None:
    from datetime import datetime, timezone

    conn = _connect()
    conv = conn.execute(
        "SELECT id FROM conversaciones WHERE session_id = ?", (session_id,)
    ).fetchone()
    now = datetime.now(timezone.utc).isoformat()
    if conv is None:
        cur = conn.execute(
            "INSERT INTO conversaciones (session_id, creada_en) VALUES (?,?)",
            (session_id, now),
        )
        conv_id = cur.lastrowid
    else:
        conv_id = conv["id"]
    conn.execute(
        """INSERT INTO mensajes
           (conversacion_id, rol, contenido, fuentes, fragmentos_usados,
            version_corpus, creado_en)
           VALUES (?,?,?,?,?,?,?)""",
        (
            conv_id, rol, contenido,
            json.dumps(fuentes or [], ensure_ascii=False),
            json.dumps(fragmentos_usados or [], ensure_ascii=False),
            version_corpus, now,
        ),
    )
    conn.commit()
    conn.close()
