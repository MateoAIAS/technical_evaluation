import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Cohorte(models.Model):
    class Finca(models.TextChoices):
        LA_CEIBA = "LA_CEIBA", "La Ceiba"
        EL_TOTUMO = "EL_TOTUMO", "El Totumo"

    class Cinta(models.TextChoices):
        AZUL = "azul", "Azul"
        BLANCO = "blanco", "Blanco"
        AMARILLO = "amarillo", "Amarillo"
        VERDE = "verde", "Verde"
        CAFE = "café", "Café"
        NEGRO = "negro", "Negro"
        NARANJA = "naranja", "Naranja"
        ROJO = "rojo", "Rojo"
        MORADO = "morado", "Morado"
        GRIS = "gris", "Gris"

    lote_codigo = models.CharField(max_length=5)
    finca = models.CharField(max_length=20, choices=Finca.choices)
    semana_encinte = models.DateField(
        help_text="Lunes correspondiente a la semana ISO de encinte."
    )
    cinta = models.CharField(max_length=10, choices=Cinta.choices)
    encintados = models.PositiveIntegerField()
    perdidos = models.PositiveIntegerField(default=0)
    cortados_iniciales = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["lote_codigo", "semana_encinte"]
        constraints = [
            models.UniqueConstraint(
                fields=["lote_codigo", "semana_encinte"],
                name="cohorte_unica_por_lote_semana",
            ),
            models.CheckConstraint(
                condition=models.Q(perdidos__lte=models.F("encintados")),
                name="cohorte_perdidos_no_superan_encintados",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    cortados_iniciales__lte=models.F("encintados")
                ),
                name="cohorte_cortados_no_superan_encintados",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    perdidos__lte=(
                        models.F("encintados")
                        - models.F("cortados_iniciales")
                    )
                ),
                name="cohorte_saldo_inicial_no_negativo",
            ),
        ]
        indexes = [
            models.Index(
                fields=["lote_codigo", "cinta", "semana_encinte"],
                name="cohorte_lote_cinta_sem_idx",
            ),
            models.Index(
                fields=["lote_codigo", "semana_encinte"],
                name="cohorte_lote_semana_idx",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.lote_codigo} - "
            f"{self.semana_encinte.strftime('%G-W%V')} - "
            f"{self.cinta}"
        )

    @property
    def semana_encinte_iso(self) -> str:
        return self.semana_encinte.strftime("%G-W%V")


class Tren(models.Model):
    class Cable(models.TextChoices):
        NORTE = "NORTE", "Norte"
        SUR = "SUR", "Sur"
        UNICO = "UNICO", "Único"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    cohorte = models.ForeignKey(
        Cohorte,
        related_name="trenes",
        on_delete=models.PROTECT,
    )
    fecha = models.DateField()
    racimos = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(25),
        ]
    )
    cedula_cortero = models.CharField(max_length=10)
    cable = models.CharField(max_length=10, choices=Cable.choices)
    registrado_por = models.CharField(max_length=30)
    registrado_en = models.DateTimeField(auto_now_add=True)
    idempotency_key = models.CharField(
        max_length=100,
        unique=True,
    )
    request_fingerprint = models.CharField(max_length=64)
    en_pie_cohorte = models.PositiveIntegerField(
        help_text="Racimos en pie de la cohorte justo después de este tren."
    )

    class Meta:
        ordering = ["-registrado_en"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(racimos__gte=1)
                & models.Q(racimos__lte=25),
                name="tren_racimos_entre_1_y_25",
            ),
        ]
        indexes = [
            models.Index(
                fields=["cohorte", "fecha"],
                name="tren_cohorte_fecha_idx",
            ),
            models.Index(
                fields=["fecha", "cable"],
                name="tren_fecha_cable_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.id} - {self.cohorte.lote_codigo} - {self.racimos}"