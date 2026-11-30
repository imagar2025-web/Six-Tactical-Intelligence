# Dashboard AI/BI

## Dashboard observado

El editor muestra 9 partidas observadas, 52 rondas, 4 mapas, 6 equipos y 86 composiciones válidas. La distribución es Bank 21, Kafe Dostoyevsky 17, Nighthaven Labs 12 y Fortress 2. Las capturas no acreditan publicación ni compartición externa.

![Resumen competitivo](../assets/screenshots/dashboard-01-competitive-overview.png)

Figura 1. Resumen y cobertura por mapa.

![Inteligencia táctica](../assets/screenshots/dashboard-02-tactical-intelligence.png)

Figura 2. Composiciones de ataque y defensa con filtros contextuales.

![Operadores y equipos](../assets/screenshots/dashboard-03-operator-team-performance.png)

Figura 3. Tasas de operadores y resultados observados de equipos.

La granularidad del ranking táctico combina composición, lado, mapa y emplazamiento; no representa una clasificación global. Según la configuración comunicada, el dashboard transforma la lista de cinco operadores en texto con `CONCAT_WS` y `TRANSFORM`, adaptación de presentación de la consulta original, sin cambiar Gold.

Crear datasets con los archivos de `../../sql/dashboard/`; comprobar que el catálogo sea `six_tactical_intelligence`. La ejecución depende de permisos de lectura sobre Gold.

| Página | Dataset | Visualización y filtros |
| --- | --- | --- |
| Competitive Overview | `01_resumen` | Indicadores de partidas, rondas, mapas, equipos y composiciones. |
| Competitive Overview | `02_cobertura_mapa` | Barras de rondas por mapa y tabla de aptitudes e incidencias. |
| Tactical Intelligence | `03_composiciones` | Ranking por win rate con observaciones, victorias y derrotas; filtros de lado, mapa y zona. Separar ataque y defensa. |
| Operator & Team Performance | `04_operadores` | Barras de pick rate y win rate; filtrar por lado. |
| Operator & Team Performance | `05_equipos` | Tabla de equipos y lados con resultados y excluidas. |

El pick rate utiliza oportunidades de composiciones aptas por lado. Los filtros de mapa y zona se aplican al dataset de composiciones; el resto no dispone de esa granularidad. Evitar promediar porcentajes agregados: recalcular tasas con los totales cuando se agrupen filas. Las muestras pequeñas no acreditan causalidad ni rendimiento futuro. Los nombres contradictorios o ausentes se presentan mediante el identificador disponible. No se han ejecutado las consultas ni creado el dashboard durante esta preparación.
