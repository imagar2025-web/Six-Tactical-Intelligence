"""Hash SHA-256 del contenido binario de un archivo."""

import hashlib
from pathlib import Path

TAMANO_BLOQUE = 1024 * 1024


def calcular_sha256(ruta: Path) -> str:
    """Lee bloques de 1 MiB; los errores de apertura o lectura se propagan."""
    resumen = hashlib.sha256()
    with Path(ruta).open("rb") as archivo:
        while bloque := archivo.read(TAMANO_BLOQUE):
            resumen.update(bloque)
    return resumen.hexdigest()
