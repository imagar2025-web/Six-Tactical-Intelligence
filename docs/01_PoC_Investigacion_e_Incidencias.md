# Six Tactical Intelligence | DP-750
## Bitácora 01 — Investigación, reproducibilidad y calidad del origen

**Fecha:** 24/11/2026  
**Fase:** PoC local  
**Estado:** extracción inicial validada; auditoría masiva pendiente.

## 1. Contexto y objetivo

Producto de inteligencia táctica para equipos profesionales de Rainbow Six Siege. Analizar composiciones de cinco operadores de ataque y defensa, resultados por mapa, bombsite, temporada y versión, sin utilizar datos sintéticos como evidencia competitiva. Objetivo académico: definición 3 y dificultad Oro, con Azure Databricks, arquitectura Medallion, Delta Lake, Lakeflow Jobs, Spark Declarative Pipelines y Unity Catalog. La cobertura efectiva de los requisitos académicos se verificará durante la implementación.

## 2. Investigación de fuentes

- Se planteó SiegeGG API; la denegación de acceso consta como información comunicada, sin evidencia independiente disponible.
- Se consideraron Stats.cc y el dataset histórico Velvet Shell; no se adoptaron como fuente principal.
- Se eligieron repeticiones profesionales `.rec` obtenidas de recursos de competición Ubisoft/Liquipedia y su transformación a JSON mediante R6 Dissect. La URL exacta de descarga, torneo y condiciones de reutilización quedan pendientes de registrar.
- Parser original: https://github.com/redraskal/r6-dissect (v0.24.0, fbbc29f).
- Fork seleccionado: https://github.com/Gipson62/r6-dissect. Alternativa investigada: https://github.com/lumina-r6/siege-dissect, no probada.
- No se ha activado Databricks Trial. Primero se validará la PoC local.

## 3. Entorno y reproducción

Windows, VS Code, PowerShell, Go 1.27.4 windows/amd64 según terminal; Python 3.12 disponible en PATH, ejecución aún no comprobada. Raíz local: directorio del proyecto. Las rutas PoC siguientes son históricas; los binarios y replays no se incluyen en esta entrega.

```text
R6-Tactical-Intelligence/
  poc/
    tools/
      r6-dissect.exe
      r6-dissect-updated.exe
      parser-source/
    replays/
      Day 1/
      partida_2/
    scripts/
    output/
      round_001.json
      round_002.json
      round_002_debug.json
      round_002_debug.log
```

### INC-001: operador desconocido y compilación del fork

El parser original falló con `role unknown for operator ID 444310693746`. El fork contiene `SolidSnake Operator = 444310693746` en header.go y su rol `Attack` en operator_roles.go, además de la representación textual. Go estaba instalado, pero VS Code no lo encontraba en PATH. Se corrigió temporalmente en la sesión.

Desde la raíz del proyecto (clonar solo si no existe parser-source):

```powershell
$env:Path += ";C:\Program Files\Go\bin"
go version
git clone https://github.com/Gipson62/r6-dissect .\poc\tools\parser-source
Get-ChildItem .\poc\tools\parser-source -Recurse -Filter *.go | Select-String "444310693746"
cd .\poc\tools\parser-source
git rev-parse HEAD
go mod download
go build -o ..\r6-dissect-updated.exe .
cd ..\..\..
.\poc\tools\r6-dissect-updated.exe --help
```

Compilación confirmada: ejecutable actualizado de 15.765.504 bytes frente a 10.234.880 del original. El comando git rev-parse se añade para reproducibilidad; su resultado aún no se ha registrado. La modificación de PATH no es permanente. No se ha modificado manualmente el código Go.

### Extracción reproducible

```powershell
$replay = Get-ChildItem .\poc\replays\partida_2 -Recurse -Filter *.rec | Where-Object { $_.FullName -like '*Match 1 - CAG vs Fnatic*' -and $_.Name -eq 'Match-2026-08-04_14-06-11-9752-R01.rec' } | Select-Object -First 1
.\poc\tools\r6-dissect-updated.exe --info $replay.FullName
.\poc\tools\r6-dissect-updated.exe --format json --output .\poc\output\round_001.json $replay.FullName
$replay2 = Get-ChildItem $replay.DirectoryName -Filter '*-R02.rec' | Select-Object -First 1
.\poc\tools\r6-dissect-updated.exe --format json --output .\poc\output\round_002.json $replay2.FullName
.\poc\tools\r6-dissect-updated.exe --debug --format json --output .\poc\output\round_002_debug.json $replay2.FullName 2>&1 | Tee-Object -FilePath .\poc\output\round_002_debug.log
```

## 4. Evidencia de extracción

Match ID: `38a101db-4a90-4166-93d1-e94c0931eff1`; versión Y11S2_Alpha04, build 9820472, mapa BankY10, modo Bomb, CustomGameLocal. Grabador Zaka. Fecha 2026-08-04 14:07:26 UTC (16:07:26 CEST).

| Campo | R01 | R02 |
|---|---|---|
| roundNumber | 0 | 1 |
| Tamaño REC (bytes) | 10037710 | 418517 |
| Jugadores | 10 | 10 |
| Eventos | 14 | 0 |
| Bombsite | B Lockers, B CCTV Room | Ausente |
| Ganador | CAG by VARREL | Ninguno |
| Marcador inicial → final | 0-0 → 1-0 | 1-0 → 1-0 |

R01 JSON: 17.414 bytes. CAG ataque: Anitun/Blitz, Chibisu/Striker, DD/Ying, ShuReap/Sens, Zaka/SolidSnake. FNATIC defensa: Sm1ss/Tachanka, DEADSHT/Goyo, Wizard/Wamai, Deapek/Smoke, CTZN/Aruni. Victoria KilledOpponents. Ocho eventos Kill, además de DBNO, Revive y acciones de plantado. Se confirma la reconstrucción de composiciones 5 vs 5 en una ronda con resultado.

Campos disponibles: gameVersion, codeVersion, timestamp, matchType, map, site (opcional), gamemode, matchID, roundNumber, overtimeRoundNumber, teams, players, matchFeedback, stats, gmSettings. Players incluye operator, teamIndex, username, loadout, spawn y startingRoom opcionales. No se identificaron bans, coordenadas ni torneo en la muestra.

## 5. Auditoría e incidencias

### INC-002 — Duplicidad física (confirmada)

```powershell
$replays = Get-ChildItem .\poc\replays -Recurse -Filter *.rec
$hashes = $replays | Get-FileHash -Algorithm SHA256
$groups = $hashes | Group-Object Hash
[PSCustomObject]@{TotalFiles=$hashes.Count; UniqueFiles=$groups.Count; DuplicateFiles=$hashes.Count-$groups.Count}
$groups | Group-Object Count | Select-Object Name,Count
$groups | Where-Object Count -gt 2 | ForEach-Object { $_.Name; $_.Group.Path }
```

108 archivos, 52 contenidos únicos, 56 copias redundantes (51,85%). 50 hashes con dos copias y dos hashes con cuatro copias. Dos carpetas raíz con 54 archivos cada una. No borrar originales. Los 52 contenidos únicos no equivalen necesariamente a 52 rondas válidas.

### INC-003 — Ronda incompleta (causa pendiente)

R02 es un 95,83% más pequeña que R01. No tiene ganador, bombsite ni eventos exportados; todas las estadísticas exportadas son cero y el marcador no cambia. DEBUG: `zstd_sections=16`, `size=4232620`, `calling listeners matches=356`, `warn="kill username empty"`, `kill target parsed target=`. Aparecen valores de bajas en estructuras internas del scoreboard, pero no se pueden atribuir a la ronda como estadísticas verificadas. Hipótesis: grabación interrumpida, ronda cancelada o interpretación parcial del parser. No se ha determinado la causa. Clasificar como INCOMPLETE_ROUND y excluir de win rate; conservar JSON original. No inferir bombsite a partir de startingRoom.

### INC-004 — Identidad de jugadores inconsistente (confirmada)

En R02 los cinco atacantes comparten ID `6366317606386794496`; en R01 sus IDs son diferentes. Los profileID son UUID de ceros. DEBUG muestra IDs repetidos incluso antes de la derivación final de roles. No utilizar source_player_id ni profileID como clave global. Los IDs pueden superar BIGINT firmado (ejemplo 17713631579313296870); almacenar como STRING o DECIMAL(20,0), nunca como float. Usar provisionalmente ronda + teamIndex + username para identificar participación. No asumir que username identifica globalmente a una persona.

### INC-005 — Discrepancia entre ruta y contenido (confirmada)

Los mismos R01 y R02 aparecen bajo `Match 1 - CAG vs Fnatic/1 - Bank` y `Match 2 - SR vs ALULA/1 - KAFE` en ambas carpetas raíz. Hashes:

- R01: BEEF844AB81EA4B3E0DE0301C99E7B0625A6C0FB4D65E929E6C9F9DB47D3398E
- R02: 5F3D8EBC3221555CECE77E381A35F32BCBE7F529B2738B293A5CCAD481ABD1A6

Priorizar metadatos internos validados frente a nombres de carpetas. Conservar todas las rutas por hash. No atribuir automáticamente torneo o equipos a partir de la ruta.

### INC-006 — Duplicidad lógica (pendiente)

Diferentes archivos podrían representar una misma ronda. Clave candidata: matchID + roundNumber + overtimeRoundNumber. Validar unicidad y tratar conflictos/reinicios sin sobrescribir datos arbitrariamente. INC-006 sustituye la numeración provisional anterior de esta incidencia.

## 6. Decisiones de arquitectura (provisionales)

Landing REC → descubrimiento y SHA-256 → parser → Bronze JSON y manifiesto de procedencia → Silver normalización, deduplicación lógica, calidad y cuarentena → Gold métricas → AI/BI Dashboards. Unity Catalog para gobernanza, Lakeflow Jobs para orquestación, Spark Declarative Pipelines para transformaciones y expectativas. La cuarentena requiere lógica explícita; las expectativas por sí solas no crean automáticamente una tabla de cuarentena.

Bronze: raw_replays, hash, rutas, fecha de ingesta, versión/commit del parser. Silver: matches, rounds, round_teams, round_players, operators, maps, round_events, player_stats. Gold: composition_performance, operator_synergies, map_site_performance, operator_matchups, player_performance, meta_evolution.

Claves candidatas: partida matchID; ronda clave compuesta indicada; equipo round_id + team_index; participación round_id + team_index + username; operador operator_id; evento round_id + event_index (orden de extracción); composición side + IDs de operadores ordenados. Validar antes de consolidar.

## 7. Reglas de calidad propuestas

| ID | Regla | Tratamiento |
|---|---|---|
| DQ-001 | JSON válido | Error de extracción/cuarentena |
| DQ-002 | matchID presente | Crítica |
| DQ-003 | Número de ronda presente | Crítica; cero es válido |
| DQ-004 | Dos equipos | Crítica |
| DQ-005 | Cinco jugadores por equipo | Crítica para composiciones |
| DQ-006 | Un único ganador | Crítica para win rate |
| DQ-007 | Operadores identificados | Crítica para composiciones |
| DQ-008 | Bombsite presente | Excluir de análisis por site si falta |
| DQ-009 | Eventos disponibles | Advertencia; investigar |
| DQ-010 | IDs de jugadores no repetidos | Advertencia |
| DQ-011 | Marcador coherente con resultado | Crítica para win rate |
| DQ-012 | Ruta coherente con contenido | Advertencia |
| DQ-013 | Hash único | Control de ingesta |

Clasificaciones propuestas: VALID, PARTIAL, QUARANTINED, FAILED; definir aptitud por métrica. Conservar datos originales incluso si incumplen reglas. Win rate siempre acompañado de tamaño muestral; no presentar una única victoria como recomendación fiable.
