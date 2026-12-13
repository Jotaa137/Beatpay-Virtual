"""
URLs de la app API.
Incluye las rutas de la API interna (/api/v0/) y la API de integración (/api/v1/).
"""
from django.urls import path, include

urlpatterns = [
    path('v0/', include('api.urls_v0')),
    path('v1/', include('api.urls_v1')),
]
