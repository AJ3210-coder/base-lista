"""Tablas de la base de datos."""
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

ESTADOS_VEHICULO = ("disponible", "limitado", "taller")
TIPOS_VEHICULO = ("furgoneta", "todoterreno", "camion_ligero", "camion_pesado")


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def como_utc(fecha: datetime) -> datetime:
    # SQLite devuelve fechas sin zona horaria; las tratamos como UTC.
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


class Vehiculo(Base):
    __tablename__ = "vehiculos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    matricula: Mapped[str] = mapped_column(String(20), unique=True)  # ficticia
    tipo: Mapped[str] = mapped_column(String(30))
    capacidad_kg: Mapped[int] = mapped_column(Integer)
    plazas: Mapped[int] = mapped_column(Integer)
    km: Mapped[int] = mapped_column(Integer, default=0)
    estado: Mapped[str] = mapped_column(String(20), default="disponible")
    nota_estado: Mapped[str] = mapped_column(Text, default="")
    actualizado_por: Mapped[str] = mapped_column(String(60), default="")
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


class Material(Base):
    __tablename__ = "materiales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(80))
    unidad: Mapped[str] = mapped_column(String(20))
    stock: Mapped[int] = mapped_column(Integer, default=0)
    stock_minimo: Mapped[int] = mapped_column(Integer, default=0)
    peso_unitario_kg: Mapped[float] = mapped_column(Float, default=0.0)


class Salida(Base):
    __tablename__ = "salidas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    personas: Mapped[int] = mapped_column(Integer)
    dias: Mapped[int] = mapped_column(Integer)
    tipo_emergencia: Mapped[str] = mapped_column(String(30))
    plan: Mapped[dict] = mapped_column(JSON)
    confirmada: Mapped[bool] = mapped_column(Boolean, default=False)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)


class Parte(Base):
    """Parte de taller en formato fijo (problema 5)."""
    __tablename__ = "partes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehiculo_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id"))
    texto_original: Mapped[str] = mapped_column(Text, default="")  # lo que escribió el mecánico
    sistema: Mapped[str] = mapped_column(String(30))
    sintoma: Mapped[str] = mapped_column(Text)
    accion: Mapped[str] = mapped_column(Text, default="")
    gravedad: Mapped[str] = mapped_column(String(10))
    resuelto: Mapped[bool] = mapped_column(Boolean, default=False)
    estado_resultante: Mapped[str] = mapped_column(String(20))
    autor: Mapped[str] = mapped_column(String(60))
    origen: Mapped[str] = mapped_column(String(10), default="manual")  # "ia" o "manual"
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
