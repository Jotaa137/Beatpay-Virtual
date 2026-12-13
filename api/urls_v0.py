"""
URLs de la API interna `/api/v0/`.

Utilizada exclusivamente por el frontend React para trabajar con el backend
de BeatPay Virtual (sistema Tarjeta).
"""
from django.urls import path

from api.views_v0 import (
    LoginView,
    LogoutView,
    UsuarioMeView,
    CuentaListView,
    CuentaDetalleView,
    CuentaCrearView,
    CuentaActualizarView,
    CuentaSaldoView,
    CuentaMovimientosView,
    TarjetaListView,
    TarjetaDetalleView,
    TarjetaCrearView,
    TarjetaActualizarView,
    TarjetaBloquearView,
    TarjetaActivarView,
    MovimientoListView,
    MovimientoDetalleView,
    TransaccionListView,
    TransaccionDetalleView,
    TransferenciaCrearView,
    TransferenciaEstadoView,
    InstrumentoListView,
    ClienteListView,
    ClienteDetalleView,
)

urlpatterns = [
    # Autenticación JWT
    path('auth/login/', LoginView.as_view(), name='v0_login'),
    path('auth/refresh/', LogoutView.as_view(), name='v0_logout'),
    path('auth/me/', UsuarioMeView.as_view(), name='v0_me'),

    # Cuentas
    path('cuentas/', CuentaListView.as_view(), name='v0_cuenta_list'),
    path('cuentas/crear/', CuentaCrearView.as_view(), name='v0_cuenta_crear'),
    path('cuentas/<int:pk>/', CuentaDetalleView.as_view(), name='v0_cuenta_detalle'),
    path('cuentas/<int:pk>/actualizar/', CuentaActualizarView.as_view(), name='v0_cuenta_actualizar'),
    path('cuentas/<int:pk>/saldo/', CuentaSaldoView.as_view(), name='v0_cuenta_saldo'),
    path('cuentas/<int:pk>/movimientos/', CuentaMovimientosView.as_view(), name='v0_cuenta_movimientos'),

    # Tarjetas
    path('tarjetas/', TarjetaListView.as_view(), name='v0_tarjeta_list'),
    path('tarjetas/crear/', TarjetaCrearView.as_view(), name='v0_tarjeta_crear'),
    path('tarjetas/<int:pk>/', TarjetaDetalleView.as_view(), name='v0_tarjeta_detalle'),
    path('tarjetas/<int:pk>/actualizar/', TarjetaActualizarView.as_view(), name='v0_tarjeta_actualizar'),
    path('tarjetas/<int:pk>/bloquear/', TarjetaBloquearView.as_view(), name='v0_tarjeta_bloquear'),
    path('tarjetas/<int:pk>/activar/', TarjetaActivarView.as_view(), name='v0_tarjeta_activar'),

    # Movimientos
    path('movimientos/', MovimientoListView.as_view(), name='v0_movimiento_list'),
    path('movimientos/<int:pk>/', MovimientoDetalleView.as_view(), name='v0_movimiento_detalle'),

    # Transacciones
    path('transacciones/', TransaccionListView.as_view(), name='v0_transaccion_list'),
    path('transacciones/<int:pk>/', TransaccionDetalleView.as_view(), name='v0_transaccion_detalle'),

    # Transferencias
    path('transferencias/', TransferenciaCrearView.as_view(), name='v0_transferencia_crear'),
    path('transferencias/<int:pk>/estado/', TransferenciaEstadoView.as_view(), name='v0_transferencia_estado'),

    # Instrumentos financieros
    path('instrumentos/', InstrumentoListView.as_view(), name='v0_instrumento_list'),

    # Clientes (solo staff)
    path('clientes/', ClienteListView.as_view(), name='v0_cliente_list'),
    path('clientes/<int:pk>/', ClienteDetalleView.as_view(), name='v0_cliente_detalle'),
]
