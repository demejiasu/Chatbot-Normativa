"""Arranque de la API con base vacía y no destructividad de init_db().

Todas las pruebas apuntan config.DB_PATH a una base temporal: no tocan
data/normativa.db (la última prueba lo verifica).
"""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import agent, config, db, main

DB_REAL = config.DB_PATH


def _firma(path):
    """(tamaño, mtime) del archivo."""
    return path.stat().st_size, path.stat().st_mtime_ns


@pytest.fixture
def db_temporal(monkeypatch, tmp_path):
    ruta = tmp_path / "prueba.db"
    monkeypatch.setattr(config, "DB_PATH", ruta)
    return ruta


def test_arranque_crea_tablas_y_health_responde_con_base_vacia(db_temporal):
    assert not db_temporal.exists()
    with TestClient(main.app) as client:  # el bloque `with` ejecuta el lifespan
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["fragmentos"] == 0
    tablas = {f[0] for f in sqlite3.connect(db_temporal).execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table')")}
    assert {"documentos", "fragmentos", "relaciones_normas", "mensajes"} <= tablas


def test_chat_con_base_vacia_responde_mensaje_claro_sin_llamar_a_claude(
        db_temporal, monkeypatch):
    def no_llamar(*a, **k):
        raise AssertionError("no debe llamar al agente sin normas cargadas")
    monkeypatch.setattr(agent, "responder", no_llamar)
    with TestClient(main.app) as client:
        r = client.post("/chat", json={"pregunta": "¿Cómo cancelo una asignatura?"})
    assert r.status_code == 200
    datos = r.json()
    assert datos["respuesta"] == main.SIN_CORPUS
    assert "no tengo normas cargadas" in datos["respuesta"]
    assert datos["fuentes"] == []
    assert datos["session_id"]


def test_init_db_no_borra_ni_reemplaza_datos_existentes(db_temporal):
    db.init_db()
    conn = sqlite3.connect(db_temporal)
    conn.execute("INSERT INTO documentos (titulo, url_origen, estado_vigencia) "
                 "VALUES ('Acuerdo 008 de 2008', 'http://x/?d_i=1', 'modificada')")
    conn.execute("INSERT INTO fragmentos (documento_id, articulo, texto) "
                 "VALUES (1, '15', 'Cancelación de asignaturas.')")
    conn.commit()
    conn.close()

    db.init_db()  # segunda llamada directa
    with TestClient(main.app):  # y otra vía el arranque de la app
        pass

    conn = sqlite3.connect(db_temporal)
    assert conn.execute("SELECT titulo, estado_vigencia FROM documentos").fetchall() == [
        ("Acuerdo 008 de 2008", "modificada")]
    assert conn.execute("SELECT articulo, texto FROM fragmentos").fetchall() == [
        ("15", "Cancelación de asignaturas.")]
    conn.close()
    assert db.contar_fragmentos() == 1


def test_las_pruebas_no_tocan_la_base_real(db_temporal):
    if not DB_REAL.exists():
        pytest.skip(f"{DB_REAL.name} no existe (clon nuevo): nada que proteger")
    antes = _firma(DB_REAL)
    with TestClient(main.app) as client:
        client.get("/health")
    assert config.DB_PATH != DB_REAL
    assert _firma(DB_REAL) == antes
