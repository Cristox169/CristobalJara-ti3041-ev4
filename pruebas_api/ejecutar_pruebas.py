#!/usr/bin/env python3
"""Ejecuta la colección de pruebas de la API REST y registra el resultado REAL.

Hace las mismas peticiones que ``coleccion_curl.md`` (con la biblioteca estándar de
Python, así funciona igual en Windows, macOS y Linux) y escribe ``pruebas_api.md`` en la
raíz del proyecto con el código esperado vs. el obtenido de cada prueba.

Uso (con el servidor corriendo: ``python manage.py runserver``)::

    python pruebas_api/ejecutar_pruebas.py
    python pruebas_api/ejecutar_pruebas.py --base http://127.0.0.1:8000 --usuario admin --clave jarax

El script no inventa resultados: si una prueba falla se muestra como FALLA y el código
de salida es distinto de 0.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def llamar(base, metodo, ruta, cuerpo=None, token=None):
    """Hace una petición y devuelve (codigo, json_o_None, texto)."""
    cabeceras = {"Accept": "application/json"}
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode("utf-8")
        cabeceras["Content-Type"] = "application/json"
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    peticion = urllib.request.Request(base.rstrip("/") + ruta, data=datos, headers=cabeceras, method=metodo)
    try:
        with urllib.request.urlopen(peticion, timeout=20) as respuesta:
            codigo, texto = respuesta.status, respuesta.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        codigo, texto = error.code, error.read().decode("utf-8", "replace")
    try:
        cuerpo_json = json.loads(texto) if texto else None
    except ValueError:
        cuerpo_json = None
    return codigo, cuerpo_json, texto


def resumen(texto, limite=160):
    texto = " ".join((texto or "").split())
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def construir_pruebas(usuario, clave):
    """Lista de pruebas: (id, nombre, metodo, ruta, esperado, funcion_preparar, funcion_verificar)."""
    sku = f"API-{int(time.time())}"  # único en cada ejecución (el SKU de un producto retirado sigue reservado)
    estado = {"sku": sku}

    def producto(**cambios):
        datos = {
            "sku": estado["sku"],
            "nombre": "Martillo de prueba API",
            "descripcion": "Producto creado por ejecutar_pruebas.py",
            "categoria": 2,
            "marca": 1,
            "unidad": 1,
            "punto_reorden": 5,
            "precio": "7990.00",
            "stock": "25",
        }
        datos.update(cambios)
        return datos

    pruebas = [
        # id, nombre, método, ruta (puede ser callable), esperado, cuerpo (callable), token?, post-proceso
        ("T01", "Obtener token (credenciales válidas)", "POST", "/api/token/", 200,
         lambda: {"username": usuario, "password": clave}, False,
         lambda c, j: estado.update(access=j.get("access"), refresh=j.get("refresh")) if isinstance(j, dict) else None),
        ("T02", "Obtener token (credenciales inválidas)", "POST", "/api/token/", 401,
         lambda: {"username": usuario, "password": clave + "-incorrecta"}, False, None),
        ("T03", "Refrescar token", "POST", "/api/token/refresh/", 200,
         lambda: {"refresh": estado.get("refresh", "")}, False, None),
        ("T04", "Listado de productos (público, sin token)", "GET", "/api/productos/", 200, None, False,
         lambda c, j: estado.update(total_inicial=len(j)) if isinstance(j, list) else None),
        ("T05", "Detalle de producto existente (id 1)", "GET", "/api/productos/1/", 200, None, False, None),
        ("T06", "Detalle de producto inexistente (id 999999)", "GET", "/api/productos/999999/", 404, None, False, None),
        ("T07", "POST sin token", "POST", "/api/productos/", 401, lambda: producto(), False, None),
        ("T08", "POST válido con token", "POST", "/api/productos/", 201, lambda: producto(), True,
         lambda c, j: estado.update(id=j.get("id")) if isinstance(j, dict) else None),
        ("T09", "POST inválido con token (nombre corto, precio negativo, categoría inexistente)", "POST",
         "/api/productos/", 400,
         lambda: {"sku": estado["sku"] + "-X", "nombre": "ab", "categoria": 99999, "precio": "-5", "stock": "abc"},
         True, None),
        ("T10", "POST con SKU duplicado", "POST", "/api/productos/", 400, lambda: producto(), True, None),
        ("T11", "PUT (reemplazo completo) del producto creado", "PUT", lambda: f"/api/productos/{estado.get('id')}/", 200,
         lambda: producto(nombre="Martillo de prueba API (actualizado)", precio="8990.00", stock="30"), True, None),
        ("T12", "PATCH (actualización parcial)", "PATCH", lambda: f"/api/productos/{estado.get('id')}/", 200,
         lambda: {"precio": "9490.00"}, True, None),
        ("T13", "PUT sin token", "PUT", lambda: f"/api/productos/{estado.get('id')}/", 401, lambda: producto(), False, None),
        ("T14", "DELETE sin token", "DELETE", lambda: f"/api/productos/{estado.get('id')}/", 401, None, False, None),
        ("T15", "DELETE con token", "DELETE", lambda: f"/api/productos/{estado.get('id')}/", 204, None, True, None),
        ("T16", "GET del producto eliminado", "GET", lambda: f"/api/productos/{estado.get('id')}/", 404, None, False, None),
    ]
    return pruebas, estado


def ejecutar(base, usuario, clave):
    pruebas, estado = construir_pruebas(usuario, clave)
    resultados = []
    for id_, nombre, metodo, ruta, esperado, cuerpo, con_token, posproceso in pruebas:
        ruta_real = ruta() if callable(ruta) else ruta
        try:
            if "None" in ruta_real:  # depende de un paso anterior que falló
                raise KeyError("id")
            payload = cuerpo() if cuerpo else None
            if con_token and not estado.get("access"):
                raise KeyError("access")
        except KeyError:
            resultados.append((id_, nombre, metodo, ruta_real.replace("None", "?"), esperado, None, "OMITIDA",
                               "Depende de un paso anterior que no se completó (revisa T01/T08)."))
            continue
        try:
            codigo, cuerpo_json, texto = llamar(
                base, metodo, ruta_real, payload, estado["access"] if con_token else None
            )
        except urllib.error.URLError as error:
            print(f"\nNo se pudo conectar con {base}: {error.reason}")
            print("¿Está corriendo 'python manage.py runserver'? Prueba también con --base http://127.0.0.1:8000")
            sys.exit(2)
        if posproceso:
            posproceso(codigo, cuerpo_json)
        veredicto = "OK" if codigo == esperado else "FALLA"
        resultados.append((id_, nombre, metodo, ruta_real, esperado, codigo, veredicto, resumen(texto)))
        print(f"{id_}  {veredicto:<6} esperado {esperado}  obtenido {codigo}  {metodo} {ruta_real}  -  {nombre}")
    return resultados


def escribir_markdown(resultados, base, destino):
    ok = sum(1 for r in resultados if r[6] == "OK")
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
    lineas = [
        "# Pruebas de la API (ES4): esperado vs. obtenido",
        "",
        f"Resultado generado automáticamente por `pruebas_api/ejecutar_pruebas.py` el {fecha} "
        f"contra `{base}`. Las mismas peticiones, escritas como comandos curl, están en "
        "`pruebas_api/coleccion_curl.md`.",
        "",
        f"**Resumen: {ok} de {len(resultados)} pruebas OK.**",
        "",
        "| Prueba | Petición | Esperado | Obtenido | Resultado |",
        "| --- | --- | :---: | :---: | :---: |",
    ]
    for id_, nombre, metodo, ruta, esperado, obtenido, veredicto, _ in resultados:
        lineas.append(
            f"| {id_} · {nombre} | `{metodo} {ruta}` | {esperado} | {obtenido if obtenido is not None else '—'} | {veredicto} |"
        )
    lineas += ["", "## Respuesta recibida en cada prueba", ""]
    for id_, nombre, metodo, ruta, esperado, obtenido, veredicto, cuerpo in resultados:
        lineas.append(f"- **{id_}** `{metodo} {ruta}` → {obtenido if obtenido is not None else '—'}: `{cuerpo.replace('`', chr(39))}`")
    lineas += [
        "",
        "## Pruebas que fallaron al inicio y corrección aplicada",
        "",
        "_Completa esta sección con tus propias palabras tras tu primera ejecución: qué prueba falló, "
        "por qué (¿error de la API o de la prueba?) y qué corregiste. Si todo pasó a la primera, dilo._",
        "",
    ]
    destino.write_text("\n".join(lineas), encoding="utf-8")


def main():
    analizador = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analizador.add_argument("--base", default=os.getenv("API_BASE", "http://localhost:8000"))
    analizador.add_argument("--usuario", default=os.getenv("API_USER", "admin"))
    analizador.add_argument("--clave", default=os.getenv("API_PASS", "jarax"))
    analizador.add_argument("--salida", default=str(RAIZ / "pruebas_api.md"))
    argumentos = analizador.parse_args()

    print(f"Ejecutando pruebas contra {argumentos.base} ...\n")
    resultados = ejecutar(argumentos.base, argumentos.usuario, argumentos.clave)
    escribir_markdown(resultados, argumentos.base, Path(argumentos.salida))
    ok = sum(1 for r in resultados if r[6] == "OK")
    print(f"\n{ok} de {len(resultados)} pruebas OK. Resultado guardado en {argumentos.salida}")
    sys.exit(0 if ok == len(resultados) else 1)


if __name__ == "__main__":
    main()
