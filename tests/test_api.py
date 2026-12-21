def test_la_app_arranca_con_datos(client):
    r = client.get("/api/resumen").json()
    assert r["total"] == 120
    assert r["disponible"] + r["limitado"] + r["taller"] == 120


def test_filtrar_por_estado(client):
    vehiculos = client.get("/api/vehiculos", params={"estado": "taller"}).json()
    assert vehiculos and all(v["estado"] == "taller" for v in vehiculos)


def test_cambiar_estado_queda_guardado(client):
    v = client.get("/api/vehiculos").json()[0]
    r = client.patch(f"/api/vehiculos/{v['id']}/estado",
                     json={"estado": "taller", "nota": "Ruido al frenar", "actualizado_por": "Taller"})
    assert r.status_code == 200
    assert r.json()["dato_dudoso"] is False
    guardado = client.get("/api/vehiculos", params={"estado": "taller"}).json()
    assert any(x["id"] == v["id"] and x["nota_estado"] == "Ruido al frenar" for x in guardado)


def test_estado_invalido_se_rechaza(client):
    r = client.patch("/api/vehiculos/1/estado", json={"estado": "roto", "actualizado_por": "Yo"})
    assert r.status_code == 422


def test_vehiculo_inexistente(client):
    r = client.patch("/api/vehiculos/9999/estado", json={"estado": "taller", "actualizado_por": "Yo"})
    assert r.status_code == 404


def test_sin_ia_avisa_y_no_se_rompe(client):
    r = client.post("/api/salidas/interpretar", json={"texto": "Inundación, 300 personas, 3 días"})
    assert r.status_code == 503
    assert r.json()["modo_manual"] is True


def test_calcular_y_guardar_salida(client):
    datos = {"personas": 300, "dias": 3, "tipo_emergencia": "inundacion", "descripcion": "Prueba"}
    plan = client.post("/api/salidas/plan", json=datos).json()
    assert plan["transporte"]["vehiculos"]
    assert all(v["estado"] == "disponible" for v in plan["transporte"]["vehiculos"])

    r = client.post("/api/salidas", json=datos)
    assert r.status_code == 201
    assert any(s["id"] == r.json()["id"] for s in client.get("/api/salidas").json())


def test_la_web_se_sirve(client):
    r = client.get("/")
    assert r.status_code == 200 and "Base Lista" in r.text


def test_la_web_se_revalida_siempre(anonimo):
    """Las páginas y los scripts llevan Cache-Control: no-cache para que los navegadores no usen versiones viejas."""
    for ruta in ("/", "/app.js", "/mascota.js"):
        assert anonimo.get(ruta).headers["cache-control"] == "no-cache"
