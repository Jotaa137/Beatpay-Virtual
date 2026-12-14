"""
Serializadores para la API de BeatPay Virtual.

Utilizan los modelos existentes de core.models y exponen solo los campos
necesarios para el frontend React y la integración con Transporte.
"""
from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth import authenticate

from core.models import (
    Cliente,
    Cuenta,
    Tarjeta,
    InstrumentoFinanciero,
    Movimiento,
    Transaccion,
)


# =============================================================================
# Serializadores de autenticación
# =============================================================================

class UsuarioSerializer(serializers.ModelSerializer):
    """Serializador básico de usuario (sin datos sensibles)."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff']
        read_only_fields = fields


class LoginSerializer(serializers.Serializer):
    """Serializador para inicio de sesión."""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, datos):
        username = datos.get('username')
        password = datos.get('password')
        usuario = authenticate(username=username, password=password)
        if not usuario:
            raise serializers.ValidationError('Credenciales inválidas.')
        if not usuario.is_active:
            raise serializers.ValidationError('Usuario inactivo.')
        datos['usuario'] = usuario
        return datos


# =============================================================================
# Serializadores de Cuenta
# =============================================================================

class CuentaSerializer(serializers.ModelSerializer):
    """Serializador de cuenta bancaria."""
    usuario = serializers.SerializerMethodField()
    saldo = serializers.SerializerMethodField()

    class Meta:
        model = Cuenta
        fields = ['id', 'usuario', 'presupuesto', 'solicitud_cupo', 'saldo']
        read_only_fields = ['id', 'usuario', 'saldo', 'presupuesto', 'solicitud_cupo']

    def get_usuario(self, obj):
        return obj.user.username if obj.user else None

    def get_saldo(self, obj):
        """El saldo se obtiene de la tarjeta asociada al cliente del usuario."""
        if obj.user:
            try:
                cliente = Cliente.objects.get(user=obj.user)
                tarjeta = cliente.tarjetas.first()
                if tarjeta:
                    return tarjeta.saldo
            except Cliente.DoesNotExist:
                pass
        return 0


class CuentaResumenSerializer(serializers.ModelSerializer):
    """Versión simplificada para listados."""
    class Meta:
        model = Cuenta
        fields = ['id', 'presupuesto', 'solicitud_cupo']


# =============================================================================
# Serializadores de Tarjeta
# =============================================================================

class TarjetaSerializer(serializers.ModelSerializer):
    """Serializador de tarjeta."""
    cliente_nombre = serializers.SerializerMethodField()
    banco_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Tarjeta
        fields = [
            'id', 'numero', 'tipo', 'estado', 'saldo',
            'fecha_emision', 'fecha_vencimiento',
            'cliente', 'cliente_nombre', 'banco', 'banco_nombre',
        ]
        read_only_fields = ['id', 'numero', 'tipo', 'fecha_emision', 'saldo', 'cliente', 'banco']

    def get_cliente_nombre(self, obj):
        return f'{obj.cliente.nombre} {obj.cliente.apellido}' if obj.cliente else None

    def get_banco_nombre(self, obj):
        return obj.banco.nombre if obj.banco else None


class TarjetaResumenSerializer(serializers.ModelSerializer):
    """Versión simplificada para listados."""
    class Meta:
        model = Tarjeta
        fields = ['id', 'numero', 'tipo', 'estado', 'saldo']


# =============================================================================
# Serializadores de Movimiento
# =============================================================================

class MovimientoSerializer(serializers.ModelSerializer):
    """Serializador de movimiento."""
    origen_alias = serializers.SerializerMethodField()
    destino_alias = serializers.SerializerMethodField()

    class Meta:
        model = Movimiento
        fields = [
            'id', 'origen', 'destino', 'monto', 'fecha',
            'estado', 'descripcion',
            'origen_alias', 'destino_alias',
        ]
        read_only_fields = ['id', 'fecha', 'estado']

    def get_origen_alias(self, obj):
        return obj.origen.alias if obj.origen else None

    def get_destino_alias(self, obj):
        return obj.destino.alias if obj.destino else None


# =============================================================================
# Serializadores de Transacción
# =============================================================================

class TransaccionSerializer(serializers.ModelSerializer):
    """Serializador de transacción."""
    class Meta:
        model = Transaccion
        fields = [
            'id', 'cuenta', 'evento', 'monto', 'tipo',
            'estado', 'folio', 'saldo_antes', 'saldo_nuevo', 'fecha',
        ]
        read_only_fields = ['id', 'folio', 'fecha']


# =============================================================================
# Serializadores de Transferencia
# =============================================================================

class TransferenciaSerializer(serializers.Serializer):
    """Serializador para registrar una transferencia."""
    cuenta_origen = serializers.IntegerField(required=True)
    cuenta_destino = serializers.IntegerField(required=True)
    monto = serializers.IntegerField(required=True, min_value=1)
    descripcion = serializers.CharField(required=False, allow_blank=True, default='')
    referencia_externa = serializers.CharField(required=False, allow_blank=True, default='')


class TransferenciaRespuestaSerializer(serializers.Serializer):
    """Serializador para la respuesta de una transferencia."""
    id = serializers.IntegerField()
    estado = serializers.CharField()
    monto = serializers.IntegerField()
    fecha = serializers.DateTimeField()
    descripcion = serializers.CharField()


# =============================================================================
# Serializadores de Instrumento Financiero
# =============================================================================

class InstrumentoFinancieroSerializer(serializers.ModelSerializer):
    """Serializador de instrumento financiero."""
    class Meta:
        model = InstrumentoFinanciero
        fields = [
            'id', 'uuid', 'tipo', 'banco', 'tarjeta',
            'titular', 'alias', 'activo', 'fecha_creacion',
        ]
        read_only_fields = ['id', 'uuid', 'fecha_creacion']


# =============================================================================
# Serializadores de Cliente
# =============================================================================

class ClienteSerializer(serializers.ModelSerializer):
    """Serializador de cliente."""
    class Meta:
        model = Cliente
        fields = [
            'id', 'user', 'rut', 'nombre', 'apellido', 'email',
            'telefono', 'direccion', 'fecha_registro', 'activo',
        ]
        read_only_fields = ['id', 'fecha_registro']


# =============================================================================
# Serializadores para API de integración (v1)
# =============================================================================

class CuentaPropiaSerializer(serializers.Serializer):
    """Serializador para la cuenta propia de un sistema externo."""
    id = serializers.IntegerField()
    titular = serializers.CharField()
    estado = serializers.CharField()
    tipo = serializers.CharField()


class SaldoPropioSerializer(serializers.Serializer):
    """Serializador para el saldo propio."""
    id = serializers.IntegerField()
    saldo_disponible = serializers.IntegerField()
    moneda = serializers.CharField(default='CLP')
    estado = serializers.CharField()


class TransferenciaExternaSerializer(serializers.Serializer):
    """Serializador para transferencias desde sistema externo."""
    cuenta_origen = serializers.IntegerField(required=True)
    cuenta_destino = serializers.IntegerField(required=True)
    monto = serializers.IntegerField(required=True, min_value=1)
    descripcion = serializers.CharField(required=False, allow_blank=True, default='')
    identificador_externo = serializers.CharField(required=False, allow_blank=True, default='')


class TransferenciaExternaRespuestaSerializer(serializers.Serializer):
    """Serializador para la respuesta de transferencia externa."""
    id = serializers.IntegerField()
    estado = serializers.CharField()
    monto = serializers.IntegerField()
    identificador_externo = serializers.CharField(required=False, allow_blank=True, default='')
