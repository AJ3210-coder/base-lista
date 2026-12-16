#!/usr/bin/env bash
# Crea las issues del proyecto en GitHub. Requiere la CLI "gh" con sesión iniciada
# y ejecutarse dentro del repositorio. Después, asignad cada issue desde GitHub.
set -euo pipefail

crear() { gh issue create --title "$1" --body "$2"; }

crear "Esqueleto del proyecto: FastAPI, BD, datos de prueba, CI" "Base del proyecto. Responsable: Samuel."
crear "P1 · Panel de flota: resumen, filtros y cambio de estado" "Objetivo mínimo: saber con qué vehículos se puede contar ahora mismo. Responsable: Alejandro."
crear "P4 · Cálculo del plan de carga con tests" "Sin IA: ratios + inventario + vehículos disponibles. Responsable: Samuel."
crear "P4 · Integración con Gemini: interpretar misión + modo manual" "La IA solo extrae datos; si falla, la web lo dice y deja rellenar a mano. Responsable: Francesca."
crear "P4 · Pantalla «Nueva salida» completa" "Describir → revisar → calcular → guardar. Responsable: Alejandro."
crear "Desplegar en Render con PostgreSQL y clave en el panel" "URL pública para el 22/12. Responsable: Alejandro."
crear "Buscar fuente de los ratios y citarla en el README" "Sustituir los valores de ejemplo de app/ratios.py. Responsable: Francesca."
crear "P5 + P1 · Partes inteligentes que actualizan el estado del vehículo" "Texto libre → Gemini lo ordena → regla gravedad→estado → el mecánico confirma → el panel se actualiza. Responsables: Francesca y Samuel."
crear "P5 · Probar los partes con Gemini real" "10 partes de prueba escritos de formas distintas; anotar aciertos y fallos para la presentación. Responsable: Francesca."
crear "P3 · Confirmar salida descuenta stock + aviso de stock mínimo" "Objetivo: enterarse de que algo se acaba con tiempo para reponerlo. Responsable: Samuel."
crear "Pulir diseño y mensajes de error" "Responsable: Alejandro."
crear "README completo con capturas" "Las 6 secciones que pide la hackathon. Responsable: Francesca."
crear "Medir tiempo de preparar una salida" "Dato para la presentación: antes vs. después. Todo el equipo."
crear "Congelar la entrega (git tag congelado) y enviar el correo" "Jueves 17/12 antes de las 14:00. Responsable: Samuel."
