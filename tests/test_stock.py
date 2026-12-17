"""Lógica real de stock (issue 8): reponer, confirmar salida y días restantes."""
from datetime import timedelta

import pytest

from app.db import SessionLocal
from app.models import Material, Salida, ahora
from app.seed import sembrar_salidas_demo_si_faltan
from app.stock import dias_restantes

SALIDA_PEQUENA = {"personas": 10, "dias": 1, "tipo_emergencia": "inundacion", "descripcion": "Prueba"}


def _stock(client) -> dict[str, int]:
    return {m["codigo"]: m["stock"] for m in client.get("/api/materiales").json()}


def _fijar_stock(codigo: str, stock: int) -> int:
    """Cambia el stock directamente en la base de datos (para preparar un caso). Devuelve el anterior."""
    with SessionLocal() as db:
        m = db.query(Material).filter_by(codigo=codigo).one()
        anterior, m.stock = m.stock, stock
        db.commit()
        return anterior


def _guardar_salida(client) -> dict:
    return client.post("/api/salidas", json=SALIDA_PEQUENA).json()


# ---------- días restantes ----------

@pytest.mark.parametrize("stock, consumo, esperado", [
    (100, 60, 50),     # 60 gastados en 30 días = 2 al día; 100 / 2 = 50 días
    (900, 300, 90),
    (5, 30, 5),
    (0, 30, 0),
    (100, 0, None),    # sin consumo no se puede estimar: no se inventa
])
def test_dias_restantes_formula(stock, consumo, esperado):
    assert dias_restantes(stock, consumo) == esperado


def test_dias_restantes_solo_cuenta_salidas_confirmadas_de_los_ultimos_30_dias(client):
    plan = lambda cantidad: {"lineas": [{"codigo": "t_consumo", "a_cargar": cantidad}]}  # noqa: E731
    ahora_ = ahora()
    with SessionLocal() as db:
        db.add_all([
            Material(codigo="t_consumo", nombre="T consumo", unidad="u", stock=100, stock_minimo=10),
            Material(codigo="t_sin_consumo", nombre="T sin consumo", unidad="u", stock=100, stock_minimo=10),
        ])
        base = dict(descripcion="t", personas=1, dias=1, tipo_emergencia="otro")
        db.add_all([
            Salida(**base, plan=plan(60), confirmada=True, creada_en=ahora_ - timedelta(days=10)),    # cuenta
            Salida(**base, plan=plan(999), confirmada=True, creada_en=ahora_ - timedelta(days=40)),   # muy antigua
            Salida(**base, plan=plan(999), confirmada=False, creada_en=ahora_ - timedelta(days=5)),   # sin confirmar
        ])
        db.commit()

    por_codigo = {m["codigo"]: m for m in client.get("/api/materiales").json()}
    assert por_codigo["t_consumo"]["dias_restantes"] == 50
    assert por_codigo["t_sin_consumo"]["dias_restantes"] is None


# ---------- reponer ----------

def test_reponer_suma_al_stock_y_se_mantiene(client):
    antes = _stock(client)["agua_l"]
    agua = next(m for m in client.get("/api/materiales").json() if m["codigo"] == "agua_l")
    r = client.post(f"/api/materiales/{agua['id']}/entrada", json={"cantidad": 500, "autor": "Almacén"})
    assert r.status_code == 200 and r.json()["stock"] == antes + 500
    assert _stock(client)["agua_l"] == antes + 500   # sigue ahí al volver a pedirlo


# ---------- confirmar salida ----------

def test_confirmar_descuenta_lo_que_dice_el_plan(client):
    salida = _guardar_salida(client)
    antes = _stock(client)
    r = client.post(f"/api/salidas/{salida['id']}/confirmar")
    assert r.status_code == 200
    despues = _stock(client)
    cargado = {l["codigo"]: l["a_cargar"] for l in salida["plan"]["lineas"]}
    assert any(cargado.values())
    for codigo, cantidad in cargado.items():
        assert despues[codigo] == antes[codigo] - cantidad
    confirmada = next(s for s in client.get("/api/salidas").json() if s["id"] == salida["id"])
    assert confirmada["confirmada"] is True


def test_confirmar_dos_veces_da_409_y_no_descuenta_otra_vez(client):
    salida = _guardar_salida(client)
    client.post(f"/api/salidas/{salida['id']}/confirmar")
    despues_de_la_primera = _stock(client)
    r = client.post(f"/api/salidas/{salida['id']}/confirmar")
    assert r.status_code == 409 and "ya" in r.json()["detail"].lower()
    assert _stock(client) == despues_de_la_primera


def test_confirmar_sin_stock_suficiente_da_409_y_no_toca_nada(client):
    salida = _guardar_salida(client)
    lineas = {l["codigo"]: l["a_cargar"] for l in salida["plan"]["lineas"] if l["a_cargar"] > 0}
    codigo_justo = "agua_l"                       # al agua le dejamos 1 menos de lo necesario
    anterior = _fijar_stock(codigo_justo, lineas[codigo_justo] - 1)
    try:
        antes = _stock(client)
        r = client.post(f"/api/salidas/{salida['id']}/confirmar")
        assert r.status_code == 409 and "agua" in r.json()["detail"].lower()
        assert _stock(client) == antes            # ni el agua ni ningún otro material se ha descontado
        sigue = next(s for s in client.get("/api/salidas").json() if s["id"] == salida["id"])
        assert sigue["confirmada"] is False
    finally:
        _fijar_stock(codigo_justo, anterior)


def test_confirmar_avisa_de_los_materiales_que_quedan_bajo_minimo(client):
    salida = _guardar_salida(client)
    a_cargar = next(l["a_cargar"] for l in salida["plan"]["lineas"] if l["codigo"] == "agua_l")
    agua = next(m for m in client.get("/api/materiales").json() if m["codigo"] == "agua_l")
    anterior = _fijar_stock("agua_l", agua["stock_minimo"] + a_cargar - 1)   # quedará 1 por debajo del mínimo
    try:
        r = client.post(f"/api/salidas/{salida['id']}/confirmar")
        assert r.status_code == 200
        assert agua["nombre"] in r.json()["materiales_bajo_minimo"]
    finally:
        _fijar_stock("agua_l", anterior)


# ---------- datos de ejemplo ----------

def test_las_salidas_de_ejemplo_se_crean_una_sola_vez(client):
    with SessionLocal() as db:
        antes = db.query(Salida).filter(Salida.confirmada.is_(True)).count()
        assert antes >= 3                         # el arranque ya las ha creado
        sembrar_salidas_demo_si_faltan(db)
        assert db.query(Salida).filter(Salida.confirmada.is_(True)).count() == antes
    # con ellas, la demo muestra días restantes de verdad en algún material
    assert any(m["dias_restantes"] is not None for m in client.get("/api/materiales").json())
