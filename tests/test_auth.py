"""Inicio de sesión: un usuario por puesto, contraseñas desde variables de entorno."""
import pytest

from app import auth


def test_sin_sesion_la_api_responde_401(anonimo):
    for ruta in ["/api/vehiculos", "/api/partes", "/api/materiales", "/api/salidas", "/api/alertas"]:
        r = anonimo.get(ruta)
        assert r.status_code == 401, ruta
        assert "detail" in r.json()


def test_sin_sesion_no_se_puede_cambiar_nada(anonimo):
    r = anonimo.patch("/api/vehiculos/1/estado", json={"estado": "taller", "actualizado_por": "Intruso"})
    assert r.status_code == 401


def test_la_portada_sigue_siendo_publica(anonimo):
    assert anonimo.get("/").status_code == 200
    assert anonimo.get("/api/resumen").status_code == 200


def test_login_correcto_abre_la_sesion(anonimo):
    r = anonimo.post("/api/login", json={"usuario": "taller", "clave": "clave-de-prueba-taller"})
    assert r.status_code == 200
    assert r.json() == {"usuario": "taller"}
    assert "httponly" in r.headers["set-cookie"].lower()
    assert anonimo.get("/api/sesion").json() == {"usuario": "taller"}
    assert anonimo.get("/api/vehiculos").status_code == 200


@pytest.mark.parametrize("usuario, clave", [
    ("taller", "mala"),
    ("jefatura", "clave-de-prueba-taller"),   # la clave de otro usuario no vale
    ("admin", "lo-que-sea"),                  # usuario que no existe
])
def test_login_incorrecto_da_401(anonimo, usuario, clave):
    r = anonimo.post("/api/login", json={"usuario": usuario, "clave": clave})
    assert r.status_code == 401
    assert anonimo.get("/api/sesion").status_code == 401


def test_puesto_sin_clave_configurada_avisa_claro(anonimo):
    r = anonimo.post("/api/login", json={"usuario": "almacen", "clave": "lo-que-sea"})
    assert r.status_code == 503
    assert "CLAVE_ALMACEN" in r.json()["detail"]
    assert anonimo.get("/api/sesion").status_code == 401


def test_los_espacios_al_copiar_la_clave_no_cuentan(anonimo):
    r = anonimo.post("/api/login", json={"usuario": "taller", "clave": "  clave-de-prueba-taller\n"})
    assert r.status_code == 200


def test_logout_cierra_la_sesion(client):
    assert client.get("/api/sesion").status_code == 200
    client.post("/api/logout")
    assert client.get("/api/vehiculos").status_code == 401


def test_un_pase_falsificado_no_vale(anonimo):
    pase = auth.crear_pase("taller").rsplit("|", 1)[0] + "|firmafalsa"
    anonimo.cookies.set(auth.COOKIE, pase)
    assert anonimo.get("/api/vehiculos").status_code == 401


def test_un_pase_caducado_no_vale():
    pase = auth.crear_pase("taller", ahora=1000)
    assert auth.leer_pase(pase, ahora=1000 + auth.DURACION_S + 1) is None
    assert auth.leer_pase(pase, ahora=1001) == "taller"


def test_demasiados_fallos_bloquean_un_rato(anonimo):
    auth._fallos.clear()
    ip = {"X-Forwarded-For": "203.0.113.9"}  # IP de documentación, no real
    for _ in range(auth.MAX_FALLOS):
        anonimo.post("/api/login", json={"usuario": "taller", "clave": "mala"}, headers=ip)
    r = anonimo.post("/api/login", json={"usuario": "taller", "clave": "clave-de-prueba-taller"}, headers=ip)
    assert r.status_code == 429
    # Otra IP no queda bloqueada
    r = anonimo.post("/api/login", json={"usuario": "taller", "clave": "clave-de-prueba-taller"},
                     headers={"X-Forwarded-For": "203.0.113.10"})
    assert r.status_code == 200
    auth._fallos.clear()


def test_inventar_la_primera_ip_no_evita_el_bloqueo(anonimo):
    """Quien llama puede escribir lo que quiera al principio de X-Forwarded-For; vale la última (la del proxy)."""
    auth._fallos.clear()
    for i in range(auth.MAX_FALLOS):
        anonimo.post("/api/login", json={"usuario": "taller", "clave": "mala"},
                     headers={"X-Forwarded-For": f"198.51.100.{i}, 203.0.113.50"})
    r = anonimo.post("/api/login", json={"usuario": "taller", "clave": "clave-de-prueba-taller"},
                     headers={"X-Forwarded-For": "198.51.100.99, 203.0.113.50"})
    assert r.status_code == 429
    auth._fallos.clear()

