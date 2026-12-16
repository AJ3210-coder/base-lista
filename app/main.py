"""API de Base Lista y servidor de la web."""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .db import get_db
from .gemini import IAError, extraer_mision, extraer_parte
from .models import Material, Parte, Salida, Vehiculo, ahora
from .partes import GRAVEDADES, SIGNIFICADO_GRAVEDAD, SISTEMAS, estado_desde_parte
from .planner import generar_plan
from .seed import sembrar_si_vacio

HORAS_DATO_DUDOSO = 72  # un estado sin actualizar en 3 días se marca como dudoso
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    sembrar_si_vacio()
    yield


app = FastAPI(title="Base Lista", lifespan=lifespan)


# ---------- Esquemas de entrada/salida ----------

class CambioEstado(BaseModel):
    estado: Literal["disponible", "limitado", "taller"]
    nota: str = Field("", max_length=300)
    actualizado_por: str = Field(..., min_length=2, max_length=60)


class TextoMision(BaseModel):
    texto: str = Field(..., min_length=5, max_length=1000)


class DatosMision(BaseModel):
    personas: int = Field(..., ge=1, le=100_000)
    dias: int = Field(..., ge=1, le=60)
    tipo_emergencia: Literal["inundacion", "incendio", "terremoto", "otro"]
    descripcion: Optional[str] = Field("", max_length=1000)


class TextoParte(BaseModel):
    texto: str = Field(..., min_length=5, max_length=1500)


class ParteNuevo(BaseModel):
    matricula: str = Field(..., min_length=3, max_length=20)
    sistema: Literal[SISTEMAS]  # type: ignore[valid-type]
    sintoma: str = Field(..., min_length=3, max_length=300)
    accion: str = Field("", max_length=300)
    gravedad: Literal[GRAVEDADES]  # type: ignore[valid-type]
    resuelto: bool = False
    autor: str = Field(..., min_length=2, max_length=60)
    texto_original: str = Field("", max_length=1500)
    origen: Literal["ia", "manual"] = "manual"


# ---------- Utilidades ----------

def _como_utc(fecha: datetime) -> datetime:
    # SQLite devuelve fechas sin zona horaria; las tratamos como UTC.
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def vehiculo_a_dict(v: Vehiculo) -> dict:
    actualizado = _como_utc(v.actualizado_en)
    return {
        "id": v.id,
        "matricula": v.matricula,
        "tipo": v.tipo,
        "capacidad_kg": v.capacidad_kg,
        "plazas": v.plazas,
        "km": v.km,
        "estado": v.estado,
        "nota_estado": v.nota_estado,
        "actualizado_por": v.actualizado_por,
        "actualizado_en": actualizado.isoformat(),
        "dato_dudoso": ahora() - actualizado > timedelta(hours=HORAS_DATO_DUDOSO),
    }


def material_a_dict(m: Material) -> dict:
    return {
        "id": m.id, "codigo": m.codigo, "nombre": m.nombre, "unidad": m.unidad,
        "stock": m.stock, "stock_minimo": m.stock_minimo,
        "peso_unitario_kg": m.peso_unitario_kg,
        "bajo_minimo": m.stock < m.stock_minimo,
    }


def _plan(datos: DatosMision, db: Session) -> dict:
    materiales = [material_a_dict(m) for m in db.query(Material).all()]
    vehiculos = [vehiculo_a_dict(v) for v in db.query(Vehiculo).all()]
    return generar_plan(datos.personas, datos.dias, datos.tipo_emergencia, materiales, vehiculos)


# ---------- Problema 1: vehículos listos ----------

@app.get("/api/resumen")
def resumen(db: Session = Depends(get_db)):
    vehiculos = [vehiculo_a_dict(v) for v in db.query(Vehiculo).all()]
    conteo = {"disponible": 0, "limitado": 0, "taller": 0}
    for v in vehiculos:
        conteo[v["estado"]] += 1
    return {
        "total": len(vehiculos),
        **conteo,
        "datos_dudosos": sum(v["dato_dudoso"] for v in vehiculos),
    }


@app.get("/api/vehiculos")
def listar_vehiculos(estado: Optional[str] = None, tipo: Optional[str] = None,
                     db: Session = Depends(get_db)):
    q = db.query(Vehiculo)
    if estado:
        q = q.filter(Vehiculo.estado == estado)
    if tipo:
        q = q.filter(Vehiculo.tipo == tipo)
    return [vehiculo_a_dict(v) for v in q.order_by(Vehiculo.matricula).all()]


@app.patch("/api/vehiculos/{vehiculo_id}/estado")
def cambiar_estado(vehiculo_id: int, cambio: CambioEstado, db: Session = Depends(get_db)):
    v = db.get(Vehiculo, vehiculo_id)
    if v is None:
        raise HTTPException(404, "Vehículo no encontrado")
    v.estado = cambio.estado
    v.nota_estado = cambio.nota
    v.actualizado_por = cambio.actualizado_por
    v.actualizado_en = ahora()
    db.commit()
    return vehiculo_a_dict(v)


# ---------- Inventario (base para el problema 3) ----------

@app.get("/api/materiales")
def listar_materiales(db: Session = Depends(get_db)):
    return [material_a_dict(m) for m in db.query(Material).order_by(Material.nombre).all()]


# ---------- Problema 4: preparar una salida ----------

@app.post("/api/salidas/interpretar")
def interpretar(mision: TextoMision):
    try:
        return extraer_mision(mision.texto).model_dump()
    except IAError as exc:
        # No se rompe: se avisa y la web pasa a modo manual.
        return JSONResponse(status_code=503, content={"detail": str(exc), "modo_manual": True})


@app.post("/api/salidas/plan")
def calcular_plan(datos: DatosMision, db: Session = Depends(get_db)):
    return _plan(datos, db)


@app.post("/api/salidas", status_code=201)
def guardar_salida(datos: DatosMision, db: Session = Depends(get_db)):
    plan = _plan(datos, db)  # se recalcula en el servidor, no se confía en el navegador
    s = Salida(descripcion=datos.descripcion or "", personas=datos.personas, dias=datos.dias,
               tipo_emergencia=datos.tipo_emergencia, plan=plan)
    db.add(s)
    db.commit()
    return {"id": s.id, "plan": plan}


@app.get("/api/salidas")
def listar_salidas(db: Session = Depends(get_db)):
    salidas = db.query(Salida).order_by(Salida.creada_en.desc()).limit(50).all()
    return [{
        "id": s.id, "descripcion": s.descripcion, "personas": s.personas, "dias": s.dias,
        "tipo_emergencia": s.tipo_emergencia, "completo": s.plan.get("completo"),
        "creada_en": _como_utc(s.creada_en).isoformat(),
    } for s in salidas]


# ---------- Problema 5: partes comparables (y actualizan el P1) ----------

def parte_a_dict(p: Parte, matricula: str) -> dict:
    return {
        "id": p.id, "matricula": matricula, "sistema": p.sistema, "sintoma": p.sintoma,
        "accion": p.accion, "gravedad": p.gravedad, "resuelto": p.resuelto,
        "estado_resultante": p.estado_resultante, "autor": p.autor, "origen": p.origen,
        "texto_original": p.texto_original, "creado_en": _como_utc(p.creado_en).isoformat(),
    }


@app.get("/api/partes/opciones")
def opciones_partes():
    return {"sistemas": list(SISTEMAS), "gravedades": SIGNIFICADO_GRAVEDAD}


@app.post("/api/partes/interpretar")
def interpretar_parte(entrada: TextoParte, db: Session = Depends(get_db)):
    try:
        parte = extraer_parte(entrada.texto)
    except IAError as exc:
        return JSONResponse(status_code=503, content={"detail": str(exc), "modo_manual": True})

    datos = parte.model_dump()
    # Se comprueba que el vehículo existe: la IA no puede "crear" vehículos.
    vehiculo = (db.query(Vehiculo).filter(Vehiculo.matricula == parte.matricula).first()
                if parte.matricula else None)
    datos["vehiculo_encontrado"] = vehiculo is not None
    if parte.matricula and vehiculo is None:
        datos["dudas"].append(f"No existe ningún vehículo con matrícula {parte.matricula}")
    # El estado lo calcula la regla, no la IA.
    datos["estado_propuesto"] = (
        estado_desde_parte(parte.gravedad, bool(parte.resuelto)) if parte.gravedad else None
    )
    return datos


@app.post("/api/partes", status_code=201)
def guardar_parte(nuevo: ParteNuevo, db: Session = Depends(get_db)):
    matricula = nuevo.matricula.strip().upper()
    vehiculo = db.query(Vehiculo).filter(Vehiculo.matricula == matricula).first()
    if vehiculo is None:
        raise HTTPException(404, f"No existe ningún vehículo con matrícula {matricula}")

    estado = estado_desde_parte(nuevo.gravedad, nuevo.resuelto)
    parte = Parte(
        vehiculo_id=vehiculo.id, texto_original=nuevo.texto_original, sistema=nuevo.sistema,
        sintoma=nuevo.sintoma, accion=nuevo.accion, gravedad=nuevo.gravedad,
        resuelto=nuevo.resuelto, estado_resultante=estado, autor=nuevo.autor, origen=nuevo.origen,
    )
    db.add(parte)

    # El parte actualiza automáticamente el estado del vehículo (panel de flota).
    vehiculo.estado = estado
    vehiculo.nota_estado = "" if estado == "disponible" else f"{nuevo.sistema}: {nuevo.sintoma}"
    vehiculo.actualizado_por = nuevo.autor
    vehiculo.actualizado_en = ahora()
    db.commit()
    return {"parte": parte_a_dict(parte, vehiculo.matricula), "vehiculo": vehiculo_a_dict(vehiculo)}


@app.get("/api/partes")
def listar_partes(matricula: Optional[str] = None, sistema: Optional[str] = None,
                  db: Session = Depends(get_db)):
    q = db.query(Parte, Vehiculo.matricula).join(Vehiculo, Parte.vehiculo_id == Vehiculo.id)
    if matricula:
        q = q.filter(Vehiculo.matricula == matricula.strip().upper())
    if sistema:
        q = q.filter(Parte.sistema == sistema)
    filas = q.order_by(Parte.creado_en.desc(), Parte.id.desc()).limit(100).all()
    return [parte_a_dict(p, m) for p, m in filas]


# ---------- Web ----------
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="web")
