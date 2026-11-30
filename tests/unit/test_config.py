import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.ingestion.config import ConfiguracionIngesta


class PruebasConfiguracionIngesta(unittest.TestCase):
    def test_valida_y_crea_salida_solo_al_solicitarlo(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "input"
            origen.mkdir()
            salida = raiz / "out" / "bronze"
            configuracion = ConfiguracionIngesta(origen, salida)
            self.assertFalse(salida.exists())
            configuracion.validar()
            self.assertFalse(salida.exists())
            configuracion.inicializar_salida()
            self.assertTrue(salida.is_dir())
            with self.assertRaises(FrozenInstanceError):
                configuracion.directorio_salida = raiz / "other"

    def test_rechaza_entrada_inexistente_y_salida_dentro(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            with self.assertRaises(FileNotFoundError):
                ConfiguracionIngesta(raiz / "missing", raiz / "out").validar()
            origen = raiz / "input"
            origen.mkdir()
            with self.assertRaises(ValueError):
                ConfiguracionIngesta(origen, origen / "output").inicializar_salida()

    def test_rechaza_entrada_que_es_archivo(self):
        with tempfile.TemporaryDirectory() as temporal:
            archivo_entrada = Path(temporal) / "input.rec"
            archivo_entrada.touch()
            with self.assertRaises(NotADirectoryError):
                ConfiguracionIngesta(archivo_entrada, Path(temporal) / "output").validar()

    def test_rechaza_salida_igual_a_entrada(self):
        with tempfile.TemporaryDirectory() as temporal:
            origen = Path(temporal) / "input"
            origen.mkdir()
            with self.assertRaises(ValueError):
                ConfiguracionIngesta(origen, origen).validar()

    def test_inicializacion_idempotente(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen, salida = raiz / "input", raiz / "output"
            origen.mkdir()
            configuracion = ConfiguracionIngesta(origen, salida)
            configuracion.inicializar_salida()
            configuracion.inicializar_salida()
            self.assertTrue(salida.is_dir())


if __name__ == "__main__":
    unittest.main()
