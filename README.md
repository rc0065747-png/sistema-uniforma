# Sistema Uniforma: Control de Inventario y Seguimiento de Apartados

**Ingeniería de Software · Unidad 4 - Evidencia 3 (U4-E3 · Versión v1.3.0-E3)**
- **Equipo:** 21 (antes 16)
- **Integrante:** Ricardo Uriel Mejía Cortez
- **Grupo:** Ago-Dic 2026

## 1. Descripción del Proyecto
Aplicación web local desarrollada en Python con base de datos relacional en Tercera Forma Normal (`PostgreSQL 16` / `SQLite 3`) para gestionar la operación de mostrador y gerencia de la tienda de uniformes escolares **Uniforma**:
1. **Iniciar sesión (`/login`):** Validación de usuario y rol contra la tabla `USUARIO` con redirección automática a la primera pantalla operativa.
2. **Registrar apartado (`/registrar-apartado`):** Consulta de existencias en tiempo real en `PRENDA`, validación obligatoria del anticipo mínimo del 50 % y registro transaccional en `CLIENTE`, `APARTADO` (conservando `precio_aplicado`) y `PAGO`.
3. **Liquidar y entregar pedido (`/liquidar`):** Búsqueda de apartados por nombre o teléfono del cliente, cálculo de saldo pendiente y registro del pago de liquidación.
4. **Panel de Gerencia: Alta de Producto, Existencias y Vencimientos (`/vencimientos`):** Sección exclusiva para el rol de **Gerente** que permite dar de alta productos nuevos o registrar llegadas de mercancía actualizando existencias en `PRENDA` y `ENTRADA_MERCANCIA`, además de cancelar apartados vencidos (> 30 días) liberando las prendas al inventario.

## 2. Requisitos e Instalación
1. Clonar el repositorio:
   ```bash
   git clone https://github.com/rc0065747-png/sistema-uniforma.git
   cd sistema-uniforma
   ```
2. Copiar `.env.example` a `.env` y configurar las credenciales locales de PostgreSQL (o usar la base local integrada):
   ```bash
   copy .env.example .env
   ```
3. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Inicializar las 7 tablas y datos semilla:
   - **En pgAdmin 4 (PostgreSQL):** Ejecutar `database/01_schema_postgres.sql` y `database/02_seed_demo.sql`.
   - **Por consola:** Ejecutar `python database/init_db.py`.
5. Iniciar el servidor web:
   ```bash
   python run_server.py
   ```
   Abrir en el navegador: `http://127.0.0.1:8000/login`

## 3. Usuarios de Prueba Cargados en la Base de Datos
| ID de usuario | Nombre completo | Rol | Permisos en el sistema |
| :--- | :--- | :--- | :--- |
| `101` | Carlos Méndez | `Vendedor` | Acceso a *Registrar apartado* y *Liquidar y entregar*. |
| `201` | Laura Torres | `Gerente` | Acceso total, incluyendo *Alta de producto nuevo / entrada de mercancía* y *Cancelación de vencimientos* en `/vencimientos`. |

## 4. Correcciones y Mejoras Aplicadas en U4-E3 (`v1.3.0-E3`)
- **DEF-04 (Crítica):** Sesión autenticada en servidor mediante cookie `HttpOnly` (`uniforma_session`), eliminando la confianza en `user_id` por URL o formulario y redirigiendo a `/login` sin sesión activa.
- **DEF-01 (Alta):** Reemplazo de fechas fijas por `date.today()` y cálculo real de `fecha_limite = hoy + 30 días` en apartados, pagos de liquidación y entradas de mercancía.
- **DEF-02 (Alta):** Cálculo dinámico de apartados vencidos y días de exceso en `/vencimientos` comparando `fecha_limite < date.today()`.
- **DEF-03 (Media):** Validación previa al cancelar apartados para rechazar cancelaciones duplicadas o de apartados vigentes/en espera, evitando inflar el inventario.
- **OBS-01 (Parcial):** Validación de nombre completo exacto en `/login` (la contraseña con hash se pospone por alcance de RF-15 y esquema de BD).
- **OBS-02 (Aceptada):** Límite de anticipo al precio pactado de la prenda (`anticipo <= precio`) al registrar apartados.
