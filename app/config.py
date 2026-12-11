"""Configuración central leída del entorno (.env)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")

# Proveedor del LLM: "ollama" (local, sin clave) o "claude" (API de Anthropic).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
# Segundos máximos de espera por respuesta (en CPU un modelo de 8B puede tardar).
OLLAMA_TIMEOUT_SEG = float(os.getenv("OLLAMA_TIMEOUT_SEG", "600"))


def llm_disponible() -> bool:
    """True si el proveedor configurado tiene lo necesario para generar texto."""
    if LLM_PROVIDER == "claude":
        return bool(ANTHROPIC_API_KEY)
    return LLM_PROVIDER == "ollama"


def modelo_activo() -> str:
    return CLAUDE_MODEL if LLM_PROVIDER == "claude" else OLLAMA_MODEL

DB_PATH = ROOT / os.getenv("DB_PATH", "data/normativa.db")
CACHE_DIR = ROOT / "data" / "cache"

INGESTA_USER_AGENT = os.getenv(
    "INGESTA_USER_AGENT",
    "UNAL-NormativaBot/1.0 (asistente normativo estudiantil)",
)
INGESTA_RATE_LIMIT_SEG = float(os.getenv("INGESTA_RATE_LIMIT_SEG", "1.5"))

# Parámetros de recuperación RAG.
TOP_K = 6
# Dimensión del embedding. Hash-embedding local de respaldo usa este tamaño;
# al cambiar a un proveedor real (Voyage/OpenAI) ajustar aquí y re-indexar.
EMBED_DIM = 512

# Repositorio legal de la UNAL.
BASE_URL = "https://legal.unal.edu.co/rlunal/home/doc.jsp"

# Contactos oficiales de respaldo que el agente sugiere cuando no hay norma aplicable.
CONTACTOS_RESPALDO = (
    "Secretaría de Facultad, Oficina de Registro y Matrículas, "
    "o la Dirección Académica de la Sede Manizales"
)
