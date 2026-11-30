# Gold: modelo dimensional y análisis

Gold implementa 16 vistas SQL: seis dimensiones (`dim_partida`, `dim_mapa`, `dim_zona`, `dim_operador`, `dim_equipo`, `dim_lado`), cuatro hechos (`fact_ronda`, `fact_ronda_equipo`, `fact_jugador_ronda`, `fact_composicion_ronda`) y seis marts (`mart_composiciones`, `mart_composiciones_mapa`, `mart_composiciones_zona`, `mart_operadores`, `mart_equipos`, `mart_cobertura_calidad`). El código está en [03_gold.ipynb](../../notebooks/03_gold.ipynb). Las vistas recalculan sus resultados a partir de Silver; no crean una transacción conjunta entre capas.

```mermaid
flowchart LR
 P[Silver partidas] --> DP[dim_partida]
 R[Silver rondas] --> FR[fact_ronda]
 R --> DM[dim_mapa y dim_zona]
 R --> FE[fact_ronda_equipo]
 E[Silver equipos] --> DE[dim_equipo]
 E --> FE
 FE --> FJ[fact_jugador_ronda]
 J[Silver jugadores] --> FJ
 J --> DO[dim_operador]
 FE --> FC[fact_composicion_ronda]
 J --> FC
 FC --> MC[marts de composiciones]
 FJ --> MO[mart_operadores]
 FE --> ME[mart_equipos]
 R --> MQ[mart_cobertura_calidad]
```

`fact_ronda` representa un replay de ronda; `fact_ronda_equipo`, una participación identificada por hash e índice de equipo; `fact_jugador_ronda`, una participación identificada por hash e índice de jugador; `fact_composicion_ronda`, una composición apta por equipo y ronda. Las dimensiones usan `matchID`, identificador de mapa, mapa y zona, identificador de operador, nombre observado de equipo y lado, respectivamente. Los nombres contradictorios de mapas u operadores no se seleccionan arbitrariamente. Los nombres de equipo no acreditan identidad global.

La composición ordena los identificadores de cinco operadores distintos, independientemente del orden de selección. `apto_resultados` determina si se interpreta `won`; `apto_composiciones` restringe composiciones y `apto_mapa_zona` el análisis por emplazamiento. Los resultados desconocidos no son derrotas. Win rate divide victorias entre victorias y derrotas válidas; el denominador cero produce nulo. Pick rate divide selecciones en composiciones aptas entre oportunidades de equipo-ronda aptas del mismo lado. El tamaño de muestra debe acompañar las tasas.

Según confirmación recibida, Gold y sus validaciones se ejecutaron correctamente dos veces; la ejecución del Job muestra finalización de las tareas Gold. [07_validacion_gold.ipynb](../../notebooks/07_validacion_gold.ipynb) contiene controles concretos de claves, conteos y métricas, sin acreditar por ello integridad referencial exhaustiva. No se ha repetido la ejecución en esta revisión.

## Gobierno de datos

![Metadatos de la vista](../assets/screenshots/gobernanza-01-metadatos.png)

Figura 0. Descripción de la vista en Unity Catalog; dato personal oculto.

Unity Catalog registra metadatos y relaciones de linaje. La inspección de permisos mostrada no acredita acceso diferenciado; no se han documentado usuarios o grupos adicionales ni operaciones `GRANT` o `REVOKE`. Los comentarios y el linaje no prueban por sí solos una política de acceso.

![Inspección de privilegios](../assets/screenshots/gobernanza-02-privilegios.png)

Figura 1. La pantalla muestra «No permissions granted yet» para el objeto inspeccionado.

![Linaje de composición](../assets/screenshots/gobernanza-03-linaje.png)

Figura 2. Relaciones de linaje observadas en Catalog Explorer.
