# Guía de Defensa — BeatPay Virtual (Evaluación 4)

## 1. Qué es BeatPay Virtual

BeatPay Virtual es una plataforma de pago digital que permite a los usuarios gestionar cuentas bancarias, tarjetas virtuales, movimientos y transferencias entre cuentas. Incluye:

- Un **panel de administración propio** (sin Django Admin como interfaz entregada)
- Una **API REST** con autenticación JWT para consumo por frontend
- Una **API de integración** para comunicación con otros sistemas (ej. Transporte)
- Un **frontend en React** (pendiente de completar)

---

## 2. Cómo funciona Django

Django es un framework de Python que sigue el patrón MTV (Modelo-Template-Vista):

- **Modelos (`core/models.py`):** Definen la estructura de la base de datos (Cliente, Banco, Cuenta, Tarjeta, InstrumentoFinanciero, Movimiento, Transaccion, Auditoria)
- **Vistas (`core/views.py`, `api/views_v0.py`, `api/views_v1.py`):** Contienen la lógica de negocio y procesan las peticiones HTTP
- **URLs (`core/urls.py`, `api/urls.py`):** Mapean URLs a vistas
- **Plantillas (`core/templates/`):** HTML para el panel de administración
- **Migraciones (`core/migrations/`):** Versionan los cambios en la base de datos

---

## 3. Qué hacen los modelos

| Modelo | Propósito |
|--------|-----------|
| `Cliente` | Titular de tarjetas. Puede tener o no un usuario de login |
| `Banco` | Institución financiera (interna o externa). BeatPay es el banco interno |
| `Cuenta` | Cuenta financiera vinculada a un usuario. Tiene presupuesto y solicitud de cupo |
| `Tarjeta` | Tarjeta virtual vinculada a un cliente y banco. Tiene saldo y estado |
| `InstrumentoFinanciero` | Representa una tarjeta como origen/destino de movimientos (interno o externo) |
| `Movimiento` | Transferencia de dinero entre dos instrumentos (origen y destino) |
| `Transaccion` | Registro de cargas y pagos en una cuenta |
| `Auditoria` | Registro de acciones realizadas por usuarios y sistema |

---

## 4. Cómo funciona Django REST Framework

DRF permite crear APIs REST basadas en Django:

- **Serializadores (`api/serializers.py`):** Convierten modelos de Django a JSON y viceversa. Validan los datos de entrada
- **Vistas (`api/views_v0.py`, `api/views_v1.py`):** Clases que heredan de `APIView` y manejan peticiones HTTP (GET, POST, PATCH)
- **Permisos (`api/permissions.py`):** Controlan quién puede acceder a cada endpoint (IsAuthenticated, EsStaffOCuentaPropia, EsSistemaExterno)
- **URLs (`api/urls.py`):** Mapean endpoints a vistas

Ejemplo de flujo:
1. Frontend envía POST a `/api/v0/auth/login/` con username y password
2. `LoginView` valida credenciales y devuelve tokens JWT (access y refresh)
3. Frontend guarda el token y lo envía en cabeceras posteriores: `Authorization: Bearer <token>`
4. DRF valida el token en cada petición y permite o deniega el acceso

---

## 5. Qué es JWT

**JWT (JSON Web Token)** es un estándar para autenticación sin estado (stateless):

- **Access token:** Token de corta vida (60 min) que se envía en cada petición para autenticar al usuario
- **Refresh token:** Token de larga vida (7 días) que se usa para obtener nuevos access tokens sin volver a hacer login
- **Flujo:** El cliente envía usuario y contraseña → Django valida y devuelve ambos tokens → El cliente guarda el access token y lo envía en la cabecera `Authorization: Bearer <token>` en cada petición → Cuando expira el access token, se usa el refresh token para obtener uno nuevo

---

## 6. Cómo se autentica un usuario

1. El usuario envía `username` y `password` a `POST /api/v0/auth/login/`
2. Django verifica las credenciales con `authenticate()`
3. Si son válidas, se generan dos tokens JWT: access (60 min) y refresh (7 días)
4. El cliente guarda ambos tokens (ej. en localStorage o memoria)
5. En peticiones posteriores, el cliente envía el access token en la cabecera `Authorization: Bearer <access_token>`
6. DRF valida el token y permite o deniega el acceso según los permisos de la vista
7. Cuando el access token expira, el cliente usa el refresh token para obtener uno nuevo

---

## 7. Diferencia entre `/api/v0/` y `/api/v1/`

| Aspecto | `/api/v0/` (Interna) | `/api/v1/` (Integración) |
|---------|----------------------|--------------------------|
| **Usuario** | Usuarios del sistema (clientes y staff) | Sistemas externos (Transporte, otros) |
| **Propósito** | Frontend React y panel de administración | Comunicación entre sistemas independientes |
| **Autenticación** | JWT de usuarios | JWT de sistemas (puede ser el mismo tipo de token) |
| **Endpoints** | CRUD completo de cuentas, tarjetas, movimientos, transferencias | Cuenta propia, saldo, transferencias, validación |
| **Ejemplo** | `GET /api/v0/cuentas/` | `GET /api/v1/cuentas/propia/` |

---

## 8. Cómo funciona el CRUD

### Crear (POST)
El frontend envía datos al endpoint correspondiente. El serializer valida los datos y, si son válidos, se crea el registro en la base de datos.

### Leer (GET)
El backend consulta la base de datos, serializa los resultados y los devuelve como JSON.

### Actualizar (PATCH/PUT)
El frontend envía los campos a actualizar. El serializer valida y actualiza solo los campos permitidos.

### Eliminar / Desactivar
En lugar de borrar físicamente, se usa desactivación lógica (`activo=False` o `is_active=False`). Esto preserva el historial y evita errores de integridad con movimientos registrados.

---

## 9. Cómo se registra una transferencia

1. El frontend envía `POST /api/v0/transferencias/` con `cuenta_origen`, `cuenta_destino`, `monto` y `descripcion`
2. Django valida que:
   - Ambas cuentas existan
   - Ambas cuentas estén activas (cliente activo)
   - Origen y destino sean distintas
   - El monto sea mayor que 0
   - El origen tenga saldo suficiente
   - La tarjeta de origen esté activa
3. Dentro de `transaction.atomic()`:
   - Se debita el saldo de la tarjeta origen
   - Se acredita el saldo de la tarjeta destino
   - Se crea un `Movimiento` con origen y destino
   - Se crean dos `Transaccion` (una de PAGO en origen, una de CARGA en destino)
4. Si algo falla, se deshacen todos los cambios (transacción atómica)
5. Se devuelve el estado de la transferencia como respuesta

---

## 10. Cómo se actualiza el saldo

El saldo no se guarda directamente en la cuenta. Se almacena en la `Tarjeta` vinculada al cliente:

1. Al hacer una transferencia, se resta el saldo de la tarjeta origen y se suma al saldo de la tarjeta destino
2. Las transacciones registran el saldo antes y después de cada operación
3. El endpoint `GET /api/v0/cuentas/<id>/saldo/` lee el saldo de la tarjeta asociada a la cuenta

---

## 11. Cómo se comunica Tarjeta con Transporte

1. Tarjeta es el **proveedor** de servicios en `/api/v1/`
2. Transporte es el **cliente** que consume esos servicios
3. Ambos se autentican con JWT Bearer Token
4. Tarjeta también puede ser **cliente** de Transporte (pendiente de información del compañero)

Flujo de una transferencia desde Tarjeta como proveedor:
1. Transporte envía `POST /api/v1/transferencias/` con su token JWT
2. BeatPay valida el token y los datos
3. BeatPay ejecuta la transferencia y devuelve el estado
4. Transporte recibe la respuesta y procesa el resultado

---

## 12. Cómo React obtiene los datos

El frontend React (pendiente de implementar) debe:

1. Hacer peticiones HTTP a los endpoints de `/api/v0/`
2. Enviar el token JWT en la cabecera `Authorization: Bearer <token>`
3. Procesar las respuestas JSON
4. Manejar errores (400, 401, 403, 404, 500)
5. Almacenar el token de forma segura (ej. en memoria o localStorage)
6. Renovar el token cuando expira usando el refresh token

---

## 13. Cómo probar los servicios publicados

### Desde el navegador o Postman

1. Iniciar sesión: `POST /api/v0/auth/login/` con `username` y `password`
2. Copiar el `access_token` de la respuesta
3. Enviar petición con cabecera: `Authorization: Bearer <access_token>`
4. Ejemplo: `GET /api/v0/cuentas/` para listar cuentas

### Desde Django shell

```powershell
.\venv\Scripts\python.exe manage.py shell
```

```python
from django.test import Client
from django.contrib.auth import get_user_model
User = get_user_model()
u = User.objects.get(username='juan')
# Crear cliente de prueba y hacer peticiones
```

---

## 14. Cómo demostrar los servicios consumidos

Para demostrar la integración con Transporte:

1. Configurar `TRANSPORTE_API_BASE_URL` y `TRANSPORTE_API_TOKEN` en `.env`
2. Usar `ClienteTransporte` para hacer peticiones a Transporte
3. Mostrar la respuesta en el frontend
4. Documentar en el Excel de integración qué servicios se consumen y para qué

---

## 15. Secuencia de demostración paso a paso

1. **Iniciar sesión:** Ir a `/login`, ingresar tu usuario administrador y su contraseña
2. **Ver panel de administración:** Ver resumen del sistema, emitir tarjeta, gestionar usuarios
3. **Probar API REST:** Usar Postman o similar para llamar a `/api/v0/auth/login/` y luego a `/api/v0/cuentas/`
4. **Probar transferencia:** Hacer una transferencia entre dos cuentas y verificar que los saldos se actualicen
5. **Probar API de integración:** Hacer `GET /api/v1/cuentas/propia/` con un token JWT
6. **Mostrar código:** Abrir `api/views_v0.py` y explicar las vistas principales
7. **Mostrar base de datos:** Abrir HeidiSQL y mostrar las tablas y datos

---

## 16. Preguntas frecuentes de la defensa

| Pregunta | Respuesta |
|----------|-----------|
| ¿Por qué no usaron Django Admin? | Porque la rúbrica exige un administrador propio, no el de Django |
| ¿Cómo protegen las contraseñas? | Con `create_user` de Django, que hashea las contraseñas |
| ¿Cómo protegen las vistas del panel? | Con `@login_required` y `@user_passes_test(es_staff)` |
| ¿Cómo protegen la API? | Con `IsAuthenticated` y `JWTAuthentication` de DRF |
| ¿Qué pasa si intentan transferir más saldo del que tienen? | Se rechaza con error 400 "Saldo insuficiente" |
| ¿Qué pasa si intentan transferir a la misma cuenta? | Se rechaza con error 400 "No se puede transferir a la misma cuenta" |
| ¿Cómo saben que un movimiento se aplicó correctamente? | Por la transacción atómica: si algo falla, se deshacen todos los cambios |
| ¿Cómo se comunican con Transporte? | Mediante la API `/api/v1/` con autenticación JWT Bearer Token |
