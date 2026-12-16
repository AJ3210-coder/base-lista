# Contrato de la API (lo que une el trabajo de Alejandro y Samuel)

Samuel construye estos endpoints y Alejandro los usa desde `static/app.js`.
**La forma de las respuestas no se cambia sin avisar al otro.**
Todos los errores devuelven `{"detail": "mensaje legible"}` con su código HTTP.

## Inicio de sesión (todas las pantallas menos Inicio)

Un usuario por puesto: `jefatura`, `taller` y `almacen`. Las contraseñas están en las variables
de entorno `CLAVE_JEFATURA`, `CLAVE_TALLER` y `CLAVE_ALMACEN` (nunca en el código).
La sesión va en una cookie `HttpOnly` firmada que dura 12 horas; la web no tiene que enviar nada a mano.

- **Sin sesión, toda la API responde `401`** salvo `GET /api/resumen` (cifras de la portada) y estas tres:
- `POST /api/login` — entrada `{"usuario": "taller", "clave": "..."}` → `200 {"usuario": "taller"}` y pone la cookie.
  Usuario o contraseña mal → `401`. Tras 5 fallos desde la misma IP → `429` durante 5 minutos.
- `POST /api/logout` → `200 {"ok": true}` y borra la cookie.
- `GET /api/sesion` → `200 {"usuario": "taller"}` o `401` si no hay sesión.

## Ya existen (P1, P4, P5)

| Método | Ruta | Para qué |
|---|---|---|
| GET | `/api/resumen` | Contadores de la flota |
| GET | `/api/vehiculos?estado=&tipo=` | Lista de vehículos |
| PATCH | `/api/vehiculos/{id}/estado` | Cambiar estado a mano |
| GET | `/api/materiales` | Inventario |
| POST | `/api/salidas/interpretar` | IA: texto de la misión → datos |
| POST | `/api/salidas/plan` | Calcular plan de carga |
| POST | `/api/salidas` | Guardar salida |
| GET | `/api/salidas` | Historial de salidas |
| GET | `/api/partes/opciones` | Sistemas y gravedades |
| POST | `/api/partes/interpretar` | IA: texto del parte → parte ordenado |
| POST | `/api/partes` | Guardar parte (actualiza el vehículo) |
| GET | `/api/partes?matricula=&sistema=` | Historial de partes |

## Nuevos para P3 (material que se acaba)

### `GET /api/materiales` — se añade un campo
```json
[{
  "id": 1, "codigo": "agua_l", "nombre": "Agua embotellada", "unidad": "litros",
  "stock": 30000, "stock_minimo": 10000, "peso_unitario_kg": 1.0,
  "bajo_minimo": false,
  "dias_restantes": 12
}]
```
`dias_restantes`: estimación según lo consumido en salidas confirmadas de los últimos 30 días.
`null` si no ha habido consumo (no se puede estimar: no se inventa).

### `POST /api/materiales/{id}/entrada` — reponer material
Entrada: `{"cantidad": 500, "autor": "Almacén"}` (cantidad entera > 0)
Respuesta 200: el material actualizado (misma forma que en la lista).
Errores: 404 material no existe · 422 cantidad no válida.

### `POST /api/salidas/{id}/confirmar` — la salida se carga y descuenta stock
Entrada: ninguna.
Respuesta 200:
```json
{
  "salida": {"id": 3, "confirmada": true},
  "materiales_bajo_minimo": ["Manta", "Kit de higiene"]
}
```
Descuenta lo que el plan dice «a cargar», volviendo a comprobar el stock actual.
Errores: 404 salida no existe · 409 ya confirmada · 409 el stock actual ya no alcanza
(el `detail` dice qué material).

### `GET /api/salidas` — se añade un campo
Cada salida lleva `"confirmada": true | false`.

## Nuevo para P2 (adelantarse a las averías) — sin IA, solo reglas

### `GET /api/alertas`
```json
{
  "stock": [
    {"codigo": "manta", "nombre": "Manta", "stock": 250, "stock_minimo": 300, "dias_restantes": 4}
  ],
  "mantenimiento": [
    {
      "vehiculo_id": 12, "matricula": "BL-012",
      "regla": "averia_repetida",
      "mensaje": "3 partes de frenos en los últimos 60 días",
      "sistema": "frenos"
    },
    {
      "vehiculo_id": 40, "matricula": "BL-040",
      "regla": "inmovilizado",
      "mensaje": "En taller desde hace 9 días",
      "sistema": null
    }
  ]
}
```
Reglas (en `app/alertas.py`, con tests):
- `stock`: material bajo mínimo o con `dias_restantes` de 7 o menos.
- `averia_repetida`: 2 o más partes del mismo sistema en el mismo vehículo en 60 días.
- `inmovilizado`: vehículo en taller desde hace más de 7 días.
