# CLAUDE.md — Reglas del proyecto Base Lista

## Qué es
Web para una base logística de ayuda humanitaria (reto 7 · Defensa, Hackathon Tecnara).
Resuelve: P5 «partes comparables» (partes inteligentes), P1 «qué vehículos están listos»
(el parte actualiza el estado) y P4 «preparar una salida en minutos».
Siguientes, por orden: P3 (material que se acaba), P2 (averías).

## Tecnología
- Backend: Python 3.12 + FastAPI + SQLAlchemy 2. Código en `app/`.
- Frontend: HTML, CSS y JavaScript sin frameworks. Código en `static/`.
- BD: SQLite en local, PostgreSQL en Render (variable `DATABASE_URL`).
- IA: Gemini (librería `google-genai`), solo desde el servidor (`app/gemini.py`).
- Tests: pytest en `tests/`. Se ejecutan en cada PR con GitHub Actions.

## Reglas para la IA (Claude Code) y para nosotros
1. **Nada de armas ni combate.** Es logística y ayuda humanitaria.
2. **Datos inventados.** Nada de personas, matrículas ni lugares reales. Las matrículas son `BL-000`.
3. **Ninguna clave en el código.** Solo en `.env` (local) o en el panel de Render. Nunca en `static/`.
4. **La IA solo interpreta texto.** Los cálculos de material, los estados y las decisiones
   son reglas y código normal, con tests. La IA nunca se inventa stock ni vehículos.
   En concreto, el estado de un vehículo lo decide `estado_desde_parte()` en `app/partes.py`,
   nunca la IA, y el servidor lo recalcula siempre al guardar.
5. **Si la IA falla, la app avisa y sigue funcionando** (modo manual). Nunca se rompe.
6. **Todo cambio lleva test.** Si tocas `planner.py` o un endpoint, añade o actualiza su test.
7. **Todo entra por PR** desde una rama `issue-N-descripcion`, con su issue y revisado por
   otra persona. Nadie sube directamente a `main`.
8. Código, nombres y comentarios **en español** y fáciles de explicar. Sin dependencias nuevas
   sin hablarlo con el equipo.
9. Escapar siempre el texto que viene del usuario antes de meterlo en HTML (función `esc` en `app.js`).
10. Al terminar un cambio: ejecutar `python -m pytest` y actualizar el README si cambia algo visible.

## Reparto (para trabajar en paralelo sin conflictos)
- **Alejandro:** solo `static/`, `render.yaml` y las secciones 2 y 3 del README.
- **Samuel:** solo `app/`, `tests/`, `requirements.txt` y la sección 4 del README.
- La API que une las dos partes está en `docs/CONTRATO_API.md`. No se cambia sin avisar al otro.
- Si una tarea obliga a tocar la parte del otro, se dice en la issue antes de empezar.

## Comandos
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload       # http://localhost:8000
python -m pytest                    # tests
python -m app.seed --reset          # reiniciar datos de prueba
```
