#!/usr/bin/env python
"""Django's command-line utility for administrative tasks.

Además de lo habitual, antes de arrancar:
  * comprueba la versión de Python;
  * instala los paquetes que falten (Django, DRF, simplejwt, python-dotenv);
  * en ``runserver`` muestra SIEMPRE el enlace de la página y, si el puerto 8000
    está ocupado por otro programa, usa el siguiente puerto libre.
"""
import importlib.util
import os
import socket
import subprocess
import sys

# (módulo que se importa, requisito de pip)
PAQUETES = [
    ("django", "Django==5.2.5"),
    ("dotenv", "python-dotenv==1.1.1"),
    ("rest_framework", "djangorestframework>=3.16.1,<4"),
    ("rest_framework_simplejwt", "djangorestframework-simplejwt>=5.5.1,<6"),
]


def _es_proceso_recarga():
    """Django relanza manage.py como proceso hijo (autoreload); ahí no se repite nada."""
    return os.environ.get("RUN_MAIN") == "true"


def _comprobar_python():
    if sys.version_info < (3, 10):
        print(
            f"Este proyecto necesita Python 3.10 o superior y estás usando {sys.version.split()[0]}.\n"
            "Instala una versión más nueva desde https://www.python.org/downloads/ y vuelve a intentarlo.",
            file=sys.stderr,
        )
        sys.exit(1)


def _instalar_faltantes():
    faltan = [req for modulo, req in PAQUETES if importlib.util.find_spec(modulo) is None]
    if not faltan:
        return
    print("=" * 62)
    print("Faltan paquetes de Python; se instalarán ahora:")
    for req in faltan:
        print(f"  - {req}")
    print(f"Python en uso: {sys.executable}")
    print("=" * 62, flush=True)
    comando = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *faltan]
    try:
        subprocess.check_call(comando)
    except (subprocess.CalledProcessError, OSError):
        print("=" * 62, file=sys.stderr)
        print("No se pudieron instalar los paquetes automáticamente.", file=sys.stderr)
        print("Ejecuta esto en la terminal (con internet) y vuelve a probar:", file=sys.stderr)
        print(f'  "{sys.executable}" -m pip install -r requirements.txt', file=sys.stderr)
        print("Si aparece 'externally-managed-environment', crea un entorno virtual:", file=sys.stderr)
        print("  python -m venv .venv   y activa el entorno antes de instalar.", file=sys.stderr)
        print("=" * 62, file=sys.stderr)
        sys.exit(1)
    importlib.invalidate_caches()


def _puerto_ocupado(host, puerto):
    host = "127.0.0.1" if host in {"0", "0.0.0.0", "", "localhost"} else host
    try:
        with socket.create_connection((host, puerto), timeout=0.5):
            return True
    except OSError:
        return False


def _preparar_runserver(argv):
    """Devuelve la URL de la página si el comando es runserver (y ajusta el puerto si hace falta)."""
    if len(argv) < 2 or argv[1] != "runserver":
        return None
    host, puerto, indice = "127.0.0.1", 8000, None
    for i, arg in enumerate(argv[2:], start=2):
        if arg.startswith("-"):
            continue
        indice = i
        texto = arg
        if texto.isdigit():
            puerto = int(texto)
        elif ":" in texto:
            h, _, p = texto.rpartition(":")
            host = h.strip("[]") or host
            puerto = int(p) if p.isdigit() else puerto
        break
    if indice is None and _puerto_ocupado(host, puerto):
        for candidato in range(puerto + 1, puerto + 11):
            if not _puerto_ocupado(host, candidato):
                print(f"AVISO: el puerto {puerto} ya está en uso (¿otro runserver abierto?). "
                      f"Se usará el puerto {candidato}.")
                puerto = candidato
                argv.insert(2, f"{host}:{puerto}")
                break
    mostrar = "127.0.0.1" if host in {"0", "0.0.0.0", "::"} else host
    if ":" in mostrar:
        mostrar = f"[{mostrar}]"
    return f"http://{mostrar}:{puerto}/"


def _anunciar(url):
    print("=" * 62)
    print("ENLACE DE LA PAGINA CRISSTEEL (Ctrl + clic para abrirlo):")
    print(url)
    print('Estará disponible cuando abajo aparezca "Starting development server".')
    print("=" * 62, flush=True)


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    if not _es_proceso_recarga():
        _comprobar_python()
        _instalar_faltantes()
        url = _preparar_runserver(sys.argv)
        if url:
            _anunciar(url)
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    try:
        execute_from_command_line(sys.argv)
    except ModuleNotFoundError as exc:
        print("=" * 62, file=sys.stderr)
        print(f"FALTA UN PAQUETE DE PYTHON: {exc.name}", file=sys.stderr)
        print(f'Instalalo con: "{sys.executable}" -m pip install -r requirements.txt', file=sys.stderr)
        print("=" * 62, file=sys.stderr)
        raise


if __name__ == '__main__':
    main()
