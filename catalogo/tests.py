import json

from django.contrib import admin
from django.contrib.auth import authenticate, get_user_model
from django.core.management import call_command
from django.core.cache import cache
from django.core.management import get_commands
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Categoria, ConsultaCliente, MovimientoInventario, Producto, UnidadMedida, Venta


class CrisFerreteriasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("poblar_crisferreterias", verbosity=0)

    def test_backend_configurado(self):
        with connection.cursor() as cursor:
            if connection.vendor == "mysql":
                cursor.execute("SELECT VERSION(), DATABASE()")
                version, database = cursor.fetchone()
                self.assertIn("MariaDB", version)
                self.assertEqual(database.lower(), "crisferreterias_test")
            else:
                self.assertEqual(connection.vendor, "sqlite")
                cursor.execute("SELECT sqlite_version()")
                self.assertRegex(cursor.fetchone()[0], r"^\d+\.\d+")

    def test_hay_40_productos_normalizados(self):
        self.assertEqual(Producto.objects.filter(activo=True).count(), 40)
        producto = Producto.objects.select_related("categoria", "unidad").first()
        self.assertTrue(producto.sku)
        self.assertTrue(producto.categoria.nombre)
        self.assertGreaterEqual(producto.precio_vigente, 0)
        self.assertFalse(any(campo.name in {"precio", "stock"} for campo in Producto._meta.fields))

    def test_catalogo_detalle_y_api_consultan_bd(self):
        producto = Producto.objects.get(sku="HEL-001")
        listado = self.client.get("/")
        detalle = self.client.get(reverse("catalogo:detalle", args=[producto.pk]))
        api = self.client.get(reverse("catalogo:api_productos"))
        self.assertEqual(listado.status_code, 200)
        self.assertTemplateUsed(listado, "catalogo/lista.html")
        self.assertContains(listado, producto.nombre)
        self.assertContains(listado, 'href="/admin/"')
        self.assertContains(listado, "Administración")
        self.assertContains(listado, "MariaDB activa" if connection.vendor == "mysql" else "SQLite local")
        self.assertEqual(detalle.status_code, 200)
        self.assertContains(detalle, producto.sku)
        self.assertEqual(api.status_code, 200)
        self.assertEqual(api.json()["total"], 40)

    def test_todos_los_modulos_responden(self):
        for nombre in [
            "panel",
            "punto_venta",
            "ventas",
            "logistica",
            "rrhh",
            "produccion",
            "finanzas",
            "configuracion",
        ]:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.get(reverse(f"catalogo:{nombre}")).status_code, 200)

    def test_pos_registra_venta_y_descuenta_stock(self):
        producto = Producto.objects.get(sku="HEL-001")
        stock_antes = producto.stock_total
        ventas_antes = Venta.objects.count()
        response = self.client.post(
            reverse("catalogo:registrar_venta_pos"),
            data=json.dumps({"items": [{"id": producto.pk, "quantity": 1}]}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertEqual(Venta.objects.count(), ventas_antes + 1)
        producto.refresh_from_db()
        self.assertEqual(producto.stock_total, stock_antes - 1)
        self.assertTrue(
            MovimientoInventario.objects.filter(
                producto=producto,
                referencia__startswith=response.json()["numero"],
            ).exists()
        )

    def test_admin_registra_entidades_operacionales(self):
        self.assertIn(Producto, admin.site._registry)
        self.assertIn(Venta, admin.site._registry)

    def test_poblamiento_crea_superusuario(self):
        usuario = authenticate(username="admin", password="jarax")
        self.assertIsNotNone(usuario)
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.is_superuser)

    def test_runserver_personalizado_es_activo(self):
        self.assertEqual(get_commands()["runserver"], "catalogo")

    def test_crud_web_crea_edita_y_retira_producto(self):
        categoria = Categoria.objects.first()
        unidad = UnidadMedida.objects.first()
        crear = self.client.post(
            reverse("catalogo:producto_crear"),
            {
                "sku": "ES3-001",
                "nombre": "Producto de prueba ES3",
                "descripcion": "Producto creado desde el formulario web.",
                "categoria": categoria.pk,
                "marca": "",
                "unidad": unidad.pk,
                "punto_reorden": 2,
                "imagen_url": "",
                "activo": "on",
                "precio": "12990",
                "stock": "4",
            },
        )
        self.assertEqual(crear.status_code, 302)
        producto = Producto.objects.get(sku="ES3-001")
        self.assertEqual(producto.precio_vigente, 12990)
        self.assertEqual(producto.stock_total, 4)
        editar = self.client.post(
            reverse("catalogo:producto_editar", args=[producto.pk]),
            {
                "sku": producto.sku,
                "nombre": "Producto ES3 editado",
                "descripcion": producto.descripcion,
                "categoria": categoria.pk,
                "marca": "",
                "unidad": unidad.pk,
                "punto_reorden": 2,
                "imagen_url": "",
                "activo": "on",
                "precio": "13990",
                "stock": "6",
            },
        )
        self.assertEqual(editar.status_code, 302)
        producto.refresh_from_db()
        self.assertEqual(producto.nombre, "Producto ES3 editado")
        self.assertEqual(producto.stock_total, 6)
        retirar = self.client.post(reverse("catalogo:producto_eliminar", args=[producto.pk]))
        self.assertEqual(retirar.status_code, 302)
        producto.refresh_from_db()
        self.assertFalse(producto.activo)

    def test_reportes_orm_y_navegacion(self):
        categorias = self.client.get(reverse("catalogo:reporte_categorias"))
        stock = self.client.get(reverse("catalogo:reporte_stock_critico"))
        self.assertEqual(categorias.status_code, 200)
        self.assertContains(categorias, "Resumen por categoría")
        self.assertContains(categorias, "Precio promedio")
        self.assertEqual(stock.status_code, 200)
        self.assertContains(stock, "Stock crítico")
        self.assertContains(stock, "Reporte ORM 02")

    def test_consulta_cliente_model_form_y_sesion(self):
        producto = Producto.objects.get(sku="HEL-001")
        invalida = self.client.post(
            reverse("catalogo:consulta_cliente"),
            {"nombre": "A", "correo": "correo-invalido", "producto_interes": producto.pk, "mensaje": "corto"},
        )
        self.assertEqual(invalida.status_code, 200)
        self.assertEqual(ConsultaCliente.objects.count(), 0)
        valida = self.client.post(
            reverse("catalogo:consulta_cliente"),
            {
                "nombre": "Cliente de prueba",
                "correo": "cliente@example.com",
                "producto_interes": producto.pk,
                "mensaje": "Necesito conocer disponibilidad y despacho.",
            },
        )
        self.assertEqual(valida.status_code, 200)
        self.assertEqual(ConsultaCliente.objects.count(), 1)
        self.assertContains(valida, "Consulta enviada correctamente")
        for item in Producto.objects.order_by("pk")[:4]:
            self.client.get(reverse("catalogo:detalle", args=[item.pk]))
        self.assertEqual(len(self.client.session["productos_visitados"]), 3)


class PoblamientoIdempotenteTests(TestCase):
    def test_poblamiento_no_duplica_productos(self):
        call_command("poblar_crisferreterias", verbosity=0)
        call_command("poblar_crisferreterias", verbosity=0)
        self.assertEqual(Producto.objects.filter(activo=True).count(), 40)


class ApiProductosTests(TestCase):
    """Pruebas de la API REST (ES4): lectura pública, escritura con JWT."""

    @classmethod
    def setUpTestData(cls):
        call_command("poblar_crisferreterias", verbosity=0)
        Usuario = get_user_model()
        cls.staff = Usuario.objects.create_user(username="api_staff", password="clave-api-123", is_staff=True)
        cls.normal = Usuario.objects.create_user(username="api_normal", password="clave-api-123")
        cls.categoria = Categoria.objects.order_by("pk").first()

    def setUp(self):
        cache.clear()  # el límite de intentos de /api/token/ usa la caché

    def cliente(self, usuario=None):
        cliente = APIClient()
        if usuario is not None:
            access = RefreshToken.for_user(usuario).access_token
            cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return cliente

    def datos_validos(self, **cambios):
        datos = {
            "sku": "API-TEST-001",
            "nombre": "Martillo de prueba API",
            "descripcion": "Producto creado por la prueba",
            "categoria": self.categoria.pk,
            "precio": "7990.00",
            "stock": "25",
        }
        datos.update(cambios)
        return datos

    # --- Lectura (pública) --------------------------------------------------
    def test_listado_publico_responde_json_con_40_productos(self):
        respuesta = self.cliente().get("/api/productos/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/json")
        datos = respuesta.json()
        self.assertEqual(len(datos), 40)
        self.assertTrue({"id", "sku", "nombre", "categoria", "precio", "stock"} <= set(datos[0]))

    def test_detalle_existente_200_e_inexistente_404(self):
        producto = Producto.objects.get(sku="HEL-001")
        ok = self.cliente().get(f"/api/productos/{producto.pk}/")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["sku"], "HEL-001")
        self.assertEqual(self.cliente().get("/api/productos/999999/").status_code, 404)

    # --- Escritura sin token / sin permiso ----------------------------------
    def test_post_sin_token_responde_401(self):
        respuesta = self.cliente().post("/api/productos/", self.datos_validos(), format="json")
        self.assertEqual(respuesta.status_code, 401)
        self.assertFalse(Producto.objects.filter(sku="API-TEST-001").exists())

    def test_token_invalido_responde_401(self):
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION="Bearer token.falso.xxx")
        self.assertEqual(cliente.post("/api/productos/", self.datos_validos(), format="json").status_code, 401)

    def test_usuario_no_staff_responde_403(self):
        respuesta = self.cliente(self.normal).post("/api/productos/", self.datos_validos(), format="json")
        self.assertEqual(respuesta.status_code, 403)

    def test_put_y_delete_sin_token_responden_401(self):
        producto = Producto.objects.get(sku="HEL-001")
        url = f"/api/productos/{producto.pk}/"
        self.assertEqual(self.cliente().put(url, self.datos_validos(sku="HEL-001"), format="json").status_code, 401)
        self.assertEqual(self.cliente().delete(url).status_code, 401)

    # --- Escritura con token ------------------------------------------------
    def test_post_valido_crea_producto_con_precio_y_stock(self):
        respuesta = self.cliente(self.staff).post("/api/productos/", self.datos_validos(), format="json")
        self.assertEqual(respuesta.status_code, 201)
        producto = Producto.objects.get(sku="API-TEST-001")
        self.assertEqual(respuesta.json()["id"], producto.pk)
        self.assertEqual(producto.precio_vigente, 7990)
        self.assertEqual(producto.stock_total, 25)
        self.assertEqual(Producto.objects.filter(activo=True).count(), 41)

    def test_post_invalido_responde_400_con_errores_por_campo(self):
        malo = self.datos_validos(nombre="ab", categoria=999999, precio="-5", stock="abc")
        respuesta = self.cliente(self.staff).post("/api/productos/", malo, format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertTrue({"nombre", "categoria", "precio", "stock"} <= set(respuesta.json()))
        self.assertFalse(Producto.objects.filter(sku="API-TEST-001").exists())

    def test_post_sin_campos_obligatorios_responde_400(self):
        respuesta = self.cliente(self.staff).post("/api/productos/", {"nombre": "Solo nombre"}, format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertTrue({"sku", "categoria", "precio", "stock"} <= set(respuesta.json()))

    def test_post_con_sku_duplicado_responde_400(self):
        respuesta = self.cliente(self.staff).post("/api/productos/", self.datos_validos(sku="HEL-001"), format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("sku", respuesta.json())

    def test_put_reemplaza_y_actualiza_precio_y_stock(self):
        producto = Producto.objects.get(sku="HEL-001")
        datos = self.datos_validos(sku="HEL-001", nombre="Taladro actualizado", precio="12345.00", stock="7")
        respuesta = self.cliente(self.staff).put(f"/api/productos/{producto.pk}/", datos, format="json")
        self.assertEqual(respuesta.status_code, 200)
        producto.refresh_from_db()
        self.assertEqual(producto.nombre, "Taladro actualizado")
        self.assertEqual(producto.precio_vigente, 12345)
        self.assertEqual(producto.stock_total, 7)

    def test_put_incompleto_responde_400_y_patch_parcial_200(self):
        producto = Producto.objects.get(sku="HEL-001")
        url = f"/api/productos/{producto.pk}/"
        cliente = self.cliente(self.staff)
        self.assertEqual(cliente.put(url, {"nombre": "Incompleto"}, format="json").status_code, 400)
        parcial = cliente.patch(url, {"nombre": "Solo cambia el nombre"}, format="json")
        self.assertEqual(parcial.status_code, 200)
        self.assertEqual(parcial.json()["nombre"], "Solo cambia el nombre")

    def test_put_sobre_inexistente_responde_404(self):
        respuesta = self.cliente(self.staff).put("/api/productos/999999/", self.datos_validos(), format="json")
        self.assertEqual(respuesta.status_code, 404)

    def test_delete_retira_producto_204_y_luego_404(self):
        producto = Producto.objects.get(sku="HEL-001")
        url = f"/api/productos/{producto.pk}/"
        cliente = self.cliente(self.staff)
        self.assertEqual(cliente.delete(url).status_code, 204)
        producto.refresh_from_db()
        self.assertFalse(producto.activo)
        self.assertEqual(cliente.get(url).status_code, 404)
        self.assertEqual(len(self.cliente().get("/api/productos/").json()), 39)

    # --- JWT ----------------------------------------------------------------
    def test_token_con_credenciales_validas_entrega_access_y_refresh(self):
        respuesta = APIClient().post(
            "/api/token/", {"username": "api_staff", "password": "clave-api-123"}, format="json"
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue({"access", "refresh"} <= set(respuesta.json()))

    def test_token_con_credenciales_invalidas_responde_401(self):
        respuesta = APIClient().post(
            "/api/token/", {"username": "api_staff", "password": "incorrecta"}, format="json"
        )
        self.assertEqual(respuesta.status_code, 401)

    def test_refresh_entrega_un_nuevo_access(self):
        refresh = str(RefreshToken.for_user(self.staff))
        respuesta = APIClient().post("/api/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("access", respuesta.json())
        invalido = APIClient().post("/api/token/refresh/", {"refresh": "no.es.valido"}, format="json")
        self.assertEqual(invalido.status_code, 401)


class PaginaApiRestTests(TestCase):
    """La página /api-rest/ (ES4) muestra endpoints, probador JWT y la escala de apreciación."""

    @classmethod
    def setUpTestData(cls):
        call_command("poblar_crisferreterias", verbosity=0)

    def test_pagina_api_rest_responde_y_muestra_requisitos(self):
        respuesta = self.client.get(reverse("catalogo:api_rest"))
        self.assertEqual(respuesta.status_code, 200)
        for texto in ["/api/productos/", "/api/token/refresh/", "Probador en vivo", "Escala de apreciación", "401"]:
            with self.subTest(texto=texto):
                self.assertContains(respuesta, texto)
        self.assertEqual(len(respuesta.context["indicadores"]), 14)

    def test_navegacion_incluye_api_rest(self):
        respuesta = self.client.get(reverse("catalogo:lista"))
        self.assertContains(respuesta, reverse("catalogo:api_rest"))
        self.assertContains(respuesta, "Tu catálogo, como API.")

