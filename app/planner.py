"""Cálculo del plan de carga de una salida (problema 4).

Aquí NO interviene la IA: son reglas y aritmética, para que el resultado sea
siempre el mismo y se pueda comprobar con tests.
"""
from math import ceil

from .ratios import EXTRA_POR_TIPO, RATIOS_BASE, TIPOS_EMERGENCIA


def calcular_necesidades(personas: int, dias: int, tipo_emergencia: str) -> dict[str, int]:
    """Devuelve {codigo_material: cantidad_necesaria}."""
    if personas < 1 or dias < 1:
        raise ValueError("Personas y días deben ser al menos 1")
    if tipo_emergencia not in TIPOS_EMERGENCIA:
        raise ValueError(f"Tipo de emergencia desconocido: {tipo_emergencia}")

    ratios = {**RATIOS_BASE, **EXTRA_POR_TIPO.get(tipo_emergencia, {})}
    necesidades: dict[str, int] = {}
    for codigo, (modo, cantidad) in ratios.items():
        if modo == "persona_dia":
            necesidades[codigo] = ceil(personas * dias * cantidad)
        elif modo == "persona":
            necesidades[codigo] = ceil(personas * cantidad)
        elif modo == "grupo":
            necesidades[codigo] = ceil(personas / cantidad)
        else:
            raise ValueError(f"Modo de ratio desconocido: {modo}")
    return necesidades


def asignar_vehiculos(peso_total_kg: float, vehiculos: list[dict]) -> dict:
    """Elige vehículos DISPONIBLES, de mayor a menor capacidad, hasta cubrir el peso.

    vehiculos: lista de dicts con id, matricula, tipo, capacidad_kg, estado.
    """
    disponibles = sorted(
        (v for v in vehiculos if v["estado"] == "disponible"),
        key=lambda v: v["capacidad_kg"],
        reverse=True,
    )
    asignados, capacidad = [], 0
    for v in disponibles:
        if capacidad >= peso_total_kg:
            break
        asignados.append(v)
        capacidad += v["capacidad_kg"]

    return {
        "vehiculos": asignados,
        "capacidad_kg": capacidad,
        "suficiente": capacidad >= peso_total_kg,
        "falta_capacidad_kg": max(0, round(peso_total_kg - capacidad, 1)),
    }


def generar_plan(
    personas: int,
    dias: int,
    tipo_emergencia: str,
    materiales: list[dict],
    vehiculos: list[dict],
) -> dict:
    """Plan completo: material necesario vs. disponible y vehículos asignados.

    materiales: lista de dicts con codigo, nombre, unidad, stock, peso_unitario_kg.
    """
    necesidades = calcular_necesidades(personas, dias, tipo_emergencia)
    por_codigo = {m["codigo"]: m for m in materiales}

    lineas, peso_total, avisos = [], 0.0, []
    for codigo, necesario in necesidades.items():
        m = por_codigo.get(codigo)
        if m is None:
            # El material no existe en el inventario: se avisa, no se inventa.
            avisos.append(f"'{codigo}' no está en el inventario de la base")
            lineas.append({
                "codigo": codigo, "nombre": codigo, "unidad": "-",
                "necesario": necesario, "disponible": 0, "a_cargar": 0,
                "falta": necesario,
            })
            continue
        a_cargar = min(necesario, m["stock"])
        peso_total += a_cargar * m["peso_unitario_kg"]
        lineas.append({
            "codigo": codigo,
            "nombre": m["nombre"],
            "unidad": m["unidad"],
            "necesario": necesario,
            "disponible": m["stock"],
            "a_cargar": a_cargar,
            "falta": necesario - a_cargar,
        })

    transporte = asignar_vehiculos(peso_total, vehiculos)
    if not transporte["suficiente"]:
        avisos.append(
            f"Faltan {transporte['falta_capacidad_kg']} kg de capacidad de carga en vehículos disponibles"
        )
    faltan = [l for l in lineas if l["falta"] > 0]
    if faltan:
        avisos.append(f"Hay {len(faltan)} material(es) sin stock suficiente")

    return {
        "personas": personas,
        "dias": dias,
        "tipo_emergencia": tipo_emergencia,
        "lineas": lineas,
        "peso_total_kg": round(peso_total, 1),
        "transporte": transporte,
        "avisos": avisos,
        "completo": not avisos,
    }
