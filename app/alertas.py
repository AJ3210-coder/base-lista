"""Alertas de la base (problemas 2 y 3): material que se acaba y vehículos que dan problemas.

Aquí NO interviene la IA: son reglas fijas, fáciles de explicar y con tests.
"""
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import Material, Parte, Vehiculo, ahora, como_utc
from .stock import consumo_ultimos_30_dias, dias_restantes

DIAS_AVERIA_REPETIDA = 60
PARTES_PARA_AVISAR = 2
DIAS_INMOVILIZADO = 7


def alertas_stock(db: Session) -> list[dict]:
    """Materiales por debajo de su mínimo, con los días que aguantan (None si no se puede saber)."""
    consumo = consumo_ultimos_30_dias(db)
    bajos = db.query(Material).filter(Material.stock < Material.stock_minimo).order_by(Material.nombre)
    return [{
        "codigo": m.codigo, "nombre": m.nombre, "stock": m.stock, "stock_minimo": m.stock_minimo,
        "dias_restantes": dias_restantes(m.stock, consumo.get(m.codigo, 0)),
    } for m in bajos]


def alertas_mantenimiento(db: Session) -> list[dict]:
    """Dos reglas: avería repetida e inmovilizado."""
    return _averias_repetidas(db) + _inmovilizados(db)


def _averias_repetidas(db: Session) -> list[dict]:
    """2 o más partes del MISMO sistema en el mismo vehículo en los últimos 60 días.

    Cuentan también los partes ya resueltos: dos fallos de frenos arreglados siguen siendo un
    patrón. «otro» no cuenta: no es un sistema, y dos partes «otro» pueden no tener que ver.
    """
    desde = ahora() - timedelta(days=DIAS_AVERIA_REPETIDA)
    grupos = (db.query(Vehiculo.id, Vehiculo.matricula, Parte.sistema, func.count(Parte.id))
              .join(Parte, Parte.vehiculo_id == Vehiculo.id)
              .filter(Parte.creado_en >= desde, Parte.sistema != "otro")
              .group_by(Vehiculo.id, Vehiculo.matricula, Parte.sistema)
              .having(func.count(Parte.id) >= PARTES_PARA_AVISAR)
              .order_by(Vehiculo.matricula, Parte.sistema))
    return [{
        "vehiculo_id": vehiculo_id, "matricula": matricula, "regla": "averia_repetida",
        "mensaje": f"{n} partes de {sistema} en los últimos {DIAS_AVERIA_REPETIDA} días",
        "sistema": sistema,
    } for vehiculo_id, matricula, sistema, n in grupos]


def _inmovilizados(db: Session) -> list[dict]:
    """Vehículos en taller desde hace más de 7 días (8 o más días completos).

    Se cuentan días completos para que el mensaje («desde hace 8 días») siempre coincida con la regla.
    """
    # shortcut: «desde cuándo» es la última actualización del vehículo; si alguien edita su nota
    # estando en taller, la cuenta se reinicia. Guardar la fecha de entrada pide una columna nueva.
    limite = ahora() - timedelta(days=DIAS_INMOVILIZADO + 1)
    en_taller = (db.query(Vehiculo)
                 .filter(Vehiculo.estado == "taller", Vehiculo.actualizado_en < limite)
                 .order_by(Vehiculo.matricula))
    return [{
        "vehiculo_id": v.id, "matricula": v.matricula, "regla": "inmovilizado",
        "mensaje": f"En taller desde hace {(ahora() - como_utc(v.actualizado_en)).days} días",
        "sistema": None,
    } for v in en_taller]
