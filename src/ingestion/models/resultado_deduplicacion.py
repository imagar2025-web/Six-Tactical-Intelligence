"""Resultado de la deduplicación física."""

from dataclasses import dataclass

from .duplicado_fisico import DuplicadoFisico
from .incidencia_lectura import IncidenciaLectura
from .replay_con_hash import ReplayConHash


@dataclass(frozen=True)
class ResultadoDeduplicacion:
    """Partición explícita de las entradas, sin persistencia entre ejecuciones."""

    unicos: tuple[ReplayConHash, ...]
    duplicados: tuple[DuplicadoFisico, ...]
    incidencias: tuple[IncidenciaLectura, ...]
