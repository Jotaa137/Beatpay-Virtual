# API de Integración `/api/v1/` — Documentación

Esta API permite que otros sistemas (como Transporte) se comuniquen con BeatPay Virtual (sistema Tarjeta).

## Autenticación

Todos los endpoints requieren autenticación JWT Bearer Token.

**Cabecera de autenticación:**
```
Authorization: Bearer <access_token>
```

---

## Servicios proveedor (Tarjeta como proveedor)

### GET /api/v1/cuentas/propia/
Entregar la información de la cuenta financiera del sistema que realiza la solicitud.

**Respuesta exitosa (200):**
```json
{
  "id": 1,
  "titular": "Juan Perez",
  "estado": "Activa",
  "tipo": "Cuenta de ahorro",
  "numero_cuenta": 1
}
```

### GET /api/v1/cuentas/propia/saldo/
Consultar el saldo disponible de la cuenta asociada al sistema autenticado.

**Respuesta exitosa (200):**
```json
{
  "id": 1,
  "saldo_disponible": 50000,
  "moneda": "CLP",
  "estado": "Activa"
}
```

### POST /api/v1/transferencias/
Registrar una transferencia para pagar un servicio o productos adquiridos a otro sistema.

**Cuerpo de la solicitud:**
```json
{
  "cuenta_origen": 1,
  "cuenta_destino": 2,
  "monto": 10000,
  "descripcion": "Pago de servicio a Transporte",
  "identificador_externo": "EXT-20261109-001"
}
```

**Respuesta exitosa (201):**
```json
{
  "id": 10,
  "estado": "Completado",
  "monto": 10000,
  "identificador_externo": "EXT-20261109-001"
}
```

---

## Servicios adicionales

### GET /api/v1/cuentas/validacion/
Validar si una cuenta existe y está activa.

**Parámetros de consulta:**
- `id` (obligatorio): ID de la cuenta a validar

**Respuesta exitosa (200):**
```json
{
  "valido": true,
  "id": 1,
  "estado": "Activa",
  "titular": "Juan Perez"
}
```

### POST /api/v1/transferencias/entrantes/
Registrar una transferencia entrante desde otro sistema.

**Cuerpo de la solicitud:**
```json
{
  "cuenta_destino": 2,
  "monto": 5000,
  "descripcion": "Transferencia entrante externa",
  "identificador_externo": "EXT-IN-001"
}
```

**Respuesta exitosa (201):**
```json
{
  "id": 11,
  "estado": "Completado",
  "monto": 5000,
  "identificador_externo": "EXT-IN-001"
}
```

### GET /api/v1/transferencias/<id>/estado/
Consultar el estado de una transferencia.

**Respuesta exitosa (200):**
```json
{
  "id": 10,
  "estado": "Completado",
  "monto": 10000,
  "fecha": "2026-11-09T10:30:00Z",
  "descripcion": "Pago de servicio a Transporte"
}
```

---

## Reglas de negocio

- Las transferencias requieren saldo suficiente en la cuenta de origen
- Origen y destino deben ser cuentas distintas
- Ambas cuentas deben estar activas
- La tarjeta de origen debe estar activa
- Las transferencias se aplican atómicamente (débito en origen, crédito en destino)
- No permite saldos negativos
- Las operaciones fallidas no modifican datos (transacción atómica)
- Los identificadores externos permiten rastrear operaciones entre sistemas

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
| 502 | Error de conexión con servicio externo |
| 504 | Tiempo de espera agotado |
