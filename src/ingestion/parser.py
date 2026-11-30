"""Ejecución controlada de R6 Dissect para un único replay."""
import json
import os
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from .hashing import calcular_sha256
from .models import ReplayConHash, ResultadoParseo


def rechazar_constante_json(valor: str) -> None:
    """Rechaza constantes no admitidas por JSON, como NaN e Infinity."""
    raise ValueError(f"Valor JSON inválido: {valor}")


class ParserReplay:
    """Extrae JSON sin sobrescribir destinos ni modificar el replay."""

    def __init__(self, ruta_ejecutable: Path, directorio_salida: Path, tiempo_limite: int):
        self.ruta_ejecutable = Path(ruta_ejecutable).resolve()
        self.directorio_salida = Path(directorio_salida).resolve()
        if not self.ruta_ejecutable.is_file():
            raise FileNotFoundError(f"No existe el ejecutable: {self.ruta_ejecutable}")
        if tiempo_limite <= 0:
            raise ValueError("El tiempo límite debe ser positivo")
        self.tiempo_limite = tiempo_limite

    def procesar(self, replay: ReplayConHash) -> ResultadoParseo:
        inicio = time.monotonic()
        codigo = None
        temporal = None
        mensaje = None
        publicado = None
        try:
            if not re.fullmatch(r"[0-9a-f]{64}", replay.sha256):
                raise ValueError("SHA-256 inválido")
            origen = replay.replay.ruta_absoluta
            def comprobar_integridad() -> None:
                metadatos = origen.stat()
                modificado = datetime.fromtimestamp(metadatos.st_mtime, tz=timezone.utc)
                if metadatos.st_size != replay.replay.tamano_bytes or modificado != replay.replay.modificado_utc:
                    raise ValueError("Los metadatos del REC han cambiado")
                if calcular_sha256(origen) != replay.sha256:
                    raise ValueError("El hash del REC ha cambiado")
            comprobar_integridad()
            directorio = self.directorio_salida / "raw"
            directorio.mkdir(parents=True, exist_ok=True)
            destino = directorio / f"{replay.sha256}.json"
            if destino.exists():
                raise FileExistsError(f"Destino existente: {destino}")
            descriptor, nombre = tempfile.mkstemp(prefix=".extraccion-", suffix=".json", dir=directorio)
            os.close(descriptor)
            temporal = Path(nombre)
            temporal.unlink()
            proceso = subprocess.run([str(self.ruta_ejecutable), "--format", "json", "--output", str(temporal), str(origen)], capture_output=True, text=True, timeout=self.tiempo_limite, check=True)
            codigo = proceso.returncode
            with temporal.open("r", encoding="utf-8") as archivo:
                json.load(archivo, parse_constant=rechazar_constante_json)
            comprobar_integridad()
            os.link(temporal, destino)
            publicado = destino
        except subprocess.CalledProcessError as error:
            codigo = error.returncode
            mensaje = f"Error del parser ({codigo}): {error.stderr or error.stdout or error}"
        except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired) as error:
            mensaje = f"{type(error).__name__}: {error}"
        finally:
            if temporal is not None:
                try:
                    temporal.unlink(missing_ok=True)
                except OSError as error_limpieza:
                    aviso = f"Error al limpiar el temporal: {error_limpieza}"
                    mensaje = f"{mensaje}; {aviso}" if mensaje else aviso
        return ResultadoParseo(replay, publicado, publicado is not None, codigo, mensaje, time.monotonic() - inicio)
