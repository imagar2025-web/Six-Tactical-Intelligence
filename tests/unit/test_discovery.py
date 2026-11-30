import sys
import tempfile
import unittest
from datetime import timezone
from pathlib import Path
from unittest.mock import patch

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.ingestion.discovery import ErrorDescubrimiento, descubrir_replays


class PruebasDescubrimiento(unittest.TestCase):
    def test_encuentra_rec_anidados_y_metadatos_sin_distinguir_mayusculas(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            esperados = [raiz / "one.rec", raiz / "nested" / "two.REC", raiz / "nested" / "deep" / "three.rEc"]
            for indice, ruta in enumerate(esperados):
                ruta.parent.mkdir(parents=True, exist_ok=True)
                ruta.write_bytes(bytes([indice]) * (indice + 2))
            (raiz / "ignore.txt").write_text("x", encoding="utf-8")
            (raiz / "ignore.rec.txt").write_text("x", encoding="utf-8")

            encontrados = descubrir_replays(raiz)

            self.assertEqual([elemento.ruta_absoluta for elemento in encontrados], sorted(esperados, key=lambda p: p.relative_to(raiz).as_posix()))
            self.assertEqual([elemento.ruta_relativa for elemento in encontrados], [p.relative_to(raiz) for p in sorted(esperados, key=lambda p: p.relative_to(raiz).as_posix())])
            self.assertEqual(
                {elemento.ruta_relativa.as_posix(): elemento.tamano_bytes for elemento in encontrados},
                {"one.rec": 2, "nested/two.REC": 3, "nested/deep/three.rEc": 4},
            )
            self.assertTrue(all(elemento.modificado_utc.tzinfo == timezone.utc for elemento in encontrados))

    def test_directorio_vacio_devuelve_lista_vacia(self):
        with tempfile.TemporaryDirectory() as temporal:
            self.assertEqual(descubrir_replays(Path(temporal)), [])

    def test_entrada_inexistente_o_archivo_produce_error(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            with self.assertRaises(FileNotFoundError):
                descubrir_replays(raiz / "missing")
            ruta_archivo = raiz / "file.rec"
            ruta_archivo.touch()
            with self.assertRaises(NotADirectoryError):
                descubrir_replays(ruta_archivo)

    def test_orden_determinista(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            for nombre in ("zeta.rec", "Alpha.REC", "nested/Beta.Rec"):
                ruta = raiz / nombre
                ruta.parent.mkdir(parents=True, exist_ok=True)
                ruta.touch()
            esperados = ["Alpha.REC", "nested/Beta.Rec", "zeta.rec"]
            self.assertEqual([p.ruta_relativa.as_posix() for p in descubrir_replays(raiz)], esperados)
            self.assertEqual([p.ruta_relativa.as_posix() for p in descubrir_replays(raiz)], esperados)

    def test_empate_casefold_usa_orden_original(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal).resolve()
            nombres = ["a.rec", "A.rec"]

            def recorrido_simulado(ruta, *, top_down=True, on_error=None, follow_symlinks=False):
                yield ruta, [], nombres

            def stat_simulado(ruta, *, follow_symlinks=True):
                from types import SimpleNamespace
                from stat import S_IFREG
                return SimpleNamespace(st_mode=S_IFREG, st_size=1 if ruta.name == "A.rec" else 2, st_mtime=1.0)

            with patch.object(Path, "walk", recorrido_simulado), patch.object(Path, "is_symlink", return_value=False), patch.object(Path, "is_junction", return_value=False), patch.object(Path, "is_dir", return_value=True), patch.object(Path, "stat", stat_simulado):
                encontrados = descubrir_replays(raiz)
            self.assertEqual([elemento.ruta_relativa.as_posix() for elemento in encontrados], ["A.rec", "a.rec"])
            self.assertEqual({elemento.ruta_relativa.as_posix(): elemento.tamano_bytes for elemento in encontrados}, {"A.rec": 1, "a.rec": 2})

    def test_descubrimiento_no_modifica_origen(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            replay = raiz / "keep.rec"
            replay.write_bytes(b"source")
            antes = (replay.read_bytes(), replay.stat().st_mtime_ns)
            descubrir_replays(raiz)
            self.assertEqual((replay.read_bytes(), replay.stat().st_mtime_ns), antes)

    def test_error_de_recorrido_indica_ruta(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)

            def recorrido_con_error(ruta, *, top_down=True, on_error=None, follow_symlinks=False):
                error = PermissionError("denied")
                error.filename = str(ruta / "blocked")
                on_error(error)
                yield from ()

            with patch.object(Path, "walk", recorrido_con_error):
                with self.assertRaisesRegex(ErrorDescubrimiento, "blocked"):
                    descubrir_replays(raiz)

    def test_error_de_metadatos_indica_ruta_y_causa(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            replay = raiz / "bad.rec"
            replay.touch()
            stat_original = Path.stat

            def stat_con_error(ruta, *, follow_symlinks=True):
                if ruta == replay:
                    raise PermissionError("denied")
                return stat_original(ruta, follow_symlinks=follow_symlinks)

            with patch.object(Path, "is_symlink", return_value=False), patch.object(Path, "is_junction", return_value=False), patch.object(Path, "stat", stat_con_error):
                with self.assertRaisesRegex(ErrorDescubrimiento, "metadatos.*bad.rec") as excepcion:
                    descubrir_replays(raiz)
            self.assertIsInstance(excepcion.exception.__cause__, PermissionError)

    def test_excluye_directorios_junction(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal).resolve()

            def recorrido_simulado(ruta, *, top_down=True, on_error=None, follow_symlinks=False):
                yield ruta, ["junction"], []

            def es_junction(ruta):
                return ruta.name == "junction"

            with patch.object(Path, "walk", recorrido_simulado), patch.object(Path, "is_symlink", return_value=False), patch.object(Path, "is_junction", es_junction):
                self.assertEqual(descubrir_replays(raiz), [])

    def test_omite_enlaces_simbolicos_si_se_permiten(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            archivo_real = raiz / "real.rec"
            archivo_real.write_bytes(b"original")
            alias = raiz / "alias.REC"
            try:
                alias.symlink_to(archivo_real)
            except (OSError, NotImplementedError):
                self.skipTest("No se pueden crear enlaces simbólicos en este entorno")
            self.assertEqual([elemento.ruta_relativa for elemento in descubrir_replays(raiz)], [Path("real.rec")])


if __name__ == "__main__":
    unittest.main()
