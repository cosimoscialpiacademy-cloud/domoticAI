import httpx
import pytest

from app.home_assistant import HomeAssistant, HomeAssistantError


def _client_con(risposta_json, status_code=200):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=risposta_json)
    return handler


@pytest.mark.asyncio
async def test_stato_restituisce_il_json(monkeypatch):
    ha = HomeAssistant("http://ha.local:8123", "token-finto")
    transport = httpx.MockTransport(_client_con({"entity_id": "switch.presa_soggiorno", "state": "on"}))

    class ClientFinto(httpx.AsyncClient):
        def __init__(self, *a, **kw):
            kw["transport"] = transport
            super().__init__(*a, **kw)

    monkeypatch.setattr(httpx, "AsyncClient", ClientFinto)
    stato = await ha.stato("switch.presa_soggiorno")
    assert stato["state"] == "on"


@pytest.mark.asyncio
async def test_token_non_valido_alza_errore(monkeypatch):
    ha = HomeAssistant("http://ha.local:8123", "token-sbagliato")
    transport = httpx.MockTransport(_client_con({"message": "non autorizzato"}, status_code=401))

    class ClientFinto(httpx.AsyncClient):
        def __init__(self, *a, **kw):
            kw["transport"] = transport
            super().__init__(*a, **kw)

    monkeypatch.setattr(httpx, "AsyncClient", ClientFinto)
    with pytest.raises(HomeAssistantError):
        await ha.stato("switch.presa_soggiorno")


@pytest.mark.asyncio
async def test_chiama_servizio_manda_entity_id_corretto(monkeypatch):
    chiamate = []

    def handler(request: httpx.Request) -> httpx.Response:
        chiamate.append((request.url.path, httpx.Request("POST", request.url, content=request.content).content))
        return httpx.Response(200, json=[{"entity_id": "switch.presa_soggiorno", "state": "on"}])

    transport = httpx.MockTransport(handler)

    class ClientFinto(httpx.AsyncClient):
        def __init__(self, *a, **kw):
            kw["transport"] = transport
            super().__init__(*a, **kw)

    monkeypatch.setattr(httpx, "AsyncClient", ClientFinto)
    ha = HomeAssistant("http://ha.local:8123", "token-finto")
    risultato = await ha.chiama_servizio("switch", "turn_on", "switch.presa_soggiorno")
    assert risultato[0]["state"] == "on"
    assert chiamate[0][0] == "/api/services/switch/turn_on"
