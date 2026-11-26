"""Settings, read from the environment and the project .env file.

Everything that differs between a laptop and AWS lives here, so hosting is a matter of
changing environment variables, not code.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # the project folder (holds backend/, frontend/, data/)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(ROOT / ".env", ".env"), extra="ignore")

    app_name: str = "MetroGoose"
    database_url: str = "postgresql+psycopg://metrogoose:metrogoose@localhost:5432/metrogoose"

    secret_key: str = "change-me"
    session_hours: int = 168
    cookie_secure: bool = False
    cors_origins: str = "http://localhost:5173"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-5-5"

    storage_backend: str = "local"
    data_dir: str = "./data"
    # One household's own starting data (people, accounts, rules, bills). Optional; empty means <data_dir>/household.json.
    household_file: str = ""

    seed_users: str = ""
    seed_password: str = ""

    timezone: str = "Australia/Sydney"  # the time zone receipts are printed in

    @property
    def data_path(self) -> Path:
        p = Path(self.data_dir)
        return p if p.is_absolute() else (ROOT / p).resolve()

    @property
    def household_path(self) -> Path:
        if not self.household_file.strip():
            return self.data_path / "household.json"
        p = Path(self.household_file)
        return p if p.is_absolute() else (ROOT / p).resolve()

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
