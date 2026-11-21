# CrisSteel · CrisFerreterias

Sistema Django integral para una ferretería, construido sobre el proyecto ES2 original. Cubre catálogo, punto de venta persistente, compras, inventario, logística, recursos humanos, nómina, producción y análisis financiero. La entrega conserva MariaDB como motor principal de la evaluación y añade un modo SQLite portátil para ejecutarla sin configuración previa.

## Ejecución portátil

En Windows, ejecuta `iniciar_portatil.bat`. El iniciador crea el entorno virtual, instala las dependencias, prepara la base local, carga los datos y abre automáticamente:

- Sitio: <http://127.0.0.1:8001/>
- Administración: <http://127.0.0.1:8001/admin/>

También se puede iniciar manualmente:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py poblar_crisferreterias
.\.venv\Scripts\python.exe manage.py runserver
```

Al ejecutar `python manage.py runserver`, el propio `manage.py` muestra inmediatamente el enlace <http://127.0.0.1:8001/> y Django vuelve a mostrarlo cuando el puerto queda activo. En Windows, la página también se abre automáticamente. El archivo `ABRIR_CRISSTEEL.url` permite volver a abrirla con doble clic mientras el servidor siga ejecutándose. Usa `python manage.py runserver --no-browser` si no deseas abrir el navegador.

## Acceso a la página: puerto 8001 (ES4)

La entrega anterior abría el sitio en `http://127.0.0.1:8000/`. En esta versión el acceso predeterminado cambió a **`http://127.0.0.1:8001/`** (administración en `http://127.0.0.1:8001/admin/`). El cambio no altera la página ni sus funciones: es el mismo catálogo, `/api-rest/` y módulos, servidos desde el nuevo puerto.

Archivos actualizados para el nuevo acceso:

- `manage.py` y `catalogo/management/commands/runserver.py`: puerto predeterminado 8001 y anuncio del enlace correcto.
- `iniciar_portatil.bat` e `iniciar_crissteel.bat`: abren el sitio en 8001.
- `ABRIR_CRISSTEEL.url`: atajo directo a 8001.
- `COMO_INICIAR.txt`, `diagnostico.py` y `.vscode/launch.json`: instrucciones y diagnóstico sobre 8001.
- `pruebas_api/coleccion_curl.md` y `pruebas_api/ejecutar_pruebas.py`: base de pruebas `http://127.0.0.1:8001`.

Si el puerto 8001 está ocupado, `manage.py` busca automáticamente el siguiente libre (8002, 8003…) y muestra en la terminal el enlace que realmente quedó activo. Para fijar otro puerto manualmente: `python manage.py runserver 127.0.0.1:9000`.

## Base de datos MariaDB

- Motor: MariaDB 11.4.3.
- Base: `CrisFerreterias`.
- Puerto local: `3307`, separado del MariaDB incluido en XAMPP.
- Juego de caracteres: `utf8mb4`.
- Configuración privada: `.env` (ignorada por Git).
- Esquema normalizado: [`docs/normalizacion_5fn.md`](docs/normalizacion_5fn.md).
- Consultas analíticas: [`connectBD/consultas.sql`](connectBD/consultas.sql).

`Producto` no almacena precio ni stock. El precio vigente se obtiene desde `PrecioProducto` y el inventario se deriva de `MovimientoInventario`. Las relaciones multivaluadas están descompuestas mediante tablas puente y los documentos usan cabecera/detalle.

## Inicio con MariaDB

Desde la carpeta del proyecto:

```powershell
.\scripts\iniciar_mariadb.ps1
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py poblar_crisferreterias
.\.venv\Scripts\python.exe manage.py runserver
```

O ejecutar `iniciar_crissteel.bat`, que verifica dependencias, inicia MariaDB, aplica migraciones y carga los datos sin duplicarlos.

La barra superior incluye el botón **Administración**. En una base nueva, el comando de poblamiento crea este acceso local:

- Usuario: `admin`
- Contraseña: `jarax`

Estas credenciales son solo para desarrollo. Modifica `ADMIN_USERNAME`, `ADMIN_PASSWORD` y `ADMIN_EMAIL` en `.env` antes de publicar la aplicación.

## Módulos

- `/` — catálogo de 40 productos obtenidos desde la base activa.
- `/panel/` — indicadores generales.
- `/punto-de-venta/` — venta real en base de datos y descuento transaccional de stock.
- `/ventas/` — ingresos, costos y margen.
- `/logistica/` — bodegas, compras, movimientos y alertas.
- `/personas/` — empleados, cargos, contratos y nómina.
- `/produccion/` — recetas, órdenes y consumos.
- `/finanzas/` — ingresos, costos, gastos y resultado.
- `/api/legacy/productos/` — API JSON antigua (ES2/ES3). La API REST actual está en `/api/productos/` (ver sección ES4).
- `/configuracion/` — motor, versión, base activa y accesos.
- `/admin/` — CRUD completo de todas las entidades.

## ES3: CRUD, reportes y clientes

- `/productos/nuevo/` — crear productos desde el sitio.
- `/productos/<id>/editar/` — editar productos, precio y stock desde el sitio.
- `/productos/<id>/eliminar/` — retirar productos con confirmación y borrado lógico.
- `/reportes/categorias/` — reporte agrupado con `Count`, `Avg` y `Sum` del ORM.
- `/reportes/stock-critico/` — reporte filtrado y ordenado de stock bajo.
- `/consultas/` — formulario `ModelForm` de clientes con validaciones y CSRF.

La ficha de producto conserva los últimos tres productos visitados en la sesión del navegador.

## Verificación

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test catalogo
```

El comando `poblar_crisferreterias` es idempotente. Carga 40 productos, precios, inventario por bodega, proveedores, compras, ventas, clientes, personal, nómina, producción, despachos y transacciones financieras.

El archivo `uso_ia.md` registra las consultas y ajustes realizados con IA. La Parte 2 debe completarla personalmente el estudiante, tal como exige la pauta.

## ES4 · API REST con Django REST Framework y JWT

Instalación (una sola vez): `python -m pip install -r requirements.txt` y `python manage.py migrate`.

| Método | Ruta | Acceso | Códigos |
| --- | --- | --- | --- |
| POST | `/api/token/` | público | 200 · 401 |
| POST | `/api/token/refresh/` | público | 200 · 401 |
| GET | `/api/productos/` | público | 200 |
| GET | `/api/productos/<id>/` | público | 200 · 404 |
| POST | `/api/productos/` | token de usuario staff | 201 · 400 · 401 · 403 |
| PUT / PATCH | `/api/productos/<id>/` | token de usuario staff | 200 · 400 · 401 · 403 · 404 |
| DELETE | `/api/productos/<id>/` | token de usuario staff | 204 · 401 · 403 · 404 |

- Campos: `id, sku, nombre, descripcion, categoria, categoria_nombre, marca, unidad, punto_reorden, imagen_url, activo, precio, stock`. `precio` y `stock` se guardan en `PrecioProducto` y `MovimientoInventario`.
- DELETE es un borrado lógico (`activo=false`), igual que el sitio web.
- Token: access de 15 min, refresh de 1 día, límite de 20 intentos/min en `/api/token/`. Usuario de desarrollo: `admin` / `jarax`.
- Pruebas: `python manage.py test catalogo`, la colección curl en `pruebas_api/coleccion_curl.md` y, con el servidor corriendo, `python pruebas_api/ejecutar_pruebas.py` (genera `pruebas_api.md` con el resultado real).
- Si la página no abre: `python diagnostico.py`.

## Si no aparece el enlace al ejecutar `python manage.py runserver`

`manage.py` ahora muestra siempre el enlace de la página al iniciar, instala los paquetes que falten (Django, DRF, simplejwt, python-dotenv) y, si el puerto 8001 está ocupado, usa el siguiente puerto libre y muestra el enlace correcto. Si aun así no abre, ejecuta `python diagnostico.py` y revisa el error que aparece bajo el enlace en la terminal.

## Rediseño visual y página `/api-rest/` (ES4)

- **Nuevo aspecto:** cabecera de acero oscuro con franja de color, acento naranja en lugar del ámbar, tarjetas de producto con franja superior y títulos de sección con subrayado. La estructura y los módulos se mantienen.
- **Página `/api-rest/`** (menú «API REST»): tabla de endpoints con método, acceso y códigos de respuesta; flujo JWT en cuatro pasos; **probador en vivo** que obtiene el token, hace el CRUD y muestra código esperado vs. obtenido (incluye «POST sin token» → 401); medidas de seguridad aplicadas y una tabla con los 14 indicadores de la escala de apreciación y dónde se ve cada uno.
- **Portada:** nueva franja «Evaluación ES4» con accesos a la API, al probador y al JSON público.
- Archivos: `catalogo/es4_info.py`, `catalogo/templates/catalogo/api_rest.html`, `catalogo/static/catalogo/api_rest.js` y el bloque final de `estilos.css`.

