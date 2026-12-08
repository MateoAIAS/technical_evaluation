# Incidente: trenes sin pagar en el cable Norte de La Ceiba (9 y 10 de diciembre de 2026)

## Hechos
- 9-dic: el contador de ganchos del cable Norte contó 3961 racimos y la v1 registró 3412 (diferencia 549). 10-dic: 3884 contra 3297 (diferencia 587). Total: 1136.
- El mismo 9-dic, el cable Sur y El Totumo cuadraron con diferencia 0.
- La cuadrilla C-03 (L-03) reclamó 68 trenes y le pagaron 59: faltan 9.
- Las métricas muestran idem_hit=0 el 18-nov, 1 el 2-dic, 26 el 9-dic y 27 el 10-dic. No hubo errores 5xx y el p95 fue de 47 ms.

## Línea de tiempo
1. 18-nov: sin coincidencias de clave, la conciliación cuadra.
2. 30-nov: versión 2.3.0, la tablet reintenta tras 8 s. Solo se probó en El Totumo.
3. 2-dic 08:14: un POST tarda 8420 ms, la tablet reintenta con la misma clave y la API responde 200 HIT con los mismos racimos (21) y el mismo cortero. Es un reintento legítimo y la conciliación cuadra.
4. 7-dic: inicia el pico; L-03 y L-04 envían un tren cada 40 a 60 segundos.
5. 9-dic 07:14:08: tren de 25 racimos, cortero 3348, clave L-03|gris|2026-12-09|07:14. A las 07:14:52 llega otro tren de 23 racimos, cortero 7720, en el mismo minuto: misma clave, la API responde 200 HIT con el tren original y la tablet muestra «Tren registrado». El segundo tren nunca se guardó.
6. Lo mismo pasa en L-04 a las 07:16 y en L-03 el 10-dic a las 07:41.

## Hipótesis y evidencia

| Hipótesis | Evidencia | Resultado |
|---|---|---|
| Los corteros inflan la cuenta | El contador de ganchos es un sensor independiente y cuenta más que la app. El Sur y El Totumo cuadran con los mismos corteros. | Descartada |
| La tablet lenta pierde trenes | Los HIT del 9-dic duran 10 ms y la tablet recibió respuesta. La lentitud del 2-dic produjo un reintento con datos iguales y ese día la conciliación cuadró. | Descartada como causa. La tablet sí contribuye porque muestra «Tren registrado» con un 200. |
| Error de infraestructura | errores_5xx=0 y p95 de 47 ms. La API respondió 200 a propósito. | Descartada |
| Relojes desfasados | El desfase medido es de 426 ms. Sincronizar relojes no evita que dos trenes caigan en el mismo minuto. Corregir el reloj no cambia la clave. | Descartada |
| Colisión de la clave de idempotencia | Los HIT traen racimos_recibidos y cortero_recibido distintos al original. idem_hit sube de 1 a 26 cuando la frecuencia baja a menos de un minuto. Solo falla el cable con lotes de alta frecuencia (L-03 y L-04 están en el Norte). | Confirmada |

## Causa raíz
La clave de idempotencia se arma con datos del negocio y el minuto (lote|cinta|fecha|hh:mm). Dos trenes distintos del mismo lote y cinta en el mismo minuto comparten clave. El servidor trata el segundo como reintento sin comparar el contenido y responde 200. La tablet muestra éxito con 200 y el recibidor no se entera.

Capa: el defecto nace en el cliente (diseño de la clave) y lo completa el servidor (acepta una clave repetida sin validar el contenido). Las métricas se ven sanas porque un HIT es una respuesta 200 válida: no es un error técnico, es un error funcional.

## Prevención en este corte
1. La tablet genera un UUID por tren (`crypto.randomUUID()`) y lo conserva solo para los reintentos de ese tren (`trenes/static/trenes/recibidor.js`).
2. El servidor guarda una huella HMAC del contenido. Si la clave llega con otro contenido, responde 422 CLAVE_REUTILIZADA, nunca 200 (`trenes/services.py`).
3. La clave se guarda para siempre con restricción única en PostgreSQL, no 24 horas en caché.
4. Prueba de regresión: `test_regresion_v1_tren_distinto_con_misma_clave_no_se_oculta`.

## Acciones correctivas
- Cruzar los HIT del 9 y 10 de diciembre (racimos_recibidos y cortero_recibido) con la nómina para pagar los trenes perdidos.
- Agregar una alerta cuando idem_hit supere un umbral o cuando la conciliación diaria tenga diferencia distinta de 0.
