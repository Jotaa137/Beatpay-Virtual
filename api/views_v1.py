"""
Vistas de la API de integración `/api/v1/`.

Esta API permite que otros sistemas (como Transporte) se comuniquen con
BeatPay Virtual (sistema Tarjeta).

Todos los endpoints requieren autenticación JWT Bearer Token.
"""
from django.db import transaction
from django.utils import timezone

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from core.models import (
    Cliente,
    Cuenta,
    InstrumentoFinanciero,
    Movimiento,
    Transaccion,
    Auditoria,
)

from api.serializers import (
    TransferenciaExternaSerializer,
    TransferenciaExternaRespuestaSerializer,
)
from api.permissions import EsSistemaExterno


# =============================================================================
# Utilidades para API v1
# =============================================================================

def _log_auditoria_v1(usuario, accion, detalle='', endpoint='', metodo=''):
    """Registra una acción en la tabla de auditoría."""
    detalle_completo = f'{metodo} {endpoint} {detalle}'[:255] if detalle else f'{metodo} {endpoint}'[:255]
    Auditoria.objects.create(
        usuario=usuario.username if usuario else 'sistema_externo',
        accion=accion,
        detalle=detalle_completo,
    )


def _obtener_cuenta_de_sistema(usuario):
    """Obtiene la cuenta asociada a un usuario del sistema."""
    try:
        return Cuenta.objects.get(user=usuario)
    except Cuenta.DoesNotExist:
        return None


# =============================================================================
# Servicios proveedor (Tarjeta como proveedor)
# =============================================================================

class CuentaPropiaView(APIView):
    """
    Servicio 1: Consultar cuenta propia.
    GET /api/v1/cuentas/propia/

    Entrega información de la cuenta financiera del sistema que realiza la solicitud.
    """
    permission_classes = [IsAuthenticated, EsSistemaExterno]

    def get(self, request):
        cuenta = _obtener_cuenta_de_sistema(request.user)
        if not cuenta:
            return Response(
                {'detail': 'No se encontró una cuenta asociada a este sistema.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        cliente = Cliente.objects.filter(user=cuenta.user).first()
        tarjeta = None
        if cliente:
            tarjeta = cliente.tarjetas.first()

        _log_auditoria_v1(
            request.user, 'consultar_cuenta_propia',
            f'Consulta de cuenta propia #{cuenta.id}',
            request.path, 'GET'
        )

        return Response({
            'id': cuenta.id,
            'titular': f'{cliente.nombre} {cliente.apellido}' if cliente else 'Sistema',
            'estado': 'Activa' if cuenta.user.is_active else 'Inactiva',
            'tipo': 'Cuenta de ahorro',
            'numero_cuenta': cuenta.id,
            'fecha_creacion': cuenta.fecha_creacion.isoformat() if cuenta.fecha_creacion else None,
        })


class SaldoPropioView(APIView):
    """
    Servicio 2: Consultar saldo propio.
    GET /api/v1/cuentas/propia/saldo/

    Consultar el saldo disponible de la cuenta asociada al sistema autenticado.
    """
    permission_classes = [IsAuthenticated, EsSistemaExterno]

    def get(self, request):
        cuenta = _obtener_cuenta_de_sistema(request.user)
        if not cuenta:
            return Response(
                {'detail': 'No se encontró una cuenta asociada a este sistema.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        cliente = Cliente.objects.filter(user=cuenta.user).first()
        tarjeta = cliente.tarjetas.first() if cliente else None
        saldo = tarjeta.saldo if tarjeta else 0

        _log_auditoria_v1(
            request.user, 'consultar_saldo_propio',
            f'Consulta de saldo cuenta #{cuenta.id}: ${saldo}',
            request.path, 'GET'
        )

        return Response({
            'id': cuenta.id,
            'saldo_disponible': saldo,
            'moneda': 'CLP',
            'estado': 'Activa' if cuenta.user.is_active else 'Inactiva',
        })


class TransferenciaExternaView(APIView):
    """
    Servicio 3: Registrar transferencia.
    POST /api/v1/transferencias/

    Registrar una transferencia para pagar un servicio o productos adquiridos
    a otro sistema.
    """
    permission_classes = [IsAuthenticated, EsSistemaExterno]

    @transaction.atomic
    def post(self, request):
        serializer = TransferenciaExternaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        cuenta_origen_id = serializer.validated_data['cuenta_origen']
        cuenta_destino_id = serializer.validated_data['cuenta_destino']
        monto = serializer.validated_data['monto']
        descripcion = serializer.validated_data.get('descripcion', '')
        identificador_externo = serializer.validated_data.get('identificador_externo', '')

        # Validar que la cuenta de origen pertenezca al usuario autenticado
        try:
            cuenta_origen = Cuenta.objects.select_for_update().get(
                pk=cuenta_origen_id,
                user=request.user,
            )
        except Cuenta.DoesNotExist:
            return Response(
                {'detail': 'Cuenta de origen no encontrada o no pertenece a este sistema.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Validar que la cuenta de destino exista
        try:
            cuenta_destino = Cuenta.objects.select_for_update().get(pk=cuenta_destino_id)
        except Cuenta.DoesNotExist:
            return Response(
                {'detail': 'Cuenta de destino no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Validar que ambas cuentas estén habilitadas
        cliente_origen = Cliente.objects.filter(user=cuenta_origen.user).first()
        cliente_destino = Cliente.objects.filter(user=cuenta_destino.user).first()

        if not cliente_origen or not cliente_origen.activo:
            return Response(
                {'detail': 'La cuenta de origen no está habilitada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not cliente_destino or not cliente_destino.activo:
            return Response(
                {'detail': 'La cuenta de destino no está habilitada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar que no sea la misma cuenta
        if cuenta_origen.id == cuenta_destino.id:
            return Response(
                {'detail': 'No se puede transferir a la misma cuenta.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar saldo suficiente
        tarjeta_origen = cliente_origen.tarjetas.first()
        if not tarjeta_origen or tarjeta_origen.saldo < monto:
            return Response(
                {'detail': 'Saldo insuficiente.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if tarjeta_origen.estado != 'Activa':
            return Response(
                {'detail': 'La tarjeta de origen no está activa.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Ejecutar transferencia
        tarjeta_origen.saldo -= monto
        tarjeta_origen.save()

        tarjeta_destino = cliente_destino.tarjetas.first()
        if tarjeta_destino:
            tarjeta_destino.saldo += monto
            tarjeta_destino.save()

        # Crear/obtener instrumentos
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

        # Registrar movimiento
        movimiento = Movimiento.objects.create(
            origen=instrumento_origen,
            destino=instrumento_destino,
            monto=monto,
            estado='Completado',
            descripcion=descripcion or f'Transferencia externa hacia {cliente_destino.nombre}',
        )

        # Registrar transacciones
        Transaccion.objects.create(
            cuenta=cuenta_origen,
            evento=f'Transferencia externa a {cliente_destino.nombre} {cliente_destino.apellido}',
            monto=monto,
            tipo='PAGO',
            estado='Aprobado',
            folio=f'EXT-{timezone.now().strftime("%Y%m%d%H%M%S")}-{movimiento.id}',
            saldo_antes=tarjeta_origen.saldo + monto,
            saldo_nuevo=tarjeta_origen.saldo,
        )

        Transaccion.objects.create(
            cuenta=cuenta_destino,
            evento=f'Transferencia externa desde {cliente_origen.nombre} {cliente_origen.apellido}',
            monto=monto,
            tipo='CARGA',
            estado='Aprobado',
            folio=f'EXT-{timezone.now().strftime("%Y%m%d%H%M%S")}-{movimiento.id}',
            saldo_antes=tarjeta_destino.saldo - monto if tarjeta_destino else 0,
            saldo_nuevo=tarjeta_destino.saldo if tarjeta_destino else 0,
        )

        _log_auditoria_v1(
            request.user, 'transferencia_externa',
            f'Transferencia ${monto} de {cliente_origen} a {cliente_destino} (externo: {identificador_externo})',
            request.path, 'POST'
        )

        return Response(
            TransferenciaExternaRespuestaSerializer({
                'id': movimiento.id,
                'estado': movimiento.estado,
                'monto': movimiento.monto,
                'identificador_externo': identificador_externo,
            }).data,
            status=status.HTTP_201_CREATED,
        )


class ValidacionCuentaView(APIView):
    """
    Servicio adicional: Validar cuenta.
    GET /api/v1/cuentas/validacion/

    Valida si una cuenta existe y está activa.
    """
    permission_classes = [IsAuthenticated, EsSistemaExterno]

    def get(self, request):
        cuenta_id = request.query_params.get('id')
        if not cuenta_id:
            return Response(
                {'detail': 'Se requiere el parámetro id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            cuenta = Cuenta.objects.get(pk=cuenta_id)
        except Cuenta.DoesNotExist:
            return Response(
                {'valido': False, 'detail': 'Cuenta no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        cliente = Cliente.objects.filter(user=cuenta.user).first()
        valido = bool(cliente and cliente.activo and cuenta.user.is_active)

        return Response({
            'valido': valido,
            'id': cuenta.id,
            'estado': 'Activa' if valido else 'Inactiva',
            'titular': f'{cliente.nombre} {cliente.apellido}' if cliente else 'Desconocido',
        })


class TransferenciaEntranteView(APIView):
    """
    Servicio adicional: Recibir transferencia entrante.
    POST /api/v1/transferencias/entrantes/

    Registra una transferencia entrante desde otro sistema.
    """
    permission_classes = [IsAuthenticated, EsSistemaExterno]

    @transaction.atomic
    def post(self, request):
        cuenta_destino_id = request.data.get('cuenta_destino')
        monto = request.data.get('monto')
        descripcion = request.data.get('descripcion', '')
        identificador_externo = request.data.get('identificador_externo', '')

        if not cuenta_destino_id or not monto:
            return Response(
                {'detail': 'Se requieren cuenta_destino y monto.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            monto = int(monto)
        except (ValueError, TypeError):
            return Response({'detail': 'Monto inválido.'}, status=status.HTTP_400_BAD_REQUEST)

        if monto <= 0:
            return Response({'detail': 'El monto debe ser mayor que cero.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            cuenta_destino = Cuenta.objects.select_for_update().get(pk=cuenta_destino_id)
        except Cuenta.DoesNotExist:
            return Response(
                {'detail': 'Cuenta de destino no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        cliente_destino = Cliente.objects.filter(user=cuenta_destino.user).first()
        if not cliente_destino or not cliente_destino.activo:
            return Response(
                {'detail': 'La cuenta de destino no está habilitada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tarjeta_destino = cliente_destino.tarjetas.first()
        if not tarjeta_destino:
            return Response(
                {'detail': 'La cuenta de destino no tiene tarjeta asociada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if tarjeta_destino.estado != 'Activa':
            return Response(
                {'detail': 'La tarjeta de destino no está activa.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar identificador_externo único para evitar duplicados
        if identificador_externo:
            if Movimiento.objects.filter(
                descripcion__icontains=f'identificador_externo: {identificador_externo}'
            ).exists():
                return Response(
                    {'detail': 'Ya existe una transferencia con ese identificador externo.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Acreditar saldo
        tarjeta_destino.saldo += monto
        tarjeta_destino.save()

        # Crear instrumento destino si no existe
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

        # Para una transferencia entrante, necesitamos un origen sintético
        # Crear un instrumento sintético para el origen externo
        instrumento_origen_sintetico = InstrumentoFinanciero.objects.create(
            tipo='EXTERNO',
            banco=tarjeta_destino.banco,
            titular='Sistema Externo',
            alias=f'Externo-{identificador_externo or "desconocido"}',
            activo=True,
        )

        # Registrar movimiento
        movimiento = Movimiento.objects.create(
            origen=instrumento_origen_sintetico,
            destino=instrumento_destino,
            monto=monto,
            estado='Completado',
            descripcion=descripcion or f'Transferencia entrante externa: {identificador_externo}',
        )

        # Registrar transacción
        Transaccion.objects.create(
            cuenta=cuenta_destino,
            evento=f'Transferencia entrante externa: {identificador_externo}',
            monto=monto,
            tipo='CARGA',
            estado='Aprobado',
            folio=f'ENT-{timezone.now().strftime("%Y%m%d%H%M%S")}-{movimiento.id}',
            saldo_antes=tarjeta_destino.saldo - monto,
            saldo_nuevo=tarjeta_destino.saldo,
        )

        _log_auditoria_v1(
            request.user, 'transferencia_entrante',
            f'Transferencia entrante ${monto} a {cliente_destino} (externo: {identificador_externo})',
            request.path, 'POST'
        )

        return Response(
            TransferenciaExternaRespuestaSerializer({
                'id': movimiento.id,
                'estado': movimiento.estado,
                'monto': movimiento.monto,
                'identificador_externo': identificador_externo,
            }).data,
            status=status.HTTP_201_CREATED,
        )


class EstadoTransferenciaView(APIView):
    """
    Servicio adicional: Consultar estado de transferencia.
    GET /api/v1/transferencias/{id}/estado/
    """
    permission_classes = [IsAuthenticated, EsSistemaExterno]

    def get(self, request, pk):
        try:
            movimiento = Movimiento.objects.get(pk=pk)
        except Movimiento.DoesNotExist:
            return Response(
                {'detail': 'Transferencia no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Solo permitir ver transferencias donde participa la cuenta del sistema
        cuenta = _obtener_cuenta_de_sistema(request.user)
        if cuenta is not None:
            cliente = Cliente.objects.filter(user=cuenta.user).first()
            tarjeta = cliente.tarjetas.first() if cliente else None
            propios = InstrumentoFinanciero.objects.filter(tarjeta=tarjeta) if tarjeta else []
            if movimiento.origen not in propios and movimiento.destino not in propios:
                return Response(
                    {'detail': 'No tiene permiso para ver esta transferencia.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        return Response({
            'id': movimiento.id,
            'estado': movimiento.estado,
            'monto': movimiento.monto,
            'fecha': movimiento.fecha,
            'descripcion': movimiento.descripcion,
        })
