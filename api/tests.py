"""
Pruebas de la API REST (Evaluación 4).

Cubren autenticación JWT, permisos, validaciones y transferencias.
Ejecutar con:  manage.py test api
"""
from django.contrib.auth.models import Group, User
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import Banco, Cliente, Cuenta, InstrumentoFinanciero, Movimiento, Tarjeta


def crear_cliente(username, saldo=50000):
    """Crea un usuario con cliente, cuenta, tarjeta e instrumento interno."""
    user = User.objects.create_user(username=username, password='clave123')
    cliente = Cliente.objects.create(user=user, nombre=username, apellido='Test')
    cuenta = Cuenta.objects.create(user=user, presupuesto=100000)
    banco = Banco.objects.filter(codigo='BEATPAY').first()
    tarjeta = Tarjeta.objects.create(cliente=cliente, banco=banco, saldo=saldo, estado='Activa')
    instrumento = InstrumentoFinanciero.objects.create(
        tipo='INTERNO', banco=banco, tarjeta=tarjeta,
        titular=str(cliente), alias=f'Tarjeta {tarjeta.numero[-4:]}',
    )
    return user, cliente, cuenta, tarjeta, instrumento


class AutenticacionAPITest(TestCase):
    """Login JWT, credenciales inválidas y acceso sin token."""

    def setUp(self):
        self.user = User.objects.create_user(username='cliente1', password='clave123')
        self.client = APIClient()

    def test_login_valido_devuelve_tokens(self):
        r = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'cliente1', 'password': 'clave123'}, format='json',
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.data)
        self.assertIn('refresh', r.data)

    def test_login_invalido_responde_401(self):
        r = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'cliente1', 'password': 'incorrecta'}, format='json',
        )
        self.assertEqual(r.status_code, 401)

    def test_endpoint_sin_token_responde_401(self):
        r = self.client.get('/api/v0/cuentas/')
        self.assertEqual(r.status_code, 401)

    def test_me_con_token(self):
        login = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'cliente1', 'password': 'clave123'}, format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        r = self.client.get('/api/v0/auth/me/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['username'], 'cliente1')

    def test_refresh_token(self):
        login = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'cliente1', 'password': 'clave123'}, format='json',
        )
        r = self.client.post(
            '/api/v0/auth/refresh/', {'refresh': login.data['refresh']}, format='json',
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.data)


class TransferenciaAPITest(TestCase):
    """Reglas de negocio de transferencias por la API."""

    def setUp(self):
        self.user_a, _, self.cuenta_a, self.tarjeta_a, _ = crear_cliente('usuario_a', saldo=50000)
        self.user_b, _, self.cuenta_b, self.tarjeta_b, _ = crear_cliente('usuario_b', saldo=10000)
        self.client = APIClient()
        login = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'usuario_a', 'password': 'clave123'}, format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def test_transferencia_actualiza_saldos(self):
        r = self.client.post('/api/v0/transferencias/', {
            'cuenta_origen': self.cuenta_a.id,
            'cuenta_destino': self.cuenta_b.id,
            'monto': 5000,
            'descripcion': 'Pago de prueba',
        }, format='json')
        self.assertEqual(r.status_code, 201)
        self.tarjeta_a.refresh_from_db()
        self.tarjeta_b.refresh_from_db()
        self.assertEqual(self.tarjeta_a.saldo, 45000)
        self.assertEqual(self.tarjeta_b.saldo, 15000)
        self.assertTrue(Movimiento.objects.filter(descripcion='Pago de prueba').exists())

    def test_no_transferir_sin_saldo(self):
        r = self.client.post('/api/v0/transferencias/', {
            'cuenta_origen': self.cuenta_a.id,
            'cuenta_destino': self.cuenta_b.id,
            'monto': 999999,
        }, format='json')
        self.assertEqual(r.status_code, 400)
        self.tarjeta_a.refresh_from_db()
        self.assertEqual(self.tarjeta_a.saldo, 50000)

    def test_no_transferir_a_misma_cuenta(self):
        r = self.client.post('/api/v0/transferencias/', {
            'cuenta_origen': self.cuenta_a.id,
            'cuenta_destino': self.cuenta_a.id,
            'monto': 1000,
        }, format='json')
        self.assertEqual(r.status_code, 400)

    def test_no_transferir_desde_cuenta_ajena(self):
        r = self.client.post('/api/v0/transferencias/', {
            'cuenta_origen': self.cuenta_b.id,  # pertenece a usuario_b
            'cuenta_destino': self.cuenta_a.id,
            'monto': 1000,
        }, format='json')
        self.assertEqual(r.status_code, 404)
        self.tarjeta_b.refresh_from_db()
        self.assertEqual(self.tarjeta_b.saldo, 10000)

    def test_monto_invalido_responde_400(self):
        r = self.client.post('/api/v0/transferencias/', {
            'cuenta_origen': self.cuenta_a.id,
            'cuenta_destino': self.cuenta_b.id,
            'monto': -100,
        }, format='json')
        self.assertEqual(r.status_code, 400)


class TarjetaAPITest(TestCase):
    """CRUD de tarjetas: crear, actualizar, eliminar."""

    def setUp(self):
        self.user, self.cliente, _, self.tarjeta, _ = crear_cliente('dueno1', saldo=1000)
        self.client = APIClient()
        login = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'dueno1', 'password': 'clave123'}, format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        self.banco = Banco.objects.filter(codigo='BEATPAY').first()

    def test_crear_tarjeta_ignora_saldo_y_estado_enviados(self):
        r = self.client.post('/api/v0/tarjetas/', {
            'banco': self.banco.id,
            'tipo': 'Visa',
            'saldo': 999999999,
            'estado': 'Bloqueada',
        }, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['saldo'], 0)
        self.assertEqual(r.data['estado'], 'Activa')

    def test_crear_tarjeta_tipo_invalido_400(self):
        r = self.client.post('/api/v0/tarjetas/', {
            'banco': self.banco.id, 'tipo': 'NoExiste',
        }, format='json')
        self.assertEqual(r.status_code, 400)

    def test_detalle_404(self):
        r = self.client.get('/api/v0/tarjetas/999999/')
        self.assertEqual(r.status_code, 404)

    def test_eliminar_tarjeta_con_movimientos_la_desactiva(self):
        _, _, _, tarjeta_b, inst_b = crear_cliente('dueno2', saldo=1000)
        Movimiento.objects.create(
            origen=self.tarjeta.instrumento, destino=inst_b, monto=100, estado='Completado',
        )
        r = self.client.delete(f'/api/v0/tarjetas/{self.tarjeta.id}/')
        self.assertEqual(r.status_code, 200)
        self.tarjeta.refresh_from_db()
        self.assertEqual(self.tarjeta.estado, 'Inactiva')


class IntegracionAPITest(TestCase):
    """La API v1 exige un sistema externo registrado."""

    def setUp(self):
        self.user, _, _, _, _ = crear_cliente('sistema_ext', saldo=1000)
        self.client = APIClient()
        login = self.client.post(
            '/api/v0/auth/login/',
            {'username': 'sistema_ext', 'password': 'clave123'}, format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def test_usuario_normal_no_accede_a_v1(self):
        r = self.client.get('/api/v1/cuentas/propia/')
        self.assertEqual(r.status_code, 403)

    def test_sistema_externo_accede_a_v1(self):
        grupo, _ = Group.objects.get_or_create(name='sistemas_externos')
        self.user.groups.add(grupo)
        r = self.client.get('/api/v1/cuentas/propia/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('titular', r.data)

    def test_sin_token_responde_401(self):
        self.client.credentials()
        r = self.client.get('/api/v1/cuentas/propia/')
        self.assertEqual(r.status_code, 401)


# =============================================================================
# BeatPay como Cliente B2B de MusicPro Bodega (requests simulado con mock)
# =============================================================================
from unittest.mock import MagicMock, patch

import requests
from django.core.management import call_command
from django.test import override_settings

from api.services.cliente_bodega import ClienteBodegaMusicPro
from core.models import Auditoria


def respuesta_falsa(status_code, datos):
    """Simula un objeto Response de requests."""
    r = MagicMock()
    r.status_code = status_code
    r.json.return_value = datos
    return r


LOGIN_OK = respuesta_falsa(200, {'access': 'token-falso', 'refresh': 'r'})


@override_settings(
    BODEGA_API_BASE_URL='http://bodega.test', BODEGA_API_USER='partner_bodega',
    BODEGA_API_PASSWORD='MusicPro2026!', BODEGA_API_TIMEOUT=10,
)
class ClienteBodegaMusicProTest(TestCase):
    """Cliente HTTP hacia MusicPro: JWT, 3 servicios, errores y auditoría."""

    @patch('api.services.cliente_bodega.requests.request')
    def test_login_y_catalogo_usan_bearer_y_timeout(self, mock_request):
        mock_request.side_effect = [
            LOGIN_OK,
            respuesta_falsa(200, [{'sku': 'SKU-GTR-001', 'nombre': 'Guitarra', 'stock_actual': 5}]),
        ]
        r = ClienteBodegaMusicPro('admin').listar_productos()
        self.assertTrue(r['ok'])
        self.assertEqual(r['datos'][0]['sku'], 'SKU-GTR-001')

        login, catalogo = mock_request.call_args_list
        self.assertEqual(login.args, ('POST', 'http://bodega.test/api/v0/auth/login/'))
        self.assertEqual(login.kwargs['json'], {'username': 'partner_bodega', 'password': 'MusicPro2026!'})
        self.assertEqual(catalogo.args, ('GET', 'http://bodega.test/api/v1/productos/'))
        self.assertEqual(catalogo.kwargs['headers']['Authorization'], 'Bearer token-falso')
        self.assertEqual(catalogo.kwargs['params']['limit'], 25)
        self.assertEqual(catalogo.kwargs['timeout'], 10)
        # Login + catálogo quedan auditados
        self.assertEqual(Auditoria.objects.filter(accion__startswith='bodega_').count(), 2)

    @patch('api.services.cliente_bodega.requests.request')
    def test_stock_por_sku(self, mock_request):
        mock_request.side_effect = [LOGIN_OK, respuesta_falsa(200, {'sku': 'SKU-GTR-001', 'stock_actual': 3})]
        r = ClienteBodegaMusicPro().consultar_stock('SKU-GTR-001')
        self.assertTrue(r['ok'])
        self.assertEqual(mock_request.call_args.kwargs['params'], {'sku': 'SKU-GTR-001'})

    @patch('api.services.cliente_bodega.requests.request')
    def test_solicitud_envia_cuerpo_del_contrato(self, mock_request):
        mock_request.side_effect = [LOGIN_OK, respuesta_falsa(201, {'id': 7, 'estado': 'PENDIENTE'})]
        r = ClienteBodegaMusicPro().crear_solicitud('BP-REF-1', 'SKU-GTR-001', 1)
        self.assertTrue(r['ok'])
        self.assertEqual(r['status'], 201)
        self.assertEqual(mock_request.call_args.kwargs['json'], {
            'sistema_origen': 'BeatPay', 'referencia_externa': 'BP-REF-1',
            'sucursal_codigo': 'SUC-01', 'items': [{'sku': 'SKU-GTR-001', 'cantidad': 1}],
        })

    @patch('api.services.cliente_bodega.requests.request')
    def test_errores_http_no_lanzan_excepcion(self, mock_request):
        for codigo in [400, 403, 404, 409]:
            mock_request.side_effect = [LOGIN_OK, respuesta_falsa(codigo, {'detail': 'x'})]
            r = ClienteBodegaMusicPro().consultar_stock('SKU-X')
            self.assertFalse(r['ok'])
            self.assertEqual(r['status'], codigo)
            self.assertTrue(r['error'])
        self.assertTrue(Auditoria.objects.filter(detalle__contains='-> 409').exists())

    @patch('api.services.cliente_bodega.requests.request')
    def test_login_401_corta_la_consulta(self, mock_request):
        mock_request.return_value = respuesta_falsa(401, {'detail': 'credenciales'})
        r = ClienteBodegaMusicPro().listar_productos()
        self.assertFalse(r['ok'])
        self.assertEqual(r['status'], 401)
        self.assertEqual(mock_request.call_count, 1)  # no se llamó al catálogo

    @patch('api.services.cliente_bodega.requests.request')
    def test_fallo_de_red_y_timeout(self, mock_request):
        mock_request.side_effect = requests.exceptions.ConnectionError()
        r = ClienteBodegaMusicPro().listar_productos()
        self.assertFalse(r['ok'])
        self.assertIsNone(r['status'])
        mock_request.side_effect = requests.exceptions.Timeout()
        r = ClienteBodegaMusicPro().consultar_stock('SKU-GTR-001')
        self.assertIn('Tiempo de espera', r['error'])
        self.assertTrue(Auditoria.objects.filter(detalle__contains='-> RED').exists())


@override_settings(BODEGA_API_BASE_URL='http://bodega.test', BODEGA_API_PASSWORD='x')
class PanelBodegaTest(TestCase):
    """El panel web /panel/bodega ejecuta las consultas sin HTTP 500."""

    def setUp(self):
        self.admin = User.objects.create_user('admin_test', password='clave123', is_staff=True)
        self.client.force_login(self.admin)

    def test_panel_requiere_staff(self):
        normal = User.objects.create_user('normal', password='clave123')
        self.client.force_login(normal)
        r = self.client.get('/panel/bodega')
        self.assertEqual(r.status_code, 302)

    def test_panel_get(self):
        r = self.client.get('/panel/bodega')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Bodega MusicPro')

    @patch('api.services.cliente_bodega.requests.request')
    def test_panel_bodega_caida_responde_200_con_error(self, mock_request):
        mock_request.side_effect = requests.exceptions.ConnectionError()
        r = self.client.post('/panel/bodega', {'accion': 'stock', 'sku': 'SKU-GTR-001'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'No se pudo conectar')

    @patch('api.services.cliente_bodega.requests.request')
    def test_panel_solicitud_409(self, mock_request):
        mock_request.side_effect = [LOGIN_OK, respuesta_falsa(409, {'detail': 'duplicada'})]
        r = self.client.post('/panel/bodega', {
            'accion': 'solicitud', 'referencia': 'BP-1', 'sku': 'SKU-GTR-001',
            'cantidad': '1', 'sucursal': 'SUC-01',
        })
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'HTTP 409')

    @patch('api.services.cliente_bodega.requests.request')
    def test_panel_catalogo_muestra_tabla(self, mock_request):
        mock_request.side_effect = [LOGIN_OK, respuesta_falsa(200, [
            {'sku': 'SKU-GTR-001', 'nombre': 'Guitarra Eléctrica', 'categoria': 'Guitarras',
             'precio': '500000', 'stock_actual': 4},
        ])]
        r = self.client.post('/panel/bodega', {'accion': 'productos'})
        self.assertContains(r, 'Guitarra Eléctrica')


class SeedIntegracionTest(TestCase):
    """El comando seed_integracion deja listo el rol Proveedor de BeatPay."""

    def test_crea_datos_y_es_idempotente(self):
        call_command('seed_integracion', stdout=MagicMock())
        call_command('seed_integracion', stdout=MagicMock())  # 2a vez no duplica

        bodega = User.objects.get(username='bodega_musicpro')
        self.assertTrue(bodega.check_password('MusicPro2026!'))
        self.assertTrue(bodega.groups.filter(name='sistemas_externos').exists())
        tarjeta = bodega.cliente.tarjetas.first()
        self.assertEqual(tarjeta.estado, 'Activa')
        self.assertEqual(tarjeta.saldo, 500000)
        self.assertEqual(Cuenta.objects.filter(user=bodega).count(), 1)
        self.assertEqual(User.objects.get(username='juan').cliente.tarjetas.first().estado, 'Activa')

    def test_bodega_puede_transferir_a_juan_por_v1(self):
        call_command('seed_integracion', stdout=MagicMock())
        cuenta_bodega = Cuenta.objects.get(user__username='bodega_musicpro')
        cuenta_juan = Cuenta.objects.get(user__username='juan')
        api = APIClient()
        login = api.post('/api/v0/auth/login/',
                         {'username': 'bodega_musicpro', 'password': 'MusicPro2026!'}, format='json')
        self.assertEqual(login.status_code, 200)
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        self.assertEqual(api.get('/api/v1/cuentas/propia/saldo/').data['saldo_disponible'], 500000)
        r = api.post('/api/v1/transferencias/', {
            'cuenta_origen': cuenta_bodega.id, 'cuenta_destino': cuenta_juan.id,
            'monto': 10000, 'descripcion': 'Pago de prueba MusicPro',
        }, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(api.get('/api/v1/cuentas/propia/saldo/').data['saldo_disponible'], 490000)
