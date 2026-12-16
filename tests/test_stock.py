"""P3 y P2 con la API y la BD de verdad: reponer, confirmar salidas y alertas."""
from datetime import timedelta

from app.db import SessionLocal
from app.models import Material, Vehiculo, ahora


def _material(client, codigo):
    return next(m for m in client.get("/api/materiales").json() if m["codigo"] == codigo)


def _salida(client, personas=20, dias=1):
    datos = {"personas": personas, "dias": dias, "tipo_emergencia": "otro", "descripcion": "Prueba stock"}
    r = client.post("/api/salidas", json=datos).json()
    return r["id"], {l["codigo"]: l["a_cargar"] for l in r["plan"]["lineas"] if l["a_cargar"] > 0}


def _poner_stock(codigo, stock):
    with SessionLocal() as db:
        m = db.query(Material).filter_by(codigo=codigo).one()
        m.stock = stock
        db.commit()


def test_reponer_suma_al_stock(client):
    antes = _material(client, "manta")
    r = client.post(f"/api/materiales/{antes['id']}/entrada", json={"cantidad": 40, "autor": "Almacén"})
    assert r.status_code == 200
    assert r.json()["stock"] == antes["stock"] + 40
    assert _material(client, "manta")["stock"] == antes["stock"] + 40


def test_confirmar_descuenta_lo_cargado_y_no_se_repite(client):
    salida_id, cargas = _salida(client)
    assert cargas
    antes = {c: _material(client, c)["stock"] for c in cargas}
    assert client.post(f"/api/salidas/{salida_id}/confirmar").status_code == 200
    for codigo, cantidad in cargas.items():
        m = _material(client, codigo)
        assert m["stock"] == antes[codigo] - cantidad
        assert isinstance(m["dias_restantes"], int)  # ya hay consumo: se puede estimar
    r = client.post(f"/api/salidas/{salida_id}/confirmar")
    assert r.status_code == 409
    assert "ya estaba confirmada" in r.json()["detail"]


def test_si_el_stock_ya_no_alcanza_da_409_y_no_descuenta_nada(client):
    salida_id, cargas = _salida(client)
    codigo = next(iter(cargas))
    original = _material(client, codigo)
    otros = {c: _material(client, c)["stock"] for c in cargas if c != codigo}
    _poner_stock(codigo, 0)
    try:
        r = client.post(f"/api/salidas/{salida_id}/confirmar")
        assert r.status_code == 409
        assert original["nombre"] in r.json()["detail"]
        assert all(_material(client, c)["stock"] == s for c, s in otros.items())
    finally:
        _poner_stock(codigo, original["stock"])


def test_avisa_del_material_que_queda_bajo_minimo(client):
    salida_id, cargas = _salida(client)
    codigo = next(iter(cargas))
    m = _material(client, codigo)
    _poner_stock(codigo, m["stock_minimo"] + cargas[codigo] - 1)  # al cargar queda 1 por debajo
    try:
        r = client.post(f"/api/salidas/{salida_id}/confirmar").json()
        assert m["nombre"] in r["materiales_bajo_minimo"]
        assert codigo in {a["codigo"] for a in client.get("/api/alertas").json()["stock"]}
    finally:
        _poner_stock(codigo, m["stock"])


def test_dos_partes_del_mismo_sistema_dan_alerta_de_averia_repetida(client):
    for _ in range(2):
        r = client.post("/api/partes", json={"matricula": "BL-077", "sistema": "suspension",
                                             "sintoma": "Golpe en la suspensión delantera", "gravedad": "media",
                                             "autor": "Taller"})
        assert r.status_code == 201
    alertas = client.get("/api/alertas").json()["mantenimiento"]
    assert {"matricula": "BL-077", "regla": "averia_repetida", "sistema": "suspension"}.items() <= next(
        a for a in alertas if a["matricula"] == "BL-077" and a["regla"] == "averia_repetida").items()


def test_vehiculo_parado_en_taller_da_alerta_de_inmovilizado(client):
    with SessionLocal() as db:
        v = db.query(Vehiculo).filter_by(matricula="BL-099").one()
        v.estado, v.actualizado_en = "taller", ahora() - timedelta(days=10)
        db.commit()
    alertas = client.get("/api/alertas").json()["mantenimiento"]
    assert any(a["matricula"] == "BL-099" and a["regla"] == "inmovilizado"
               and a["mensaje"] == "En taller desde hace 10 días" for a in alertas)
