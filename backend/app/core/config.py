from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    secret_key: str = "change-me-in-production-please-use-strong-key"
    algorithm: str = "HS256"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@slotly.local"
    frontend_url: str = "http://localhost:3000"


settings = Settings()
