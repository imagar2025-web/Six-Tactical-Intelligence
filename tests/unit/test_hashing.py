import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.ingestion.hashing import TAMANO_BLOQUE, calcular_sha256


class PruebasHashing(unittest.TestCase):
    def test_contenidos_vacio_conocido_y_mayor_que_un_bloque(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "archivo.rec"
            for contenido in (b"", b"abc", b"a" * (TAMANO_BLOQUE + 17)):
                ruta.write_bytes(contenido)
                self.assertEqual(calcular_sha256(ruta), hashlib.sha256(contenido).hexdigest())

    def test_errores_de_apertura_y_lectura_se_propagan(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "ausente.rec"
            with self.assertRaises(FileNotFoundError):
                calcular_sha256(ruta)
            with patch.object(Path, "open", side_effect=PermissionError("sin acceso")):
                with self.assertRaises(PermissionError):
                    calcular_sha256(ruta)


class PruebasLecturaBloques(unittest.TestCase):
    def test_error_en_segundo_bloque_se_propaga(self):
        from unittest.mock import MagicMock
        archivo = MagicMock()
        archivo.__enter__.return_value.read.side_effect = [b"primer bloque", OSError("error de lectura")]
        with patch.object(Path, "open", return_value=archivo):
            with self.assertRaisesRegex(OSError, "error de lectura"):
                calcular_sha256(Path("replay.rec"))
        self.assertEqual(archivo.__enter__.return_value.read.call_count, 2)


if __name__ == "__main__":
    unittest.main()
