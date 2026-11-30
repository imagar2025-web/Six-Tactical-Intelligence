# F02 — Motor de ingesta local de replays

## Objetivo y arquitectura

F02 convierte REC en JSON conservando el origen, evitando procesar copias físicas y permitiendo retomar una ejecución. La calidad semántica y la identidad lógica corresponden a Silver; un JSON sintácticamente válido pero incompleto se conserva como PROCESADO. La implementación local no acredita compatibilidad con Databricks.

```mermaid
flowchart LR
 REC --> Discovery --> SHA256 --> Deduplicacion --> Motor
 Motor --> Manifiesto
 Motor --> ParserReplay --> R6Dissect --> JSON
 JSON --> Manifiesto
```

## Organización y responsabilidades

`src/ingestion/discovery.py` descubre REC y captura metadatos sin seguir enlaces; `hashing.py` calcula SHA-256 por bloques; `deduplication.py` ordena rutas determinísticamente y devuelve únicos, copias e incidencias. `parser.py` ejecuta R6 Dissect con límite temporal, verifica metadatos y hash antes y después, valida JSON y publica mediante enlace duro sin sobrescritura. `manifest.py` carga y guarda el estado; `engine.py` coordina los componentes y ofrece el punto de entrada. `models/` contiene un archivo por modelo. `tests/unit/` verifica los componentes; `scripts/validar_f02.py` reproduce una muestra acotada.

```mermaid
classDiagram
 MotorIngesta --> ManifiestoIngesta
 MotorIngesta --> ParserReplay
 ManifiestoIngesta --> RegistroManifiesto
 ParserReplay --> ResultadoParseo
```

Los modelos son dataclasses para representar datos; `RegistroManifiesto` es inmutable porque una actualización genera un nuevo registro. Los servicios usan clases convencionales con dependencias explícitas. La composición evita una jerarquía adicional. Los modelos existentes frozen y slots conservan sus garantías previas: frozen impide reasignar campos y slots restringe atributos dinámicos; retirar slots requeriría evaluar compatibilidad. El constructor generado y `__post_init__` de los modelos anteriores validan y normalizan datos; una clase convencional sería alternativa, con más código y potencial pérdida de garantías.

## Flujo e incrementalidad

```mermaid
flowchart TD
 A[Descubrir y calcular hashes] --> B[Seleccionar únicos]
 B --> C{Registro existente}
 C -->|Parser distinto| D[Conflicto]
 C -->|Procesado y JSON íntegro| E[Omitir]
 C -->|Sin registro o error| F{Destino existe}
 C -->|JSON ausente| F
 F -->|Sí| D
 F -->|No| G[Extraer y publicar]
 G --> H[Guardar registro atómicamente]
```

El hash identifica contenido físico, no una partida lógica. Ante archivos idénticos se elige la primera ruta por orden casefold y luego literal. El manifiesto versión 1 indexa cada registro por SHA-256 del REC e incluye rutas relativas, hash del JSON, estado, fecha UTC, commit y hash del ejecutable y error. PENDIENTE significa ausencia de registro; ERROR permite reintento; PROCESADO requiere JSON publicado. Un único escritor secuencial escribe un temporal y usa `os.replace` tras `fsync`; un manifiesto corrupto detiene la ejecución. No se adopta un JSON huérfano. Si el hash o commit del parser cambia, o el destino existente no coincide, se informa del conflicto. Si falta un JSON registrado se regenera. Cada extracción se registra antes de avanzar.

Una interrupción entre publicación y escritura del manifiesto puede dejar un JSON huérfano; se conserva y exige intervención, pues su procedencia no se acredita automáticamente. No hay transacción entre ambos archivos ni bloqueo entre escritores. La detección de cambios de contenido no elimina todas las carreras concurrentes. Un fallo de limpieza después de publicar mantiene el resultado exitoso, la ruta y el aviso. Un fallo al escribir el manifiesto detiene la ejecución; el estado anterior permanece, y un JSON ya publicado puede quedar huérfano.

## Parser y entorno

El intento en Windows fue bloqueado por Smart App Control (WinError 4551). Se comunicaron la reparación de WSL, la instalación de Ubuntu y Go y la verificación SHA-256 de la descarga de Go; esta última no se comprobó de forma independiente. Se usó Linux x86-64, Python 3.12.3 y Go 1.27.4. Se descargaron los módulos declarados desde el proxy oficial, se verificaron con `go mod verify` y se compiló con `GOTOOLCHAIN=local` y `-mod=readonly`. El commit del fork es `dec19fa786a4591b63cb44e12891a51461915557`; SHA-256 del binario `af9419d7892884821d9e3f9a392924b9de055f0e122c625fbe5da9a6b48b25cd`. No se modificó el parser. El bloqueo inicial de acceso a WSL se resolvió mediante acceso ampliado. La bitácora de PoC conserva INC-001–INC-006 y DQ-001–DQ-013; INC-007 y su resolución constan en [validación](../validation/VALIDATION.md).

## Ejecución y pruebas

Desde la raíz del proyecto en Ubuntu:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -v
python3 -m src.ingestion.engine --entrada /ruta/entrada --salida /ruta/salida --parser /ruta/r6-dissect --commit-parser dec19fa786a4591b63cb44e12891a51461915557
```

La salida debe estar fuera de la entrada. El commit es una declaración del operador; el motor registra también el hash real del ejecutable y comprueba que no cambie durante el procesamiento. El resultado describe conteos, reintentos, conflictos, errores y duración; errores o conflictos producen código de salida 1.

En WSL pasaron 36 pruebas sin omisiones. La validación real usó exclusivamente R01, R02 y una copia temporal: primera ejecución 3 descubiertos, 2 únicos, 1 duplicado, 2 extracciones; segunda 2 omitidos y 0 extracciones. R02 mantuvo JSON válido sin site, ganador ni eventos; no se dedujo empate ni causa. Los hashes de originales y JSON no cambiaron. El resumen sin datos de partidas está en [resultado de validación](../validation/resultado_validacion_f02.json). Las copias y JSON de trabajo se eliminaron al terminar; no se aportan como evidencia persistente.

Para repetir, definir las rutas de los dos REC y el binario, sin incluir otros archivos:

```bash
p='poc/replays/partida_2/Match 1 - CAG vs Fnatic/1 - Bank/Match-2026-08-04_14-06-11-9752'
R01="$p/Match-2026-08-04_14-06-11-9752-R01.rec"
R02="$p/Match-2026-08-04_14-06-11-9752-R02.rec"
python3 scripts/validar_f02.py --r01 "$R01" --r02 "$R02" --parser "$HOME/six-f02-s03/r6-dissect"
```

El guion comprueba hashes antes de operar, crea su propio directorio temporal y muestra ambos resúmenes, el manifiesto y los indicadores de R02. Para capturas pueden definirse R01 y R02 apuntando a los archivos de la PoC con sufijos `-R01.rec` y `-R02.rec` en `poc/replays/partida_2/Match 1 - CAG vs Fnatic/1 - Bank/Match-2026-08-04_14-06-11-9752/`.

## Decisiones, alternativas y límites

JSON local con un escritor es suficiente para esta fase y evita SQLite, JSONL y Delta; no proporciona concurrencia ni historial empresarial. La sustitución atómica local protege el manifiesto anterior ante fallo previo al reemplazo, no garantiza durabilidad completa tras caída del sistema. El enlace duro evita sobrescribir en el sistema probado; su soporte y la estrategia equivalente en Databricks Volumes están pendientes. JSON válido no implica calidad de negocio. La validación de F02 no incluyó ingesta masiva. El enunciado DP-750 no estaba disponible para su contraste. Posteriormente se preparó un entorno virtual Python en WSL.

## Capturas pendientes

Las capturas recomendadas de esta tabla permanecen pendientes y deben guardarse en `docs/assets/screenshots/`. Las imágenes incorporadas posteriormente se identifican en «Evidencias incorporadas y límites». Ejecutar desde la raíz del proyecto en Ubuntu.

| ID | Qué demuestra | Comando | Resultado esperado | Archivo |
|---|---|---|---|---|
| F02-01 | Entorno WSL | `uname -a; python3 --version` | Linux y Python 3.12.3 | `f02-01-entorno.png` |
| F02-02 | Go y commit | `/usr/local/go/bin/go version; git -C poc/tools/parser-source rev-parse HEAD` | Go 1.27.4 y commit indicado | `f02-02-parser.png` |
| F02-03 | Integridad y binario | `cd poc/tools/parser-source; GOTOOLCHAIN=local /usr/local/go/bin/go mod verify; sha256sum "$HOME/six-f02-s03/r6-dissect"; file "$HOME/six-f02-s03/r6-dissect"` | módulos verificados y hash indicado | `f02-03-binario.png` |
| F02-04 | Suite completa | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -v` | 36 pruebas OK | `f02-04-pruebas.png` |
| F02-05 | Primera ingesta | `python3 scripts/validar_f02.py --r01 "$R01" --r02 "$R02" --parser "$HOME/six-f02-s03/r6-dissect"` | 3/2/1 y 2 extracciones | `f02-05-primera.png` |
| F02-06 | Incrementalidad | mismo comando F02-05 | segunda: 2 omitidos, 0 extracciones | `f02-06-segunda.png` |
| F02-07 | Manifiesto | mismo comando F02-05 | dos registros PROCESADO | `f02-07-manifiesto.png` |
| F02-08 | R02 | mismo comando F02-05 | ronda 1, site null, 0 eventos y ganadores | `f02-08-r02.png` |
| F02-09 | Estructura | `find src/ingestion -type f -name "*.py" | sort` | módulos y modelos | `f02-09-estructura.png` |

<!-- Capturas F02-01 a F02-09 pendientes de incorporación. -->

## Implementación y relaciones entre componentes

El flujo recibe una raíz de REC y entrega resultados y manifiesto; los originales se conservan. Las secciones siguientes reproducen código de la implementación local. Las pruebas locales y la validación acotada no acreditan una ejecución Databricks.

### Descubrimiento y modelos

[discovery.py](../../src/ingestion/discovery.py) recorre la raíz sin seguir enlaces y construye objetos [ArchivoReplay](../../src/ingestion/models/archivo_replay.py) con rutas y metadatos. La lista ordenada alimenta la deduplicación; los errores de recorrido se propagan.
```python
    for directorio, nombres_directorios, nombres_archivos in raiz.walk(
        top_down=True, on_error=error_recorrido, follow_symlinks=False
    ):
        # Path.walk no sigue enlaces; también se excluyen junctions en Windows.
```
El modelo inmutable representa una entrada física, no una identidad de partida; sus metadatos permiten verificar cambios posteriores.
```python
@dataclass(frozen=True, slots=True)
class ArchivoReplay:
    """Metadatos de un REC, con ruta relativa a la entrada configurada."""

    ruta_absoluta: Path
    ruta_relativa: Path
    tamano_bytes: int
    modificado_utc: datetime
```
### Hash y deduplicación

[hashing.py](../../src/ingestion/hashing.py) recibe una ruta y devuelve el SHA-256 de sus bytes por bloques; los errores de lectura se propagan. [deduplication.py](../../src/ingestion/deduplication.py) agrupa por ese hash y devuelve referencias, copias e incidencias, sin inferir identidad lógica.
```python
def calcular_sha256(ruta: Path) -> str:
    """Lee bloques de 1 MiB; los errores de apertura o lectura se propagan."""
    resumen = hashlib.sha256()
    with Path(ruta).open("rb") as archivo:
        while bloque := archivo.read(TAMANO_BLOQUE):
            resumen.update(bloque)
    return resumen.hexdigest()
```

```python
    for replay in ordenados:
        try:
            sha256 = calcular_sha256(replay.ruta_absoluta)
        except OSError as error:
            incidencias.append(IncidenciaLectura(replay, error))
            continue
        identificado = ReplayConHash(replay, sha256)
        if sha256 in referencias:
            duplicados.append(DuplicadoFisico(identificado, referencias[sha256]))
        else:
            referencias[sha256] = identificado
    return ResultadoDeduplicacion(tuple(referencias.values()), tuple(duplicados), tuple(incidencias))
```
### Manifiesto, parser e idempotencia

[manifest.py](../../src/ingestion/manifest.py) recupera y valida registros existentes. `guardar` escribe una copia temporal y sustituye el manifiesto local; esta estrategia supone un único escritor y no acredita durabilidad completa ante caída.
```python
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.ruta.parent, prefix=".manifiesto-", delete=False) as archivo:
                temporal = Path(archivo.name)
                json.dump({"version": 1, "registros": {k: asdict(v) for k, v in nuevos.items()}}, archivo, ensure_ascii=False, indent=2)
                archivo.write("\n")
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, self.ruta)
            self.registros = nuevos
```
[parser.py](../../src/ingestion/parser.py) recibe un replay identificado, ejecuta el parser externo, valida JSON y publica sin sobrescribir mediante enlace duro. El resultado explícito y los errores se entregan al motor; el soporte de enlaces en Volumes no se ha validado.
```python
            proceso = subprocess.run([str(self.ruta_ejecutable), "--format", "json", "--output", str(temporal), str(origen)], capture_output=True, text=True, timeout=self.tiempo_limite, check=True)
            codigo = proceso.returncode
            with temporal.open("r", encoding="utf-8") as archivo:
                json.load(archivo, parse_constant=rechazar_constante_json)
            comprobar_integridad()
            os.link(temporal, destino)
            publicado = destino
```
[engine.py](../../src/ingestion/engine.py) coordina descubrimiento, deduplicación, recuperación del manifiesto y extracción. El siguiente control conserva el destino ante una identidad de parser incompatible; las comprobaciones posteriores omiten únicamente JSON existentes cuya procedencia e integridad concuerdan.
```python
            anterior = self.manifiesto.registros.get(replay.sha256)
            destino = self.salida / "raw" / f"{replay.sha256}.json"
            if anterior and (anterior.commit_parser != self.commit_parser or anterior.sha256_parser != self.sha256_parser):
                resumen["conflictos"].append(f"Parser incompatible: {replay.sha256}")
                continue
            if anterior and anterior.estado == "PROCESADO":
```
Los conflictos y errores se agregan al resumen; un fallo de extracción se registra como `ERROR`, mientras que una publicación válida registra el hash y la ruta. Las pruebas de [motor](../../tests/unit/test_engine.py), [parser](../../tests/unit/test_parser.py), [hash](../../tests/unit/test_hashing.py) y [deduplicación](../../tests/unit/test_deduplication.py) ejercitan estos contratos con datos temporales y simulaciones; no sustituyen la validación del workspace.

## Evidencias incorporadas y límites

![Directorios de partidas de origen](../assets/screenshots/f02_01_origen_replays.png)

Figura F02-E01. Organización de `poc/replays/partida_2`; la imagen no acredita el número total de REC.

![Árbol de módulos de ingesta](../assets/screenshots/f02_02_estructura_ingesta.png)

Figura F02-E02. Organización modular observada; las explicaciones del código figuran en las secciones anteriores.

![Resultado de la suite local](../assets/screenshots/f02_suite.png)

Figura F02-E03. Ejecución mostrada el 29/11/2026: 40 pruebas registradas, 39 superadas, una omitida, cero fallos y cero errores. La imagen no muestra el motivo de la omisión. Es una ejecución distinta de la suite histórica de 36 pruebas en WSL.

![Informe de las dos ejecuciones acotadas](../assets/screenshots/f02_extracciones_r01_r02.png)

Figura F02-E04. El informe conservado muestra 3 descubiertos, 2 únicos y 1 duplicado; dos extracciones iniciales y ninguna en la segunda ejecución, con dos procesados anteriormente. No acredita la ingesta masiva. El [informe original](../validation/resultado_validacion_f02.json) conserva los datos de ambas ejecuciones y parte del manifiesto.

![Control inteligente de aplicaciones activado](../assets/screenshots/f02_smart_app_control.png)

Figura F02-E05. Estado activado del Control inteligente de aplicaciones; la captura no muestra los eventos ni la firma del ejecutable.

El 29/11/2026 se comunicó el bloqueo de `.\poc\tools\r6-dissect-updated.exe --version` por una directiva de Control de aplicaciones. Según los resultados de consola comunicados, el ejecutable existe, `Get-AuthenticodeSignature` devolvió `NotSigned` y el registro `Microsoft-Windows-CodeIntegrity/Operational` contenía eventos 3077 relacionados. Estas salidas no están incorporadas como evidencia independiente. No se ha determinado que el ejecutable sea malicioso ni se ha acreditado su seguridad. Se mantienen las protecciones; la resolución del bloqueo queda pendiente y se continúa con los JSON previamente extraídos.

La [búsqueda de evidencias](../assets/screenshots/f02_busqueda_evidencias.png) es auxiliar y muestra localización de archivos, no una ejecución del motor. La ingesta completa de 108 REC y sus 52 extracciones está documentada históricamente en [F03–F06](03_06_estado.md), pero no se ha localizado aquí una salida original de terminal ni una captura de esa ejecución. El informe F02 conservado corresponde exclusivamente a la prueba acotada. No constan capturas del manifiesto completo ni de los JSON de partida.

El inventario histórico anterior conserva capturas recomendadas para repetir verificaciones; F02-E01–E05 son las evidencias ahora disponibles y no convierten automáticamente esas capturas propuestas en obtenidas. Las competencias asociadas son provisionales hasta contrastar el enunciado DP-750.
