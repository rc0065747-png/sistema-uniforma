-- ============================================================================
-- CONSULTAS DE VERIFICACIÓN PARA DEFENSA EN PGADMIN 4 (POSTGRESQL)
-- ============================================================================

-- 1. Catálogo de prendas e inventario actual (incluyendo nuevos productos agregados por el Gerente)
SELECT id_prenda, modelo, talla, precio, existencia, apartadas, fecha_estimada
FROM PRENDA
ORDER BY id_prenda;

-- 2. Historial de entradas de mercancía registradas por el Gerente
SELECT e.id_entrada, e.fecha, p.modelo, p.talla, e.cantidad, u.nombre AS registrado_por, u.rol
FROM ENTRADA_MERCANCIA e
INNER JOIN PRENDA p ON e.id_prenda = p.id_prenda
INNER JOIN USUARIO u ON e.id_usuario = u.id_usuario
ORDER BY e.id_entrada DESC;

-- 3. Apartados con cálculo de total abonado y saldo pendiente (3FN)
SELECT a.id_apartado AS folio,
       c.nombre AS cliente,
       p.modelo AS prenda,
       p.talla,
       a.precio_aplicado,
       COALESCE(SUM(pg.monto), 0.00) AS total_abonado,
       (a.precio_aplicado - COALESCE(SUM(pg.monto), 0.00)) AS saldo_pendiente,
       a.estado,
       a.fecha_limite
FROM APARTADO a
INNER JOIN CLIENTE c ON a.id_cliente = c.id_cliente
INNER JOIN PRENDA p ON a.id_prenda = p.id_prenda
LEFT JOIN PAGO pg ON a.id_apartado = pg.id_apartado
GROUP BY a.id_apartado, c.nombre, p.modelo, p.talla, a.precio_aplicado, a.estado, a.fecha_limite
ORDER BY a.id_apartado;
