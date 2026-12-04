"""Meteo di casa: Open-Meteo, gratuito e senza chiave. Usa LAT/LON dal .env."""
from __future__ import annotations

import httpx

STRUMENTI = [
    {
        "type": "function",
        "function": {
            "name": "meteo_attuale",
            "description": "Le previsioni del tempo di oggi e dei prossimi giorni per la casa dell'utente.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

_DESCRIZIONI = {
    0: "cielo sereno", 1: "quasi sereno", 2: "poco nuvoloso", 3: "cielo coperto", 45: "nebbia", 48: "nebbia",
    51: "pioviggine", 53: "pioviggine", 55: "pioviggine", 61: "pioggia debole", 63: "pioggia", 65: "pioggia forte",
    71: "neve", 73: "neve", 75: "neve forte", 80: "rovesci", 81: "rovesci", 82: "rovesci forti",
    95: "temporale", 96: "temporale con grandine", 99: "temporale con grandine",
}


async def esegui(lat: float | None, lon: float | None) -> str:
    if lat is None or lon is None:
        return "Le coordinate di casa (LAT e LON) non sono configurate nel file .env."
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,"
        "precipitation_probability_max&forecast_days=3&timezone=auto"
    )
    async with httpx.AsyncClient(timeout=8) as client:
        r = await client.get(url)
        r.raise_for_status()
        dati = r.json()
    attuale, giorni = dati["current"], dati["daily"]
    righe = [f"Adesso: {round(attuale['temperature_2m'])} gradi, "
             f"{_DESCRIZIONI.get(attuale['weather_code'], 'variabile')}."]
    nomi_giorno = ["Oggi", "Domani", "Dopodomani"]
    for i, giorno in enumerate(giorni["time"]):
        nome = nomi_giorno[i] if i < len(nomi_giorno) else giorno
        righe.append(
            f"{nome}: {_DESCRIZIONI.get(giorni['weather_code'][i], 'variabile')}, minima "
            f"{round(giorni['temperature_2m_min'][i])}, massima {round(giorni['temperature_2m_max'][i])}, "
            f"pioggia {giorni['precipitation_probability_max'][i]}%."
        )
    return "\n".join(righe)
