"""Settings for the test run, read from environment variables or a .env file in the repo root.

Same idea as loading .env in your TS config: one typed object instead of scattered os.getenv calls.
Every field can be overridden with an env var of the same name in upper case, e.g. STORE_URL.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    store_url: str = "http://localhost:8001/store"   # external API
    admin_url: str = "http://localhost:8001/admin"   # internal API
    admin_api_key: str = "local-admin-key"
    conduit_url: str = "http://localhost:8000/api"   # RealWorld API
    http_timeout: float = 10.0


@lru_cache
def get_settings() -> Settings:
    """Read once per process, like a module-level config import in TS."""
    return Settings()
