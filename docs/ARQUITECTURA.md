# Arquitectura del Sistema — BeatPay Virtual

## 1. Visión general

BeatPay Virtual es una plataforma de pago digital construida con **Django** como backend y **MySQL** como base de datos. Incluye:

- Un **panel de administración propio** (vistas Django con templates HTML)
- Una **API REST interna** (`/api/v0/`) para consumo por frontend React
- Una **API de integración** (`/api/v1/`) para comunicación con sistemas externos (ej. Transporte)

---

## 2. Capas del sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                          │
│  (pendiente de implementar)                                  │
└─────────────────────────────────────────────────────────────┘
                              │ HTTP/JSON + JWT
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              API REST (Django REST Framework)               │
│  /api/v0/  →  Panel admin + Frontend React                  │
│  /api/v1/  →  Integración con Transporte                    │
└─────────────────────────────────────────────────────────────┘
                              │ Django ORM
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    BASE DE DATOS (MySQL 8.4.7)              │
│  Tablas: Cliente, Banco, Cuenta, Tarjeta,                   │
│          InstrumentoFinanciero, Movimiento, Transaccion,    │
│          Auditoria                                          │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Componentes principales

### 3.1 Django (Backend)

| Componente | Archivo | Responsabilidad |
|------------|---------|-----------------|
| Configuración | `BeatPay_Virtual/settings.py` | Configuración del proyecto, DRF, JWT, CORS, base de datos |
| URLs | `BeatPay_Virtual/urls.py`, `core/urls.py`, `api/urls.py` | Enrutamiento de peticiones |
| Modelos | `core/models.py` | Definición de entidades y relaciones de BD |
| Vistas web | `core/views.py` | Vistas del panel de administración (templates HTML) |
| Vistas API | `api/views_v0.py`, `api/views_v1.py` | Endpoints REST para React e integración |
| Serializadores | `api/serializers.py` | Conversión modelo ↔ JSON |
| Permisos | `api/permissions.py` | Control de acceso por rol y propiedad |
| Integración | `api/services/integracion.py` | Cliente HTTP para consumir API de Transporte |

### 3.2 Modelos de datos

| Modelo | Campos principales | Relaciones |
|--------|-------------------|------------|
| `Cliente` | user, rut, nombre, apellido, email, telefono, direccion, activo | 1:1 con User, 1:N con Tarjeta |
| `Banco` | nombre, codigo, es_interno, activo | 1:N con Tarjeta, 1:N con InstrumentoFinanciero |
| `Cuenta` | user, presupuesto, solicitud_cupo | 1:1 con User, 1:N con Transaccion |
| `Tarjeta` | cliente, banco, numero, estado, tipo, saldo, fecha_emision, fecha_vencimiento | FK a Cliente y Banco, 1:1 con InstrumentoFinanciero |
| `InstrumentoFinanciero` | uuid, tipo, banco, tarjeta, titular, alias, activo | FK a Banco y Tarjeta, 1:N con Movimiento |
| `Movimiento` | origen, destino, monto, fecha, estado, descripcion | FK a InstrumentoFinanciero (origen y destino) |
| `Transaccion` | cuenta, evento, monto, tipo, estado, folio, saldo_antes, saldo_nuevo, fecha | FK a Cuenta |
| `Auditoria` | usuario, accion, detalle, fecha, endpoint, metodo_http | — |

### 3.3 Autenticación y autorización

- **Usuarios de Django:** `django.contrib.auth.models.User`
- **Autenticación para API:** JWT (Simple JWT) con `access_token` y `refresh_token`
- **Autenticación para web:** Sesiones de Django (`login_required`)
- **Control de acceso:** `@login_required` + `@user_passes_test` para vistas web; `IsAuthenticated` y permisos personalizados para API

---

## 4. Flujo de datos

### 4.1 Transferencia entre cuentas

```
Usuario solicita transferencia
      │
      ▼
POST /api/v0/transferencias/
      │
      ▼
Validar datos (serializer)
      │
      ▼
Validar cuentas existen y están activas
      │
      ▼
Validar origen ≠ destino, monto > 0, saldo suficiente
      │
      ▼
transaction.atomic()
  │
  ├─ Debitar saldo tarjeta origen
  ├─ Acreditar saldo tarjeta destino
  ├─ Crear Movimiento (origen → destino)
  ├─ Crear Transaccion (pago en origen)
  ├─ Crear Transaccion (carga en destino)
  │
  ▼
Respuesta JSON con estado de la transferencia
```

### 4.2 Consulta de saldo (API v1)

```
Sistema externo envía GET /api/v1/cuentas/propia/
      │
      ▼
Validar JWT Bearer Token
      │
      ▼
Obtener cuenta asociada al usuario
      │
      ▼
Obtener saldo de la tarjeta vinculada
      │
      ▼
Respuesta JSON con saldo y estado
```

---

## 5. Decisiones de diseño

- **No usar Django Admin como interfaz entregada:** El administrador es propio (`/panel`)
- **No usar SQL crudo:** Todas las consultas usan el ORM de Django
- **No guardar contraseñas en texto plano:** Django `create_user` las hashea
- **No eliminar físicamente:** Se usa desactivación lógica (`activo=False` / `is_active=False`)
- **Separar APIs:** `/api/v0/` para frontend interno, `/api/v1/` para integración externa
- **Validación en servidor:** Todas las reglas de negocio se validan en el backend, no se confía en el frontend

---

## 6. Diagramas de secuencia (resumen)

### Login y obtención de JWT

```
Cliente ── POST /api/v0/auth/login/ ───► Django
                                     │
                                     ▼
                              Validar credenciales
                                     │
                                     ▼
                              Generar JWT (access + refresh)
                                     │
                                     ◄───┘
                              Devolver tokens JSON
```

### Transferencia entre cuentas

```
Cliente ── POST /api/v0/transferencias/ ───► Django
                                     │
                                     ▼
                              Validar serializer
                                     │
                                     ▼
                              Bloquear cuentas (select_for_update)
                                     │
                                     ▼
                              transaction.atomic()
  │
  ├─ Debitar saldo origen
  ├─ Acreditar saldo destino
  ├─ Crear Movimiento
  ├─ Crear Transacciones
  │
  ▼
Respuesta JSON con estado
```

---

## 7. Variables de entorno

| Variable | Valor por defecto | Descripción |
|----------|-------------------|-------------|
| `SECRET_KEY` | `django-insecure-dev-key-change-in-production` | Clave secreta de Django |
| `DEBUG` | `True` | Modo depuración |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts permitidos |
| `TRANSPORTE_API_BASE_URL` | `` (vacío) | URL del backend de Transporte |
| `TRANSPORTE_API_TOKEN` | `` (vacío) | Token de autenticación para Transporte |
| `TRANSPORTE_API_TIMEOUT` | `30` | Tiempo de espera en segundos |
