# BeatPay Virtual — Music Pro S.A. / Music Pro Tour 2026
Plataforma de pago digital: cuenta + tarjeta virtual Visa para conciertos y eventos.

## Qué hace cada archivo/carpeta
```text
manage.py              control: runserver, migrate, shell
requirements.txt       receta de librerías (pip install -r ...)
db.sqlite3            base de datos local (NO se sube, ver .gitignore)
venv/                 ambiente aislado (NO se sube)
BeatPay_Virtual/     ajustes Django: settings.py, urls.py principal
core/                 app núcleo: models.py (Cuenta, Tarjeta, Auditoria),
                      views.py, urls.py, admin.py, forms.py,
                      management/commands/seed_usuarios.py (Faker), migrations/
core/data/demo.json   seed: eventos y transacciones de ejemplo
core/templates/       10 páginas HTML (index, login, register, dashboard,
                      cargar, pagar, transacciones, tarjeta, admin, usuario)
core/static/core/     style.css + app.js únicos (tema minimalista + oscuro)
docs/                 documentación por fase (índice abajo)
```

## Cómo correr (WampServer + MySQL)

### 1. Iniciar WampServer (MySQL en 127.0.0.1:3306)

1. Abrir **WampServer** (`C:\wamp64\wampmanager.exe` o ícono verde en bandeja de Windows).
2. Esperar a que el ícono se ponga **verde** (Apache + MySQL iniciados).
3. MySQL queda escuchando en `127.0.0.1:3306`, usuario `root`, **sin contraseña**.
4. Base de datos: `beatpay_virtual` (codificación `utf8mb4` / `utf8mb4_unicode_ci`).

> **Orden de encendido**: WampServer → HeidiSQL (opcional) → Django (`runserver`).
>
> **Orden de apagado**: Ctrl+C en Django → WampServer (clic derecho → "Stop all services" → "Exit").

### 2. HeidiSQL (cliente gráfico de MySQL — opcional)

HeidiSQL es solo para inspeccionar tablas y datos. No lo usa la aplicación Django.

1. Abrir **HeidiSQL**.
2. Nueva sesión: Host `127.0.0.1`, Puerto `3306`, Usuario `root`, Contraseña vacía.
3. Conectar. Verás la base de datos `beatpay_virtual`.

### 3. Entorno Python (una vez por PC)

```powershell
# Crear y activar el entorno virtual (solo la primera vez)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt

# Si Activate.ps1 da error de ejecución:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\venv\Scripts\Activate.ps1
```

### 4. Migraciones y superusuario

```powershell
.\venv\Scripts\python.exe manage.py check          # revisa que el proyecto esté sano
.\venv\Scripts\python.exe manage.py migrate         # aplica migraciones a MySQL
.\venv\Scripts\python.exe manage.py createsuperuser # crea tu admin (staff)
```

> `manage.py dbshell` **no funciona** con MySQL en este entorno. Usa `manage.py shell` o HeidiSQL para consultas SQL directas.

### 5. Uso diario

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py runserver
# http://127.0.0.1:8000/
```

**Importante**: Siempre iniciar WampServer **antes** de correr Django, y apagar Django (`Ctrl+C`) **antes** de apagar WampServer.

## Cuentas demo (clave ambas: beatpay123)
- admin → `admin` (staff, entra a `/panel`)
- usuario → `juan` (entra a su `dashboard`)

## Demo en 2 minutos (para la revisión)
1. `/` → landing con Iniciar sesión / Crear cuenta (+ botón 🌙 modo oscuro).
2. `/register` → crea tu usuario (presupuesto vacío = $100.000).
3. `dashboard` → tu saldo, tarjeta y últimos movimientos (los pinta el servidor).
4. Operaciones → transfiere a otro usuario y pide aumento de cupo.
5. `cargar` → carga $50.000, confirma, descarga la boleta txt.
6. `pagar` → paga y mira el aviso si te pasas del presupuesto.
7. `transacciones` → filtra, busca y revisa el resumen.
8. `tarjeta` → bloquea, intenta pagar (error), reactiva.
9. `/panel` (como admin) → resumen, solicitudes de cupo, emitir,
   buscar/filtrar usuarios, tarjeta, acceso y detalle por usuario.

## Comandos importantes
```powershell
# --- Ambiente (una vez por PC) ---
python --version                  # revisa que Python exista (3.12+)
python -m venv venv               # crea el ambiente aislado
.\venv\Scripts\Activate.ps1       # lo activa (siempre primero)
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned  # solo si Activate da error
pip install -r requirements.txt   # instala todo igual en cualquier PC
pip install Faker                 # suma Faker (luego anótalo en requirements)
pip show Faker                    # ver la versión instalada
deactivate                        # salir del venv

# --- Base de datos ---
python manage.py makemigrations core  # crea migración desde models.py
python manage.py migrate              # la aplica (crea/actualiza tablas)
python manage.py showmigrations       # historial: [X] = aplicada
python manage.py showmigrations core  # solo las de nuestra app
python manage.py createsuperuser      # crea tu admin (usuario, email, clave)
python manage.py dbshell              # consola SQL (.tables, .quit; pide sqlite3 CLI)
python manage.py findstatic core/css/style.css  # dónde encuentra un estático
python manage.py check                 # revisa que el proyecto esté sano

# --- Datos y uso diario ---
python manage.py seed_usuarios 100  # 100 usuarios falsos con Faker (N a gusto)
python manage.py runserver       # prende en http://127.0.0.1:8000/ (Ctrl+C apaga)
python manage.py shell           # consola Django (consultas y arreglos)
```

### Faker: datos de prueba (`seed_usuarios`)
```powershell
pip install Faker                         # se instala una vez
python manage.py seed_usuarios 100         # crea 100 (cambia el número a gusto)
python manage.py seed_usuarios 1000       # prueba de carga mayor
```
Cómo funciona: `core/management/commands/seed_usuarios.py` es un **comando Django**
(hereda `BaseCommand`; Django lo encuentra por estar en `management/commands/`).
Con `Faker('es_CL')` inventa nombre, apellido y email chilenos; el usuario queda
`nombre.apellido` (sin tildes, único: si existe le suma número); cada uno nace con
`Cuenta` (saldo y presupuesto al azar) + `Tarjeta` Activa con número único y clave
`beatpay123`. Verifícalos en `/admin/` → Users. Para borrarlos:
`User.objects.exclude(username__in=['admin','juan']).delete()` en el `shell`
(o bórralos en `/admin/` con los checks).

### Consola Django (`shell`) — lo que más usamos
```python
from django.db import connection
connection.settings_dict["ENGINE"]   # motor usado (sqlite3)
connection.settings_dict["NAME"]     # archivo real (db.sqlite3)
sorted(connection.introspection.table_names())  # tablas reales

from django.contrib.auth.models import User
from core.models import Cuenta, Tarjeta
User.objects.count()                 # cuántos usuarios hay
sorted(User.objects.values_list('username', flat=True))  # listarlos
u = User.objects.get(username='juan')
u.cuenta.saldo                       # saldo por la relación 1-1
u.cuenta.tarjeta.estado              # estado por la doble relación
User.objects.exclude(username__in=['admin', 'juan']).delete()  # borra demos con CASCADE
```

### Base de datos directa (sin dbshell)
```powershell
.\venv\Scripts\python.exe -c 'import sqlite3; print([r[0] for r in sqlite3.connect("db.sqlite3").execute("SELECT name FROM sqlite_master WHERE type = ""table"" ORDER BY name")])'
```

### Git (historial para la evaluación)
```powershell
git status                       # qué cambió
git add -A                        # prepara todo
git commit -m "tipo: qué hiciste" # guarda el cambio con mensaje
git log --oneline                # historial corto
git show --stat HEAD             # qué trajo el último commit
git mv viejo nuevo               # renombrar manteniendo historial
git push                         # sube a GitHub
# Solo la primera vez contra GitHub:
git remote add origin https://github.com/TU-USUARIO/beatpay-virtual.git
git branch -M main
git push -u origin main
```

## Documentos
- `docs/FASE1-diseno.md` — pantallas, reglas UI y cumplimiento del caso.
- `docs/FASE2-modelo-datos.md` — ER, tablas y modelo de datos.
- `docs/FLUJO-sistema-pago.md` — flujos + tabla de errores.
- `docs/DJANGO-instalacion.md` — uso diario y otro PC.
- `docs/FASE3-django.md` — rutas, mock JSON, DTL y GitHub.
- `docs/AUDITORIA_PROYECTO.md` — auditoría completa (Evaluación 4, Etapa 1).
- `docs/PROGRESO_IMPLEMENTACION.md` — progreso de implementación (Evaluación 4).

## Evaluación 4 — API REST, JWT e Integración con Transporte

### Nuevas dependencias
- `djangorestframework==3.18.0` — API REST
- `djangorestframework-simplejwt==5.5.1` — Autenticación JWT
- `django-cors-headers==4.9.0` — CORS para React
- `requests==2.34.2` — Cliente HTTP para Transporte
- `python-decouple==3.8` — Variables de entorno

### API interna (`/api/v0/`) — Para el frontend React
Todos los endpoints requieren autenticación JWT (Bearer token), excepto login.

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/api/v0/auth/login/` | Iniciar sesión |
| POST | `/api/v0/auth/refresh/` | Renovar token (logout) |
| GET | `/api/v0/auth/me/` | Usuario autenticado |
| GET | `/api/v0/cuentas/` | Listar cuentas |
| POST | `/api/v0/cuentas/crear/` | Crear cuenta |
| GET | `/api/v0/cuentas/<id>/` | Detalle cuenta |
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
| GET | `/api/v0/transferencias/<id>/estado/` | Estado transferencia |
| GET | `/api/v0/instrumentos/` | Listar instrumentos |
| GET | `/api/v0/clientes/` | Listar clientes (staff) |
| GET | `/api/v0/clientes/<id>/` | Detalle cliente |

### API de integración (`/api/v1/`) — Para otros sistemas (Transporte)
Todos los endpoints requieren autenticación JWT Bearer Token.

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/v1/cuentas/propia/` | Cuenta propia del sistema |
| GET | `/api/v1/cuentas/propia/saldo/` | Saldo disponible |
| POST | `/api/v1/transferencias/` | Registrar transferencia |
| GET | `/api/v1/cuentas/validacion/` | Validar cuenta |
| POST | `/api/v1/transferencias/entrantes/` | Recibir transferencia entrante |
| GET | `/api/v1/transferencias/<id>/estado/` | Estado de transferencia |

### Variables de entorno (`.env`)
```
SECRET_KEY=tu-clave-secreta
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
TRANSPORTE_API_BASE_URL=http://localhost:8001
TRANSPORTE_API_TOKEN=tu-token-de-integracion
TRANSPORTE_API_TIMEOUT=30
```

### Variables de entorno (`.env`)
```
SECRET_KEY=tu-clave-secreta
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
TRANSPORTE_API_BASE_URL=http://localhost:8001
TRANSPORTE_API_TOKEN=tu-token-de-integracion
TRANSPORTE_API_TIMEOUT=30
```

### Pruebas
```powershell
.\venv\Scripts\python.exe manage.py test core
.\venv\Scripts\python.exe manage.py test api
```

### Notas de la Evaluación 4
- **Frontend React:** Pendiente (carpeta `frontend/` por crear)
- **Integración con Transporte:** Pendiente de información del PDF oficial y contrato del compañero (Bodega/Transporte)
- **Excel de integración:** Pendiente (`docs/Integracion_APIs_Tarjeta_Transporte.xlsx`)

