-- ============================================================================
-- SISTEMA UNIFORMA (EQUIPO 16) - ESQUEMA FÍSICO EN 3FN PARA POSTGRESQL
-- Aprobado en U2-E2: 7 tablas normalizadas con PK, FK y restricciones CHECK
-- ============================================================================

DROP TABLE IF EXISTS NOTIFICACION CASCADE;
DROP TABLE IF EXISTS PAGO CASCADE;
DROP TABLE IF EXISTS APARTADO CASCADE;
DROP TABLE IF EXISTS ENTRADA_MERCANCIA CASCADE;
DROP TABLE IF EXISTS PRENDA CASCADE;
DROP TABLE IF EXISTS CLIENTE CASCADE;
DROP TABLE IF EXISTS USUARIO CASCADE;

CREATE TABLE USUARIO (
    id_usuario INTEGER PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    rol VARCHAR(20) NOT NULL CHECK (rol IN ('Vendedor', 'Gerente'))
);

CREATE TABLE CLIENTE (
    id_cliente INTEGER PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    correo VARCHAR(120)
);

CREATE TABLE PRENDA (
    id_prenda INTEGER PRIMARY KEY,
    modelo VARCHAR(120) NOT NULL,
    talla VARCHAR(10) NOT NULL CHECK (talla IN ('CH', 'M', 'G', 'XG')),
    precio NUMERIC(10, 2) NOT NULL CHECK (precio > 0),
    existencia INTEGER NOT NULL DEFAULT 0 CHECK (existencia >= 0),
    apartadas INTEGER NOT NULL DEFAULT 0 CHECK (apartadas >= 0),
    fecha_estimada DATE
);

CREATE TABLE ENTRADA_MERCANCIA (
    id_entrada INTEGER PRIMARY KEY,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    fecha DATE NOT NULL,
    id_prenda INTEGER NOT NULL REFERENCES PRENDA(id_prenda) ON UPDATE CASCADE ON DELETE RESTRICT,
    id_usuario INTEGER NOT NULL REFERENCES USUARIO(id_usuario) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE APARTADO (
    id_apartado INTEGER PRIMARY KEY,
    tipo VARCHAR(25) NOT NULL CHECK (tipo IN ('Apartado', 'Pedido especial')),
    fecha_registro DATE NOT NULL,
    fecha_limite DATE NOT NULL,
    precio_aplicado NUMERIC(10, 2) NOT NULL CHECK (precio_aplicado > 0),
    estado VARCHAR(25) NOT NULL CHECK (estado IN ('Disponible', 'En espera', 'Entregado', 'Vencido', 'Cancelado')),
    id_cliente INTEGER NOT NULL REFERENCES CLIENTE(id_cliente) ON UPDATE CASCADE ON DELETE RESTRICT,
    id_prenda INTEGER NOT NULL REFERENCES PRENDA(id_prenda) ON UPDATE CASCADE ON DELETE RESTRICT,
    id_usuario INTEGER NOT NULL REFERENCES USUARIO(id_usuario) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE PAGO (
    id_pago INTEGER PRIMARY KEY,
    monto NUMERIC(10, 2) NOT NULL CHECK (monto > 0),
    fecha DATE NOT NULL,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('Anticipo', 'Abono', 'Liquidacion')),
    id_apartado INTEGER NOT NULL REFERENCES APARTADO(id_apartado) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE NOTIFICACION (
    id_notificacion INTEGER PRIMARY KEY,
    fecha_envio DATE NOT NULL,
    medio VARCHAR(30) NOT NULL CHECK (medio IN ('Telefono', 'WhatsApp', 'Correo')),
    estado VARCHAR(25) NOT NULL CHECK (estado IN ('Pendiente', 'Enviada', 'Confirmada')),
    id_apartado INTEGER NOT NULL REFERENCES APARTADO(id_apartado) ON UPDATE CASCADE ON DELETE RESTRICT
);
