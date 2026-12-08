# Guía: registrar racimos perdidos de una cohorte

El supervisor registra, con un motivo, racimos perdidos de una cohorte. Los perdidos bajan los racimos en pie, igual que los cortados.

## 1. Decide cómo guardarlo
No sobrescribas `Cohorte.perdidos`: se pierde la trazabilidad. Crea un modelo nuevo `Perdida` que nunca se modifica, igual que `Tren`.

`trenes/models.py`:
```python
class Perdida(models.Model):
    class Motivo(models.TextChoices):
        VENCIDO = "VENCIDO", "Vencido"
        CAIDO = "CAIDO", "Caído o volcado"
        ENFERMEDAD = "ENFERMEDAD", "Enfermedad"
        OTRO = "OTRO", "Otro"

    cohorte = models.ForeignKey(Cohorte, related_name="perdidas", on_delete=models.PROTECT)
    racimos = models.PositiveIntegerField()
    motivo = models.CharField(max_length=20, choices=Motivo.choices)
    detalle = models.CharField(max_length=200, blank=True)
    registrado_por = models.CharField(max_length=30)
    registrado_en = models.DateTimeField(auto_now_add=True)
    idempotency_key = models.CharField(max_length=100, unique=True)
```
Ejecuta `python manage.py makemigrations trenes` y `python manage.py migrate`.

## 2. Ajusta el cálculo de racimos en pie
Hoy la fórmula está en dos lugares de `trenes/services.py`: la función `en_pie` (consulta) y el cálculo de `saldo` dentro de `registrar_tren`. Las dos deben restar la suma de `perdidas__racimos`.

Cuidado: si anotas dos `Sum` sobre relaciones distintas en la misma consulta, Django multiplica las filas. Usa subconsultas:
```python
from django.db.models import OuterRef, Subquery

def suma(modelo):
    return Coalesce(Subquery(
        modelo.objects.filter(cohorte=OuterRef("pk")).values("cohorte")
        .annotate(t=Sum("racimos")).values("t")), Value(0))
```

## 3. Escribe el servicio
En `trenes/services.py`, crea `registrar_perdida(lote, semana_encinte, racimos, motivo, clave, sesion)` copiando la estructura de `registrar_tren`:
1. `transaction.atomic()` y `select_for_update()` sobre la cohorte. Esto evita que un tren y una pérdida dejen el saldo negativo.
2. Revisa la clave de idempotencia dentro del bloqueo.
3. Si `racimos > saldo`, lanza `ConflictoNegocio` con motivo SALDO_INSUFICIENTE.
4. Crea la `Perdida`.

## 4. Permisos
Agrega un rol a la sesión: en `config/settings.py`, cada sesión simulada lleva `"rol": "RECIBIDOR"` o `"rol": "SUPERVISOR"`, y `SesionRecibidor` en `trenes/authentication.py` recibe ese campo. Crea un permiso DRF `EsSupervisor` que revise `request.user.rol`. El recibidor no registra pérdidas.

## 5. Endpoint
El enunciado limita la API a dos endpoints, así que este se agrega solo cuando negocio lo apruebe:
`POST /api/v1/lotes/{codigo}/cohortes/{semana_encinte}/perdidas` con cuerpo `{"racimos": 10, "motivo": "CAIDO", "detalle": "..."}`.
Reutiliza `verificar_lote` de `trenes/views.py` para el 403 y el 404. Crea un serializer con racimos de 1 en adelante y motivo dentro de las opciones.

## 6. Interfaz
1. En `trenes/templates/trenes/recibidor.html`, agrega una sección visible solo para el supervisor con: cohorte (select con las cohortes del GET), racimos, motivo (radio con texto) y detalle.
2. Repite el patrón de accesibilidad: `label for`, `aria-describedby` hacia un `<p class="error">`, `aria-live` para el resultado.
3. Agrega `validarPerdida` en `trenes/static/trenes/validacion.js` con las mismas reglas del serializer.

## 7. Pruebas
- Servidor (`trenes/tests/`): pérdida válida baja el en pie, pérdida mayor al saldo da 409, recibidor da 403, reintento con la misma clave no duplica, una pérdida y un tren simultáneos no dejan saldo negativo.
- Cliente (`cliente_tests/`): bordes de `validarPerdida`.
- Ejecuta `pytest` y `npm test`.
