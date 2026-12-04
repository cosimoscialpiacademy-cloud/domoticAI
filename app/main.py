"""domoticAI - il server: espone la pagina web e la chat che comanda davvero i dispositivi di casa.

Avvio locale:  uvicorn app.main:app --host 0.0.0.0 --port 8765
Con Docker:    docker compose up -d
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import cervello
from app.config import settings
from app.dispositivi import Registro
from app.home_assistant import HomeAssistant, HomeAssistantError

CARTELLA = Path(__file__).resolve().parent.parent

app = FastAPI(title="domoticAI")
app.mount("/web", StaticFiles(directory=CARTELLA / "web"), name="web")

registro = Registro.da_file(settings.dispositivi_file)
ha = HomeAssistant(settings.home_assistant_url, settings.home_assistant_token)


class Messaggio(BaseModel):
    message: str


@app.get("/")
async def pagina():
    return FileResponse(CARTELLA / "web" / "index.html")


@app.post("/chat")
async def chat(dati: Messaggio):
    risposta = await cervello.chiedi(dati.message, registro, ha, settings)
    return {"reply": risposta}


@app.get("/dispositivi")
async def dispositivi():
    return {"dispositivi": [{"nome": d.nome, "entity_id": d.entity_id} for d in registro.tutti()]}


@app.get("/stato")
async def stato():
    home_assistant_ok = True
    errore = ""
    try:
        await ha.stati()
    except HomeAssistantError as e:
        home_assistant_ok, errore = False, str(e)
    except Exception as e:
        home_assistant_ok, errore = False, f"non raggiungibile: {e}"
    return {
        "cervello": bool(settings.groq_api_key or settings.gemini_api_key),
        "home_assistant": home_assistant_ok,
        "home_assistant_errore": errore,
        "dispositivi_configurati": len(registro.tutti()),
    }
