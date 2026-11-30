"""Contenido identificado de un replay descubierto."""

from dataclasses import dataclass

from .archivo_replay import ArchivoReplay


@dataclass(frozen=True)
class ReplayConHash:
    """Relaciona el archivo original con el hash de su contenido."""

    replay: ArchivoReplay
    sha256: str
