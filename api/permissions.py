from rest_framework import permissions


class EsUsuarioPropio(permissions.BasePermission):
    """Permite acceder solo si el usuario autenticado es el dueño del objeto."""
    def has_object_permission(self, request, view, obj):
        return obj.user == request.user or obj.pk == request.user.pk


class EsStaffOCuentaPropia(permissions.BasePermission):
    """Permite acceso a staff o al dueño de la cuenta."""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # obj puede ser una Cuenta, Tarjeta, etc.
        usuario = getattr(obj, 'user', None) or getattr(obj, 'cliente', None)
        if usuario and hasattr(usuario, 'user'):
            usuario = usuario.user
        return request.user.is_staff or usuario == request.user


from rest_framework import permissions


class EsUsuarioPropio(permissions.BasePermission):
    """Permite acceder solo si el usuario autenticado es el dueño del objeto."""
    def has_object_permission(self, request, view, obj):
        return obj.user == request.user or obj.pk == request.user.pk


class EsStaffOCuentaPropia(permissions.BasePermission):
    """Permite acceso a staff o al dueño de la cuenta."""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # obj puede ser una Cuenta, Tarjeta, etc.
        usuario = getattr(obj, 'user', None) or getattr(obj, 'cliente', None)
        if usuario and hasattr(usuario, 'user'):
            usuario = usuario.user
        return request.user.is_staff or usuario == request.user


class EsSistemaExterno(permissions.BasePermission):
    """Permite acceso solo a sistemas externos autenticados (grupo 'sistemas_externos')."""
    def has_permission(self, request, view):
        u = request.user
        return bool(
            u and u.is_authenticated and u.groups.filter(name='sistemas_externos').exists()
        )
