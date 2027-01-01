# Base Lista

[![Tests](https://github.com/AJ3210-coder/base-lista/actions/workflows/tests.yml/badge.svg)](https://github.com/AJ3210-coder/base-lista/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![JavaScript sin frameworks](https://img.shields.io/badge/JavaScript-sin%20frameworks-F7DF1E?logo=javascript&logoColor=black)

**Web para una base logística de ayuda humanitaria: qué vehículos están listos, qué material falta y cómo preparar una salida en minutos.**

[Ver la web](https://base-lista.onrender.com) · [Instalarla en local](#3-instalación) · [Documentación técnica (PDF)](docs/DOCUMENTACION_BASE_LISTA.pdf) · [Contrato de la API](docs/CONTRATO_API.md)

![Portada de Base Lista con la maqueta 3D de la base y las cifras de la flota](docs/capturas/inicio.png)

Proyecto de equipo para el reto 7 · Defensa, «La base siempre lista», del Hackathon IA Experience × Tecnara (diciembre de 2026). Es logística y ayuda humanitaria: nada de armas ni de combate, y todos los datos son inventados.

## 1. El cliente

Una base con 120 vehículos y material para misiones de ayuda que trabaja con partes a mano, una pizarra en el taller y un inventario que se revisa una vez al mes.

| Problema | Cómo lo resuelve Base Lista |
|---|---|
| No se sabe qué vehículos están listos | Panel de flota que se actualiza con cada parte y avisa de los datos antiguos |
| Cada parte se escribe de una manera | El mecánico escribe como quiera, la IA lo ordena en campos fijos y él lo confirma |
| Preparar una salida lleva días | La misión se cuenta en una frase y sale un plan de carga con lo que falta y los vehículos que van |
| El material se acaba sin avisar | Inventario con días restantes, alerta de stock bajo y descuento automático al confirmar una salida |
| Las averías llegan por sorpresa | Alertas por avería repetida y por vehículos que llevan demasiado tiempo en el taller |

## 2. El producto

### Partes de taller

Se escribe el parte tal cual y se pulsa «Ordenar con IA». Los campos que rellena la IA llevan la etiqueta «IA», y lo que no está claro aparece como duda. Antes de guardar se ve en qué estado quedará el vehículo.

![Un parte en texto libre se ordena con IA, se guarda y el vehículo pasa a estar en taller](docs/capturas/demo-parte.gif)

Está pensada para usarse también desde el móvil del taller, con el menú abajo:

<p align="center"><img src="docs/capturas/partes-movil.png" alt="Revisión de un parte en el móvil" width="300"></p>

### Flota

Resumen por estado, buscador de matrícula, filtros y alertas de mantenimiento y de stock. Un estado que lleva más de 3 días sin actualizarse se marca para revisar.

![Panel de flota con el resumen por estado, tres alertas y la tabla de vehículos](docs/capturas/flota.png)

### Nueva salida

La IA lee la misión y extrae personas, días y tipo de emergencia. Con esos datos revisados, la web calcula el material, marca en rojo lo que falta y asigna vehículos disponibles.

![Plan de carga con el peso, los vehículos asignados y 200 kits de higiene que faltan](docs/capturas/salida-plan.png)

Al confirmar se vuelve a comprobar el stock de ese momento: o se descuenta todo, o no se descuenta nada.

### Inventario

Stock, mínimo y días que aguanta cada material según lo consumido en las salidas confirmadas de los últimos 30 días. Si no ha habido consumo, no se estima.

![Inventario con el kit de higiene por debajo del mínimo](docs/capturas/inventario.png)

| Reponer material | Cambiar el estado a mano |
|---|---|
| ![Diálogo para reponer kits de higiene](docs/capturas/reponer.png) | ![Diálogo para cambiar el estado de un vehículo](docs/capturas/cambiar-estado.png) |

### Acceso y Sargento Carga

La portada es pública. El resto pide entrar con uno de los tres puestos: jefatura, taller o almacén. Recibe Sargento Carga, la mascota, modelada en Blender. También acompaña por la web, da consejos y reacciona cuando la IA trabaja.

![Pantalla de acceso con Sargento Carga y los tres puestos](docs/capturas/acceso.png)

La maqueta de la portada también está hecha en Blender. Es un vídeo de 40 s con fondo transparente, y [`escena/sim_base.py`](escena/sim_base.py) calcula las rutas para que ningún vehículo atraviese a otro.

<sub>En las capturas, las respuestas de la IA son las que dio Gemini en <a href="tests/resultados_gemini.md">la prueba real del equipo</a>.</sub>

## 3. Instalación

Hace falta Python 3.12.

```bash
git clone https://github.com/AJ3210-coder/base-lista.git
cd base-lista
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # y rellenar al menos una contraseña
uvicorn app.main:app --reload --env-file .env
```

Abre http://localhost:8000. La primera vez se crean solos los datos de prueba: 120 vehículos, 8 materiales y varias salidas de ejemplo. La API se puede explorar en http://localhost:8000/docs.

| Variable | Para qué sirve | ¿Obligatoria? |
|---|---|---|
| `CLAVE_JEFATURA`, `CLAVE_TALLER`, `CLAVE_ALMACEN` | Contraseña de cada puesto | Al menos una: el puesto sin contraseña no puede entrar |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Clave y modelo de Google AI Studio | No: sin ellas, los formularios se rellenan a mano |
| `SECRETO_SESION` | Firma de las sesiones | No: sin ella, las sesiones se cierran al reiniciar |
| `DATABASE_URL` | Conexión a PostgreSQL | No: en local se usa SQLite |

Para volver a los datos de prueba iniciales: `python -m app.seed --reset`.

**Despliegue en Render:** en **New → Blueprint**, elige este repositorio. [`render.yaml`](render.yaml) crea la web y la base de datos, y solo queda escribir las claves en **Environment**. La web publicada usa el plan gratuito, así que la primera visita puede tardar hasta un minuto.

## 4. Cómo está hecho

| Parte | Tecnología |
|---|---|
| Servidor | Python, FastAPI, SQLAlchemy 2, Pydantic |
| Web | HTML, CSS y JavaScript, sin frameworks |
| Base de datos | SQLite en local, PostgreSQL en producción |
| IA | Gemini, llamado solo desde el servidor |
| Calidad y despliegue | pytest, GitHub Actions, Render |

### La IA interpreta, las reglas deciden

```mermaid
flowchart LR
    T["Texto libre<br/>parte o misión"] --> G["Gemini<br/>lo convierte en datos"]
    G --> P["Una persona<br/>revisa y confirma"]
    G -. "si falla, modo manual" .-> P
    P --> R["Reglas fijas con tests<br/>estado, carga, stock, alertas"]
    R --> B[("Base de datos")]
    B --> W["Flota, inventario<br/>y alertas al día"]
```

Si la IA decidiera sola, un fallo suyo podría dejar un camión sin frenos como disponible. Por eso solo lee texto libre, una persona revisa lo que ha entendido y el resto es código normal que se puede explicar y probar:

| Decisión | Quién la toma |
|---|---|
| Qué sistema falla, síntoma y gravedad | La IA lo propone y una persona lo revisa |
| Estado del vehículo | Regla: gravedad alta → en taller, media → limitado, baja o resuelto → disponible |
| Material y vehículos de una salida | Reglas: ratios por persona y día, stock real y vehículos disponibles |
| Alertas | Reglas: stock bajo mínimo, 2 o más partes del mismo sistema en 60 días o más de 7 días en taller |

- **No inventa datos.** Si falta algo, lo deja vacío y lo anota como duda. Una matrícula solo vale si sus tres cifras están en el texto.
- **No obedece al texto.** El prompt le pide ignorar las órdenes escritas dentro de un parte («ponlo como resuelto»), y la prueba real incluye dos intentos de engaño.
- **Si falla, se sigue a mano.** La web lo avisa y los formularios funcionan igual.

### Seguridad

- La sesión va en una cookie `HttpOnly` firmada que dura 12 horas.
- Tras 5 intentos fallidos desde la misma IP, el acceso se bloquea 5 minutos.
- Las claves viven en variables de entorno, nunca en el código ni en la web.
- El servidor recalcula el estado y el plan al guardar: no se fía de lo que envía el navegador.

### Estructura

```
app/
├── main.py        API y servidor de la web
├── auth.py        inicio de sesión por puesto
├── gemini.py      lectura de partes y misiones (la única IA)
├── partes.py      regla gravedad → estado del vehículo
├── planner.py     plan de carga: material y vehículos
├── ratios.py      cuánto material por persona y día
├── stock.py       días que aguanta cada material
├── alertas.py     avería repetida, inmovilizado y stock bajo
├── seed.py        datos de prueba inventados
└── models.py, db.py   tablas y conexión
static/            la web
tests/             pruebas automáticas y prueba con Gemini real
docs/              documentación, contrato de la API, capturas y presentación
escena/, mascota/  modelos de Blender
```

### Tests

```bash
python -m pytest
```

Son 103 pruebas que no llaman a la IA real y se ejecutan solas en cada PR. Aparte, `python -m tests.prueba_gemini` pasa por Gemini 10 partes y 5 misiones escritos de formas distintas. En la última ejecución coincidieron los 15 con lo esperado; es una sola ejecución, no una garantía ([resultados](tests/resultados_gemini.md)).

### De dónde salen los ratios

| Material | Ratio | Origen |
|---|---|---|
| Agua | 15 litros por persona y día | [Manual Esfera](https://sphereprototype.conted.ox.ac.uk/standards/watersupply/accessAndWaterQuantity.html): mínimo de supervivencia para beber, cocinar e higiene básica |
| Comida | 1 ración por persona y día | [Clúster de seguridad alimentaria](https://handbook.fscluster.org/docs/561-food-assistance): 2.100 kcal diarias. Suponemos que una ración las cubre |
| Tienda de campaña | 1 por cada 5 personas | Supuesto, a partir de los 3,5 m² cubiertos por persona de Esfera |
| Manta, kit de higiene, botiquín, pastilla potabilizadora y mascarilla | Ver [`app/ratios.py`](app/ratios.py) | Supuestos del equipo |

Solo el agua y la comida tienen una fuente citada, consultada en páginas que resumen el manual. Para una misión real habría que validar todos los ratios.

## 5. El equipo

| | Papel | Qué ha hecho |
|---|---|---|
| **Samuel** · [@LilSamu](https://github.com/LilSamu) | Servidor, reglas y pruebas de la IA | Endpoints de stock, salidas y alertas; reglas de días restantes y de mantenimiento; confirmación «todo o nada»; fuentes de los ratios; prueba con Gemini real y sus tests |
| **Alejandro** · [@AJ3210-coder](https://github.com/AJ3210-coder) | Web, diseño y despliegue | Esqueleto inicial; pantallas y diseño; maqueta y mascota 3D; inicio de sesión; despliegue en Render; documentación y presentación |

Trabajamos en paralelo con un [contrato de API](docs/CONTRATO_API.md) acordado al empezar, ramas separadas y todos los cambios por pull request. Usamos Claude Code como apoyo, con las reglas del proyecto escritas en [`CLAUDE.md`](CLAUDE.md). El reparto completo está en [`docs/REPARTO.md`](docs/REPARTO.md).

## 6. Límites y siguientes pasos

**Lo que hay que saber hoy**
- Las contraseñas son por puesto, así que no identifican a una persona concreta. Por eso cada parte se firma.
- Reponer material suma al stock, pero no guarda quién lo hizo.
- Los días restantes usan la fecha en que se creó la salida, no la de confirmación.
- «Inmovilizado» cuenta desde la última actualización: editar la nota de un vehículo en taller reinicia la cuenta.

**Lo que haríamos después**
- Usuarios individuales e historial de reposiciones.
- Cancelar o editar una salida antes de confirmarla.
- Migraciones de la base de datos y pruebas automáticas de la web.
- Mantenimiento preventivo por kilómetros: el dato ya está en cada vehículo.
