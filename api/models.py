"""
Modelos de la app API.
Este archivo existe principalmente para registrar la app 'api' en INSTALLED_APPS.
Los modelos de datos residen en core/models.py y se reutilizan desde aquí.
"""
from django.db import models


class AuditoriaAPI(models.Model):
    """Registro de operaciones realizadas a través de la API REST."""
    usuario = models.CharField(max_length=150, blank=True)
    accion = models.CharField(max_length=50)
    detalle = models.CharField(max_length=255, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    endpoint = models.CharField(max_length=200, blank=True)
    metodo_http = models.CharField(max_length=10, blank=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Auditoría API'
        verbose_name_plural = 'Auditorías API'

    def __str__(self):
        return f'{self.usuario} - {self.accion} - {self.fecha}'
