# Bronze en Databricks: preparación y validación

## Resultado observado en Databricks

Las capturas de la ejecución muestran 52 JSON en el Volume, 52 registros en el manifiesto, 52 filas en cada tabla y 52 estados `PROCESADO`. La validación conservó R02 incompleta. El historial de ambas tablas muestra la misma secuencia: versión 0 `CREATE TABLE`; versión 1 `MERGE`, 52 filas de origen y 52 inserciones; versiones 2 y 3, 52 filas de origen y cero inserciones, actualizaciones y eliminaciones. Las versiones 0–2 corresponden al 28/11/2026 y la 3 al 29/11/2026. La repetición acredita idempotencia para esta entrada y ambas tablas, no atomicidad conjunta.

La captura `bronze-03-carga-repetida.png` corresponde a la ejecución del 29/11 y no a la primera inserción histórica. Las copias siguientes ocultan identificadores de workspace y personales; los originales se conservan localmente. Algunos originales ya estaban en el historial Git anterior.

![Configuración de objetos](../assets/screenshots/bronze-00-setup.png)

Figura BR-00. Ejecución de preparación y ruta del Volume.

![Objetos del catálogo](../assets/screenshots/bronze-01-objetos.png)

Figura BR-01. Esquemas, tablas Bronze y Volume en Catalog Explorer.

![Contenido del Volume](../assets/screenshots/bronze-02-volume.png)

Figura BR-02. Manifiesto y directorio `raw` transferidos.

![Carga repetida](../assets/screenshots/bronze-03-carga-repetida.png)

Figura BR-03. Carga del 29/11 con 52 registros verificados; no representa la primera inserción.

![Conteos Bronze](../assets/screenshots/bronze-04-conteos.png)

Figura BR-04a. Conteos del Volume, manifiesto y tablas.

![R02 en Bronze](../assets/screenshots/bronze-04-r02.png)

Figura BR-04b. Conservación de la muestra incompleta.

![Validación Bronze](../assets/screenshots/bronze-04-validacion.png)

Figura BR-04c. Finalización de controles e historial, con identificadores personales ocultos.

![Métricas del historial Delta](../assets/screenshots/bronze-05-incremental.png)

Figura BR-05. Versiones y métricas de ambas tablas.

La siguiente consulta auxiliar fue comunicada como ejecutada manualmente en Databricks. `DESCRIBE HISTORY` devuelve operaciones y `operationMetrics`; `getItem` extrae cada métrica del mapa. Los nulos de creación no equivalen a cero filas procesadas.

```python
from pyspark.sql import functions as F

catalogo = "six_tactical_intelligence"

for tabla in ["replays_raw", "manifiesto_ingesta"]:
    print(f"Historial Delta: {tabla}")

    historial = spark.sql(
        f"DESCRIBE HISTORY {catalogo}.bronze.{tabla}"
    )

    display(
        historial.select(
            "version",
            "timestamp",
            "operation",
            F.col("operationMetrics")
                .getItem("numSourceRows").alias("filas_origen"),
            F.col("operationMetrics")
                .getItem("numTargetRowsInserted").alias("insertadas"),
            F.col("operationMetrics")
                .getItem("numTargetRowsUpdated").alias("actualizadas"),
            F.col("operationMetrics")
                .getItem("numTargetRowsDeleted").alias("eliminadas")
        ).orderBy("version")
    )
```

Los apartados de preparación y capturas inferiores se conservan como contexto histórico anterior a esta ejecución.

## Alcance y arquitectura

La adquisición de grabaciones REC es manual. El motor local ejecuta procesamiento batch incremental y conserva en WSL el JSON original y el manifiesto; una transferencia manual deposita ambos en un Volume. Bronze conserva el contenido sin normalización semántica y registra la procedencia. Silver y Gold quedan fuera de este bloque.

```mermaid
flowchart LR
  A[Adquisición manual REC] --> B[Motor WSL]
  B --> C[JSON y manifiesto]
  C --> D[Managed Volume]
  D --> E[Bronze replays_raw]
  D --> F[Bronze manifiesto_ingesta]
```

Se comunicó la disponibilidad de Databricks Free Edition, GitHub conectado, catálogo Standard `six_tactical_intelligence` con almacenamiento predeterminado y esquemas `bronze`, `silver` y `gold`. La configuración del workspace no se ha verificado de forma independiente. En Unity Catalog, un Managed Volume utiliza almacenamiento administrado; Free Edition utiliza serverless y está sujeto a cuotas. Referencias: [Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations), [activos administrados](https://docs.databricks.com/aws/en/data-governance/unity-catalog/managed-versus-external) y [archivos en volúmenes](https://docs.databricks.com/aws/en/volumes/volume-files).

## Datos y tablas

La raíz del manifiesto tiene `version: 1` y un diccionario `registros`, indexado por SHA-256 del REC. Cada registro contiene `sha256_rec`, `ruta_rec`, `ruta_json`, `sha256_json`, `estado`, `fecha_utc`, `commit_parser`, `sha256_parser` y `error`. En el manifiesto local observado se verificaron 52 registros `PROCESADO` y 52 JSON. `ERROR` representa extracción local fallida y no requiere JSON.

| Tabla | Clave | Contenido |
| --- | --- | --- |
| `bronze.replays_raw` | `sha256_rec` | JSON original UTF-8, hash JSON, rutas, identidad del parser, fecha de extracción y fecha de ingesta Delta. |
| `bronze.manifiesto_ingesta` | `sha256_rec` | Estado de extracción local, error, hashes, rutas, identidad del parser y fecha de extracción. |

La existencia de una fila en `replays_raw` representa la ingesta Delta; `estado_extraccion` representa la extracción previa en WSL. El texto JSON se conserva sin transformación y su hash se calcula sobre sus bytes UTF-8. R02 se conserva aunque esté incompleta. El control valida rutas relativas, versión, claves repetidas, SHA-256, formato del commit, fechas UTC y sintaxis JSON antes de modificar filas.

Los registros idénticos se omiten. Se admite `ERROR → PROCESADO` cuando la ruta del REC y la identidad del parser coinciden y el JSON recuperado supera las comprobaciones. Otras diferencias causan conflicto y se conservan los datos existentes. Un único escritor secuencial es una condición de funcionamiento; no existe bloqueo para escritores simultáneos. Los dos `MERGE` son transacciones independientes: una interrupción entre ellos puede dejar un estado parcial. Tras resolver la causa, repetir la carga con los mismos archivos; las comprobaciones y `MERGE` idempotentes permiten completar el segundo paso. No se garantiza atomicidad conjunta ni se eliminan registros antiguos ausentes en una instantánea nueva.

## Procedimiento histórico de ejecución inicial

1. Conectar GitHub en Databricks mediante **Git folders** y localizar `notebooks/` en la carpeta clonada. Los cambios locales no confirmados ni enviados no aparecerán mediante Pull. Para esta primera ejecución, importar manualmente como notebooks los archivos `00_setup.ipynb`, `01_bronze.ipynb` y `05_validacion_bronze.ipynb` desde el árbol local, o sincronizarlos por el procedimiento autorizado del repositorio. No es necesario importar REC, ejecutables ni el entorno virtual.
2. Seleccionar cómputo serverless Python. Verificar permisos sobre el catálogo y el esquema, además de `READ VOLUME` y, para transferir, `WRITE VOLUME`.
3. Crear o comprobar el Managed Volume `six_tactical_intelligence.bronze.entrada_replays`. Ejecutar `00_setup` con widgets `catalogo=six_tactical_intelligence` y `volumen=entrada_replays`. El setup reutiliza objetos existentes. Si el catálogo no existe, su creación requiere privilegios; puede indicarse otro catálogo permitido mediante el widget.
4. En Catalog Explorer seleccionar el Volume, crear `raw` y cargar en él los 52 archivos de `<directorio-de-salida>/raw/`. Cargar `<directorio-de-salida>/manifiesto.json` en la raíz del Volume. Desde Windows, la distribución puede localizarse mediante la ruta de la distribución WSL correspondiente. La estructura esperada es `manifiesto.json` y `raw/<sha256_rec>.json`. La carga mediante interfaz se describe en [la documentación oficial](https://docs.databricks.com/aws/en/volumes/volume-files).
5. Abrir `01_bronze`, seleccionar los mismos widgets y ejecutar todas las celdas. La referencia inicial esperada es 52 registros y 52 JSON verificados; no constituye un resultado cloud observado. Los conflictos detienen la carga y deben investigarse sin borrar ni sobrescribir los destinos.
6. Abrir `05_validacion_bronze`, seleccionar los mismos widgets y ejecutar todas las celdas. Se verifican conteos, unicidad, correspondencia de manifiesto y tablas, hashes del Volume y del JSON almacenado, procedencia y conservación de R02. Se imprime el historial Delta. La comprobación de R02 exige la muestra de referencia.
7. Registrar los conteos de ambas tablas y el historial mostrado. Ejecutar de nuevo `01_bronze` con la misma entrada y repetir `05_validacion_bronze`. Comparar los conteos con los de la primera ejecución: deben permanecer iguales, sin duplicados; consultar también las métricas de inserción y actualización de las versiones de `DESCRIBE HISTORY`. El historial puede incluir operaciones sin cambios, por lo que el número de versiones no es por sí solo un conteo de duplicados.

Consultas equivalentes, con el catálogo predeterminado:

```sql
SELECT COUNT(*) AS filas, COUNT(DISTINCT sha256_rec) AS hashes FROM six_tactical_intelligence.bronze.replays_raw;
SELECT estado_extraccion, COUNT(*) AS filas FROM six_tactical_intelligence.bronze.manifiesto_ingesta GROUP BY estado_extraccion;
DESCRIBE HISTORY six_tactical_intelligence.bronze.replays_raw;
DESCRIBE HISTORY six_tactical_intelligence.bronze.manifiesto_ingesta;
```

## Compatibilidad y límites

El código usa Python estándar sobre la ruta absoluta del Volume, DataFrames creados a partir de listas pequeñas, vistas temporales de sesión y SQL Delta; no utiliza RDD, montajes heredados ni dependencias adicionales. La documentación de [limitaciones de serverless](https://docs.databricks.com/aws/en/compute/serverless/limitations) admite `createDataFrame` con un máximo de 128 MB por fila y advierte que Spark Connect aplaza parte de la resolución. La carga reúne los JSON en memoria del driver y es adecuada para la muestra reducida, no para una carga masiva. La ejecución observada acredita únicamente el entorno y la muestra descritos anteriormente.

La validación local registró 40 pruebas con Python 3.12.3 y comprobó los hashes y la estructura de los 52 JSON existentes. Una ejecución posterior en WSL superó las 40 sin omisiones; la captura Windows documentada en F02 corresponde a otra ejecución con una omisión. La comprobación de sintaxis no sustituye pruebas Spark. El enunciado DP-750 debe contrastarse para acreditar competencias; este bloque aporta evidencia potencial de ingesta, calidad, gobierno e incrementalidad.

## Plan histórico de capturas

Las evidencias incorporadas se describen en «Resultado observado en Databricks». La tabla siguiente conserva la planificación anterior.

| ID | Finalidad y procedimiento | Resultado esperado | Archivo |
| --- | --- | --- | --- |
| BR-01 | Catalog Explorer: catálogo, esquemas y Volume | Objetos visibles y Volume administrado | `bronze-01-objetos.png` |
| BR-02 | Volume: raíz y carpeta `raw` | Manifiesto y 52 JSON de referencia | `bronze-02-volume.png` |
| BR-03 | Ejecutar `01_bronze` | 52 registros y 52 JSON verificados | `bronze-03-primera.png` |
| BR-04 | Ejecutar `05_validacion_bronze` | Conteos, integridad y R02 correctos | `bronze-04-validacion.png` |
| BR-05 | Repetir carga y validación | Conteos sin duplicados; historial Delta | `bronze-05-incremental.png` |

## Código representativo y plan operativo de evidencias

[00_setup.ipynb](../../notebooks/00_setup.ipynb) valida los nombres configurados y crea o reutiliza los objetos de Unity Catalog. La salida es la ruta del Volume; los permisos y objetos reales requieren comprobación en el workspace.
```python
for esquema in ('bronze', 'silver', 'gold'):
    spark.sql(f'CREATE SCHEMA IF NOT EXISTS `{catalogo}`.`{esquema}`')
spark.sql(f'CREATE VOLUME IF NOT EXISTS `{catalogo}`.`bronze`.`{volumen}`')
```
[01_bronze.ipynb](../../notebooks/01_bronze.ipynb) lee el manifiesto y valida los JSON antes de crear las vistas de entrada. A continuación comprueba ambos destinos y aplica dos transacciones Delta independientes. El primer `MERGE` inserta únicamente claves nuevas:
```python
spark.sql(f'''MERGE INTO {tabla} d USING entrada_bronze_f02 e ON d.sha256_rec=e.sha256_rec WHEN NOT MATCHED THEN INSERT *''')
```
El segundo `MERGE` también admite la transición compatible de `ERROR` a `PROCESADO`. [05_validacion_bronze.ipynb](../../notebooks/05_validacion_bronze.ipynb) contrasta tablas, manifiesto y hashes; los resultados observados corresponden a la muestra documentada.

La tabla siguiente conserva el plan operativo anterior; las evidencias disponibles y sus nombres definitivos figuran al comienzo. Las competencias de gobierno, ingesta y calidad son provisionales.

| ID | Notebook o pantalla y celda o consulta | Resultado a comprobar | Archivo y ruta prevista | Documento | Estado |
| --- | --- | --- | --- | --- | --- |
| BR-01 | `00_setup`, celda Objetos de Unity Catalog y Catalog Explorer | Catálogo, esquemas y Volume visibles | `docs/assets/screenshots/bronze-01-objetos.png` | Este documento | Pendiente de ejecución |
| BR-02 | Catalog Explorer, raíz del Volume y `raw` | Manifiesto y archivos transferidos | `docs/assets/screenshots/bronze-02-volume.png` | Este documento | Pendiente de transferencia |
| BR-03 | `01_bronze`, celda Persistencia incremental | Resumen de primera carga y tablas | `docs/assets/screenshots/bronze-03-primera.png` | Este documento | Pendiente de ejecución |
| BR-04 | `05_validacion_bronze`, celdas de integridad y R02 | Conteos y controles completados | `docs/assets/screenshots/bronze-04-validacion.png` | Este documento | Pendiente de ejecución |
| BR-05 | Repetir `01` y `05`, celda Historial Delta | Conteos estables y métricas de ambas tablas | `docs/assets/screenshots/bronze-05-incremental.png` | Este documento | Pendiente de ejecución |
| BR-06 | Catalog Explorer, esquema de `replays_raw` | Esquema real de la tabla | `docs/assets/screenshots/bronze-06-esquema.png` | Este documento | Pendiente de ejecución |
