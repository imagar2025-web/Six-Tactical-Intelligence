"""Resultado de la extracción de un replay."""
from dataclasses import dataclass
from pathlib import Path
from .replay_con_hash import ReplayConHash

@dataclass(frozen=True)
class ResultadoParseo:
    replay: ReplayConHash
    ruta_json: Path | None
    exitoso: bool
    codigo_salida: int | None
    error: str | None
    duracion_segundos: float
