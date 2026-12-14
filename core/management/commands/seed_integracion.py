"""
Datos de prueba para que MusicPro Bodega consuma la API /api/v1/ de BeatPay.

Uso:
    python manage.py seed_integracion

Asegura (sin duplicar si se ejecuta varias veces):
  - Grupo 'sistemas_externos' (requerido por el permiso EsSistemaExterno).
  - Usuario 'bodega_musicpro' (clave 'MusicPro2026!') dentro del grupo, con
    Cliente activo, Cuenta y Tarjeta activa con saldo inicial de $500.000 CLP.
  - Usuario destino 'juan' con Cliente activo, Cuenta y Tarjeta activa, para
    recibir transferencias.
Al final imprime los IDs de las cuentas (son los que usa la bodega en
cuenta_origen / cuenta_destino).
"""
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Banco, Cliente, Cuenta, InstrumentoFinanciero, Tarjeta

SALDO_INICIAL_SISTEMA = 500000


class Command(BaseCommand):
    help = 'Crea el usuario de integración bodega_musicpro y una cuenta destino (juan)'

    def _asegurar_usuario(self, username, password, nombre, apellido, saldo_inicial,
                          forzar_password=False):
        """Crea (o completa) usuario + cliente + cuenta + tarjeta activa + instrumento."""
        banco, _ = Banco.objects.get_or_create(
            codigo='BEATPAY',
            defaults={'nombre': 'BeatPay', 'es_interno': True},
        )

        user, creado = User.objects.get_or_create(
            username=username,
            defaults={'first_name': nombre, 'last_name': apellido, 'is_active': True},
        )
        if creado or forzar_password:
            user.set_password(password)
        user.is_active = True
        user.save()

        cliente, _ = Cliente.objects.get_or_create(
            user=user,
            defaults={'nombre': nombre, 'apellido': apellido, 'email': user.email},
        )
        if not cliente.activo:
            cliente.activo = True
            cliente.save(update_fields=['activo'])

        cuenta, _ = Cuenta.objects.get_or_create(user=user)

        # Las vistas v1 usan cliente.tarjetas.first(): esa tarjeta debe estar activa.
        tarjeta = cliente.tarjetas.first()
        if tarjeta is None:
            tarjeta = Tarjeta.objects.create(
                cliente=cliente, banco=banco, estado='Activa', saldo=saldo_inicial,
            )
        elif tarjeta.estado != 'Activa':
            tarjeta.estado = 'Activa'
            tarjeta.save(update_fields=['estado'])

        InstrumentoFinanciero.objects.get_or_create(
            tarjeta=tarjeta,
            defaults={
                'tipo': 'INTERNO',
                'banco': tarjeta.banco or banco,
                'titular': str(cliente),
                'alias': f'Tarjeta {tarjeta.numero[-4:]}',
            },
        )
        return user, cliente, cuenta, tarjeta, creado

    @transaction.atomic
    def handle(self, *args, **options):
        grupo, _ = Group.objects.get_or_create(name='sistemas_externos')

        # 1) Sistema externo: MusicPro Bodega
        user_b, cliente_b, cuenta_b, tarjeta_b, creado_b = self._asegurar_usuario(
            'bodega_musicpro', 'MusicPro2026!', 'MusicPro', 'Bodega',
            SALDO_INICIAL_SISTEMA, forzar_password=True,
        )
        user_b.groups.add(grupo)

        # 2) Cuenta destino para recibir transferencias
        user_j, cliente_j, cuenta_j, tarjeta_j, creado_j = self._asegurar_usuario(
            'juan', 'beatpay123', 'Juan', 'Pérez', 50000,
        )

        self.stdout.write(self.style.SUCCESS('Datos de integración listos:'))
        for etiqueta, u, c, cu, t, creado in [
            ('Sistema externo', user_b, cliente_b, cuenta_b, tarjeta_b, creado_b),
            ('Cuenta destino ', user_j, cliente_j, cuenta_j, tarjeta_j, creado_j),
        ]:
            saldo = f'{t.saldo:,}'.replace(',', '.')  # 500000 -> 500.000
            estado_usuario = 'creado' if creado else 'ya existía'
            self.stdout.write(
                f'  {etiqueta}: usuario={u.username} (user_id={u.id}, {estado_usuario}) | '
                f'cliente_id={c.id} | CUENTA_ID={cu.id} | '
                f'tarjeta_id={t.id} ({t.estado}, saldo ${saldo})'
            )
        self.stdout.write(
            f'  Grupo "{grupo.name}": bodega_musicpro incluido = '
            f'{user_b.groups.filter(pk=grupo.pk).exists()}'
        )
