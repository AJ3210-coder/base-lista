#!/usr/bin/env bash
# Crea las issues del proyecto en GitHub y las asigna.
# Requiere la CLI "gh" con sesión iniciada y ejecutarse dentro del repositorio.
# Poned vuestros usuarios de GitHub (si los dejáis vacíos, se crean sin asignar):
ALEJANDRO=""
SAMUEL=""
set -euo pipefail

crear() {  # crear <usuario> <título> <descripción>
  if [ -n "$1" ]; then
    gh issue create --assignee "$1" --title "$2" --body "$3"
  else
    gh issue create --title "$2" --body "$3"
  fi
}

C="Ver docs/CONTRATO_API.md."

crear "$SAMUEL"    "Esqueleto: flota, partes inteligentes y salidas" "P1, P4 y P5 funcionando. Revisa Alejandro."
crear "$SAMUEL"    "Endpoints nuevos del contrato con datos fijos" "Para que Alejandro pueda empezar ya. $C"
crear "$ALEJANDRO" "Desplegar en Render con PostgreSQL y claves en el panel" "URL pública para el 22/12. GEMINI_API_KEY y GEMINI_MODEL solo en el panel."
crear "$SAMUEL"    "Probar Gemini real y ajustar prompts" "10 partes y 5 misiones escritos de formas distintas. Anotar aciertos y fallos para la presentación."
crear "$ALEJANDRO" "P3 · Pantalla Inventario" "Stock, mínimo, días restantes y botón reponer. $C"
crear "$ALEJANDRO" "P3 · Botón «Confirmar salida» y aviso de stock bajo" "En Nueva salida y en el historial. $C"
crear "$SAMUEL"    "P3 · Lógica real de stock" "Confirmar salida, reponer y días restantes, con tests. $C"
crear "$ALEJANDRO" "P2 · Alertas de mantenimiento en Flota" "Mostrar GET /api/alertas. $C"
crear "$SAMUEL"    "P2 · Reglas de alertas de mantenimiento" "app/alertas.py: avería repetida e inmovilizado, con tests. Sin IA. $C"
crear "$ALEJANDRO" "Diseño para móvil y mensajes de error" "El taller usará la pantalla Partes desde el móvil."
crear "$SAMUEL"    "Fuente de los ratios y README sección 4" "Sustituir los valores de ejemplo de app/ratios.py y citar la fuente."
crear "$ALEJANDRO" "README secciones 2 y 3 con capturas" "Producto e instalación/despliegue."
crear "$SAMUEL"    "Comprobar instalación desde cero y tests en verde" "Clonar en otra carpeta y seguir el README tal cual."
crear ""           "Entrega: medir tiempos, README 1-5-6, git tag congelado y correo" "Los dos. Jueves 17/12 antes de las 14:00."
