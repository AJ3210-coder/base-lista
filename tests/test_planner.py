import pytest

from app.planner import asignar_vehiculos, calcular_necesidades, generar_plan


def test_necesidades_inundacion():
    n = calcular_necesidades(personas=100, dias=3, tipo_emergencia="inundacion")
    assert n["agua_l"] == 100 * 3 * 15
    assert n["racion_comida"] == 300
    assert n["manta"] == 100
    assert n["botiquin"] == 2  # 1 cada 50 personas
    assert n["pastilla_potabilizadora"] == 300
    assert "mascarilla" not in n


def test_botiquin_redondea_hacia_arriba():
    assert calcular_necesidades(51, 1, "otro")["botiquin"] == 2


@pytest.mark.parametrize("personas,dias,tipo", [(0, 1, "otro"), (10, 0, "otro"), (10, 1, "volcan")])
def test_datos_invalidos(personas, dias, tipo):
    with pytest.raises(ValueError):
        calcular_necesidades(personas, dias, tipo)


VEHICULOS = [
    {"id": 1, "matricula": "BL-001", "tipo": "camion_pesado", "capacidad_kg": 12000, "estado": "taller"},
    {"id": 2, "matricula": "BL-002", "tipo": "camion_ligero", "capacidad_kg": 3500, "estado": "disponible"},
    {"id": 3, "matricula": "BL-003", "tipo": "furgoneta", "capacidad_kg": 1200, "estado": "disponible"},
    {"id": 4, "matricula": "BL-004", "tipo": "furgoneta", "capacidad_kg": 1200, "estado": "limitado"},
]


def test_solo_asigna_vehiculos_disponibles():
    t = asignar_vehiculos(4000, VEHICULOS)
    assert [v["id"] for v in t["vehiculos"]] == [2, 3]
    assert t["suficiente"]


def test_avisa_si_falta_capacidad():
    t = asignar_vehiculos(10000, VEHICULOS)
    assert not t["suficiente"]
    assert t["falta_capacidad_kg"] == 10000 - 4700


def test_plan_marca_lo_que_falta_y_no_inventa():
    materiales = [
        {"codigo": "agua_l", "nombre": "Agua", "unidad": "litros", "stock": 100, "peso_unitario_kg": 1.0},
    ]
    plan = generar_plan(10, 1, "otro", materiales, VEHICULOS)
    agua = next(l for l in plan["lineas"] if l["codigo"] == "agua_l")
    assert agua["a_cargar"] == 100
    assert agua["falta"] == 50
    manta = next(l for l in plan["lineas"] if l["codigo"] == "manta")
    assert manta["a_cargar"] == 0 and manta["falta"] == 10
    assert not plan["completo"]
    assert any("no está en el inventario" in a for a in plan["avisos"])
