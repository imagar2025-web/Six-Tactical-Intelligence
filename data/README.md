# Datos y reproducción

## Fuente
Grabaciones competitivas REC obtenidas de recursos de competición Ubisoft/Liquipedia. La URL exacta de adquisición y los derechos de redistribución no están acreditados; obtener una copia autorizada. La ejecución histórica observó 108 REC y 52 contenidos únicos. No se incluyen archivos reales ni binarios.

## Preparar el parser y ejecutar la ingesta
En Linux/WSL con Go compatible, desde una ubicación externa al repositorio:

```bash
git clone https://github.com/Gipson62/r6-dissect.git
cd r6-dissect
git checkout dec19fa786a4591b63cb44e12891a51461915557
go mod verify
go build -mod=readonly -o /ruta/al/parser .
```

Desde la raíz de Six Tactical Intelligence, con Python 3.12 y rutas reales autorizadas:

```bash
python -m src.ingestion.engine --entrada /ruta/replays --salida /ruta/salida --parser /ruta/al/parser --commit-parser dec19fa786a4591b63cb44e12891a51461915557
```

La salida contiene `manifiesto.json` y `raw/<sha256_rec>.json`. Comprobar que no haya errores o conflictos. Consultar [ingesta](../docs/technical/02_ingesta.md) y [Bronze](../docs/technical/bronze_databricks.md). El hash del binario puede variar según el entorno de compilación; no inventar ni sustituir la identidad del parser. No desactivar protecciones del sistema.

## Databricks
1. Clonar en Git folders; seleccionar serverless, environment version 6.
2. Ejecutar [setup](../notebooks/00_setup.ipynb), catálogo `six_tactical_intelligence` y volumen `entrada_replays` o nombres autorizados.
3. Transferir manifiesto y raw al Volume.
4. Configurar el [Lakeflow Job](../docs/jobs/README.md) y ejecutar. La validación Bronze exige la R02 de referencia; otras muestras pueden no superar los controles históricos.
5. Ejecutar gobernanza y configurar el [dashboard](../docs/dashboard/README.md).

Las capturas y resultados corresponden a la muestra original, no a una ejecución nueva.
