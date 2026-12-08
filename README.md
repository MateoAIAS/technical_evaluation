# technical_evaluation
Evaluación técnica 2026 IAS Software.
Fecha y hora de inicio: 08/12/2026 12:19:53

Fecha y hora límite: 08/12/2026 14:19:53

Fin de la Parte 1: 13:55

# Registro de trenes de banano: Agrícola Los Cativos

Corte vertical de la prueba DS-FS-20261120-pzne: API, persistencia y pantalla del recibidor.
Django 5.2, Django REST Framework y PostgreSQL 17.

## Instalar

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
docker compose up -d               # PostgreSQL en el puerto 55432
python manage.py migrate
python manage.py cargar_datos_iniciales
```

## Ejecutar

```bash
python manage.py runserver
```

Sesiones simuladas (cabecera `Authorization: Bearer <token>`):

| Token | Recibidor | Finca | Cable |
|---|---|---|---|
| tok-ceiba-n1 | R-CEIBA-N1 | LA_CEIBA | NORTE |
| tok-ceiba-s1 | R-CEIBA-S1 | LA_CEIBA | SUR |
| tok-totumo-u1 | R-TOTUMO-U1 | EL_TOTUMO | UNICO |

Ejemplo:

```bash
curl -H "Authorization: Bearer tok-ceiba-n1" \
  "http://127.0.0.1:8000/api/v1/lotes/L-07/racimos-en-pie?fecha=2027-01-11"
```

## Pantalla del recibidor

Con `DJANGO_DEBUG=True`, abre http://127.0.0.1:8000/ y elige la sesión simulada, el lote y la fecha.

## Probar

Con el contenedor de PostgreSQL arriba:

```bash
pytest          # servidor y pantalla
npm test        # validación del cliente (Node 18 o superior, sin dependencias)
```

Las pruebas fijan la fecha en el lunes 11 de enero de 2027 y recorren los 6 trenes de ejemplo en orden,
los bordes de validación, la idempotencia, el saldo compartido entre cables, el acceso por finca
y la ausencia de la cédula en logs y respuestas.

## Documentos

- `DECISIONES.md`: supuestos y decisiones.
- `INCIDENTE.md`: análisis del incidente de la v1.
- `RIESGOS.md`: riesgos técnicos.
- `GUIA-EXTENSION.md`: cómo agregar el registro de racimos perdidos.
