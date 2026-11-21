"""Compatibilidad entre versiones de Django (5.0 a 6.x)."""

from django.db import models


def check_constraint(condition, name):
    """Crea un CheckConstraint válido en cualquier versión de Django.

    - Django 5.1+ usa ``condition=`` (y Django 6.0 eliminó ``check=``).
    - Django 5.0 solo conoce ``check=``.
    """
    try:
        return models.CheckConstraint(condition=condition, name=name)
    except TypeError:
        return models.CheckConstraint(check=condition, name=name)
