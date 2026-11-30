"""Registro persistido de un contenido físico."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RegistroManifiesto:
    sha256_rec: str
    ruta_rec: str
    ruta_json: str | None
    sha256_json: str | None
    estado: str
    fecha_utc: str
    commit_parser: str
    sha256_parser: str
    error: str | None = None
