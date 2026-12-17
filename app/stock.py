"""Reglas de stock (problema 3): cuántos días aguanta cada material.

Aquí NO interviene la IA: es aritmética sobre lo que ya se ha consumido de verdad.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from .models import Salida, ahora

DIAS_VENTANA = 30


def dias_restantes(stock: int, consumo: int) -> int | None:
    """Días que aguanta el stock al ritmo de los últimos 30 días; None si no hubo consumo."""
    if consumo <= 0:
        return None  # sin consumo no se puede estimar, y no se inventa
    return stock * DIAS_VENTANA // consumo


def consumo_ultimos_30_dias(db: Session) -> dict[str, int]:
    """{codigo_material: cantidad cargada en salidas CONFIRMADAS de los últimos 30 días}."""
    # shortcut: se usa la fecha de creación de la salida como fecha de confirmación; guardar
    # la fecha exacta pide una columna nueva y migrar la base de datos de Render.
    desde = ahora() - timedelta(days=DIAS_VENTANA)
    consumo: dict[str, int] = {}
    for salida in db.query(Salida).filter(Salida.confirmada.is_(True), Salida.creada_en >= desde):
        for linea in salida.plan["lineas"]:
            consumo[linea["codigo"]] = consumo.get(linea["codigo"], 0) + linea["a_cargar"]
    return consumo
