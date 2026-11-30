"""Persistencia local de un manifiesto de un único escritor."""
import json
import os
import re
import tempfile
from dataclasses import asdict
from datetime import datetime
from pathlib import Path, PurePosixPath

from .models.registro_manifiesto import RegistroManifiesto


class ManifiestoIngesta:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.registros: dict[str, RegistroManifiesto] = {}
        if self.ruta.exists():
            self._cargar()

    def _cargar(self) -> None:
        try:
            with self.ruta.open(encoding="utf-8") as archivo:
                contenido = json.load(archivo)
            if set(contenido) != {"version", "registros"} or contenido["version"] != 1 or not isinstance(contenido["registros"], dict):
                raise ValueError("Esquema del manifiesto inválido")
            for clave, datos in contenido["registros"].items():
                registro = RegistroManifiesto(**datos)
                self._validar(registro)
                if clave != registro.sha256_rec:
                    raise ValueError("Clave del manifiesto inconsistente")
                self.registros[clave] = registro
        except (ValueError, TypeError, KeyError, UnicodeError) as error:
            raise ValueError(f"Manifiesto corrupto: {error}") from error

    @staticmethod
    def _validar(registro: RegistroManifiesto) -> None:
        if not isinstance(registro.ruta_rec, str) or not registro.ruta_rec:
            raise ValueError("Ruta del REC inválida")
        for valor in (registro.sha256_rec, registro.sha256_parser):
            if not isinstance(valor, str) or not re.fullmatch(r"[0-9a-f]{64}", valor):
                raise ValueError("Hash inválido")
        if registro.estado not in ("PROCESADO", "ERROR") or not isinstance(registro.commit_parser, str) or not registro.commit_parser:
            raise ValueError("Estado o commit inválido")
        fecha = datetime.fromisoformat(registro.fecha_utc)
        if fecha.utcoffset() is None or fecha.utcoffset().total_seconds() != 0:
            raise ValueError("Fecha no UTC")
        for ruta in (registro.ruta_rec, registro.ruta_json):
            if ruta is not None and (not isinstance(ruta, str) or not ruta or PurePosixPath(ruta).is_absolute() or '..' in PurePosixPath(ruta).parts):
                raise ValueError("Ruta relativa inválida")
        if registro.estado == "PROCESADO" and (not registro.ruta_json or not isinstance(registro.sha256_json, str) or not re.fullmatch(r"[0-9a-f]{64}", registro.sha256_json)):
            raise ValueError("JSON procesado sin ruta o hash")
        if registro.error is not None and not isinstance(registro.error, str):
            raise ValueError("Error inválido")

    def guardar(self, registro: RegistroManifiesto) -> None:
        self._validar(registro)
        nuevos = dict(self.registros)
        nuevos[registro.sha256_rec] = registro
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.ruta.parent, prefix=".manifiesto-", delete=False) as archivo:
                temporal = Path(archivo.name)
                json.dump({"version": 1, "registros": {k: asdict(v) for k, v in nuevos.items()}}, archivo, ensure_ascii=False, indent=2)
                archivo.write("\n")
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, self.ruta)
            self.registros = nuevos
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)
