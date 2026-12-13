"""
Cliente de integración para comunicarse con el backend de TRANSPORTE.

Utiliza `requests` para realizar solicitudes HTTP a los endpoints publicados
por Transporte. Toda la configuración proviene de variables de entorno.
"""
import logging
from django.conf import settings
import requests

logger = logging.getLogger(__name__)


class ClienteTransporte:
    """
    Cliente para consumir servicios del backend de Transporte.

    Todas las URLs y credenciales se leen de las variables de entorno
    definidas en settings.py (TRANSPORTE_API_BASE_URL, TRANSPORTE_API_TOKEN,
    TRANSPORTE_API_TIMEOUT).
    """

    def __init__(self):
        self.base_url = getattr(settings, 'TRANSPORTE_API_BASE_URL', '').rstrip('/')
        self.token = getattr(settings, 'TRANSPORTE_API_TOKEN', '')
        self.timeout = getattr(settings, 'TRANSPORTE_API_TIMEOUT', 30)
        self.session = requests.Session()
        if self.token:
            self.session.headers.update({
                'Authorization': f'Bearer {self.token}',
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            })

    def _request(self, metodo, endpoint, datos=None, params=None):
        """
        Ejecuta una solicitud HTTP a Transporte.

        Args:
            metodo: 'GET' o 'POST'
            endpoint: ruta relativa (ej. '/api/v1/cuentas/propia/')
            datos: diccionario con el cuerpo de la solicitud (para POST)
            params: parámetros de consulta (para GET)

        Returns:
            Diccionario con la respuesta JSON o None si hay error.
        """
        if not self.base_url:
            logger.error('TRANSPORTE_API_BASE_URL no configurada')
            return {'error': 'Configuración de Transporte no disponible', 'codigo': 503}

        url = f'{self.base_url}{endpoint}'

        try:
            if metodo.upper() == 'GET':
                respuesta = self.session.get(url, params=params, timeout=self.timeout)
            elif metodo.upper() == 'POST':
                respuesta = self.session.post(url, json=datos, timeout=self.timeout)
            else:
                raise ValueError(f'Método no soportado: {metodo}')

            respuesta.raise_for_status()
            try:
                return respuesta.json()
            except ValueError:
                return {'contenido': respuesta.text, 'codigo': respuesta.status_code}

        except requests.exceptions.Timeout:
            logger.error(f'Timeout al conectar con Transporte: {url}')
            return {'error': 'Tiempo de espera agotado', 'codigo': 504}
        except requests.exceptions.ConnectionError:
            logger.error(f'Error de conexión con Transporte: {url}')
            return {'error': 'No se pudo conectar con Transporte', 'codigo': 502}
        except requests.exceptions.HTTPError as e:
            logger.error(f'Error HTTP de Transporte: {e.response.status_code} - {url}')
            return {'error': f'Error {e.response.status_code}', 'codigo': e.response.status_code}
        except Exception as e:
            logger.error(f'Error inesperado al consultar Transporte: {e}')
            return {'error': 'Error interno', 'codigo': 500}

    def get(self, endpoint, params=None):
        return self._request('GET', endpoint, params=params)

    def post(self, endpoint, datos=None):
        return self._request('POST', endpoint, datos=datos)

    def esta_disponible(self):
        """Verifica si la configuración de Transporte está presente."""
        return bool(self.base_url and self.token)
