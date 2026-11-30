# Silver: normalización y calidad

## Transformación corregida comunicada sin persistencia

La ejecución Spark comunicada utilizó las funciones de transformación sobre Bronze sin modificar tablas. Se comunicaron 52 metadatos por replay, 9 partidas lógicas, 52 rondas, 104 participaciones de equipo, 520 de jugador, 578 eventos y 47 incidencias. La comprobación de granularidad y correspondencia finalizó correctamente según el resultado comunicado. La tabla Silver corregida todavía no se ha migrado ni persistido y no se dispone de captura de esta ejecución.

| Prefijo | Mapa | Físicas | Lógicas | Resultados | Composiciones | Mapa-zona |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| cb0be808 | BankY10 | 11 | 11 | 11 | 10 | 11 |
| ac3266fd | KafeDostoyevskyY10 | 9 | 9 | 9 | 8 | 9 |
| 9ce63b21 | KafeDostoyevskyY10 | 8 | 8 | 8 | 6 | 8 |
| 92664003 | NighthavenLabsY10 | 8 | 8 | 7 | 7 | 7 |
| 049f6381 | BankY10 | 8 | 8 | 8 | 6 | 8 |
| 4fb3e6d2 | NighthavenLabsY10 | 3 | 3 | 3 | 3 | 3 |
| 38a101db | BankY10 | 2 | 2 | 1 | 1 | 1 |
| d3a70c70 | FortressY10 | 2 | 2 | 2 | 2 | 2 |
| 9686e0a2 | NighthavenLabsY10 | 1 | 1 | 0 | 0 | 0 |

Las columnas de aptitud indican rondas aptas; los totales comunicados son 49, 43 y 49 respectivamente. Todos los mapas figuraban consistentes y `cobertura_completa_acreditada` era nula. El indicador de campo ausente se denomina ahora `rondas_sin_dato_prorroga`; no identifica rondas sin prórroga.

## Estado observado y cambio de granularidad

La ejecución anterior en Databricks produjo 52 filas físicas llamadas `partidas`, 52 rondas, 104 participaciones de equipo, 520 de jugador, 578 eventos y 47 incidencias. Los análisis comunicados identificaron nueve `matchID`, cuatro mapas y seis nombres de equipo observados; las participaciones no son equipos ni jugadores únicos. La nueva implementación local separa `metadatos_partida_replay` por `sha256_rec` y `partidas` por `matchID` válido. No se ha ejecutado ni validado en Databricks. Los apartados inferiores anteriores a T03 son históricos cuando describen la antigua granularidad o la ejecución como pendiente.

![Carga Silver anterior](../assets/screenshots/silver-01-carga.png)

Figura S-01. Ejecución de la versión física anterior.

![Conteos Silver anteriores](../assets/screenshots/silver-02-conteos.png)

Figura S-02. Conteos de las entidades antes de la corrección semántica.

![Incidencias Silver](../assets/screenshots/silver-03-calidad.png)

Figura S-03. Incidencias observadas por regla.

![R02, colisión e historial](../assets/screenshots/silver-04-validacion.png)

Figura S-04. R02, caso sintético e historial; no acredita una segunda ejecución.

### Migración manual controlada

La tabla histórica `silver.partidas` está indexada por replay. Antes de usar el notebook corregido, detener escritores y consumidores; verificar permisos, esquema, clave única `sha256_rec`, conteos, versiones e historial mediante `DESCRIBE DETAIL`, `DESCRIBE HISTORY` y consultas de claves. Confirmar que `metadatos_partida_replay` no existe. Registrar nombres de objetos y referencias dependientes. No continuar si ambas tablas existen con contenidos o esquemas desconocidos.

Si las precondiciones se cumplen, renombrar manualmente la tabla física dentro del mismo esquema:

```sql
ALTER TABLE six_tactical_intelligence.silver.partidas
RENAME TO six_tactical_intelligence.silver.metadatos_partida_replay;
```

Consultar [ALTER TABLE de Databricks](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-table) para permisos y restricciones aplicables. Comparar `DESCRIBE DETAIL`, historial, esquema, claves y conteos antes y después; detenerse ante discrepancias. La ejecución habitual rechaza el esquema antiguo antes de escribir y crea `partidas` lógica solo después del renombrado. Si el destino físico ya existe y `partidas` no existe, comprobar identidad y contenido en vez de repetir el renombrado. Si `partidas` ya existe con el esquema lógico esperado, comprobar ambas tablas y continuar con la ejecución habitual. No ejecutar el renombrado de nuevo.

Recuperación: sin escritores, si aún no se ha creado la nueva `partidas`, revertir el nombre manualmente tras comprobar objetos y dependencias. Si ya existe la nueva tabla, detener la recuperación y conservar ambas tablas e historial; diseñar una recuperación específica sin eliminaciones automáticas. Si el entorno impide verificar una migración segura, conservar la tabla antigua y diseñar una alternativa aditiva `partidas_logicas` antes de ejecutarla. No se ha ejecutado ninguna migración en esta tarea.

Una vez migrada y verificada, ejecutar `02_silver` y `06_validacion_silver` en ese orden. Comprobar claves, correspondencia bidireccional con Bronze, partidas lógicas, incidencias, R02 e historial. Para comprobar incrementalidad, conservar un estado previo verificable de cada tabla, repetir ambos notebooks con Bronze idéntico y comparar conteos y contenido en ambos sentidos (`EXCEPT ALL`), además de `DESCRIBE HISTORY` y sus métricas `numSourceRows`, `numTargetRowsInserted`, `numTargetRowsUpdated` y `numTargetRowsDeleted`. Las actualizaciones físicas de `MERGE` no implican necesariamente cambios de contenido. Esta repetición Silver no está acreditada.

### Aptitudes y calidad observadas

| Aptitud | Aptas | No aptas | Total |
| --- | ---: | ---: | ---: |
| Resultados | 49 | 3 | 52 |
| Composiciones | 43 | 9 | 52 |
| Mapa y zona | 49 | 3 | 52 |

Las aptitudes comunicadas limitan cada métrica: resultados requiere identidad, ganador, perdedor, roles y marcadores coherentes; composiciones añade participantes y operadores; mapa-zona exige mapa y zona. `won=false` no implica derrota válida sin `apto_resultados`: una ronda incompleta puede presentar dos valores falsos. R02 se conserva y queda excluida de las métricas no aptas.

La validación mostró DQ-006: 3 y DQ-007: 6 críticas; DQ-008: 1, DQ-009: 2, DQ-010: 2 y EVENTO_INCOHERENTE: 33 advertencias. Son 47 incidencias, no 47 rondas distintas. Los tiempos negativos detectados por la regla pueden corresponder a una convención del parser; su significado no se ha confirmado y la regla no se ha cambiado.

### Contrato Gold

Gold deberá utilizar identidad lógica fiable, rondas y participaciones físicas, y la aptitud específica de cada métrica. Las composiciones serán independientes del orden, con cinco operadores válidos y distintos, separando ataque y defensa, mapa y emplazamiento. Se indicarán observaciones, victorias y derrotas válidas, denominador de win rate, tamaño de muestra y exclusiones. No se inferirá el resultado final de partidas incompletas ni se presentarán muestras pequeñas como recomendaciones concluyentes. Las vistas Gold actuales requieren adaptación y no constituyen los marts definitivos.

### Distribución y cobertura de la muestra anterior

Los resultados siguientes fueron comunicados como consultas manuales; los prefijos identifican registros observados, no partidas fusionadas ni cobertura completa.

| Prefijo `matchID` | Mapa | Rondas | Números observados |
| --- | --- | ---: | --- |
| cb0be808 | BankY10 | 11 | 1–11 |
| ac3266fd | KafeDostoyevskyY10 | 9 | 0–8 |
| 92664003 | NighthavenLabsY10 | 8 | 0–7 |
| 9ce63b21 | KafeDostoyevskyY10 | 8 | 0–7 |
| 049f6381 | BankY10 | 8 | 0–7 |
| 4fb3e6d2 | NighthavenLabsY10 | 3 | 7–9 |
| d3a70c70 | FortressY10 | 2 | 0–1 |
| 38a101db | BankY10 | 2 | 0–1 |
| 9686e0a2 | NighthavenLabsY10 | 1 | 0 |

Por mapa se comunicaron Bank: 21 rondas y tres identificadores; Kafe Dostoyevsky: 17 y dos; Nighthaven Labs: 12 y tres; Fortress: dos y uno. No se impone una longitud fija ni se normaliza el origen cero o uno. La posible continuidad entre `92664003` y `4fb3e6d2` es una hipótesis: coinciden los equipos y mapa comunicados, el marcador 5–2 aparece al final observado de uno y al inicio del otro, y existe solapamiento en la ronda 7. Se mantienen separados. Los marcadores máximos observados no acreditan resultados finales.

| Prefijo | Equipos en orden | Máximos observados |
| --- | --- | --- |
| 049f6381 | REBELLION – TYLOO | 7–1 |
| 38a101db | CAG by VARREL – FNATIC | 1–0 |
| 4fb3e6d2 | REBELLION – TYLOO | 7–3 |
| 92664003 | REBELLION – TYLOO | 5–2 |
| 9686e0a2 | REBELLION – TYLOO | 0–0 |
| 9ce63b21 | FNATIC – MIBR LOS | 7–1 |
| ac3266fd | ALULA CLUB – REBELLION | 2–7 |
| cb0be808 | CAG by VARREL – FNATIC | 5–7 |
| d3a70c70 | FNATIC – MIBR LOS | 2–0 |

### Consultas exploratorias comunicadas

La primera consulta es histórica: se ejecutó antes de migrar, cuando `partidas` tenía una fila por replay. Devolvió 52 registros físicos, nueve `matchID` distintos y 52 replays únicos.

```sql
SELECT
    COUNT(*) AS registros_fisicos,
    COUNT(DISTINCT matchID) AS partidas_unicas,
    COUNT(DISTINCT sha256_rec) AS replays_unicos
FROM six_tactical_intelligence.silver.partidas;
```

Las consultas de agrupación siguientes fueron comunicadas como ejecutadas sobre la versión anterior; no se han ejecutado de nuevo en esta tarea.

```sql
SELECT
    matchID,
    mapa,
    COUNT(*) AS rondas_registradas,
    MIN(roundNumber) AS primera_ronda,
    MAX(roundNumber) AS ultima_ronda,
    SORT_ARRAY(COLLECT_SET(roundNumber)) AS numeros_ronda
FROM six_tactical_intelligence.silver.rondas
GROUP BY matchID, mapa
ORDER BY rondas_registradas DESC;
```

```sql
SELECT
    sha256_rec,
    teamIndex,
    COUNT(*) AS jugadores
FROM six_tactical_intelligence.silver.jugadores_ronda
GROUP BY sha256_rec, teamIndex
HAVING COUNT(*) <> 5;
```

```sql
SELECT
    matchID,
    roundNumber,
    overtimeRoundNumber,
    COUNT(*) AS registros
FROM six_tactical_intelligence.silver.rondas
GROUP BY matchID, roundNumber, overtimeRoundNumber
HAVING COUNT(*) > 1;
```

Las dos últimas consultas devolvieron cero filas en la muestra comunicada; ninguna cantidad constituye una restricción universal.

```sql
SELECT
    r.matchID,
    r.mapa,
    e.name AS equipo,
    COUNT(*) AS rondas_observadas,
    MIN(e.startingScore) AS marcador_inicial_minimo,
    MAX(e.score) AS marcador_maximo_observado,
    COUNT_IF(e.won = TRUE) AS rondas_ganadas,
    COUNT_IF(e.won = FALSE) AS rondas_perdidas,
    COUNT_IF(r.apto_resultados = FALSE) AS rondas_no_aptas
FROM six_tactical_intelligence.silver.rondas r
JOIN six_tactical_intelligence.silver.equipos_ronda e
    ON r.sha256_rec = e.sha256_rec
GROUP BY r.matchID, r.mapa, e.name
ORDER BY r.matchID, equipo;
```

La consulta original anterior no filtra aptitud y sus victorias y derrotas no son métricas definitivas. La versión siguiente corrige ese filtro; **no se ha ejecutado**:

```sql
SELECT r.matchID, r.mapa, e.name AS equipo,
       COUNT(*) AS rondas_aptas,
       COUNT_IF(e.won = TRUE) AS victorias,
       COUNT_IF(e.won = FALSE) AS derrotas
FROM six_tactical_intelligence.silver.rondas r
JOIN six_tactical_intelligence.silver.equipos_ronda e
    ON r.sha256_rec = e.sha256_rec
WHERE r.apto_resultados = TRUE
GROUP BY r.matchID, r.mapa, e.name;
```

```sql
SELECT
    COUNT(*) AS total_rondas,
    COUNT_IF(apto_resultados) AS aptas_resultados,
    COUNT_IF(NOT apto_resultados) AS no_aptas_resultados,
    COUNT_IF(apto_composiciones) AS aptas_composiciones,
    COUNT_IF(NOT apto_composiciones) AS no_aptas_composiciones,
    COUNT_IF(apto_mapa_zona) AS aptas_mapa_zona,
    COUNT_IF(NOT apto_mapa_zona) AS no_aptas_mapa_zona
FROM six_tactical_intelligence.silver.rondas;
```

La última consulta comunicada produjo las aptitudes indicadas anteriormente. Para una futura comparación de historial, la siguiente consulta auxiliar **no ejecutada** muestra las métricas para cada entidad:

```python
from pyspark.sql import functions as F

catalogo = 'six_tactical_intelligence'
for tabla in ('metadatos_partida_replay', 'partidas', 'rondas', 'equipos_ronda',
              'jugadores_ronda', 'eventos', 'incidencias_calidad'):
    historial = spark.sql(f'DESCRIBE HISTORY `{catalogo}`.`silver`.`{tabla}`')
    display(historial.select(
        'version', 'timestamp', 'operation',
        F.col('operationMetrics').getItem('numSourceRows').alias('origen'),
        F.col('operationMetrics').getItem('numTargetRowsInserted').alias('insertadas'),
        F.col('operationMetrics').getItem('numTargetRowsUpdated').alias('actualizadas'),
        F.col('operationMetrics').getItem('numTargetRowsDeleted').alias('eliminadas'),
    ).orderBy('version'))
```

### Diccionario de campos

Los tipos corresponden al esquema explícito de [02_silver.ipynb](../../notebooks/02_silver.ipynb). Salvo el hash técnico, los nombres son campos del JSON; pueden ser nulos. El significado detallado del parser no se ha contrastado en esta tarea y se indica como no confirmado cuando excede el uso que muestra el código.

| Campo y tipo | Entidad y origen | Significado y uso comprobables |
| --- | --- | --- |
| `matchID` string | Raíz JSON; replay y ronda | Identificador de partida de origen; vacío o nulo no produce partida lógica. No acredita continuidad competitiva. |
| `roundNumber`, `overtimeRoundNumber` int | Raíz; ronda | Números de ronda y prórroga declarados; cero es válido. Su convención exacta no está confirmada. |
| `sha256_rec` string | Manifiesto/Bronze; todas las entidades físicas | Hash de bytes del REC, clave física y enlace a Bronze. |
| `teamIndex` int | `players[]`; jugador por ronda | Índice de equipo referenciado; se contrasta con `indice_equipo`. Puede faltar o no corresponder. |
| `indice_equipo`, `indice_jugador` int | Posición `teams[]`, `players[]` | Índices obtenidos mediante `posexplode`, únicos solo dentro del replay. |
| `source_player_id`, `profileID` string | `players[].id`, `players[].profileID` | Identificadores de origen, conservados como texto; no acreditan identidad global de una persona. |
| `operador_id` string | `players[].operator.id` | Identificador de operador observado; nulo, vacío o `0` se considera no válido para composición. |
| `role` string | `teams[].role` | Lado declarado; los controles esperan un `Attack` y un `Defense`. |
| `won` boolean | `teams[].won` | Indicador de victoria declarado; un falso solo es derrota analítica si la ronda es apta. |
| `score`, `startingScore` int | `teams[]` | Marcador declarado y marcador inicial; se comparan con `won`. Los máximos no acreditan resultado final. |
| `site` string | Raíz; ronda | Zona declarada; puede faltar, y es necesaria para aptitud mapa-zona. |
| `spawn`, `startingRoom` string | `players[]` | Valores textuales de aparición y sala inicial; semántica detallada no confirmada. |
| `winCondition` string | `teams[]` | Condición de victoria declarada; se conserva sin deducir causas ausentes. |
| `timeInSeconds`, `elapsedSeconds` int | `matchFeedback[]` | Valores temporales del evento; los negativos activan advertencia, pero su convención no está confirmada. |
| `phase` string | `matchFeedback[]` | Fase textual declarada; su enumeración y significado completo no están confirmados. |

La consolidación conserva arreglos ordenados de mapas y versiones observados. Solo expone `mapa` o `mapa_id` cuando existe un único valor y ninguna ronda carece de él; ante discrepancias conserva los valores y deja el representante nulo. La cobertura completa permanece desconocida. La cuenta de rondas lógicas distintas excluye claves incompletas; las rondas físicas y las colisiones siguen visibles.

### Reglas implementadas

Las condiciones literales están en [02_silver.ipynb](../../notebooks/02_silver.ipynb), en la lista `reglas`; el siguiente fragmento es representativo:

```python
        ('DQ-006', 'CRITICA', (F.col('ganadores') != 1) | (F.col('perdedores') != 1)),
```

| Código | Campos o resumen y condición de incidencia | Gravedad | Consecuencia y aptitud |
| --- | --- | --- | --- |
| DQ-002 | `matchID` nulo o vacío | Crítica | Sin identidad lógica; todas las aptitudes falsas. |
| DQ-003 | `roundNumber` o `overtimeRoundNumber` nulo | Crítica | Clave incompleta; todas falsas. |
| INC-006 | Clave candidata compartida por más de un replay | Crítica | Se conservan ambos; todas falsas. |
| DQ-004 | Número de equipos distinto de dos | Crítica | Resultados y aptitudes derivadas falsas. |
| DQ-005 | Número de equipos distinto de dos o alguno sin cinco jugadores | Crítica | Composiciones no aptas. |
| DQ-006 | Ganadores o perdedores explícitos distintos de uno | Crítica | Resultados y aptitudes derivadas falsas. |
| DQ-007 | Número de equipos distinto de dos o faltan cinco operadores válidos distintos | Crítica | Composiciones no aptas. |
| DQ-008 | `site` nulo o vacío | Advertencia | Mapa-zona no apta. |
| DQ-009 | `matchFeedback` ausente o vacío | Advertencia | No invalida por sí sola las aptitudes. |
| DQ-010 | `source_player_id` repetido en la ronda | Advertencia | No invalida por sí sola las aptitudes. |
| EVENTO_INCOHERENTE | Tipo de evento ausente o tiempo negativo | Advertencia | No invalida por sí sola las aptitudes; significado temporal pendiente. |
| DQ-011 | Marcador o `won` ausente o inconsistente con `startingScore` | Crítica | Resultados y aptitudes derivadas falsas. |
| ROLES_INVALIDOS | No existe exactamente un ataque y una defensa | Crítica | Resultados y aptitudes derivadas falsas. |
| INTEGRIDAD_EQUIPO | Jugador referencia equipo inexistente o nulo | Crítica | Composiciones no aptas. |
| PARTICIPACION_NO_UNICA | Faltan cinco nombres distintos por equipo | Crítica | Composiciones no aptas. |

DQ-001 se controla como sintaxis en Bronze; DQ-013 mediante hash y unicidad física. DQ-012 no se infiere automáticamente a partir de rutas. Las incidencias no destruyen los registros originales.

## Descripción histórica de la versión anterior

Silver transforma los JSON conservados en Bronze en entidades tabulares y registra incidencias sin borrar la fuente. La adquisición es manual y la ejecución es batch incremental. La ejecución Spark en Databricks permanece pendiente; los resultados locales de Bronze no acreditan el funcionamiento de Silver.

```mermaid
flowchart LR
 B[Bronze replays_raw] --> P[from_json y posexplode]
 P --> T[Partidas, rondas, equipos, jugadores y eventos]
 T --> Q[Calidad e identidad lógica]
 Q --> I[Incidencias y aptitudes]
 I --> G[Contrato futuro Gold]
```

## Granularidad y diccionario

Las claves primarias técnicas incluyen `sha256_rec`: no se consolida una ronda por similitud. Una partida física representa los metadatos de partida observados en una extracción, no una partida lógica deduplicada.

| Entidad | Clave física | Campos principales |
| --- | --- | --- |
| `partidas` | `sha256_rec` | `matchID`, versiones, fecha textual, `mapa_id`, `mapa` |
| `rondas` | `sha256_rec` | clave lógica candidata, mapa, zona, cantidad de eventos, conflicto y aptitudes |
| `equipos_ronda` | hash, `indice_equipo` | nombre, lado, ganador, marcador inicial y final, condición de victoria |
| `jugadores_ronda` | hash, `indice_jugador` | identificadores de origen como texto, username, índice de equipo, operador, spawn y sala inicial |
| `eventos` | hash, `indice_evento` | tipo, participantes textuales, tiempos, fase, operador, arma e indicadores disponibles |
| `incidencias_calidad` | hash, `regla` | entidad, gravedad y regla; hash enlaza a Bronze |

Los IDs de origen se leen como texto para evitar desbordamiento de enteros firmados. Ni `source_player_id`, ni `profileID`, ni `username` se consideran identificadores globales. Se conserva el índice de extracción de jugadores y eventos. La clave candidata de ronda es `(matchID, roundNumber, overtimeRoundNumber)`; si aparece en más de un contenido físico, se conservan todos y se marcan `INC-006`. Una participación candidata se delimita por ronda, equipo y username, pero sus claves técnicas permanecen físicas. Las rutas no se utilizan para inferir partido o torneo (INC-005).

## Transformaciones y calidad

`from_json` utiliza un esquema explícito y `posexplode` conserva índices. Las agregaciones y joins nativos calculan ganadores, roles, jugadores y colisiones; no se usan UDF. El perfil observado contiene 52 JSON, 85 rutas, equipos y jugadores en todos ellos y `site` en 51. Los resultados del perfil no garantizan que una extracción futura conserve el mismo esquema.

| Regla | Severidad | Control y tratamiento |
| --- | --- | --- |
| DQ-001 | Técnica | Sintaxis JSON comprobada previamente en Bronze; no se repite como incidencia Silver. |
| DQ-002, DQ-003 | Crítica | Falta identificador de partida o número de ronda/prórroga. Cero es válido. |
| INC-006 | Crítica | Más de un hash comparte la clave lógica candidata; se excluyen todos de métricas. |
| DQ-004 | Crítica | Número de equipos distinto de dos. |
| DQ-005 | Crítica | Algún equipo carece de cinco jugadores, incluidos equipos sin jugadores. |
| DQ-006 | Crítica | No existe exactamente un ganador y un perdedor explícitos. |
| DQ-007 | Crítica | No hay cinco operadores identificados y distintos por equipo. |
| DQ-008, DQ-009 | Advertencia | Zona o eventos ausentes; no se atribuye causa. |
| DQ-010 | Advertencia | ID de origen repetido dentro de la ronda. |
| EVENTO_INCOHERENTE | Advertencia | Tipo de evento ausente o tiempos negativos. |
| DQ-011 | Crítica | Marcador ausente o incompatible con el resultado declarado. |
| ROLES_INVALIDOS | Crítica | No consta exactamente un ataque y una defensa. |
| INTEGRIDAD_EQUIPO | Crítica | Un jugador referencia un equipo inexistente o nulo. |
| PARTICIPACION_NO_UNICA | Crítica | Participaciones sin cinco nombres únicos por equipo. |
| DQ-012 | Pendiente | La ruta no acredita la identidad semántica y no se infiere automáticamente. |
| DQ-013 | Técnica | Unicidad y hash físico controlados en Bronze y comprobados antes de Silver. |

`apto_resultados` exige identidad lógica completa y única, dos equipos, un ganador y un perdedor, roles y marcador coherentes. `apto_composiciones` añade cinco participaciones y operadores distintos por equipo e integridad referencial. `apto_mapa_zona` exige aptitud de resultados y mapa y zona conocidos. Una advertencia no implica rechazo global. La R02 de referencia permanece en Silver; su resultado desconocido no es empate ni derrota y queda fuera de métricas de resultado y zona.

## Persistencia y contrato Gold

Las entidades se calculan desde el conjunto Bronze completo. Cada `MERGE` inserta claves nuevas y actualiza las existentes; las incidencias que dejaron de cumplirse se eliminan mediante `WHEN NOT MATCHED BY SOURCE`, evitando resultados obsoletos cuando aparece una colisión posterior. Se detiene el proceso si Bronze está vacío o contiene hashes duplicados. La estrategia requiere un único escritor y Bronze acumulativo e inmutable. Cada tabla tiene su propia transacción Delta; una interrupción puede dejar tablas desalineadas. Repetir la ejecución con Bronze estable y validar después. No se utiliza overwrite ni se modifican JSON Bronze. Las tablas Silver existentes con un esquema previo incompatible requieren revisión o migración explícita; no se eliminan automáticamente.

Gold debe consumir únicamente rondas aptas para cada métrica y unir entidades mediante `sha256_rec` y los índices. Una composición debe comprobar equipo, lado, cinco operadores distintos y aptitud; debe ordenarse por identificador fiable. Las incidencias y las filas excluidas permanecen consultables. La validez analítica de los IDs de operador y la identidad de personas requiere validación adicional. No se modificó Gold en este bloque.

## Ejecución y validación pendiente

1. Finalizar `01_bronze` y `05_validacion_bronze` con éxito en Databricks. No ejecutar Silver sobre Bronze parcial.
2. Incorporar los notebooks `02_silver.ipynb` y `06_validacion_silver.ipynb` al workspace. Los cambios locales no enviados a GitHub no aparecen mediante Pull; importar los archivos o sincronizarlos mediante el procedimiento autorizado.
3. Seleccionar serverless Python y establecer el widget `catalogo=six_tactical_intelligence` en ambos notebooks. Ejecutar `02_silver` y después `06_validacion_silver`.
4. Registrar conteos por entidad, incidencias y resultados R02. Repetir ambos notebooks con Bronze idéntico; comparar conteos y comprobar unicidad. La validación incluye una colisión sintética independiente, sin modificar tablas productivas, y muestra el historial Delta.
5. Para probar una colisión nueva de extremo a extremo se requiere una extracción adicional autorizada y su posterior carga Bronze; los datos actuales no se alteran para simularla. Confirmar que ambos hashes quedan marcados y que las aptitudes de la ronda anterior se actualizan.

La implementación usa [MERGE de Delta](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into); el comportamiento real en el workspace debe verificarse. No existen resultados Spark ni cloud acreditados en este documento. La correspondencia provisional DP-750 abarca transformación, calidad e incrementalidad; su acreditación requiere evidencias y contraste del enunciado.

## Capturas pendientes

Ubicación: `docs/assets/screenshots/`. Las imágenes no se han generado.

| ID | Pantalla o comando | Finalidad | Resultado esperado | Archivo |
| --- | --- | --- | --- | --- |
| S-01 | Ejecutar `02_silver` | Carga Silver | Finalización sin error | `silver-01-carga.png` |
| S-02 | Ejecutar `06_validacion_silver` | Conteos y claves | Entidades y unicidad comprobadas | `silver-02-conteos.png` |
| S-03 | Salida de incidencias de `06` | Calidad por regla | Códigos y gravedad visibles | `silver-03-calidad.png` |
| S-04 | Salida R02 de `06` | Conservación de ronda incompleta | R02 presente y no apta para resultados | `silver-04-r02.png` |
| S-05 | Salida sintética de `06` | Identidad lógica | Colisión sintética detectada | `silver-05-colision.png` |
| S-06 | Repetir `02` y `06`; mostrar historial | Incrementalidad | Conteos iguales y sin claves duplicadas | `silver-06-incremental.png` |

## Código representativo y estado de validación

[02_silver.ipynb](../../notebooks/02_silver.ipynb) interpreta el texto Bronze con el esquema explícito y preserva la clave física. El resultado alimenta las entidades y controles de calidad; ni la transformación ni su persistencia han sido validadas en Spark o Databricks.
```python
    base = bronze.select('sha256_rec', 'ruta_rec', F.from_json('json_original', esquema).alias('datos'))
    base = base.select('sha256_rec', 'ruta_rec', 'datos.*')
```
La siguiente regla registra como crítica una colisión lógica candidata, sin eliminar los contenidos físicos:
```python
        ('INC-006', 'CRITICA', F.col('identidad_logica_conflictiva')),
```
[06_validacion_silver.ipynb](../../notebooks/06_validacion_silver.ipynb) comprueba claves, referencias, aptitudes y R02; el caso sintético prueba detección de duplicados en memoria. [03_gold.ipynb](../../notebooks/03_gold.ipynb) contiene vistas iniciales, no un modelo validado. La siguiente dimensión se obtiene de jugadores Silver:
```python
spark.sql(f'''CREATE OR REPLACE VIEW {gold}.dim_operador AS
 SELECT DISTINCT operador_id, operador FROM {silver}.jugadores_ronda WHERE operador_id IS NOT NULL''')
```
Las vistas y marts Gold necesitan revisión funcional y ejecución antes de utilizarse. Las capturas S-01–S-06 permanecen pendientes de autorización y ejecución Silver; muestran respectivamente carga, claves, calidad, R02, colisión e historial. Su competencia provisional es transformación y calidad, pendiente de contraste DP-750.
