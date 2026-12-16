"""Tests de la integración con Gemini sin llamar a la IA real (se simula la respuesta)."""
import types

import pytest

from app import gemini


def _simular_gemini(monkeypatch, texto_respuesta):
    class Modelos:
        def generate_content(self, **kwargs):
            return types.SimpleNamespace(text=texto_respuesta)

    class Cliente:
        def __init__(self, api_key):
            self.models = Modelos()

    monkeypatch.setattr(gemini.genai, "Client", Cliente)
    monkeypatch.setenv("GEMINI_API_KEY", "clave-falsa")
    monkeypatch.setenv("GEMINI_MODEL", "modelo-falso")


def test_extrae_datos_validos(monkeypatch):
    _simular_gemini(monkeypatch, '{"personas": 300, "dias": 3, "tipo_emergencia": "inundacion", '
                                 '"destino": "Pueblo A", "dudas": []}')
    m = gemini.extraer_mision("Inundación en Pueblo A, 300 personas, 3 días")
    assert (m.personas, m.dias, m.tipo_emergencia) == (300, 3, "inundacion")


def test_dato_que_falta_queda_vacio(monkeypatch):
    _simular_gemini(monkeypatch, '{"personas": null, "dias": 2, "tipo_emergencia": "otro", '
                                 '"destino": null, "dudas": ["No se indica el número de personas"]}')
    m = gemini.extraer_mision("Salida de 2 días")
    assert m.personas is None and m.dudas


@pytest.mark.parametrize("respuesta", ["esto no es json", '{"personas": -5}', '{"tipo_emergencia": "guerra"}'])
def test_respuesta_rara_lanza_error_controlado(monkeypatch, respuesta):
    _simular_gemini(monkeypatch, respuesta)
    with pytest.raises(gemini.IAError):
        gemini.extraer_mision("texto cualquiera")


def test_sin_clave_lanza_error_controlado(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(gemini.IAError):
        gemini.extraer_mision("texto cualquiera")


def test_parte_normaliza_matricula(monkeypatch):
    _simular_gemini(monkeypatch, '{"matricula": "bl 012", "sistema": "frenos", "sintoma": "Ruido", '
                                 '"accion": null, "gravedad": "alta", "resuelto": false, "dudas": []}')
    p = gemini.extraer_parte("la bl 012 hace ruido al frenar")
    assert p.matricula == "BL-012" and p.gravedad == "alta"


@pytest.mark.parametrize("matricula", ["BL-400", "BL-12", "XX-123"])
def test_parte_descarta_matricula_inventada(monkeypatch, matricula):
    _simular_gemini(monkeypatch, '{"matricula": "%s", "sistema": "motor", "sintoma": "Pierde aceite", '
                                 '"gravedad": "alta", "resuelto": false, "dudas": []}' % matricula)
    p = gemini.extraer_parte("la 40 pierde aceite")
    assert p.matricula is None and p.dudas


@pytest.mark.parametrize("respuesta", ['{"sistema": "cohete"}', '{"gravedad": "muy alta"}', "[1, 2]"])
def test_parte_respuesta_rara_lanza_error_controlado(monkeypatch, respuesta):
    _simular_gemini(monkeypatch, respuesta)
    with pytest.raises(gemini.IAError):
        gemini.extraer_parte("texto cualquiera")


def test_el_prompt_pide_sintoma_tecnico_sin_inventar():
    # El síntoma se redacta como un mecánico experto, pero la IA solo interpreta: no añade hechos
    prompt = gemini.PROMPT_PARTE
    assert "jefe de taller" in prompt and "vocabulario técnico" in prompt
    assert "nunca añade hechos" in prompt
    assert "{texto}" in prompt and "{sistemas}" in prompt
