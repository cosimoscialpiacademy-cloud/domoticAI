from pathlib import Path

from app.dispositivi import Registro


def test_registro_da_file_mancante_e_vuoto():
    registro = Registro.da_file(Path("/non/esiste.yaml"))
    assert registro.tutti() == []
    assert registro.trova("presa soggiorno") is None


def test_trova_per_nome_esatto(tmp_path):
    f = tmp_path / "dispositivi.yaml"
    f.write_text("dispositivi:\n  - nome: presa soggiorno\n    entity_id: switch.presa_soggiorno\n")
    registro = Registro.da_file(f)
    d = registro.trova("presa soggiorno")
    assert d is not None
    assert d.entity_id == "switch.presa_soggiorno"
    assert d.dominio == "switch"


def test_trova_tollera_piccoli_errori(tmp_path):
    f = tmp_path / "dispositivi.yaml"
    f.write_text("dispositivi:\n  - nome: presa soggiorno\n    entity_id: switch.presa_soggiorno\n")
    registro = Registro.da_file(f)
    assert registro.trova("presa salotto") is None  # troppo diverso: non deve indovinare a caso
    assert registro.trova("presa sogiorno") is not None  # errore di trascrizione plausibile
