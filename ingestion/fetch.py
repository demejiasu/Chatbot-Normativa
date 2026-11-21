"""Descarga de documentos del repositorio legal de la UNAL.

Hallazgos del spike de viabilidad (Fase 0.5), aplicados aquí:
- El servidor EXIGE User-Agent (sin él responde 403).
- Declara charset UTF-8 pero el contenido real es Latin-1 -> no confiar en el
  header; detectar el encoding con charset-normalizer.
- Caché en disco para no re-descargar (ingesta idempotente, respetuosa).
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import httpx
from charset_normalizer import from_bytes

from app import config


class CaptchaError(RuntimeError):
    """El servidor respondió con una página de verificación humana."""


def es_captcha(html: str) -> bool:
    return "grecaptcha" in html or "yoRobot" in html


def _cache_path(doc_id: str) -> Path:
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return config.CACHE_DIR / f"doc_{doc_id}.html"


def fetch_documento(d_i: str, usar_cache: bool = True) -> str:
    """Devuelve el HTML del documento d_i, decodificado correctamente."""
    cache = _cache_path(d_i)
    if usar_cache and cache.exists():
        return cache.read_text(encoding="utf-8")

    url = f"{config.BASE_URL}?d_i={d_i}"
    headers = {"User-Agent": config.INGESTA_USER_AGENT}
    with httpx.Client(headers=headers, timeout=30.0, follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        raw = resp.content

    # No confiar en el header: detectar el encoding real de los bytes.
    mejor = from_bytes(raw).best()
    html = str(mejor) if mejor else raw.decode("latin-1", errors="replace")

    # Desde 2026 el repositorio muestra un reCAPTCHA a clientes automáticos.
    # No se intenta evadirlo: se pide descargar la norma desde el navegador
    # (ver ingestion/manual.py). Nunca se cachea la página de verificación.
    if es_captcha(html):
        raise CaptchaError(
            f"El repositorio pidió verificación (reCAPTCHA) para d_i={d_i}. "
            f"Ábrela en el navegador ({url}), guárdala en data/manual/ y ejecuta "
            "'python -m ingestion.manual'."
        )

    cache.write_text(html, encoding="utf-8")
    time.sleep(config.INGESTA_RATE_LIMIT_SEG)
    return html


def hash_contenido(html: str) -> str:
    return hashlib.sha256(html.encode("utf-8")).hexdigest()


def url_de(d_i: str) -> str:
    return f"{config.BASE_URL}?d_i={d_i}"
