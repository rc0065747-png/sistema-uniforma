import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple

from app.config import (
    DB_ENGINE,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
    SQLITE_PATH,
)


def calcular_anticipo_minimo(precio: float | Decimal) -> Decimal:
    val = Decimal(str(precio)) * Decimal("0.50")
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class DatabaseSession:
    def __init__(self):
        self.engine = "sqlite"
        self.conn = None
        if DB_ENGINE == "postgresql" and DB_PASSWORD != "cambie_esta_contrasena_en_su_archivo_env":
            try:
                import pg8000.dbapi as pg_dbapi
                self.conn = pg_dbapi.connect(
                    host=DB_HOST,
                    port=DB_PORT,
                    database=DB_NAME,
                    user=DB_USER,
                    password=DB_PASSWORD,
                )
                self.engine = "postgresql"
                return
            except Exception as e:
                print(f"[WARN] No se pudo conectar a PostgreSQL ({e}). Usando respaldo local SQLite.")

        SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(SQLITE_PATH))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")

    def _adapt_sql(self, sql: str) -> str:
        if self.engine == "postgresql":
            return sql.replace("?", "%s")
        return sql

    def query_all(self, sql: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(self._adapt_sql(sql), params)
        if self.engine == "postgresql":
            cols = [d[0].lower() for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
        return [dict(r) for r in cur.fetchall()]

    def query_one(self, sql: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
        rows = self.query_all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql: str, params: Tuple[Any, ...] = ()) -> None:
        cur = self.conn.cursor()
        cur.execute(self._adapt_sql(sql), params)

    def commit(self) -> None:
        self.conn.commit()

    def close(self) -> None:
        if self.conn:
            self.conn.close()


def get_db_connection() -> DatabaseSession:
    return DatabaseSession()


def listar_usuarios() -> List[Dict[str, Any]]:
    db = get_db_connection()
    try:
        return db.query_all("SELECT id_usuario, nombre, rol FROM USUARIO ORDER BY id_usuario;")
    finally:
        db.close()


def listar_prendas() -> List[Dict[str, Any]]:
    db = get_db_connection()
    try:
        rows = db.query_all(
            "SELECT id_prenda, modelo, talla, precio, existencia, apartadas, fecha_estimada FROM PRENDA ORDER BY id_prenda;"
        )
        for r in rows:
            r["precio"] = float(r["precio"])
            r["anticipo_minimo"] = float(calcular_anticipo_minimo(r["precio"]))
        return rows
    finally:
        db.close()


def listar_entradas_recientes() -> List[Dict[str, Any]]:
    db = get_db_connection()
    try:
        return db.query_all(
            """
            SELECT e.id_entrada, e.cantidad, e.fecha,
                   p.id_prenda, p.modelo, p.talla, p.precio, p.existencia,
                   u.nombre AS usuario_nombre, u.rol AS usuario_rol
            FROM ENTRADA_MERCANCIA e
            INNER JOIN PRENDA p ON e.id_prenda = p.id_prenda
            INNER JOIN USUARIO u ON e.id_usuario = u.id_usuario
            ORDER BY e.id_entrada DESC;
            """
        )
    finally:
        db.close()


def listar_apartados_detallados(busqueda: str = "") -> List[Dict[str, Any]]:
    db = get_db_connection()
    try:
        sql = """
            SELECT a.id_apartado, a.tipo, a.fecha_registro, a.fecha_limite,
                   a.precio_aplicado, a.estado,
                   c.id_cliente, c.nombre AS cliente_nombre, c.telefono AS cliente_telefono,
                   p.id_prenda, p.modelo AS prenda_modelo, p.talla AS prenda_talla,
                   u.nombre AS vendedor_nombre,
                   COALESCE(SUM(pg.monto), 0.00) AS total_abonado
            FROM APARTADO a
            INNER JOIN CLIENTE c ON a.id_cliente = c.id_cliente
            INNER JOIN PRENDA p ON a.id_prenda = p.id_prenda
            INNER JOIN USUARIO u ON a.id_usuario = u.id_usuario
            LEFT JOIN PAGO pg ON a.id_apartado = pg.id_apartado
        """
        params: Tuple[Any, ...] = ()
        if busqueda.strip():
            q_like = f"%{busqueda.strip().lower()}%"
            sql += " WHERE LOWER(c.nombre) LIKE ? OR LOWER(c.telefono) LIKE ? "
            params = (q_like, q_like)
        sql += """
            GROUP BY a.id_apartado, a.tipo, a.fecha_registro, a.fecha_limite,
                     a.precio_aplicado, a.estado, c.id_cliente, c.nombre, c.telefono,
                     p.id_prenda, p.modelo, p.talla, u.nombre
            ORDER BY a.id_apartado DESC;
        """
        rows = db.query_all(sql, params)
        for r in rows:
            precio = float(r["precio_aplicado"])
            abonado = float(r["total_abonado"])
            r["precio_aplicado"] = precio
            r["total_abonado"] = abonado
            r["saldo_pendiente"] = max(0.0, round(precio - abonado, 2))
        return rows
    finally:
        db.close()


def obtener_resumen_bd() -> Dict[str, Any]:
    db = get_db_connection()
    try:
        tablas = ["USUARIO", "CLIENTE", "PRENDA", "ENTRADA_MERCANCIA", "APARTADO", "PAGO", "NOTIFICACION"]
        conteos = {}
        for t in tablas:
            row = db.query_one(f"SELECT COUNT(*) AS c FROM {t};")
            conteos[t] = int(row["c"]) if row else 0
        return {"motor": db.engine, "conteos": conteos}
    finally:
        db.close()
