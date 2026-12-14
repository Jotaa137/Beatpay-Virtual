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
