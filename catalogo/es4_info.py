"""Contenido de la página /api-rest/ (ES4): endpoints, flujo JWT y escala de apreciación.

Se mantiene aparte de las vistas para que la página muestre lo que de verdad
expone la API y para poder actualizar el estado de cada indicador en un solo lugar.
"""

# (método, ruta, acceso, códigos de respuesta, descripción)
ENDPOINTS = [
    ("GET", "/api/productos/", "Público", "200", "Listado completo de productos activos en JSON."),
    ("GET", "/api/productos/<id>/", "Público", "200 · 404", "Detalle de un producto; 404 si no existe o fue retirado."),
    ("POST", "/api/productos/", "JWT (staff)", "201 · 400 · 401 · 403", "Crea un producto; el serializer rechaza datos inválidos con 400."),
    ("PUT", "/api/productos/<id>/", "JWT (staff)", "200 · 400 · 401 · 403 · 404", "Reemplaza el producto completo."),
    ("PATCH", "/api/productos/<id>/", "JWT (staff)", "200 · 400 · 401 · 403 · 404", "Actualiza solo los campos enviados."),
    ("DELETE", "/api/productos/<id>/", "JWT (staff)", "204 · 401 · 403 · 404", "Retira el producto (borrado lógico, conserva el historial)."),
    ("POST", "/api/token/", "Público", "200 · 401 · 429", "Entrega access y refresh con usuario y contraseña; limitado por intentos."),
    ("POST", "/api/token/refresh/", "Público", "200 · 401", "Entrega un access nuevo a partir de un refresh válido."),
]

# Estados: "ok" = ya está en el proyecto; "tu" = lo completas tú; "parcial" = hay código, falta tu parte.
INDICADORES = [
    (1, "DRF y simplejwt instalados y configurados según documentación oficial", "3.1.1",
     "requirements.txt · settings.py (INSTALLED_APPS, REST_FRAMEWORK, SIMPLE_JWT)", "ok"),
    (2, "Serializer del modelo correcto, con validaciones", "3.1.1",
     "catalogo/serializers.py (nombre ≥ 3 caracteres, SKU único, precio y stock ≥ 0)", "ok"),
    (3, "GET listado y detalle responden JSON con códigos correctos (200, 404)", "3.1.3",
     "Probador de esta página · GET /api/productos/ y /api/productos/<id>/", "ok"),
    (4, "POST crea registros y rechaza datos inválidos con 400", "3.1.4",
     "Probador: «Crear producto» y «Crear con datos inválidos»", "ok"),
    (5, "PUT/PATCH y DELETE operativos con códigos correctos", "3.1.4",
     "Probador: «Actualizar (PUT)» y «Eliminar» · 200 y 204", "ok"),
    (6, "Endpoint de token JWT operativo (obtención y refresco)", "3.1.2",
     "POST /api/token/ y /api/token/refresh/ (botones del probador)", "ok"),
    (7, "Recomendaciones de seguridad de IA solicitadas, validadas y aplicadas", "3.1.2 · IA",
     "Aplicadas en settings.py (ver «Seguridad aplicada»); falta registrar tu validación en uso_ia.md", "parcial"),
    (8, "Escritura protegida: 401 sin token, operación exitosa con token", "3.1.2",
     "Probador: «POST sin token» (401) y creación con token (201)", "ok"),
    (9, "La API cumple convenciones REST (rutas por recurso, métodos y códigos)", "3.1.4",
     "Tabla de endpoints de esta página", "ok"),
    (10, "Colección de pruebas generada con IA, ejecutada y documentada en pruebas_api.md", "3.1.4 · IA",
     "pruebas_api/coleccion_curl.md existe; ejecuta ejecutar_pruebas.py para llenar pruebas_api.md", "tu"),
    (11, "Historial GitHub con los 5 commits de etapa y progresión coherente", "Trazabilidad",
     "Lo haces tú: etapa-0-drf … entrega-final en tu repo apellido-ti3041-es4", "tu"),
    (12, "uso_ia.md Parte 1 completa, incluyendo la colección de pruebas y sus correcciones", "Uso de IA",
     "uso_ia.md tiene las consultas; completa los campos [COMPLETAR]", "parcial"),
    (13, "uso_ia.md Parte 2 con redacción personal, coherente con el repositorio", "Uso de IA",
     "Debe escribirla el estudiante con sus propias palabras", "tu"),
    (14, "Revisión personal: demuestra el flujo token + CRUD y explica el fragmento consultado", "Comprensión",
     "Usa el probador de esta página para demostrar el flujo completo", "tu"),
]

ETIQUETAS_ESTADO = {
    "ok": "En el proyecto",
    "parcial": "Falta tu parte",
    "tu": "Lo completas tú",
}
