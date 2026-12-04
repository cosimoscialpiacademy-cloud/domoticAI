"""Il cervello di Jarvis: risponde e, quando serve, comanda davvero i dispositivi di casa.

Due motori gratuiti, in ordine: Groq (veloce) e Gemini (riserva). Entrambi supportano il "tool calling":
il modello può chiedere di eseguire uno strumento (accendere una presa, leggere il meteo...) invece di
limitarsi a parlarne. Qui sta la differenza principale con jarvis-base, che non comandava nulla.
"""
from __future__ import annotations

import json
import time

import httpx

from app import meteo, tools
from app.config import Settings
from app.dispositivi import Registro
from app.home_assistant import HomeAssistant

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELLI = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models/"
GEMINI_MODELLI = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.5-flash"]
GIRI_MASSIMI_STRUMENTI = 4

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]


def _data_oggi() -> str:
    t = time.localtime()
    return f"{GIORNI[t.tm_wday]} {t.tm_mday} {MESI[t.tm_mon - 1]} {t.tm_year}, ore {t.tm_hour:02d}:{t.tm_min:02d}"


def _contesto(settings: Settings) -> str:
    nome = settings.nome.strip()
    return (
        f"Sei Jarvis, l'assistente domotico personale di {settings.titolo}. Parli sempre in italiano, con tono "
        "calmo, preciso e un umorismo asciutto e sottile, mai invadente. "
        f"Dai del Lei e ogni tanto chiami l'utente {settings.titolo}{(' o ' + nome) if nome else ''}, non in ogni "
        "frase. Adesso è " + _data_oggi() + ". "
        "A differenza di un assistente qualunque, PUOI comandare davvero i dispositivi di casa tramite gli "
        "strumenti che hai a disposizione: usali ogni volta che l'utente chiede di accendere, spegnere o "
        "controllare qualcosa, o il meteo di casa. Non dire mai di aver fatto qualcosa se non hai chiamato lo "
        "strumento corrispondente. Le tue risposte vengono lette ad alta voce, quindi niente elenchi né simboli: "
        "alle domande semplici rispondi in una o due frasi brevi. Non inventare mai cose che non sai."
    )


def _tutti_gli_strumenti() -> list[dict]:
    return tools.STRUMENTI + meteo.STRUMENTI


async def _esegui_strumento(nome: str, argomenti: dict, registro: Registro, ha: HomeAssistant, settings: Settings) -> str:
    if nome == "meteo_attuale":
        return await meteo.esegui(settings.lat, settings.lon)
    return await tools.esegui(nome, argomenti, registro, ha)


async def _groq(messaggio: str, registro: Registro, ha: HomeAssistant, settings: Settings) -> str | None:
    if not settings.groq_api_key:
        return None
    intestazioni = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.groq_api_key}"}
    messaggi = [{"role": "system", "content": _contesto(settings)}, {"role": "user", "content": messaggio}]
    async with httpx.AsyncClient(timeout=20) as client:
        for modello in GROQ_MODELLI:
            try:
                for _ in range(GIRI_MASSIMI_STRUMENTI):
                    corpo = {"model": modello, "messages": messaggi, "tools": _tutti_gli_strumenti(),
                             "tool_choice": "auto", "max_completion_tokens": 800}
                    r = await client.post(GROQ_URL, json=corpo, headers=intestazioni)
                    r.raise_for_status()
                    msg = r.json()["choices"][0]["message"]
                    chiamate = msg.get("tool_calls")
                    if not chiamate:
                        testo = (msg.get("content") or "").strip()
                        if testo:
                            print("Risposto con Groq", modello, flush=True)
                            return testo
                        break
                    messaggi.append(msg)
                    for tc in chiamate:
                        argomenti = json.loads(tc["function"].get("arguments") or "{}")
                        risultato = await _esegui_strumento(tc["function"]["name"], argomenti, registro, ha, settings)
                        messaggi.append({"role": "tool", "tool_call_id": tc["id"], "content": risultato})
            except Exception as e:
                print("Errore Groq", modello, ":", str(e)[:150], flush=True)
    return None


async def _gemini(messaggio: str, registro: Registro, ha: HomeAssistant, settings: Settings) -> str | None:
    if not settings.gemini_api_key:
        return None
    intestazioni = {"Content-Type": "application/json", "x-goog-api-key": settings.gemini_api_key}
    strumenti_gemini = [{"function_declarations": [s["function"] for s in _tutti_gli_strumenti()]}]
    contents = [{"role": "user", "parts": [{"text": messaggio}]}]
    async with httpx.AsyncClient(timeout=25) as client:
        for modello in GEMINI_MODELLI:
            try:
                for _ in range(GIRI_MASSIMI_STRUMENTI):
                    corpo = {"system_instruction": {"parts": [{"text": _contesto(settings)}]},
                             "contents": contents, "tools": strumenti_gemini}
                    r = await client.post(f"{GEMINI_BASE}{modello}:generateContent", json=corpo, headers=intestazioni)
                    r.raise_for_status()
                    parti = r.json()["candidates"][0]["content"].get("parts", [])
                    chiamate = [p["functionCall"] for p in parti if "functionCall" in p]
                    if not chiamate:
                        testo = "".join(p.get("text", "") for p in parti if not p.get("thought")).strip()
                        if testo:
                            print("Risposto con Gemini", modello, flush=True)
                            return testo
                        break
                    contents.append({"role": "model", "parts": parti})
                    risposte = []
                    for fc in chiamate:
                        risultato = await _esegui_strumento(fc["name"], fc.get("args", {}), registro, ha, settings)
                        risposte.append({"functionResponse": {"name": fc["name"], "response": {"risultato": risultato}}})
                    contents.append({"role": "function", "parts": risposte})
            except Exception as e:
                print("Errore Gemini", modello, ":", str(e)[:150], flush=True)
    return None


async def chiedi(messaggio: str, registro: Registro, ha: HomeAssistant, settings: Settings) -> str:
    testo = await _groq(messaggio, registro, ha, settings) or await _gemini(messaggio, registro, ha, settings)
    return testo or "In questo momento non riesco a raggiungere il mio cervello. Riprovi tra poco."
