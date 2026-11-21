# Colección de requests curl · API de productos (ES4)

API: `http://localhost:8001/api/productos/` · Autenticación JWT: `http://localhost:8001/api/token/`

## Antes de empezar

1. Servidor corriendo: `python manage.py runserver`
2. Ejecuta los comandos **desde la raíz del proyecto** (los JSON están en `pruebas_api/payloads/`).
3. **Windows PowerShell:** escribe `curl.exe` en lugar de `curl` (`curl` es un alias de otro comando). En CMD, Git Bash, macOS y Linux sirve `curl`. Si usas PowerShell, reemplaza también el `\` de fin de línea por una sola línea o por el acento grave `` ` ``.
4. `-i` muestra la línea de estado (`HTTP/1.1 200 OK`) y las cabeceras, para ver el código de respuesta.
5. Usuario de desarrollo: `admin` / `jarax` (superusuario del proyecto).
6. Reemplaza `<ACCESS>` por el valor de `access` de la prueba 1, y `<ID>` por el `id` que devuelve la prueba 8.

> Atajo: `python pruebas_api/ejecutar_pruebas.py` hace todo esto automáticamente y genera `pruebas_api.md` con el resultado real.

| # | Caso | Código esperado |
| :-: | --- | :-: |
| 1 | Obtener token (válido) | 200 |
| 2 | Obtener token (credenciales malas) | 401 |
| 3 | Refrescar token | 200 |
| 4 | Listado | 200 |
| 5 | Detalle existente | 200 |
| 6 | Detalle inexistente | 404 |
| 7 | **POST sin token** | **401** |
| 8 | POST válido | 201 |
| 9 | POST inválido | 400 |
| 10 | POST con SKU duplicado | 400 |
| 11 | PUT | 200 |
| 12 | PATCH | 200 |
| 13 | PUT sin token | 401 |
| 14 | DELETE sin token | 401 |
| 15 | DELETE con token | 204 |
| 16 | GET del producto eliminado | 404 |

---

## 1. Obtener token · esperado **200**

```bash
curl -i -X POST http://localhost:8001/api/token/ \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/login_valido.json
```
Respuesta: `{"refresh": "eyJ...", "access": "eyJ..."}`. Copia `access` (y `refresh` para la prueba 3).

## 2. Token con credenciales inválidas · esperado **401**

```bash
curl -i -X POST http://localhost:8001/api/token/ \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/login_invalido.json
```

## 3. Refrescar token · esperado **200**

```bash
curl -i -X POST http://localhost:8001/api/token/refresh/ \
  -H "Content-Type: application/json" \
  -d "{\"refresh\": \"<REFRESH>\"}"
```
Respuesta: `{"access": "eyJ..."}`.

## 4. Listado (público, sin token) · esperado **200**

```bash
curl -i http://localhost:8001/api/productos/
```
Devuelve un arreglo JSON con los 40 productos.

## 5. Detalle existente · esperado **200**

```bash
curl -i http://localhost:8001/api/productos/1/
```

## 6. Detalle inexistente · esperado **404**

```bash
curl -i http://localhost:8001/api/productos/999999/
```
Cuerpo: `{"detail": "..."}`.

## 7. POST sin token · esperado **401**

```bash
curl -i -X POST http://localhost:8001/api/productos/ \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/producto_valido.json
```
Cuerpo: `{"detail": "Authentication credentials were not provided."}` (o su traducción).

## 8. POST válido con token · esperado **201**

```bash
curl -i -X POST http://localhost:8001/api/productos/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/producto_valido.json
```
Devuelve el producto creado con su `id`. **Importante:** el SKU debe ser único; si repites esta prueba cambia `"sku"` en `producto_valido.json` (el DELETE es lógico y el SKU del producto retirado sigue reservado).

## 9. POST inválido · esperado **400**

```bash
curl -i -X POST http://localhost:8001/api/productos/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/producto_invalido.json
```
Cuerpo: errores por campo (`nombre`, `categoria`, `precio`, `stock`).

## 10. POST con SKU duplicado · esperado **400**

Repite la prueba 8 inmediatamente (mismo SKU).

## 11. PUT (reemplazo completo) · esperado **200**

```bash
curl -i -X PUT http://localhost:8001/api/productos/<ID>/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/producto_put.json
```
PUT exige todos los campos obligatorios (`sku`, `nombre`, `categoria`, `precio`, `stock`); el `sku` del archivo debe ser el del producto `<ID>`.

## 12. PATCH (parcial) · esperado **200**

```bash
curl -i -X PATCH http://localhost:8001/api/productos/<ID>/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/producto_patch.json
```

## 13. PUT sin token · esperado **401**

```bash
curl -i -X PUT http://localhost:8001/api/productos/<ID>/ \
  -H "Content-Type: application/json" \
  -d @pruebas_api/payloads/producto_put.json
```

## 14. DELETE sin token · esperado **401**

```bash
curl -i -X DELETE http://localhost:8001/api/productos/<ID>/
```

## 15. DELETE con token · esperado **204** (sin cuerpo)

```bash
curl -i -X DELETE http://localhost:8001/api/productos/<ID>/ \
  -H "Authorization: Bearer <ACCESS>"
```

## 16. GET del producto eliminado · esperado **404**

```bash
curl -i http://localhost:8001/api/productos/<ID>/
```
El DELETE retira el producto del catálogo (`activo = false`, igual que el sitio web) y la API deja de mostrarlo.

---

### Notas de diseño

- **401 vs 403:** sin token o con token inválido/vencido → 401. Con un token válido de un usuario que no es *staff* → 403.
- **Token vencido:** el access dura 15 minutos; si ves 401 con `token_not_valid`, repite la prueba 1 (o la 3).
- **429:** `/api/token/` admite 20 intentos por minuto por IP.
