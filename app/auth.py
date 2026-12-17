"""Inicio de sesión de Base Lista: un usuario por puesto (jefatura, taller y almacén).

- Las contraseñas NO están en el código: se leen de las variables de entorno
  CLAVE_JEFATURA, CLAVE_TALLER y CLAVE_ALMACEN (.env en local, panel de Render).
  Un usuario sin su variable no puede entrar.
- Al entrar, el servidor guarda en una cookie HttpOnly un pase firmado con HMAC:
  «usuario|caduca|firma». JavaScript no puede leerlo y nadie puede falsificarlo
  sin la clave de firma (SECRETO_SESION; si falta, se crea una al arrancar y las
  sesiones se pierden al reiniciar el servidor).
- Solo se usa la librería estándar de Python: sin dependencias nuevas.
"""
import hashlib
import hmac
import os
import secrets
import time

from fastapi import Request

USUARIOS = ("jefatura", "taller", "almacen")
COOKIE = "base_lista_sesion"
DURACION_S = 12 * 3600  # un turno de trabajo
_SECRETO = (os.getenv("SECRETO_SESION") or secrets.token_hex(32)).encode()


def clave_de(usuario: str) -> str:
    """Contraseña configurada para el usuario, o cadena vacía si no la hay."""
    return os.getenv(f"CLAVE_{usuario.upper()}", "").strip()


def comprobar(usuario: str, clave: str) -> bool:
    esperada = clave_de(usuario) if usuario in USUARIOS else ""
    # compare_digest tarda lo mismo acierte o falle: no da pistas a quien prueba claves
    # strip: al copiar la clave del .env es fácil arrastrar un espacio o un salto de línea
    return bool(esperada) and hmac.compare_digest(clave.strip().encode(), esperada.encode())


# Frenar a quien prueba contraseñas: tras 5 fallos desde una misma IP, 5 minutos de espera.
# shortcut: se guarda en memoria (se pierde al reiniciar y no se comparte entre servidores); basta con un solo servidor.
MAX_FALLOS = 5
VENTANA_S = 300
_fallos: dict[str, list[float]] = {}


def bloqueado(ip: str, ahora: float | None = None) -> bool:
    ahora = ahora or time.time()
    _fallos[ip] = [t for t in _fallos.get(ip, []) if ahora - t < VENTANA_S]
    return len(_fallos[ip]) >= MAX_FALLOS


def apuntar_fallo(ip: str, ahora: float | None = None) -> None:
    _fallos.setdefault(ip, []).append(ahora or time.time())


def _firma(texto: str) -> str:
    return hmac.new(_SECRETO, texto.encode(), hashlib.sha256).hexdigest()


def crear_pase(usuario: str, ahora: float | None = None) -> str:
    caduca = int((ahora or time.time()) + DURACION_S)
    texto = f"{usuario}|{caduca}"
    return f"{texto}|{_firma(texto)}"


def leer_pase(pase: str | None, ahora: float | None = None) -> str | None:
    """Devuelve el usuario si el pase es auténtico y no ha caducado; si no, None."""
    try:
        usuario, caduca, firma = (pase or "").split("|")
        valido = hmac.compare_digest(firma, _firma(f"{usuario}|{caduca}"))
        vigente = int(caduca) > (ahora or time.time())
    except ValueError:
        return None
    return usuario if valido and vigente and usuario in USUARIOS else None


def usuario_de(request: Request) -> str | None:
    return leer_pase(request.cookies.get(COOKIE))


def ip_cliente(request: Request) -> str:
    """IP de quien llama. Detrás del proxy de Render va en X-Forwarded-For.

    Se usa la ÚLTIMA dirección de la cabecera: es la que añade el proxy de Render. La primera
    la puede escribir quien llama, y si se usara podría cambiarla en cada intento y saltarse el bloqueo.
    """
    cabecera = request.headers.get("x-forwarded-for", "")
    ips = [i.strip() for i in cabecera.split(",") if i.strip()]
    if ips:
        return ips[-1]
    return request.client.host if request.client else "?"


def es_https(request: Request) -> bool:
    # Render atiende por HTTPS y pasa la petición al servidor indicándolo en esta cabecera
    return request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
