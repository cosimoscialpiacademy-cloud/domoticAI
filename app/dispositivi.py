"""Registro dei dispositivi di casa: traduce il nome che usi tu (in italiano, a voce) nell'entity_id
che Home Assistant conosce davvero. Si legge da config/dispositivi.yaml.
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Dispositivo:
    nome: str
    entity_id: str

    @property
    def dominio(self) -> str:
        """Il tipo di dispositivo per Home Assistant: switch, light, climate... è il prefisso dell'entity_id."""
        return self.entity_id.split(".", 1)[0]


class Registro:
    def __init__(self, dispositivi: list[Dispositivo]):
        self._dispositivi = dispositivi

    @classmethod
    def da_file(cls, percorso: Path) -> "Registro":
        if not percorso.exists():
            return cls([])
        dati = yaml.safe_load(percorso.read_text(encoding="utf-8")) or {}
        return cls([Dispositivo(nome=d["nome"], entity_id=d["entity_id"]) for d in dati.get("dispositivi", [])])

    def tutti(self) -> list[Dispositivo]:
        return list(self._dispositivi)

    def trova(self, nome: str) -> Dispositivo | None:
        """Cerca il dispositivo più simile al nome detto dall'utente (tollera piccoli errori di trascrizione)."""
        if not self._dispositivi:
            return None
        nome = nome.strip().lower()
        per_nome = {d.nome.lower(): d for d in self._dispositivi}
        if nome in per_nome:
            return per_nome[nome]
        corrispondenze = difflib.get_close_matches(nome, per_nome.keys(), n=1, cutoff=0.8)
        return per_nome[corrispondenze[0]] if corrispondenze else None
