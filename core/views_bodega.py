"""
Panel web interno: BeatPay como Cliente B2B de MusicPro Bodega.

Ruta: /panel/bodega (solo staff).
Desde el navegador se ejecutan las 3 consultas hacia la bodega:
  - Catálogo de productos
  - Stock por SKU
  - Solicitud de productos
El resultado (código HTTP, mensaje y JSON) se muestra en la misma página,
junto con las últimas llamadas registradas en Auditoria.
"""
import json
import uuid

from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render

from api.services.cliente_bodega import ClienteBodegaMusicPro
from .models import Auditoria


def _es_staff(user):
    return user.is_staff


def _referencia_nueva():
    """Referencia única para cada solicitud (la bodega responde 409 si se repite)."""
    return f'BP-{uuid.uuid4().hex[:10].upper()}'


@login_required
@user_passes_test(_es_staff, login_url='dashboard')
def panel_bodega(request):
    resultado = None
    accion = ''
    form = {
        'sku_stock': 'SKU-GTR-001',
        'sku_solicitud': 'SKU-GTR-001',
        'cantidad': 1,
        'sucursal': 'SUC-01',
        'referencia': _referencia_nueva(),
        'filtro_sku': '',
        'filtro_nombre': '',
    }

    if request.method == 'POST':
        accion = request.POST.get('accion', '')
        cliente = ClienteBodegaMusicPro(usuario_beatpay=request.user.username)

        if accion == 'productos':
            form['filtro_sku'] = request.POST.get('filtro_sku', '').strip()
            form['filtro_nombre'] = request.POST.get('filtro_nombre', '').strip()
            resultado = cliente.listar_productos(
                limite=25, sku=form['filtro_sku'], nombre=form['filtro_nombre'],
            )

        elif accion == 'stock':
            form['sku_stock'] = request.POST.get('sku', '').strip()
            if form['sku_stock']:
                resultado = cliente.consultar_stock(form['sku_stock'])
            else:
                resultado = {'ok': False, 'status': None, 'datos': None,
                             'error': 'Debes ingresar un SKU.'}

        elif accion == 'solicitud':
            form['sku_solicitud'] = request.POST.get('sku', '').strip()
            form['sucursal'] = request.POST.get('sucursal', '').strip() or 'SUC-01'
            referencia = request.POST.get('referencia', '').strip() or _referencia_nueva()
            try:
                cantidad = int(request.POST.get('cantidad', '1'))
            except ValueError:
                cantidad = 0
            form['cantidad'] = cantidad
            if not form['sku_solicitud'] or cantidad <= 0:
                resultado = {'ok': False, 'status': None, 'datos': None,
                             'error': 'SKU obligatorio y cantidad mayor que cero.'}
            else:
                resultado = cliente.crear_solicitud(
                    referencia, form['sku_solicitud'], cantidad, form['sucursal'],
                )
            # Se propone una referencia nueva para la siguiente solicitud.
            form['referencia'] = _referencia_nueva()
        else:
            resultado = {'ok': False, 'status': None, 'datos': None,
                         'error': 'Acción no reconocida.'}

    # Lista de productos para mostrar en tabla (la bodega responde una lista;
    # si viniera paginada, se toman los 'results').
    productos = []
    if resultado and resultado['ok'] and accion == 'productos':
        datos = resultado['datos']
        if isinstance(datos, dict):
            datos = datos.get('results', [])
        productos = (datos or [])[:25]

    json_texto = ''
    if resultado and resultado['datos'] is not None:
        json_texto = json.dumps(resultado['datos'], indent=2, ensure_ascii=False)

    ultimas = Auditoria.objects.filter(accion__startswith='bodega_')[:10]

    return render(request, 'panel_bodega.html', {
        'resultado': resultado,
        'accion': accion,
        'form': form,
        'productos': productos,
        'json_texto': json_texto,
        'ultimas': ultimas,
    })
