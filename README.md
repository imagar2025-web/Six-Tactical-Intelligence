# Six Tactical Intelligence

Plataforma de ingeniería de datos e inteligencia táctica para analizar grabaciones competitivas de Rainbow Six Siege. El objetivo es proporcionar a analistas y entrenadores observaciones trazables sobre rondas, composiciones, operadores y equipos, con sus limitaciones de calidad y tamaño de muestra.

## Entrega académica

- [Memoria técnica (PDF)](docs/Six_Tactical_Intelligence_Memoria_DP750.pdf)
- [Presentación (PowerPoint)](presentation/Six_Tactical_Intelligence_Presentacion_DP750.pptx) · [PDF](presentation/Six_Tactical_Intelligence_Presentacion_DP750.pdf)
- [Arquitectura](docs/architecture/README.md) · [Evidencias](docs/INDICE_EVIDENCIAS.md) · [Cobertura DP-750](docs/DP750_COVERAGE.md)
- [Reproducción y datos](data/README.md) · [Validación histórica](docs/validation/README.md)

![Resumen competitivo](docs/assets/screenshots/dashboard-01-competitive-overview.png)

## Arquitectura

```mermaid
flowchart LR
 REC[Replays REC] --> I[Motor Python: descubrimiento y SHA-256]
 I --> P[Parser y manifiesto]
 P --> J[JSON original]
 J --> V[Unity Catalog Volume]
 V --> B[Bronze Delta: original y procedencia]
 B --> S[Silver Delta: entidades y calidad]
 S --> G[Gold: modelo dimensional y vistas]
 G --> D[Databricks AI/BI Dashboard]
 L[Lakeflow Jobs] -. orquesta .-> B
 L -. orquesta .-> S
 L -. orquesta .-> G
 U[Unity Catalog: metadatos, permisos y linaje] -. gobierna .-> V
 U -. gobierna .-> B
 U -. gobierna .-> S
 U -. gobierna .-> G
 H[GitHub: versionado] -. reproduce .-> I
 H -. reproduce .-> L
```

La fuente son archivos REC reales, no una integración API. El parser externo produce JSON; Python conserva hashes, rutas y manifiesto. PySpark transforma la información mediante la arquitectura Medallion. El despliegue comunicado utiliza Databricks Free Edition, Serverless, Delta Lake, Unity Catalog y environment version 6.

## Ingesta y capas

La ejecución local histórica descubrió 108 REC: 52 contenidos únicos y 56 copias; extrajo 52 JSON. Una repetición no generó nuevas extracciones. Esta ingesta completa se diferencia de la [validación acotada F02](docs/technical/02_ingesta.md), cuyo informe conservado corresponde a tres archivos y dos contenidos únicos.

Bronze conserva el JSON original y su procedencia en `replays_raw` y el estado en `manifiesto_ingesta`. Ambas tablas contienen 52 registros en la muestra observada. Sus historiales Delta muestran inserción inicial y repeticiones sin cambios de filas; las transacciones de las dos tablas son independientes. Véase [Bronze](docs/technical/bronze_databricks.md).

Silver conserva el replay físico por SHA-256 y separa la ronda registrada de la partida lógica por `matchID`. El modelo comunicado contiene 52 metadatos, 9 identificadores de partida, 52 rondas, 104 participaciones de equipo, 520 de jugador, 578 eventos y 47 incidencias. No se acredita que las nueve partidas estén completas. De las rondas, 49 son aptas para resultados, 43 para composiciones y 49 para mapa y zona. Una incidencia no equivale necesariamente a una ronda diferente. R02 permanece disponible y no se interpreta como empate. Véase [Silver](docs/technical/silver_databricks.md).

Gold organiza seis dimensiones, cuatro hechos y seis marts mediante vistas SQL. Las claves físicas conservan trazabilidad; las aptitudes limitan el uso de resultados y composiciones. Las vistas evitan mantener agregados persistidos obsoletos. El modelo y sus validaciones se ejecutaron dos veces según la confirmación recibida; las comprobaciones no acreditan integridad referencial exhaustiva.

## Automatización, gobierno y análisis

El [Lakeflow Job](docs/jobs/README.md) ejecuta seis tareas secuenciales, desde Bronze hasta la validación Gold. Una ejecución satisfactoria duró 4:39 y una prueba controlada detuvo las tareas dependientes tras fallar Bronze. Los contadores de lectura y escritura del Job son acumulados, no registros únicos.

Unity Catalog organiza objetos, metadatos y linaje; se inspeccionaron privilegios existentes. No se acredita acceso diferenciado entre usuarios. El [dashboard](docs/dashboard/README.md) presenta cobertura, composiciones y rendimiento observado. Win rate utiliza victorias entre victorias más derrotas válidas; pick rate utiliza oportunidades de composición apta por lado. Las asociaciones no prueban causalidad ni rendimiento futuro.

## Reproducción y estructura

El árbol `src/ingestion/` contiene el motor local; `src/silver.py`, transformaciones reutilizables; `notebooks/`, procesamiento y validaciones; `exploration/`, diagnósticos de lectura; `migrations/`, migración separada; `sql/dashboard/`, datasets; y `docs/`, documentación y evidencias. La reproducción requiere REC y parser autorizados, un entorno Python compatible y un workspace con permisos y cómputo apropiados. Consultar [la guía de datos y reproducción](data/README.md). Ejecutar primero la ingesta local y transferir manifiesto y JSON al Volume; después seguir los procedimientos de Bronze, Silver y el Job. La migración Silver es excepcional y exige inspección y autorización explícita; no forma parte del flujo habitual.

## Resultados y limitaciones

El dashboard muestra 9 partidas observadas, 52 rondas, 4 mapas, 6 nombres de equipo y 86 composiciones válidas. Las capturas corresponden al editor, sin acreditar publicación o compartición. Las rondas ausentes, resultados desconocidos, colisiones y muestras pequeñas limitan las conclusiones. Los nombres de equipos y jugadores no acreditan identidad global. Las capturas y documentos requieren una revisión de privacidad antes de convertir este repositorio en público.

La documentación técnica se indexa en [docs/technical/README.md](docs/technical/README.md); la [bitácora PoC](docs/01_PoC_Investigacion_e_Incidencias.md) conserva incidencias y reglas históricas. La correspondencia académica se recoge en [DP750_COVERAGE.md](docs/DP750_COVERAGE.md), sujeta al contraste del enunciado.

## Alcance de esta entrega

Esta versión corresponde a Databricks. La adaptación a un clúster Spark independiente se desarrollará por separado; no está implementada ni validada en esta versión. Las pruebas y resultados históricos se conservan como evidencia, no como una nueva ejecución tras la reorganización del repositorio.
