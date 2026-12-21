"""Configuration de l'application, lue depuis l'environnement."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Toutes les variables d'environnement de l'API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://scolarite:scolarite@localhost:5432/scolarite"
    log_level: str = "INFO"
    slow_request_ms: int = 1000

    jwt_secret: str = ""
    jwt_access_minutes: int = 15
    jwt_refresh_days: int = 7
    receipt_hmac_secret: str = ""

    cookie_domain: str = ""
    cors_origins: str = "http://localhost:5173"
    public_api_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"

    email_backend: str = "smtp"
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    brevo_api_key: str = ""
    mail_from_email: str = ""
    mail_from_name: str = ""

    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket_private: str = ""
    r2_bucket_backups: str = ""
    r2_prefix_private: str = "recus/"
    r2_prefix_backups: str = "backups/"
    cloudinary_url: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        """Origines CORS, séparées par des virgules dans l'environnement."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def r2_endpoint(self) -> str:
        """Endpoint S3 de R2, déduit de l'identifiant de compte."""
        return f"https://{self.r2_account_id}.r2.cloudflarestorage.com"


@lru_cache
def get_settings() -> Settings:
    """Une seule instance de configuration par processus."""
    return Settings()


settings = get_settings()
