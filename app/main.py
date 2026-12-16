"""API de Base Lista y servidor de la web."""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import alertas, auth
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

# ---------- Inicio de sesión ----------
# Sin sesión solo se puede usar la portada: la web estática, las cifras de Inicio y entrar/salir.
API_PUBLICA = {"/api/resumen", "/api/login", "/api/logout", "/api/sesion"}


@app.middleware("http")
async def exigir_sesion(request: Request, call_next):
    ruta = request.url.path
    if ruta.startswith("/api/") and ruta not in API_PUBLICA and not auth.usuario_de(request):
        return JSONResponse(status_code=401, content={"detail": "Inicia sesión para usar esta parte de la web"})
    return await call_next(request)


class Credenciales(BaseModel):
    usuario: str = Field(..., max_length=20)
    clave: str = Field(..., max_length=200)


@app.post("/api/login")
def login(datos: Credenciales, request: Request, response: Response):
    # Detrás del proxy de Render todas las peticiones llegan de la misma IP: la real va en X-Forwarded-For
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
    if auth.bloqueado(ip):
        raise HTTPException(429, "Demasiados intentos. Espera unos minutos y vuelve a probar")
    if datos.usuario in auth.USUARIOS and not auth.clave_de(datos.usuario):
        # No es un fallo de quien escribe: falta configurar el servidor (.env o panel de Render)
        raise HTTPException(503, f"El puesto «{datos.usuario}» aún no tiene contraseña en el servidor "
                                 f"(falta CLAVE_{datos.usuario.upper()} en .env o en Render → Environment)")
    if not auth.comprobar(datos.usuario, datos.clave):
        auth.apuntar_fallo(ip)
        raise HTTPException(401, "Usuario o contraseña incorrectos")
    response.set_cookie(
        auth.COOKIE, auth.crear_pase(datos.usuario), max_age=auth.DURACION_S,
        httponly=True, samesite="lax", secure=auth.es_https(request),
    )
    return {"usuario": datos.usuario}


@app.post("/api/logout")
def logout(response: Response):
    response.delete_cookie(auth.COOKIE)
    return {"ok": True}


@app.get("/api/sesion")
def sesion(request: Request):
    usuario = auth.usuario_de(request)
    if not usuario:
        raise HTTPException(401, "Sin sesión")
    return {"usuario": usuario}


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


class EntradaMaterial(BaseModel):
    cantidad: int = Field(..., gt=0, le=1_000_000)
    autor: str = Field(..., min_length=2, max_length=60)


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


def consumo_30_dias(db: Session) -> dict[str, int]:
    """Lo cargado por material en las salidas confirmadas de los últimos 30 días."""
    desde = ahora() - timedelta(days=alertas.DIAS_CONSUMO)
    consumo: dict[str, int] = {}
    # shortcut: se usa la fecha de creación (no hay columna de fecha de confirmación y añadirla
    # exige migrar PostgreSQL) y se filtra en Python; si hay miles de salidas, filtrar en SQL.
    for s in db.query(Salida).filter(Salida.confirmada.is_(True)).all():
        if _como_utc(s.creada_en) >= desde:
            for linea in s.plan.get("lineas", []):
                consumo[linea["codigo"]] = consumo.get(linea["codigo"], 0) + linea["a_cargar"]
    return consumo


def material_con_dias(m: Material, consumo: dict[str, int]) -> dict:
    return {**material_a_dict(m), "dias_restantes": alertas.dias_restantes(m.stock, consumo.get(m.codigo, 0))}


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
    consumo = consumo_30_dias(db)
    return [material_con_dias(m, consumo) for m in db.query(Material).order_by(Material.nombre).all()]


@app.post("/api/materiales/{material_id}/entrada")
def reponer_material(material_id: int, entrada: EntradaMaterial, db: Session = Depends(get_db)):
    m = db.get(Material, material_id)
    if m is None:
        raise HTTPException(404, "Material no encontrado")
    m.stock += entrada.cantidad
    db.commit()
    return material_con_dias(m, consumo_30_dias(db))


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
        "confirmada": s.confirmada, "creada_en": _como_utc(s.creada_en).isoformat(),
    } for s in salidas]


@app.post("/api/salidas/{salida_id}/confirmar")
def confirmar_salida(salida_id: int, db: Session = Depends(get_db)):
    s = db.get(Salida, salida_id)
    if s is None:
        raise HTTPException(404, "Salida no encontrada")
    if s.confirmada:
        raise HTTPException(409, f"La salida n.º {salida_id} ya estaba confirmada")
    materiales = {m.codigo: m for m in db.query(Material).all()}
    cargas = [(materiales.get(l["codigo"]), l) for l in s.plan.get("lineas", []) if l["a_cargar"] > 0]
    # Se vuelve a mirar el stock actual: desde que se guardó el plan pudo salir otra salida
    for m, l in cargas:
        if m is None or m.stock < l["a_cargar"]:
            quedan = m.stock if m else 0
            raise HTTPException(409, f"ya no hay bastante {l['nombre']}: quedan {quedan} {l['unidad']} "
                                     f"y la salida necesita {l['a_cargar']}")
    for m, l in cargas:
        m.stock -= l["a_cargar"]
    s.confirmada = True
    db.commit()
    return {"salida": {"id": salida_id, "confirmada": True},
            "materiales_bajo_minimo": [m.nombre for m, _ in cargas if m.stock < m.stock_minimo]}


# ---------- Problema 2: adelantarse a las averías ----------

@app.get("/api/alertas")
def ver_alertas(db: Session = Depends(get_db)):
    hoy = ahora()
    consumo = consumo_30_dias(db)
    stock = []
    for m in db.query(Material).order_by(Material.nombre).all():
        dias = alertas.dias_restantes(m.stock, consumo.get(m.codigo, 0))
        if alertas.hay_que_avisar_stock(m.stock, m.stock_minimo, dias):
            stock.append({"codigo": m.codigo, "nombre": m.nombre, "stock": m.stock,
                          "stock_minimo": m.stock_minimo, "dias_restantes": dias})
    # shortcut: se leen todos los partes y la regla filtra los 60 días; con miles de partes, filtrar en SQL.
    partes = [{"vehiculo_id": p.vehiculo_id, "matricula": mat, "sistema": p.sistema, "creado_en": p.creado_en}
              for p, mat in db.query(Parte, Vehiculo.matricula).join(Vehiculo, Parte.vehiculo_id == Vehiculo.id).all()]
    en_taller = [{"id": v.id, "matricula": v.matricula, "estado": v.estado, "actualizado_en": v.actualizado_en}
                 for v in db.query(Vehiculo).filter(Vehiculo.estado == "taller").all()]
    return {"stock": stock,
            "mantenimiento": alertas.averias_repetidas(partes, hoy) + alertas.inmovilizados(en_taller, hoy)}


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
