import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import patch

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.ingestion.deduplication import deduplicar_replays
from src.ingestion.discovery import descubrir_replays
from src.ingestion.models import ArchivoReplay
from src.ingestion.models.archivo_replay import ArchivoReplay as ArchivoReplayDirecto


class PruebasDeduplicacion(unittest.TestCase):
    def test_copias_distintos_nombres_y_mismo_nombre_con_distinto_contenido(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            contenidos = {"z.rec": b"igual", "a.rec": b"igual", "carpeta/a.rec": b"distinto", "vacio.rec": b""}
            for nombre, contenido in contenidos.items():
                ruta = raiz / nombre
                ruta.parent.mkdir(parents=True, exist_ok=True)
                ruta.write_bytes(contenido)
            antes = {nombre: ((raiz / nombre).read_bytes(), (raiz / nombre).stat().st_mtime_ns) for nombre in contenidos}
            replays = descubrir_replays(raiz)
            resultado = deduplicar_replays(reversed(replays))
            self.assertEqual(resultado, deduplicar_replays(replays))
            self.assertEqual(len(resultado.unicos), 3)
            self.assertEqual(len({item.sha256 for item in resultado.unicos}), 3)
            self.assertEqual(len(resultado.duplicados), 1)
            copia = resultado.duplicados[0]
            self.assertEqual(copia.referencia.replay.ruta_relativa, Path("a.rec"))
            self.assertEqual(copia.duplicado.replay.ruta_relativa, Path("z.rec"))
            self.assertEqual(copia.duplicado.sha256, copia.referencia.sha256)
            self.assertEqual(resultado.incidencias, ())
            self.assertEqual(antes, {nombre: ((raiz / nombre).read_bytes(), (raiz / nombre).stat().st_mtime_ns) for nombre in contenidos})
            self.assertIs(ArchivoReplay, ArchivoReplayDirecto)
            with self.assertRaises(FrozenInstanceError):
                copia.duplicado.sha256 = "otro"
            with self.assertRaises(FrozenInstanceError):
                resultado.unicos = ()

    def test_error_lectura_conserva_archivo_y_excepcion_sin_clasificarlo(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            (raiz / "a.rec").write_bytes(b"igual")
            (raiz / "b.rec").write_bytes(b"igual")
            replays = descubrir_replays(raiz)
            error = PermissionError("sin acceso")
            from src.ingestion.hashing import calcular_sha256

            def hash_con_error(ruta):
                if ruta.name == "a.rec":
                    raise error
                return calcular_sha256(ruta)

            with patch("src.ingestion.deduplication.calcular_sha256", side_effect=hash_con_error):
                resultado = deduplicar_replays(replays)
            self.assertEqual(len(resultado.unicos), 1)
            self.assertEqual(resultado.unicos[0].replay.ruta_relativa, Path("b.rec"))
            self.assertEqual(resultado.duplicados, ())
            self.assertEqual(resultado.incidencias[0].replay, replays[0])
            self.assertIs(resultado.incidencias[0].error, error)
            (raiz / "a.rec").unlink()
            resultado = deduplicar_replays(replays)
            self.assertIsInstance(resultado.incidencias[0].error, FileNotFoundError)


if __name__ == "__main__":
    unittest.main()
