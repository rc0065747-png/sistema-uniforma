# Matriz de Trazabilidad y Alcance (Unidad 2 -> Unidad 3)

| Caso de Uso / Módulo | Prioridad | Tablas en 3FN Involucradas | Pantalla / Ruta Implementada |
| :--- | :--- | :--- | :--- |
| Inicio de sesión y validación de rol | Alta | `USUARIO` | `GET/POST /login` |
| CU-01. Consultar disponibilidad | Alta | `PRENDA` | `GET /registrar-apartado` |
| CU-02 y CU-03. Registrar apartado (50%) | Alta | `CLIENTE`, `APARTADO`, `PAGO`, `PRENDA` | `POST /registrar-apartado` |
| CU-04. Registrar pedido especial | Media | `CLIENTE`, `APARTADO`, `PAGO`, `PRENDA` | `POST /registrar-apartado` |
| CU-05 y CU-10. Entrada de mercancía y alta de producto nuevo | Alta | `PRENDA`, `ENTRADA_MERCANCIA`, `APARTADO`, `NOTIFICACION` | `POST /vencimientos` (`accion=registrar_mercancia`, exclusivo Gerente) |
| CU-06 y CU-07. Buscar y liquidar apartado | Alta | `APARTADO`, `CLIENTE`, `PRENDA`, `PAGO` | `GET/POST /liquidar` |
| CU-08 y CU-09. Vencimientos (>30 días) y cancelación | Media | `APARTADO`, `PRENDA` | `GET/POST /vencimientos` (exclusivo Gerente) |
