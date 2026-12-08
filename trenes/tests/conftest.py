from datetime import date
from unittest import mock

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

HOY = date(2027, 1, 11)


@pytest.fixture
def datos_l07(db):
    call_command("cargar_datos_iniciales", verbosity=0)


@pytest.fixture
def hoy_fijo():
    with mock.patch("trenes.reloj.hoy", return_value=HOY):
        yield HOY


@pytest.fixture
def cliente_norte(datos_l07, hoy_fijo):
    cliente = APIClient()
    cliente.credentials(HTTP_AUTHORIZATION="Bearer tok-ceiba-n1")
    return cliente


def registrar(cliente, clave, fecha, cinta, racimos, cedula, lote="L-07"):
    return cliente.post(
        f"/api/v1/lotes/{lote}/trenes",
        {"fecha": fecha, "cinta": cinta, "racimos": racimos, "cedula_cortero": cedula},
        format="json",
        HTTP_IDEMPOTENCY_KEY=clave,
    )