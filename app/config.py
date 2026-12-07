import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Carga opcional de .env sin depender obligatoriamente de python-dotenv
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except Exception:
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

APP_NAME = "Sistema Uniforma"
APP_VERSION = "v1.3.0-E3"
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
DEFAULT_USER_ID = int(os.getenv("DEFAULT_USER_ID", "101"))

DB_ENGINE = os.getenv("DB_ENGINE", "postgresql").lower()
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "uniforma_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "cambie_esta_contrasena_en_su_archivo_env")
SQLITE_PATH = BASE_DIR / "database" / "uniforma.db"
