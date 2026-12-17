import os
import tempfile

# La BD de tests se crea en un archivo temporal ANTES de importar la app.
_tmp = tempfile.mkdtemp()
# Con TEST_DATABASE_URL (p. ej. una PostgreSQL de prueba) los tests corren ahí; si no, en SQLite.
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db"
# Los tests nunca llaman a la IA real.
os.environ.pop("GEMINI_API_KEY", None)
# Contraseñas solo para los tests (en la app real vienen del .env o del panel de Render).
os.environ["CLAVE_JEFATURA"] = "clave-de-prueba-jefatura"
os.environ["CLAVE_TALLER"] = "clave-de-prueba-taller"
os.environ.pop("CLAVE_ALMACEN", None)  # un usuario sin contraseña configurada no puede entrar

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def anonimo():
    """Cliente sin sesión iniciada."""
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def client(anonimo):
    """Cliente con la sesión de jefatura iniciada (lo que usan casi todos los tests)."""
    r = anonimo.post("/api/login", json={"usuario": "jefatura", "clave": "clave-de-prueba-jefatura"})
    assert r.status_code == 200
    yield anonimo
