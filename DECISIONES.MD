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