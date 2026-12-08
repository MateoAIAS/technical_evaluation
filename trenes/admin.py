from django.contrib import admin

from trenes.models import Cohorte, Tren


@admin.register(Cohorte)
class CohorteAdmin(admin.ModelAdmin):
    list_display = (
        "lote_codigo",
        "finca",
        "semana_encinte",
        "cinta",
        "encintados",
        "perdidos",
        "cortados_iniciales",
    )
    list_filter = ("finca", "cinta")
    search_fields = ("lote_codigo",)
    ordering = ("lote_codigo", "semana_encinte")


@admin.register(Tren)
class TrenAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cohorte",
        "fecha",
        "racimos",
        "cable",
        "registrado_por",
        "registrado_en",
    )
    list_filter = ("cable", "fecha")
    search_fields = (
        "id",
        "cohorte__lote_codigo",
        "registrado_por",
    )
    readonly_fields = (
        "id",
        "cohorte",
        "fecha",
        "racimos",
        "cedula_cortero",
        "cable",
        "registrado_por",
        "registrado_en",
        "idempotency_key",
        "request_fingerprint",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False