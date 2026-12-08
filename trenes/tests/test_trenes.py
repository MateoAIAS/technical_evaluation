import logging

import pytest
from rest_framework.test import APIClient

from trenes.models import Tren
from trenes.tests.conftest import registrar

pytestmark = pytest.mark.django_db


def test_seis_trenes_de_ejemplo_en_orden(cliente_norte):
    t1 = registrar(cliente_norte, "tren-0001", "2027-01-11", "blanco", 14, "1045123987")
    assert t1.status_code == 409
    assert t1.json()["motivo"] == "COHORTE_NO_COSECHABLE"
    assert [c["cinta"] for c in t1.json()["cosechables"]] == [
        "amarillo", "verde", "café", "negro"
    ]

    t2 = registrar(cliente_norte, "tren-0002", "2027-01-10", "blanco", 14, "1045123987")
    assert t2.status_code == 201
    assert t2.json()["semana_encinte"] == "2026-W41"
    assert t2.json()["edad_semanas"] == 13
    assert t2.json()["en_pie_cohorte"] == 0

    t3 = registrar(cliente_norte, "tren-0003", "2027-01-11", "negro", 22, "8433210")
    assert t3.status_code == 201
    assert t3.json()["semana_encinte"] == "2026-W45"
    assert t3.json()["edad_semanas"] == 10
    assert t3.json()["en_pie_cohorte"] == 1372
    assert t3.json()["cortero"] == "xxxxxx3210"

    t4 = registrar(cliente_norte, "tren-0004", "2027-01-11", "amarillo", 25, "1027884310")
    assert t4.status_code == 201
    assert t4.json()["en_pie_cohorte"] == 5

    t5 = registrar(cliente_norte, "tren-0005", "2027-01-11", "amarillo", 8, "71298544")
    assert t5.status_code == 409
    assert t5.json()["motivo"] == "SALDO_INSUFICIENTE"
    assert t5.json()["en_pie"] == 5

    t6 = registrar(cliente_norte, "tren-0006", "2027-01-10", "negro", 10, "8433210")
    assert t6.status_code == 409
    assert t6.json()["motivo"] == "COHORTE_NO_COSECHABLE"

    assert Tren.objects.count() == 3


def test_saldo_exacto_se_acepta_y_uno_mas_se_rechaza(cliente_norte):
    registrar(cliente_norte, "tren-0010", "2027-01-11", "amarillo", 25, "1027884310")
    exceso = registrar(cliente_norte, "tren-0011", "2027-01-11", "amarillo", 6, "1027884310")
    exacto = registrar(cliente_norte, "tren-0012", "2027-01-11", "amarillo", 5, "1027884310")
    assert exceso.status_code == 409
    assert exacto.status_code == 201
    assert exacto.json()["en_pie_cohorte"] == 0


def test_reintento_con_misma_clave_no_duplica(cliente_norte):
    primero = registrar(cliente_norte, "tren-0020", "2027-01-11", "negro", 22, "8433210")
    reintento = registrar(cliente_norte, "tren-0020", "2027-01-11", "negro", 22, "8433210")
    assert primero.status_code == 201
    assert reintento.status_code == 200
    assert reintento.json()["id"] == primero.json()["id"]
    assert Tren.objects.count() == 1


def test_regresion_v1_tren_distinto_con_misma_clave_no_se_oculta(cliente_norte):
    registrar(cliente_norte, "tren-0030", "2027-01-11", "negro", 25, "1000000917")
    otro = registrar(cliente_norte, "tren-0030", "2027-01-11", "negro", 23, "1000007720")
    assert otro.status_code == 422
    assert otro.json()["motivo"] == "CLAVE_REUTILIZADA"


def test_dos_trenes_iguales_en_el_mismo_minuto_con_claves_distintas(cliente_norte):
    a = registrar(cliente_norte, "tren-0040", "2027-01-11", "negro", 22, "8433210")
    b = registrar(cliente_norte, "tren-0041", "2027-01-11", "negro", 22, "8433210")
    assert (a.status_code, b.status_code) == (201, 201)
    assert Tren.objects.count() == 2


def test_cables_norte_y_sur_comparten_saldo(cliente_norte):
    sur = APIClient()
    sur.credentials(HTTP_AUTHORIZATION="Bearer tok-ceiba-s1")
    registrar(cliente_norte, "tren-0050", "2027-01-11", "amarillo", 25, "1027884310")
    respuesta = registrar(sur, "tren-0051", "2027-01-11", "amarillo", 6, "71298544")
    assert respuesta.status_code == 409
    assert respuesta.json()["en_pie"] == 5


@pytest.mark.parametrize("campo,valor", [
    ("racimos", 0), ("racimos", 26), ("racimos", 2.5), ("racimos", True),
    ("cedula_cortero", "12345"), ("cedula_cortero", "12345678901"),
    ("cedula_cortero", "10.451.239"), ("cinta", "rosado"),
    ("fecha", "2027-01-09"), ("fecha", "2027-01-12"),
])
def test_validacion_indica_el_campo(cliente_norte, campo, valor):
    cuerpo = {"fecha": "2027-01-11", "cinta": "negro", "racimos": 22,
              "cedula_cortero": "8433210", campo: valor}
    respuesta = cliente_norte.post(
        "/api/v1/lotes/L-07/trenes", cuerpo, format="json",
        HTTP_IDEMPOTENCY_KEY="tren-0060",
    )
    assert respuesta.status_code == 400
    assert [e["campo"] for e in respuesta.json()["errores"]] == [campo]


@pytest.mark.parametrize("racimos,cedula", [(1, "123456"), (25, "1234567890")])
def test_bordes_validos(cliente_norte, racimos, cedula):
    respuesta = registrar(cliente_norte, f"tren-07{racimos}", "2027-01-11", "negro", racimos, cedula)
    assert respuesta.status_code == 201


def test_falta_idempotency_key(cliente_norte):
    respuesta = registrar(cliente_norte, "", "2027-01-11", "negro", 22, "8433210")
    assert respuesta.status_code == 400
    assert respuesta.json()["errores"][0]["campo"] == "Idempotency-Key"


def test_lote_de_otra_finca_403_y_lote_inexistente_404(cliente_norte):
    assert registrar(cliente_norte, "tren-0080", "2027-01-11", "negro", 1, "8433210", lote="L-30").status_code == 403
    assert registrar(cliente_norte, "tren-0081", "2027-01-11", "negro", 1, "8433210", lote="L-99").status_code == 404


def test_sin_sesion_401(datos_l07):
    respuesta = APIClient().get("/api/v1/lotes/L-07/racimos-en-pie?fecha=2027-01-11")
    assert respuesta.status_code == 401


def test_racimos_en_pie_por_cohorte(cliente_norte):
    registrar(cliente_norte, "tren-0090", "2027-01-11", "negro", 22, "8433210")
    datos = cliente_norte.get("/api/v1/lotes/L-07/racimos-en-pie?fecha=2027-01-11").json()
    assert datos["semana"] == "2027-W02"
    negro = next(c for c in datos["cohortes"] if c["semana_encinte"] == "2026-W45")
    assert (negro["cortados"], negro["en_pie"], negro["estado"]) == (22, 1372, "COSECHABLE")
    azul = next(c for c in datos["cohortes"] if c["semana_encinte"] == "2026-W40")
    assert (azul["en_pie"], azul["estado"]) == (13, "VENCIDA")
    assert [c["cinta"] for c in datos["cosechables"]] == ["amarillo", "verde", "café", "negro"]


def test_cedula_no_aparece_en_logs_ni_respuesta(cliente_norte, caplog):
    with caplog.at_level(logging.INFO, logger="trenes"):
        respuesta = registrar(cliente_norte, "tren-0100", "2027-01-11", "negro", 22, "1045123987")
    assert "1045123987" not in respuesta.content.decode()
    assert "1045123987" not in caplog.text
    assert Tren.objects.get().cedula_cortero == "1045123987"