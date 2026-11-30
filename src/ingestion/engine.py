"""Coordinación secuencial e incremental de la ingesta local."""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from .deduplication import deduplicar_replays
from .discovery import descubrir_replays
from .hashing import calcular_sha256
from .manifest import ManifiestoIngesta
from .models.registro_manifiesto import RegistroManifiesto
from .parser import ParserReplay


class MotorIngesta:
    def __init__(self, entrada: Path, salida: Path, ejecutable: Path, commit_parser: str, tiempo_limite: int = 120):
        self.entrada = Path(entrada).resolve()
        self.salida = Path(salida).resolve()
        if self.salida == self.entrada or self.entrada in self.salida.parents:
            raise ValueError("La salida no puede estar dentro de la entrada")
        if not commit_parser:
            raise ValueError("Se requiere el commit del parser")
        self.commit_parser = commit_parser
        self.parser = ParserReplay(ejecutable, self.salida, tiempo_limite)
        self.sha256_parser = calcular_sha256(self.parser.ruta_ejecutable)
        self.manifiesto = ManifiestoIngesta(self.salida / "manifiesto.json")

    def ejecutar(self) -> dict:
        inicio = time.monotonic()
        descubiertos = descubrir_replays(self.entrada)
        deduplicados = deduplicar_replays(descubiertos)
        resumen = {"descubiertos": len(descubiertos), "unicos": len(deduplicados.unicos), "duplicados": len(deduplicados.duplicados), "procesados_antes": 0, "nuevas_extracciones": 0, "reintentos": 0, "errores": [], "conflictos": []}
        for incidencia in deduplicados.incidencias:
            resumen["errores"].append(f"{incidencia}")
        for replay in deduplicados.unicos:
            if calcular_sha256(self.parser.ruta_ejecutable) != self.sha256_parser:
                raise ValueError("El ejecutable del parser ha cambiado durante la ingesta")
            anterior = self.manifiesto.registros.get(replay.sha256)
            destino = self.salida / "raw" / f"{replay.sha256}.json"
            if anterior and (anterior.commit_parser != self.commit_parser or anterior.sha256_parser != self.sha256_parser):
                resumen["conflictos"].append(f"Parser incompatible: {replay.sha256}")
                continue
            if anterior and anterior.estado == "PROCESADO":
                if anterior.ruta_json != f"raw/{replay.sha256}.json":
                    resumen["conflictos"].append(f"Ruta registrada incompatible: {replay.sha256}")
                    continue
                if destino.exists() or destino.is_symlink():
                    try:
                        if destino.is_symlink() or calcular_sha256(destino) != anterior.sha256_json:
                            raise ValueError("JSON modificado o no regular")
                    except (OSError, ValueError) as error:
                        resumen["conflictos"].append(f"{destino}: {error}")
                        continue
                    resumen["procesados_antes"] += 1
                    continue
            if destino.exists() or destino.is_symlink():
                resumen["conflictos"].append(f"JSON existente no acreditado: {destino}")
                continue
            if anterior and anterior.estado == "ERROR":
                resumen["reintentos"] += 1
            resultado = self.parser.procesar(replay)
            if calcular_sha256(self.parser.ruta_ejecutable) != self.sha256_parser:
                raise ValueError("El ejecutable del parser ha cambiado; no se registra la extracción")
            fecha = datetime.now(timezone.utc).isoformat()
            if resultado.exitoso:
                try:
                    hash_json = calcular_sha256(resultado.ruta_json)
                except OSError as error:
                    resumen["errores"].append(f"JSON publicado sin registrar: {error}")
                    continue
                registro = RegistroManifiesto(replay.sha256, replay.replay.ruta_relativa.as_posix(), resultado.ruta_json.relative_to(self.salida).as_posix(), hash_json, "PROCESADO", fecha, self.commit_parser, self.sha256_parser, resultado.error)
                resumen["nuevas_extracciones"] += 1
            else:
                registro = RegistroManifiesto(replay.sha256, replay.replay.ruta_relativa.as_posix(), None, None, "ERROR", fecha, self.commit_parser, self.sha256_parser, resultado.error)
                resumen["errores"].append(f"{replay.sha256}: {resultado.error}")
            self.manifiesto.guardar(registro)
        resumen["duracion_segundos"] = time.monotonic() - inicio
        return resumen


def main() -> None:
    argumentos = argparse.ArgumentParser(description="Ingesta local de archivos REC")
    argumentos.add_argument("--entrada", required=True, type=Path)
    argumentos.add_argument("--salida", required=True, type=Path)
    argumentos.add_argument("--parser", required=True, type=Path)
    argumentos.add_argument("--commit-parser", required=True)
    argumentos.add_argument("--tiempo-limite", type=int, default=120)
    opciones = argumentos.parse_args()
    motor = MotorIngesta(opciones.entrada, opciones.salida, opciones.parser, opciones.commit_parser, opciones.tiempo_limite)
    resumen = motor.ejecutar()
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    if resumen["errores"] or resumen["conflictos"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
