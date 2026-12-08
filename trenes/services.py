"""Casos de uso del corte: registrar un tren y consultar racimos en pie."""
import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from datetime import date, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum, Value
from django.db.models.functions import Coalesce

from trenes.dominio import (
    EDAD_MAX_COSECHA,
    EDAD_MIN_COSECHA,
    edad_semanas,
    estado_cohorte,
    lunes_iso,
    semana_iso,
)
from trenes.models import Cohorte, Tren

logger = logging.getLogger("trenes")


class ConflictoNegocio(Exception):
    def __init__(self, cuerpo: dict):
        self.cuerpo = cuerpo


class ClaveReutilizada(Exception):
    """La misma Idempotency-Key llegó con otro contenido."""


@dataclass
class Resultado:
    tren: Tren
    en_pie: int
    creado: bool


def huella(lote: str, datos: dict) -> str:
    """HMAC del contenido: compara reintentos sin guardar la cédula en claro."""
    contenido = json.dumps(
        {"lote": lote, **{k: str(v) for k, v in datos.items()}}, sort_keys=True
    )
    return hmac.new(
        settings.SECRET_KEY.encode(), contenido.encode(), hashlib.sha256
    ).hexdigest()


def cohortes_con_saldo(lote: str):
    return Cohorte.objects.filter(lote_codigo=lote).annotate(
        cortados_app=Coalesce(Sum("trenes__racimos"), Value(0))
    )


def en_pie(cohorte) -> int:
    return (
        cohorte.encintados - cohorte.perdidos
        - cohorte.cortados_iniciales - cohorte.cortados_app
    )


def cosechables(lote: str, fecha: date) -> list[dict]:
    lunes = lunes_iso(fecha)
    desde = lunes - timedelta(weeks=EDAD_MAX_COSECHA)
    hasta = lunes - timedelta(weeks=EDAD_MIN_COSECHA)
    filas = cohortes_con_saldo(lote).filter(
        semana_encinte__gte=desde, semana_encinte__lte=hasta
    ).order_by("semana_encinte")
    return [
        {
            "cinta": c.cinta,
            "semana_encinte": c.semana_encinte_iso,
            "edad_semanas": edad_semanas(c.semana_encinte, fecha),
            "en_pie": en_pie(c),
        }
        for c in filas
    ]


def _respuesta_existente(tren: Tren, firma: str) -> Resultado:
    if tren.request_fingerprint != firma:
        raise ClaveReutilizada()
    return Resultado(tren=tren, en_pie=tren.en_pie_cohorte, creado=False)


def registrar_tren(lote: str, datos: dict, clave: str, sesion) -> Resultado:
    firma = huella(lote, datos)

    existente = Tren.objects.select_related("cohorte").filter(
        idempotency_key=clave
    ).first()
    if existente:
        return _respuesta_existente(existente, firma)

    fecha = datos["fecha"]
    lunes = lunes_iso(fecha)
    try:
        with transaction.atomic():
            # Bloquea la cohorte: Norte y Sur se serializan sobre el mismo saldo.
            cohorte = (
                Cohorte.objects.select_for_update()
                .filter(
                    lote_codigo=lote,
                    cinta=datos["cinta"],
                    semana_encinte__gte=lunes - timedelta(weeks=EDAD_MAX_COSECHA),
                    semana_encinte__lte=lunes - timedelta(weeks=EDAD_MIN_COSECHA),
                )
                .first()
            )
            if cohorte is None:
                raise ConflictoNegocio({
                    "motivo": "COHORTE_NO_COSECHABLE",
                    "mensaje": (
                        f"La cinta {datos['cinta']} no tiene cohorte cosechable "
                        f"en {lote} para la semana {semana_iso(fecha)}."
                    ),
                    "en_pie": None,
                    "cosechables": cosechables(lote, fecha),
                })

            # Repetir la búsqueda bajo el bloqueo cubre reintentos simultáneos.
            existente = Tren.objects.filter(idempotency_key=clave).first()
            if existente:
                return _respuesta_existente(existente, firma)

            cortados_app = cohorte.trenes.aggregate(
                total=Coalesce(Sum("racimos"), Value(0))
            )["total"]
            saldo = (
                cohorte.encintados - cohorte.perdidos
                - cohorte.cortados_iniciales - cortados_app
            )
            if datos["racimos"] > saldo:
                raise ConflictoNegocio({
                    "motivo": "SALDO_INSUFICIENTE",
                    "mensaje": (
                        f"La cohorte {cohorte.semana_encinte_iso} ({cohorte.cinta}) "
                        f"tiene {saldo} racimos en pie y el tren trae {datos['racimos']}."
                    ),
                    "en_pie": saldo,
                    "cosechables": cosechables(lote, fecha),
                })

            tren = Tren.objects.create(
                cohorte=cohorte,
                fecha=fecha,
                racimos=datos["racimos"],
                cedula_cortero=datos["cedula_cortero"],
                cable=sesion.cable,
                registrado_por=sesion.recibidor,
                idempotency_key=clave,
                request_fingerprint=firma,
                en_pie_cohorte=saldo - datos["racimos"],
            )
    except IntegrityError:
        existente = Tren.objects.filter(idempotency_key=clave).first()
        if existente is None:
            raise
        return _respuesta_existente(existente, firma)

    logger.info(
        "tren_registrado id=%s lote=%s cohorte=%s racimos=%s cable=%s",
        tren.id, lote, cohorte.semana_encinte_iso, tren.racimos, tren.cable,
    )
    return Resultado(tren=tren, en_pie=tren.en_pie_cohorte, creado=True)


def racimos_en_pie(lote: str, finca: str, fecha: date) -> dict:
    lunes = lunes_iso(fecha)
    filas = cohortes_con_saldo(lote).filter(
        semana_encinte__lte=lunes
    ).order_by("semana_encinte")
    cohortes = []
    for c in filas:
        edad = edad_semanas(c.semana_encinte, fecha)
        saldo = en_pie(c)
        estado = estado_cohorte(edad)
        # Las vencidas sin saldo no aportan a la decisión del recibidor.
        if estado == "VENCIDA" and saldo == 0:
            continue
        cohortes.append({
            "semana_encinte": c.semana_encinte_iso,
            "cinta": c.cinta,
            "edad_semanas": edad,
            "encintados": c.encintados,
            "perdidos": c.perdidos,
            "cortados": c.cortados_iniciales + c.cortados_app,
            "en_pie": saldo,
            "estado": estado,
        })
    return {
        "lote": lote,
        "finca": finca,
        "fecha": fecha.isoformat(),
        "semana": semana_iso(fecha),
        "cohortes": cohortes,
        "cosechables": [
            {k: c[k] for k in ("cinta", "semana_encinte", "edad_semanas", "en_pie")}
            for c in cohortes if c["estado"] == "COSECHABLE"
        ],
    }
