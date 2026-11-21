"""Pruebas del embedding local (Fase 1/2)."""
from app import config, embeddings


def test_dimension_correcta():
    v = embeddings.embed("cancelación de asignatura")
    assert len(v) == config.EMBED_DIM


def test_norma_unitaria():
    v = embeddings.embed("reserva de cupo")
    norma = sum(x * x for x in v) ** 0.5
    assert abs(norma - 1.0) < 1e-6


def test_determinista():
    a = embeddings.embed("reingreso a la universidad")
    b = embeddings.embed("reingreso a la universidad")
    assert a == b


def test_insensible_a_tildes_y_mayusculas():
    a = embeddings.embed("Matrícula")
    b = embeddings.embed("matricula")
    # No idénticos necesariamente, pero muy similares por la normalización.
    sim = sum(x * y for x, y in zip(a, b))
    assert sim > 0.9
