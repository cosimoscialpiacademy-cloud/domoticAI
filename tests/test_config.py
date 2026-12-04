from app.config import Settings


def test_lat_lon_vuoti_non_fanno_crashare_le_impostazioni(monkeypatch):
    """LAT= e LON= vuoti nel .env sono il caso più comune all'inizio: non devono mai bloccare l'avvio."""
    monkeypatch.setenv("LAT", "")
    monkeypatch.setenv("LON", "")
    impostazioni = Settings(_env_file=None, lat="", lon="")
    assert impostazioni.lat is None
    assert impostazioni.lon is None


def test_lat_lon_numerici_restano_numeri():
    impostazioni = Settings(_env_file=None, lat="45.46", lon="9.19")
    assert impostazioni.lat == 45.46
    assert impostazioni.lon == 9.19
