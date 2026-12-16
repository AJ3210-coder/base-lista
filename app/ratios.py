"""Tabla de ratios de material por misión.

ATENCIÓN: VALORES DE EJEMPLO. Antes de la entrega hay que sustituirlos por
valores de una fuente abierta (por ejemplo, el Manual Esfera) y citarla en el
README. Si no se encuentra fuente, se dejan como "valores supuestos" y se dice
así en la presentación.

Cada entrada es (modo, cantidad):
  - "persona_dia": cantidad por persona y por día
  - "persona":     cantidad por persona (una sola vez)
  - "grupo":       1 unidad por cada <cantidad> personas
"""

TIPOS_EMERGENCIA = ("inundacion", "incendio", "terremoto", "otro")

RATIOS_BASE = {
    "agua_l": ("persona_dia", 15),
    "racion_comida": ("persona_dia", 1),
    "manta": ("persona", 1),
    "kit_higiene": ("persona", 1),
    "botiquin": ("grupo", 50),
}

EXTRA_POR_TIPO = {
    "inundacion": {"pastilla_potabilizadora": ("persona_dia", 1)},
    "incendio": {"mascarilla": ("persona", 2)},
    "terremoto": {"tienda_campana": ("grupo", 5)},
    "otro": {},
}
