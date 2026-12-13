"""
Vistas de la API interna `/api/v0/`.

Utilizada exclusivamente por el frontend React para trabajar con el backend
de BeatPay Virtual (sistema Tarjeta).

Todos los endpoints requieren autenticación JWT salvo el login.
"""
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.contrib.auth import authenticate

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import TokenError

from core.models import (
    Cliente,
    Banco,
    Cuenta,
    Tarjeta,
    InstrumentoFinanciero,
    Movimiento,
    Transaccion,
    Auditoria,
)

from api.serializers import (
    LoginSerializer,
    UsuarioSerializer,
    CuentaSerializer,
    CuentaResumenSerializer,
    TarjetaSerializer,
    TarjetaResumenSerializer,
    MovimientoSerializer,
    TransaccionSerializer,
    TransferenciaSerializer,
    TransferenciaRespuestaSerializer,
    InstrumentoFinancieroSerializer,
    ClienteSerializer,
)
from api.permissions import EsUsuarioPropio, EsStaffOCuentaPropia


# =============================================================================
# Utilidades
# =============================================================================

def _log_auditoria(usuario, accion, detalle='', endpoint='', metodo=''):
    """Registra una acción en la tabla de auditoría."""
    Auditoria.objects.create(
        usuario=usuario.username if usuario else 'sistema',
        accion=accion,
        detalle=detalle[:255],
        endpoint=endpoint,
        metodo_http=metodo,
    )


def _obtener_cliente_de_usuario(usuario):
    """Obtiene el cliente asociado a un usuario, si existe."""
    try:
        return Cliente.objects.get(user=usuario)
    except Cliente.DoesNotExist:
        return None


def _obtener_tarjeta_de_cliente(cliente):
    """Obtiene la primera tarjeta de un cliente."""
    if cliente:
        return cliente.tarjetas.first()
    return None


# =============================================================================
# Autenticación JWT
# =============================================================================

class LoginView(APIView):
    """Iniciar sesión y obtener tokens JWT."""
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            usuario = serializer.validated_data['usuario']
            refresh = RefreshToken.for_user(usuario)
            _log_auditoria(usuario, 'login', 'Inicio de sesión via API', request.path, 'POST')
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'usuario': UsuarioSerializer(usuario).data,
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LogoutView(APIView):
    """Cerrar sesión (invalidar refresh token si se proporciona)."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass
        _log_auditoria(request.user, 'logout', 'Cierre de sesión via API', request.path, 'POST')
        return Response({'detail': 'Sesión cerrada.'}, status=status.HTTP_200_OK)


class UsuarioMeView(APIView):
    """Consultar información del usuario autenticado."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)


# =============================================================================
# CRUD de Cuentas
# =============================================================================

class CuentaListView(APIView):
    """Listar cuentas del usuario autenticado."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cuentas = Cuenta.objects.filter(user=request.user)
        serializer = CuentaSerializer(cuentas, many=True)
        return Response(serializer.data)


class CuentaDetalleView(APIView):
    """Consultar una cuenta específica."""
    permission_classes = [IsAuthenticated, EsStaffOCuentaPropia]

    def get(self, request, pk):
        try:
            cuenta = Cuenta.objects.get(pk=pk)
        except Cuenta.DoesNotExist:
            return Response({'detail': 'Cuenta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        self.check_object_permissions(request, cuenta)
        serializer = CuentaSerializer(cuenta)
        return Response(serializer.data)


class CuentaCrearView(APIView):
    """Crear una nueva cuenta para el usuario autenticado."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if Cuenta.objects.filter(user=request.user).exists():
            return Response(
                {'detail': 'El usuario ya tiene una cuenta.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        cuenta = Cuenta.objects.create(user=request.user, presupuesto=100000)
        _log_auditoria(request.user, 'crear_cuenta', f'Cuenta #{cuenta.id} creada', request.path, 'POST')
        return Response(CuentaSerializer(cuenta).data, status=status.HTTP_201_CREATED)


class CuentaActualizarView(APIView):
    """Actualizar campos permitidos de una cuenta."""
    permission_classes = [IsAuthenticated, EsStaffOCuentaPropia]

    def patch(self, request, pk):
        try:
            cuenta = Cuenta.objects.get(pk=pk)
        except Cuenta.DoesNotExist:
            return Response({'detail': 'Cuenta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        self.check_object_permissions(request, cuenta)

        serializer = CuentaSerializer(cuenta, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            _log_auditoria(request.user, 'actualizar_cuenta', f'Cuenta #{cuenta.id} actualizada', request.path, 'PATCH')
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CuentaSaldoView(APIView):
    """Consultar el saldo de una cuenta (a través de su tarjeta)."""
    permission_classes = [IsAuthenticated, EsStaffOCuentaPropia]

    def get(self, request, pk):
        try:
            cuenta = Cuenta.objects.get(pk=pk)
        except Cuenta.DoesNotExist:
            return Response({'detail': 'Cuenta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        self.check_object_permissions(request, cuenta)

        cliente = _obtener_cliente_de_usuario(cuenta.user)
        tarjeta = _obtener_tarjeta_de_cliente(cliente)
        saldo = tarjeta.saldo if tarjeta else 0

        return Response({
            'cuenta': cuenta.id,
            'saldo': saldo,
            'moneda': 'CLP',
        })


class CuentaMovimientosView(APIView):
    """Consultar movimientos de una cuenta."""
    permission_classes = [IsAuthenticated, EsStaffOCuentaPropia]

    def get(self, request, pk):
        try:
            cuenta = Cuenta.objects.get(pk=pk)
        except Cuenta.DoesNotExist:
            return Response({'detail': 'Cuenta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        self.check_object_permissions(request, cuenta)

        cliente = _obtener_cliente_de_usuario(cuenta.user)
        tarjeta = _obtener_tarjeta_de_cliente(cliente)

        if not tarjeta:
            return Response([], status=status.HTTP_200_OK)

        instrumentos = InstrumentoFinanciero.objects.filter(tarjeta=tarjeta)
        movimientos = Movimiento.objects.filter(
            Q(origen__in=instrumentos) | Q(destino__in=instrumentos)
        ).order_by('-fecha')

        # Filtros opcionales
        estado = request.query_params.get('estado')
        if estado:
            movimientos = movimientos.filter(estado=estado)

        fecha_desde = request.query_params.get('fecha_desde')
        if fecha_desde:
            movimientos = movimientos.filter(fecha__date__gte=fecha_desde)

        fecha_hasta = request.query_params.get('fecha_hasta')
        if fecha_hasta:
            movimientos = movimientos.filter(fecha__date__lte=fecha_hasta)

        serializer = MovimientoSerializer(movimientos, many=True)
        return Response(serializer.data)


# =============================================================================
# CRUD de Tarjetas
# =============================================================================

class TarjetaListView(APIView):
    """Listar tarjetas del usuario autenticado."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente:
            return Response([], status=status.HTTP_200_OK)
        tarjetas = cliente.tarjetas.all()
        serializer = TarjetaSerializer(tarjetas, many=True)
        return Response(serializer.data)


class TarjetaDetalleView(APIView):
    """Consultar una tarjeta específica."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            tarjeta = Tarjeta.objects.get(pk=pk)
        except Tarjeta.DoesNotExist:
            return Response({'detail': 'Tarjeta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente or tarjeta.cliente != cliente:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso para ver esta tarjeta.'},
                                status=status.HTTP_403_FORBIDDEN)

        serializer = TarjetaSerializer(tarjeta)
        return Response(serializer.data)


class TarjetaCrearView(APIView):
    """Crear una nueva tarjeta para el cliente del usuario."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente:
            return Response(
                {'detail': 'El usuario no tiene un cliente asociado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        banco_id = request.data.get('banco')
        tipo = request.data.get('tipo', 'Visa')
        estado = request.data.get('estado', 'Activa')
        saldo = request.data.get('saldo', 0)

        try:
            banco = Banco.objects.get(pk=banco_id)
        except (Banco.DoesNotExist, TypeError, ValueError):
            return Response({'detail': 'Banco no válido.'}, status=status.HTTP_400_BAD_REQUEST)

        tarjeta = Tarjeta.objects.create(
            cliente=cliente,
            banco=banco,
            tipo=tipo,
            estado=estado,
            saldo=saldo,
        )
        _log_auditoria(request.user, 'crear_tarjeta', f'Tarjeta {tarjeta.numero} creada', request.path, 'POST')
        return Response(TarjetaSerializer(tarjeta).data, status=status.HTTP_201_CREATED)


class TarjetaActualizarView(APIView):
    """Actualizar información permitida de una tarjeta."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            tarjeta = Tarjeta.objects.get(pk=pk)
        except Tarjeta.DoesNotExist:
            return Response({'detail': 'Tarjeta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente or tarjeta.cliente != cliente:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso para modificar esta tarjeta.'},
                                status=status.HTTP_403_FORBIDDEN)

        serializer = TarjetaSerializer(tarjeta, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            _log_auditoria(request.user, 'actualizar_tarjeta', f'Tarjeta {tarjeta.numero} actualizada', request.path, 'PATCH')
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TarjetaBloquearView(APIView):
    """Bloquear una tarjeta."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            tarjeta = Tarjeta.objects.get(pk=pk)
        except Tarjeta.DoesNotExist:
            return Response({'detail': 'Tarjeta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente or tarjeta.cliente != cliente:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso para modificar esta tarjeta.'},
                                status=status.HTTP_403_FORBIDDEN)

        tarjeta.estado = 'Bloqueada'
        tarjeta.save()
        _log_auditoria(request.user, 'bloquear_tarjeta', f'Tarjeta {tarjeta.numero} bloqueada', request.path, 'POST')
        return Response({'detail': 'Tarjeta bloqueada.', 'estado': tarjeta.estado})


class TarjetaActivarView(APIView):
    """Activar una tarjeta."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            tarjeta = Tarjeta.objects.get(pk=pk)
        except Tarjeta.DoesNotExist:
            return Response({'detail': 'Tarjeta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente or tarjeta.cliente != cliente:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso para modificar esta tarjeta.'},
                                status=status.HTTP_403_FORBIDDEN)

        tarjeta.estado = 'Activa'
        tarjeta.save()
        _log_auditoria(request.user, 'activar_tarjeta', f'Tarjeta {tarjeta.numero} activada', request.path, 'POST')
        return Response({'detail': 'Tarjeta activada.', 'estado': tarjeta.estado})


# =============================================================================
# CRUD de Movimientos
# =============================================================================

class MovimientoListView(APIView):
    """Listar movimientos del usuario autenticado."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente:
            return Response([], status=status.HTTP_200_OK)

        tarjeta = _obtener_tarjeta_de_cliente(cliente)
        if not tarjeta:
            return Response([], status=status.HTTP_200_OK)

        instrumentos = InstrumentoFinanciero.objects.filter(tarjeta=tarjeta)
        movimientos = Movimiento.objects.filter(
            Q(origen__in=instrumentos) | Q(destino__in=instrumentos)
        ).order_by('-fecha')

        estado = request.query_params.get('estado')
        if estado:
            movimientos = movimientos.filter(estado=estado)

        serializer = MovimientoSerializer(movimientos, many=True)
        return Response(serializer.data)


class MovimientoDetalleView(APIView):
    """Consultar un movimiento específico."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            movimiento = Movimiento.objects.get(pk=pk)
        except Movimiento.DoesNotExist:
            return Response({'detail': 'Movimiento no encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente:
            return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        tarjeta = _obtener_tarjeta_de_cliente(cliente)
        if not tarjeta:
            return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        instrumentos = InstrumentoFinanciero.objects.filter(tarjeta=tarjeta)
        if movimiento.origen not in instrumentos and movimiento.destino not in instrumentos:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso para ver este movimiento.'},
                                status=status.HTTP_403_FORBIDDEN)

        serializer = MovimientoSerializer(movimiento)
        return Response(serializer.data)


class MovimientoCrearView(APIView):
    """Registrar un nuevo movimiento."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Este endpoint es principalmente para uso interno del sistema
        # Las transferencias entre cuentas se manejan a través del endpoint de transferencias
        return Response(
            {'detail': 'Use el endpoint de transferencias para crear movimientos.'},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )


# =============================================================================
# CRUD de Transacciones
# =============================================================================

class TransaccionListView(APIView):
    """Listar transacciones del usuario autenticado."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cuenta = Cuenta.objects.filter(user=request.user).first()
        if not cuenta:
            return Response([], status=status.HTTP_200_OK)

        transacciones = cuenta.transacciones.all().order_by('-fecha')
        serializer = TransaccionSerializer(transacciones, many=True)
        return Response(serializer.data)


class TransaccionDetalleView(APIView):
    """Consultar una transacción específica."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            transaccion = Transaccion.objects.get(pk=pk)
        except Transaccion.DoesNotExist:
            return Response({'detail': 'Transacción no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        cuenta = Cuenta.objects.filter(user=request.user).first()
        if not cuenta or transaccion.cuenta != cuenta:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = TransaccionSerializer(transaccion)
        return Response(serializer.data)


# =============================================================================
# Transferencias
# =============================================================================

class TransferenciaCrearView(APIView):
    """Registrar una transferencia entre cuentas."""
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = TransferenciaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        cuenta_origen_id = serializer.validated_data['cuenta_origen']
        cuenta_destino_id = serializer.validated_data['cuenta_destino']
        monto = serializer.validated_data['monto']
        descripcion = serializer.validated_data.get('descripcion', '')
        referencia_externa = serializer.validated_data.get('referencia_externa', '')

        # Validar que las cuentas existan
        try:
            cuenta_origen = Cuenta.objects.select_for_update().get(pk=cuenta_origen_id)
        except Cuenta.DoesNotExist:
            return Response({'detail': 'Cuenta de origen no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        try:
            cuenta_destino = Cuenta.objects.select_for_update().get(pk=cuenta_destino_id)
        except Cuenta.DoesNotExist:
            return Response({'detail': 'Cuenta de destino no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        # Validar que las cuentas estén habilitadas (tienen cliente activo)
        cliente_origen = _obtener_cliente_de_usuario(cuenta_origen.user)
        cliente_destino = _obtener_cliente_de_usuario(cuenta_destino.user)

        if not cliente_origen or not cliente_origen.activo:
            return Response({'detail': 'La cuenta de origen no está habilitada.'}, status=status.HTTP_400_BAD_REQUEST)
        if not cliente_destino or not cliente_destino.activo:
            return Response({'detail': 'La cuenta de destino no está habilitada.'}, status=status.HTTP_400_BAD_REQUEST)

        # Validar que no sea la misma cuenta
        if cuenta_origen.id == cuenta_destino.id:
            return Response({'detail': 'No se puede transferir a la misma cuenta.'},
                            status=status.HTTP_400_BAD_REQUEST)

        # Validar saldo suficiente en el origen
        tarjeta_origen = _obtener_tarjeta_de_cliente(cliente_origen)
        if not tarjeta_origen or tarjeta_origen.saldo < monto:
            return Response({'detail': 'Saldo insuficiente.'}, status=status.HTTP_400_BAD_REQUEST)

        # Validar estado de la tarjeta origen
        if tarjeta_origen.estado != 'Activa':
            return Response({'detail': 'La tarjeta de origen no está activa.'}, status=status.HTTP_400_BAD_REQUEST)

        # Ejecutar la transferencia dentro de la transacción atómica
        tarjeta_origen.saldo -= monto
        tarjeta_origen.save()

        tarjeta_destino = _obtener_tarjeta_de_cliente(cliente_destino)
        if tarjeta_destino:
            tarjeta_destino.saldo += monto
            tarjeta_destino.save()

        # Crear instrumentos si no existen (para registro de movimiento)
        instrumento_origen, _ = InstrumentoFinanciero.objects.get_or_create(
            tarjeta=tarjeta_origen,
            defaults={
                'tipo': 'INTERNO',
                'banco': tarjeta_origen.banco,
                'titular': str(cliente_origen),
                'alias': f'Tarjeta {tarjeta_origen.numero[-4:]}',
                'activo': True,
            }
        )

        instrumento_destino, _ = InstrumentoFinanciero.objects.get_or_create(
            tarjeta=tarjeta_destino,
            defaults={
                'tipo': 'INTERNO',
                'banco': tarjeta_destino.banco,
                'titular': str(cliente_destino),
                'alias': f'Tarjeta {tarjeta_destino.numero[-4:]}',
                'activo': True,
            }
        )

        # Registrar el movimiento
        movimiento = Movimiento.objects.create(
            origen=instrumento_origen,
            destino=instrumento_destino,
            monto=monto,
            estado='Completado',
            descripcion=descripcion or f'Transferencia de {cliente_origen} a {cliente_destino}',
        )

        # Registrar transacciones para ambas cuentas
        Transaccion.objects.create(
            cuenta=cuenta_origen,
            evento=f'Transferencia a {cliente_destino.nombre} {cliente_destino.apellido}',
            monto=monto,
            tipo='PAGO',
            estado='Aprobado',
            folio=f'BP-{timezone.now().strftime("%Y%m%d%H%M%S")}-{movimiento.id}',
            saldo_antes=tarjeta_origen.saldo + monto,
            saldo_nuevo=tarjeta_origen.saldo,
        )

        Transaccion.objects.create(
            cuenta=cuenta_destino,
            evento=f'Transferencia de {cliente_origen.nombre} {cliente_origen.apellido}',
            monto=monto,
            tipo='CARGA',
            estado='Aprobado',
            folio=f'BP-{timezone.now().strftime("%Y%m%d%H%M%S")}-{movimiento.id}',
            saldo_antes=tarjeta_destino.saldo - monto if tarjeta_destino else 0,
            saldo_nuevo=tarjeta_destino.saldo if tarjeta_destino else 0,
        )

        _log_auditoria(
            request.user, 'transferencia',
            f'Transferencia ${monto} de {cliente_origen} a {cliente_destino}',
            request.path, 'POST'
        )

        return Response(
            TransferenciaRespuestaSerializer({
                'id': movimiento.id,
                'estado': movimiento.estado,
                'monto': movimiento.monto,
                'fecha': movimiento.fecha,
                'descripcion': movimiento.descripcion,
            }).data,
            status=status.HTTP_201_CREATED,
        )


class TransferenciaEstadoView(APIView):
    """Consultar el estado de una transferencia."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            movimiento = Movimiento.objects.get(pk=pk)
        except Movimiento.DoesNotExist:
            return Response({'detail': 'Transferencia no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente:
            return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        tarjeta = _obtener_tarjeta_de_cliente(cliente)
        if not tarjeta:
            return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        instrumentos = InstrumentoFinanciero.objects.filter(tarjeta=tarjeta)
        if movimiento.origen not in instrumentos and movimiento.destino not in instrumentos:
            if not request.user.is_staff:
                return Response({'detail': 'No tiene permiso para ver esta transferencia.'},
                                status=status.HTTP_403_FORBIDDEN)

        return Response({
            'id': movimiento.id,
            'estado': movimiento.estado,
            'monto': movimiento.monto,
            'fecha': movimiento.fecha,
            'descripcion': movimiento.descripcion,
        })


# =============================================================================
# Instrumentos Financieros
# =============================================================================

class InstrumentoListView(APIView):
    """Listar instrumentos financieros del usuario."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cliente = _obtener_cliente_de_usuario(request.user)
        if not cliente:
            return Response([], status=status.HTTP_200_OK)

        instrumentos = InstrumentoFinanciero.objects.filter(tarjeta__cliente=cliente)
        serializer = InstrumentoFinancieroSerializer(instrumentos, many=True)
        return Response(serializer.data)


# =============================================================================
# Clientes
# =============================================================================

class ClienteListView(APIView):
    """Listar clientes (solo staff)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        clientes = Cliente.objects.all().order_by('apellido', 'nombre')
        serializer = ClienteSerializer(clientes, many=True)
        return Response(serializer.data)


class ClienteDetalleView(APIView):
    """Consultar un cliente específico."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            cliente = Cliente.objects.get(pk=pk)
        except Cliente.DoesNotExist:
            return Response({'detail': 'Cliente no encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        if not request.user.is_staff and cliente.user != request.user:
            return Response({'detail': 'No tiene permiso.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = ClienteSerializer(cliente)
        return Response(serializer.data)
