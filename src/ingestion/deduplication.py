"""Deduplicación física local, sin alterar los archivos de origen."""

from collections.abc import Iterable

from .hashing import calcular_sha256
from .models import ArchivoReplay, DuplicadoFisico, IncidenciaLectura, ReplayConHash, ResultadoDeduplicacion


def deduplicar_replays(replays: Iterable[ArchivoReplay]) -> ResultadoDeduplicacion:
    """Elige por hash la primera ruta relativa ordenada por casefold y después literal.

    La ruta absoluta desempata si se reciben entradas de distintas raíces. Una
    incidencia de lectura queda fuera de únicos y duplicados y conserva su causa.
    """
    ordenados = sorted(
        replays,
        key=lambda replay: (
            replay.ruta_relativa.as_posix().casefold(),
            replay.ruta_relativa.as_posix(),
            replay.ruta_absoluta.as_posix(),
        ),
    )
    referencias: dict[str, ReplayConHash] = {}
    duplicados: list[DuplicadoFisico] = []
    incidencias: list[IncidenciaLectura] = []
    for replay in ordenados:
        try:
            sha256 = calcular_sha256(replay.ruta_absoluta)
        except OSError as error:
            incidencias.append(IncidenciaLectura(replay, error))
            continue
        identificado = ReplayConHash(replay, sha256)
        if sha256 in referencias:
            duplicados.append(DuplicadoFisico(identificado, referencias[sha256]))
        else:
            referencias[sha256] = identificado
    return ResultadoDeduplicacion(tuple(referencias.values()), tuple(duplicados), tuple(incidencias))
