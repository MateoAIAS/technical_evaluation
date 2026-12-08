import re
from datetime import date

from django.conf import settings
from django.shortcuts import render
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from trenes import reloj
from trenes.dominio import (
    CINTAS,
    FINCA_DE_LOTE,
    LOTES_POR_FINCA,
    edad_semanas,
    enmascarar_cedula,
    semana_iso,
)
from trenes.serializers import TrenEntradaSerializer, errores_400
from trenes.services import (
    ClaveReutilizada,
    ConflictoNegocio,
    racimos_en_pie,
    registrar_tren,
)

CLAVE_VALIDA = re.compile(r"^[A-Za-z0-9-]{8,100}$")


def verificar_lote(codigo: str, sesion):
    finca = FINCA_DE_LOTE.get(codigo)
    if finca is None:
        return Response({"mensaje": "El lote no existe."}, status=404)
    if finca != sesion.finca:
        return Response({"mensaje": "El lote no es de la finca de la sesión."}, status=403)
    return None


def tren_a_json(tren) -> dict:
    c = tren.cohorte
    return {
        "id": str(tren.id),
        "lote": c.lote_codigo,
        "fecha": tren.fecha.isoformat(),
        "semana_corte": semana_iso(tren.fecha),
        "cinta": c.cinta,
        "semana_encinte": c.semana_encinte_iso,
        "edad_semanas": edad_semanas(c.semana_encinte, tren.fecha),
        "racimos": tren.racimos,
        "en_pie_cohorte": tren.en_pie_cohorte,
        "cortero": enmascarar_cedula(tren.cedula_cortero),
        "cable": tren.cable,
        "registrado_por": tren.registrado_por,
        "registrado_en": tren.registrado_en.isoformat(),
    }


class TrenesView(APIView):
    def post(self, request, codigo):
        error = verificar_lote(codigo, request.user)
        if error:
            return error
        clave = request.headers.get("Idempotency-Key", "")
        if not CLAVE_VALIDA.match(clave):
            return Response(errores_400({"Idempotency-Key": [
                "Cabecera obligatoria: de 8 a 100 letras, dígitos o guiones."
            ]}), status=400)
        entrada = TrenEntradaSerializer(data=request.data)
        if not entrada.is_valid():
            return Response(errores_400(entrada.errors), status=400)
        try:
            resultado = registrar_tren(codigo, entrada.validated_data, clave, request.user)
        except ConflictoNegocio as conflicto:
            return Response(conflicto.cuerpo, status=409)
        except ClaveReutilizada:
            return Response({
                "motivo": "CLAVE_REUTILIZADA",
                "mensaje": "La Idempotency-Key ya se usó con otros datos.",
            }, status=422)
        codigo_http = status.HTTP_201_CREATED if resultado.creado else status.HTTP_200_OK
        return Response(tren_a_json(resultado.tren), status=codigo_http)


class RacimosEnPieView(APIView):
    def get(self, request, codigo):
        error = verificar_lote(codigo, request.user)
        if error:
            return error
        try:
            fecha = date.fromisoformat(request.query_params.get("fecha", ""))
        except ValueError:
            return Response(errores_400({"fecha": ["Use el formato AAAA-MM-DD."]}), status=400)
        return Response(racimos_en_pie(codigo, request.user.finca, fecha))


def pantalla_recibidor(request):
    # Las sesiones de demostración solo se listan en DEBUG (ver D-15).
    return render(request, "trenes/recibidor.html", {
        "cintas": CINTAS,
        "lotes_por_finca": LOTES_POR_FINCA,
        "sesiones": settings.SESIONES_SIMULADAS if settings.DEBUG else {},
        "hoy": reloj.hoy().isoformat(),
    })
