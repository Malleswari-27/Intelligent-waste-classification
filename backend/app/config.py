"""Backend configuration loaded from environment variables / .env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Intelligent Waste Classification API"
    app_version: str = "1.0.0"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "waste_classification_db"
    mongodb_collection: str = "classifications"

    model_path: str = "../ml/models/waste_mobilenetv2.keras"
    class_indices_path: str = "../ml/models/class_indices.json"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    demo_mode: bool = False
    max_upload_mb: int = 10

    def resolved_model_path(self) -> Path:
        path = Path(self.model_path)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()

    def resolved_class_indices_path(self) -> Path:
        path = Path(self.class_indices_path)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()

    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
