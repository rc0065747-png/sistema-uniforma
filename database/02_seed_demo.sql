-- ============================================================================
-- SISTEMA UNIFORMA (EQUIPO 16) - DATOS SEMILLA DE DEMOSTRACIÓN (7 TABLAS)
-- ============================================================================

DELETE FROM NOTIFICACION;
DELETE FROM PAGO;
DELETE FROM APARTADO;
DELETE FROM ENTRADA_MERCANCIA;
DELETE FROM PRENDA;
DELETE FROM CLIENTE;
DELETE FROM USUARIO;

INSERT INTO USUARIO (id_usuario, nombre, rol) VALUES
(101, 'Carlos Méndez', 'Vendedor'),
(123, 'richi', 'Gerente'),
(201, 'Laura Torres', 'Gerente');

INSERT INTO CLIENTE (id_cliente, nombre, telefono, correo) VALUES
(1, 'Ana Sofía López Hernández', '777 123 4567', 'ana.lopez@correo.mx'),
(2, 'Roberto Gómez Díaz', '777 987 6543', 'roberto.gomez@correo.mx'),
(3, 'María Fernanda Ruiz Ortega', '777 456 7890', 'mfernanda.ruiz@correo.mx');

INSERT INTO PRENDA (id_prenda, modelo, talla, precio, existencia, apartadas, fecha_estimada) VALUES
(10, 'Chamarra Secundaria', 'M', 600.00, 8, 1, NULL),
(11, 'Suéter escolar azul marino', 'M', 500.00, 3, 0, NULL),
(12, 'Suéter Escolar', 'G', 560.00, 2, 1, NULL),
(13, 'Pants Deportivo', 'M', 500.00, 0, 1, '2026-11-15'),
(14, 'Falda Plisada', 'CH', 480.00, 4, 1, NULL);

INSERT INTO ENTRADA_MERCANCIA (id_entrada, cantidad, fecha, id_prenda, id_usuario) VALUES
(301, 10, '2026-10-10', 10, 201),
(302, 5, '2026-10-12', 11, 201);

INSERT INTO APARTADO (id_apartado, tipo, fecha_registro, fecha_limite, precio_aplicado, estado, id_cliente, id_prenda, id_usuario) VALUES
(87, 'Apartado', '2026-09-15', '2026-10-15', 560.00, 'Vencido', 2, 12, 101),
(91, 'Apartado', '2026-09-18', '2026-10-18', 480.00, 'Vencido', 3, 14, 101),
(104, 'Apartado', '2026-10-22', '2026-11-21', 600.00, 'Disponible', 1, 10, 101),
(109, 'Pedido especial', '2026-10-20', '2026-11-19', 500.00, 'En espera', 1, 13, 101);

INSERT INTO PAGO (id_pago, monto, fecha, tipo, id_apartado) VALUES
(501, 350.00, '2026-10-22', 'Anticipo', 104),
(502, 250.00, '2026-10-20', 'Anticipo', 109),
(503, 280.00, '2026-09-15', 'Anticipo', 87),
(504, 240.00, '2026-09-18', 'Anticipo', 91);

INSERT INTO NOTIFICACION (id_notificacion, fecha_envio, medio, estado, id_apartado) VALUES
(701, '2026-10-22', 'WhatsApp', 'Enviada', 104),
(702, '2026-10-16', 'Telefono', 'Pendiente', 87),
(703, '2026-10-19', 'Correo', 'Enviada', 91);
