"""Casos de granularidad lógica, ejecutables cuando PySpark está disponible."""
import unittest

try:
    from pyspark.sql import SparkSession, functions as F
except ImportError:
    SparkSession = None


@unittest.skipUnless(SparkSession is not None, 'PySpark no está instalado')
class PruebasPartidasLogicas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = SparkSession.builder.master('local[1]').appName('prueba_silver').getOrCreate()
        from src.silver import consolidar_partidas
        cls.consolidar = staticmethod(consolidar_partidas)

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def test_identidades_ausentes_contradicciones_y_colisiones(self):
        esquema = ('matchID string, roundNumber int, overtimeRoundNumber int, '
                   'identidad_logica_conflictiva boolean, apto_resultados boolean, '
                   'apto_composiciones boolean, apto_mapa_zona boolean, '
                   'mapa_id string, mapa string, gameVersion string, codeVersion string')
        datos = [
            ('a', 0, 0, True, False, False, False, '1', 'A', 'v', 'c'),
            ('a', 0, 0, True, False, False, False, '2', 'B', 'v', 'c'),
            ('a', 1, 0, False, True, True, True, '1', 'A', 'v', 'c'),
            ('b', 1, 0, False, True, True, True, '1', 'A', 'v', 'c'),
            (None, 2, 0, False, False, False, False, '1', 'A', 'v', 'c'),
            (' ', 3, 0, False, False, False, False, '1', 'A', 'v', 'c'),
        ]
        resultado = {fila.matchID: fila for fila in self.consolidar(self.spark.createDataFrame(datos, esquema)).collect()}
        self.assertEqual(set(resultado), {'a', 'b'})
        self.assertEqual(resultado['a'].rondas_fisicas, 3)
        self.assertEqual(resultado['a'].rondas_logicas_distintas, 2)
        self.assertEqual(resultado['a'].rondas_con_colision, 2)
        self.assertEqual(resultado['a'].mapas_observados, ['A', 'B'])
        self.assertIsNone(resultado['a'].mapa)
        self.assertFalse(resultado['a'].mapa_consistente)
        self.assertIsNone(resultado['a'].cobertura_completa_acreditada)
        self.assertEqual(resultado['b'].rondas_fisicas, 1)
