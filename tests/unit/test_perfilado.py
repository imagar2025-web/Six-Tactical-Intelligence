import tempfile
import unittest
from pathlib import Path

from scripts.perfilar_json import perfilar


class PruebasPerfilado(unittest.TestCase):
    def test_campos_tipos_y_ausencias(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            (raiz / 'a.json').write_text('{"lista":[{"valor":1},{"valor":null}]}')
            (raiz / 'b.json').write_text('{"otro":true}')
            resultado = perfilar(raiz)
        self.assertEqual(resultado['archivos'], 2)
        self.assertEqual(resultado['campos']['lista[].valor']['documentos_presentes'], 1)
        self.assertEqual(resultado['campos']['lista[].valor']['tipos'], {'NoneType': 1, 'int': 1})


if __name__ == '__main__':
    unittest.main()
