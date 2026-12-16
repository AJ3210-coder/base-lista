"""Conexión a la base de datos.

En local se usa SQLite (archivo base_lista.db). En Render se usa PostgreSQL
a través de la variable de entorno DATABASE_URL, porque el disco del plan
gratuito de Render se borra en cada reinicio y los datos se perderían.
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def _normalizar_url(url: str) -> str:
    # Render entrega "postgres://..." y SQLAlchemy necesita el driver explícito.
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


DATABASE_URL = _normalizar_url(os.getenv("DATABASE_URL", "sqlite:///./base_lista.db"))

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
