"""Reglas para adelantarse: material que se acaba (P3) y averías (P2).

Solo reglas fijas y fáciles de explicar, sin IA. Son funciones puras (reciben
listas y la fecha de hoy) para poder probarlas sin base de datos.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone

DIAS_CONSUMO = 30           # el consumo se mide en las salidas confirmadas de estos días
DIAS_AVISO_STOCK = 7        # avisar si el material no llega a una semana
DIAS_AVERIA_REPETIDA = 60
PARTES_AVERIA_REPETIDA = 2
DIAS_INMOVILIZADO = 7


def _utc(fecha: datetime) -> datetime:
    # SQLite devuelve fechas sin zona horaria; las tratamos como UTC.
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


# ---------- P3: material que se acaba ----------

def dias_restantes(stock: int, consumo_30_dias: int) -> int | None:
    """Días que dura el stock al ritmo de consumo del último mes. None si no hay consumo."""
    if consumo_30_dias <= 0:
        return None  # sin consumo no se puede estimar: no se inventa
    return int(stock // (consumo_30_dias / DIAS_CONSUMO))


def hay_que_avisar_stock(stock: int, stock_minimo: int, dias: int | None) -> bool:
    return stock < stock_minimo or (dias is not None and dias <= DIAS_AVISO_STOCK)


# ---------- P2: averías ----------

def averias_repetidas(partes: list[dict], hoy: datetime) -> list[dict]:
    """2 o más partes del mismo sistema en el mismo vehículo en los últimos 60 días.

    partes: dicts con vehiculo_id, matricula, sistema y creado_en.
    """
    desde = hoy - timedelta(days=DIAS_AVERIA_REPETIDA)
    cuenta: dict[tuple, int] = defaultdict(int)
    matriculas = {}
    for p in partes:
        if _utc(p["creado_en"]) >= desde:
            cuenta[(p["vehiculo_id"], p["sistema"])] += 1
            matriculas[p["vehiculo_id"]] = p["matricula"]
    return [
        {"vehiculo_id": vid, "matricula": matriculas[vid], "regla": "averia_repetida",
         "mensaje": f"{n} partes de {sistema} en los últimos {DIAS_AVERIA_REPETIDA} días",
         "sistema": sistema}
        for (vid, sistema), n in sorted(cuenta.items(), key=lambda kv: matriculas[kv[0][0]])
        if n >= PARTES_AVERIA_REPETIDA
    ]


def inmovilizados(vehiculos: list[dict], hoy: datetime) -> list[dict]:
    """Vehículos en taller desde hace más de 7 días.

    Se usa la fecha del último cambio de estado: un parte nuevo que lo deja en taller
    también la renueva, así que cuenta «días sin novedades en el taller».
    """
    avisos = []
    for v in sorted(vehiculos, key=lambda v: v["matricula"]):
        dias = (hoy - _utc(v["actualizado_en"])).days
        if v["estado"] == "taller" and dias > DIAS_INMOVILIZADO:
            avisos.append({"vehiculo_id": v["id"], "matricula": v["matricula"], "regla": "inmovilizado",
                           "mensaje": f"En taller desde hace {dias} días", "sistema": None})
    return avisos
