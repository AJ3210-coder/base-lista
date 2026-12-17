# Base Lista

> Reto 7 · Defensa — «La base siempre lista». Hackathon IA Experience × Tecnara.

**Base Lista** permite saber en segundos con qué vehículos cuenta una base logística de ayuda
humanitaria y preparar una salida en minutos.

- **Partes inteligentes:** el mecánico escribe el parte como le salga; la IA lo convierte en un parte
  ordenado y comparable, y ese parte actualiza solo el estado del vehículo.
- **Panel de flota:** muestra en todo momento cuántos vehículos pueden salir.
- **Asistente de salida:** se describe la misión con una frase y la aplicación calcula qué cargar,
  qué falta y qué vehículos pueden ir.

## 1. El cliente

Una base logística con 120 vehículos y material para misiones de ayuda. Hoy trabaja con partes a
mano, una pizarra en el taller y un inventario que se revisa una vez al mes.

| Problema | Objetivo mínimo | Cómo lo resolvemos | Estado |
|---|---|---|---|
| P1 · No se sabe qué vehículos están listos | Saber con qué vehículos se puede contar ahora | Panel de flota que se actualiza solo con cada parte, con aviso de datos antiguos | ✅ |
| P4 · Preparar una salida lleva días | Prepararla en mucho menos tiempo y sin olvidos | Asistente: misión en texto → plan de carga con lo que falta | ✅ |
| P3 · Falta material justo cuando hace falta | Enterarse con tiempo para reponer | _Pendiente_ | ⏳ |
| P5 · Cada parte se escribe de una manera | Partes comparables | Parte en texto libre → la IA lo ordena (vehículo, sistema, síntoma, acción, gravedad) → el mecánico confirma | ✅ |
| P2 · Las averías llegan por sorpresa | Adelantarse a las averías | _Pendiente_ | ⏳ |

**Dónde entra la IA:** en leer texto libre.
- Ordena los partes del taller: vehículo, sistema, síntoma, acción realizada, gravedad y si está resuelto.
- Convierte la descripción de una misión en datos (personas, días, tipo de emergencia).
- En ambos casos señala lo que no está claro y el usuario revisa y confirma antes de guardar.

**Dónde NO entra, a propósito:**
- **No decide si un vehículo puede salir.** El estado sale de una regla fija a partir de la gravedad
  (alta → en taller, media → limitado, baja o resuelto → disponible) y el mecánico lo ve antes de guardar.
  Si la IA se equivocara, un camión sin frenos podría figurar como disponible.
- Tampoco calcula el material (tabla de ratios y aritmética) ni asigna vehículos (reglas).
  Así el resultado es comprobable y la IA no puede inventarse stock ni vehículos.

**Qué gana el cliente:** _[completar con la medición: tiempo para preparar una salida antes/después]_.

## 2. El producto

**Web publicada:** https://base-lista.onrender.com (plan gratuito: la primera visita puede tardar unos 30–60 s en arrancar).

![Pantalla de inicio](docs/capturas/inicio.png)

1. **Inicio:** qué es Base Lista, para quién es (jefatura, taller y almacén), cómo funciona en tres pasos y cifras de la flota en vivo. Al bajar, un palé en 3D gira, las tarjetas «antes / con Base Lista» se dan la vuelta y, al final, un camión 3D se carga y sale a la carretera (todo con CSS, sin librerías).
2. **Flota:** resumen por estado (pulsar una tarjeta filtra la tabla), buscador de matrícula, filtros por estado y tipo, y cambio de estado de cada vehículo. Los estados con más de 3 días sin actualizar se marcan como «revisar». Arriba, una barra con el reparto de la flota y el bloque de **alertas** de mantenimiento y de stock: al pulsar una alerta se ve ese vehículo o el inventario. Su contador también aparece en la cabecera.

   ![Panel de flota](docs/capturas/flota.png)

3. **Partes:** se escribe el parte → «Ordenar con IA» → los campos que ha rellenado la IA llevan la etiqueta «IA» → se revisan y se ve en qué estado quedará el vehículo → «Guardar parte». El vehículo cambia de estado al momento. Debajo, el historial filtrable por matrícula y sistema. Pensada para usarse desde el móvil del taller.

   <img src="docs/capturas/partes-movil.png" alt="Parte ordenado por la IA en el móvil" width="300">

4. **Nueva salida:** se describe la misión → la IA la interpreta → se revisan los datos → se calcula el plan (cifras clave, un camión 3D que se llena según la carga, material necesario, lo que falta y vehículos asignados). Una barra de pasos arriba marca en qué punto está la salida → «Guardar salida» → «Confirmar salida», que descuenta el material del almacén y avisa de lo que queda bajo mínimo (de momento con datos fijos: el descuento real llega con la issue #8).

   ![Plan de carga](docs/capturas/salida-plan.png)

5. **Salidas:** historial de salidas preparadas, con botón para confirmar las que aún no se han cargado.
6. **Inventario:** stock de cada material, mínimo, días restantes estimados y botón «Reponer» (sumar al stock llega con la issue #8). Las filas bajo mínimo se resaltan.

   ![Inventario](docs/capturas/inventario.png)

Diseño: identidad de logística militar (oliva, arena y balizamiento, sin armas ni combate), contraste WCAG AA comprobado, transiciones entre secciones y animaciones al hacer scroll solo si el sistema no pide reducir el movimiento, navegación abajo en el móvil y sin librerías externas. Al guardar aparece una escena 3D corta: con un parte, el camión entra marcha atrás al taller y se cierra la persiana; con una carga, las cajas suben al camión y sale. Si el servidor gratuito está arrancando o la IA no responde, la web lo explica y deja seguir a mano.

En la portada se ve una maqueta 3D de la base hecha en Blender (`escena/base_bl01.blend`): un camión se carga y entra en el almacén, otro repone los palés, una grúa trae un vehículo averiado al taller y un helicóptero de transporte sobrevuela la base. Es un vídeo WebM de 40 s con fondo transparente (1,3 MB) que solo se reproduce mientras está a la vista; en Safari y con «reducir movimiento» se muestra una imagen fija. Las trayectorias las calcula `escena/sim_base.py`, que comprueba fotograma a fotograma que ningún vehículo atraviesa a otro.

## 3. Instalación

Requisitos: Python 3.12.

```bash
git clone <url-del-repo> && cd base-lista
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # rellenar GEMINI_API_KEY y GEMINI_MODEL
uvicorn app.main:app --reload --env-file .env   # --env-file: así lee las claves del .env
```

Abrir http://localhost:8000. La primera vez se cargan solos los datos de prueba (inventados).
**Inicio** se ve sin contraseña; para Flota, Partes, Nueva salida, Salidas e Inventario hay que entrar con un
usuario por puesto (`jefatura`, `taller` o `almacen`) y su contraseña, que se pone en el `.env`.
Sin clave de Gemini la app funciona igual, pero el paso «Interpretar con IA» pasa a modo manual.

**Claves necesarias** (nunca en el repositorio):
- `GEMINI_API_KEY`: clave de Gemini del equipo.
- `GEMINI_MODEL`: nombre del modelo en Google AI Studio.
- `CLAVE_JEFATURA`, `CLAVE_TALLER`, `CLAVE_ALMACEN`: contraseña de cada usuario. Si falta una, ese usuario no puede entrar.
- `SECRETO_SESION` (opcional): firma de las sesiones. Render la genera sola.
- `DATABASE_URL`: solo en producción (Render la pone sola).

**Tests:** `python -m pytest`

**Despliegue en Render** (servicio web + PostgreSQL gratis, descritos en `render.yaml`):
1. Render → **New → Blueprint** → elegir este repositorio, rama `main`.
2. Render crea la web `base-lista` y la base de datos `base-lista-db`; `DATABASE_URL` se rellena sola.
3. En el servicio `base-lista` → **Environment**: escribir `GEMINI_API_KEY`, `GEMINI_MODEL`, `CLAVE_JEFATURA`, `CLAVE_TALLER` y `CLAVE_ALMACEN` (nunca en el código).
4. Con **Auto-Deploy** activado, cada PR que se une a `main` se publica solo.

## 4. Cómo está hecho

```
static/ (HTML+CSS+JS) ──fetch──► FastAPI (app/main.py)
                                   ├── planner.py   cálculo del plan (sin IA, con tests)
                                   ├── gemini.py    interpretación de partes y misiones (IA)
                                   ├── partes.py    regla gravedad → estado del vehículo (sin IA)
                                   ├── ratios.py    tabla de ratios por persona y día
                                   └── models.py    SQLite local / PostgreSQL en Render
```

- **Modelo de IA:** Gemini, llamado solo desde el servidor. Respuesta en JSON validada con Pydantic.
- **Si la IA falla** (sin clave, sin conexión o respuesta rara): la API responde 503 con `modo_manual` y la web lo dice y deja rellenar a mano.
- **Datos:** inventados (`app/seed.py`). Ratios de `app/ratios.py`: _[citar fuente o indicar que son supuestos]_.

## 5. El equipo

| Persona | Rol | Qué ha hecho |
|---|---|---|
| Samuel | Backend, IA (Gemini), reglas y tests | _[completar]_ |
| Alejandro | Frontend, diseño y despliegue | _[completar]_ |

Reparto detallado en [`docs/REPARTO.md`](docs/REPARTO.md).

Decisiones importantes: _[completar]_

## 6. Lo aprendido

_[Qué no hace todavía, qué haríamos distinto y qué nos llevamos.]_
