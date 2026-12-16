"""Datos de prueba INVENTADOS para que la app no esté vacía al abrirla.

Las matrículas son ficticias (formato BL-000) y no corresponden a nada real.
Ejecutar a mano:  python -m app.seed --reset
"""
import random
import sys
from datetime import timedelta

from .db import Base, SessionLocal, engine
from .models import Material, Parte, Vehiculo, ahora

TIPOS = {
    # tipo: (capacidad_kg, plazas, cuántos)
    "furgoneta": (1200, 3, 40),
    "todoterreno": (600, 5, 30),
    "camion_ligero": (3500, 3, 35),
    "camion_pesado": (12000, 2, 15),
}

# (sistema, síntoma) de ejemplo para los vehículos que no están disponibles
AVERIAS_LIMITADO = [("climatizacion", "Aire acondicionado averiado"),
                    ("neumaticos", "Neumáticos traseros desgastados, solo trayectos cortos"),
                    ("carroceria", "Puerta lateral no cierra bien")]
AVERIAS_TALLER = [("frenos", "Fallo de frenos"), ("motor", "Pérdida de potencia, revisión de motor"),
                  ("electrico", "Batería agotada, no arranca"), ("transmision", "Ruido en la caja de cambios")]
MECANICOS = ["Taller - turno mañana", "Taller - turno tarde", "Jefe de taller"]

MATERIALES = [
    # codigo, nombre, unidad, stock, stock_minimo, peso_unitario_kg
    ("agua_l", "Agua embotellada", "litros", 30000, 10000, 1.0),
    ("racion_comida", "Ración diaria de comida", "raciones", 2500, 1000, 0.8),
    ("manta", "Manta", "unidades", 900, 300, 1.5),
    ("kit_higiene", "Kit de higiene", "kits", 400, 200, 0.6),
    ("botiquin", "Botiquín", "unidades", 25, 10, 3.0),
    ("pastilla_potabilizadora", "Pastilla potabilizadora", "unidades", 5000, 2000, 0.01),
    ("mascarilla", "Mascarilla FFP2", "unidades", 1500, 500, 0.01),
    ("tienda_campana", "Tienda de campaña familiar", "unidades", 60, 20, 12.0),
]


def sembrar(db, rng: random.Random | None = None) -> None:
    rng = rng or random.Random(42)
    n = 1
    for tipo, (capacidad, plazas, cuantos) in TIPOS.items():
        for _ in range(cuantos):
            r = rng.random()
            if r < 0.70:
                estado, averia, gravedad = "disponible", None, None
            elif r < 0.85:
                estado, averia, gravedad = "limitado", rng.choice(AVERIAS_LIMITADO), "media"
            else:
                estado, averia, gravedad = "taller", rng.choice(AVERIAS_TALLER), "alta"
            nota = f"{averia[0]}: {averia[1]}" if averia else ""
            autor = rng.choice(MECANICOS)
            vehiculo = Vehiculo(
                matricula=f"BL-{n:03d}",
                tipo=tipo,
                capacidad_kg=capacidad,
                plazas=plazas,
                km=rng.randint(5_000, 250_000),
                estado=estado,
                nota_estado=nota,
                actualizado_por=autor,
                # La mayoría actualizados en los últimos 2 días; unos pocos antiguos
                # para que se vea el aviso de «revisar».
                actualizado_en=ahora() - timedelta(
                    hours=rng.randint(1, 48) if rng.random() < 0.88 else rng.randint(80, 24 * 10)
                ),
            )
            db.add(vehiculo)
            if averia:
                # Cada vehículo no disponible tiene el parte que lo dejó así.
                db.flush()
                db.add(Parte(
                    vehiculo_id=vehiculo.id, sistema=averia[0], sintoma=averia[1],
                    gravedad=gravedad, resuelto=False, estado_resultante=estado,
                    autor=autor, origen="manual", creado_en=vehiculo.actualizado_en,
                ))
            n += 1

    for codigo, nombre, unidad, stock, minimo, peso in MATERIALES:
        db.add(Material(codigo=codigo, nombre=nombre, unidad=unidad,
                        stock=stock, stock_minimo=minimo, peso_unitario_kg=peso))
    db.commit()


def sembrar_si_vacio() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.query(Vehiculo).count() == 0:
            sembrar(db)


if __name__ == "__main__":
    if "--reset" in sys.argv:
        Base.metadata.drop_all(engine)
    sembrar_si_vacio()
    print("Datos de prueba cargados.")
