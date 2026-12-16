# Reparto del trabajo: Alejandro y Samuel

## La idea: cada uno es dueño de sus carpetas

Para trabajar a la vez sin pisarse, cada persona toca **solo sus archivos**. Lo que une las dos
partes es la API, descrita en [`CONTRATO_API.md`](CONTRATO_API.md): Samuel la construye y
Alejandro la usa. Si los dos respetan el contrato, al mergear no hay conflictos.

| | **Alejandro** (web) | **Samuel** (servidor) |
|---|---|---|
| Carpetas | `static/` (HTML, CSS, JS), `render.yaml` | `app/`, `tests/`, `requirements.txt` |
| README | Secciones 2 (producto, capturas) y 3 (instalación y despliegue) | Sección 4 (cómo está hecho) |
| Responsable de | Lo que se ve, el diseño, el despliegue en Render | Datos, reglas, Gemini, tests |
| Revisa los PR de | Samuel | Alejandro |

Las secciones 1, 5 y 6 del README y la presentación se hacen **juntos** al final.

## Cómo trabajar con Git (cada uno en su rama)

```bash
git checkout main && git pull                  # partir siempre de main actualizado
git checkout -b issue-5-inventario             # una rama por issue
# ... trabajar, probar, python -m pytest ...
git add . && git commit -m "Inventario: tabla y botón reponer (#5)"
git push -u origin issue-5-inventario          # y abrir el PR en GitHub
```

- PR pequeños y frecuentes (uno por issue). Cuanto más pequeños, menos conflictos.
- Al empezar el día y antes de abrir un PR: `git pull origin main` en vuestra rama.
- El otro revisa y aprueba; quien abrió el PR hace el merge.
- En el PR, rellenad «Qué hizo la IA» y «Qué revisamos y corregimos».

## Para no bloquearse

Alejandro necesita endpoints que aún no existen. Por eso **la primera tarea de Samuel (issue 2)
es crear los endpoints nuevos devolviendo datos fijos de ejemplo**, con la forma exacta del
contrato. Tarda menos de una hora. A partir de ahí Alejandro construye las pantallas mientras
Samuel rellena la lógica real, sin que cambie la forma de las respuestas.

## Plan por días

### Miércoles 16/12 (hasta las 14:00)

| # | Alejandro | # | Samuel |
|---|---|---|---|
| 1 | Revisar y mergear el PR del esqueleto | 1 | Abrir el PR del esqueleto (`issue-1-esqueleto`) |
| 3 | Desplegar en Render (PostgreSQL + claves en el panel) | 2 | Endpoints nuevos con datos fijos (contrato) |
| 5 | Pantalla **Inventario** (P3) | 4 | Probar Gemini real con 10 partes y 5 misiones; ajustar prompts |
| 6 | Botón **Confirmar salida** + aviso de stock bajo (P3) | 7 | Lógica real de stock: confirmar salida, reponer, días restantes (P3) |

### Jueves 17/12 (entrega a las 14:00)

| # | Alejandro | # | Samuel |
|---|---|---|---|
| 8 | Alertas de mantenimiento en Flota (P2) | 9 | Reglas de alertas de mantenimiento (P2) |
| 10 | Diseño para móvil (el taller usa el móvil) y mensajes de error | 11 | Fuente de los ratios y README sección 4 |
| 12 | README secciones 2 y 3 con capturas | 13 | Revisar que los tests pasan y la app arranca desde cero |
| 14 | **Juntos:** medir tiempos, README 1-5-6, `git tag congelado` antes de las 14:00 | | |

> Si el jueves a las 12:00 algo no está terminado, se quita y se cierra lo que funciona.
> Dos problemas bien resueltos valen más que cinco a medias.

## Martes 22/12: presentación (los dos)

- Alejandro: demo en directo (es quien mejor conoce las pantallas).
- Samuel: explicar dónde entra la IA, dónde no y por qué.
- Ensayo con cronómetro el lunes 21 y vídeo de la demo como plan B.
