# API Interna `/api/v0/` — Documentación

Esta API es utilizada exclusivamente por el frontend React para trabajar con el backend de BeatPay Virtual (sistema Tarjeta).

## Autenticación

Todos los endpoints requieren autenticación JWT (Bearer token), excepto `/api/v0/auth/login/`.

**Cabecera de autenticación:**
```
Authorization: Bearer <access_token>
```

## Endpoints

### Autenticación

#### POST /api/v0/auth/login/
Iniciar sesión y obtener tokens JWT.

**Cuerpo de la solicitud:**
```json
{
  "username": "juan",
  "password": "beatpay123"
}
```

**Respuesta exitosa (200):**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "usuario": {
    "id": 2,
    "username": "juan",
    "email": "juan@test.cl",
    "first_name": "Juan",
    "last_name": "Perez",
    "is_staff": false
  }
}
```

#### POST /api/v0/auth/logout/
Cerrar sesión (invalida refresh token si se proporciona).

**Cuerpo de la solicitud:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

**Respuesta exitosa (200):**
```json
{
  "detail": "Sesión cerrada."
}
```

#### GET /api/v0/auth/me/
Consultar información del usuario autenticado.

**Respuesta exitosa (200):**
```json
{
  "id": 2,
  "username": "juan",
  "email": "juan@test.cl",
  "first_name": "Juan",
  "last_name": "Perez",
  "is_staff": false
}
```

---

### Cuentas

#### GET /api/v0/cuentas/
Listar cuentas del usuario autenticado.

**Respuesta (200):**
```json
[
  {
    "id": 1,
    "usuario": "juan",
    "presupuesto": 100000,
    "solicitud_cupo": null,
    "saldo": 50000
  }
]
```

#### POST /api/v0/cuentas/crear/
Crear una nueva cuenta para el usuario autenticado.

**Respuesta exitosa (201):**
```json
{
  "id": 2,
  "usuario": "juan",
  "presupuesto": 100000,
  "solicitud_cupo": null,
  "saldo": 0
}
```

#### GET /api/v0/cuentas/<id>/
Detalle de una cuenta específica.

#### PATCH /api/v0/cuentas/<id>/actualizar/
Actualizar campos permitidos de una cuenta.

#### GET /api/v0/cuentas/<id>/saldo/
Consultar el saldo de una cuenta (a través de su tarjeta).

**Respuesta (200):**
```json
{
  "cuenta": 1,
  "saldo": 50000,
  "moneda": "CLP"
}
```

#### GET /api/v0/cuentas/<id>/movimientos/
Consultar movimientos de una cuenta. Soporta filtros `estado`, `fecha_desde`, `fecha_hasta`.

---

### Tarjetas

#### GET /api/v0/tarjetas/
Listar tarjetas del usuario autenticado.

#### POST /api/v0/tarjetas/crear/
Crear una nueva tarjeta.

**Cuerpo de la solicitud:**
```json
{
  "banco": 1,
  "tipo": "Visa",
  "estado": "Activa",
  "saldo": 50000
}
```

#### PATCH /api/v0/tarjetas/<id>/actualizar/
Actualizar información de una tarjeta.

#### POST /api/v0/tarjetas/<id>/bloquear/
Bloquear una tarjeta (cambiar estado a "Bloqueada").

#### POST /api/v0/tarjetas/<id>/activar/
Activar una tarjeta (cambiar estado a "Activa").

---

### Movimientos

#### GET /api/v0/movimientos/
Listar movimientos del usuario autenticado. Soporta filtro por `estado`.

#### GET /api/v0/movimientos/<id>/
Detalle de un movimiento específico.

---

### Transacciones

#### GET /api/v0/transacciones/
Listar transacciones del usuario autenticado.

#### GET /api/v0/transacciones/<id>/
Detalle de una transacción específica.

---

### Transferencias

#### POST /api/v0/transferencias/
Registrar una transferencia entre cuentas.

**Cuerpo de la solicitud:**
```json
{
  "cuenta_origen": 1,
  "cuenta_destino": 2,
  "monto": 10000,
  "descripcion": "Pago de servicio",
  "referencia_externa": ""
}
```

**Respuesta exitosa (201):**
```json
{
  "id": 5,
  "estado": "Completado",
  "monto": 10000,
  "fecha": "2026-11-09T10:30:00Z",
  "descripcion": "Pago de servicio"
}
```

#### GET /api/v0/transferencias/<id>/estado/
Consultar el estado de una transferencia.

---

### Instrumentos Financieros

#### GET /api/v0/instrumentos/
Listar instrumentos financieros del usuario autenticado.

---

### Clientes (solo staff)

#### GET /api/v0/clientes/
Listar todos los clientes (solo usuarios con `is_staff=True`).

#### GET /api/v0/clientes/<id>/
Detalle de un cliente específico.

---

## Códigos de estado HTTP

| Código | Significado |
|--------|-------------|
| 200 | Éxito |
| 201 | Creado exitosamente |
| 400 | Error de validación (datos inválidos) |
| 401 | No autenticado (token inválido o ausente) |
| 403 | No autorizado (no tiene permisos) |
| 404 | Recurso no encontrado |
| 500 | Error interno del servidor |

---

## Reglas de negocio

- Las transferencias requieren saldo suficiente en la cuenta de origen
- Origen y destino deben ser cuentas distintas
- Ambas cuentas deben estar activas
- La tarjeta de origen debe estar activa
- Las transferencias se aplican atómicamente (débito en origen, crédito en destino)
- No permite saldos negativos
- Las operaciones fallidas no modifican datos (transacción atómica)
