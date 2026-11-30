"""Configuración de las rutas para la ingesta local de replays."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ConfiguracionIngesta:
    """Rutas de entrada y salida; la salida se crea solo al solicitarlo."""

    directorio_entrada: Path
    directorio_salida: Path

    def __post_init__(self) -> None:
        object.__setattr__(self, "directorio_entrada", Path(self.directorio_entrada).expanduser().resolve())
        object.__setattr__(self, "directorio_salida", Path(self.directorio_salida).expanduser().resolve())

    def validar(self) -> None:
        """Comprueba que la entrada existe y que la salida queda fuera de ella."""
        if not self.directorio_entrada.exists():
            raise FileNotFoundError(f"No existe el directorio de entrada: {self.directorio_entrada}")
        if not self.directorio_entrada.is_dir():
            raise NotADirectoryError(f"La entrada no es un directorio: {self.directorio_entrada}")
        if self.directorio_salida == self.directorio_entrada or self.directorio_entrada in self.directorio_salida.parents:
            raise ValueError("El directorio de salida debe estar fuera del directorio de entrada")

    def inicializar_salida(self) -> None:
        """Valida las rutas y crea el directorio de salida si no existe."""
        self.validar()
        self.directorio_salida.mkdir(parents=True, exist_ok=True)
