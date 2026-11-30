"""Modelos públicos de la ingesta."""

from .archivo_replay import ArchivoReplay
from .duplicado_fisico import DuplicadoFisico
from .incidencia_lectura import IncidenciaLectura
from .replay_con_hash import ReplayConHash
from .resultado_deduplicacion import ResultadoDeduplicacion

__all__ = ["ArchivoReplay", "DuplicadoFisico", "IncidenciaLectura", "ReplayConHash", "ResultadoDeduplicacion"]

from .resultado_parseo import ResultadoParseo

__all__.append('ResultadoParseo')
