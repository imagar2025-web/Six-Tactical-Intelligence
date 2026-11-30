"""Relación entre una copia física y su referencia."""

from dataclasses import dataclass

from .replay_con_hash import ReplayConHash


@dataclass(frozen=True)
class DuplicadoFisico:
    """Conserva ambos archivos y el hash que comparten."""

    duplicado: ReplayConHash
    referencia: ReplayConHash
