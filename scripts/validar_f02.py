"""Validación acotada: dos REC explícitos, una copia y dos ejecuciones."""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ingestion.engine import MotorIngesta
from src.ingestion.hashing import calcular_sha256

HASH_R01 = 'beef844ab81ea4b3e0de0301c99e7b0625a6c0fb4d65e929e6c9f9db47d3398e'
HASH_R02 = '5f3d8ebc3221555cece77e381a35f32bcbe7f529b2738b293a5ccad481abd1a6'
HASH_PARSER = 'af9419d7892884821d9e3f9a392924b9de055f0e122c625fbe5da9a6b48b25cd'
COMMIT = 'dec19fa786a4591b63cb44e12891a51461915557'


def main():
    argumentos = argparse.ArgumentParser()
    for nombre in ('r01', 'r02', 'parser'):
        argumentos.add_argument('--' + nombre, type=Path, required=True)
    opciones = argumentos.parse_args()
    for ruta, esperado in ((opciones.r01, HASH_R01), (opciones.r02, HASH_R02), (opciones.parser, HASH_PARSER)):
        if calcular_sha256(ruta) != esperado:
            raise ValueError(f'Hash inesperado: {ruta}')
    with tempfile.TemporaryDirectory(prefix='f02-validacion-') as carpeta:
        base = Path(carpeta)
        entrada = base / 'entrada'
        entrada.mkdir()
        shutil.copy2(opciones.r01, entrada / 'r01.rec')
        shutil.copy2(opciones.r01, entrada / 'copia.rec')
        shutil.copy2(opciones.r02, entrada / 'r02.rec')
        motor = MotorIngesta(entrada, base / 'salida', opciones.parser, COMMIT)
        primera = motor.ejecutar()
        assert (primera['descubiertos'], primera['unicos'], primera['duplicados'], primera['nuevas_extracciones']) == (3, 2, 1, 2)
        assert not primera['errores'] and not primera['conflictos']
        assert len(motor.manifiesto.registros) == 2 and all(r.estado == 'PROCESADO' for r in motor.manifiesto.registros.values())
        ruta_r02 = base / 'salida' / motor.manifiesto.registros[HASH_R02].ruta_json
        datos = json.loads(ruta_r02.read_text(encoding='utf-8'))
        assert datos['roundNumber'] == 1 and not datos.get('site') and not datos.get('matchFeedback')
        assert not any(equipo.get('won') for equipo in datos['teams'])
        hashes = {p.name: calcular_sha256(p) for p in (base / 'salida' / 'raw').glob('*.json')}
        motor = MotorIngesta(entrada, base / 'salida', opciones.parser, COMMIT)
        segunda = motor.ejecutar()
        assert (segunda['descubiertos'], segunda['unicos'], segunda['duplicados'], segunda['procesados_antes'], segunda['nuevas_extracciones']) == (3, 2, 1, 2, 0)
        assert not segunda['errores'] and not segunda['conflictos']
        assert hashes == {p.name: calcular_sha256(p) for p in (base / 'salida' / 'raw').glob('*.json')}
        assert calcular_sha256(opciones.r01) == HASH_R01 and calcular_sha256(opciones.r02) == HASH_R02
        manifiesto = json.loads((base / 'salida' / 'manifiesto.json').read_text(encoding='utf-8'))
        resumen_r02 = {'roundNumber': datos['roundNumber'], 'site': datos.get('site'), 'eventos': len(datos.get('matchFeedback') or []), 'ganadores': sum(bool(e.get('won')) for e in datos['teams'])}
        print(json.dumps({'primera': primera, 'segunda': segunda, 'manifiesto': manifiesto, 'r02': resumen_r02, 'r02_incompleta_conservada': True, 'json_sin_cambios': True, 'rec_originales_intactos': True, 'sha256_json': hashes}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
