from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_env: str
    debug: bool
    host: str
    port: int
    allow_origins: list[str]

    mongodb_username: str
    mongodb_password: str
    mongodb_uri: str
    mongodb_database: str

    groq_api_key: str
    groq_model_primary: str
    groq_model_fallback: str

    gemini_api_key: str
    gemini_model_primary: str

    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
