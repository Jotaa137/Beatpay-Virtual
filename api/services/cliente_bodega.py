"""
Cliente HTTP hacia MusicPro Bodega (rol Cliente B2B de BeatPay Virtual).

BeatPay consume 3 servicios de la API /api/v1/ de la bodega aliada:
    1) GET  /api/v1/productos/                  -> catálogo de la bodega
    2) GET  /api/v1/productos/stock/?sku=<SKU>  -> stock de un producto
    3) POST /api/v1/solicitudes-productos/      -> solicitud de productos

Antes de consumirlos se autentica en POST /api/v0/auth/login/ y usa el
token 'access' como JWT Bearer.

Reglas del cliente:
- Usa `requests` con timeout de 10 segundos (BODEGA_API_TIMEOUT).
- Nunca lanza excepciones hacia la vista: siempre devuelve un diccionario
  con la forma {'ok', 'status', 'datos', 'error'}. Así un error de la
  bodega (400, 401, 403, 404, 409) o una caída de red NO genera HTTP 500.
- Cada llamada saliente queda registrada en core.Auditoria.
"""
import requests
from django.conf import settings

from core.models import Auditoria


# Mensajes claros para los códigos HTTP que puede responder la bodega.
MENSAJES_HTTP = {
    400: 'Solicitud inválida (datos con error o stock insuficiente).',
    401: 'No autenticado: credenciales o token JWT inválidos.',
    403: 'Sin permiso para usar este servicio de la bodega.',
    404: 'Recurso no encontrado en la bodega.',
    409: 'Conflicto: la referencia externa ya fue registrada.',
}


class ClienteBodegaMusicPro:
    """Cliente simple y explícito para la API v1 de MusicPro Bodega."""

    RUTA_LOGIN = '/api/v0/auth/login/'
    RUTA_PRODUCTOS = '/api/v1/productos/'
    RUTA_STOCK = '/api/v1/productos/stock/'
    RUTA_SOLICITUDES = '/api/v1/solicitudes-productos/'

    def __init__(self, usuario_beatpay='sistema'):
        self.base_url = settings.BODEGA_API_BASE_URL.rstrip('/')
        self.usuario = settings.BODEGA_API_USER
        self.password = settings.BODEGA_API_PASSWORD
        self.timeout = settings.BODEGA_API_TIMEOUT
        self.usuario_beatpay = usuario_beatpay  # quién ejecuta la consulta (para auditoría)
        self.token = None

    # ------------------------------------------------------------------
    # Utilidades internas
    # ------------------------------------------------------------------
    def _auditar(self, accion, metodo, ruta, resultado):
        """Guarda la llamada saliente en la tabla Auditoria."""
        estado = resultado['status'] if resultado['status'] is not None else 'RED'
        detalle = f'{metodo} {ruta} -> {estado}'
        if resultado['error']:
            detalle += f' | {resultado["error"]}'
        Auditoria.objects.create(
            usuario=self.usuario_beatpay[:150],
            accion=accion[:50],
            detalle=detalle[:255],
        )

    def _llamar(self, accion, metodo, ruta, params=None, json=None, con_token=True):
        """
        Ejecuta una llamada HTTP y la convierte en un resultado uniforme.

        Devuelve: {'ok': bool, 'status': int|None, 'datos': dict|list|None, 'error': str}
        """
        url = f'{self.base_url}{ruta}'
        headers = {'Accept': 'application/json'}
        if con_token and self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        resultado = {'ok': False, 'status': None, 'datos': None, 'error': ''}
        try:
            respuesta = requests.request(
                metodo, url, params=params, json=json,
                headers=headers, timeout=self.timeout,
            )
            resultado['status'] = respuesta.status_code
            try:
                resultado['datos'] = respuesta.json()
            except ValueError:
                resultado['datos'] = None

            if 200 <= respuesta.status_code < 300:
                resultado['ok'] = True
            else:
                resultado['error'] = MENSAJES_HTTP.get(
                    respuesta.status_code,
                    f'La bodega respondió HTTP {respuesta.status_code}.',
                )
        except requests.exceptions.Timeout:
            resultado['error'] = f'Tiempo de espera agotado ({self.timeout} s).'
        except requests.exceptions.ConnectionError:
            resultado['error'] = f'No se pudo conectar con la bodega en {self.base_url}.'
        except requests.exceptions.RequestException as e:
            resultado['error'] = f'Error de red: {e}'

        self._auditar(accion, metodo, ruta, resultado)
        return resultado

    # ------------------------------------------------------------------
    # 1) Autenticación JWT
    # ------------------------------------------------------------------
    def autenticar(self):
        """POST /api/v0/auth/login/ -> guarda el token 'access'."""
        resultado = self._llamar(
            'bodega_login', 'POST', self.RUTA_LOGIN,
            json={'username': self.usuario, 'password': self.password},
            con_token=False,
        )
        if resultado['ok']:
            datos = resultado['datos'] or {}
            self.token = datos.get('access')
            if not self.token:
                resultado['ok'] = False
                resultado['error'] = 'La bodega no entregó el token "access".'
        return resultado

    def _asegurar_token(self):
        """Autentica solo si aún no hay token. Devuelve None si todo está bien."""
        if self.token:
            return None
        login = self.autenticar()
        return None if login['ok'] else login

    # ------------------------------------------------------------------
    # 2) Catálogo de productos
    # ------------------------------------------------------------------
    def listar_productos(self, limite=25, sku='', nombre=''):
        """GET /api/v1/productos/ (máximo 25 registros para no traer el millón)."""
        error_login = self._asegurar_token()
        if error_login:
            return error_login
        params = {'limit': limite}
        if sku:
            params['sku'] = sku
        if nombre:
            params['nombre'] = nombre
        return self._llamar('bodega_productos', 'GET', self.RUTA_PRODUCTOS, params=params)

    # ------------------------------------------------------------------
    # 3) Stock puntual por SKU
    # ------------------------------------------------------------------
    def consultar_stock(self, sku):
        """GET /api/v1/productos/stock/?sku=<SKU>"""
        error_login = self._asegurar_token()
        if error_login:
            return error_login
        return self._llamar('bodega_stock', 'GET', self.RUTA_STOCK, params={'sku': sku})

    # ------------------------------------------------------------------
    # 4) Solicitud de productos
    # ------------------------------------------------------------------
    def crear_solicitud(self, referencia_externa, sku, cantidad, sucursal_codigo='SUC-01'):
        """POST /api/v1/solicitudes-productos/"""
        error_login = self._asegurar_token()
        if error_login:
            return error_login
        cuerpo = {
            'sistema_origen': 'BeatPay',
            'referencia_externa': referencia_externa,
            'sucursal_codigo': sucursal_codigo,
            'items': [{'sku': sku, 'cantidad': cantidad}],
        }
        return self._llamar('bodega_solicitud', 'POST', self.RUTA_SOLICITUDES, json=cuerpo)
