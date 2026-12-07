from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "KIKSMA AI Video Studio API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database: SQLite for development, PostgreSQL for production
    DATABASE_URL: str = "sqlite+aiosqlite:///./storage/kiksma_studio.db"

    # Security / JWT (set AUTH_ENABLED=True in multi-user production)
    AUTH_ENABLED: bool = False
    JWT_SECRET_KEY: str = "change-me-in-production-32-bytes-minimum"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    # Storage & Upload Limits
    STORAGE_ROOT: Path = Path(__file__).resolve().parent.parent / "storage"
    MAX_UPLOAD_SIZE_BYTES: int = 4 * 1024 * 1024 * 1024  # 4 GB
    ALLOWED_VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".mov", ".mkv", ".avi", ".webm")
    ALLOWED_SUBTITLE_EXTENSIONS: tuple[str, ...] = (".srt", ".vtt", ".ass", ".txt")


settings = Settings()
