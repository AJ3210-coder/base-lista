"""El script de prueba real funciona (con Gemini simulada, sin gastar cuota)."""
import re

import prueba_gemini as pg
from app.gemini import IAError, MisionExtraida, ParteExtraido


def test_los_datos_de_prueba_son_inventados():
    assert len(pg.PARTES) == 10 and len(pg.MISIONES) == 5
    for _, _, esperado in pg.PARTES:
        assert esperado.get("matricula") is None or re.fullmatch(r"BL-\d{3}", esperado["matricula"])


def test_genera_la_tabla_con_todos_los_casos(monkeypatch, tmp_path):
    monkeypatch.setattr(pg, "extraer_parte", lambda t: ParteExtraido(matricula="BL-012", gravedad="alta"))
    monkeypatch.setattr(pg, "extraer_mision", lambda t: MisionExtraida(personas=300, dias=3))
    salida = tmp_path / "tabla.md"
    aciertos, total = pg.ejecutar(salida)
    texto = salida.read_text(encoding="utf-8")
    assert total == 15 and 0 <= aciertos < total
    assert texto.count("\n| ") >= 15 + 2  # una fila por caso (más las cabeceras)
    assert "REVISAR" in texto


def test_si_la_ia_falla_la_tabla_lo_dice_y_sigue(monkeypatch, tmp_path):
    def falla(texto):
        raise IAError("No se ha podido contactar con la IA")

    monkeypatch.setattr(pg, "extraer_parte", falla)
    monkeypatch.setattr(pg, "extraer_mision", falla)
    monkeypatch.setattr(pg, "ESPERA_S", 0)
    aciertos, total = pg.ejecutar(tmp_path / "tabla.md")
    assert aciertos == 0 and total == 15
    assert (tmp_path / "tabla.md").read_text(encoding="utf-8").count("FALLO IA") == 15


def test_comparar_acepta_valor_exacto_y_funcion():
    assert pg._falla({"a": 1, "b": None}, {"a": 1, "b": lambda v: v is None}) == []
    assert pg._falla({"a": 2}, {"a": 1}) == ["a=2"]
