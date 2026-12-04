"""Client verso Home Assistant: è qui che domoticAI tocca davvero i dispositivi di casa.

Usa la REST API di Home Assistant (https://developers.home-assistant.io/docs/api/rest/) con un token
di accesso a lunga scadenza (si crea dal profilo utente in Home Assistant).
"""
from __future__ import annotations

import httpx


class HomeAssistantError(RuntimeError):
    """Home Assistant non raggiungibile, token non valido, o entità inesistente."""


class HomeAssistant:
    def __init__(self, base_url: str, token: str, timeout: float = 10.0):
        if not base_url:
            raise ValueError("home_assistant_url non configurato")
        self.base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def stati(self) -> list[dict]:
        """Lo stato di tutte le entità conosciute da Home Assistant."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.get(f"{self.base_url}/api/states", headers=self._headers)
            self._controlla(r)
            return r.json()

    async def stato(self, entity_id: str) -> dict:
        """Lo stato di una singola entità, per esempio switch.presa_soggiorno."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.get(f"{self.base_url}/api/states/{entity_id}", headers=self._headers)
            self._controlla(r)
            return r.json()

    async def chiama_servizio(self, dominio: str, servizio: str, entity_id: str, **dati) -> list[dict]:
        """Esegue un'azione, per esempio chiama_servizio("switch", "turn_on", "switch.presa_soggiorno")."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.post(
                f"{self.base_url}/api/services/{dominio}/{servizio}",
                headers=self._headers,
                json={"entity_id": entity_id, **dati},
            )
            self._controlla(r)
            return r.json()

    @staticmethod
    def _controlla(r: httpx.Response) -> None:
        if r.status_code == 401:
            raise HomeAssistantError("token di Home Assistant non valido o scaduto")
        if r.status_code == 404:
            raise HomeAssistantError("entità non trovata su Home Assistant")
        if r.is_error:
            raise HomeAssistantError(f"Home Assistant ha risposto {r.status_code}: {r.text[:200]}")
