"""Descubrimiento de archivos REC sin modificar su contenido."""

from datetime import datetime, timezone
from pathlib import Path
from stat import S_ISREG

from .models import ArchivoReplay


class ErrorDescubrimiento(OSError):
    """Error de acceso durante el descubrimiento, con su causa original."""


def descubrir_replays(directorio_entrada: Path) -> list[ArchivoReplay]:
    """Devuelve metadatos de los REC, ordenados por ruta, sin leer su contenido."""
    raiz = Path(directorio_entrada).expanduser().resolve()
    if not raiz.exists():
        raise FileNotFoundError(f"No existe el directorio de entrada: {raiz}")
    if not raiz.is_dir():
        raise NotADirectoryError(f"La entrada no es un directorio: {raiz}")

    resultados: list[ArchivoReplay] = []

    def error_recorrido(error: OSError) -> None:
        ruta_error = Path(error.filename) if error.filename else raiz
        raise ErrorDescubrimiento(f"No se puede recorrer {ruta_error}: {error.strerror or error}") from error

    for directorio, nombres_directorios, nombres_archivos in raiz.walk(
        top_down=True, on_error=error_recorrido, follow_symlinks=False
    ):
        # Path.walk no sigue enlaces; también se excluyen junctions en Windows.
        for nombre in tuple(nombres_directorios):
            directorio_hijo = directorio / nombre
            try:
                if directorio_hijo.is_symlink() or directorio_hijo.is_junction():
                    nombres_directorios.remove(nombre)
            except OSError as error:
                raise ErrorDescubrimiento(
                    f"No se pueden inspeccionar los enlaces de {directorio_hijo}: {error.strerror or error}"
                ) from error

        for nombre in nombres_archivos:
            ruta = directorio / nombre
            if ruta.suffix.casefold() != ".rec":
                continue
            try:
                if ruta.is_symlink() or ruta.is_junction():
                    continue
            except OSError as error:
                raise ErrorDescubrimiento(
                    f"No se pueden inspeccionar los enlaces de {ruta}: {error.strerror or error}"
                ) from error
            try:
                metadatos = ruta.stat(follow_symlinks=False)
                if not S_ISREG(metadatos.st_mode):
                    continue
                resultados.append(
                    ArchivoReplay(
                        ruta_absoluta=ruta,
                        ruta_relativa=ruta.relative_to(raiz),
                        tamano_bytes=metadatos.st_size,
                        modificado_utc=datetime.fromtimestamp(metadatos.st_mtime, tz=timezone.utc),
                    )
                )
            except OSError as error:
                raise ErrorDescubrimiento(
                    f"No se pueden leer los metadatos de {ruta}: {error.strerror or error}"
                ) from error

    return sorted(
        resultados,
        key=lambda replay: (replay.ruta_relativa.as_posix().casefold(), replay.ruta_relativa.as_posix()),
    )
