from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from .forms import sincronizar_precio_y_stock
from .models import Producto, UnidadMedida


class ProductoSerializer(serializers.ModelSerializer):
    """Representación JSON de un producto del catálogo.

    ``Producto`` no guarda precio ni stock (esquema normalizado): el precio vive en
    ``PrecioProducto`` y el stock se calcula desde ``MovimientoInventario``. Por eso
    ``precio`` y ``stock`` se leen de las propiedades del modelo y, al escribir, se
    persisten con ``sincronizar_precio_y_stock`` (la misma función del formulario web).
    """

    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True)
    precio = serializers.DecimalField(
        source="precio_vigente", max_digits=12, decimal_places=2, min_value=Decimal("0")
    )
    stock = serializers.DecimalField(
        source="stock_total", max_digits=12, decimal_places=2, min_value=Decimal("0")
    )

    class Meta:
        model = Producto
        fields = (
            "id",
            "sku",
            "nombre",
            "descripcion",
            "categoria",
            "categoria_nombre",
            "marca",
            "unidad",
            "punto_reorden",
            "imagen_url",
            "activo",
            "precio",
            "stock",
        )
        read_only_fields = ("id",)
        # Si no se envía la unidad se usa la primera registrada (ver validate()).
        extra_kwargs = {"unidad": {"required": False}}

    # --- Validaciones -------------------------------------------------------
    def validate_nombre(self, valor):
        valor = valor.strip()
        if len(valor) < 3:
            raise serializers.ValidationError("El nombre debe tener al menos 3 caracteres.")
        return valor

    def validate_sku(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError("El SKU no puede estar vacío.")
        return valor

    def validate(self, atributos):
        if self.instance is None and "unidad" not in atributos:
            unidad = UnidadMedida.objects.order_by("pk").first()
            if unidad is None:
                raise serializers.ValidationError({"unidad": "No hay unidades de medida registradas."})
            atributos["unidad"] = unidad
        return atributos

    # --- Escritura ----------------------------------------------------------
    @transaction.atomic
    def create(self, validated_data):
        precio = validated_data.pop("precio_vigente")
        stock = validated_data.pop("stock_total")
        producto = Producto.objects.create(**validated_data)
        sincronizar_precio_y_stock(producto, precio, stock, usuario="api")
        return producto

    @transaction.atomic
    def update(self, instance, validated_data):
        precio = validated_data.pop("precio_vigente", None)
        stock = validated_data.pop("stock_total", None)
        instance = super().update(instance, validated_data)
        if precio is not None or stock is not None:
            sincronizar_precio_y_stock(
                instance,
                precio if precio is not None else instance.precio_vigente,
                stock if stock is not None else instance.stock_total,
                usuario="api",
            )
        return instance
