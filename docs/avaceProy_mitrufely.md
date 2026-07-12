# Avance de Proyecto Final: Mitrufely

**Curso:** Análisis y Diseño de Sistemas de Información
**Tema:** Análisis y Diseño de un Sistema de Información Administrativo (SIAM) para la Gestión de Ventas e Inventarios en la empresa Mitrufely.
**Alumnos:** Albert Mijael Garayar Munive, Nallely Patricia Nuñez Campos

## 1. Introducción y Justificación

Mitrufely es una empresa formal dedicada a la producción y comercialización de repostería y confitería en Ica. Actualmente presenta limitaciones en su gestión administrativa (cuellos de botella operativos en el POS, inconsistencias en inventario y lentitud en el registro manual).

Se propone el **Sistema de Información Administrativo Mitrufely (SIAM)**, una aplicación de escritorio (Back-Office) integrada a una base de datos centralizada en la nube mediante PostgreSQL (NeonDB). Integrará un módulo POS local, gestión de inventarios en tiempo real, un motor de fidelización por puntos, y validación automatizada de DNI/RUC vía la API "Consulta Perú".

## 2. Objetivos

**Objetivo General:** Analizar y diseñar un SIAM de escritorio para automatizar el control de inventarios y gestión de ventas mediante una arquitectura desacoplada y almacenamiento en la nube.

**Objetivos Específicos:**

- Modelar procesos actuales (AS-IS).
- Diseñar arquitectura de persistencia (PostgreSQL/NeonDB).
- Desarrollar interfaz de usuario de escritorio (Python + Flet).
- Implementar capa de servicios Backend API (FastAPI).

## 3. Requerimientos Funcionales (RF)

| ID       | Requisito                                                            | Caso de Uso asociado | Actores                   |
| :------- | :------------------------------------------------------------------- | :------------------- | :------------------------ |
| **RF01** | Gestión completa (CRUD) del catálogo de productos y categorías.      | CUS03, CUS04         | Almacén/Producción, Admin |
| **RF02** | Registrar ingreso de nuevos lotes controlando fechas de vencimiento. | CUS04                | Almacén/Producción        |
| **RF03** | Descontar automáticamente el stock del inventario tras cada venta.   | CUS02, CUS04         | Cajero/Vendedor           |
| **RF04** | Registro justificado de mermas o productos defectuosos.              | CUS04                | Almacén/Producción        |
| **RF05** | Mantener un kardex digital con historial de movimientos.             | CUS04                | Almacén/Producción, Admin |
| **RF06** | Generar alertas visuales al alcanzar stock mínimo.                   | CUS07                | Admin, Almacén/Producción |
| **RF07** | Módulo POS ágil para registro veloz en mostrador.                    | CUS02                | Cajero/Vendedor           |
| **RF08** | Consultar API "Consulta Perú" para autocompletar DNI/RUC.            | CUS02                | Cajero/Vendedor           |
| **RF09** | Validar: Facturas (RUC) no acumulan puntos, Boletas (DNI) sí.        | CUS06                | Cajero/Vendedor           |
| **RF10** | Gestionar múltiples métodos de pago (Efectivo, Yape, Plin, Transf).  | CUS02                | Cajero/Vendedor           |
| **RF11** | Generar ticket digital e imprimible con detalle y datos fiscales.    | CUS06                | Cajero/Vendedor           |
| **RF12** | Consultar historial de ventas y procesar anulaciones justificadas.   | CUS02                | Admin, Cajero/Vendedor    |
| **RF13** | Registrar automáticamente a cliente natural (DNI) nuevo.             | CUS02                | Cajero/Vendedor           |
| **RF14** | Calcular y asignar puntos al cliente natural por compras con boleta. | CUS02                | Cajero/Vendedor           |
| **RF15** | Permitir aplicar promociones o canjear cupones descontando puntos.   | CUS02                | Cajero/Vendedor           |
| **RF16** | Configurar parámetros de recompensas (tasas, límites, expiración).   | CUS07                | Admin                     |
| **RF17** | Exigir apertura/cierre de caja por turno vinculado al usuario.       | CUS05                | Cajero/Vendedor           |
| **RF18** | Registro de movimientos de caja (ingresos/egresos manuales).         | CUS05                | Cajero/Vendedor           |
| **RF19** | Generar reportes automáticos de cuadre de caja al finalizar turno.   | CUS05, CUS07         | Admin, Cajero/Vendedor    |

## 4. Requerimientos No Funcionales (RNF)

| ID        | Requisito                                                                          |
| :-------- | :--------------------------------------------------------------------------------- |
| **RNF01** | Arquitectura cliente-servidor desacoplada utilizando API REST en FastAPI.          |
| **RNF02** | Interfaz de usuario moderna, reactiva y optimizada (Flet Desktop).                 |
| **RNF03** | Tiempo de respuesta menor a 2 segundos para transacciones y validaciones.          |
| **RNF04** | Persistencia en base de datos PostgreSQL alojada en la nube (NeonDB).              |
| **RNF05** | Compatibilidad nativa en sistemas operativos Windows 10/11 de 64 bits.             |
| **RNF06** | Autenticación mediante credenciales encriptadas y Control de Acceso por Roles.     |
| **RNF07** | Registro de auditoría (audit trail) en backend para acciones críticas.             |
| **RNF08** | Modelo preparado para futura integración con Facturación Electrónica SUNAT.        |
| **RNF09** | Cliente HTTP eficiente para consumo de API "Consulta Perú" con manejo de timeouts. |

## 5. Casos de Uso del Sistema (CUS)

- **CUS01. Autenticar Usuario:** Validación de credenciales y asignación de permisos por rol.
- **CUS02. Registrar Venta en POS:** Estructurar carrito, consultar stock, validar DNI/RUC y procesar pago. (Incluye CUS06, Extendido por CUS08).
- **CUS03. Gestionar Catálogo de Productos:** Operaciones CRUD sobre productos y categorías.
- **CUS04. Controlar Stock y Kardex:** Registro de ingresos, lotes, mermas e historial transaccional.
- **CUS05. Gestionar Apertura y Cierre de Caja:** Control de saldos iniciales, flujos diarios y saldos finales.
- **CUS06. Generar Comprobante de Pago:** Emisión de ticket digitalizado (Boleta/Factura).
- **CUS07. Generar Reportes Administrativos:** Estadísticas de ventas, rendimientos de caja y stock crítico.
- **CUS08. Aplicar Promoción y Canje de Puntos:** Descuento mediante redención de CriptoTrufas.
