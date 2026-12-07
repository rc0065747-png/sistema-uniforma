# Matriz de Trazabilidad de Requisitos Funcionales (RF-01 a RF-15) — Sistema Uniforma (Equipo 21)

| ID RF | Requisito Funcional (Unidad 2) | Caso de Uso | Estado en U3-E2 | Pantalla / Módulo Implementado |
| :--- | :--- | :--- | :--- | :--- |
| **RF-01** | Consultar disponibilidad de prendas por modelo y talla mostrando precio y existencia actual. | CU-01 | Completo | `GET /registrar-apartado` (Paso 1. Prenda solicitada y tarjeta Disponibilidad) |
| **RF-02** | Registrar datos del cliente (nombre completo, teléfono y correo electrónico opcional) al apartar. | CU-02, CU-04 | Completo | `POST /registrar-apartado` (Paso 2. Datos del cliente -> tabla `CLIENTE`) |
| **RF-03** | Validar que el monto de anticipo cubra como mínimo el 50 % del precio de la prenda antes de guardar. | CU-03 | Completo | `POST /registrar-apartado` (`calcular_anticipo_minimo` en `app/database.py`) |
| **RF-04** | Registrar apartado de prenda con stock disponible conservando el precio pactado (`precio_aplicado`). | CU-02 | Completo | `POST /registrar-apartado` (`INSERT` en `APARTADO` y `PAGO`) |
| **RF-05** | Descontar automáticamente 1 unidad de `existencia` e incrementar `apartadas` al registrar un apartado. | CU-02 | Completo | `POST /registrar-apartado` (`UPDATE PRENDA`) |
| **RF-06** | Calcular automáticamente la fecha límite de recolección sumando 30 días naturales a la fecha de registro. | CU-02, CU-08 | Completo | `POST /registrar-apartado` (`timedelta(days=30)` en `run_server.py`) |
| **RF-07** | Registrar pedido especial en estado *En espera* cuando la prenda solicitada tenga existencia igual a 0. | CU-04 | Completo | `POST /registrar-apartado` (`accion=especial` -> estado `En espera`) |
| **RF-08** | Registrar llegada de mercancía o alta de producto nuevo incrementando las existencias en el inventario. | CU-05 | Completo | `POST /vencimientos` (`accion=registrar_mercancia`, exclusivo rol Gerente) |
| **RF-09** | Cambiar a *Disponible* los pedidos especiales *En espera* y generar aviso en `NOTIFICACION` al recibir mercancía. | CU-05, CU-10 | Completo | `POST /vencimientos` (`UPDATE APARTADO` + `INSERT INTO NOTIFICACION`) |
| **RF-10** | Buscar apartados registrados filtrando por nombre del cliente o número telefónico. | CU-06 | Completo | `GET /liquidar` (Buscador superior con consulta `JOIN` en `app/database.py`) |
| **RF-11** | Calcular en tiempo real el total abonado y el saldo pendiente restando los pagos al `precio_aplicado`. | CU-06, CU-07 | Completo | `GET/POST /liquidar` (Tarjetas de Precio pactado, Anticipo pagado y Saldo pendiente) |
| **RF-12** | Registrar el pago de liquidación validando que cubra el saldo pendiente y cambiar el estado a *Entregado*. | CU-07 | Completo | `POST /liquidar` (`INSERT INTO PAGO` tipo `Liquidacion` + `UPDATE APARTADO`) |
| **RF-13** | Identificar y listar los apartados vencidos que superan los 30 días naturales de resguardo y sus días de exceso. | CU-08 | Completo | `GET /vencimientos` (Tabla *2. Apartados vencidos* en Panel de Gerencia) |
| **RF-14** | Cancelar apartado vencido cambiando su estado a *Cancelado* y reintegrando la prenda a la `existencia` disponible. | CU-09 | Completo | `POST /vencimientos` (`accion=cancelar` -> `UPDATE APARTADO` y `UPDATE PRENDA`) |
| **RF-15** | Controlar el acceso al sistema mediante inicio de sesión validando credenciales y restringiendo funciones por rol (`Vendedor` y `Gerente`). | Transversal | Completo | `GET/POST /login` y control de rol en `/vencimientos` |
