"""Gli strumenti domotici: quello che il cervello (Groq/Gemini) può davvero fare in casa, non solo dire.

Lo schema di ogni strumento segue il formato "function calling" di OpenAI, che Groq usa tale e quale;
cervello.py lo traduce nel formato di Gemini quando serve.
"""
from __future__ import annotations

from app.dispositivi import Registro
from app.home_assistant import HomeAssistant, HomeAssistantError

# Domini Home Assistant che sappiamo accendere/spegnere. Un termostato (climate) o una tapparella (cover)
# avranno comandi diversi da accendi/spegni: si aggiungono qui quando servirà un dispositivo di quel tipo.
DOMINI_ON_OFF = {"switch", "light", "fan", "input_boolean"}

STRUMENTI = [
    {
        "type": "function",
        "function": {
            "name": "lista_dispositivi",
            "description": "Elenca tutti i dispositivi di casa che puoi comandare, con il loro stato attuale.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stato_dispositivo",
            "description": "Legge lo stato attuale di un dispositivo di casa (acceso, spento, temperatura...).",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string", "description": "Il nome del dispositivo, come lo chiama l'utente."}
                },
                "required": ["nome"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "controlla_dispositivo",
            "description": "Accende o spegne un dispositivo di casa.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string", "description": "Il nome del dispositivo, come lo chiama l'utente."},
                    "azione": {"type": "string", "enum": ["accendi", "spegni"]},
                },
                "required": ["nome", "azione"],
            },
        },
    },
]


def _testo_stato(entity_id: str, stato: dict) -> str:
    valore = stato.get("state", "sconosciuto")
    leggibile = {"on": "acceso", "off": "spento", "unavailable": "non raggiungibile"}.get(valore, valore)
    unita = stato.get("attributes", {}).get("unit_of_measurement", "")
    return f"{leggibile}{(' ' + unita) if unita and valore not in ('on', 'off') else ''}"


async def lista_dispositivi(registro: Registro, ha: HomeAssistant) -> str:
    dispositivi = registro.tutti()
    if not dispositivi:
        return "Nessun dispositivo configurato in config/dispositivi.yaml."
    righe = []
    for d in dispositivi:
        try:
            stato = await ha.stato(d.entity_id)
            righe.append(f"- {d.nome}: {_testo_stato(d.entity_id, stato)}")
        except HomeAssistantError as e:
            righe.append(f"- {d.nome}: non raggiungibile ({e})")
    return "\n".join(righe)


async def stato_dispositivo(nome: str, registro: Registro, ha: HomeAssistant) -> str:
    d = registro.trova(nome)
    if d is None:
        return f"Non conosco un dispositivo chiamato '{nome}'. Controlla config/dispositivi.yaml."
    try:
        stato = await ha.stato(d.entity_id)
    except HomeAssistantError as e:
        return f"Non riesco a leggere lo stato di {d.nome}: {e}"
    return f"{d.nome}: {_testo_stato(d.entity_id, stato)}"


async def controlla_dispositivo(nome: str, azione: str, registro: Registro, ha: HomeAssistant) -> str:
    d = registro.trova(nome)
    if d is None:
        return f"Non conosco un dispositivo chiamato '{nome}'. Controlla config/dispositivi.yaml."
    if d.dominio not in DOMINI_ON_OFF:
        return f"Non so ancora comandare un dispositivo di tipo '{d.dominio}' come {d.nome}."
    if azione not in ("accendi", "spegni"):
        return f"Azione '{azione}' non valida: posso solo accendere o spegnere."
    servizio = "turn_on" if azione == "accendi" else "turn_off"
    try:
        await ha.chiama_servizio(d.dominio, servizio, d.entity_id)
    except HomeAssistantError as e:
        return f"Non sono riuscito a {azione.replace('i', 'ere')} {d.nome}: {e}"
    fatto = "acceso" if azione == "accendi" else "spento"
    return f"Fatto: {d.nome} {fatto}."


async def esegui(nome_strumento: str, argomenti: dict, registro: Registro, ha: HomeAssistant) -> str:
    """Smista una chiamata di funzione del modello verso la funzione Python giusta."""
    if nome_strumento == "lista_dispositivi":
        return await lista_dispositivi(registro, ha)
    if nome_strumento == "stato_dispositivo":
        return await stato_dispositivo(argomenti.get("nome", ""), registro, ha)
    if nome_strumento == "controlla_dispositivo":
        return await controlla_dispositivo(argomenti.get("nome", ""), argomenti.get("azione", ""), registro, ha)
    return f"Strumento '{nome_strumento}' non esiste."
