"""Impostazioni di domoticAI: lette dal file .env (vedi .env.example)."""
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

CARTELLA = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=CARTELLA / ".env", env_file_encoding="utf-8", extra="ignore")

    nome: str = ""
    titolo: str = "signore"

    groq_api_key: str = ""
    gemini_api_key: str = ""
    tavily_api_key: str = ""

    home_assistant_url: str = "http://localhost:8123"
    home_assistant_token: str = ""

    lat: float | None = None
    lon: float | None = None

    @field_validator("lat", "lon", mode="before")
    @classmethod
    def _vuoto_e_nullo(cls, valore):
        """Nel .env, LAT= e LON= vuoti (il caso più comune all'inizio) devono valere "non configurato", non errore."""
        return None if valore == "" else valore

    jarvis_host: str = "127.0.0.1"
    jarvis_porta: int = 8765

    dispositivi_file: Path = CARTELLA / "config" / "dispositivi.yaml"


settings = Settings()
