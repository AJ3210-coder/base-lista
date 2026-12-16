"""Comprueba que los endpoints nuevos tienen la forma exacta de docs/CONTRATO_API.md.

Por ahora devuelven datos fijos (issue 3); la lógica real llega en la issue 8 sin cambiar la forma.
"""
import pytest

CAMPOS_MATERIAL = {"id", "codigo", "nombre", "unidad", "stock", "stock_minimo",
                   "peso_unitario_kg", "bajo_minimo", "dias_restantes"}


def _salida_guardada(client):
    datos = {"personas": 300, "dias": 3, "tipo_emergencia": "inundacion", "descripcion": "Prueba"}
    return client.post("/api/salidas", json=datos).json()["id"]


def test_materiales_llevan_dias_restantes(client):
    materiales = client.get("/api/materiales").json()
    assert materiales
    for m in materiales:
        assert set(m) == CAMPOS_MATERIAL
        assert m["dias_restantes"] is None or isinstance(m["dias_restantes"], int)


def test_reponer_material_devuelve_el_material(client):
    m = client.get("/api/materiales").json()[0]
    r = client.post(f"/api/materiales/{m['id']}/entrada", json={"cantidad": 500, "autor": "Almacén"})
    assert r.status_code == 200
    assert set(r.json()) == CAMPOS_MATERIAL
    assert r.json()["id"] == m["id"]


def test_reponer_material_inexistente_da_404(client):
    r = client.post("/api/materiales/9999/entrada", json={"cantidad": 5, "autor": "Almacén"})
    assert r.status_code == 404
    assert "detail" in r.json()


@pytest.mark.parametrize("cantidad", [0, -5, 2.5, "mucho"])
def test_reponer_con_cantidad_no_valida_da_422(client, cantidad):
    m = client.get("/api/materiales").json()[0]
    r = client.post(f"/api/materiales/{m['id']}/entrada", json={"cantidad": cantidad, "autor": "Almacén"})
    assert r.status_code == 422


def test_confirmar_salida_tiene_la_forma_del_contrato(client):
    salida_id = _salida_guardada(client)
    r = client.post(f"/api/salidas/{salida_id}/confirmar")
    assert r.status_code == 200
    cuerpo = r.json()
    assert set(cuerpo) == {"salida", "materiales_bajo_minimo"}
    assert cuerpo["salida"] == {"id": salida_id, "confirmada": True}
    assert all(isinstance(n, str) for n in cuerpo["materiales_bajo_minimo"])


def test_confirmar_salida_inexistente_da_404(client):
    r = client.post("/api/salidas/9999/confirmar")
    assert r.status_code == 404
    assert "detail" in r.json()


def test_el_historial_de_salidas_lleva_confirmada(client):
    salida_id = _salida_guardada(client)
    salida = next(s for s in client.get("/api/salidas").json() if s["id"] == salida_id)
    assert salida["confirmada"] is False


def test_alertas_tiene_la_forma_del_contrato(client):
    r = client.get("/api/alertas")
    assert r.status_code == 200
    cuerpo = r.json()
    assert set(cuerpo) == {"stock", "mantenimiento"}
    for a in cuerpo["stock"]:
        assert set(a) == {"codigo", "nombre", "stock", "stock_minimo", "dias_restantes"}
    for a in cuerpo["mantenimiento"]:
        assert set(a) == {"vehiculo_id", "matricula", "regla", "mensaje", "sistema"}
        assert a["regla"] in {"averia_repetida", "inmovilizado"}
    # los dos ejemplos del contrato, uno de cada regla, para que Alejandro pueda dibujar ambos
    assert {a["regla"] for a in cuerpo["mantenimiento"]} == {"averia_repetida", "inmovilizado"}
