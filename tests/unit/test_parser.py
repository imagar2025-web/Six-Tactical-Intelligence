import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.ingestion.discovery import descubrir_replays
from src.ingestion.deduplication import deduplicar_replays
from src.ingestion.parser import ParserReplay


class PruebasParser(unittest.TestCase):
    def test_flujo_y_conflicto(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            entrada = raiz / "entrada"
            entrada.mkdir()
            (entrada / "a.rec").write_bytes(b"contenido")
            (entrada / "b.rec").write_bytes(b"contenido")
            ejecutable = raiz / "parser.exe"
            ejecutable.touch()
            deduplicados = deduplicar_replays(descubrir_replays(entrada))
            self.assertEqual(len(deduplicados.unicos), 1)
            self.assertEqual(len(deduplicados.duplicados), 1)
            parser = ParserReplay(ejecutable, raiz / "salida", 10)
            def ejecutar(comando, **opciones):
                Path(comando[4]).write_text('{"ganador": null}', encoding="utf-8")
                return subprocess.CompletedProcess(comando, 0)
            with patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar) as llamada:
                resultado = parser.procesar(deduplicados.unicos[0])
            self.assertTrue(resultado.exitoso, resultado.error)
            self.assertEqual(llamada.call_count, 1)
            self.assertEqual(json.loads(resultado.ruta_json.read_text(encoding="utf-8")), {"ganador": None})
            self.assertEqual(resultado.ruta_json.name, deduplicados.unicos[0].sha256 + ".json")
            self.assertFalse(parser.procesar(deduplicados.unicos[0]).exitoso)
            self.assertEqual((entrada / "a.rec").read_bytes(), b"contenido")

    def test_errores(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            with self.assertRaises(FileNotFoundError):
                ParserReplay(raiz / "ausente", raiz, 1)
            ejecutable = raiz / "parser.exe"
            ejecutable.touch()
            with self.assertRaises(ValueError):
                ParserReplay(ejecutable, raiz, 0)
            entrada = raiz / "entrada"
            entrada.mkdir()
            (entrada / "a.rec").write_bytes(b"contenido")
            replay = deduplicar_replays(descubrir_replays(entrada)).unicos[0]
            parser = ParserReplay(ejecutable, raiz / "salida", 1)
            for error in (subprocess.TimeoutExpired("parser", 1), subprocess.CalledProcessError(2, "parser", stderr="fallo")):
                with patch("src.ingestion.parser.subprocess.run", side_effect=error):
                    self.assertFalse(parser.procesar(replay).exitoso)
            with patch("src.ingestion.parser.subprocess.run", return_value=subprocess.CompletedProcess([], 0)):
                self.assertFalse(parser.procesar(replay).exitoso)
            (entrada / "a.rec").write_bytes(b"cambio")
            self.assertFalse(parser.procesar(replay).exitoso)
            self.assertEqual(list((raiz / "salida" / "raw").iterdir()), [])

class PruebasAdicionalesParser(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.raiz = Path(self.temporal.name)
        self.entrada = self.raiz / "entrada"
        self.entrada.mkdir()
        self.rec = self.entrada / "a.rec"
        self.rec.write_bytes(b"original")
        ejecutable = self.raiz / "parser.exe"
        ejecutable.touch()
        self.parser = ParserReplay(ejecutable, self.raiz / "salida", 5)
        self.replay = deduplicar_replays(descubrir_replays(self.entrada)).unicos[0]

    def test_json_invalido_y_ausente_limpian_temporales(self):
        for contenido in (None, "{invalido", "NaN"):
            def ejecutar(comando, **opciones):
                if contenido is not None:
                    Path(comando[4]).write_text(contenido, encoding="utf-8")
                return subprocess.CompletedProcess(comando, 0)
            with self.subTest(contenido=contenido), patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar):
                resultado = self.parser.procesar(self.replay)
                self.assertFalse(resultado.exitoso)
                self.assertEqual(resultado.codigo_salida, 0)
                self.assertEqual(list((self.raiz / "salida" / "raw").iterdir()), [])

    def test_timeout_y_codigo_limpian_temporal_y_conservan_diagnostico(self):
        for excepcion in (subprocess.TimeoutExpired("parser", 5), subprocess.CalledProcessError(7, "parser", stderr="detalle")):
            def ejecutar(comando, **opciones):
                Path(comando[4]).write_text("parcial", encoding="utf-8")
                raise excepcion
            with self.subTest(error=type(excepcion).__name__), patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar):
                resultado = self.parser.procesar(self.replay)
                self.assertFalse(resultado.exitoso)
                self.assertIs(resultado.replay, self.replay)
                self.assertIsNone(resultado.ruta_json)
                self.assertEqual(resultado.codigo_salida, 7 if isinstance(excepcion, subprocess.CalledProcessError) else None)
                self.assertTrue(resultado.error)
                self.assertEqual(list((self.raiz / "salida" / "raw").iterdir()), [])

    def test_cambio_durante_proceso_impide_publicacion(self):
        def ejecutar(comando, **opciones):
            Path(comando[4]).write_text('{}', encoding="utf-8")
            self.rec.write_bytes(b"modificado")
            return subprocess.CompletedProcess(comando, 0)
        with patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar):
            resultado = self.parser.procesar(self.replay)
        self.assertFalse(resultado.exitoso)
        self.assertIn("cambiado", resultado.error)
        self.assertEqual(list((self.raiz / "salida" / "raw").iterdir()), [])

    def test_error_limpieza_conserva_error_original(self):
        def ejecutar(comando, **opciones):
            Path(comando[4]).write_text("parcial", encoding="utf-8")
            raise subprocess.CalledProcessError(7, comando, stderr="fallo original")

        unlink_original = Path.unlink
        def borrar(ruta, *args, **kwargs):
            if ruta.exists() and ruta.name.startswith(".extraccion-") and ruta.stat().st_size:
                raise PermissionError("limpieza denegada")
            return unlink_original(ruta, *args, **kwargs)

        with patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar), patch.object(Path, "unlink", borrar):
            resultado = self.parser.procesar(self.replay)
        self.assertFalse(resultado.exitoso)
        self.assertIn("fallo original", resultado.error)
        self.assertIn("limpieza denegada", resultado.error)

    def test_limpieza_fallida_conserva_publicacion(self):
        def ejecutar(comando, **opciones):
            Path(comando[4]).write_text('{}', encoding='utf-8')
            return subprocess.CompletedProcess(comando, 0)
        unlink_original = Path.unlink
        def borrar(ruta, *args, **kwargs):
            if ruta.exists() and ruta.name.startswith('.extraccion-') and ruta.stat().st_size:
                raise PermissionError('limpieza denegada')
            return unlink_original(ruta, *args, **kwargs)
        with patch('src.ingestion.parser.subprocess.run', side_effect=ejecutar), patch.object(Path, 'unlink', borrar):
            resultado = self.parser.procesar(self.replay)
        self.assertTrue(resultado.exitoso)
        self.assertTrue(resultado.ruta_json.exists())
        self.assertIn('limpieza denegada', resultado.error)

    def test_publicacion_y_conflicto_atomico(self):
        destino = self.raiz / "salida" / "raw" / (self.replay.sha256 + ".json")
        contenido = b'{"ganador":null, "site":null}\n'
        def ejecutar(comando, **opciones):
            self.assertEqual(comando[:4], [str(self.parser.ruta_ejecutable), "--format", "json", "--output"])
            self.assertEqual(comando[5], str(self.rec))
            self.assertNotIn("shell", opciones)
            Path(comando[4]).write_bytes(contenido)
            return subprocess.CompletedProcess(comando, 0)
        with patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar):
            resultado = self.parser.procesar(self.replay)
        self.assertTrue(resultado.exitoso, resultado.error)
        self.assertEqual(destino.read_bytes(), contenido)
        with patch("src.ingestion.parser.subprocess.run") as proceso:
            conflicto = self.parser.procesar(self.replay)
        self.assertFalse(conflicto.exitoso)
        proceso.assert_not_called()
        self.assertEqual(destino.read_bytes(), contenido)
        self.assertEqual(list(destino.parent.iterdir()), [destino])

    def test_carrera_destino_no_sobrescribe(self):
        destino = self.raiz / "salida" / "raw" / (self.replay.sha256 + ".json")
        def ejecutar(comando, **opciones):
            Path(comando[4]).write_text('{}', encoding="utf-8")
            destino.write_bytes(b'preexistente')
            return subprocess.CompletedProcess(comando, 0)
        with patch("src.ingestion.parser.subprocess.run", side_effect=ejecutar):
            resultado = self.parser.procesar(self.replay)
        self.assertFalse(resultado.exitoso)
        self.assertEqual(destino.read_bytes(), b'preexistente')
        self.assertEqual(list(destino.parent.iterdir()), [destino])
