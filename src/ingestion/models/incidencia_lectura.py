"""Incidencia de lectura de un replay."""

from dataclasses import dataclass

from .archivo_replay import ArchivoReplay


@dataclass(frozen=True)
class IncidenciaLectura:
    """Conserva el archivo y la excepción original para su diagnóstico."""

    replay: ArchivoReplay
    error: OSError
