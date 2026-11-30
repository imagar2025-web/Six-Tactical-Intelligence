import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.ingestion.engine import MotorIngesta
from src.ingestion.manifest import ManifiestoIngesta
from src.ingestion.models.registro_manifiesto import RegistroManifiesto
from src.ingestion.models.resultado_parseo import ResultadoParseo


class PruebasMotor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.entrada = self.base / 'entrada'
        self.entrada.mkdir()
        (self.entrada / 'a.rec').write_bytes(b'a')
        (self.entrada / 'copia.rec').write_bytes(b'a')
        self.ejecutable = self.base / 'parser'
        self.ejecutable.write_bytes(b'parser')
        self.motor = MotorIngesta(self.entrada, self.base / 'salida', self.ejecutable, 'commit')

    def extraer(self, replay):
        destino = self.motor.salida / 'raw' / (replay.sha256 + '.json')
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text('{}', encoding='utf-8')
        return ResultadoParseo(replay, destino, True, 0, None, 0)

    def test_incremental_y_conflictos(self):
        with patch.object(self.motor.parser, 'procesar', side_effect=self.extraer):
            primera = self.motor.ejecutar()
            segunda = self.motor.ejecutar()
            self.assertEqual((primera['unicos'], primera['duplicados'], primera['nuevas_extracciones']), (1, 1, 1))
            self.assertEqual(segunda['procesados_antes'], 1)
            (self.entrada / 'nuevo.rec').write_bytes(b'b')
            self.assertEqual(self.motor.ejecutar()['nuevas_extracciones'], 1)
            registro = next(iter(self.motor.manifiesto.registros.values()))
            ruta = self.motor.salida / registro.ruta_json
            ruta.write_text('modificado')
            self.assertEqual(len(self.motor.ejecutar()['conflictos']), 1)
            ruta.unlink()
            self.assertEqual(self.motor.ejecutar()['nuevas_extracciones'], 1)
            otro = MotorIngesta(self.entrada, self.motor.salida, self.ejecutable, 'otro')
            self.assertEqual(len(otro.ejecutar()['conflictos']), 2)

    def test_error_reintento_y_huerfano(self):
        def fallo(replay):
            return ResultadoParseo(replay, None, False, 1, 'fallo', 0)
        with patch.object(self.motor.parser, 'procesar', side_effect=fallo):
            self.assertEqual(len(self.motor.ejecutar()['errores']), 1)
        with patch.object(self.motor.parser, 'procesar', side_effect=self.extraer):
            self.assertEqual(self.motor.ejecutar()['reintentos'], 1)
        registro = next(iter(self.motor.manifiesto.registros.values()))
        self.motor.manifiesto.registros.clear()
        self.assertEqual(len(self.motor.ejecutar()['conflictos']), 1)
        self.assertTrue((self.motor.salida / registro.ruta_json).exists())

    def test_manifiesto_corrupto_y_fallo_escritura(self):
        ruta = self.base / 'manifiesto.json'
        ruta.write_text('{')
        with self.assertRaises(ValueError):
            ManifiestoIngesta(ruta)
        ruta.unlink()
        manifiesto = ManifiestoIngesta(ruta)
        registro = RegistroManifiesto('a'*64, 'a.rec', None, None, 'ERROR', '2026-01-01T00:00:00+00:00', 'commit', 'b'*64, 'fallo')
        manifiesto.guardar(registro)
        previo = ruta.read_bytes()
        self.assertEqual(ManifiestoIngesta(ruta).registros[registro.sha256_rec], registro)
        with patch('src.ingestion.manifest.os.replace', side_effect=OSError('fallo')):
            with self.assertRaises(OSError):
                manifiesto.guardar(registro)
        self.assertEqual(ruta.read_bytes(), previo)
        self.assertEqual(json.loads(previo)['version'], 1)


if __name__ == '__main__':
    unittest.main()
