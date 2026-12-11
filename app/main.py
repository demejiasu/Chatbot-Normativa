"""API FastAPI (Fase 2 + 3).

Expone /health, /chat y sirve la interfaz web estática.
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import agent, config, db

# Respuesta de /chat cuando la base no tiene normas cargadas: no se llama al
# LLM, porque sin fragmentos no hay base normativa para responder.
SIN_CORPUS = (
    "Todavía no tengo normas cargadas, así que no puedo responderte con base en "
    "la normativa. Mientras tanto, consulta en la "
    f"{config.CONTACTOS_RESPALDO}."
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Crea las tablas si no existen. init_db() solo usa CREATE ... IF NOT EXISTS:
    # no borra ni reemplaza datos de una base ya poblada.
    db.init_db()
    yield


app = FastAPI(title="Chatbot Normativa UNAL Manizales", lifespan=lifespan)

STATIC = Path(__file__).resolve().parent.parent / "web"


class ChatRequest(BaseModel):
    pregunta: str
    session_id: str | None = None
    nivel: str | None = None  # pregrado | posgrado


class ChatResponse(BaseModel):
    respuesta: str
    fuentes: list
    session_id: str


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "fragmentos": db.contar_fragmentos(),
        "proveedor_llm": config.LLM_PROVIDER,
        "modelo": config.modelo_activo(),
        "llm_disponible": config.llm_disponible(),
    }


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    session_id = req.session_id or str(uuid.uuid4())
    if db.contar_fragmentos() == 0:
        return ChatResponse(respuesta=SIN_CORPUS, fuentes=[], session_id=session_id)
    pregunta = agent.sanitizar_pii(req.pregunta.strip())

    historial = db.historial(session_id)
    db.guardar_mensaje(session_id, "usuario", pregunta)
    resultado = agent.responder(pregunta, ambito="sede_manizales", nivel=req.nivel,
                                historial=historial)
    db.guardar_mensaje(
        session_id, "asistente", resultado["respuesta"],
        fuentes=resultado.get("fuentes"),
        fragmentos_usados=resultado.get("fragmentos_usados"),
        version_corpus=str(db.contar_fragmentos()),
    )
    return ChatResponse(
        respuesta=resultado["respuesta"],
        fuentes=resultado.get("fuentes", []),
        session_id=session_id,
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


if STATIC.exists():
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
