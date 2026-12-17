"""Tabla de ratios de material por misión.

FUENTES Y SUPUESTOS (a cada ratio le sigue su origen; los detalles y enlaces, en README sección 4):
  - CON FUENTE: agua (Manual Esfera) y ración de comida (2.100 kcal, planificación de Esfera).
  - SUPUESTOS DEL EQUIPO, sin fuente abierta contrastada: el resto. Se dicen así en la presentación.

Cada entrada es (modo, cantidad):
  - "persona_dia": cantidad por persona y por día
  - "persona":     cantidad por persona (una sola vez)
  - "grupo":       1 unidad por cada <cantidad> personas
"""

TIPOS_EMERGENCIA = ("inundacion", "incendio", "terremoto", "otro")

RATIOS_BASE = {
    "agua_l": ("persona_dia", 15),         # FUENTE: Esfera, mínimo de supervivencia (beber, cocinar, higiene básica)
    "racion_comida": ("persona_dia", 1),   # FUENTE: Esfera, 2.100 kcal/persona/día; suponemos que 1 ración diaria las cubre
    "manta": ("persona", 1),               # SUPUESTO
    "kit_higiene": ("persona", 1),         # SUPUESTO
    "botiquin": ("grupo", 50),             # SUPUESTO: 1 por cada 50 personas
}

EXTRA_POR_TIPO = {
    "inundacion": {"pastilla_potabilizadora": ("persona_dia", 1)},  # SUPUESTO
    "incendio": {"mascarilla": ("persona", 2)},                     # SUPUESTO
    "terremoto": {"tienda_campana": ("grupo", 5)},                  # SUPUESTO: Esfera pide ~3,5 m² cubiertos por persona; que una tienda familiar cubra a 5 lo suponemos
    "otro": {},
}
