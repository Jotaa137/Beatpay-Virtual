# Pruebas — BeatPay Virtual (Evaluación 4)

## 1. Pruebas del backend (Django)

### Cómo ejecutar

```powershell
.\venv\Scripts\Activate.ps1
.\venv\Scripts\python.exe manage.py test core
.\venv\Scripts\python.exe manage.py test api
```

### Pruebas implementadas (23 pruebas en core/tests.py)

| Clase | Prueba | Descripción |
|-------|--------|-------------|
| BeatPayAccesoTest | test_anonimo_redirige_a_login | Usuario anónimo redirige a login |
| BeatPayAccesoTest | test_cliente_no_staff_redirige_a_dashboard | Cliente no staff redirige a dashboard |
| BeatPayAccesoTest | test_staff_accede_al_panel | Staff accede al panel (200) |
| BeatPayClientesTest | test_crear_cliente_sin_user | Crear cliente sin User (administrativo) |
| BeatPayClientesTest | test_rechaza_rut_duplicado | Rechazar RUT duplicado |
| BeatPayClientesTest | test_rechaza_email_invalido | Rechazar email inválido |
| BeatPayClientesTest | test_desactivar_y_reactivar_cliente | Desactivar y reactivar cliente |
| BeatPayClientesTest | test_editar_cliente_actualiza_campos | Editar cliente actualiza campos |
| BeatPayBancosTest | test_crear_banco_externo | Crear banco externo |
| BeatPayBancosTest | test_rechaza_nombre_duplicado | Rechazar nombre duplicado |
| BeatPayBancosTest | test_rechaza_codigo_invalido | Rechazar código inválido |
| BeatPayBancosTest | test_beatpay_no_se_puede_desactivar | BEATPAY no se puede desactivar |
| BeatPayTarjetasTest | test_crear_tarjeta | Crear tarjeta |
| BeatPayTarjetasTest | test_no_desactivar_tarjeta_con_movimientos | No desactivar tarjeta con movimientos |
| BeatPayInstrumentosTest | test_crear_instrumento_interno | Crear instrumento interno |
| BeatPayInstrumentosTest | test_crear_instrumento_externo | Crear instrumento externo |
| BeatPayInstrumentosTest | test_no_desactivar_instrumento_con_movimientos | No desactivar instrumento con movimientos |
| BeatPayMovimientosTest | test_crear_movimiento_completado_aplica_saldo | Crear movimiento aplica débito/crédito |
| BeatPayMovimientosTest | test_no_crear_movimiento_saldo_insuficiente | Rechazar saldo insuficiente |
| BeatPayMovimientosTest | test_no_editar_movimiento_completado | No editar movimiento completado |
| BeatPayMovimientosTest | test_cambiar_estado_movimiento | Cambiar estado de movimiento |
| BeatPayEmitirCuentaTest | test_emitir_vincula_cliente_existente | Emitir cuenta vinculando cliente existente |
| BeatPayEmitirCuentaTest | test_usuario_emitido_puede_iniciar_sesion | Usuario emitido puede iniciar sesión |

### Pruebas de la API REST (pendiente de implementar)

Las pruebas de la API REST (`api/tests.py`) están pendientes de implementar. Deben cubrir:

- [ ] Login JWT funciona correctamente
- [ ] Endpoints protegidos rechazan solicitudes sin token
- [ ] Permisos funcionan correctamente
- [ ] CRUD de cuentas funciona
- [ ] CRUD de tarjetas funciona
- [ ] Transferencias actualizan saldos correctamente
- [ ] No se permiten saldos negativos
- [ ] Movimientos se registran correctamente
- [ ] Operaciones fallidas no modifican datos
- [ ] Endpoints externos devuelven JSON
- [ ] Manejo de errores 400, 401, 403, 404, 500

---

## 2. Pruebas de integración con Transporte

### Estado

**Bloqueado** — Pendiente de información del compañero Bodega y del PDF oficial de la Evaluación 4.

### Qué se debe probar (cuando esté disponible)

| Prueba | Descripción |
|--------|-------------|
| Autenticación ante Transporte | Tarjeta puede autenticarse con el token configurado |
| Consultar catálogo | Puede consultar el catálogo de Transporte |
| Consultar stock | Puede consultar el stock de Transporte |
| Tercer servicio | Puede utilizar un tercer servicio acordado |
| Procesar respuestas | Procesa correctamente las respuestas de Transporte |
| Controlar errores de conexión | Controla errores de conexión a Transporte |
| Controlar tokens inválidos | Controla tokens inválidos o expirados |
| Controlar respuestas inesperadas | Controla respuestas inesperadas de Transporte |
| No registrar duplicados | No registra operaciones duplicadas |

### Pruebas simuladas (mocks)

Si Transporte no está disponible, se deben crear pruebas unitarias con respuestas simuladas, claramente identificadas como tales. No declarar que la integración real funciona hasta haber probado contra el backend de Transporte.

---

## 3. Pruebas del frontend React

### Estado

**Pendiente** — Frontend por crear.

### Qué se debe probar

| Prueba | Descripción |
|--------|-------------|
| React inicia | La aplicación React inicia sin errores |
| Login funciona | El login con JWT funciona correctamente |
| Tokens se procesan | Los tokens se almacenan y envían correctamente |
| Rutas protegidas | Las rutas protegidas requieren autenticación |
| Datos reales | Se muestran datos reales del backend |
| CRUD funciona | Las operaciones CRUD funcionan |
| Errores del backend | Se muestran los errores del backend correctamente |
| Validación de formularios | Los formularios validan los datos |
| Botones funcionan | Los botones ejecutan las operaciones correspondientes |
| Sin errores en consola | No existen errores importantes en consola |
| Build de producción | El build de producción finaliza correctamente |

---

## 4. Reglas de prueba

1. No considerar un módulo terminado solo porque el código no muestra errores de sintaxis
2. Ejecutar pruebas reales contra la base de datos MySQL
3. No declarar que la integración con Transporte funciona hasta haber probado contra el backend real
4. Las pruebas simuladas deben estar claramente identificadas como tales
5. No ocultar errores mediante bloques try/except demasiado generales
