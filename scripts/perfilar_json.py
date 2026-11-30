"""Resume estructura y tipos de los JSON sin publicar sus valores."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def perfilar(directorio: Path) -> dict:
    tipos = defaultdict(Counter)
    presencia = Counter()
    total = 0

    def recorrer(valor, ruta, vistos):
        tipo = type(valor).__name__
        tipos[ruta][tipo] += 1
        vistos.add(ruta)
        if isinstance(valor, dict):
            for clave, contenido in valor.items():
                recorrer(contenido, f'{ruta}.{clave}' if ruta else clave, vistos)
        elif isinstance(valor, list):
            for contenido in valor:
                recorrer(contenido, ruta + '[]', vistos)

    for ruta in sorted(directorio.glob('*.json')):
        with ruta.open(encoding='utf-8') as archivo:
            contenido = json.load(archivo)
        vistos = set()
        recorrer(contenido, '', vistos)
        presencia.update(vistos)
        total += 1
    return {'archivos': total, 'campos': {ruta: {'documentos_presentes': presencia[ruta], 'tipos': dict(sorted(valores.items()))} for ruta, valores in sorted(tipos.items()) if ruta}}


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument('directorio', type=Path)
    opciones = argumentos.parse_args()
    print(json.dumps(perfilar(opciones.directorio), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
