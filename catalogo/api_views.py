from rest_framework import viewsets
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Producto
from .serializers import ProductoSerializer


class LecturaPublicaEscrituraStaff(BasePermission):
    """GET/HEAD/OPTIONS son públicos; POST/PUT/PATCH/DELETE exigen un usuario staff.

    - Sin token válido  -> 401 (lo decide DRF porque JWTAuthentication define WWW-Authenticate).
    - Con token de un usuario que no es staff -> 403.
    """

    message = "Se requiere un usuario administrador (staff) para modificar el catálogo."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.is_staff)


class ProductoViewSet(viewsets.ModelViewSet):
    """CRUD REST de productos.

    GET    /api/productos/         listado (200)
    POST   /api/productos/         crear (201 / 400)
    GET    /api/productos/<id>/    detalle (200 / 404)
    PUT    /api/productos/<id>/    reemplazo completo (200 / 400 / 404)
    PATCH  /api/productos/<id>/    actualización parcial (200 / 400 / 404)
    DELETE /api/productos/<id>/    retiro del catálogo (204 / 404)
    """

    serializer_class = ProductoSerializer
    permission_classes = [LecturaPublicaEscrituraStaff]
    # Solo productos activos: un producto retirado deja de existir para la API (404).
    queryset = Producto.objects.filter(activo=True).select_related("categoria", "marca", "unidad").order_by("id")

    def perform_destroy(self, instance):
        # Borrado lógico, igual que el sitio web: el historial de ventas e inventario
        # referencia al producto con claves protegidas y no debe perderse.
        instance.activo = False
        instance.save(update_fields=["activo", "actualizado"])


class TokenObtenerView(TokenObtainPairView):
    """POST /api/token/ -> {"access": ..., "refresh": ...} con límite de intentos."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "token"
