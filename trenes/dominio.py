"""Reglas puras del dominio: semanas ISO, cintas, edades y lotes."""
from datetime import date, timedelta

CINTAS = [
    "azul", "blanco", "amarillo", "verde", "café",
    "negro", "naranja", "rojo", "morado", "gris",
]
EDAD_MIN_COSECHA = 10
EDAD_MAX_COSECHA = 13

# Configuración de fincas y lotes (4.1). No es una entidad persistente.
LOTES_POR_FINCA = {
    "LA_CEIBA": [f"L-{n:02d}" for n in range(1, 25)],
    "EL_TOTUMO": [f"L-{n:02d}" for n in range(25, 41)],
}
FINCA_DE_LOTE = {
    lote: finca for finca, lotes in LOTES_POR_FINCA.items() for lote in lotes
}


def lunes_iso(fecha: date) -> date:
    return fecha - timedelta(days=fecha.isoweekday() - 1)


def semana_iso(fecha: date) -> str:
    return fecha.strftime("%G-W%V")


def edad_semanas(semana_encinte: date, fecha_tren: date) -> int:
    return (lunes_iso(fecha_tren) - semana_encinte).days // 7


def estado_cohorte(edad: int) -> str:
    if edad < EDAD_MIN_COSECHA:
        return "EN_DESARROLLO"
    if edad <= EDAD_MAX_COSECHA:
        return "COSECHABLE"
    return "VENCIDA"


def enmascarar_cedula(cedula: str) -> str:
    return "xxxxxx" + cedula[-4:]
