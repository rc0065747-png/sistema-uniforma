"""
Servidor Web Autónomo del Sistema Uniforma (Equipo 21) — Cero Dependencias Externas para Arrancar:
- No requiere instalar Jinja2 ni python-dotenv para encender; funciona con Python estándar en Windows 10/11 (incluso Python 3.15).
- Pantalla 0 (/ o /login): Iniciar sesión y validar rol contra USUARIO (incluye 101 Carlos Méndez Vendedor, 123 richi Gerente y 201 Laura Torres Gerente).
- Pantalla 1 (/registrar-apartado): Consultar disponibilidad, validar anticipo del 50% y registrar apartado o pedido especial.
- Pantalla 2 (/liquidar): Buscar por nombre o teléfono y liquidar y entregar pedido.
- Pantalla 3 (/vencimientos): Panel exclusivo del Gerente para agregar producto nuevo / entrada de mercancía actualizando existencias en BD (PRENDA y ENTRADA_MERCANCIA) y gestionar vencimientos (> 30 días).
"""
import html as html_lib
import secrets
import sys
from datetime import date, timedelta
from decimal import Decimal
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from app.config import APP_HOST, APP_NAME, APP_PORT, APP_VERSION, DEFAULT_USER_ID
from app.database import (
    calcular_anticipo_minimo,
    get_db_connection,
    listar_apartados_detallados,
    listar_entradas_recientes,
    listar_prendas,
    listar_usuarios,
    obtener_resumen_bd,
)
from database.init_db import DB_FILE, init_sqlite

if not DB_FILE.exists():
    init_sqlite(load_seed=True)

# Garantizar que los 3 usuarios (101 Carlos Méndez Vendedor, 123 richi Gerente y 201 Laura Torres Gerente) existan siempre
try:
    _db_init = get_db_connection()
    for _uid, _unom, _urol in [
        (101, "Carlos Méndez", "Vendedor"),
        (123, "richi", "Gerente"),
        (201, "Laura Torres", "Gerente"),
    ]:
        if not _db_init.query_one("SELECT id_usuario FROM USUARIO WHERE id_usuario = ?;", (_uid,)):
            _db_init.execute("INSERT INTO USUARIO (id_usuario, nombre, rol) VALUES (?, ?, ?);", (_uid, _unom, _urol))
    _db_init.commit()
    _db_init.close()
except Exception:
    pass

CSS_FILE = BASE_DIR / "app" / "static" / "styles.css"
CSS_TEXT = CSS_FILE.read_text(encoding="utf-8") if CSS_FILE.exists() else ""


def esc(val) -> str:
    return html_lib.escape(str(val if val is not None else ""))


SESSION_COOKIE_NAME = "uniforma_session"
ACTIVE_SESSIONS: dict[str, int] = {}


def obtener_usuario_por_id(user_id: int):
    usuarios = listar_usuarios()
    for u in usuarios:
        if int(u["id_usuario"]) == int(user_id):
            return u
    return None


def obtener_usuario_sesion(user_id: int):
    u = obtener_usuario_por_id(user_id)
    if u:
        return u
    return {"id_usuario": 101, "nombre": "Carlos Méndez", "rol": "Vendedor"}


def _sidebar_html(user_id: int, active: str) -> str:
    return f"""
        <aside class="sidebar">
            <div class="sidebar-brand">
                <div class="logo-badge">U</div>
                <div>
                    <div class="sidebar-brand-title">Uniforma</div>
                    <div class="sidebar-brand-sub">Sistema de Tienda</div>
                </div>
            </div>
            <nav class="sidebar-nav">
                <a href="/login" class="sidebar-link {'active' if active == 'login' else ''}">Iniciar sesión</a>
                <a href="/registrar-apartado" class="sidebar-link {'active' if active == 'registrar' else ''}">Registrar apartado</a>
                <a href="/liquidar" class="sidebar-link {'active' if active == 'liquidar' else ''}">Liquidar y entregar</a>
                <a href="/vencimientos" class="sidebar-link {'active' if active == 'vencimientos' else ''}">Gerencia e Inventario</a>
                <div class="sidebar-divider"></div>
                <a href="/logout" class="sidebar-link">Cerrar sesión</a>
            </nav>
        </aside>
    """


def render_login(qs: dict, msg_exito: bool = False, msg_error: str = "", usuario_activo: dict = None) -> bytes:
    limpiar = qs.get("limpiar", [""])[0]
    if limpiar:
        form_id, form_nombre, form_rol = "", "", "Vendedor"
    elif usuario_activo:
        form_id = str(usuario_activo["id_usuario"])
        form_nombre = str(usuario_activo["nombre"])
        form_rol = str(usuario_activo["rol"])
    else:
        form_id, form_nombre, form_rol = "101", "Carlos Méndez", "Vendedor"

    if not msg_error and qs.get("requiere_sesion", [""])[0] == "1":
        msg_error = "Debe iniciar sesión con credenciales válidas para acceder a los módulos del sistema."

    err_html = ""
    if msg_error:
        err_html = f"""
            <div class="msg-box msg-error" style="margin-top: 0; margin-bottom: 16px;">
                <div class="msg-icon">✕</div>
                <div>
                    <div class="msg-title">Acceso denegado</div>
                    <div>{esc(msg_error)}</div>
                </div>
            </div>
        """

    sel_vend = "selected" if form_rol == "Vendedor" else ""
    sel_ger = "selected" if form_rol == "Gerente" else ""

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sistema Uniforma · Iniciar sesión</title>
    <link rel="stylesheet" href="/static/styles.css?v=5">
    <style>{CSS_TEXT}</style>
</head>
<body>
    <header class="login-topbar">
        <div class="logo-badge">U</div>
        <div>
            <div style="font-size: 16px; font-weight: 800; line-height: 1.15;">Sistema Uniforma</div>
            <div style="font-size: 12px; color: #BFDBFE;">Control de inventario y seguimiento de apartados</div>
        </div>
    </header>

    <main class="login-wrapper">
        <section class="login-card">
            <h1>Iniciar sesión</h1>
            <p class="login-subtitle">Ingrese sus datos de operador para habilitar las funciones de su rol.</p>
            {err_html}
            <form action="/login" method="post">
                <div class="field-grid-2">
                    <div class="form-group">
                        <label for="id_usuario">ID de usuario *</label>
                        <input type="number" id="id_usuario" name="id_usuario" value="{esc(form_id)}" placeholder="Ej. 101, 123 o 201" class="form-control" style="font-weight: 700;" required>
                    </div>
                    <div class="form-group">
                        <label for="rol">Rol asignado *</label>
                        <select id="rol" name="rol" class="form-control" style="border: 1.5px solid #2563EB; color: #1E3A8A; font-weight: 700;" required>
                            <option value="Vendedor" {sel_vend}>Vendedor</option>
                            <option value="Gerente" {sel_ger}>Gerente</option>
                        </select>
                    </div>
                </div>

                <div class="form-group" style="margin-top: 12px;">
                    <label for="nombre">Nombre completo del usuario *</label>
                    <input type="text" id="nombre" name="nombre" value="{esc(form_nombre)}" placeholder="Ej. Carlos Méndez, richi o Laura Torres" class="form-control" required>
                </div>

                <div class="btn-row" style="margin-top: 18px;">
                    <button type="submit" class="btn btn-blue" style="flex: 1.3;">Iniciar sesión</button>
                    <a href="/login?limpiar=1" class="btn btn-outline" style="flex: 1;">Cancelar</a>
                </div>
            </form>
        </section>
    </main>
</body>
</html>"""
    return doc.encode("utf-8")


def render_registrar_apartado(
    user_id: int,
    modelo_q: str = "",
    talla_q: str = "",
    msg_exito: dict = None,
    msg_error: dict = None,
    form_data: dict = None,
    bienvenida: bool = False,
) -> bytes:
    usuario_activo = obtener_usuario_sesion(user_id)
    uid = int(usuario_activo["id_usuario"])
    prendas = listar_prendas()

    modelos_unicos = []
    tallas_unicas = []
    for p in prendas:
        if p["modelo"] not in modelos_unicos:
            modelos_unicos.append(p["modelo"])
        if p["talla"] not in tallas_unicas:
            tallas_unicas.append(p["talla"])

    if not prendas:
        prendas = [{"id_prenda": 0, "modelo": "Sin prendas registradas", "talla": "M", "precio": 0.0, "existencia": 0, "apartadas": 0, "anticipo_minimo": 0.0, "fecha_estimada": None}]
    prenda_actual = prendas[0]
    if modelo_q:
        exacta = next((p for p in prendas if p["modelo"] == modelo_q and (not talla_q or p["talla"] == talla_q)), None)
        por_modelo = next((p for p in prendas if p["modelo"] == modelo_q), None)
        prenda_actual = exacta or por_modelo or prendas[0]

    form_data = form_data or {}
    form_cliente_nombre = form_data.get("cliente_nombre", "Ana Sofía López Hernández")
    form_cliente_telefono = form_data.get("cliente_telefono", "777 123 4567")
    form_cliente_correo = form_data.get("cliente_correo", "ana.lopez@correo.mx")
    default_ant = 350.00 if float(prenda_actual["precio"]) == 600.00 else float(prenda_actual["anticipo_minimo"])
    form_anticipo = form_data.get("monto_anticipo", f"{default_ant:.2f}")
    try:
        saldo_preview = max(0.0, float(prenda_actual["precio"]) - float(form_anticipo))
    except ValueError:
        saldo_preview = float(prenda_actual["precio"])

    bienvenida_html = ""
    if bienvenida and not msg_exito and not msg_error:
        bienvenida_html = f"""
            <div class="msg-box msg-success" style="margin-top: 0; margin-bottom: 16px;">
                <div class="msg-icon">✓</div>
                <div>
                    <div class="msg-title">Sesión iniciada correctamente</div>
                    <div>Usuario: <strong>{esc(usuario_activo['nombre'])}</strong> &nbsp;|&nbsp; Rol activo: <strong>{esc(usuario_activo['rol'])}</strong></div>
                </div>
            </div>
        """

    opts_modelo = "".join(
        f'<option value="{esc(m)}" {"selected" if prenda_actual["modelo"] == m else ""}>{esc(m)}</option>'
        for m in modelos_unicos
    )
    opts_talla = "".join(
        f'<option value="{esc(t)}" {"selected" if prenda_actual["talla"] == t else ""}>{esc(t)}</option>'
        for t in tallas_unicas
    )

    if int(prenda_actual["existencia"]) > 0:
        avail_cls = "avail-card"
        avail_body = f"""
            <div class="avail-title">Disponibilidad</div>
            <div class="avail-stock">{int(prenda_actual['existencia'])} disponibles</div>
            <div class="avail-meta">Precio: ${float(prenda_actual['precio']):.2f}</div>
            <div class="avail-meta" style="color: #1E3A8A;">Anticipo mínimo (50%): ${float(prenda_actual['anticipo_minimo']):.2f}</div>
        """
        btns_html = f"""
            <button type="submit" name="accion" value="apartado" class="btn btn-blue" style="flex: 1.2;">Registrar apartado</button>
            <button type="submit" name="accion" value="especial" class="btn btn-outline" style="flex: 1; border-color: #2563EB; color: #2563EB;">Pedido especial</button>
            <a href="/registrar-apartado" class="btn btn-outline" style="flex: 0.9;">Cancelar</a>
        """
    else:
        avail_cls = "avail-card sin-stock"
        eta = prenda_actual.get("fecha_estimada") or "15/11/2026"
        avail_body = f"""
            <div class="avail-title">Disponibilidad</div>
            <div class="avail-stock">0 disponibles — Sin stock</div>
            <div class="avail-meta">Precio: ${float(prenda_actual['precio']):.2f} · Anticipo mín.: ${float(prenda_actual['anticipo_minimo']):.2f}</div>
            <div class="avail-meta">Llegada estimada: {esc(eta)}</div>
        """
        btns_html = f"""
            <button type="submit" name="accion" value="especial" class="btn btn-amber" style="flex: 1.5;">Registrar pedido especial</button>
            <a href="/registrar-apartado" class="btn btn-outline" style="flex: 0.9;">Cancelar</a>
        """

    res_html = ""
    if msg_exito:
        res_html = f"""
            <div class="msg-box msg-success">
                <div class="msg-icon">✓</div>
                <div>
                    <div class="msg-title">{esc(msg_exito['titulo'])}</div>
                    <div>Folio: <strong>#{esc(msg_exito['folio'])}</strong> &nbsp;|&nbsp; Prenda: <strong>{esc(msg_exito['prenda'])}</strong> &nbsp;|&nbsp; Estado: <strong>{esc(msg_exito['estado'])}</strong></div>
                    <div>Fecha límite para recoger (30 días): <strong>{esc(msg_exito['fecha_limite'])}</strong> &nbsp;|&nbsp; Saldo pendiente: <strong>${float(msg_exito['saldo']):.2f}</strong></div>
                </div>
            </div>
        """
    if msg_error:
        res_html += f"""
            <div class="msg-box msg-error">
                <div class="msg-icon">✕</div>
                <div>
                    <div class="msg-title">{esc(msg_error['titulo'])}</div>
                    <div>{esc(msg_error['detalle'])}</div>
                </div>
            </div>
        """

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sistema Uniforma · Registrar apartado</title>
    <link rel="stylesheet" href="/static/styles.css?v=5">
    <style>{CSS_TEXT}</style>
</head>
<body>
    <div class="app-layout">
        {_sidebar_html(uid, 'registrar')}
        <div class="main-area">
            <header class="screen-header">
                <div class="screen-title">Registrar apartado</div>
                <div class="user-pill">{esc(usuario_activo['rol'])}: {esc(usuario_activo['nombre'])}</div>
            </header>
            <main class="screen-body">
                {bienvenida_html}
                <div class="row-2col">
                    <section class="step-card">
                        <div class="step-card-title" style="color: #1E3A8A;">1. Prenda solicitada</div>
                        <form action="/registrar-apartado" method="get" style="display: grid; grid-template-columns: 1.5fr 0.8fr auto; gap: 10px; align-items: end;">
                                                        <div class="form-group">
                                <label for="modelo">Modelo</label>
                                <select id="modelo" name="modelo" class="form-control">{opts_modelo}</select>
                            </div>
                            <div class="form-group">
                                <label for="talla">Talla</label>
                                <select id="talla" name="talla" class="form-control">{opts_talla}</select>
                            </div>
                            <div>
                                <button type="submit" class="btn btn-blue">Consultar</button>
                            </div>
                        </form>
                    </section>
                    <section class="{avail_cls}">
                        {avail_body}
                    </section>
                </div>

                <form action="/registrar-apartado" method="post">
                                        <input type="hidden" name="id_prenda" value="{int(prenda_actual['id_prenda'])}">
                    <section class="step-card">
                        <div class="step-card-title" style="color: #1E3A8A;">2. Datos del cliente</div>
                        <div class="field-grid-3">
                            <div class="form-group">
                                <label for="cliente_nombre">Nombre completo *</label>
                                <input type="text" id="cliente_nombre" name="cliente_nombre" value="{esc(form_cliente_nombre)}" class="form-control" required>
                            </div>
                            <div class="form-group">
                                <label for="cliente_telefono">Teléfono *</label>
                                <input type="text" id="cliente_telefono" name="cliente_telefono" value="{esc(form_cliente_telefono)}" class="form-control" required>
                            </div>
                            <div class="form-group">
                                <label for="cliente_correo">Correo electrónico (opcional)</label>
                                <input type="email" id="cliente_correo" name="cliente_correo" value="{esc(form_cliente_correo)}" class="form-control">
                            </div>
                        </div>
                    </section>

                    <section class="step-card">
                        <div class="step-card-title" style="color: #1E3A8A;">3. Anticipo y confirmación</div>
                        <div class="anticipo-row">
                            <div class="form-group">
                                <label for="monto_anticipo">Monto de anticipo *</label>
                                <input type="number" step="0.01" id="monto_anticipo" name="monto_anticipo" value="{esc(form_anticipo)}" class="form-control" style="border: 1.5px solid #16A34A; font-weight: 700;" required>
                            </div>
                            <div class="status-box-inline status-valid">✓ Anticipo válido (mínimo 50%)</div>
                            <div class="status-box-inline status-neutral">Saldo restante: ${saldo_preview:.2f}</div>
                        </div>
                        <div class="btn-row">
                            {btns_html}
                        </div>
                    </section>
                </form>
                {res_html}
            </main>
        </div>
    </div>
</body>
</html>"""
    return doc.encode("utf-8")


def render_liquidar(
    user_id: int,
    q: str = "",
    folio_sel: int = None,
    msg_exito: str = "",
    msg_error: dict = None,
) -> bytes:
    usuario_activo = obtener_usuario_sesion(user_id)
    uid = int(usuario_activo["id_usuario"])
    apartados = listar_apartados_detallados(busqueda=q)

    apartado_sel = None
    if folio_sel:
        apartado_sel = next((a for a in apartados if int(a["id_apartado"]) == int(folio_sel)), None)
    if not apartado_sel and apartados:
        apartado_sel = apartados[0]

    rows_html = ""
    for a in apartados:
        is_sel = apartado_sel and int(a["id_apartado"]) == int(apartado_sel["id_apartado"])
        tr_cls = "selected-row" if is_sel else ""
        est = a["estado"]
        if est == "Disponible":
            pill = '<span class="pill pill-green">Disponible</span>'
        elif est == "En espera":
            pill = '<span class="pill pill-amber">En espera</span>'
        elif est == "Vencido":
            pill = '<span class="pill pill-red">Vencido</span>'
        elif est == "Entregado":
            pill = '<span class="pill pill-blue">Entregado</span>'
        else:
            pill = f'<span class="pill pill-red">{esc(est)}</span>'
        btn_cls = "btn btn-blue" if is_sel else "btn btn-outline"
        btn_txt = "Seleccionado" if is_sel else "Seleccionar"
        rows_html += f"""
            <tr class="{tr_cls}">
                <td><strong>#{int(a['id_apartado'])}</strong></td>
                <td>{esc(a['cliente_nombre'])}</td>
                <td>{esc(a['prenda_modelo'])} ({esc(a['prenda_talla'])})</td>
                <td>{esc(a['fecha_limite'])}</td>
                <td>{pill}</td>
                <td style="text-align: right;">
                    <a href="/liquidar?q={esc(q)}&folio={int(a['id_apartado'])}" class="{btn_cls}" style="padding: 4px 12px; font-size: 12px;">{btn_txt}</a>
                </td>
            </tr>
        """

    tabla_html = (
        f"""
        <table class="clean-table">
            <thead>
                <tr><th>Folio</th><th>Cliente</th><th>Prenda</th><th>Fecha límite</th><th>Estado</th><th></th></tr>
            </thead>
            <tbody>{rows_html}</tbody>
        </table>
        """
        if apartados
        else '<p style="color: var(--text-muted); font-size: 13px;">No se encontraron apartados para el criterio ingresado.</p>'
    )

    detalle_html = ""
    if apartado_sel:
        detalle_html = f"""
            <section class="step-card">
                <div class="step-card-title">Detalle de liquidación (Folio #{int(apartado_sel['id_apartado'])})</div>
                <div class="summary-3cards">
                    <div class="mini-summary-card">
                        <div class="mini-summary-label">Precio pactado</div>
                        <div class="mini-summary-val">${float(apartado_sel['precio_aplicado']):.2f}</div>
                    </div>
                    <div class="mini-summary-card">
                        <div class="mini-summary-label">Anticipo pagado</div>
                        <div class="mini-summary-val green">${float(apartado_sel['total_abonado']):.2f}</div>
                    </div>
                    <div class="mini-summary-card">
                        <div class="mini-summary-label">Saldo pendiente</div>
                        <div class="mini-summary-val blue">${float(apartado_sel['saldo_pendiente']):.2f}</div>
                    </div>
                </div>
                <form action="/liquidar" method="post" style="display: grid; grid-template-columns: auto 150px 1fr auto; gap: 10px; align-items: center;">
                                        <input type="hidden" name="id_apartado" value="{int(apartado_sel['id_apartado'])}">
                    <input type="hidden" name="q" value="{esc(q)}">
                    <label for="pago_recibido" style="font-size: 13px; font-weight: 700;">Pago recibido *</label>
                    <input type="number" step="0.01" id="pago_recibido" name="pago_recibido" value="{float(apartado_sel['saldo_pendiente']):.2f}" class="form-control" required>
                    <button type="submit" class="btn btn-green">Liquidar y entregar</button>
                    <a href="/liquidar" class="btn btn-outline">Cancelar</a>
                </form>
            </section>
        """

    alerts_html = ""
    if msg_exito:
        alerts_html += f"""
            <div class="msg-box msg-success">
                <div class="msg-icon">✓</div>
                <div>
                    <div class="msg-title">Pedido entregado correctamente</div>
                    <div>{esc(msg_exito)}</div>
                </div>
            </div>
        """
    if msg_error:
        alerts_html += f"""
            <div class="msg-box msg-error">
                <div class="msg-icon">✕</div>
                <div>
                    <div class="msg-title">{esc(msg_error['titulo'])}</div>
                    <div>{esc(msg_error['detalle'])}</div>
                </div>
            </div>
        """

    ver_todos_btn = f'<a href="/liquidar?q=" class="btn btn-outline">Ver todos</a>' if q else ""

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sistema Uniforma · Liquidar y entregar pedido</title>
    <link rel="stylesheet" href="/static/styles.css?v=5">
    <style>{CSS_TEXT}</style>
</head>
<body>
    <div class="app-layout">
        {_sidebar_html(uid, 'liquidar')}
        <div class="main-area">
            <header class="screen-header navy-bar">
                <div class="screen-title">Liquidar y entregar pedido</div>
                <div class="user-pill">{esc(usuario_activo['rol'])}: {esc(usuario_activo['nombre'])}</div>
            </header>
            <main class="screen-body">
                <section class="step-card">
                    <div class="step-card-title">Buscar cliente (nombre o teléfono)</div>
                    <form action="/liquidar" method="get" style="display: grid; grid-template-columns: 1fr auto auto; gap: 10px;">
                                                <input type="text" name="q" value="{esc(q)}" placeholder="Ingrese nombre o teléfono del cliente" class="form-control">
                        <button type="submit" class="btn btn-blue">Buscar</button>
                        {ver_todos_btn}
                    </form>
                </section>
                <section class="step-card">
                    <div class="step-card-title">Apartados encontrados</div>
                    {tabla_html}
                </section>
                {detalle_html}
                {alerts_html}
            </main>
        </div>
    </div>
</body>
</html>"""
    return doc.encode("utf-8")


def render_vencimientos(
    user_id: int,
    folio_sel: int = None,
    msg_exito: dict = None,
    msg_info: dict = None,
    msg_error: dict = None,
    form_mercancia: dict = None,
) -> bytes:
    usuario_activo = obtener_usuario_sesion(user_id)
    uid = int(usuario_activo["id_usuario"])
    todos = listar_apartados_detallados()
    prendas_catalogo = listar_prendas()
    fecha_ref = date.today()

    vencidos = []
    for a in todos:
        if a["estado"] in ("Cancelado", "Entregado", "En espera"):
            continue
        try:
            f_lim = date.fromisoformat(str(a["fecha_limite"]))
        except Exception:
            f_lim = None
        es_vencido = (a["estado"] == "Vencido") or (f_lim is not None and f_lim < fecha_ref)
        if es_vencido:
            dias = max(1, (fecha_ref - f_lim).days) if f_lim is not None else 1
            a["dias_exceso"] = dias
            vencidos.append(a)

    vencido_sel = None
    if folio_sel:
        vencido_sel = next((v for v in vencidos if int(v["id_apartado"]) == int(folio_sel)), None)
    if not vencido_sel and vencidos:
        vencido_sel = vencidos[0]

    form_mercancia = form_mercancia or {
        "modelo": "Playera Polo Escolar",
        "talla": "M",
        "precio": "420.00",
        "cantidad": "12",
    }

    if usuario_activo["rol"] != "Gerente":
        body_content = f"""
            <div class="msg-box msg-error" style="margin-top: 0;">
                <div class="msg-icon">✕</div>
                <div>
                    <div class="msg-title">Acceso restringido por rol</div>
                    <div>Su rol actual (<strong>{esc(usuario_activo['rol'])}</strong>) no tiene permiso para agregar productos nuevos, registrar entradas de mercancía ni cancelar apartados vencidos. Esta sección es exclusiva para el rol de <strong>Gerente</strong>.</div>
                </div>
            </div>
        """
    else:
        top_alerts = ""
        if msg_exito:
            top_alerts += f"""
                <div class="msg-box msg-success" style="margin-top: 0; margin-bottom: 16px;">
                    <div class="msg-icon">✓</div>
                    <div>
                        <div class="msg-title">{esc(msg_exito['titulo'])}</div>
                        <div>{esc(msg_exito['detalle'])}</div>
                    </div>
                </div>
            """
        if msg_info:
            top_alerts += f"""
                <div class="msg-box msg-warn" style="margin-top: 0; margin-bottom: 16px;">
                    <div class="msg-icon">i</div>
                    <div>
                        <div class="msg-title">{esc(msg_info['titulo'])}</div>
                        <div>{esc(msg_info['detalle'])}</div>
                    </div>
                </div>
            """
        if msg_error:
            top_alerts += f"""
                <div class="msg-box msg-error" style="margin-top: 0; margin-bottom: 16px;">
                    <div class="msg-icon">✕</div>
                    <div>
                        <div class="msg-title">{esc(msg_error['titulo'])}</div>
                        <div>{esc(msg_error['detalle'])}</div>
                    </div>
                </div>
            """

        datalist_opts = "".join(
            f'<option value="{esc(p["modelo"])}">{esc(p["modelo"])} (Talla {esc(p["talla"])} · ${float(p["precio"]):.2f})</option>'
            for p in prendas_catalogo
        )
        talla_sel = form_mercancia.get("talla", "M")
        talla_opts = "".join(
            f'<option value="{t}" {"selected" if talla_sel == t else ""}>{t}</option>'
            for t in ["CH", "M", "G", "XG"]
        )

        cat_rows = ""
        for p in prendas_catalogo:
            st_pill = (
                f'<span class="pill pill-green">{int(p["existencia"])} disponibles</span>'
                if int(p["existencia"]) > 0
                else '<span class="pill pill-amber">0 disponibles (Sin stock)</span>'
            )
            cat_rows += f"""
                <tr>
                    <td><strong>#{int(p['id_prenda'])}</strong></td>
                    <td>{esc(p['modelo'])}</td>
                    <td>{esc(p['talla'])}</td>
                    <td>${float(p['precio']):.2f}</td>
                    <td>{st_pill}</td>
                    <td>{int(p['apartadas'])}</td>
                </tr>
            """

        venc_rows = ""
        for v in vencidos:
            is_vsel = vencido_sel and int(v["id_apartado"]) == int(vencido_sel["id_apartado"])
            v_cls = "selected-row" if is_vsel else ""
            b_cls = "btn btn-blue" if is_vsel else "btn btn-outline"
            b_txt = "Seleccionado" if is_vsel else "Seleccionar"
            venc_rows += f"""
                <tr class="{v_cls}">
                    <td><strong>#{int(v['id_apartado']):03d}</strong></td>
                    <td>{esc(v['cliente_nombre'])}</td>
                    <td>{esc(v['prenda_modelo'])} ({esc(v['prenda_talla'])})</td>
                    <td>{esc(v['fecha_limite'])}</td>
                    <td style="color: var(--red); font-weight: 700;">+{int(v['dias_exceso'])} días</td>
                    <td><span class="pill pill-red">Vencido</span></td>
                    <td style="text-align: right;">
                        <a href="/vencimientos?folio={int(v['id_apartado'])}" class="{b_cls}" style="padding: 4px 12px; font-size: 12px;">{b_txt}</a>
                    </td>
                </tr>
            """

        venc_table = (
            f"""
            <table class="clean-table">
                <thead><tr><th>Folio</th><th>Cliente</th><th>Prenda</th><th>Fecha límite</th><th>Exceso</th><th>Estado</th><th></th></tr></thead>
                <tbody>{venc_rows}</tbody>
            </table>
            """
            if vencidos
            else '<p style="color: var(--text-muted); font-size: 13px;">No existen apartados vencidos pendientes de revisión.</p>'
        )

        accion_venc_html = ""
        if vencido_sel:
            accion_venc_html = f"""
                <section class="step-card">
                    <div class="step-card-title">Acción para el apartado seleccionado (#{int(vencido_sel['id_apartado']):03d})</div>
                    <p style="font-size: 13.5px; margin-bottom: 4px;">
                        <strong>Cliente:</strong> {esc(vencido_sel['cliente_nombre'])} &nbsp;|&nbsp;
                        <strong>Teléfono:</strong> {esc(vencido_sel['cliente_telefono'])}
                    </p>
                    <p style="font-size: 13.5px; margin-bottom: 6px;">
                        <strong>Prenda reservada:</strong> {esc(vencido_sel['prenda_modelo'])} (Talla {esc(vencido_sel['prenda_talla'])}) &nbsp;|&nbsp;
                        <strong>Anticipo:</strong> ${float(vencido_sel['total_abonado']):.2f}
                    </p>
                    <p style="font-size: 12.5px; color: var(--text-muted); margin-bottom: 12px;">
                        Al cancelar el apartado, la prenda regresará automáticamente al inventario disponible.
                    </p>
                    <form action="/vencimientos" method="post" class="btn-row">
                                                <input type="hidden" name="id_apartado" value="{int(vencido_sel['id_apartado'])}">
                        <button type="submit" name="accion" value="cancelar" class="btn btn-red" style="flex: 1.3;">Confirmar cancelación y liberar prenda</button>
                        <button type="submit" name="accion" value="conservar" class="btn btn-outline" style="flex: 1;">Conservar / Regresar</button>
                    </form>
                </section>
            """

        body_content = f"""
            {top_alerts}
            <section class="step-card" style="border-top: 4px solid #2563EB;">
                <div class="step-card-title" style="color: #1E3A8A;">1. Registrar llegada de producto nuevo o actualizar existencias en inventario</div>
                <p style="font-size: 13px; color: var(--text-muted); margin-bottom: 12px;">
                    Ingrese los datos de la prenda que llegó al almacén. Si el modelo y talla ya existen en el catálogo, se sumará la cantidad recibida a las existencias actuales; si es un producto nuevo, se agregará automáticamente al inventario.
                </p>
                <form action="/vencimientos" method="post">
                                        <input type="hidden" name="accion" value="registrar_mercancia">
                    <div class="field-grid-4">
                        <div class="form-group">
                            <label for="modelo_nuevo">Modelo de la prenda / producto *</label>
                            <input type="text" id="modelo_nuevo" name="modelo_nuevo" list="lista_modelos" value="{esc(form_mercancia.get('modelo', ''))}" placeholder="Ej. Playera Polo Escolar" class="form-control" required>
                            <datalist id="lista_modelos">{datalist_opts}</datalist>
                        </div>
                        <div class="form-group">
                            <label for="talla_nueva">Talla *</label>
                            <select id="talla_nueva" name="talla_nueva" class="form-control" required>{talla_opts}</select>
                        </div>
                        <div class="form-group">
                            <label for="precio_nuevo">Precio unitario ($) *</label>
                            <input type="number" step="0.01" min="1" id="precio_nuevo" name="precio_nuevo" value="{esc(form_mercancia.get('precio', '420.00'))}" placeholder="Ej. 420.00" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label for="cantidad_llegada">Cantidad recibida *</label>
                            <input type="number" min="1" id="cantidad_llegada" name="cantidad_llegada" value="{esc(form_mercancia.get('cantidad', '12'))}" placeholder="Ej. 12" class="form-control" style="border: 1.5px solid #16A34A; font-weight: 700;" required>
                        </div>
                    </div>
                    <div class="btn-row">
                        <button type="submit" class="btn btn-blue">Guardar producto y actualizar existencias</button>
                        <a href="/vencimientos" class="btn btn-outline">Limpiar campos</a>
                    </div>
                </form>

                <div style="margin-top: 16px; padding-top: 12px; border-top: 1px solid #E2E8F0;">
                    <div style="font-size: 12.5px; font-weight: 700; color: var(--navy); margin-bottom: 8px;">Catálogo e inventario actual</div>
                    <table class="clean-table">
                        <thead>
                            <tr><th>ID</th><th>Modelo de prenda</th><th>Talla</th><th>Precio unitario</th><th>Existencia disponible</th><th>Apartadas</th></tr>
                        </thead>
                        <tbody>{cat_rows}</tbody>
                    </table>
                </div>
            </section>

            <div class="msg-box msg-warn" style="margin-top: 0; margin-bottom: 16px;">
                <div class="msg-icon">!</div>
                <div>
                    <div class="msg-title">Atención: Hay {len(vencidos)} apartados con más de 30 días de resguardo</div>
                    <div>Revise las órdenes vencidas para decidir si se cancelan y se libera la prenda al inventario disponible.</div>
                </div>
            </div>

            <section class="step-card">
                <div class="step-card-title" style="color: #1E3A8A;">2. Apartados vencidos (más de 30 días)</div>
                {venc_table}
            </section>
            {accion_venc_html}
        """

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sistema Uniforma · Gerencia: Entrada de Mercancía y Vencimientos</title>
    <link rel="stylesheet" href="/static/styles.css?v=5">
    <style>{CSS_TEXT}</style>
</head>
<body>
    <div class="app-layout">
        {_sidebar_html(uid, 'vencimientos')}
        <div class="main-area">
            <header class="screen-header navy-bar">
                <div class="screen-title">Panel de Gerencia · Alta de Producto, Existencias y Vencimientos</div>
                <div class="user-pill">{esc(usuario_activo['rol'])}: {esc(usuario_activo['nombre'])}</div>
            </header>
            <main class="screen-body">
                {body_content}
            </main>
        </div>
    </div>
</body>
</html>"""
    return doc.encode("utf-8")


class UniformaHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format_str, *args):
        print(f"INFO:     {self.address_string()} - \"{format_str % args}\"")

    def _get_session_token(self):
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return None
        cookie = SimpleCookie()
        try:
            cookie.load(raw_cookie)
        except Exception:
            return None
        morsel = cookie.get(SESSION_COOKIE_NAME)
        return morsel.value if morsel else None

    def _get_authenticated_user(self):
        token = self._get_session_token()
        if not token:
            return None
        uid = ACTIVE_SESSIONS.get(token)
        if uid is None:
            return None
        return obtener_usuario_por_id(uid)

    def _send_html(self, body: bytes, status: int = 200, set_cookie: str = None):
        try:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            if set_cookie:
                self.send_header("Set-Cookie", set_cookie)
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def _redirect(self, location: str, set_cookie: str = None):
        try:
            self.send_response(302)
            self.send_header("Location", location)
            if set_cookie:
                self.send_header("Set-Cookie", set_cookie)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path.startswith("/static/styles.css"):
            data = CSS_TEXT.encode("utf-8")
            try:
                self.send_response(200)
                self.send_header("Content-Type", "text/css; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(data)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                pass
            return

        if path == "/favicon.ico":
            self.send_response(204)
            self.send_header("Connection", "close")
            self.end_headers()
            return

        if path == "/logout":
            tok = self._get_session_token()
            if tok:
                ACTIVE_SESSIONS.pop(tok, None)
            clear_cookie = f"{SESSION_COOKIE_NAME}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
            self._redirect("/login?limpiar=1", set_cookie=clear_cookie)
            return

        if path in ("/", "/login"):
            clear_cookie = None
            if qs.get("limpiar", [""])[0]:
                tok = self._get_session_token()
                if tok:
                    ACTIVE_SESSIONS.pop(tok, None)
                clear_cookie = f"{SESSION_COOKIE_NAME}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
                u = None
            else:
                u = self._get_authenticated_user()
            self._send_html(render_login(qs, usuario_activo=u), set_cookie=clear_cookie)
            return

        usuario_activo = self._get_authenticated_user()
        if not usuario_activo:
            self._redirect("/login?requiere_sesion=1")
            return
        user_id = int(usuario_activo["id_usuario"])

        if path in ("/registrar-apartado", "/conexion-bd"):
            modelo_q = unquote(qs.get("modelo", [""])[0])
            talla_q = unquote(qs.get("talla", [""])[0])
            bienvenida = qs.get("bienvenida", [""])[0] == "1"
            self._send_html(
                render_registrar_apartado(
                    user_id,
                    modelo_q=modelo_q,
                    talla_q=talla_q,
                    bienvenida=bienvenida,
                )
            )
            return

        if path == "/liquidar":
            q = unquote(qs.get("q", ["Ana Sofía López"])[0]) if "q" in qs else "Ana Sofía López"
            folio = int(qs["folio"][0]) if "folio" in qs and qs["folio"][0].isdigit() else None
            self._send_html(render_liquidar(user_id, q=q, folio_sel=folio))
            return

        if path == "/vencimientos":
            folio = int(qs["folio"][0]) if "folio" in qs and qs["folio"][0].isdigit() else None
            self._send_html(render_vencimientos(user_id, folio_sel=folio))
            return

        self._redirect("/login")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8", errors="ignore")
        form = {k: v[0] for k, v in parse_qs(raw_body, keep_blank_values=True).items()}
        if path == "/login":
            id_in = form.get("id_usuario", "").strip()
            nombre_in = form.get("nombre", "").strip()
            rol_in = form.get("rol", "Vendedor").strip()

            db = get_db_connection()
            try:
                row = db.query_one(
                    "SELECT id_usuario, nombre, rol FROM USUARIO WHERE id_usuario = ?;",
                    (int(id_in) if id_in.isdigit() else -1,),
                )
            finally:
                db.close()

            nombre_norm = " ".join(nombre_in.split()).lower()
            nombre_bd_norm = " ".join(row["nombre"].split()).lower() if row else ""
            if not row or row["rol"].lower() != rol_in.lower() or not nombre_norm or nombre_norm != nombre_bd_norm:
                err = "Las credenciales ingresadas no son válidas. Verifique ID, nombre completo exacto y rol e intente nuevamente."
                self._send_html(
                    render_login(
                        {},
                        msg_exito=False,
                        msg_error=err,
                        usuario_activo={"id_usuario": id_in, "nombre": nombre_in, "rol": rol_in},
                    )
                )
                return

            token = secrets.token_urlsafe(32)
            ACTIVE_SESSIONS[token] = int(row["id_usuario"])
            cookie_val = f"{SESSION_COOKIE_NAME}={token}; HttpOnly; SameSite=Lax; Path=/"
            self._redirect("/registrar-apartado?bienvenida=1", set_cookie=cookie_val)
            return

        usuario_activo = self._get_authenticated_user()
        if not usuario_activo:
            self._redirect("/login?requiere_sesion=1")
            return
        user_id = int(usuario_activo["id_usuario"])

        if path in ("/registrar-apartado", "/conexion-bd/registrar-apartado"):
            id_prenda = int(form.get("id_prenda", 10))
            cliente_nombre = form.get("cliente_nombre", "Ana Sofía López Hernández").strip()
            cliente_telefono = form.get("cliente_telefono", "777 123 4567").strip()
            cliente_correo = form.get("cliente_correo", "").strip() or None
            accion = form.get("accion", "apartado")
            try:
                monto_anticipo = float(form.get("monto_anticipo", "0"))
            except ValueError:
                monto_anticipo = 0.0

            db = get_db_connection()
            try:
                prenda = db.query_one(
                    "SELECT id_prenda, modelo, talla, precio, existencia, fecha_estimada FROM PRENDA WHERE id_prenda = ?;",
                    (id_prenda,),
                )
                if not cliente_nombre or not cliente_telefono:
                    err = {
                        "titulo": "Datos incompletos",
                        "detalle": "Capture el nombre completo y el teléfono del cliente antes de registrar el apartado.",
                    }
                    self._send_html(
                        render_registrar_apartado(
                            user_id,
                            modelo_q=prenda["modelo"],
                            talla_q=prenda["talla"],
                            msg_error=err,
                            form_data=form,
                        )
                    )
                    return

                precio_actual = float(prenda["precio"])
                minimo_50 = float(calcular_anticipo_minimo(precio_actual))
                if Decimal(str(monto_anticipo)) > Decimal(str(precio_actual)):
                    err = {
                        "titulo": "Anticipo excede el precio pactado",
                        "detalle": f"El anticipo ingresado (${monto_anticipo:.2f}) no puede superar el precio de la prenda (${precio_actual:.2f}). Ajuste el monto e intente nuevamente.",
                    }
                    self._send_html(
                        render_registrar_apartado(
                            user_id,
                            modelo_q=prenda["modelo"],
                            talla_q=prenda["talla"],
                            msg_error=err,
                            form_data=form,
                        )
                    )
                    return

                if Decimal(str(monto_anticipo)) < Decimal(str(minimo_50)):
                    err = {
                        "titulo": "Anticipo insuficiente",
                        "detalle": f"El anticipo debe cubrir al menos el 50% del precio de la prenda (${minimo_50:.2f}). Verifique el monto e intente nuevamente.",
                    }
                    self._send_html(
                        render_registrar_apartado(
                            user_id,
                            modelo_q=prenda["modelo"],
                            talla_q=prenda["talla"],
                            msg_error=err,
                            form_data=form,
                        )
                    )
                    return

                cli = db.query_one(
                    "SELECT id_cliente FROM CLIENTE WHERE LOWER(nombre) = LOWER(?);",
                    (cliente_nombre,),
                )
                if cli:
                    id_cliente = int(cli["id_cliente"])
                else:
                    id_cliente = int(db.query_one("SELECT COALESCE(MAX(id_cliente), 0) + 1 AS next_c FROM CLIENTE;")["next_c"])
                    db.execute(
                        "INSERT INTO CLIENTE (id_cliente, nombre, telefono, correo) VALUES (?, ?, ?, ?);",
                        (id_cliente, cliente_nombre, cliente_telefono, cliente_correo),
                    )

                nuevo_folio = int(db.query_one("SELECT COALESCE(MAX(id_apartado), 100) + 1 AS next_id FROM APARTADO;")["next_id"])
                nuevo_pago_id = int(db.query_one("SELECT COALESCE(MAX(id_pago), 500) + 1 AS next_p FROM PAGO;")["next_p"])

                hoy = date.today()
                limite = hoy + timedelta(days=30)

                if int(prenda["existencia"]) > 0 and accion != "especial":
                    tipo_op = "Apartado"
                    estado_op = "Disponible"
                    db.execute(
                        "UPDATE PRENDA SET existencia = existencia - 1, apartadas = apartadas + 1 WHERE id_prenda = ?;",
                        (id_prenda,),
                    )
                else:
                    tipo_op = "Pedido especial"
                    estado_op = "En espera"
                    db.execute("UPDATE PRENDA SET apartadas = apartadas + 1 WHERE id_prenda = ?;", (id_prenda,))

                db.execute(
                    """
                    INSERT INTO APARTADO (
                        id_apartado, tipo, fecha_registro, fecha_limite,
                        precio_aplicado, estado, id_cliente, id_prenda, id_usuario
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        nuevo_folio,
                        tipo_op,
                        hoy.isoformat(),
                        limite.isoformat(),
                        precio_actual,
                        estado_op,
                        id_cliente,
                        id_prenda,
                        user_id,
                    ),
                )
                db.execute(
                    "INSERT INTO PAGO (id_pago, monto, fecha, tipo, id_apartado) VALUES (?, ?, ?, 'Anticipo', ?);",
                    (nuevo_pago_id, monto_anticipo, hoy.isoformat(), nuevo_folio),
                )
                db.commit()

                saldo_rest = max(0.0, precio_actual - monto_anticipo)
                exito = {
                    "titulo": f"{tipo_op} registrado correctamente",
                    "folio": nuevo_folio,
                    "prenda": f"{prenda['modelo']} (Talla {prenda['talla']})",
                    "estado": estado_op,
                    "fecha_limite": limite.strftime("%d/%m/%Y"),
                    "saldo": saldo_rest,
                }
                self._send_html(
                    render_registrar_apartado(
                        user_id,
                        modelo_q=prenda["modelo"],
                        talla_q=prenda["talla"],
                        msg_exito=exito,
                        form_data=form,
                    )
                )
                return
            finally:
                db.close()

        if path == "/liquidar":
            id_apartado = int(form.get("id_apartado", 104))
            q = form.get("q", "")
            try:
                pago_recibido = float(form.get("pago_recibido", "0"))
            except ValueError:
                pago_recibido = 0.0

            db = get_db_connection()
            try:
                ap = db.query_one(
                    """
                    SELECT a.id_apartado, a.precio_aplicado, a.estado, a.id_prenda,
                           COALESCE(SUM(p.monto), 0.00) AS abonado
                    FROM APARTADO a
                    LEFT JOIN PAGO p ON a.id_apartado = p.id_apartado
                    WHERE a.id_apartado = ?
                    GROUP BY a.id_apartado, a.precio_aplicado, a.estado, a.id_prenda;
                    """,
                    (id_apartado,),
                )
                if not ap:
                    err = {
                        "titulo": "Apartado no encontrado",
                        "detalle": f"No existe el folio #{id_apartado}.",
                    }
                    self._send_html(render_liquidar(user_id, q=q, msg_error=err))
                    return

                if ap["estado"] in ("Cancelado", "Entregado"):
                    err = {
                        "titulo": f"Apartado {ap['estado'].lower()}",
                        "detalle": f"El folio #{id_apartado} ya se encuentra en estado {ap['estado']} y no admite nuevos pagos.",
                    }
                    self._send_html(render_liquidar(user_id, q=q, folio_sel=id_apartado, msg_error=err))
                    return

                if ap["estado"] == "Vencido":
                    err = {
                        "titulo": "Apartado vencido",
                        "detalle": "El apartado superó los 30 días de resguardo. Solicite autorización al Gerente en el módulo de Gerencia.",
                    }
                    self._send_html(render_liquidar(user_id, q=q, folio_sel=id_apartado, msg_error=err))
                    return

                if ap["estado"] == "En espera":
                    err = {
                        "titulo": "Pedido en espera",
                        "detalle": "La prenda aún no llega al almacén; no puede entregarse hasta que el Gerente registre su entrada.",
                    }
                    self._send_html(render_liquidar(user_id, q=q, folio_sel=id_apartado, msg_error=err))
                    return

                saldo = float(Decimal(str(ap["precio_aplicado"])) - Decimal(str(ap["abonado"])))
                if Decimal(str(pago_recibido)) < Decimal(str(saldo)):
                    faltante = float(Decimal(str(saldo)) - Decimal(str(pago_recibido)))
                    err = {
                        "titulo": "Pago incompleto",
                        "detalle": f"El monto recibido (${pago_recibido:.2f}) no cubre el saldo pendiente (${saldo:.2f}). Faltan ${faltante:.2f}.",
                    }
                    self._send_html(render_liquidar(user_id, q=q, folio_sel=id_apartado, msg_error=err))
                    return

                nuevo_pago_id = int(db.query_one("SELECT COALESCE(MAX(id_pago), 500) + 1 AS next_p FROM PAGO;")["next_p"])
                hoy = date.today().isoformat()
                if saldo > 0:
                    db.execute(
                        "INSERT INTO PAGO (id_pago, monto, fecha, tipo, id_apartado) VALUES (?, ?, ?, 'Liquidacion', ?);",
                        (nuevo_pago_id, saldo, hoy, id_apartado),
                    )
                db.execute("UPDATE APARTADO SET estado = 'Entregado' WHERE id_apartado = ?;", (id_apartado,))
                db.execute(
                    "UPDATE PRENDA SET apartadas = CASE WHEN apartadas > 0 THEN apartadas - 1 ELSE 0 END WHERE id_prenda = ?;",
                    (ap["id_prenda"],),
                )
                db.commit()
                msg_ok = f"Folio #{id_apartado} pagado en su totalidad (${float(ap['precio_aplicado']):.2f}). Estado: Entregado."
                self._send_html(render_liquidar(user_id, q=q, folio_sel=id_apartado, msg_exito=msg_ok))
                return
            finally:
                db.close()

        if path == "/vencimientos":
            usuario_activo = obtener_usuario_sesion(user_id)
            if usuario_activo["rol"] != "Gerente":
                err = {
                    "titulo": "Operación no autorizada",
                    "detalle": "Solo el usuario con rol de Gerente puede registrar mercancía o cancelar apartados vencidos.",
                }
                self._send_html(render_vencimientos(user_id, msg_error=err))
                return

            accion = form.get("accion", "cancelar")

            if accion == "registrar_mercancia":
                modelo_in = form.get("modelo_nuevo", "").strip()
                talla_in = form.get("talla_nueva", "M").strip().upper()
                try:
                    precio_in = float(form.get("precio_nuevo", "0"))
                except ValueError:
                    precio_in = 0.0
                try:
                    cantidad_in = int(form.get("cantidad_llegada", "0"))
                except ValueError:
                    cantidad_in = 0

                if not modelo_in or talla_in not in ("CH", "M", "G", "XG") or precio_in <= 0 or cantidad_in <= 0:
                    err = {
                        "titulo": "Datos de mercancía inválidos",
                        "detalle": "Verifique que el modelo no esté vacío, el precio sea mayor a $0.00 y la cantidad recibida sea de al menos 1 unidad.",
                    }
                    self._send_html(
                        render_vencimientos(
                            user_id,
                            msg_error=err,
                            form_mercancia={
                                "modelo": modelo_in,
                                "talla": talla_in,
                                "precio": str(precio_in or "420.00"),
                                "cantidad": str(cantidad_in or "1"),
                            },
                        )
                    )
                    return

                db = get_db_connection()
                try:
                    existente = db.query_one(
                        "SELECT id_prenda, modelo, talla, existencia FROM PRENDA WHERE LOWER(modelo) = LOWER(?) AND talla = ?;",
                        (modelo_in, talla_in),
                    )
                    nuevo_id_entrada = int(
                        db.query_one("SELECT COALESCE(MAX(id_entrada), 300) + 1 AS next_e FROM ENTRADA_MERCANCIA;")["next_e"]
                    )
                    hoy_str = date.today().isoformat()

                    if existente:
                        id_prenda_dest = int(existente["id_prenda"])
                        nuevo_stock = int(existente["existencia"]) + cantidad_in
                        db.execute(
                            "UPDATE PRENDA SET existencia = ?, precio = ?, fecha_estimada = NULL WHERE id_prenda = ?;",
                            (nuevo_stock, precio_in, id_prenda_dest),
                        )
                        db.execute(
                            "INSERT INTO ENTRADA_MERCANCIA (id_entrada, cantidad, fecha, id_prenda, id_usuario) VALUES (?, ?, ?, ?, ?);",
                            (nuevo_id_entrada, cantidad_in, hoy_str, id_prenda_dest, user_id),
                        )
                        en_espera = db.query_all(
                            "SELECT id_apartado FROM APARTADO WHERE id_prenda = ? AND estado = 'En espera';",
                            (id_prenda_dest,),
                        )
                        for esp in en_espera:
                            db.execute("UPDATE APARTADO SET estado = 'Disponible' WHERE id_apartado = ?;", (esp["id_apartado"],))
                            next_notif = int(
                                db.query_one("SELECT COALESCE(MAX(id_notificacion), 700) + 1 AS next_n FROM NOTIFICACION;")["next_n"]
                            )
                            db.execute(
                                "INSERT INTO NOTIFICACION (id_notificacion, fecha_envio, medio, estado, id_apartado) VALUES (?, ?, 'WhatsApp', 'Enviada', ?);",
                                (next_notif, hoy_str, esp["id_apartado"]),
                            )
                        db.commit()
                        exito = {
                            "titulo": "Entrada de mercancía registrada y existencias actualizadas",
                            "detalle": f"Se sumaron +{cantidad_in} unidades a '{existente['modelo']} (Talla {talla_in})'. Existencia disponible actual: {nuevo_stock} unidades (folio de entrada #{nuevo_id_entrada}).",
                        }
                    else:
                        id_prenda_dest = int(
                            db.query_one("SELECT COALESCE(MAX(id_prenda), 10) + 1 AS next_pr FROM PRENDA;")["next_pr"]
                        )
                        db.execute(
                            """
                            INSERT INTO PRENDA (id_prenda, modelo, talla, precio, existencia, apartadas, fecha_estimada)
                            VALUES (?, ?, ?, ?, ?, 0, NULL);
                            """,
                            (id_prenda_dest, modelo_in, talla_in, precio_in, cantidad_in),
                        )
                        db.execute(
                            "INSERT INTO ENTRADA_MERCANCIA (id_entrada, cantidad, fecha, id_prenda, id_usuario) VALUES (?, ?, ?, ?, ?);",
                            (nuevo_id_entrada, cantidad_in, hoy_str, id_prenda_dest, user_id),
                        )
                        db.commit()
                        exito = {
                            "titulo": "Producto nuevo agregado al catálogo y existencias actualizadas",
                            "detalle": f"Se agregó el producto '{modelo_in} (Talla {talla_in})' con precio ${precio_in:.2f} y {cantidad_in} unidades disponibles (folio de entrada #{nuevo_id_entrada}).",
                        }

                    self._send_html(
                        render_vencimientos(
                            user_id,
                            msg_exito=exito,
                            form_mercancia={
                                "modelo": modelo_in,
                                "talla": talla_in,
                                "precio": f"{precio_in:.2f}",
                                "cantidad": str(cantidad_in),
                            },
                        )
                    )
                    return
                finally:
                    db.close()

            id_apartado = int(form.get("id_apartado", 87))
            if accion == "conservar":
                info = {
                    "titulo": "Apartado conservado",
                    "detalle": f"El apartado #{id_apartado:03d} se mantiene vigente sin cambios en el inventario.",
                }
                self._send_html(render_vencimientos(user_id, folio_sel=id_apartado, msg_info=info))
                return

            db = get_db_connection()
            try:
                ap = db.query_one(
                    """
                    SELECT a.id_apartado, a.id_prenda, a.estado, a.fecha_limite, p.modelo, p.talla
                    FROM APARTADO a
                    INNER JOIN PRENDA p ON a.id_prenda = p.id_prenda
                    WHERE a.id_apartado = ?;
                    """,
                    (id_apartado,),
                )
                if not ap:
                    err = {
                        "titulo": "Apartado no encontrado",
                        "detalle": f"No existe el apartado #{id_apartado:03d}. No se realizó ningún cambio en el inventario.",
                    }
                    self._send_html(render_vencimientos(user_id, msg_error=err))
                    return

                if ap["estado"] in ("Cancelado", "Entregado"):
                    err = {
                        "titulo": "Cancelación no permitida",
                        "detalle": f"El apartado #{id_apartado:03d} ya se encuentra en estado {ap['estado']}. No puede cancelarse nuevamente ni duplicar el reintegro de inventario.",
                    }
                    self._send_html(render_vencimientos(user_id, msg_error=err))
                    return

                hoy_cancel = date.today()
                try:
                    f_lim_cancel = date.fromisoformat(str(ap["fecha_limite"]))
                    esta_vencido = (ap["estado"] == "Vencido") or (
                        ap["estado"] == "Disponible" and f_lim_cancel < hoy_cancel
                    )
                except Exception:
                    esta_vencido = ap["estado"] == "Vencido"

                if not esta_vencido:
                    err = {
                        "titulo": "Cancelación no permitida",
                        "detalle": f"El apartado #{id_apartado:03d} (estado: {ap['estado']}, fecha límite: {ap['fecha_limite']}) no está vencido. Solo pueden cancelarse apartados con más de 30 días vencidos.",
                    }
                    self._send_html(render_vencimientos(user_id, msg_error=err))
                    return

                db.execute("UPDATE APARTADO SET estado = 'Cancelado' WHERE id_apartado = ?;", (id_apartado,))
                db.execute(
                    """
                    UPDATE PRENDA
                    SET apartadas = CASE WHEN apartadas > 0 THEN apartadas - 1 ELSE 0 END,
                        existencia = existencia + 1
                    WHERE id_prenda = ?;
                    """,
                    (ap["id_prenda"],),
                )
                db.commit()
                exito = {
                    "titulo": "Apartado cancelado y prenda liberada",
                    "detalle": f"El apartado #{id_apartado:03d} cambió a estado Cancelado. Se reingresó 1 {ap['modelo']} (Talla {ap['talla']}) a la existencia disponible.",
                }
                self._send_html(render_vencimientos(user_id, msg_exito=exito))
                return
            finally:
                db.close()

        self._send_html(render_login({}))


if __name__ == "__main__":
    print(f"INFO:     Iniciando {APP_NAME} ({APP_VERSION}) - 4 Pantallas y Alta de Mercancía para Gerencia")
    print(f"INFO:     Abra en su navegador: http://{APP_HOST}:{APP_PORT}/login")
    server = ThreadingHTTPServer((APP_HOST, APP_PORT), UniformaHTTPHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nINFO:     Servidor detenido.")
