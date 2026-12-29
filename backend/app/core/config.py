"""Settings from environment variables. No secrets in code (NFR-07)."""
import os
import pathlib
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _env(name, default, cast=str):
    return field(default_factory=lambda: cast(os.getenv(name, default)))


@dataclass
class Settings:
    database_url: str = _env("DATABASE_URL", f"sqlite:///{(ROOT / 'storage' / 'demo.db').as_posix()}")
    upload_dir: pathlib.Path = _env("UPLOAD_DIR", str(ROOT / "storage" / "uploads"), pathlib.Path)
    ml_url: str = _env("ML_SERVICE_URL", "http://127.0.0.1:8001")
    ml_timeout_s: float = _env("ML_SERVICE_TIMEOUT_S", "5", float)
    ml_batch_timeout_s: float = _env("ML_BATCH_TIMEOUT_S", "60", float)
    max_file_mb: int = _env("BATCH_MAX_FILE_MB", "10", int)
    max_items: int = _env("BATCH_MAX_ITEMS", "50000", int)
    max_chars: int = _env("TEXT_MAX_CHARS", "2000", int)
    chunk_size: int = _env("PREDICT_BATCH_SIZE", "64", int)
    retention_days: int = _env("RETENTION_DAYS", "30", int)


settings = Settings()
