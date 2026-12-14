"""
Genera la documentación Excel de la Evaluación 4 para BeatPay Virtual.

Archivos que crea en docs/:
  a) E4_Documentacion_API_v0_BeatPay.xlsx
       - 'Endpoints API v0'  : todos los endpoints de api/urls_v0.py
       - 'Pruebas de error v0': casos 400/401/403/404 ejecutados
  b) E4_Documentacion_Integracion_API_v1_BeatPay.xlsx
       - 'Servicios Proveedor (v1)'  : 6 endpoints que BeatPay expone (api/urls_v1.py)
       - 'Servicios Cliente (Bodega)': 4 servicios que BeatPay consume de MusicPro Bodega
       - 'Bitácora de Auditoría'     : registros reales de core.Auditoria (entrantes y salientes)

Cómo obtiene los datos:
  1. Inicializa Django (BeatPay_Virtual.settings) y lee las rutas reales de
     api/urls_v0.py y api/urls_v1.py (método HTTP y permisos de cada vista).
  2. Ejecuta cada endpoint con el cliente de pruebas de DRF (APIClient) usando
     usuarios temporales. Todo ocurre dentro de una transacción que se revierte
     (rollback): nada de lo ejecutado queda guardado en la base de datos.
  3. La bitácora se lee con Auditoria.objects.all().order_by('-fecha') DESPUÉS del
     rollback, o sea, solo registros reales. Se ocultan números de tarjeta,
     tokens JWT y cualquier clave.
  4. Con --en-vivo, si MusicPro Bodega está escuchando en BODEGA_API_BASE_URL,
     antes de exportar se hace una consulta REAL de catálogo y de stock (estas
     llamadas sí quedan en la bitácora). No se envían solicitudes POST a la bodega.

Uso (desde la raíz del proyecto, con el venv activo):
    python docs/generar_documentacion.py
    python docs/generar_documentacion.py --en-vivo
"""
import argparse
import json
import logging
import os
import re
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BeatPay_Virtual.settings')

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth.models import Group, User  # noqa: E402
from django.db import transaction  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402
from django.utils import timezone  # noqa: E402
from django.urls import URLPattern  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

from api import urls_v0, urls_v1  # noqa: E402
from api.services.cliente_bodega import MENSAJES_HTTP, ClienteBodegaMusicPro  # noqa: E402
from core.models import (  # noqa: E402
    Auditoria, Banco, Cliente, Cuenta, InstrumentoFinanciero, Tarjeta,
)

logging.getLogger('django.request').setLevel(logging.ERROR)  # sin avisos 4xx en consola
setup_test_environment()  # permite el host "testserver" del cliente de pruebas

CARPETA_DOCS = RAIZ / 'docs'
ARCHIVO_V0 = CARPETA_DOCS / 'E4_Documentacion_API_v0_BeatPay.xlsx'
ARCHIVO_V1 = CARPETA_DOCS / 'E4_Documentacion_Integracion_API_v1_BeatPay.xlsx'
BASE_BEATPAY = 'http://127.0.0.1:8001'   # BeatPay corre en 8001 (MusicPro usa 8000)
CLAVE_TEMPORAL = 'DocTemporal2026!'      # solo existe dentro del rollback

# Acciones que registran las vistas /api/v1/ (llamadas ENTRANTES de otros sistemas)
ACCIONES_V1 = {'consultar_cuenta_propia', 'consultar_saldo_propio',
               'transferencia_externa', 'transferencia_entrante'}


# =============================================================================
# Utilidades de texto
# =============================================================================

def a_texto(datos, max_items=2):
    """JSON legible; las listas largas se recortan para que la celda sea manejable."""
    if datos is None or datos == '':
        return '(sin cuerpo)'

    def recortar(valor):
        if isinstance(valor, list) and len(valor) > max_items:
            return [recortar(v) for v in valor[:max_items]] + [f'... ({len(valor)} elementos en total)']
        if isinstance(valor, dict):
            return {k: recortar(v) for k, v in valor.items()}
        return valor

    texto = json.dumps(recortar(datos), ensure_ascii=False, indent=2, default=str)
    return ocultar_secretos(texto.replace('http://testserver', BASE_BEATPAY))


def ocultar_secretos(texto):
    """Nunca exportar tokens completos, claves ni números de tarjeta completos."""
    texto = str(texto)
    # Pares clave=valor o "clave": "valor" con datos sensibles (password, clave, token...)
    texto = re.sub(r'(?i)("?(?:password|clave|contraseña|secret|token)"?\s*[:=]\s*)("[^"]*"|[^\s,\[\]{}]+)',
                   r'\1"***"', texto)
    # Tokens JWT sueltos (tres bloques base64 separados por punto, empiezan con eyJ)
    texto = re.sub(r'eyJ[\w-]+\.[\w-]+\.[\w-]+', lambda m: m.group(0)[:12] + '...[token oculto]', texto)
    # Encabezado Authorization: Bearer <token>
    texto = re.sub(r'(Bearer\s+)\S+', r'\1[token oculto]', texto)
    # Números de tarjeta de 16 dígitos: se deja visible solo los 4 últimos
    texto = re.sub(r'\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?(\d{4})\b', r'**** **** **** \1', texto)
    return texto


def tokens_cortos(datos):
    """Los JWT de la respuesta de login se muestran recortados."""
    copia = dict(datos)
    for clave in ('access', 'refresh'):
        if clave in copia:
            copia[clave] = str(copia[clave])[:12] + '...[token oculto]'
    return copia


def datos_de(respuesta):
    return getattr(respuesta, 'data', None)


# =============================================================================
# Inspección de rutas reales (api/urls_v0.py y api/urls_v1.py)
# =============================================================================

def rutas_de(modulo_urls, prefijo):
    """Devuelve [(ruta, metodo, vista, permisos)] leyendo los urlpatterns reales."""
    filas = []
    for patron in modulo_urls.urlpatterns:
        if not isinstance(patron, URLPattern):
            continue
        vista = patron.callback.view_class
        ruta = prefijo + str(patron.pattern).replace('<int:pk>', '<id>')
        permisos = [p.__name__ for p in getattr(vista, 'permission_classes', [])]
        for metodo in ('get', 'post', 'put', 'patch', 'delete'):
            if hasattr(vista, metodo):
                filas.append((ruta, metodo.upper(), vista.__name__, permisos))
    return filas


def texto_autenticacion(permisos):
    if not permisos:
        return 'Pública (sin token)'
    if 'EsSistemaExterno' in permisos:
        return 'JWT Bearer + grupo sistemas_externos'
    return 'JWT Bearer (' + ', '.join(permisos) + ')'


# =============================================================================
# Datos temporales (solo existen dentro del rollback)
# =============================================================================

def crear_usuario_temporal(username, saldo, staff=False, con_cuenta=True):
    banco, _ = Banco.objects.get_or_create(codigo='BEATPAY', defaults={'nombre': 'BeatPay', 'es_interno': True})
    user = User.objects.create_user(username=username, password=CLAVE_TEMPORAL, is_staff=staff)
    cliente = Cliente.objects.create(user=user, nombre=username, apellido='Documentación')
    cuenta = Cuenta.objects.create(user=user) if con_cuenta else None
    tarjeta = Tarjeta.objects.create(cliente=cliente, banco=banco, saldo=saldo, estado='Activa')
    InstrumentoFinanciero.objects.create(tipo='INTERNO', banco=banco, tarjeta=tarjeta,
                                         titular=str(cliente), alias=f'Tarjeta {tarjeta.numero[-4:]}')
    return user, cuenta, tarjeta


def cliente_api(username):
    api = APIClient()
    r = api.post('/api/v0/auth/login/', {'username': username, 'password': CLAVE_TEMPORAL}, format='json')
    api.credentials(HTTP_AUTHORIZATION='Bearer ' + r.data['access'])
    return api, r.data


# =============================================================================
# API v0: ejecución real de cada endpoint
# =============================================================================

def capturar_v0():
    """Ejecuta /api/v0/ y devuelve (resultados_por_endpoint, filas_errores)."""
    _, cuenta_a, tarjeta_a = crear_usuario_temporal('doc_cliente', 50000)
    _, cuenta_b, _ = crear_usuario_temporal('doc_destino', 10000)
    crear_usuario_temporal('doc_staff', 0, staff=True)
    crear_usuario_temporal('doc_sin_cuenta', 0, con_cuenta=False)
    banco = Banco.objects.get(codigo='BEATPAY')

    anonimo = APIClient()
    cli, tokens = cliente_api('doc_cliente')
    staff, _ = cliente_api('doc_staff')
    sin_cuenta, _ = cliente_api('doc_sin_cuenta')

    r = {}  # (ruta, metodo) -> (payload, respuesta)

    def guardar(ruta, metodo, payload, respuesta):
        r[(ruta, metodo)] = (payload, respuesta)

    # --- Autenticación JWT ---
    datos_login = {'username': 'doc_cliente', 'password': '********'}
    guardar('/api/v0/auth/login/', 'POST', datos_login, anonimo.post(
        '/api/v0/auth/login/', {'username': 'doc_cliente', 'password': CLAVE_TEMPORAL}, format='json'))
    guardar('/api/v0/auth/refresh/', 'POST', {'refresh': '<refresh_token>'},
            anonimo.post('/api/v0/auth/refresh/', {'refresh': tokens['refresh']}, format='json'))
    guardar('/api/v0/auth/me/', 'GET', None, cli.get('/api/v0/auth/me/'))

    # --- Cuentas ---
    guardar('/api/v0/cuentas/', 'GET', None, cli.get('/api/v0/cuentas/'))
    nueva = sin_cuenta.post('/api/v0/cuentas/', {}, format='json')
    guardar('/api/v0/cuentas/', 'POST', {}, nueva)
    guardar('/api/v0/cuentas/<id>/', 'GET', None, cli.get(f'/api/v0/cuentas/{cuenta_a.id}/'))
    guardar('/api/v0/cuentas/<id>/', 'PUT', {}, cli.put(f'/api/v0/cuentas/{cuenta_a.id}/', {}, format='json'))
    guardar('/api/v0/cuentas/<id>/', 'PATCH', {}, cli.patch(f'/api/v0/cuentas/{cuenta_a.id}/', {}, format='json'))
    guardar('/api/v0/cuentas/<id>/saldo/', 'GET', None, cli.get(f'/api/v0/cuentas/{cuenta_a.id}/saldo/'))

    # --- Transferencias (antes de movimientos/transacciones para tener datos) ---
    datos_transf = {'cuenta_origen': cuenta_a.id, 'cuenta_destino': cuenta_b.id,
                    'monto': 5000, 'descripcion': 'Pago de documentación'}
    transf = cli.post('/api/v0/transferencias/', datos_transf, format='json')
    guardar('/api/v0/transferencias/', 'POST', datos_transf, transf)
    id_mov = transf.data.get('id') if transf.status_code == 201 else 0
    guardar('/api/v0/transferencias/<id>/estado/', 'GET', None, cli.get(f'/api/v0/transferencias/{id_mov}/estado/'))
    guardar('/api/v0/cuentas/<id>/movimientos/', 'GET', None, cli.get(f'/api/v0/cuentas/{cuenta_a.id}/movimientos/'))

    # --- Tarjetas ---
    guardar('/api/v0/tarjetas/', 'GET', None, cli.get('/api/v0/tarjetas/'))
    datos_tarjeta = {'banco': banco.id, 'tipo': 'Visa'}
    nueva_t = cli.post('/api/v0/tarjetas/', datos_tarjeta, format='json')
    guardar('/api/v0/tarjetas/', 'POST', datos_tarjeta, nueva_t)
    id_t = nueva_t.data.get('id', 0)
    guardar('/api/v0/tarjetas/<id>/', 'GET', None, cli.get(f'/api/v0/tarjetas/{id_t}/'))
    datos_put_t = {'estado': 'Activa', 'fecha_vencimiento': '2030-12-31'}
    guardar('/api/v0/tarjetas/<id>/', 'PUT', datos_put_t, cli.put(f'/api/v0/tarjetas/{id_t}/', datos_put_t, format='json'))
    datos_patch_t = {'fecha_vencimiento': '2031-06-30'}
    guardar('/api/v0/tarjetas/<id>/', 'PATCH', datos_patch_t, cli.patch(f'/api/v0/tarjetas/{id_t}/', datos_patch_t, format='json'))
    guardar('/api/v0/tarjetas/<id>/bloquear/', 'POST', {}, cli.post(f'/api/v0/tarjetas/{id_t}/bloquear/', {}, format='json'))
    guardar('/api/v0/tarjetas/<id>/activar/', 'POST', {}, cli.post(f'/api/v0/tarjetas/{id_t}/activar/', {}, format='json'))
    guardar('/api/v0/tarjetas/<id>/', 'DELETE', None, cli.delete(f'/api/v0/tarjetas/{id_t}/'))

    # --- Movimientos, transacciones, instrumentos ---
    guardar('/api/v0/movimientos/', 'GET', None, cli.get('/api/v0/movimientos/'))
    guardar('/api/v0/movimientos/<id>/', 'GET', None, cli.get(f'/api/v0/movimientos/{id_mov}/'))
    transacciones = cli.get('/api/v0/transacciones/')
    guardar('/api/v0/transacciones/', 'GET', None, transacciones)
    lista_tx = transacciones.data if isinstance(transacciones.data, list) else transacciones.data.get('results', [])
    id_tx = lista_tx[0]['id'] if lista_tx else 0
    guardar('/api/v0/transacciones/<id>/', 'GET', None, cli.get(f'/api/v0/transacciones/{id_tx}/'))
    guardar('/api/v0/instrumentos/', 'GET', None, cli.get('/api/v0/instrumentos/'))

    # --- Clientes (solo staff) ---
    guardar('/api/v0/clientes/', 'GET', None, staff.get('/api/v0/clientes/'))
    id_cliente = tarjeta_a.cliente_id
    guardar('/api/v0/clientes/<id>/', 'GET', None, staff.get(f'/api/v0/clientes/{id_cliente}/'))

    # --- Eliminar cuenta recién creada (sin transacciones) ---
    id_nueva = nueva.data.get('id', 0) if nueva.status_code == 201 else 0
    guardar('/api/v0/cuentas/<id>/', 'DELETE', None, sin_cuenta.delete(f'/api/v0/cuentas/{id_nueva}/'))

    # --- Logout al final (invalida el refresh) ---
    guardar('/api/v0/auth/logout/', 'POST', {'refresh': '<refresh_token>'},
            cli.post('/api/v0/auth/logout/', {'refresh': tokens['refresh']}, format='json'))

    # --- Pruebas de error ---
    errores = []

    def error(caso, metodo, ruta, solicitud, esperado, respuesta):
        errores.append([len(errores) + 1, caso, metodo, ruta, a_texto(solicitud), esperado,
                        respuesta.status_code, a_texto(datos_de(respuesta)),
                        'OK' if respuesta.status_code == esperado else 'REVISAR'])

    error('Login con clave incorrecta', 'POST', '/api/v0/auth/login/',
          {'username': 'doc_cliente', 'password': '********'}, 401,
          anonimo.post('/api/v0/auth/login/', {'username': 'doc_cliente', 'password': 'mala'}, format='json'))
    error('Login sin password', 'POST', '/api/v0/auth/login/', {'username': 'doc_cliente'}, 400,
          anonimo.post('/api/v0/auth/login/', {'username': 'doc_cliente'}, format='json'))
    error('Endpoint sin token', 'GET', '/api/v0/cuentas/', None, 401, anonimo.get('/api/v0/cuentas/'))
    error('Clientes con usuario no staff', 'GET', '/api/v0/clientes/', None, 403, cli.get('/api/v0/clientes/'))
    error('Tarjeta inexistente', 'GET', '/api/v0/tarjetas/999999/', None, 404, cli.get('/api/v0/tarjetas/999999/'))
    error('Cuenta inexistente', 'GET', '/api/v0/cuentas/999999/', None, 404, cli.get('/api/v0/cuentas/999999/'))
    datos_sin_saldo = dict(datos_transf, monto=999999999)
    error('Transferencia sin saldo suficiente', 'POST', '/api/v0/transferencias/', datos_sin_saldo, 400,
          cli.post('/api/v0/transferencias/', datos_sin_saldo, format='json'))
    datos_misma = dict(datos_transf, cuenta_destino=cuenta_a.id)
    error('Transferencia a la misma cuenta', 'POST', '/api/v0/transferencias/', datos_misma, 400,
          cli.post('/api/v0/transferencias/', datos_misma, format='json'))
    datos_ajena = dict(datos_transf, cuenta_origen=cuenta_b.id, cuenta_destino=cuenta_a.id)
    error('Transferencia desde cuenta ajena', 'POST', '/api/v0/transferencias/', datos_ajena, 404,
          cli.post('/api/v0/transferencias/', datos_ajena, format='json'))
    error('Tarjeta con tipo inválido', 'POST', '/api/v0/tarjetas/', {'banco': banco.id, 'tipo': 'NoExiste'}, 400,
          cli.post('/api/v0/tarjetas/', {'banco': banco.id, 'tipo': 'NoExiste'}, format='json'))
    return r, errores


# Descripción y respuestas esperadas de cada endpoint v0
INFO_V0 = {
    ('/api/v0/auth/login/', 'POST'): ('Autenticación JWT', 'Iniciar sesión: entrega access y refresh', '200 OK | 400 datos incompletos | 401 credenciales inválidas'),
    ('/api/v0/auth/refresh/', 'POST'): ('Autenticación JWT', 'Renovar el token access', '200 OK | 401 refresh inválido o vencido'),
    ('/api/v0/auth/logout/', 'POST'): ('Autenticación JWT', 'Cerrar sesión (refresh a lista negra)', '200 OK | 401 sin token'),
    ('/api/v0/auth/me/', 'GET'): ('Autenticación JWT', 'Usuario autenticado', '200 OK | 401 sin token'),
    ('/api/v0/cuentas/', 'GET'): ('Cuentas', 'Listar cuentas del usuario', '200 OK | 401 sin token'),
    ('/api/v0/cuentas/', 'POST'): ('Cuentas', 'Crear la cuenta del usuario', '201 Created | 400 ya tiene cuenta | 401'),
    ('/api/v0/cuentas/<id>/', 'GET'): ('Cuentas', 'Detalle de cuenta', '200 OK | 401 | 403 cuenta ajena | 404'),
    ('/api/v0/cuentas/<id>/', 'PUT'): ('Cuentas', 'Actualizar cuenta (campos financieros de solo lectura)', '200 OK | 400 | 401 | 403 | 404'),
    ('/api/v0/cuentas/<id>/', 'PATCH'): ('Cuentas', 'Actualizar parcialmente la cuenta', '200 OK | 400 | 401 | 403 | 404'),
    ('/api/v0/cuentas/<id>/', 'DELETE'): ('Cuentas', 'Eliminar cuenta sin transacciones', '204 No Content | 400 tiene transacciones | 401 | 403 | 404'),
    ('/api/v0/cuentas/<id>/saldo/', 'GET'): ('Cuentas', 'Saldo disponible de la cuenta', '200 OK | 401 | 403 | 404'),
    ('/api/v0/cuentas/<id>/movimientos/', 'GET'): ('Cuentas', 'Movimientos de la cuenta', '200 OK | 401 | 403 | 404'),
    ('/api/v0/tarjetas/', 'GET'): ('Tarjetas', 'Listar tarjetas del usuario', '200 OK | 401'),
    ('/api/v0/tarjetas/', 'POST'): ('Tarjetas', 'Crear tarjeta (saldo 0 y estado Activa forzados)', '201 Created | 400 banco o tipo inválido | 401'),
    ('/api/v0/tarjetas/<id>/', 'GET'): ('Tarjetas', 'Detalle de tarjeta', '200 OK | 401 | 403 | 404'),
    ('/api/v0/tarjetas/<id>/', 'PUT'): ('Tarjetas', 'Actualizar tarjeta', '200 OK | 400 | 401 | 403 | 404'),
    ('/api/v0/tarjetas/<id>/', 'PATCH'): ('Tarjetas', 'Actualizar parcialmente la tarjeta', '200 OK | 400 | 401 | 403 | 404'),
    ('/api/v0/tarjetas/<id>/', 'DELETE'): ('Tarjetas', 'Eliminar tarjeta (si tiene movimientos se desactiva)', '204 No Content | 200 desactivada | 401 | 403 | 404'),
    ('/api/v0/tarjetas/<id>/bloquear/', 'POST'): ('Tarjetas', 'Bloquear tarjeta', '200 OK | 401 | 403 | 404'),
    ('/api/v0/tarjetas/<id>/activar/', 'POST'): ('Tarjetas', 'Activar tarjeta', '200 OK | 401 | 403 | 404'),
    ('/api/v0/movimientos/', 'GET'): ('Movimientos', 'Listar movimientos del usuario', '200 OK | 401'),
    ('/api/v0/movimientos/<id>/', 'GET'): ('Movimientos', 'Detalle de movimiento', '200 OK | 401 | 403 | 404'),
    ('/api/v0/transacciones/', 'GET'): ('Transacciones', 'Listar transacciones del usuario', '200 OK | 401'),
    ('/api/v0/transacciones/<id>/', 'GET'): ('Transacciones', 'Detalle de transacción', '200 OK | 401 | 403 | 404'),
    ('/api/v0/transferencias/', 'POST'): ('Transferencias', 'Crear transferencia atómica entre cuentas', '201 Created | 400 saldo/monto/misma cuenta | 401 | 404 cuenta'),
    ('/api/v0/transferencias/<id>/estado/', 'GET'): ('Transferencias', 'Estado de una transferencia', '200 OK | 401 | 403 | 404'),
    ('/api/v0/instrumentos/', 'GET'): ('Instrumentos', 'Listar instrumentos financieros', '200 OK | 401'),
    ('/api/v0/clientes/', 'GET'): ('Clientes', 'Listar clientes (solo staff)', '200 OK | 401 | 403 no staff'),
    ('/api/v0/clientes/<id>/', 'GET'): ('Clientes', 'Detalle de cliente (staff o dueño)', '200 OK | 401 | 403 | 404'),
}


def filas_endpoints_v0(resultados):
    filas = []
    for ruta, metodo, vista, permisos in rutas_de(urls_v0, '/api/v0/'):
        grupo, descripcion, esperadas = INFO_V0.get((ruta, metodo), ('Otros', '(sin descripción)', '-'))
        payload, respuesta = resultados.get((ruta, metodo), (None, None))
        if respuesta is None:
            obtenido, cuerpo, estado = '-', '(no ejecutado)', 'SIN PRUEBA'
        else:
            obtenido = respuesta.status_code
            datos = datos_de(respuesta)
            if ruta == '/api/v0/auth/login/' and isinstance(datos, dict):
                datos = tokens_cortos(datos)
            cuerpo = a_texto(datos)
            estado = 'OK' if obtenido in (200, 201, 204) else 'REVISAR'
        filas.append([len(filas) + 1, grupo, metodo, ruta, vista, texto_autenticacion(permisos),
                      descripcion, a_texto(payload) if payload is not None else '(sin cuerpo)',
                      esperadas, obtenido, cuerpo, estado])
    return filas


# =============================================================================
# API v1 rol Proveedor: respuestas reales de BeatPay
# =============================================================================

INFO_V1 = {
    '/api/v1/cuentas/propia/': 'Cuenta financiera del sistema que consulta',
    '/api/v1/cuentas/propia/saldo/': 'Saldo disponible de la cuenta del sistema',
    '/api/v1/transferencias/': 'Registrar transferencia (pago de productos/servicios a otra cuenta)',
    '/api/v1/cuentas/validacion/': 'Validar si una cuenta existe y está activa (?id=)',
    '/api/v1/transferencias/entrantes/': 'Recibir transferencia entrante desde otro sistema',
    '/api/v1/transferencias/<id>/estado/': 'Estado de una transferencia',
}
ERRORES_V1 = {
    '/api/v1/cuentas/propia/': '401 sin token | 403 no es sistema externo | 404 sin cuenta',
    '/api/v1/cuentas/propia/saldo/': '401 | 403 | 404 sin cuenta',
    '/api/v1/transferencias/': '400 datos/saldo/tarjeta inactiva | 401 | 403 | 404 cuenta',
    '/api/v1/cuentas/validacion/': '400 falta id | 401 | 403 | 404 no existe',
    '/api/v1/transferencias/entrantes/': '400 datos o identificador repetido | 401 | 403 | 404 cuenta',
    '/api/v1/transferencias/<id>/estado/': '401 | 403 transferencia ajena | 404',
}


def capturar_v1_proveedor():
    sistema, cuenta_sis, _ = crear_usuario_temporal('doc_sistema_externo', 500000)
    sistema.groups.add(Group.objects.get_or_create(name='sistemas_externos')[0])
    _, cuenta_dest, _ = crear_usuario_temporal('doc_destino_v1', 0)
    crear_usuario_temporal('doc_normal_v1', 0)
    api, _ = cliente_api('doc_sistema_externo')
    normal, _ = cliente_api('doc_normal_v1')

    r = {}
    r['/api/v1/cuentas/propia/'] = ('GET', None, api.get('/api/v1/cuentas/propia/'))
    r['/api/v1/cuentas/propia/saldo/'] = ('GET', None, api.get('/api/v1/cuentas/propia/saldo/'))
    datos_t = {'cuenta_origen': cuenta_sis.id, 'cuenta_destino': cuenta_dest.id, 'monto': 10000,
               'descripcion': 'Pago pedido MusicPro', 'identificador_externo': 'MP-ORD-0001'}
    transf = api.post('/api/v1/transferencias/', datos_t, format='json')
    r['/api/v1/transferencias/'] = ('POST', datos_t, transf)
    r['/api/v1/cuentas/validacion/'] = ('GET', {'query': f'?id={cuenta_dest.id}'},
                                        api.get('/api/v1/cuentas/validacion/', {'id': cuenta_dest.id}))
    datos_e = {'cuenta_destino': cuenta_dest.id, 'monto': 2500,
               'descripcion': 'Abono desde MusicPro', 'identificador_externo': 'MP-ABONO-0001'}
    r['/api/v1/transferencias/entrantes/'] = ('POST', datos_e, api.post('/api/v1/transferencias/entrantes/', datos_e, format='json'))
    id_mov = transf.data.get('id', 0) if transf.status_code == 201 else 0
    r['/api/v1/transferencias/<id>/estado/'] = ('GET', None, api.get(f'/api/v1/transferencias/{id_mov}/estado/'))

    prueba_403 = normal.get('/api/v1/cuentas/propia/').status_code
    prueba_401 = APIClient().get('/api/v1/cuentas/propia/').status_code

    filas = []
    for ruta, metodo, vista, permisos in rutas_de(urls_v1, '/api/v1/'):
        _, solicitud, respuesta = r.get(ruta, (metodo, None, None))
        filas.append([
            len(filas) + 1, metodo, ruta, vista, ' + '.join(permisos), INFO_V1.get(ruta, ''),
            a_texto(solicitud) if solicitud is not None else '(sin cuerpo)',
            respuesta.status_code if respuesta is not None else '-',
            a_texto(datos_de(respuesta)) if respuesta is not None else '(no ejecutado)',
            ERRORES_V1.get(ruta, ''),
            'OK' if respuesta is not None and respuesta.status_code in (200, 201) else 'REVISAR',
        ])
    nota = (f'Control de acceso verificado: sin token -> {prueba_401}, '
            f'usuario fuera de sistemas_externos -> {prueba_403}.')
    return filas, nota


# =============================================================================
# API v1 rol Cliente: servicios consumidos de MusicPro Bodega
# =============================================================================

def bodega_escuchando():
    url = urlparse(settings.BODEGA_API_BASE_URL)
    try:
        with socket.create_connection((url.hostname, url.port or 80), timeout=2):
            return True
    except OSError:
        return False


def consulta_en_vivo():
    """Consulta REAL de catálogo y stock (quedan registradas en Auditoria)."""
    cliente = ClienteBodegaMusicPro(usuario_beatpay='generador_docs')
    catalogo = cliente.listar_productos(limite=3)
    stock = cliente.consultar_stock('SKU-GTR-001')
    return {'productos': catalogo, 'stock': stock}


def texto_resultado(resultado):
    if resultado is None:
        return 'No ejecutado (use --en-vivo con MusicPro Bodega encendido)'
    estado = resultado['status'] if resultado['status'] is not None else 'SIN RESPUESTA'
    texto = f'HTTP {estado}'
    if resultado['error']:
        texto += f" - {resultado['error']}"
    return texto + '\n' + a_texto(resultado['datos'])


def filas_cliente_bodega(en_vivo):
    base = settings.BODEGA_API_BASE_URL.rstrip('/')
    errores_comunes = '\n'.join(f'{codigo}: {msg}' for codigo, msg in MENSAJES_HTTP.items())
    red = ('502 / sin respuesta: bodega apagada o caída de red (ConnectionError/Timeout de requests). '
           'El cliente devuelve ok=False, se audita como "-> RED" y el panel muestra el mensaje; '
           'BeatPay nunca responde 500.')
    vivo = en_vivo or {}
    filas = [
        [1, 'POST', f'{base}/api/v0/auth/login/', 'autenticar()', 'Sin token (público)',
         a_texto({'username': settings.BODEGA_API_USER, 'password': '********'}),
         a_texto({'access': 'eyJhbGciOi...[token oculto]', 'refresh': 'eyJhbGciOi...[token oculto]'}),
         'Se ejecuta automáticamente antes de cada servicio (ver bitácora: bodega_login)',
         '401: credenciales inválidas (corta la consulta)\n' + red],
        [2, 'GET', f'{base}/api/v1/productos/?limit=25', 'listar_productos()', 'JWT Bearer',
         '(sin cuerpo) parámetros: limit, sku, nombre',
         a_texto([{'id': 1, 'sku': 'SKU-GTR-001', 'nombre': 'Guitarra eléctrica', 'categoria': 'Guitarras',
                   'precio': '500000', 'stock_actual': 4, 'disponible': True}]),
         texto_resultado(vivo.get('productos')), errores_comunes + '\n' + red],
        [3, 'GET', f'{base}/api/v1/productos/stock/?sku=SKU-GTR-001', 'consultar_stock(sku)', 'JWT Bearer',
         '(sin cuerpo) parámetro: sku',
         a_texto({'sku': 'SKU-GTR-001', 'nombre': 'Guitarra eléctrica', 'stock_actual': 4, 'disponible': True}),
         texto_resultado(vivo.get('stock')), errores_comunes + '\n' + red],
        [4, 'POST', f'{base}/api/v1/solicitudes-productos/', 'crear_solicitud(ref, sku, cantidad, sucursal)',
         'JWT Bearer',
         a_texto({'sistema_origen': 'BeatPay', 'referencia_externa': 'BP-XXXXXXXXXX',
                  'sucursal_codigo': 'SUC-01', 'items': [{'sku': 'SKU-GTR-001', 'cantidad': 1}]}),
         a_texto({'id': 1, 'estado': 'PENDIENTE', 'referencia_externa': 'BP-XXXXXXXXXX',
                  'items': [{'sku': 'SKU-GTR-001', 'cantidad': 1}]}),
         'No se ejecuta en --en-vivo (crea una orden real en la bodega). Usar el panel /panel/bodega.',
         errores_comunes + '\n409: la bodega guarda la referencia en numero_guia; repetirla da conflicto.\n' + red],
    ]
    return filas


# =============================================================================
# Bitácora de auditoría (registros reales)
# =============================================================================

def filas_bitacora():
    sistemas = set(User.objects.filter(groups__name='sistemas_externos').values_list('username', flat=True))
    filas = []
    for a in Auditoria.objects.all().order_by('-fecha').iterator():
        if a.accion.startswith('bodega_'):
            tipo = 'Saliente (BeatPay -> MusicPro)'
        elif a.accion in ACCIONES_V1 or a.usuario in sistemas:
            tipo = 'Entrante (sistema externo -> BeatPay)'
        else:
            continue  # acciones internas del panel/frontend no son de integración
        detalle = ocultar_secretos(a.detalle)
        endpoint = re.search(r'(GET|POST|PUT|PATCH|DELETE)\s+(\S+)', detalle)
        codigo = re.search(r'->\s*(\d{3}|RED)', detalle)
        if codigo:
            resultado = 'OK' if codigo.group(1).startswith('2') else f'Error ({codigo.group(1)})'
            resultado += f' - HTTP {codigo.group(1)}' if codigo.group(1) != 'RED' else ' - sin respuesta'
        else:
            resultado = 'OK (la vista registra solo operaciones exitosas)'
        filas.append([a.id, timezone.localtime(a.fecha).strftime('%d-%m-%Y %H:%M:%S'), a.usuario, a.accion, tipo,
                      endpoint.group(0) if endpoint else '-', detalle, resultado])
    return filas


# =============================================================================
# Formato Excel
# =============================================================================

AZUL = PatternFill('solid', fgColor='1E3A8A')
VERDE = PatternFill('solid', fgColor='DCFCE7')
ROJO = PatternFill('solid', fgColor='FEE2E2')
BORDE = Border(*(Side(style='thin', color='D1D5DB'),) * 4)


def hoja(libro, titulo, encabezados, filas, columna_estado=None, nota=''):
    """Crea una hoja con encabezado azul, bordes, ajuste de texto y anchos automáticos."""
    ws = libro.create_sheet(titulo)
    inicio = 1
    if nota:
        ws.cell(row=1, column=1, value=nota).font = Font(italic=True, color='374151')
        inicio = 3
    for col, texto in enumerate(encabezados, start=1):
        celda = ws.cell(row=inicio, column=col, value=texto)
        celda.font = Font(bold=True, color='FFFFFF')
        celda.fill = AZUL
        celda.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        celda.border = BORDE
    for fila in filas:
        ws.append(fila)
        n = ws.max_row
        for col in range(1, len(encabezados) + 1):
            celda = ws.cell(row=n, column=col)
            celda.alignment = Alignment(vertical='top', wrap_text=True)
            celda.border = BORDE
        if columna_estado:
            celda = ws.cell(row=n, column=columna_estado)
            celda.font = Font(bold=True)
            celda.fill = VERDE if str(celda.value).startswith('OK') else ROJO
    # Ancho automático: línea más larga de cada columna (entre 8 y 60 caracteres)
    for col in range(1, len(encabezados) + 1):
        largo = max((len(linea) for fila in ws.iter_rows(min_row=inicio, min_col=col, max_col=col)
                     for celda in fila if celda.value is not None
                     for linea in str(celda.value).split('\n')), default=8)
        ws.column_dimensions[get_column_letter(col)].width = min(max(largo + 2, 8), 60)
    ws.freeze_panes = ws.cell(row=inicio + 1, column=1)
    ws.auto_filter.ref = f'A{inicio}:{get_column_letter(len(encabezados))}{ws.max_row}'
    return ws


# =============================================================================
# Programa principal
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description='Genera la documentación Excel de BeatPay Virtual')
    parser.add_argument('--en-vivo', action='store_true',
                        help='Consulta real de catálogo y stock a MusicPro Bodega antes de exportar')
    args = parser.parse_args()

    # 1) Consulta real a la bodega (opcional): queda registrada en la bitácora
    en_vivo = None
    if args.en_vivo:
        if bodega_escuchando():
            print(f'MusicPro Bodega responde en {settings.BODEGA_API_BASE_URL}: consultando catálogo y stock...')
            en_vivo = consulta_en_vivo()
            for nombre, res in en_vivo.items():
                print(f'  {nombre}: HTTP {res["status"]} {res["error"]}')
        else:
            print(f'AVISO: MusicPro Bodega NO responde en {settings.BODEGA_API_BASE_URL}. '
                  'Se exporta sin consulta en vivo.')

    # 2) Ejecución de endpoints dentro de una transacción que se revierte
    with transaction.atomic():
        resultados_v0, errores_v0 = capturar_v0()
        filas_v0 = filas_endpoints_v0(resultados_v0)
        filas_v1, nota_v1 = capturar_v1_proveedor()
        transaction.set_rollback(True)  # nada de lo ejecutado queda en la base de datos

    # 3) Bitácora real (después del rollback)
    bitacora = filas_bitacora()

    # 4) Libro API v0
    libro = Workbook()
    libro.remove(libro.active)
    hoja(libro, 'Endpoints API v0',
         ['#', 'Grupo', 'Método', 'Endpoint', 'Vista', 'Autenticación', 'Descripción',
          'Payload de ejemplo', 'Respuestas esperadas', 'HTTP obtenido', 'Respuesta obtenida', 'Estado de prueba'],
         filas_v0, columna_estado=12,
         nota='Respuestas reales obtenidas con APIClient sobre la base de datos del proyecto (rollback: nada se guardó).')
    hoja(libro, 'Pruebas de error v0',
         ['#', 'Caso', 'Método', 'Endpoint', 'Solicitud', 'HTTP esperado', 'HTTP obtenido', 'Respuesta', 'Resultado'],
         errores_v0, columna_estado=9)
    libro.save(ARCHIVO_V0)

    # 5) Libro integración v1
    libro = Workbook()
    libro.remove(libro.active)
    hoja(libro, 'Servicios Proveedor (v1)',
         ['#', 'Método', 'Endpoint', 'Vista', 'Permisos', 'Descripción', 'JSON de solicitud',
          'HTTP obtenido', 'JSON de respuesta real', 'Errores controlados', 'Estado'],
         filas_v1, columna_estado=11, nota=nota_v1)
    hoja(libro, 'Servicios Cliente (Bodega)',
         ['#', 'Método', 'URL MusicPro Bodega', 'Método del cliente', 'Autenticación', 'JSON de solicitud',
          'JSON de respuesta (contrato)', 'Resultado real (--en-vivo)', 'Manejo de errores'],
         filas_cliente_bodega(en_vivo),
         nota='Cliente: api/services/cliente_bodega.py (requests, timeout 10 s). Cada llamada se registra en Auditoria.')
    hoja(libro, 'Bitácora de Auditoría',
         ['ID', 'Fecha', 'Usuario', 'Acción', 'Tipo', 'Endpoint', 'Detalle', 'Resultado'],
         bitacora, columna_estado=8,
         nota='Fuente: Auditoria.objects.all().order_by("-fecha"), solo registros de integración. '
              'Tokens, claves y números de tarjeta se ocultan.')
    libro.save(ARCHIVO_V1)

    # 6) Resumen
    salientes = sum(1 for f in bitacora if f[4].startswith('Saliente'))
    print('\nArchivos generados:')
    print(f'  {ARCHIVO_V0.relative_to(RAIZ)}  ({len(filas_v0)} endpoints v0, {len(errores_v0)} pruebas de error)')
    print(f'  {ARCHIVO_V1.relative_to(RAIZ)}  ({len(filas_v1)} servicios proveedor, 4 servicios cliente)')
    print(f'Registros de auditoría exportados: {len(bitacora)} '
          f'({salientes} salientes, {len(bitacora) - salientes} entrantes) '
          f'de {Auditoria.objects.count()} registros totales en la tabla.')
    revisar = [f for f in filas_v0 if f[-1] != 'OK'] + [f for f in errores_v0 if f[-1] != 'OK'] + \
              [f for f in filas_v1 if f[-1] != 'OK']
    if revisar:
        print(f'ATENCIÓN: {len(revisar)} fila(s) con estado REVISAR.')


if __name__ == '__main__':
    main()
