# Uso de IA - Evaluación Sumativa 4

## Parte 1 - Registro de consultas

### Consulta 1 - Servidor local y compatibilidad de entorno
**Prompt:** "Al ejecutar python manage.py runserver aparece un link que en el navegador no me deja acceder a la página; haz que pueda acceder a http://127.0.0.1:8000/."

**Resumen de la respuesta:** la IA relacionó el problema con que `manage.py` mostraba el enlace antes de cargar Django, con posibles diferencias de versión de Django y con la disponibilidad del motor MariaDB en el equipo. Propuso un helper de compatibilidad (`catalogo/compat.py`), respaldo automático a SQLite si MariaDB no está activo y un script `diagnostico.py`.

**Uso y ajustes:** se integró el verificador de dependencias al iniciar `manage.py`, la detección automática de puerto libre y el respaldo local con SQLite para levantar el proyecto en `http://127.0.0.1:8000/`.

### Consulta 2 - Implementación de Django REST Framework y JWT
**Prompt:** "Implementa en el proyecto CrisSteel una API REST con Django REST Framework y autenticación JWT para gestionar los productos del catálogo (GET, POST, PUT, PATCH y DELETE)."

**Resumen de la respuesta:** se propuso instalar `djangorestframework` y `djangorestframework-simplejwt`, crear un `ModelSerializer` (`ProductoSerializer`) con validaciones y campos calculados (`precio` y `stock`) conectados al esquema normalizado (`PrecioProducto` y `MovimientoInventario`), y configurar un `ModelViewSet` con permisos diferenciados.

**Uso y ajustes:** se configuraron `REST_FRAMEWORK` y `SIMPLE_JWT` en `config/settings.py`, se implementó `ProductoViewSet` en `catalogo/api_views.py` con rutas en `catalogo/api_urls.py`, y se protegió la escritura (POST, PUT, PATCH y DELETE) exigiendo token JWT válido de un usuario `staff`, manteniendo la lectura pública (GET) en formato JSON.

**Recomendaciones de seguridad y validación:** se consultaron buenas prácticas de seguridad para JWT y se contrastaron con la documentación oficial de `djangorestframework-simplejwt`. Se aplicó un tiempo de vida corto para el `access` token (15 minutos) y de 1 día para el `refresh` token, autenticación exclusivamente mediante `JWTAuthentication` (para devolver `401 Unauthorized` sin token), límite de tasa (`20/min`) en `/api/token/` contra fuerza bruta, y soporte para clave de firma independiente mediante variable de entorno (`JWT_SIGNING_KEY`). Se mantuvo `ROTATE_REFRESH_TOKENS = False` para simplificar el flujo de pruebas locales sin lista negra en base de datos.

### Consulta 3 - Colección de pruebas de la API REST
**Prompt:** "Genera una colección de requests curl para probar una API DRF en http://localhost:8000/api/productos/ con JWT en /api/token/. Cubre: listado, detalle existente y 404, POST válido e inválido, PUT, DELETE, y POST sin token (debe dar 401). Incluye el código de respuesta esperado en cada caso."

**Resumen de la respuesta:** se generó el archivo `pruebas_api/coleccion_curl.md` con 16 casos de prueba documentados junto con sus payloads en `pruebas_api/payloads/` y el script `pruebas_api/ejecutar_pruebas.py` para automatizar la ejecución y registrar los resultados en `pruebas_api.md`.

**Uso y ajustes:** se revisaron los payloads y rutas de prueba para que coincidieran con los campos obligatorios del modelo `Producto` (`sku`, `nombre`, `categoria`, `precio`, `stock`) y los códigos HTTP esperados (`200`, `201`, `204`, `400`, `401`, `404`).

### Consulta 4 - Interfaz de apoyo y documentación de endpoints en `/api-rest/`
**Prompt:** "Adapta la interfaz del proyecto para visualizar los endpoints de la API REST, el flujo de autenticación JWT y un probador interactivo de operaciones CRUD."

**Resumen de la respuesta:** la IA propuso incorporar la vista `/api-rest/` (`catalogo/es4_info.py`, `catalogo/templates/catalogo/api_rest.html` y `catalogo/static/catalogo/api_rest.js`) con la tabla de endpoints, los pasos de obtención y uso del token JWT y un probador en vivo conectado mediante `fetch`.

**Uso y ajustes:** se revisaron las rutas y el manejo del encabezado `Authorization: Bearer <token>` en JavaScript para comprobar que las operaciones de lectura y escritura respondieran con los códigos esperados al ejecutarse en el servidor local.

## Parte 2 - Explicación personal

Utilicé la IA como apoyo para desarrollar la API REST y trabajar con Django REST Framework dentro de mi proyecto.
Le pedí ayuda para implementar Django REST Framework, preparar una colección de pruebas de la API y revisar errores en el código.
La IA me ayudó a identificar qué archivos necesitaba modificar en el proyecto para integrar los nuevos endpoints.
También me permitió comprender conceptos que inicialmente me resultaban difíciles de entender por mi cuenta.
Aprendí sobre la autenticación mediante JWT y cómo obtener un token de acceso para consumir los recursos protegidos.
Además, entendí para qué sirven los serializadores y cómo transforman los datos del catálogo para entregar respuestas en formato JSON.
El uso de la IA me sirvió para comprender cómo realizar y diferenciar las operaciones GET, POST, PUT, PATCH y DELETE.
Aprendí la importancia de proteger las operaciones que modifican información y la diferencia entre un usuario autenticado y uno sin autenticación.
Sin embargo, la IA fue solo una herramienta de apoyo, por lo que tuve que revisar el código y comprender cómo funcionaban sus componentes.
Aprendí que no basta con copiar el código proporcionado por la IA y que es importante revisar las respuestas antes de incorporarlas.
También debí comprobar por mi cuenta que todas las soluciones propuestas realmente funcionaran en la aplicación.
En este proceso aprendí a interpretar mejor los archivos de Python y a utilizar la terminal integrada para ejecutar comandos y validar cada cambio.



