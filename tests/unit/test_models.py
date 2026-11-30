import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.ingestion.models import ArchivoReplay


class PruebasArchivoReplay(unittest.TestCase):
    def test_normaliza_fecha_a_utc_y_es_inmutable(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "round.rec"
            replay = ArchivoReplay(ruta, Path("round.rec"), 10, datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=2))))
            self.assertEqual(replay.modificado_utc.tzinfo, timezone.utc)
            with self.assertRaises(FrozenInstanceError):
                replay.tamano_bytes = 11

    def test_rechaza_tamano_negativo(self):
        with tempfile.TemporaryDirectory() as temporal:
            with self.assertRaisesRegex(ValueError, "tamano_bytes"):
                ArchivoReplay(Path(temporal) / "round.rec", Path("round.rec"), -1, datetime.now(timezone.utc))

    def test_rechaza_rutas_invalidas(self):
        with tempfile.TemporaryDirectory() as temporal:
            with self.assertRaisesRegex(ValueError, "ruta_absoluta"):
                ArchivoReplay(Path("relative.rec"), Path("round.rec"), 1, datetime.now(timezone.utc))
            with self.assertRaisesRegex(ValueError, "ruta_relativa"):
                ArchivoReplay(Path(temporal) / "round.rec", Path(temporal) / "round.rec", 1, datetime.now(timezone.utc))

    def test_rechaza_fecha_sin_zona(self):
        with tempfile.TemporaryDirectory() as temporal:
            with self.assertRaisesRegex(ValueError, "zona horaria"):
                ArchivoReplay(Path(temporal) / "round.rec", Path("round.rec"), 1, datetime(2026, 1, 1))


if __name__ == "__main__":
    unittest.main()
