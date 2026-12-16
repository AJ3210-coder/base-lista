"""Reglas de P2 (averías) y P3 (material que se acaba): funciones puras, sin BD ni IA."""
from datetime import datetime, timedelta, timezone

from app import alertas

HOY = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)


def _parte(vehiculo_id, sistema, hace_dias, matricula=None):
    return {"vehiculo_id": vehiculo_id, "matricula": matricula or f"BL-{vehiculo_id:03d}",
            "sistema": sistema, "creado_en": HOY - timedelta(days=hace_dias)}


# ---------- P3: días restantes ----------

def test_sin_consumo_no_se_inventan_dias():
    assert alertas.dias_restantes(stock=500, consumo_30_dias=0) is None


def test_dias_restantes_segun_el_consumo_de_30_dias():
    # 300 en 30 días = 10 al día → 250 de stock dan para 25 días
    assert alertas.dias_restantes(stock=250, consumo_30_dias=300) == 25
    # se redondea hacia abajo: mejor avisar un día antes que uno tarde
    assert alertas.dias_restantes(stock=29, consumo_30_dias=300) == 2
    assert alertas.dias_restantes(stock=0, consumo_30_dias=300) == 0


def test_aviso_de_stock_por_minimo_o_por_dias():
    assert alertas.hay_que_avisar_stock(stock=250, stock_minimo=300, dias=None)
    assert alertas.hay_que_avisar_stock(stock=900, stock_minimo=300, dias=alertas.DIAS_AVISO_STOCK)
    assert not alertas.hay_que_avisar_stock(stock=900, stock_minimo=300, dias=alertas.DIAS_AVISO_STOCK + 1)
    assert not alertas.hay_que_avisar_stock(stock=900, stock_minimo=300, dias=None)


# ---------- P2: avería repetida ----------

def test_dos_partes_del_mismo_sistema_en_60_dias_avisan():
    r = alertas.averias_repetidas([_parte(12, "frenos", 3), _parte(12, "frenos", 40)], HOY)
    assert r == [{"vehiculo_id": 12, "matricula": "BL-012", "regla": "averia_repetida",
                  "mensaje": "2 partes de frenos en los últimos 60 días", "sistema": "frenos"}]


def test_un_parte_antiguo_no_cuenta():
    assert alertas.averias_repetidas([_parte(12, "frenos", 3), _parte(12, "frenos", 61)], HOY) == []


def test_sistemas_o_vehiculos_distintos_no_se_suman():
    partes = [_parte(12, "frenos", 3), _parte(12, "motor", 5), _parte(13, "frenos", 2)]
    assert alertas.averias_repetidas(partes, HOY) == []


def test_fechas_sin_zona_horaria_se_tratan_como_utc():
    # SQLite devuelve las fechas sin zona horaria
    p = _parte(12, "frenos", 3)
    p["creado_en"] = p["creado_en"].replace(tzinfo=None)
    assert len(alertas.averias_repetidas([p, _parte(12, "frenos", 4)], HOY)) == 1


# ---------- P2: inmovilizado ----------

def _vehiculo(estado, hace_dias):
    return {"id": 40, "matricula": "BL-040", "estado": estado,
            "actualizado_en": HOY - timedelta(days=hace_dias)}


def test_mas_de_7_dias_en_taller_avisa():
    assert alertas.inmovilizados([_vehiculo("taller", 9)], HOY) == [
        {"vehiculo_id": 40, "matricula": "BL-040", "regla": "inmovilizado",
         "mensaje": "En taller desde hace 9 días", "sistema": None}]


def test_poco_tiempo_en_taller_o_fuera_del_taller_no_avisa():
    assert alertas.inmovilizados([_vehiculo("taller", 7), _vehiculo("limitado", 30)], HOY) == []
