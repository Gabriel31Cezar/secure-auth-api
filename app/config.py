from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Secure Auth & Image Search API"
    PROJECT_VERSION: str = "2.0.0"

    SECRET_KEY: str = "change-me-in-production-super-secret-key-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DATABASE_URL: str = "sqlite:///./sql_app.db"
    ALLOWED_SCAN_DIR: str = "."
    FIRST_ADMIN_USERNAME: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_allowed_scan_dir(self) -> Path:
        return Path(self.ALLOWED_SCAN_DIR).expanduser().resolve()


settings = Settings()