import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

DB_FILE = BASE_DIR / "database" / "uniforma.db"
SCHEMA_FILE = BASE_DIR / "database" / "01_schema_uniforma.sql"
SEED_FILE = BASE_DIR / "database" / "02_seed_demo.sql"


def init_sqlite(load_seed: bool = True) -> None:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE))
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        if load_seed and SEED_FILE.exists():
            conn.executescript(SEED_FILE.read_text(encoding="utf-8"))
        conn.commit()
        print("[OK] Esquema 3FN creado exitosamente en: database/uniforma.db")
        if load_seed:
            print("[OK] Datos ficticios de demostración (02_seed_demo.sql) cargados correctamente.")
        print("\nResumen de las 7 tablas en UniformaDB (3FN):")
        print("----------------------------------------------------")
        for tbl in ["USUARIO", "CLIENTE", "PRENDA", "ENTRADA_MERCANCIA", "APARTADO", "PAGO", "NOTIFICACION"]:
            c = conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]
            print(f"  - {tbl:<20}: {c} registros")
        print("----------------------------------------------------")
    finally:
        conn.close()


if __name__ == "__main__":
    init_sqlite(load_seed=True)
