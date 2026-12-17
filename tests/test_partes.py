import pytest

from app import main
from app.gemini import ParteExtraido
from app.partes import estado_desde_parte


# ---------- Regla fija: gravedad -> estado ----------

@pytest.mark.parametrize("gravedad,resuelto,esperado", [
    ("alta", False, "taller"),
    ("media", False, "limitado"),
    ("baja", False, "disponible"),
    ("alta", True, "disponible"),
])
def test_regla_estado(gravedad, resuelto, esperado):
    assert estado_desde_parte(gravedad, resuelto) == esperado


def test_regla_gravedad_desconocida():
    with pytest.raises(ValueError):
        estado_desde_parte("gravisima", False)


# ---------- API ----------

def _parte(**cambios):
    datos = {"matricula": "BL-012", "sistema": "frenos", "sintoma": "Pastillas gastadas",
             "accion": "", "gravedad": "alta", "resuelto": False, "autor": "Taller",
             "texto_original": "la 12 frena mal", "origen": "ia"}
    datos.update(cambios)
    return datos


def test_guardar_parte_actualiza_el_vehiculo_y_el_panel(client):
    antes = client.get("/api/resumen").json()
    client.post("/api/partes", json=_parte(gravedad="baja", resuelto=True))  # dejarlo disponible
    antes = client.get("/api/resumen").json()

    r = client.post("/api/partes", json=_parte())
    assert r.status_code == 201
    assert r.json()["vehiculo"]["estado"] == "taller"
    assert "frenos" in r.json()["vehiculo"]["nota_estado"]

    despues = client.get("/api/resumen").json()
    assert despues["taller"] == antes["taller"] + 1
    assert despues["disponible"] == antes["disponible"] - 1


def test_parte_resuelto_devuelve_el_vehiculo_a_disponible(client):
    client.post("/api/partes", json=_parte())
    r = client.post("/api/partes", json=_parte(accion="Pastillas cambiadas", resuelto=True))
    assert r.json()["vehiculo"]["estado"] == "disponible"
    assert r.json()["vehiculo"]["nota_estado"] == ""


def test_el_servidor_aplica_la_regla_aunque_le_manden_otra_cosa(client):
    datos = _parte(gravedad="alta")
    datos["estado_resultante"] = "disponible"  # campo que no existe en la entrada: se ignora
    r = client.post("/api/partes", json=datos)
    assert r.json()["parte"]["estado_resultante"] == "taller"


def test_direccion_es_un_sistema_valido(client):
    assert "direccion" in client.get("/api/partes/opciones").json()["sistemas"]
    r = client.post("/api/partes", json=_parte(sistema="direccion", sintoma="Holgura en la dirección"))
    assert r.status_code == 201 and r.json()["parte"]["sistema"] == "direccion"


def test_matricula_inexistente(client):
    r = client.post("/api/partes", json=_parte(matricula="BL-999"))
    assert r.status_code == 404


def test_campos_invalidos(client):
    assert client.post("/api/partes", json=_parte(sistema="cohete")).status_code == 422
    assert client.post("/api/partes", json=_parte(gravedad="")).status_code == 422


def test_historial_filtrado(client):
    client.post("/api/partes", json=_parte(matricula="BL-020", sistema="electrico", sintoma="No arranca"))
    partes = client.get("/api/partes", params={"matricula": "bl-020"}).json()
    assert partes and all(p["matricula"] == "BL-020" for p in partes)
    assert partes[0]["sistema"] == "electrico"


def test_interpretar_sin_ia_pasa_a_manual(client):
    r = client.post("/api/partes/interpretar", json={"texto": "La BL-012 frena mal"})
    assert r.status_code == 503 and r.json()["modo_manual"] is True


def test_interpretar_propone_estado_con_la_regla(client, monkeypatch):
    monkeypatch.setattr(main, "extraer_parte", lambda texto: ParteExtraido(
        matricula="BL-012", sistema="frenos", sintoma="Ruido al frenar", gravedad="alta", resuelto=False))
    d = client.post("/api/partes/interpretar", json={"texto": "la 12 hace ruido al frenar"}).json()
    assert d["vehiculo_encontrado"] is True
    assert d["estado_propuesto"] == "taller"


def test_interpretar_avisa_si_el_vehiculo_no_existe(client, monkeypatch):
    monkeypatch.setattr(main, "extraer_parte", lambda texto: ParteExtraido(
        matricula="BL-999", sistema="motor", sintoma="Humo", gravedad="alta"))
    d = client.post("/api/partes/interpretar", json={"texto": "la 999 echa humo"}).json()
    assert d["vehiculo_encontrado"] is False
    assert any("BL-999" in x for x in d["dudas"])
