import re
from datetime import timedelta

from rest_framework import serializers

from trenes import reloj
from trenes.dominio import CINTAS


class TrenEntradaSerializer(serializers.Serializer):
    fecha = serializers.DateField(
        error_messages={"invalid": "Use el formato AAAA-MM-DD.",
                        "required": "La fecha es obligatoria."}
    )
    cinta = serializers.ChoiceField(
        choices=CINTAS,
        error_messages={"invalid_choice": "Cinta no válida.",
                        "required": "La cinta es obligatoria."},
    )
    racimos = serializers.IntegerField(
        min_value=1, max_value=25,
        error_messages={
            "invalid": "Los racimos deben ser un número entero.",
            "min_value": "Los racimos deben estar entre 1 y 25.",
            "max_value": "Los racimos deben estar entre 1 y 25.",
            "required": "Los racimos son obligatorios.",
        },
    )
    cedula_cortero = serializers.CharField(
        error_messages={"required": "La cédula del cortero es obligatoria.",
                        "blank": "La cédula del cortero es obligatoria."}
    )

    def validate_racimos(self, valor):
        # Python trata true y false como enteros; aquí no son válidos.
        if isinstance(self.initial_data.get("racimos"), bool):
            raise serializers.ValidationError("Los racimos deben ser un número entero.")
        return valor

    def validate_fecha(self, valor):
        hoy = reloj.hoy()
        if valor not in (hoy, hoy - timedelta(days=1)):
            raise serializers.ValidationError("La fecha debe ser hoy o ayer.")
        return valor

    def validate_cedula_cortero(self, valor):
        if not re.fullmatch(r"\d{6,10}", valor):
            raise serializers.ValidationError(
                "La cédula debe tener de 6 a 10 dígitos, sin puntos ni espacios."
            )
        return valor


def errores_400(errores: dict) -> dict:
    return {
        "errores": [
            {"campo": campo, "mensaje": str(mensajes[0])}
            for campo, mensajes in errores.items()
        ]
    }