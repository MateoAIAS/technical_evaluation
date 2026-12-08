# Prueba técnica — Desarrollador de Software (full-stack) — DS-FS-20261120-pzne

## 1. Antes de empezar

- Tienes 120 minutos desde que abres este documento. Registra en DECISIONES.md la hora de inicio, la hora en que terminaste la Parte 1 y la hora de fin.
- Lee todo el enunciado antes de empezar. Las tres partes son obligatorias.
- Tiempo sugerido: Parte 1 30 min · Parte 2 25 min · Parte 3 20 min · DECISIONES.md 12 min.
- Si el tiempo no alcanza, trabaja en este orden: Parte 1, Parte 2, Parte 3. Entrega lo que tengas y explica en DECISIONES.md qué faltó y cómo lo resolverías.
- No se espera: más de un corte vertical; diseño visual propio de alta fidelidad; despliegue en la nube; integración con proveedores reales de autenticación; más endpoints, pantallas o entidades de los indicados.
- Si algo es ambiguo, no preguntes: decide, documenta el supuesto en DECISIONES.md y sigue.
- Se valora la solución más adecuada para el contexto descrito: rendimiento, seguridad, mantenibilidad y buenas prácticas. Que funcione no basta.

## 2. Contexto de negocio

Agrícola Los Cativos S. A. S. exporta banano desde dos fincas de Carepa (Urabá): La Ceiba, con dos cables vía (Norte y Sur), y El Totumo, con uno. Cada semana, los encintadores marcan los racimos recién paridos con una cinta del color de esa semana, que dice cuándo se pueden cortar.

El cable vía lleva los racimos en trenes a la empacadora, donde el recibidor de cada cable registra cada tren en una tablet: lote, cinta, racimos y cortero. Con ese registro, nómina paga el corte a destajo.

La tablet está a la intemperie, junto al cable, frente a los corteros que esperan. Los recibidores la usan con guantes y la comparten entre dos turnos; uno no distingue el rojo del verde.

Los lunes se registran los trenes del domingo. En diciembre, pico de cosecha, los lotes cercanos a la empacadora de La Ceiba envían trenes cada minuto. La aplicación actual (v1) dejó trenes sin pagar esos días.

## 3. Objetivo

Construir el corte vertical (API, persistencia y pantalla del recibidor) que registra cada tren contra la cohorte correcta; analizar el incidente de la v1, registrar riesgos y dejar una guía de extensión.

## 4. Datos iniciales y glosario

Estos son los únicos insumos de la prueba. No necesitas buscar información externa.

### 4.1 Datos de ejemplo

Agrícola Los Cativos S. A. S., Carepa (Antioquia). Datos sintéticos. Todas las horas son de Colombia (America/Bogota).

Fincas y lotes (pueden ir como configuración):

| Finca | Cables | Lotes |
|---|---|---|
| LA_CEIBA | NORTE y SUR | L-01 a L-24 (L-03 y L-04 junto a la empacadora, en el cable Norte; L-07 a L-12 cuelgan en cualquiera de los dos cables) |
| EL_TOTUMO | UNICO | L-25 a L-40 |

Cohortes del lote L-07 al iniciar el lunes 11 de enero de 2027 (cortados: suma de los trenes ya registrados):

| Semana de encinte | Cinta | Encintados | Perdidos | Cortados |
|---|---|---|---|---|
| 2026-W40 | azul | 1402 | 18 | 1371 |
| 2026-W41 | blanco | 1388 | 12 | 1362 |
| 2026-W42 | amarillo | 1415 | 15 | 1370 |
| 2026-W43 | verde | 1440 | 9 | 820 |
| 2026-W44 | café | 1376 | 7 | 160 |
| 2026-W45 | negro | 1398 | 4 | 0 |
| 2026-W46 | naranja | 1421 | 3 | 0 |
| 2026-W47 | rojo | 1405 | 6 | 0 |
| 2026-W48 | morado | 1390 | 2 | 0 |
| 2026-W49 | gris | 1433 | 5 | 0 |
| 2026-W50 | azul | 1451 | 0 | 0 |
| 2026-W51 | blanco | 1412 | 1 | 0 |
| 2026-W52 | amarillo | 1446 | 2 | 0 |
| 2026-W53 | verde | 1409 | 0 | 0 |
| 2027-W01 | café | 1397 | 0 | 0 |
| 2027-W02 | negro | 512 | 0 | 0 |

Trenes de ejemplo, que llegan en este orden el lunes 11 de enero de 2027, todos registrados por el recibidor R-CEIBA-N1 (cable NORTE de LA_CEIBA):

| Tren | Hora de registro | Lote | Fecha del tren | Cinta | Racimos | Cédula del cortero |
|---|---|---|---|---|---|---|
| T-1 | 05:40 | L-07 | 2027-01-11 | blanco | 14 | 1045123987 |
| T-2 | 05:41 | L-07 | 2027-01-10 | blanco | 14 | 1045123987 |
| T-3 | 06:12 | L-07 | 2027-01-11 | negro | 22 | 8433210 |
| T-4 | 06:13 | L-07 | 2027-01-11 | amarillo | 25 | 1027884310 |
| T-5 | 06:13 | L-07 | 2027-01-11 | amarillo | 8 | 71298544 |
| T-6 | 06:20 | L-07 | 2027-01-10 | negro | 10 | 8433210 |

Operación: hay 40 lotes, unas 12.000 cohortes y 600.000 trenes registrados desde 2021; un lote tiene unas 300 cohortes. La Ceiba registra de 250 a 280 trenes por día entre los dos cables y El Totumo, unos 65. En temporada normal, un lote en corte envía un tren cada 3 a 5 minutos; en el pico de diciembre, L-03 y L-04 envían uno cada 40 a 60 segundos.

Funcionamiento de la v1: la tablet arma la clave de idempotencia con el lote, la cinta, la fecha y la hora y el minuto del dispositivo (L-03|gris|2026-12-09|07:14). La API guarda cada clave 24 horas; si llega una clave ya guardada, responde 200 con el tren original y no registra otro. La tablet muestra «Tren registrado» con 200 o con 201.

Registros de la v1 en 2026 (servidor «api», tablet del cable Norte de La Ceiba «tab-n1», contador de ganchos de cada cable «cable» y nómina «nomina»):

```text
11-18 07:02:14.331 api     POST /v1/trenes 201 dur=38ms clave=L-03|negro|2026-11-18|07:02 cohorte=2026-W35 racimos=22 cortero=xxxxxx0917 cable=NORTE
11-18 07:05:49.870 api     POST /v1/trenes 201 dur=40ms clave=L-03|negro|2026-11-18|07:05 cohorte=2026-W35 racimos=24 cortero=xxxxxx3348 cable=NORTE
11-18 18:00:00.000 cable   CONCILIACION finca=LA_CEIBA cable=NORTE fecha=2026-11-18 contador_ganchos=1802 racimos_app=1802 diferencia=0
11-19 09:00:00.000 api     METRICAS dia=2026-11-18 post=237 idem_hit=0 p95_post=44ms errores_5xx=0
11-30 05:00:00.010 api     INFO despliegue version=2.3.0 cambio="la tablet reintenta el envío tras 8 s sin respuesta" pruebas=finca_EL_TOTUMO
12-02 08:14:11.698 tab-n1  WARN sin respuesta en 8000 ms reintento=1 clave=L-18|morado|2026-12-02|08:14
12-02 08:14:12.118 api     POST /v1/trenes 201 dur=8420ms clave=L-18|morado|2026-12-02|08:14 cohorte=2026-W38 racimos=21 cortero=xxxxxx5512 cable=NORTE
12-02 08:14:12.190 api     POST /v1/trenes 200 dur=9ms idem=HIT clave=L-18|morado|2026-12-02|08:14 tren_original=t-88120 racimos_recibidos=21 cortero_recibido=xxxxxx5512
12-02 18:00:00.000 cable   CONCILIACION finca=LA_CEIBA cable=NORTE fecha=2026-12-02 contador_ganchos=2016 racimos_app=2016 diferencia=0
12-03 09:00:00.000 api     METRICAS dia=2026-12-02 post=250 idem_hit=1 p95_post=46ms errores_5xx=0
12-07 06:00:00.000 api     INFO semana=2026-W50 cosechables=rojo(2026-W37) morado(2026-W38) gris(2026-W39) azul(2026-W40)
12-09 07:13:31.204 api     POST /v1/trenes 201 dur=39ms clave=L-03|gris|2026-12-09|07:13 cohorte=2026-W39 racimos=24 cortero=xxxxxx0917 cable=NORTE
12-09 07:14:08.377 api     POST /v1/trenes 201 dur=41ms clave=L-03|gris|2026-12-09|07:14 cohorte=2026-W39 racimos=25 cortero=xxxxxx3348 cable=NORTE
12-09 07:14:52.910 api     POST /v1/trenes 200 dur=11ms idem=HIT clave=L-03|gris|2026-12-09|07:14 tren_original=t-91544 racimos_recibidos=23 cortero_recibido=xxxxxx7720
12-09 07:14:52.958 tab-n1  INFO mensaje="Tren registrado" estado=200 lote=L-03 cinta=gris racimos=23
12-09 07:15:40.118 api     POST /v1/trenes 201 dur=40ms clave=L-03|gris|2026-12-09|07:15 cohorte=2026-W39 racimos=25 cortero=xxxxxx0917 cable=NORTE
12-09 07:16:21.660 api     POST /v1/trenes 201 dur=38ms clave=L-04|azul|2026-12-09|07:16 cohorte=2026-W40 racimos=22 cortero=xxxxxx4471 cable=NORTE
12-09 07:16:58.004 api     POST /v1/trenes 200 dur=10ms idem=HIT clave=L-04|azul|2026-12-09|07:16 tren_original=t-91551 racimos_recibidos=24 cortero_recibido=xxxxxx2093
12-09 07:21:03.442 api     POST /v1/trenes 201 dur=42ms clave=L-21|rojo|2026-12-09|07:21 cohorte=2026-W37 racimos=20 cortero=xxxxxx6650 cable=SUR
12-09 07:25:37.019 api     POST /v1/trenes 201 dur=39ms clave=L-21|rojo|2026-12-09|07:25 cohorte=2026-W37 racimos=19 cortero=xxxxxx8204 cable=SUR
12-09 08:40:12.300 tab-n1  INFO reloj_dispositivo=08:40:12.300 hora_servidor=08:40:11.874 desfase_ms=426
12-09 18:00:00.000 cable   CONCILIACION finca=LA_CEIBA cable=NORTE fecha=2026-12-09 contador_ganchos=3961 racimos_app=3412 diferencia=549
12-09 18:00:00.000 cable   CONCILIACION finca=LA_CEIBA cable=SUR fecha=2026-12-09 contador_ganchos=2208 racimos_app=2208 diferencia=0
12-09 18:00:00.000 cable   CONCILIACION finca=EL_TOTUMO cable=UNICO fecha=2026-12-09 contador_ganchos=1437 racimos_app=1437 diferencia=0
12-10 06:52:44.000 nomina  RECLAMO cuadrilla=C-03 lote=L-03 fecha=2026-12-09 trenes_segun_cuadrilla=68 trenes_pagados=59
12-10 07:41:09.512 api     POST /v1/trenes 201 dur=40ms clave=L-03|gris|2026-12-10|07:41 cohorte=2026-W39 racimos=24 cortero=xxxxxx1185 cable=NORTE
12-10 07:41:55.207 api     POST /v1/trenes 200 dur=10ms idem=HIT clave=L-03|gris|2026-12-10|07:41 tren_original=t-92307 racimos_recibidos=22 cortero_recibido=xxxxxx3348
12-10 09:00:00.000 api     METRICAS dia=2026-12-09 post=339 idem_hit=26 p95_post=47ms errores_5xx=0
12-10 18:00:00.000 cable   CONCILIACION finca=LA_CEIBA cable=NORTE fecha=2026-12-10 contador_ganchos=3884 racimos_app=3297 diferencia=587
12-11 09:00:00.000 api     METRICAS dia=2026-12-10 post=331 idem_hit=27 p95_post=46ms errores_5xx=0
```

### 4.2 Contrato de API o sistema bajo prueba

Cada petición lleva el token de sesión del recibidor (Authorization: Bearer), que identifica al recibidor, su finca y su cable. Solo existen estos dos endpoints.

```text
POST /api/v1/lotes/{codigo}/trenes                        solo para un lote de la finca de la sesión
Cabecera: Idempotency-Key                                 obligatoria; la genera la tablet
Cuerpo:
{
  "fecha": "2027-01-11",                 fecha en que el tren llegó a la empacadora: hoy o ayer
  "cinta": "negro",                      azul | blanco | amarillo | verde | café | negro | naranja | rojo | morado | gris
  "racimos": 22,                         entero de 1 a 25
  "cedula_cortero": "1045123987"         de 6 a 10 dígitos
}
201: Tren
400: { "errores": [ { "campo": "racimos", "mensaje": "..." } ] }
403: el lote no es de la finca de la sesión
404: el lote no existe
409: { "motivo": "COHORTE_NO_COSECHABLE" | "SALDO_INSUFICIENTE", "mensaje": "...", "en_pie": ..., "cosechables": [ Cosechable ] }
     en_pie: racimos en pie de la cohorte de esa cinta (solo con SALDO_INSUFICIENTE)

GET /api/v1/lotes/{codigo}/racimos-en-pie?fecha=2027-01-11    solo para un lote de la finca de la sesión
200: RacimosEnPie
403 y 404: como en el POST

Tren:
{
  "id": "...",
  "lote": "L-07",
  "fecha": "2027-01-11",
  "semana_corte": "2027-W02",
  "cinta": "negro",
  "semana_encinte": "2026-W45",
  "edad_semanas": 10,
  "racimos": 22,
  "en_pie_cohorte": ...,
  "cortero": "xxxxxx3987",
  "cable": "NORTE",
  "registrado_por": "R-CEIBA-N1",
  "registrado_en": "..."
}

Cosechable: { "cinta": "amarillo", "semana_encinte": "2026-W42", "edad_semanas": 13, "en_pie": ... }

RacimosEnPie:
{
  "lote": "L-07",
  "finca": "LA_CEIBA",
  "fecha": "2027-01-11",
  "semana": "2027-W02",
  "cohortes": [ { "semana_encinte": "2026-W45", "cinta": "negro", "edad_semanas": 10, "encintados": 1398,
                  "perdidos": 4, "cortados": ..., "en_pie": ..., "estado": "COSECHABLE" } ],
                                         estado: EN_DESARROLLO | COSECHABLE | VENCIDA
  "cosechables": [ Cosechable ]
}
```

### 4.3 Glosario del dominio

- Lote: unidad de cultivo con código propio; pertenece a una finca.
- Semana: semana ISO, de lunes a domingo, identificada como AAAA-Www (2027-W02 va del 11 al 17 de enero de 2027).
- Encinte: cada semana, los encintadores ponen a cada racimo recién parido una cinta del color de esa semana.
- Cohorte: racimos de un lote encintados en la misma semana.
- Secuencia de cintas: azul, blanco, amarillo, verde, café, negro, naranja, rojo, morado y gris. Cada semana usa el color siguiente y, después del gris, vuelve al azul; la secuencia continúa sin reiniciarse al cambiar de año. Por eso un lote tiene el mismo color en varias cohortes a la vez.
- Edad de una cohorte: número de semanas entre su semana de encinte y la semana del tren.
- Cohorte cosechable: la que tiene de 10 a 13 semanas de edad, ambas inclusive. Con más de 13 semanas está vencida: sus racimos ya no son exportables y no se cuelgan en el cable; el supervisor los registra como perdidos.
- Racimos en pie de una cohorte: encintados menos perdidos menos cortados.
- Tren: grupo de hasta 25 racimos que el cable vía lleva de un lote a la empacadora. Todos los racimos de un tren son del mismo lote, de la misma cinta y del mismo cortero.
- Cierre: la empacadora registra trenes hasta las 18:00. Los que llegan después, y los del domingo, se registran al día siguiente con la fecha en que llegaron.
- Contador de ganchos: sensor de cada cable que cuenta los racimos que llegan a la empacadora.
- Pago a destajo: el cortero cobra por racimo registrado.


## 5. Lo que debes resolver

### 5.1 Parte 1: Corte vertical: API y persistencia (30 min)

Construir desde cero los 2 endpoints y las 2 entidades descritos, con sus reglas de negocio y pruebas.

La API registra un tren solo si su cinta corresponde a una cohorte del lote que se pueda cortar en la semana de la fecha del tren y con racimos en pie suficientes, y devuelve los racimos en pie del lote por cohorte (4.1 y 4.2). Las pruebas cubren los 6 trenes de ejemplo, en orden, y sus bordes.

Entregables de esta parte: código del servidor, pruebas del servidor, README.md.

### 5.2 Parte 2: Corte vertical: interfaz (25 min)

Construir la pantalla y el formulario que consumen tu API, con validación coherente en cliente y servidor, accesibilidad WCAG 2.2 AA y protección de los datos sensibles en ambas capas.

El recibidor elige un lote de su finca y la fecha del tren (hoy o ayer), ve los racimos en pie por cohorte y registra cada tren (cinta, racimos y cédula del cortero). Ve el tren registrado o el motivo del rechazo con las cintas válidas, y corrige sin volver a digitar lo demás. Los errores indican qué campo corregir.

Entregables de esta parte: código del cliente, pruebas del cliente.

### 5.3 Parte 3: Incidente, riesgos y extensión (20 min)

Analizar el incidente descrito, que cruza cliente y servidor, registrar los riesgos técnicos y dejar una guía para que un desarrollador junior extienda el corte.

El 9 y el 10 de diciembre, el contador de ganchos del cable Norte de La Ceiba contó 1.136 racimos más que la v1, y la cuadrilla C-03 reclamó 9 trenes sin pagar. El jefe de empacadora culpa a los corteros; el recibidor, a la tablet lenta; infraestructura no vio errores; desarrollo propone sincronizar relojes. Registros en 4.1.

En INCIDENTE.md documenta hipótesis, evidencia con que descartaste cada una, causa raíz, capa y prevención en tu corte; en RIESGOS.md, riesgos con probabilidad, impacto y mitigación. El supervisor podrá registrar, con un motivo, racimos perdidos de una cohorte: GUIA-EXTENSION.md debe permitir a un desarrollador recién llegado agregarlo en ambas capas sin ayuda.

Entregables de esta parte: INCIDENTE.md, RIESGOS.md, GUIA-EXTENSION.md.


## 6. Requisitos no funcionales y restricciones

- Rendimiento: POST con p95 ≤ 300 ms y GET con p95 ≤ 200 ms, con 600.000 trenes.
- Concurrencia: los cables Norte y Sur de La Ceiba registran trenes de los mismos lotes y juntos nunca superan los racimos en pie de una cohorte.
- Reintentos: la red se cae a ratos; un tren reenviado no se duplica y un tren distinto nunca se pierde.
- Privacidad (Ley 1581 de 2012): la cédula del cortero se guarda, pero solo se muestra con los cuatro últimos dígitos, no aparece en los registros y no queda en la tablet compartida.
- Acceso: cada recibidor opera solo los lotes de su finca; simula la sesión y explica en DECISIONES.md cómo integrarías la identidad corporativa.
- Trazabilidad: los trenes no se modifican ni eliminan.
- Cliente: tablet Android de 1280 × 800 con Chrome, con guantes y a pleno sol; la oficina usa Edge y Firefox. WCAG 2.2 AA.
- Tecnología: libre entre las aprobadas por IAS, ejecutable localmente.

## 7. Verificación y calidad

Tu entrega debe incluir pruebas automatizadas que se ejecuten con un solo comando documentado en el README, y al menos una verificación no funcional: una medición de rendimiento del endpoint más exigido y una revisión automática de accesibilidad de la pantalla. Indica en DECISIONES.md qué probaste, qué no y por qué.

## 8. Registro de decisiones

DECISIONES.md es obligatorio y se evalúa tanto como la solución. Registra cada decisión que tomes, no solo las grandes: tecnología, arquitectura, patrones, diseño, datos, seguridad, rendimiento, pruebas y lo que decidiste no hacer. Para cada una explica qué alternativas consideraste y por qué elegiste la tuya en este contexto. En la sustentación tendrás que defender cada decisión registrada.

```markdown
# Registro de decisiones — DS-FS-20261120-pzne
Inicio: <hora> · Fin de la Parte 1: <hora> · Fin: <hora>

## Supuestos
| # | Supuesto | Por qué lo asumí | Qué cambiaría si es falso |
|---|---|---|---|

## Decisiones
### D-01 <Título corto>
- **Tema:** stack | arquitectura | patrón | diseño | datos | seguridad | rendimiento | pruebas | operación | proceso | otro
- **Contexto:** qué problema o restricción obliga a decidir.
- **Alternativas consideradas:** al menos dos, con pros y contras en este contexto.
- **Decisión:** qué elegí.
- **Por qué:** la razón determinante, con datos del enunciado si aplica.
- **Consecuencias y trade-offs:** qué gano, qué sacrifico, qué deuda acepto.
- **Dónde se ve:** archivo, componente, commit o artefacto.

(Una entrada por cada decisión: no solo las grandes. Incluye lo que decidiste no hacer.)

## Lo que dejé fuera y por qué

## Si tuviera más tiempo
```

## 9. Uso de IA

Puedes usar asistentes de IA durante la prueba. No necesitas entregar tus conversaciones con la IA.
Ten presente que la evaluación no termina con la entrega. En una sustentación de 30 minutos, sin asistencia de IA, tendrás que:
- explicar tu solución de memoria y recorrerla sin ayuda;
- defender cada decisión de DECISIONES.md y las alternativas que descartaste;
- adaptar tu solución en vivo a un cambio que se te planteará;
- responder por cualquier parte de lo que entregaste.

Lo que no puedas explicar o defender en la sustentación no cuenta como evidencia, aunque esté en la entrega. Usa la IA como apoyo, pero toma tú cada decisión y asegúrate de entender todo lo que entregas.

## 10. Criterio de completitud

Tu prueba está completa cuando se cumple todo lo siguiente:
- Parte 1: Los endpoints responden según las reglas de negocio y sus pruebas pasan con un solo comando.
- Parte 2: La pantalla y el formulario funcionan contra tu API, la validación es coherente en ambas capas y las pruebas pasan.
- Parte 3: INCIDENTE.md ubica la causa raíz en la capa correcta con evidencia y GUIA-EXTENSION.md permite extender el corte sin ayuda.
- DECISIONES.md registra cada decisión con sus alternativas y las tres horas.

Una parte incompleta se evalúa por lo que muestra; lo que no alcanzaste a hacer se explorará en la sustentación.

## 11. Entrega

Entrega un repositorio Git con commits pequeños y descriptivos (la historia de commits se revisa) y un README con los comandos para instalar, ejecutar y probar.

Archivos obligatorios:
- `README.md`
- `DECISIONES.md`
- `INCIDENTE.md`
- `RIESGOS.md`
- `GUIA-EXTENSION.md`
