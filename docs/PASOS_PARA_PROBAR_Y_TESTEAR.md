# Pasos para hacer funcionar todo y probar/testear BeatPay Virtual (Evaluación 4)

Este documento contiene los pasos ordenados para poner en marcha el proyecto completo, probar el backend, la API REST, el frontend React y la integración con Transporte.

---

## Paso 0: Requisitos previos

- **WampServer** instalado con MySQL 8.4.7 en `127.0.0.1:3306`, usuario `root` sin contraseña
- **Python 3.14** (o superior) instalado
- **Node.js** y `npm` (para el frontend React)
- **Git** (opcional, para clonar)

---

## Paso 1: Clonar el repositorio

```powershell
git clone https://github.com/Jotaa137/Beatpay-Virtual.git
cd Beatpay-Virtual
```

---

## Paso 2: Configurar entorno Python

```powershell
# Crear entorno virtual (una sola vez)
python -m venv venv

# Activar entorno
.\venv\Scripts\Activate.ps1

# Si aparece error de ejecución, ejecutar:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\venv\Scripts\Activate.ps1

# Instalar dependencias de Python
pip install -r requirements.txt
```

Dependencias instaladas:
- Django 6.1.1
- PyMySQL 1.2.3 (conexión a MySQL)
- djangorestframework 3.18.0 (API REST)
- djangorestframework-simplejwt 5.5.1 (Autenticación JWT)
- django-cors-headers 4.9.0 (CORS para React)
- requests 2.34.2 (Cliente HTTP para Transporte)
- python-decouple 3.8 (Variables de entorno)
- Faker 40.43.0 (Datos de prueba)

---

## Paso 3: Configurar variables de entorno

Crear un archivo `.env` en la raíz del proyecto:

```ini
SECRET_KEY=tu-clave-secreta-aqui-cambiar-en-produccion
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
TRANSPORTE_API_BASE_URL=http://localhost:8001
TRANSPORTE_API_TOKEN=tu-token-de-integracion
TRANSPORTE_API_TIMEOUT=30
```

> **Nota:** `TRANSPORTE_API_BASE_URL` y `TRANSPORTE_API_TOKEN` son para la integración con el sistema Transporte. Mientras no los tengas, la integración quedará deshabilitada pero el resto del sistema funcionará normalmente.

---

## Paso 4: Configurar base de datos MySQL

Asegúrate de que **WampServer esté encendido** (ícono verde en bandeja de Windows) y que MySQL esté escuchando en `127.0.0.1:3306`.

Crear la base de datos (usando HeidiSQL o consola MySQL):

```sql
CREATE DATABASE beatpay_virtual CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## Paso 5: Ejecutar migraciones y crear superusuario

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
```

> El superusuario será el administrador del sistema (acceso a `/panel`).

---

## Paso 6: Poblar datos de prueba (opcional pero recomendado)

```powershell
.\venv\Scripts\python.exe manage.py seed_usuarios 50
```

Esto crea 50 usuarios de prueba con contraseña `beatpay123`, cada uno con cliente, cuenta, tarjeta e instrumento financiero.

---

## Paso 7: Ejecutar el servidor Django

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py runserver
```

El sistema estará disponible en: `http://127.0.0.1:8000/`

---

## Paso 8: Probar el panel de administración (Django templates)

1. Ve a `http://127.0.0.1:8000/login`
2. Inicia sesión con tu superusuario (staff → panel de administración) o con un usuario cliente creado con `seed_usuarios` (cliente → dashboard)
3. Como admin, navega por:
   - `/panel` → Resumen del sistema, emitir tarjeta, usuarios y tarjetas
   - `/panel/clientes` → CRUD de clientes
   - `/panel/bancos` → CRUD de bancos
   - `/panel/tarjetas` → CRUD de tarjetas
   - `/panel/instrumentos` → CRUD de instrumentos financieros
   - `/panel/movimientos` → CRUD de movimientos
   - `/panel/reportes` → 20 consultas ORM de la Evaluación 3
   - `/panel/reportes` → Página de reportes con 20 consultas ORM (Evaluación 3)

---

## Paso 9: Probar la API REST (`/api/v0/`)

La API requiere autenticación JWT. Ejemplo con `curl` o Postman:

### 1. Iniciar sesión (obtener token JWT)

```powershell
# Usando curl (si lo tienes instalado) o Python:
.\venv\Scripts\python.exe -c "
import requests
r = requests.post('http://127.0.0.1:8000/api/v0/auth/login/', json={'username':'tu-usuario','password':'tu-contraseña'})
print(r.json())
"
```

Guarda el `access_token` que devuelve.

### 2. Consultar cuentas (con token)

```powershell
.\venv\Scripts\python.exe -c "
import requests
headers = {'Authorization': 'Bearer TU_ACCESS_TOKEN_AQUI'}
r = requests.get('http://127.0.0.1:8000/api/v0/cuentas/', headers=headers)
print(r.json())
"
```

### Endpoints principales de la API interna (`/api/v0/`)

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/api/v0/auth/login/` | Iniciar sesión (obtener JWT) |
| POST | `/api/v0/auth/logout/` | Cerrar sesión |
| GET | `/api/v0/auth/me/` | Usuario autenticado |
| GET | `/api/v0/cuentas/` | Listar cuentas |
| POST | `/api/v0/cuentas/crear/` | Crear cuenta |
| GET | `/api/v0/cuentas/<id>/` | Detalle cuenta |
| PATCH | `/api/v0/cuentas/<id>/actualizar/` | Actualizar cuenta |
| GET | `/api/v0/cuentas/<id>/saldo/` | Saldo de cuenta |
| GET | `/api/v0/cuentas/<id>/movimientos/` | Movimientos de cuenta |
| GET | `/api/v0/tarjetas/` | Listar tarjetas |
| POST | `/api/v0/tarjetas/crear/` | Crear tarjeta |
| PATCH | `/api/v0/tarjetas/<id>/actualizar/` | Actualizar tarjeta |
| POST | `/api/v0/tarjetas/<id>/bloquear/` | Bloquear tarjeta |
| POST | `/api/v0/tarjetas/<id>/activar/` | Activar tarjeta |
| GET | `/api/v0/movimientos/` | Listar movimientos |
| POST | `/api/v0/transferencias/` | Crear transferencia |
| GET | `/api/v0/transferencias/<id>/estado/` | Estado transferencia |

---

## Paso 10: Probar la API de integración (`/api/v1/`)

Esta API es para que otros sistemas (como Transporte) se comuniquen con BeatPay.

Requiere autenticación JWT Bearer Token.

```powershell
.\venv\Scripts\python.exe -c "
import requests
headers = {'Authorization': 'Bearer TU_ACCESS_TOKEN', 'Content-Type': 'application/json'}
r = requests.get('http://127.0.0.1:8000/api/v1/cuentas/propia/', headers=headers)
print(r.json())
"
```

Endpoints principales:
- `GET /api/v1/cuentas/propia/` → Cuenta propia del sistema
- `GET /api/v1/cuentas/propia/saldo/` → Saldo disponible
- `POST /api/v1/transferencias/` → Registrar transferencia
- `GET /api/v1/cuentas/validacion/` → Validar cuenta
- `POST /api/v1/transferencias/entrantes/` → Recibir transferencia entrante
- `GET /api/v1/transferencias/<id>/estado/` → Estado de transferencia

---

## Paso 11: Ejecutar el frontend React

```powershell
# 1. Ir a la carpeta frontend
cd frontend

# 2. Instalar dependencias de Node.js
npm install

# 3. Ejecutar en modo desarrollo
npm run dev

# 4. Abrir en el navegador
# http://localhost:5173
```

El frontend se conecta automáticamente a `http://127.0.0.1:8000/api/v0/` a través del proxy de Vite.

Pantallas del frontend:
- **Login** (`/login`) → Iniciar sesión con JWT
- **Dashboard** (`/dashboard`) → Resumen, saldo, tarjetas, últimos movimientos
- **Cuentas** (`/cuentas`) → Listado de cuentas
- **Tarjetas** (`/tarjetas`) → Listar, bloquear/activar tarjetas
- **Movimientos** (`/movimientos`) → Historial de movimientos
- **Transferencias** (`/transferencias`) → Crear y ver transferencias

---

## Paso 12: Probar integración con Transporte

La integración con Transporte está **pendiente de información externa** (URL, credenciales y contrato de endpoints del compañero Bodega).

Mientras tanto:
- El cliente de integración está en `api/services/integracion.py`
- Está configurado para leer `TRANSPORTE_API_BASE_URL`, `TRANSPORTE_API_TOKEN` y `TRANSPORTE_API_TIMEOUT` del archivo `.env`
- Mientras no se configuren estas variables, la integración permanece deshabilitada sin afectar el resto del sistema

Para probar la integración cuando tengas la información de Transporte:
1. Agrega la URL y token al archivo `.env`
2. Reinicia el servidor Django
3. Usa el cliente `ClienteTransporte` para hacer peticiones a Transporte

---

## Paso 13: Ejecutar pruebas automáticas

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py test core
.\venv\Scripts\python.exe manage.py test api
```

Pruebas implementadas: 23 pruebas en `core/tests.py` que cubren:
- Control de acceso (anónimo → login, cliente → dashboard, staff → panel)
- CRUD de clientes, bancos, tarjetas, instrumentos y movimientos
- Reglas de negocio (RUT duplicado, email inválido, saldo insuficiente, origen=destino, no editar movimientos completados)
- Emitir cuenta vinculando cliente administrativo
- Login de usuario emitido

---

## Paso 14: Verificación final

Antes de entregar, verifica lo siguiente:

| Verificación | Cómo comprobar |
|--------------|----------------|
| Django inicia sin errores | `manage.py check` → sin errores |
| Migraciones aplicadas | `manage.py makemigrations --check --dry-run` → No changes detected |
| MySQL conectado | HeidiSQL o `dbshell` (si funciona) |
| Login admin funciona | `http://127.0.0.1:8000/login` con tu superusuario |
| Login cliente funciona | `http://127.0.0.1:8000/login` con un usuario creado por `seed_usuarios` |
| API REST responde | `GET /api/v0/auth/login/` con credenciales válidas |
| Frontend React inicia | `http://localhost:5173` después de `npm run dev` |
| Pruebas pasan | `manage.py test core` → OK |

---

## 📋 Resumen rápido para el profesor

| Componente | Estado | URL/Ruta |
|------------|--------|----------|
| Backend Django | ✅ Funcionando | `http://127.0.0.1:8000/` |
| Panel de administración | ✅ Funcionando | `http://127.0.0.1:8000/panel` |
| API interna (v0) | ✅ Funcionando | `http://127.0.0.1:8000/api/v0/` |
| API de integración (v1) | ✅ Funcionando | `http://127.0.0.1:8000/api/v1/` |
| Frontend React | ⚪ Pendiente (por crear/build) | `http://localhost:5173` |
| Integración Transporte | 🔴 Bloqueado (falta info) | Requiere URL y token de Transporte |
| Pruebas automáticas | ✅ 23 pruebas pasando | `manage.py test core` |
