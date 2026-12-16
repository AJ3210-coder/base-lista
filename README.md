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

_[Añadir capturas: panel de flota, asistente de salida, plan con faltas.]_

1. **Flota:** resumen por estado, filtros y cambio de estado de cada vehículo. Los estados con más de 3 días sin actualizar se marcan como «revisar».
2. **Partes:** se escribe el parte → «Ordenar con IA» → se revisan los campos y el estado en que quedará el vehículo → «Guardar parte». El vehículo cambia de estado al momento. Debajo, el historial de partes filtrable por matrícula y sistema; los ordenados por la IA llevan la etiqueta «IA».
3. **Nueva salida:** se describe la misión → la IA la interpreta → se revisan los datos → se calcula el plan → se guarda.
4. **Salidas:** historial de salidas preparadas.

## 3. Instalación

Requisitos: Python 3.12.

```bash
git clone <url-del-repo> && cd base-lista
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # rellenar GEMINI_API_KEY y GEMINI_MODEL
uvicorn app.main:app --reload
```

Abrir http://localhost:8000. La primera vez se cargan solos los datos de prueba (inventados).
Sin clave de Gemini la app funciona igual, pero el paso «Interpretar con IA» pasa a modo manual.

**Claves necesarias** (nunca en el repositorio):
- `GEMINI_API_KEY`: clave de Gemini del equipo.
- `GEMINI_MODEL`: nombre del modelo en Google AI Studio.
- `DATABASE_URL`: solo en producción (Render la pone sola).

**Tests:** `python -m pytest`

**Despliegue:** Render → New → Blueprint → este repositorio (usa `render.yaml`). Después, escribir
`GEMINI_API_KEY` y `GEMINI_MODEL` en el panel de Render.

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
