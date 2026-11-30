"""Verifica la validación local de entrada sin requerir Spark."""
import ast
import hashlib
import json
import tempfile
import unittest
from pathlib import Path


def cargar_funciones():
    ruta = Path(__file__).resolve().parents[2] / 'notebooks' / '01_bronze.ipynb'
    notebook = json.loads(ruta.read_text(encoding='utf-8'))
    fuente = '\n'.join(''.join(celda['source']) for celda in notebook['cells'] if celda['cell_type'] == 'code')
    arbol = ast.parse(fuente)
    nodos = []
    for nodo in arbol.body:
        if isinstance(nodo, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            nodos.append(nodo)
        elif isinstance(nodo, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'CAMPOS' for t in nodo.targets):
            nodos.append(nodo)
    entorno = {}
    exec(compile(ast.Module(body=nodos, type_ignores=[]), str(ruta), 'exec'), entorno)
    return entorno['cargar_entrada']


class PruebasEntradaBronze(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.base = Path(self.temporal.name)
        (self.base / 'raw').mkdir()
        self.clave = 'a' * 64
        self.contenido = b'{"ronda":1}'
        (self.base / 'raw' / f'{self.clave}.json').write_bytes(self.contenido)
        self.registro = {'sha256_rec': self.clave, 'ruta_rec': 'partida/ronda.rec', 'ruta_json': f'raw/{self.clave}.json', 'sha256_json': hashlib.sha256(self.contenido).hexdigest(), 'estado': 'PROCESADO', 'fecha_utc': '2026-01-01T00:00:00+00:00', 'commit_parser': 'b' * 40, 'sha256_parser': 'c' * 64, 'error': None}
        self.cargar = cargar_funciones()

    def escribir(self):
        (self.base / 'manifiesto.json').write_text(json.dumps({'version': 1, 'registros': {self.clave: self.registro}}), encoding='utf-8')

    def test_procesado_y_error_sin_json(self):
        self.escribir()
        filas, registros = self.cargar(self.base)
        self.assertEqual((len(filas), len(registros)), (1, 1))
        self.assertEqual(filas[0][-1].encode('utf-8'), self.contenido)
        self.registro.update(estado='ERROR', ruta_json=None, sha256_json=None, error='fallo')
        self.escribir()
        filas, registros = self.cargar(self.base)
        self.assertEqual((len(filas), len(registros)), (0, 1))
        self.assertEqual(registros[0][-2], 'ERROR')

    def test_conflictos_detienen_antes_de_publicar(self):
        for campo, valor in [('sha256_json', 'd' * 64), ('ruta_json', '../otro.json'), ('ruta_rec', '../origen.rec'), ('sha256_parser', 'invalido'), ('fecha_utc', '2026-01-01')]:
            with self.subTest(campo=campo):
                anterior = self.registro[campo]
                self.registro[campo] = valor
                self.escribir()
                with self.assertRaises(ValueError):
                    self.cargar(self.base)
                self.registro[campo] = anterior

    def test_clave_duplicada_se_rechaza(self):
        (self.base / 'manifiesto.json').write_text('{"version":1,"version":1,"registros":{}}')
        with self.assertRaisesRegex(ValueError, 'repetida'):
            self.cargar(self.base)
