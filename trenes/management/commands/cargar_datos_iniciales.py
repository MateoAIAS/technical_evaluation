from datetime import date, datetime

from django.core.management.base import BaseCommand
from django.db import transaction

from trenes.models import Cohorte


COHORTES_L07 = [
    {
        "semana_encinte": "2026-W40",
        "cinta": "azul",
        "encintados": 1402,
        "perdidos": 18,
        "cortados_iniciales": 1371,
    },
    {
        "semana_encinte": "2026-W41",
        "cinta": "blanco",
        "encintados": 1388,
        "perdidos": 12,
        "cortados_iniciales": 1362,
    },
    {
        "semana_encinte": "2026-W42",
        "cinta": "amarillo",
        "encintados": 1415,
        "perdidos": 15,
        "cortados_iniciales": 1370,
    },
    {
        "semana_encinte": "2026-W43",
        "cinta": "verde",
        "encintados": 1440,
        "perdidos": 9,
        "cortados_iniciales": 820,
    },
    {
        "semana_encinte": "2026-W44",
        "cinta": "café",
        "encintados": 1376,
        "perdidos": 7,
        "cortados_iniciales": 160,
    },
    {
        "semana_encinte": "2026-W45",
        "cinta": "negro",
        "encintados": 1398,
        "perdidos": 4,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W46",
        "cinta": "naranja",
        "encintados": 1421,
        "perdidos": 3,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W47",
        "cinta": "rojo",
        "encintados": 1405,
        "perdidos": 6,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W48",
        "cinta": "morado",
        "encintados": 1390,
        "perdidos": 2,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W49",
        "cinta": "gris",
        "encintados": 1433,
        "perdidos": 5,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W50",
        "cinta": "azul",
        "encintados": 1451,
        "perdidos": 0,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W51",
        "cinta": "blanco",
        "encintados": 1412,
        "perdidos": 1,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W52",
        "cinta": "amarillo",
        "encintados": 1446,
        "perdidos": 2,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2026-W53",
        "cinta": "verde",
        "encintados": 1409,
        "perdidos": 0,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2027-W01",
        "cinta": "café",
        "encintados": 1397,
        "perdidos": 0,
        "cortados_iniciales": 0,
    },
    {
        "semana_encinte": "2027-W02",
        "cinta": "negro",
        "encintados": 512,
        "perdidos": 0,
        "cortados_iniciales": 0,
    },
]


def iso_week_to_date(iso_week: str) -> date:
    return datetime.strptime(
        f"{iso_week}-1",
        "%G-W%V-%u",
    ).date()


class Command(BaseCommand):
    help = "Carga las cohortes iniciales proporcionadas para el lote L-07."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        created_count = 0
        updated_count = 0

        for item in COHORTES_L07:
            semana_iso = item["semana_encinte"]
            semana_encinte = iso_week_to_date(semana_iso)

            _, created = Cohorte.objects.update_or_create(
                lote_codigo="L-07",
                semana_encinte=semana_encinte,
                defaults={
                    "finca": Cohorte.Finca.LA_CEIBA,
                    "cinta": item["cinta"],
                    "encintados": item["encintados"],
                    "perdidos": item["perdidos"],
                    "cortados_iniciales": item[
                        "cortados_iniciales"
                    ],
                },
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Carga terminada: "
                f"{created_count} cohortes creadas y "
                f"{updated_count} actualizadas."
            )
        )