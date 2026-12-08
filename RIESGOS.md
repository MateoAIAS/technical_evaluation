# Riesgos técnicos

| # | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| R-01 | La tablet pierde la respuesta y el recibidor registra de nuevo el mismo tren con otra clave: se paga doble. | Media | Alto | La clave se conserva mientras no cambien los datos. Pendiente: pedir confirmación si llega un tren idéntico en menos de 30 s. La conciliación diaria con el contador de ganchos lo detecta. |
| R-02 | El GET suma los trenes de cada cohorte en cada consulta y se vuelve lento con 600.000 trenes. | Baja | Medio | Índice por cohorte en Tren y unos 50 trenes por cohorte. Si la medición supera 200 ms, guardar un acumulado de cortados en la cohorte dentro de la misma transacción. |
| R-03 | La cédula se guarda en claro en la base. | Media | Alto | No sale en logs ni respuestas. Pendiente: cifrar la columna y limitar el acceso de lectura a nómina. |
| R-04 | Los tokens simulados no vencen ni se revocan. | Alta en producción | Alto | Solo para la prueba. En producción, OIDC con el proveedor corporativo y tokens de vida corta. |
| R-05 | Un script con acceso al ORM modifica o borra trenes. | Baja | Alto | Admin sin permisos de cambio. Pendiente: permisos de base de datos solo INSERT y SELECT sobre trenes. |
| R-06 | El bloqueo de fila genera espera en el pico. | Baja | Bajo | Un tren cada 40 s por lote. La transacción dura milisegundos. |
| R-07 | El reloj de la tablet tiene otra fecha cerca de medianoche. | Baja | Medio | El servidor valida hoy o ayer con su propia hora de Bogotá y es la autoridad. |
| R-08 | No se midió rendimiento ni accesibilidad automática. | Alta | Medio | Pendiente documentado en DECISIONES.md. |
