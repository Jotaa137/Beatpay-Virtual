# Integración con Transporte — BeatPay Virtual

## Estado actual

La integración con el sistema **Transporte** (desarrollado por el compañero Bodega) está **pendiente de información externa**.

## Información requerida

Para completar la integración se necesita:

| Dato | Estado | Observación |
|------|--------|-------------|
| URL del backend de Transporte | ❌ Pendiente | Ej. `http://localhost:8001` |
| Credenciales/token de integración | ❌ Pendiente | JWT Bearer Token u otro mecanismo |
| Contrato de endpoints de Transporte | ❌ Pendiente | Métodos, rutas, parámetros, autenticación |
| Formato de autenticación | ❌ Pendiente | ¿JWT Bearer Token? ¿Otro? |
| Datos de prueba de Transporte | ❌ Pendiente | Para pruebas de integración reales |

## Cliente de integración (implementado)

Archivo: `api/services/integracion.py`

La clase `ClienteTransporte` está implementada y lista para usar. Lee la configuración de variables de entorno:

```python
from api.services.integracion import ClienteTransporte

cliente = ClienteTransporte()

# Verificar si está configurado
if cliente.esta_disponible():
    respuesta = cliente.get('/api/v1/cuentas/propia/')
else:
    print("Transporte no configurado")
```

Métodos disponibles:
- `get(endpoint, params=None)` — Solicitud GET
- `post(endpoint, datos=None)` — Solicitud POST
- `esta_disponible()` — Verifica si está configurado

## Servicios que Tarjeta puede consumir (pendiente de confirmación)

Según el PDF de la Evaluación 4, Tarjeta debe consumir al menos **3 servicios** de Transporte. Los candidatos son:

| Servicio | Método | Endpoint (ejemplo) | Estado |
|----------|--------|-------------------|--------|
| Consultar catálogo | GET | `/api/v1/catalogo/` | Pendiente |
| Consultar stock | GET | `/api/v1/stock/` | Pendiente |
| Tercer servicio | GET/POST | `/api/v1/...` | Pendiente |

> **Nota:** No inventar endpoints. Usar únicamente lo confirmado en el PDF oficial y el contrato del compañero.

## Servicios publicados por Tarjeta (para Transporte)

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/v1/cuentas/propia/` | Información de cuenta propia |
| GET | `/api/v1/cuentas/propia/saldo/` | Saldo disponible |
| POST | `/api/v1/transferencias/` | Registrar transferencia |
| GET | `/api/v1/cuentas/validacion/` | Validar cuenta |
| POST | `/api/v1/transferencias/entrantes/` | Recibir transferencia entrante |
| GET | `/api/v1/transferencias/<id>/estado/` | Estado de transferencia |

## Configuración

Agregar al archivo `.env`:

```
TRANSPORTE_API_BASE_URL=http://localhost:8001
TRANSPORTE_API_TOKEN=tu-token-de-integracion
TRANSPORTE_API_TIMEOUT=30
```

## Reglas de seguridad para integración

1. No compartir contraseñas de usuarios personales entre Tarjeta y Transporte
2. No usar tokens ficticios ni dejar tokens secretos en el repositorio
3. Validar las respuestas recibidas de Transporte antes de usar los datos
4. No ejecutar pagos irreversibles si Transporte no confirmó explícitamente
5. Controlar errores y posibles fallos parciales entre sistemas
6. Registrar errores técnicos sin exponer credenciales ni tokens
