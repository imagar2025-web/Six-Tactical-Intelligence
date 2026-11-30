"""Modelo de metadatos compartido por los componentes de ingesta."""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ArchivoReplay:
    """Metadatos de un REC, con ruta relativa a la entrada configurada."""

    ruta_absoluta: Path
    ruta_relativa: Path
    tamano_bytes: int
    modificado_utc: datetime

    def __post_init__(self) -> None:
        ruta_absoluta = Path(self.ruta_absoluta)
        ruta_relativa = Path(self.ruta_relativa)
        if not ruta_absoluta.is_absolute():
            raise ValueError("ruta_absoluta debe ser absoluta")
        if ruta_relativa.is_absolute():
            raise ValueError("ruta_relativa debe ser relativa")
        if self.tamano_bytes < 0:
            raise ValueError("tamano_bytes no puede ser negativo")
        if self.modificado_utc.tzinfo is None:
            raise ValueError("modificado_utc debe incluir zona horaria")
        object.__setattr__(self, "ruta_absoluta", ruta_absoluta)
        object.__setattr__(self, "ruta_relativa", ruta_relativa)
        object.__setattr__(self, "modificado_utc", self.modificado_utc.astimezone(timezone.utc))
