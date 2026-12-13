"""
URLs de la API de integración `/api/v1/`.

Permite que otros sistemas (como Transporte) se comuniquen con BeatPay Virtual.
"""
from django.urls import path

from api.views_v1 import (
    CuentaPropiaView,
    SaldoPropioView,
    TransferenciaExternaView,
    ValidacionCuentaView,
    TransferenciaEntranteView,
    EstadoTransferenciaView,
)

urlpatterns = [
    # Servicios proveedor (Tarjeta como proveedor)
    path('cuentas/propia/', CuentaPropiaView.as_view(), name='v1_cuenta_propia'),
    path('cuentas/propia/saldo/', SaldoPropioView.as_view(), name='v1_cuenta_propia_saldo'),
    path('transferencias/', TransferenciaExternaView.as_view(), name='v1_transferencia'),

    # Servicios adicionales
    path('cuentas/validacion/', ValidacionCuentaView.as_view(), name='v1_cuenta_validacion'),
    path('transferencias/entrantes/', TransferenciaEntranteView.as_view(), name='v1_transferencia_entrante'),
    path('transferencias/<int:pk>/estado/', EstadoTransferenciaView.as_view(), name='v1_transferencia_estado'),
]
