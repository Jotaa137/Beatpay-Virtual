# Auditoria Completa del Proyecto — BeatPay Virtual (Evaluación 4)

## 1. Estructura encontrada

### Carpetas principales
- `core/` — App principal de Django con modelos, vistas, URLs, templates, formularios, administración, comandos de gestión y migraciones.
- `core/management/commands/` — Contiene `seed_usuarios.py` (comando para generar datos de prueba con Faker).
- `core/migrations/` — 13 migraciones aplicadas (0001 a 0013).
- `core/templates/` — 24 plantillas HTML para el panel web de Django (login, registro, dashboard, panel de administración, clientes, bancos, tarjetas, instrumentos, movimientos, reportes, etc.).
- `core/static/` — Archivos estáticos (CSS, JS).
- `docs/` — Documentación por fase (FASE1, FASE2, FASE3, FLUJO, DJANGO-instalacion).
- `BeatPay_Virtual/` — Configuración principal de Django (settings, URLs, WSGI, ASGI).
- `data/demo.json` — Datos mock de eventos y transacciones.
- `manage.py` — Punto de entrada de Django.

### Archivos clave existentes
| Archivo | Propósito |
|---------|-----------|
| `core/models.py` | Modelos: Cliente, Banco, Cuenta, Tarjeta, InstrumentoFinanciero, Movimiento, Transaccion, Auditoria |
| `core/views.py` | Vistas web (panel, usuarios, clientes, bancos, tarjetas, instrumentos, movimientos, reportes) |
| `core/urls.py` | Rutas del panel web Django (sin API REST) |
| `core/admin.py` | Django Admin registrado para todos los modelos |
| `core/forms.py` | Código comentado (validación manual en vistas) |
| `core/tests.py` | Pruebas formales (23 pruebas de CRUD y seguridad) |
| `core/data/demo.json` | Datos mock de eventos y transacciones |

---

## 2. Funcionalidades existentes

El proyecto ya tiene implementado (fase EV3):

### Panel web (templates Django)
- Landing público (`index.html`)
- Registro, login, logout
- Dashboard de cliente (saldo, tarjeta, transferir, cargar, pagar, transacciones)
- Panel de administración (`/panel`) con:
  - Resumen del sistema
  - Emitir tarjeta
  - Gestión de clientes (CRUD con desactivar/reactivar)
  - Gestión de bancos (CRUD con desactivar/reactivar, BEATPAY protegido)
  - Gestión de tarjetas (CRUD, activar/desactivar, no desactivar si hay movimientos)
  - Gestión de instrumentos financieros (CRUD, interno/externo)
  - Gestión de movimientos (CRUD, estados Pendiente/Completado/Rechazado)
  - Reportes (20 consultas ORM)
- Detalle de usuario (`usuario_detalle`) con edición de datos

### Modelos de datos
- `Cliente`: titular con RUT, nombre, apellido, email, teléfono, dirección, activo, user (opcional)
- `Banco`: nombre, código, es_interno, activo (BEATPAY protegido)
- `Cuenta`: user, presupuesto, solicitud_cupo
- `Tarjeta`: cliente, banco, número, estado (Activa/Bloqueada/Inactiva), tipo, saldo, fecha_emision, fecha_vencimiento
- `InstrumentoFinanciero`: tipo (INTERNO/EXTERNO), banco, tarjeta (opcional), titular, alias, activo, uuid
- `Movimiento`: origen, destino, monto, fecha, estado, descripcion (constraints: origen≠destino, monto>0)
- `Transaccion`: cuenta, evento, monto, tipo (CARGA/PAGO), estado, folio, saldo_antes, saldo_nuevo
- `Auditoria`: usuario, accion, detalle, fecha

### Autenticación
- Login/logout con Django auth
- `@login_required` + `@user_passes_test(es_staff)` para vistas admin
- Control de acceso por rol (staff vs cliente)

---

## 3. Modelos existentes y relaciones

```
Cliente 1:N Tarjeta (cliente -> tarjetas)
Cliente 1:1 User (opcional, null=True)
Banco 1:N Tarjeta (banco -> tarjetas)
Banco 1:N InstrumentoFinanciero (banco -> instrumentos)
Cuenta 1:1 User
Cuenta 1:N Transaccion
Tarjeta 1:N Movimiento (origen, destino)
Tarjeta 1:1 InstrumentoFinanciero (opcional)
InstrumentoFinanciero 1:N Movimiento (origen, destino)
Movimiento -> InstrumentoFinanciero (origen, destino)
```

Restricciones de BD:
- `cuenta_presupuesto_no_negativo`
- `tarjeta_saldo_no_negativo`
- `movimiento_origen_distinto_destino`
- `movimiento_monto_positivo`

---

## 4. Problemas detectados

| Problema | Descripción | Severidad |
|----------|-------------|-----------|
| No hay Django REST Framework | Faltan `djangorestframework`, `djangorestframework-simplejwt`, `django-cors-headers`, `requests` | Alta |
| No hay autenticación JWT | Solo auth de sesión de Django | Alta |
| No hay API REST | Solo vistas HTML de Django templates | Alta |
| No hay API de integración `/api/v1/` | Faltan endpoints para Transporte | Alta |
| No hay frontend React | Solo plantillas HTML de Django | Alta |
| README menciona SQLite | El proyecto usa MySQL | Media |
| `SECRET_KEY` expuesta | Clave en texto plano en settings.py | Media |
| `DEBUG = True` | No es seguro para producción | Baja |
| `ALLOWED_HOSTS = []` | Sin hosts permitidos | Media |

---

## 5. Dependencias faltantes

| Paquete | Propósito | Estado |
|---------|-----------|--------|
| `djangorestframework` | API REST | Faltante |
| `djangorestframework-simplejwt` | Autenticación JWT | Faltante |
| `django-cors-headers` | CORS para React | Faltante |
| `requests` | Consumir API de Transporte | Faltante |

---

## 6. Cambios necesarios

### Configuración (settings.py)
- Agregar `rest_framework`, `rest_framework_simplejwt`, `corsheaders` a `INSTALLED_APPS`
- Agregar `CorsMiddleware` a `MIDDLEWARE`
- Configurar `REST_FRAMEWORK` con autenticación JWT
- Configurar `CORS_ALLOWED_ORIGINS` para React en desarrollo
- Mover `SECRET_KEY` a variable de entorno
- Configurar `DEBUG` y `ALLOWED_HOSTS` por variable de entorno

### Nuevos módulos
- `core/serializers.py` — Serializadores para modelos
- `core/api/v0/` — API interna (autenticación, cuentas, tarjetas, movimientos, transacciones)
- `core/api/v1/` — API de integración (servicios para Transporte)
- `core/services/integracion.py` — Cliente HTTP para consumir Transporte
- `frontend/` — Aplicación React independiente

### Archivos de documentación
- `docs/AUDITORIA_PROYECTO.md` (este archivo)
- `docs/ARQUITECTURA.md`
- `docs/API_INTERNA_V0.md`
- `docs/API_INTEGRACION_V1.md`
- `docs/INTEGRACION_TRANSPORTE.md`
- `docs/PRUEBAS.md`
- `docs/GUIA_DEFENSA.md`

---

## 7. Riesgos de modificar funcionalidades existentes

| Riesgo | Descripción | Mitigación |
|--------|-------------|------------|
| Cambiar `settings.py` | Podría romper el panel web existente | Probar `manage.py check` después de cada cambio |
| Modificar modelos | Podría requerir migraciones y afectar datos existentes | Usar migraciones de Django, no borrar migraciones antiguas |
| Agregar DRF | Podría crear conflictos con vistas Django templates existentes | Separar URLs de API (`/api/v0/`, `/api/v1/`) de rutas del panel |
| Agregar JWT | Cambia el mecanismo de autenticación | Mantener auth de sesión para vistas Django templates, JWT solo para API |

---

## 8. Estado actual de la implementación

| Etapa | Estado |
|-------|--------|
| E1: Auditoría | [~] En desarrollo |
| E2: Preparación backend (DRF, JWT, CORS) | [ ] Pendiente |
| E3: API interna `/api/v0/` | [ ] Pendiente |
| E4: Reglas de negocio financieras | [ ] Pendiente |
| E5: API de integración `/api/v1/` | [ ] Pendiente |
| E6: Tarjeta como cliente de Transporte | [!] Bloqueado por información externa (PDF/contrato) |
| E7: Frontend React | [ ] Pendiente |
| E8: Excel de integración | [ ] Pendiente |
| E9: Pruebas | [ ] Pendiente |
| E10: Documentación final | [ ] Pendiente |

---

**Nota:** Este documento se irá actualizando a medida que avance la implementación.