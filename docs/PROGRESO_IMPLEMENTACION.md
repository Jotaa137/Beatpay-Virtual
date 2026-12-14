# Progreso de Implementación — Evaluación 4 (BeatPay Virtual)

## Estado general
**Proyecto:** BeatPay Virtual (Sistema Tarjeta)
**Versión:** Evaluación 4 — API RESTful con JWT e integración con Transporte

Estados: `[ ]` Pendiente · `[~]` En desarrollo · `[x]` Implementado y probado · `[!]` Bloqueado por información externa

---

## Resumen de etapas

| Etapa | Descripción | Estado |
|-------|-------------|--------|
| E1 | Auditoría completa del proyecto | [x] |
| E2 | Preparación del backend (DRF, JWT, CORS) | [x] |
| E3 | API interna `/api/v0/` | [x] |
| E4 | Reglas de negocio financieras | [x] |
| E5 | API de integración `/api/v1/` | [x] |
| E6 | Tarjeta como cliente de Transporte | [!] Bloqueado por información externa |
| E7 | Frontend React | [x] |
| E8 | Excel de integración | [ ] Pendiente (depende de E6) |
| E9 | Pruebas automatizadas | [x] (core + api) |
| E10 | Documentación del proyecto | [x] |

---

## Correcciones aplicadas tras la revisión externa (14-12-2026)

| N.º | Problema detectado | Corrección aplicada |
|-----|--------------------|---------------------|
| B1 | La auditoría usaba campos inexistentes (`endpoint`, `metodo_http`) y el login daba 500 | `_log_auditoria` y `_log_auditoria_v1` ahora guardan esos datos dentro de `detalle`; se usa `core.Auditoria` real |
| B2 | `lucide-react ^2.90.0` no existía y `npm install` fallaba | Versión corregida a `^1.91.0` en `frontend/package.json` |
| B3 | 3 archivos React con errores de sintaxis (`Dashboard`, `Login`, `Tarjetas`) | Etiquetas corregidas (`</span>`, `</p>`) y ternario cerrado correctamente en `Login` |
| B4 | `AuthContext` llamaba `login(username, password)` con dos argumentos | Ahora llama `authService.login({ username, password })` |
| B5 | Dos rutas `"/"` en `App.tsx`: las rutas privadas nunca se mostraban | Una sola ruta raíz; las privadas se montan con `path="/*"` |
| B6 | `Transferencias.tsx` usaba la variable inexistente `cuenta` | Corregido a `c`; el destino ahora es un campo escribible con el número de cuenta |
| B7 | No se consume ningún servicio de Transporte | [!] Bloqueado: falta contrato/credenciales del compañero |
| S1 | Se podía transferir desde la cuenta de otra persona | La cuenta de origen ahora se busca con `user=request.user` |
| S2 | Las transferencias entrantes permitían "crear" dinero | Restringidas a sistemas externos + validación de `identificador_externo` único |
| S3 | El usuario decidía saldo y estado al crear una tarjeta | El servidor crea siempre con `saldo=0` y `estado='Activa'`, validando `tipo` |
| S4 | Se podía reasignar tarjeta y cambiar el propio presupuesto | `cliente`, `banco`, `tipo`, `presupuesto` y `solicitud_cupo` son de solo lectura |
| S5 | La API v1 no distinguía a un sistema externo de un cliente | `EsSistemaExterno` exige el grupo `sistemas_externos` y se aplica en todas las vistas v1 |
| S6 | Contraseñas de prueba publicadas y `.env` sin ignorar | Credenciales quitadas de la UI y docs; `.gitignore` incluye `.env`, `node_modules/` y `dist/`; se agregó `.env.example` |
| S7 | Tokens guardados en `localStorage` | Ahora se guardan en `sessionStorage` |
| A1 | Sin DELETE ni PUT en v0 y rutas con verbos (`/crear/`, `/actualizar/`) | Rutas RESTful con `GET/POST/PUT/PATCH/DELETE` sobre `/cuentas/` y `/tarjetas/` |
| A2 | Login incorrecto respondía 400 | Ahora responde 401 cuando las credenciales son inválidas |
| A3 | `auth/refresh/` apuntaba a `LogoutView` | `auth/refresh/` usa `TokenRefreshView`; el logout está en `auth/logout/` |
| A4 | Faltaba la app de blacklist de tokens | Agregada `rest_framework_simplejwt.token_blacklist` en `INSTALLED_APPS` |
| A5 | Código muerto (`MovimientoCrearView`, imports sin uso, `AuditoriaAPI` sin migración) | Eliminado; `api/models.py` quedó sin modelos y se borró `api/migrations` |
| A6 | `cuentas/propia` devolvía el id como `fecha_creacion` | Ahora devuelve la fecha real (o `null`) |
| A7 | No había pruebas de la API | Creado `api/tests.py` con pruebas de auth, transferencias, tarjetas e integración |

---

## Archivos nuevos de la Evaluación 4

- `api/views_v0.py`, `api/views_v1.py`, `api/serializers.py`, `api/permissions.py`, `api/urls.py`, `api/urls_v0.py`, `api/urls_v1.py`
- `api/services/integracion.py` (cliente HTTP para Transporte)
- `api/tests.py` (pruebas de la API)
- `frontend/` (React + TypeScript + Vite + Tailwind)
- `docs/ARQUITECTURA.md`, `docs/API_INTERNA_V0.md`, `docs/API_INTEGRACION_V1.md`, `docs/INTEGRACION_TRANSPORTE.md`, `docs/PRUEBAS.md`, `docs/GUIA_DEFENSA.md`, `docs/PASOS_PARA_PROBAR_Y_TESTEAR.md`, `docs/GUIA_ARCHIVOS_CREADOS.md`, `docs/AUDITORIA_PROYECTO.md`

## Archivos modificados

- `BeatPay_Virtual/settings.py` (DRF, JWT, blacklist, CORS, variables de entorno)
- `core/urls.py` (inclusión de `/api/v0/` y `/api/v1/`)
- `requirements.txt`, `README.md`, `.gitignore`

---

## Pendiente / bloqueado

| Elemento | Estado | Qué falta |
|----------|--------|-----------|
| Consumo de 3 servicios de Transporte | [!] | Contrato de endpoints, URL y credenciales de Music Pro Courier |
| Excel de integración | [ ] | Se completa cuando exista el contrato de Transporte |
| Pruebas de integración reales | [!] | Backend de Transporte disponible |
