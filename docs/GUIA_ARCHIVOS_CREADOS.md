# Guía de archivos creados — BeatPay Virtual (Evaluación 4)

Este documento te ayuda a ubicar rápidamente cada archivo y código que creé o modifiqué, para que puedas responder al profesor si te pregunta por algún archivo específico durante la defensa.

---

## 1. Archivos del panel propio (Django templates)

Estos archivos son las vistas HTML del administrador propio (NO usamos Django Admin como interfaz entregada):

| Archivo | Qué hace | Cuándo usarlo en la defensa |
|---------|----------|-----------------------------|
| `core/templates/admin.html` | Panel principal de administración: resumen del sistema, emitir tarjeta, usuarios y tarjetas | "Este es el panel principal del administrador" |
| `core/templates/panel_clientes.html` | Listado y búsqueda de clientes administrativos | "Aquí gestionamos los clientes" |
| `core/templates/cliente_form.html` | Formulario de alta/edición de cliente | "Aquí creamos o editamos un cliente" |
| `core/templates/panel_bancos.html` | Listado y búsqueda de bancos | "Aquí gestionamos los bancos" |
| `core/templates/banco_form.html` | Formulario de alta/edición de banco | "Aquí creamos o editamos un banco" |
| `core/templates/panel_tarjetas.html` | Listado y búsqueda de tarjetas | "Aquí gestionamos las tarjetas" |
| `core/templates/tarjeta_form.html` | Formulario de alta/edición de tarjeta | "Aquí creamos o editamos una tarjeta" |
| `core/templates/panel_instrumentos.html` | Listado de instrumentos financieros | "Aquí gestionamos los instrumentos financieros" |
| `core/templates/instrumento_form.html` | Formulario de alta/edición de instrumento | "Aquí creamos o editamos un instrumento" |
| `core/templates/panel_movimientos.html` | Listado de movimientos entre instrumentos | "Aquí gestionamos los movimientos" |
| `core/templates/movimiento_form.html` | Formulario de alta/edición de movimiento | "Aquí creamos o editamos un movimiento" |
| `core/templates/panel_dashboard.html` | Dashboard del administrador con menú lateral, tarjetas de estadísticas y gráficos Chart.js | "Este es el dashboard del administrador" |
| `core/templates/panel_bancos.html` | Listado de bancos | Listado de bancos |
| `core/templates/usuario.html` | Detalle y edición de un usuario específico | "Aquí vemos el detalle de un usuario" |
| `core/templates/base_panel.html` | Template base con menú lateral, encabezado, tema oscuro y estilos compartidos | "Este es el esqueleto común de todas las vistas del panel" |

---

## 2. Archivos de la API REST (Etapa 4 - Evaluación 4)

Estos archivos son la API que permite que el frontend React y otros sistemas se comuniquen con BeatPay:

| Archivo | Qué hace | Cuándo usarlo en la defensa |
|---------|----------|-----------------------------|
| `api/views_v0.py` | Vistas de la API interna `/api/v0/`: autenticación JWT, cuentas, tarjetas, movimientos, transacciones, transferencias, instrumentos, clientes | "Aquí están las vistas de la API interna que usa el frontend React" |
| `api/views_v1.py` | Vistas de la API de integración `/api/v1/`: cuenta propia, saldo, transferencias, validación, transferencias entrantes, estado | "Aquí están las vistas que otros sistemas (como Transporte) pueden consumir" |
| `api/urls.py` | Agrupa las rutas de `v0` y `v1` | "Aquí definimos cómo se agrupan las rutas de la API" |
| `api/urls_v0.py` | Rutas de `/api/v0/` | "Aquí están todas las rutas de la API interna" |
| `api/urls_v1.py` | Rutas de `/api/v1/` | "Aquí están todas las rutas de la API de integración" |
| `api/serializers.py` | Serializadores que convierten modelos de Django a JSON y validan datos de entrada | "Aquí definimos cómo se serializan los datos para la API" |
| `api/permissions.py` | Permisos personalizados: `EsUsuarioPropio`, `EsStaffOCuentaPropia`, `EsSistemaExterno` | "Aquí definimos quién puede acceder a cada endpoint" |
| `api/services/integracion.py` | Cliente HTTP (`ClienteTransporte`) para comunicarse con el backend de Transporte | "Aquí está el código que consume la API de Transporte" |
| `api/models.py` | Modelo `AuditoriaAPI` para registrar operaciones de la API | "Aquí registramos auditoría de operaciones API" |

---

## 3. Archivos de configuración

| Archivo | Qué hace | Cuándo usarlo en la defensa |
|---------|----------|-----------------------------|
| `BeatPay_Virtual/settings.py` | Configuración de Django: MySQL, DRF, JWT, CORS, variables de entorno | "Aquí configuramos la base de datos, la API REST, JWT y CORS" |
| `core/urls.py` | Rutas principales del proyecto, incluidas las rutas de la API (`/api/v0/` y `/api/v1/`) | "Aquí definimos todas las rutas del proyecto" |
| `requirements.txt` | Lista de dependencias de Python (Django, PyMySQL, DRF, simplejwt, cors, requests, etc.) | "Aquí están todas las librerías que usamos" |
| `.env` | Variables de entorno (clave secreta, debug, hosts permitidos, URL y token de Transporte) | "Aquí guardamos las configuraciones sensibles" |

---

## 4. Documentación creada

| Archivo | Qué hace | Cuándo usarlo en la defensa |
|---------|----------|-----------------------------|
| `docs/AUDITORIA_PROYECTO.md` | Auditoría completa del proyecto (Etapa 1 de la Evaluación 4) | "Aquí documentamos qué existía antes y qué cambios hicimos" |
| `docs/PROGRESO_IMPLEMENTACION.md` | Progreso de implementación por etapa con estados (pendiente, en desarrollo, completado, bloqueado) | "Aquí mostramos el avance de cada etapa" |
| `docs/ARQUITECTURA.md` | Arquitectura completa del sistema: capas, modelos, flujos de datos, decisiones de diseño | "Aquí explicamos cómo está estructurado el sistema" |
| `docs/API_INTERNA_V0.md` | Documentación detallada de todos los endpoints de `/api/v0/` | "Aquí documentamos cada endpoint de la API interna" |
| `docs/API_INTEGRACION_V1.md` | Documentación detallada de todos los endpoints de `/api/v1/` | "Aquí documentamos cada endpoint de la API de integración" |
| `docs/INTEGRACION_TRANSPORTE.md` | Documentación de la integración con Transporte (pendiente de información del compañero) | "Aquí documentamos cómo se comunica BeatPay con Transporte" |
| `docs/PRUEBAS.md` | Plan de pruebas del backend, integración y frontend | "Aquí explicamos cómo probamos el sistema" |
| `docs/GUIA_DEFENSA.md` | Guía para defender el proyecto: qué hace cada cosa, cómo funciona el ORM, JWT, decoradores, etc. | "Aquí está todo lo que necesitas para responder en la defensa" |

---

## 5. Frontend React (Nuevo - Evaluación 4)

| Archivo | Qué hace | Cuándo usarlo en la defensa |
|---------|----------|-----------------------------|
| `frontend/package.json` | Dependencias de Node.js (React, TypeScript, Vite, axios, lucide-react, etc.) | "Aquí están las dependencias del frontend" |
| `frontend/vite.config.ts` | Configuración de Vite con proxy a Django en `127.0.0.1:8000` | "Aquí configuramos el servidor de desarrollo de React" |
| `frontend/src/main.tsx` | Punto de entrada de la aplicación React | "Aquí inicia la aplicación React" |
| `frontend/src/App.tsx` | Rutas principales de la aplicación (login, dashboard, cuentas, tarjetas, movimientos, transferencias) | "Aquí definimos las rutas del frontend" |
| `frontend/src/context/AuthContext.tsx` | Contexto de autenticación: maneja login, logout y estado del usuario autenticado | "Aquí gestionamos la sesión del usuario en el frontend" |
| `frontend/src/services/api.ts` | Servicios de API con axios: auth, cuentas, tarjetas, movimientos, transacciones, transferencias, instrumentos, clientes | "Aquí están todas las llamadas a la API del backend" |
| `frontend/src/types.ts` | Tipos TypeScript de todos los modelos (Usuario, Cliente, Cuenta, Tarjeta, Movimiento, etc.) | "Aquí definimos los tipos de datos que usa el frontend" |
| `frontend/src/pages/Login.tsx` | Página de inicio de sesión | "Aquí el usuario inicia sesión con JWT" |
| `frontend/src/pages/Dashboard.tsx` | Panel de inicio con tarjetas de estadísticas y últimos movimientos | "Aquí el usuario ve su resumen financiero" |
| `frontend/src/pages/Cuentas.tsx` | Listado de cuentas del usuario | "Aquí el usuario ve sus cuentas" |
| `frontend/src/pages/Tarjetas.tsx` | Listado de tarjetas con opción de bloquear/activar | "Aquí el usuario gestiona sus tarjetas" |
| `frontend/src/pages/Movimientos.tsx` | Listado de movimientos con filtros | "Aquí el usuario ve su historial de movimientos" |
| `frontend/src/pages/Transferencias.tsx` | Formulario para crear transferencias y ver el resultado | "Aquí el usuario hace transferencias entre cuentas" |
| `frontend/src/components/Navbar.tsx` | Barra de navegación superior con nombre de usuario y cierre de sesión | "Aquí está la barra superior del panel" |
| `frontend/src/components/Sidebar.tsx` | Menú lateral con acceso a todas las secciones | "Aquí está el menú lateral de navegación" |
| `frontend/src/index.css` | Estilos CSS con tema oscuro de BeatPay (azul, gris oscuro, tarjetas) | "Aquí están los estilos visuales del frontend" |

---

## 6. Archivos de configuración y entorno

| Archivo | Qué hace | Cuándo usarlo en la defensa |
|---------|----------|-----------------------------|
| `requirements.txt` | Dependencias de Python: Django 6.1.1, PyMySQL, DRF, simplejwt, cors-headers, requests, python-decouple, Faker | "Aquí están todas las librerías de Python que usamos" |
| `manage.py` | Punto de entrada de Django (migraciones, runserver, shell, test, etc.) | "Aquí ejecutamos comandos de Django" |
| `.env` | Variables de entorno: SECRET_KEY, DEBUG, ALLOWED_HOSTS, TRANSPORTE_API_BASE_URL, TRANSPORTE_API_TOKEN, TRANSPORTE_API_TIMEOUT | "Aquí guardamos configuraciones sensibles que no subimos a GitHub" |

---

## 7. Resumen rápido para la defensa

| Si el profesor pregunta... | Responde con este archivo |
|------------------------------|---------------------------|
| "¿Dónde está el código del panel de administración?" | `core/views.py`, `core/templates/admin.html`, `core/templates/base_panel.html` |
| "¿Dónde está la API REST?" | `api/views_v0.py`, `api/views_v1.py`, `api/serializers.py` |
| "¿Dónde está la autenticación JWT?" | `api/views_v0.py` (LoginView), `BeatPay_Virtual/settings.py` (SIMPLE_JWT) |
| "¿Dónde está la conexión a MySQL?" | `BeatPay_Virtual/settings.py` (sección DATABASES) |
| "¿Dónde está el frontend React?" | `frontend/src/` (App.tsx, pages/, components/, services/) |
| "¿Dónde están las pruebas?" | `core/tests.py` (23 pruebas formales) |
| "¿Dónde está el informe ORM?" | `core/views.py` (vista `reportes`), `core/templates/reportes.html` |
| "¿Dónde está la documentación de la API?" | `docs/API_INTERNA_V0.md`, `docs/API_INTEGRACION_V1.md` |
| "¿Dónde está la integración con Transporte?" | `api/services/integracion.py`, `docs/INTEGRACION_TRANSPORTE.md` |

---

## 8. Cómo ejecutar todo (resumen rápido)

```powershell
# 1. Activar entorno Python
.\venv\Scripts\Activate.ps1

# 2. Ejecutar migraciones
.\venv\Scripts\python.exe manage.py migrate

# 3. Crear superusuario
.\venv\Scripts\python.exe manage.py createsuperuser

# 4. Ejecutar Django
.\venv\Scripts\python.exe manage.py runserver

# 5. En otra terminal, ejecutar React (opcional)
cd frontend
npm install
npm run dev

# 6. Probar pruebas
.\venv\Scripts\python.exe manage.py test core
```

---

**Nota importante:** Para que la integración con Transporte funcione completamente, necesitas configurar las variables `TRANSPORTE_API_BASE_URL` y `TRANSPORTE_API_TOKEN` en el archivo `.env` con la información que te proporcione tu compañero (Bodega) o el profesor. Mientras tanto, el resto del sistema funciona normalmente sin esa integración.
