"""Application settings loaded from environment variables or .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://eke_ops:eke_ops@localhost:5433/eke_ops_dev"
    enable_demo_auth: bool = False
    jwt_secret_key: str = ""
    enable_demo_password_reset: bool = False
    demo_reset_url: str = "http://127.0.0.1:5173/"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
