"""Reglas de los partes de taller (problema 5).

La IA solo ordena el texto. Qué estado tiene el vehículo después de un parte
lo decide ESTA regla, que es fija, se puede explicar y tiene tests.
"""

SISTEMAS = ("motor", "frenos", "direccion", "neumaticos", "electrico", "transmision",
            "suspension", "carroceria", "climatizacion", "otro")
GRAVEDADES = ("baja", "media", "alta")

# Qué significa cada gravedad (se muestra también en la web)
SIGNIFICADO_GRAVEDAD = {
    "baja": "No impide salir",
    "media": "Puede salir con limitaciones",
    "alta": "No puede salir",
}


def estado_desde_parte(gravedad: str, resuelto: bool) -> str:
    """Estado del vehículo tras el parte."""
    if gravedad not in GRAVEDADES:
        raise ValueError(f"Gravedad desconocida: {gravedad}")
    if resuelto:
        return "disponible"
    return {"baja": "disponible", "media": "limitado", "alta": "taller"}[gravedad]
