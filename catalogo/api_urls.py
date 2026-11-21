from django.urls import path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .api_views import ProductoViewSet, TokenObtenerView

router = SimpleRouter()
router.register("productos", ProductoViewSet, basename="producto")

urlpatterns = [
    path("token/", TokenObtenerView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    *router.urls,
]
