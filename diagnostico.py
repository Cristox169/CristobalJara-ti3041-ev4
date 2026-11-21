"""Diagnóstico rápido: ¿por qué no abre http://127.0.0.1:8001/ ?

Uso:  python diagnostico.py
"""
import importlib
import socket
import sys

print(f"Python en uso : {sys.executable}  ({sys.version.split()[0]})")
problemas = 0

for modulo, paquete in [("django", "Django"), ("rest_framework", "djangorestframework"),
                        ("rest_framework_simplejwt", "djangorestframework-simplejwt"),
                        ("dotenv", "python-dotenv")]:
    try:
        m = importlib.import_module(modulo)
        print(f"[OK]    {paquete} {getattr(m, '__version__', '')}")
    except ImportError:
        problemas += 1
        print(f"[FALTA] {paquete}  ->  \"{sys.executable}\" -m pip install -r requirements.txt")

try:
    with socket.create_connection(("127.0.0.1", 8001), timeout=1):
        print("[AVISO] El puerto 8001 YA está ocupado (¿otro runserver abierto?). Ciérralo o usa: python manage.py runserver 8002")
except OSError:
    print("[OK]    El puerto 8001 está libre")

if problemas == 0:
    print("\nEntorno correcto. Ejecuta: python manage.py migrate  y luego  python manage.py runserver")
else:
    print(f"\n{problemas} paquete(s) faltan: instálalos con el comando indicado y vuelve a probar.")
