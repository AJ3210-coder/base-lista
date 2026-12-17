"""Reglas de alertas (issue 10): avería repetida, inmovilizado y stock bajo. Sin IA."""
from datetime import timedelta

import pytest

from app.alertas import alertas_mantenimiento
from app.db import SessionLocal
from app.models import Material, Parte, Vehiculo, ahora
from app.seed import sembrar_alertas_demo_si_faltan


@pytest.fixture()
def nuevo_vehiculo(client):
    """Crea vehículos de prueba y los borra al acabar (otros tests cuentan los 120 de siempre)."""
    creados = []

    def crear(matricula, estado="disponible", actualizado_hace_dias=0, partes=()):
        """partes: (sistema, hace_dias, resuelto)."""
        with SessionLocal() as db:
            v = Vehiculo(matricula=matricula, tipo="furgoneta", capacidad_kg=1000, plazas=3, estado=estado,
                         actualizado_en=ahora() - timedelta(days=actualizado_hace_dias))
            db.add(v)
            db.flush()
            for sistema, hace_dias, resuelto in partes:
                db.add(Parte(vehiculo_id=v.id, sistema=sistema, sintoma="Fallo de prueba", gravedad="media",
                             resuelto=resuelto, estado_resultante="limitado", autor="Test", origen="manual",
                             creado_en=ahora() - timedelta(days=hace_dias)))
            db.commit()
            creados.append(v.id)
            return v.id

    yield crear
    with SessionLocal() as db:
        db.query(Parte).filter(Parte.vehiculo_id.in_(creados)).delete()
        db.query(Vehiculo).filter(Vehiculo.id.in_(creados)).delete()
        db.commit()


def _mantenimiento(client, vehiculo_id):
    alertas = client.get("/api/alertas").json()["mantenimiento"]
    return [a for a in alertas if a["vehiculo_id"] == vehiculo_id]


# ---------- avería repetida ----------

def test_dos_partes_del_mismo_sistema_en_60_dias_dan_alerta(client, nuevo_vehiculo):
    v = nuevo_vehiculo("BL-901", partes=[("frenos", 5, False), ("frenos", 40, False)])
    assert _mantenimiento(client, v) == [{
        "vehiculo_id": v, "matricula": "BL-901", "regla": "averia_repetida",
        "mensaje": "2 partes de frenos en los últimos 60 días", "sistema": "frenos",
    }]


def test_cuenta_tambien_los_partes_ya_resueltos(client, nuevo_vehiculo):
    # dos fallos de frenos arreglados siguen siendo un patrón
    v = nuevo_vehiculo("BL-902", partes=[("frenos", 5, True), ("frenos", 30, True), ("frenos", 50, True)])
    alerta, = _mantenimiento(client, v)
    assert alerta["mensaje"] == "3 partes de frenos en los últimos 60 días"


@pytest.mark.parametrize("partes", [
    [("frenos", 5, False), ("frenos", 70, False)],     # la segunda es de hace más de 60 días
    [("frenos", 5, False), ("motor", 10, False)],      # sistemas distintos
    [("otro", 5, False), ("otro", 10, False)],         # «otro» no es un sistema: no se puede comparar
    [("frenos", 5, False)],                            # solo uno
])
def test_no_hay_alerta_si_no_se_repite(client, nuevo_vehiculo, partes):
    v = nuevo_vehiculo("BL-903", partes=partes)
    assert _mantenimiento(client, v) == []


def test_los_partes_de_vehiculos_distintos_no_se_suman(client, nuevo_vehiculo):
    a = nuevo_vehiculo("BL-904", partes=[("frenos", 5, False)])
    b = nuevo_vehiculo("BL-905", partes=[("frenos", 6, False)])
    assert _mantenimiento(client, a) == [] and _mantenimiento(client, b) == []


# ---------- inmovilizado ----------

@pytest.mark.parametrize("dias", [8, 9])
def test_en_taller_mas_de_7_dias_da_alerta(client, nuevo_vehiculo, dias):
    v = nuevo_vehiculo("BL-906", estado="taller", actualizado_hace_dias=dias)
    assert _mantenimiento(client, v) == [{
        "vehiculo_id": v, "matricula": "BL-906", "regla": "inmovilizado",
        "mensaje": f"En taller desde hace {dias} días", "sistema": None,
    }]


@pytest.mark.parametrize("estado, dias", [
    ("taller", 6),          # reciente
    ("taller", 7),          # 7 días completos: todavía no es «más de 7»
    ("disponible", 20),     # antiguo, pero no está en taller
    ("limitado", 20),
])
def test_no_hay_alerta_de_inmovilizado(client, nuevo_vehiculo, estado, dias):
    v = nuevo_vehiculo("BL-907", estado=estado, actualizado_hace_dias=dias)
    assert _mantenimiento(client, v) == []


# ---------- stock ----------

def test_las_alertas_de_stock_son_datos_reales(client):
    with SessionLocal() as db:
        db.add_all([Material(codigo="t_bajo", nombre="T bajo", unidad="u", stock=5, stock_minimo=10),
                    Material(codigo="t_justo", nombre="T justo", unidad="u", stock=10, stock_minimo=10)])
        db.commit()
    try:
        stock = {a["codigo"]: a for a in client.get("/api/alertas").json()["stock"]}
        assert stock["t_bajo"] == {"codigo": "t_bajo", "nombre": "T bajo", "stock": 5, "stock_minimo": 10,
                                   "dias_restantes": None}   # sin consumo no se estima
        assert "t_justo" not in stock                         # en el mínimo exacto no es «bajo»
        assert all(a["stock"] < a["stock_minimo"] for a in stock.values())
    finally:
        with SessionLocal() as db:
            db.query(Material).filter(Material.codigo.in_(["t_bajo", "t_justo"])).delete()
            db.commit()


def test_la_alerta_de_stock_lleva_los_dias_restantes(client):
    # kit de higiene: las salidas de ejemplo consumen más de lo que queda, así que dura pocos días
    with SessionLocal() as db:
        kit = db.query(Material).filter_by(codigo="kit_higiene").one()
        anterior, kit.stock = kit.stock, kit.stock_minimo - 1
        db.commit()
    try:
        alerta = next(a for a in client.get("/api/alertas").json()["stock"] if a["codigo"] == "kit_higiene")
        assert isinstance(alerta["dias_restantes"], int)
    finally:
        with SessionLocal() as db:
            db.query(Material).filter_by(codigo="kit_higiene").one().stock = anterior
            db.commit()


# ---------- datos de ejemplo ----------

def test_los_datos_de_ejemplo_muestran_las_dos_reglas_y_se_crean_una_vez(client):
    with SessionLocal() as db:
        reglas = {a["regla"] for a in alertas_mantenimiento(db)}
        assert reglas == {"averia_repetida", "inmovilizado"}      # el arranque ya los ha creado
        partes = db.query(Parte).count()
        sembrar_alertas_demo_si_faltan(db)
        assert db.query(Parte).count() == partes                  # segunda vez: no añade nada
