# BeatPay Virtual — Music Pro S.A. / Music Pro Tour 2026

Plataforma de pago digital: cuenta + tarjeta virtual Visa para conciertos y eventos.

## Descripción

BeatPay Virtual es una plataforma de pago digital que permite a los usuarios gestionar cuentas, tarjetas, movimientos y transferencias. Incluye un panel de administración propio, una API REST con autenticación JWT, y una API de integración para comunicación con otros sistemas (ej. Transporte).

### Arquitectura del proyecto

```
BeatPay Virtual
├── core/                 App núcleo Django: modelos, vistas, URLs, templates
├── api/                  App API REST: vistas, serializadores, permisos, servicios
├── BeatPay_Virtual/      Configuración Django: settings.py, urls.py, wsgi.py
├── docs/                 Documentación del proyecto (Evaluación 3 y 4)
├── core/static/          CSS y JS para vistas Django (panel de administración)
├── core/data/            Datos JSON de ejemplo
├── core/migrations/      Migraciones de base de datos (0001 a 0013)
├── core/management/      Comandos personalizados (seed_usuarios)
├── requirements.txt      Dependencias de Python
├── manage.py             Punto de entrada de Django
└── frontend/             (pendiente) Aplicación React + TypeScript + Vite
```

---

## Tecnologías utilizadas

- **Backend:** Django 6.1.1, Django REST Framework 3.18.0, djangorestframework-simplejwt 5.5.1
- **Base de datos:** MySQL 8.4.7 (WampServer), PyMySQL 1.2.3
- **Autenticación:** Django Auth + JWT (Simple JWT)
- **CORS:** django-cors-headers 4.9.0
- **HTTP client:** requests 2.34.2 (para integración con Transporte)
- **Variables de entorno:** python-decouple 3.8
- **Datos de prueba:** Faker 40.43.0

---

## Cómo correr el proyecto

### 1. Iniciar WampServer (MySQL)

1. Abrir **WampServer** (`C:\wamp64\wampmanager.exe` o ícono verde en bandeja de Windows).
2. Esperar a que el ícono se ponga **verde** (Apache + MySQL iniciados).
3. MySQL queda escuchando en `127.0.0.1:3306`, usuario `root`, **sin contraseña**.
4. Base de datos: `beatpay_virtual` (codificación `utf8mb4` / `utf8mb4_unicode_ci`).

> **Orden de encendido:** WampServer → HeidiSQL (opcional) → Django (`runserver`).  
> **Orden de apagado:** Ctrl+C en Django → WampServer (clic derecho → "Stop all services" → "Exit").

### 2. Entorno Python (una vez por PC)

```powershell
# Crear y activar el entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt

# Si Activate.ps1 da error de ejecución:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 3. Variables de entorno (`.env`)

Crear un archivo `.env` en la raíz del proyecto:

```
SECRET_KEY=tu-clave-secreta-aqui
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
TRANSPORTE_API_BASE_URL=http://localhost:8001
TRANSPORTE_API_TOKEN=tu-token-de-integracion
TRANSPORTE_API_TIMEOUT=30
```

### 4. Migraciones y superusuario

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py check          # revisa que el proyecto esté sano
.\venv\Scripts\python.exe manage.py migrate         # aplica migraciones a MySQL
.\venv\Scripts\python.exe manage.py createsuperuser # crea tu admin (staff)
```

### 5. Uso diario

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py runserver
# http://127.0.0.1:8000/
```

> **Importante:** Siempre iniciar WampServer **antes** de correr Django, y apagar Django (`Ctrl+C`) **antes** de apagar WampServer.

---

## Cuentas de prueba

| Usuario | Contraseña | Rol | Acceso |
|---------|-----------|-----|--------|
| admin | beatpay123 | staff | `/panel` (administrador) |
| juan | beatpay123 | cliente | `/dashboard` (usuario normal) |

El usuario `juan` y otros pueden crearse desde `/register` o mediante `manage.py seed_usuarios`.

---

## API REST — Endpoints

### API interna (`/api/v0/`) — Para el frontend React

Todos los endpoints requieren autenticación JWT (Bearer token), excepto login.

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/api/v0/auth/login/` | Iniciar sesión (devuelve access y refresh token) |
| POST | `/api/v0/auth/logout/` | Cerrar sesión (invalida refresh token) |
| GET | `/api/v0/auth/me/` | Usuario autenticado |
| GET | `/api/v0/cuentas/` | Listar cuentas del usuario |
| POST | `/api/v0/cuentas/crear/` | Crear cuenta |
| GET | `/api/v0/cuentas/<id>/` | Detalle de cuenta |
| PATCH | `/api/v0/cuentas/<id>/actualizar/` | Actualizar cuenta |
| GET | `/api/v0/cuentas/<id>/saldo/` | Saldo de cuenta |
| GET | `/api/v0/cuentas/<id>/movimientos/` | Movimientos de cuenta |
| GET | `/api/v0/tarjetas/` | Listar tarjetas |
| POST | `/api/v0/tarjetas/crear/` | Crear tarjeta |
| GET | `/api/v0/tarjetas/<id>/` | Detalle tarjeta |
| PATCH | `/api/v0/tarjetas/<id>/actualizar/` | Actualizar tarjeta |
| POST | `/api/v0/tarjetas/<id>/bloquear/` | Bloquear tarjeta |
| POST | `/api/v0/tarjetas/<id>/activar/` | Activar tarjeta |
| GET | `/api/v0/movimientos/` | Listar movimientos |
| GET | `/api/v0/movimientos/<id>/` | Detalle movimiento |
| GET | `/api/v0/transacciones/` | Listar transacciones |
| GET | `/api/v0/transacciones/<id>/` | Detalle transacción |
| POST | `/api/v0/transferencias/` | Crear transferencia |
| GET | `/api/v0/transferencias/<id>/estado/` | Estado de transferencia |
| GET | `/api/v0/instrumentos/` | Listar instrumentos financieros |
| GET | `/api/v0/clientes/` | Listar clientes (solo staff) |
| GET | `/api/v0/clientes/<id>/` | Detalle cliente (solo staff o dueño) |

### API de integración (`/api/v1/`) — Para otros sistemas (ej. Transporte)

Todos los endpoints requieren autenticación JWT Bearer Token.

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/v1/cuentas/propia/` | Cuenta propia del sistema autenticado |
| GET | `/api/v1/cuentas/propia/saldo/` | Saldo disponible de la cuenta propia |
| POST | `/api/v1/transferencias/` | Registrar transferencia hacia otro sistema |
| GET | `/api/v1/cuentas/validacion/` | Validar si una cuenta existe y está activa |
| POST | `/api/v1/transferencias/entrantes/` | Recibir transferencia entrante desde otro sistema |
| GET | `/api/v1/transferencias/<id>/estado/` | Estado de una transferencia |

### Ejemplo de uso con curl

```powershell
# Login
.\venv\Scripts\python.exe -c "
import requests
r = requests.post('http://127.0.0.1:8000/api/v0/auth/login/', json={'username':'admin','password':'beatpay123'})
print(r.json())
"
```

```powershell
# Consultar saldo propio (con token)
.\venv\Scripts\python.exe -c "
import requests
headers = {'Authorization': 'Bearer TU_ACCESS_TOKEN', 'Content-Type': 'application/json'}
r = requests.get('http://127.0.0.1:8000/api/v1/cuentas/propia/saldo/', headers=headers)
print(r.json())
"
```

---

## Comandos importantes

```powershell
# --- Ambiente (una vez por PC) ---
python --version
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# --- Base de datos ---
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py showmigrations
.\venv\Scripts\python.exe manage.py createsuperuser

# --- Datos de prueba ---
.\venv\Scripts\python.exe manage.py seed_usuarios 100

# --- Ejecutar servidor ---
.\venv\Scripts\python.exe manage.py runserver

# --- Pruebas ---
.\venv\Scripts\python.exe manage.py test core
.\venv\Scripts\python.exe manage.py test api
```

---

## Integración con MusicPro Bodega (BeatPay como Cliente B2B)

- Cliente HTTP: `api/services/cliente_bodega.py` (`requests`, timeout 10 s, JWT Bearer).
- Consume `POST /api/v0/auth/login/`, `GET /api/v1/productos/`, `GET /api/v1/productos/stock/?sku=` y `POST /api/v1/solicitudes-productos/`.
- Cada llamada saliente queda en `core.Auditoria` (acciones `bodega_*`). Errores 400/401/403/404/409 y caídas de red se muestran como mensaje, nunca como HTTP 500.
- Panel web (staff): `http://127.0.0.1:8001/panel/bodega`.
- Variables `.env`: `BODEGA_API_BASE_URL`, `BODEGA_API_USER`, `BODEGA_API_PASSWORD`, `BODEGA_API_TIMEOUT`.
- Como MusicPro usa el puerto 8000, BeatPay se levanta en otro puerto: `python manage.py runserver 8001`.
- Datos para que MusicPro consuma nuestra `/api/v1/`: `python manage.py seed_integracion` (usuario `bodega_musicpro` en `sistemas_externos`, tarjeta activa con $500.000 y cuenta destino `juan`).
- Sin MySQL en el equipo: poner `USE_SQLITE=True` en `.env` (usa `db_local_test.sqlite3`, ignorado por git).

## Reglas de negocio implementadas

- Clientes y bancos se desactivan/reactivan (no se borran físicamente)
- BEATPAY (banco interno) está protegido: no se puede renombrar, cambiar código, desmarcar como interno ni desactivar
- Tarjetas e instrumentos no se pueden desactivar si tienen movimientos registrados
- Transferencias requieren: origen y destino distintos, ambas cuentas activas, monto > 0, saldo suficiente en origen, tarjeta origen activa
- Las transferencias se aplican atómicamente (débito en origen, crédito en destino)
- No permite saldos negativos
- Las operaciones fallidas no modifican datos (transacción atómica)
- Contraseñas hasheadas (no en texto plano)

---

## Documentación

| Archivo | Descripción |
|---------|-------------|
| `docs/AUDITORIA_PROYECTO.md` | Auditoría completa del proyecto (Evaluación 4, Etapa 1) |
| `docs/PROGRESO_IMPLEMENTACION.md` | Progreso de implementación por etapa |
| `docs/FASE1-diseno.md` | Pantallas, reglas UI y cumplimiento del caso |
| `docs/FASE2-modelo-datos.md` | ER, tablas y modelo de datos |
| `docs/FLUJO-sistema-pago.md` | Flujos + tabla de errores |
| `docs/DJANGO-instalacion.md` | Uso diario y otro PC |
| `docs/FASE3-django.md` | Rutas, mock JSON, DTL y GitHub |
| `docs/E4_Documentacion_API_v0_BeatPay.xlsx` | Endpoints de la API interna `/api/v0/` con respuestas reales y pruebas de error |
| `docs/E4_Documentacion_Integracion_API_v1_BeatPay.xlsx` | Servicios proveedor `/api/v1/`, servicios consumidos de MusicPro Bodega y bitácora de auditoría |

### Generar la documentación Excel

```powershell
.\venv\Scripts\python.exe docs/generar_documentacion.py            # usa los registros reales de Auditoria
.\venv\Scripts\python.exe docs/generar_documentacion.py --en-vivo  # antes consulta catálogo y stock reales en MusicPro Bodega
```

- Ejecuta cada endpoint con `APIClient` dentro de una transacción que se revierte: no deja datos de prueba en la base.
- La bitácora sale de `Auditoria.objects.all().order_by("-fecha")` (solo integración: entrantes y salientes). Tokens, claves y números de tarjeta se ocultan.
- `--en-vivo` no envía solicitudes POST a la bodega (eso crearía una orden real).

---

## Git

```powershell
git status              # qué cambió
git add -A              # prepara todo
git commit -m "tipo: descripción"  # guarda el cambio
git log --oneline       # historial corto
git push                # sube a GitHub
```

Repositorio: https://github.com/Jotaa137/Beatpay-Virtual.git

---

## Frontend React

El frontend está en la carpeta `frontend/` (React + TypeScript + Vite + Tailwind).

### Ejecutar en desarrollo

```powershell
cd frontend
npm install
npm run dev
# http://localhost:5173
```

Vite tiene un proxy configurado hacia Django (`http://127.0.0.1:8000`), por lo que el frontend consume `/api/v0/` sin problemas de CORS.

### Compilar para producción

```powershell
cd frontend
npm run build
```

Pantallas incluidas: Login, Dashboard, Cuentas, Tarjetas (listar/bloquear/activar), Movimientos y Transferencias (crear y ver resultado).

---

## Notas de la Evaluación 4

| Elemento | Estado |
|----------|--------|
| Backend Django + MySQL | ✅ Completo |
| API REST con DRF (`/api/v0/`) | ✅ Completo (rutas RESTful con GET/POST/PUT/PATCH/DELETE) |
| Autenticación JWT | ✅ Completo (login 401 en credenciales inválidas, refresh y logout con blacklist) |
| CORS para React | ✅ Configurado |
| API de integración (`/api/v1/`) | ✅ Completa (solo sistemas externos del grupo `sistemas_externos`) |
| CRUD completo (Clientes, Bancos, Tarjetas, Instrumentos, Movimientos) | ✅ Completo |
| Reglas de negocio financieras | ✅ Implementadas (transferencias atómicas, sin saldos negativos) |
| 23 pruebas formales (core) + pruebas de API (api) | ✅ Implementadas |
| Reportes (20 consultas ORM) | ✅ Implementados |
| Frontend React | ✅ Creado en `frontend/` |
| Integración con Transporte | 🔴 Bloqueado (falta contrato/credenciales del compañero) |
| Excel de integración | ✅ Completo (`python docs/generar_documentacion.py`) |
