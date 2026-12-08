from datetime import date

from django.utils import timezone


def hoy() -> date:
    """Fecha actual en America/Bogota. Se reemplaza en las pruebas."""
    return timezone.localdate()
