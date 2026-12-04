from pathlib import Path

import pytest

from app.dispositivi import Registro
from app.home_assistant import HomeAssistant
from app.tools import controlla_dispositivo, esegui, stato_dispositivo


class HAFinto(HomeAssistant):
    """Sostituisce le chiamate di rete con risposte in memoria, per testare il dispatch senza Home Assistant vero."""

    def __init__(self):
        self._stati = {"switch.presa_soggiorno": {"entity_id": "switch.presa_soggiorno", "state": "off"}}
        self.chiamate_servizio = []

    async def stato(self, entity_id):
        return self._stati[entity_id]

    async def chiama_servizio(self, dominio, servizio, entity_id, **dati):
        self.chiamate_servizio.append((dominio, servizio, entity_id))
        self._stati[entity_id]["state"] = "on" if servizio == "turn_on" else "off"
        return [self._stati[entity_id]]


@pytest.fixture
def registro(tmp_path: Path) -> Registro:
    f = tmp_path / "dispositivi.yaml"
    f.write_text("dispositivi:\n  - nome: presa soggiorno\n    entity_id: switch.presa_soggiorno\n")
    return Registro.da_file(f)


@pytest.mark.asyncio
async def test_stato_dispositivo_sconosciuto(registro):
    testo = await stato_dispositivo("forno", registro, HAFinto())
    assert "non conosco" in testo.lower()


@pytest.mark.asyncio
async def test_stato_dispositivo_noto(registro):
    testo = await stato_dispositivo("presa soggiorno", registro, HAFinto())
    assert "spento" in testo.lower()


@pytest.mark.asyncio
async def test_controlla_dispositivo_accende_davvero(registro):
    ha = HAFinto()
    testo = await controlla_dispositivo("presa soggiorno", "accendi", registro, ha)
    assert "acceso" in testo.lower()
    assert ha.chiamate_servizio == [("switch", "turn_on", "switch.presa_soggiorno")]


@pytest.mark.asyncio
async def test_controlla_dispositivo_azione_non_valida(registro):
    testo = await controlla_dispositivo("presa soggiorno", "esplodi", registro, HAFinto())
    assert "non valida" in testo.lower()


@pytest.mark.asyncio
async def test_esegui_smista_al_tool_giusto(registro):
    ha = HAFinto()
    testo = await esegui("controlla_dispositivo", {"nome": "presa soggiorno", "azione": "accendi"}, registro, ha)
    assert "acceso" in testo.lower()


@pytest.mark.asyncio
async def test_esegui_strumento_inesistente(registro):
    testo = await esegui("vola_al_cielo", {}, registro, HAFinto())
    assert "non esiste" in testo.lower()
