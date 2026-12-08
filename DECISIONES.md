# Registro de decisiones — DS-FS-20261120-pzne

Inicio: 12:26 · Fin de la Parte 1: pendiente · Fin: pendiente

## Supuestos

| # | Supuesto | Por qué lo asumí | Qué cambiaría si es falso |
|---|---|---|---|
| S-01 | Cohorte y Tren serán las dos entidades persistentes. | El enunciado pide dos entidades y el contrato gira alrededor de estas dos. El lote y la finca pueden manejarse como datos de la cohorte y configuración. | Crearía modelos separados para Lote y Finca y migraría las relaciones correspondientes. |
| S-02 | Una cinta puede aparecer en varias cohortes, pero para una fecha solo puede existir una cohorte cosechable de esa cinta en el lote. | La secuencia se repite cada diez semanas y la ventana cosechable dura cuatro semanas. | Si pudieran coexistir dos cohortes cosechables de la misma cinta, el cliente tendría que enviar también la semana de encinte. |
| S-03 | La fecha de hoy y ayer se calcula con la zona horaria America/Bogota. | Toda la operación del enunciado ocurre en Colombia y se indica expresamente esa zona horaria. | Haría configurable la zona horaria por finca. |
| S-04 | El identificador de un intento de registro será generado por la tablet y no se derivará de los datos del tren. | Dos trenes diferentes pueden tener los mismos datos operativos y llegar dentro del mismo minuto. | Si existiera un identificador físico del tren, podría usarse como clave de idempotencia. |
| S-05 | Los trenes históricos usados para calcular los cortados iniciales se cargarán como registros de Tren. | El saldo debe poder calcularse con la misma fuente de datos que usarán los registros nuevos. | Si se entregara una fuente histórica externa, se integraría mediante una carga o una tabla de saldo inicial documentada. |
| S-06 | Si llega una Idempotency-Key ya usada con datos distintos, respondo 422 CLAVE_REUTILIZADA. | El contrato no define ese caso y aceptarlo callado fue lo que hizo perder trenes en la v1. | Si negocio prefiere 409, cambio el código de estado y el mensaje. |
| S-07 | El GET no muestra cohortes vencidas que ya no tienen racimos en pie. | Un lote tiene unas 300 cohortes y al recibidor no le sirve ver las que ya se acabaron. | Agrego un parámetro para traer el historial completo. |
| S-08 | Cada tren guarda cuántos racimos quedaron en pie justo después de registrarlo. | Así un reintento devuelve exactamente la misma respuesta que el registro original. | Calcularía el saldo actual en cada respuesta. |
| S-09 | La cédula se guarda completa en la base, pero nunca sale en logs ni en respuestas. | Nómina la necesita para pagar y la Ley 1581 pide no exponerla. | Cifraría la columna con una llave fuera del repositorio. |

## Decisiones

### D-01 Django y Django REST Framework

- **Tema:** stack
- **Contexto:** La prueba pide una API, persistencia, una pantalla pequeña y pruebas dentro de 120 minutos.
- **Alternativas consideradas:** Django con Django REST Framework permite resolver API, ORM, plantillas y pruebas en un solo proyecto. FastAPI reduce código para una API aislada, pero exigiría escoger e integrar por separado ORM, migraciones y renderizado de la pantalla.
- **Decisión:** Usar Django 5.2 y Django REST Framework.
- **Por qué:** Permite entregar el corte vertical completo con pocas dependencias y con herramientas que conozco.
- **Consecuencias y trade-offs:** El proyecto incluye componentes de Django que no usaremos directamente, pero se reduce el trabajo de integración.
- **Dónde se ve:** `requirements.txt`, `config/settings.py`.

### D-02 Monolito modular

- **Tema:** arquitectura
- **Contexto:** Solo se necesitan dos endpoints, dos entidades y una pantalla.
- **Alternativas consideradas:** Un monolito Django mantiene API, persistencia y pantalla juntas. Separar frontend y backend permitiría despliegues independientes, pero agrega configuración, CORS y dos procesos.
- **Decisión:** Usar un solo proyecto Django con una aplicación `trenes`.
- **Por qué:** Es la arquitectura más pequeña que cubre todo el alcance y puede explicarse con facilidad.
- **Consecuencias y trade-offs:** El frontend queda acoplado al despliegue de Django, algo aceptable para este corte vertical.
- **Dónde se ve:** `config/`, `trenes/`.

### D-03 PostgreSQL en Docker

- **Tema:** operación
- **Contexto:** La prueba requiere consistencia transaccional y concurrencia real. SQLite no ofrece el comportamiento de bloqueo de filas que necesita `select_for_update()`.
- **Alternativas consideradas:** PostgreSQL local requiere instalación previa. SQLite es más rápido de iniciar, pero no permite demostrar correctamente la concurrencia. PostgreSQL en Docker deja el entorno reproducible.
- **Decisión:** Ejecutar PostgreSQL 17 con Docker Compose y Django localmente.
- **Por qué:** Reproduce la base de datos necesaria sin exigir PostgreSQL instalado en el equipo evaluador.
- **Consecuencias y trade-offs:** Docker debe estar disponible y se mantiene un proceso adicional durante la ejecución.
- **Dónde se ve:** `docker-compose.yml`, `.env.example`.

### D-04 Configuración mediante variables de entorno

- **Tema:** seguridad
- **Contexto:** La clave de Django y las credenciales de base de datos no deben quedar acopladas al código.
- **Alternativas consideradas:** Escribir los valores directamente simplifica unos minutos, pero mezcla configuración y código. Agregar `django-environ` facilita el manejo del archivo, pero suma una dependencia para un caso pequeño.
- **Decisión:** Leer variables de entorno y cargar `.env` con una función local mínima.
- **Por qué:** Mantiene los secretos locales fuera del repositorio sin agregar otra biblioteca.
- **Consecuencias y trade-offs:** El cargador solo cubre pares simples `CLAVE=VALOR`; no pretende reemplazar un gestor de configuración.
- **Dónde se ve:** `config/settings.py`, `.env.example`, `.gitignore`.

### D-05 PostgreSQL como única base de datos de desarrollo y pruebas

- **Tema:** pruebas
- **Contexto:** Las pruebas críticas deben validar transacciones y bloqueos de filas.
- **Alternativas consideradas:** Usar SQLite para pruebas sería más rápido, pero ocultaría diferencias importantes de concurrencia. Usar PostgreSQL conserva el mismo comportamiento entre ejecución y pruebas.
- **Decisión:** Todas las pruebas usarán PostgreSQL.
- **Por qué:** La condición de carrera sobre los racimos en pie es una de las reglas más importantes de la prueba.
- **Consecuencias y trade-offs:** Las pruebas requieren que el contenedor esté activo y serán un poco más lentas.
- **Dónde se ve:** `config/settings.py`, `docker-compose.yml`, `pytest.ini`.

### D-06 No separar el frontend

- **Tema:** diseño
- **Contexto:** La pantalla es un único formulario para una tablet y el tiempo total es limitado.
- **Alternativas consideradas:** React permitiría una interfaz independiente, pero requiere compilación, enrutamiento y configuración de CORS. Django Templates con JavaScript permite consumir la misma API sin esos componentes.
- **Decisión:** Usar Django Templates, HTML, CSS propio y JavaScript vanilla.
- **Por qué:** Permite priorizar accesibilidad, validación y privacidad sin gastar tiempo en infraestructura de frontend.
- **Consecuencias y trade-offs:** La interfaz tendrá menos componentes reutilizables, lo cual es aceptable porque solo existe una pantalla.
- **Dónde se ve:** Se implementará en las plantillas y archivos estáticos de `trenes`.

### D-07 No implementar autenticación corporativa real

- **Tema:** seguridad
- **Contexto:** El enunciado permite simular la sesión y excluye la integración con proveedores reales de autenticación.
- **Alternativas consideradas:** Crear usuarios Django agregaría administración de credenciales que no forma parte del alcance. Un token Bearer local puede representar recibidor, finca y cable con menos código.
- **Decisión:** Implementar una autenticación Bearer simulada para el corte vertical.
- **Por qué:** Permite demostrar autorización por finca sin ampliar el alcance.
- **Consecuencias y trade-offs:** Los tokens locales no tendrán rotación, expiración ni revocación. En producción integraría el sistema con el proveedor corporativo mediante OpenID Connect y mapearía sus claims a recibidor, finca y cable.
- **Dónde se ve:** Se implementará en `trenes/authentication.py`.

## Lo que dejé fuera y por qué

- No se configuró un frontend separado porque la prueba solo requiere una pantalla.
- No se agregó Redis porque la idempotencia debe quedar respaldada por la base de datos.
- No se agregaron servicios en la nube porque el enunciado solicita ejecución local.
- No se implementó autenticación corporativa porque el enunciado permite simularla.
- No se agregaron modelos de Lote, Finca, Cable o Usuario para respetar el límite de dos entidades.

## Si tuviera más tiempo

- Separaría la configuración de desarrollo, pruebas y producción.
- Integraría la identidad corporativa mediante OpenID Connect.
- Agregaría un gestor de secretos para los entornos desplegados.
- Automatizaría pruebas, estilo y revisión de seguridad en integración continua.

### D-08 Representación de la semana ISO

- **Tema:** datos
- **Contexto:** La edad de una cohorte depende de la diferencia entre semanas ISO, incluso cuando cambia el año.
- **Alternativas consideradas:** Guardar `2026-W45` como texto conserva el formato original, pero obliga a interpretarlo para ordenar y calcular. Guardar el lunes de cada semana como fecha permite usar operaciones de fecha y generar el texto ISO cuando se presenta.
- **Decisión:** Guardar `semana_encinte` como la fecha del lunes de la semana ISO.
- **Por qué:** Evita cálculos manuales incorrectos en cambios de año como `2026-W53` a `2027-W01`.
- **Consecuencias y trade-offs:** La base de datos no muestra directamente el texto `AAAA-Www`; se genera con `strftime("%G-W%V")`.
- **Dónde se ve:** `trenes/models.py`, `trenes/management/commands/cargar_datos_iniciales.py`.

### D-09 Cortados iniciales de la cohorte

- **Tema:** datos
- **Contexto:** El enunciado entrega la cantidad total ya cortada por cohorte, pero no entrega cada tren histórico, su fecha, cortero, cable ni clave de idempotencia.
- **Alternativas consideradas:** Crear trenes históricos obligaría a inventar datos que no existen. Ignorar los cortados produciría saldos incorrectos. Un campo de saldo inicial permite conservar el dato entregado y sumar los trenes nuevos.
- **Decisión:** Guardar `cortados_iniciales` en la cohorte y calcular los cortados como ese valor más la suma de los trenes registrados por esta aplicación.
- **Por qué:** Conserva exactamente los datos suministrados sin inventar información sensible ni operativa.
- **Consecuencias y trade-offs:** Mientras exista este corte, el cálculo depende de un valor inicial agregado. En una migración real importaría los trenes históricos o mantendría un asiento explícito de apertura.
- **Dónde se ve:** `trenes/models.py`, `trenes/management/commands/cargar_datos_iniciales.py`.

### D-10 Restricciones de integridad en la base de datos

- **Tema:** datos
- **Contexto:** La aplicación no debe aceptar cohortes duplicadas ni saldos iniciales negativos, incluso si los datos se cargan por fuera de la API.
- **Alternativas consideradas:** Validar solo en serializers da mejores mensajes, pero puede omitirse en comandos o scripts. Las restricciones de PostgreSQL protegen todas las rutas de escritura.
- **Decisión:** Agregar unicidad por lote y semana y restricciones para evitar perdidos o cortados superiores a los encintados.
- **Por qué:** Son invariantes simples y estables que la base de datos puede garantizar.
- **Consecuencias y trade-offs:** Los errores directos de base de datos son menos amigables; la API seguirá validando para presentar mensajes comprensibles.
- **Dónde se ve:** `trenes/models.py`, migración `0001_initial.py`.

### D-11 Clave de idempotencia persistente y única

- **Tema:** concurrencia
- **Contexto:** Una solicitud puede reenviarse y dos solicitudes iguales pueden llegar al servidor al mismo tiempo.
- **Alternativas consideradas:** Una caché con vencimiento reproduce el comportamiento temporal de la v1 y puede perder información al reiniciarse. Una restricción única en PostgreSQL resuelve también solicitudes concurrentes.
- **Decisión:** Guardar una clave generada por la tablet con restricción única y una huella del contenido de la solicitud.
- **Por qué:** El reintento conserva su identidad sin hacer que dos trenes reales compartan una clave derivada del minuto.
- **Consecuencias y trade-offs:** La clave se conserva de forma permanente y debe verificarse contra la huella antes de devolver un tren existente.
- **Dónde se ve:** `trenes/models.py`; su comportamiento se implementará en `trenes/services.py`.

### D-12 Carga inicial mediante comando idempotente

- **Tema:** operación
- **Contexto:** El evaluador debe poder preparar los datos sin editar manualmente la base de datos.
- **Alternativas consideradas:** Un fixture JSON es corto, pero no explica conversiones como la semana ISO ni actualiza datos existentes. Un comando permite validar, convertir y volver a ejecutar la carga.
- **Decisión:** Crear `cargar_datos_iniciales` con `update_or_create()`.
- **Por qué:** Deja la preparación reproducible y evita duplicados cuando el comando se ejecuta más de una vez.
- **Consecuencias y trade-offs:** Tiene más código que un fixture, aunque sigue siendo pequeño y explícito.
- **Dónde se ve:** `trenes/management/commands/cargar_datos_iniciales.py`.

### D-13 Trenes inmutables desde las interfaces de escritura

- **Tema:** trazabilidad
- **Contexto:** El enunciado indica que los trenes no se modifican ni eliminan.
- **Alternativas consideradas:** Sobrescribir `save()` y `delete()` impediría cambios en cualquier contexto, pero también dificultaría migraciones y tareas administrativas controladas. Limitar los endpoints y el administrador protege las interfaces usadas en este corte.
- **Decisión:** Exponer únicamente creación y lectura, y deshabilitar agregar, cambiar y eliminar trenes en el administrador.
- **Por qué:** Cumple el flujo del alcance sin agregar una implementación compleja de eventos o auditoría.
- **Consecuencias y trade-offs:** Un script con acceso directo al ORM todavía podría modificar registros; en producción reforzaría esto mediante permisos de base de datos o una auditoría append-only.
- **Dónde se ve:** `trenes/admin.py` y, posteriormente, las rutas de la API.

### D-14 Zona horaria de Bogotá en el servidor

- **Tema:** datos
- **Contexto:** El tren debe ser de hoy o de ayer, y la empacadora trabaja con la hora de Colombia.
- **Alternativas consideradas:** Dejar UTC y convertir en cada validación funciona, pero es fácil olvidar la conversión en algún punto. Poner la zona del proyecto en America/Bogota hace que localdate() devuelva el día correcto en todo el código.
- **Decisión:** Configurar TIME_ZONE = America/Bogota y LANGUAGE_CODE = es-co.
- **Por qué:** Con UTC, un tren registrado a las 19:30 de Colombia quedaba con fecha de mañana y se rechazaba.
- **Consecuencias y trade-offs:** Si mañana entra una finca en otro país, la zona tendría que configurarse por finca.
- **Dónde se ve:** `config/settings.py`.

### D-15 Sesión simulada con token Bearer

- **Tema:** seguridad
- **Contexto:** Cada recibidor opera solo los lotes de su finca y el enunciado permite simular la sesión.
- **Alternativas consideradas:** Usuarios de Django con contraseña agregan pantallas y datos que la prueba no pide. Un diccionario de tokens en settings deja probar finca y cable con muy poco código.
- **Decisión:** Una clase de autenticación de DRF que lee el token y arma la sesión con recibidor, finca y cable.
- **Por qué:** Me permite demostrar el 403 por finca sin construir un sistema de usuarios.
- **Consecuencias y trade-offs:** Los tokens no vencen ni se revocan. En producción cambiaría esta clase por una que valide el JWT del proveedor corporativo con OpenID Connect y lea finca y cable de sus claims. El resto del código no cambia porque solo usa request.user.
- **Dónde se ve:** `trenes/authentication.py`, `config/settings.py`.

### D-16 Logs sin datos personales

- **Tema:** seguridad
- **Contexto:** La Ley 1581 pide que la cédula del cortero no aparezca en los registros.
- **Alternativas consideradas:** Enmascarar la cédula en el log, como hacía la v1, igual deja parte del dato. No escribirla nunca es más simple de revisar.
- **Decisión:** El logger de la aplicación registra id del tren, lote, cohorte, racimos y cable, nunca la cédula.
- **Por qué:** Para rastrear un tren basta el id, y nómina consulta la base, no los logs.
- **Consecuencias y trade-offs:** Para investigar un reclamo hay que ir a la base con el id del tren.
- **Dónde se ve:** `config/settings.py` y, en el Paso 5, `trenes/services.py`.

### D-17 Capa de servicio para registrar el tren

- **Tema:** patrón
- **Contexto:** Registrar un tren mezcla edad de cohorte, saldo, idempotencia y bloqueo. Si eso queda en la vista se mezcla con HTTP.
- **Alternativas consideradas:** Meter todo en la vista es más corto, pero no se prueba por separado. Un repositorio genérico agrega una capa que aquí no aporta. Una función de servicio con transacción es el punto medio.
- **Decisión:** dominio.py para reglas puras, services.py para el caso de uso y views.py solo para traducir HTTP.
- **Por qué:** Cada regla queda en un solo lugar y la vista se lee en un minuto.
- **Consecuencias y trade-offs:** Hay tres archivos en lugar de uno.
- **Dónde se ve:** `trenes/dominio.py`, `trenes/services.py`, `trenes/views.py`.

### D-18 Bloqueo de fila sobre la cohorte

- **Tema:** concurrencia
- **Contexto:** Norte y Sur registran trenes de los mismos lotes y juntos no pueden pasar los racimos en pie.
- **Alternativas consideradas:** Leer el saldo y guardar sin bloqueo deja pasar dos trenes a la vez. Un bloqueo de tabla frena todos los lotes. Bloquear solo la fila de la cohorte frena únicamente a quien toca el mismo saldo.
- **Decisión:** transaction.atomic con select_for_update sobre la cohorte. Calculo el saldo y creo el tren dentro del bloqueo.
- **Por qué:** El segundo tren espera unos milisegundos y ve el saldo ya descontado.
- **Consecuencias y trade-offs:** En el pico de L-03 llega un tren cada 40 segundos, así que la espera es despreciable.
- **Dónde se ve:** `trenes/services.py`, función registrar_tren.

### D-19 Clave reutilizada con datos distintos

- **Tema:** seguridad
- **Contexto:** En la v1, una clave repetida devolvía el tren viejo aunque el tren nuevo fuera otro. Así se perdieron trenes.
- **Alternativas consideradas:** Devolver 200 siempre repite el error de la v1. Crear un tren nuevo rompe la idempotencia. Comparar una huella del contenido distingue un reintento de un tren distinto.
- **Decisión:** Guardo un HMAC del contenido. Si la clave existe y la huella coincide, respondo 200 con el original. Si no coincide, respondo 422 CLAVE_REUTILIZADA.
- **Por qué:** Un tren distinto nunca queda tapado por otro. Uso HMAC y no SHA-256 simple porque la cédula tiene pocos dígitos y se adivinaría por fuerza bruta.
- **Consecuencias y trade-offs:** Si cambia SECRET_KEY, los reintentos de trenes viejos darían 422. Es un caso raro.
- **Dónde se ve:** `trenes/services.py`, funciones huella y _respuesta_existente.

### D-20 Qué probé y qué no

- **Tema:** pruebas
- **Contexto:** Tenía poco tiempo y había que priorizar lo que hace perder plata o datos.
- **Alternativas consideradas:** Buscar cobertura alta con pruebas de cada función, o probar el contrato HTTP con los casos del enunciado. Elegí lo segundo porque prueba lo que ve la tablet.
- **Decisión:** 23 pruebas de API contra PostgreSQL: los 6 trenes en orden, saldo exacto y saldo más uno, racimos 1 y 25, cédula de 6 y 10 dígitos, cinta, fecha, clave faltante, reintento, regresión de la v1, cables que comparten saldo, 401, 403, 404 y la cédula ausente de logs y respuestas.
- **Por qué:** Son las reglas que, si fallan, dejan trenes sin pagar o exponen la cédula.
- **Consecuencias y trade-offs:** No probé la concurrencia con hilos reales ni medí el rendimiento con 600.000 trenes. Quedan en "Si tuviera más tiempo".
- **Dónde se ve:** `trenes/tests/`.

- No medí el rendimiento con 600.000 trenes. Tenía listo el plan: llenar la tabla con bulk_create y medir el p95 del POST con 200 peticiones. Lo dejé pendiente por tiempo.
- No corrí una revisión automática de accesibilidad con axe-core. La haría con Playwright y @axe-core/playwright sobre la pantalla a 1280 × 800.
- No probé la concurrencia con hilos reales. La regla se protege con select_for_update y la probé de forma secuencial entre los dos cables.
- No restringí qué lotes cuelgan de cada cable (L-03 y L-04 solo en el Norte). El enunciado lo da como información y no como regla de registro.