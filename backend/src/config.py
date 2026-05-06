import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage" / "files"

# Настройки БД
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "backend-db")
POSTGRES_PORT = os.getenv("PGPORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "test")

DB_URL = (
    f"postgresql+asyncpg://{POSTGRES_USER}:"
    f"{POSTGRES_PASSWORD}@{POSTGRES_HOST}:"
    f"{POSTGRES_PORT}/{POSTGRES_DB}"
)

# Настройки Redis / Celery
REDIS_URL = os.getenv("REDIS_URL", "redis://backend-redis:6379/0")
