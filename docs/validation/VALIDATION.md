# Fase 02 — Validación

## F02-S01 — Revisión y cierre

### Suite local Windows

Comando ejecutado desde `R6-Tactical-Intelligence`:

`& 'python' -m unittest discover -s tests/unit -v`

Resultado final: **exit code 0; 19 pruebas ejecutadas, 18 pasaron, 1 omitida, 0 errores**.

La primera ejecución tras añadir casos dio 2 errores debidos a mocks que interceptaban validaciones de raíz antes de alcanzar las operaciones objetivo. Se corrigieron los mocks y se repitió la suite completa; el resultado final anterior corresponde a la segunda ejecución.

La única prueba omitida fue `test_skips_symbolic_links_when_supported`, con razón exacta: `File symlinks are unavailable in this environment`. La prueba permanece activa y omite solo si Windows no permite crear el symlink. La exclusión de junctions se verificó con simulación controlada.

Cobertura añadida/verificada: entrada de configuración que es archivo; inicialización idempotente; tamaño negativo, rutas inválidas y datetime naive de ReplayFile; error de stat posterior a las comprobaciones de enlaces; exclusión de junctions; orden `casefold` y desempate con nombres simulados para sistemas que no permiten coexistencia de nombres diferenciados solo por mayúsculas.

### Evidencia independiente comunicada

Se comunicó una ejecución independiente en Linux/Python 3.13.5 con 13 pruebas, 13 pasadas, 0 errores y 0 omitidas. El registro de ejecución no está disponible en el repositorio ni se obtuvo en esta sesión; queda pendiente de confirmar y no se contabiliza como validación respaldada por artefacto.

### Dataset

Conteo acotado previamente observado: 108 REC en `poc/replays`, igual a la cifra histórica registrada. No se repitió durante este cierre.

### DP-750

El archivo del enunciado no aparece en el repositorio local y no hay Spaces disponibles en la sesión para consultarlo. No se actualizaron competencias ni se marcó cobertura como acreditada.

### Revisión estática

`git diff --check`: sin errores de whitespace.

## F02-S02 — ejecución local 2026-11-27

Comando desde el proyecto: `& 'python' -m unittest discover -s tests/unit -v`. Tras separar el modelo se ejecutaron 19 pruebas: 18 correctas, una omitida. Con los casos nuevos se ejecutaron 23: 22 correctas, una omitida, exit code 0. La omitida es la prueba de enlaces simbólicos, no disponibles para su creación en este entorno. Se usó el intérprete fuera del sandbox; `py` y la ruta documentada no estaban disponibles dentro.

Los casos temporales cubren SHA-256 de contenido vacío, conocido y mayor de 1 MiB; error de apertura, ausencia y lectura simulada; duplicados por contenido, mismos nombres con distinto contenido, selección determinista, trazabilidad, inmutabilidad y conservación de archivos. La integración del parser y la persistencia entre ejecuciones no están implementadas ni validadas. No se ejecutó una auditoría de REC reales. La suite es evidencia local, no prueba de compatibilidad con Databricks ni cobertura DP-750.

`git diff --check` ejecutado tras los cambios: exit code 0, sin errores de espacios; Git avisó de conversión futura LF a CRLF.

## F02-S03 — evidencia parcial

Suite `unittest discover -s tests/unit -v` con Python 3.12 fuera del sandbox: 25 pruebas, 24 correctas, una omitida por enlaces simbólicos. La integración usa subprocess simulado. Pendientes prueba real de R01/R02 y casos adicionales de fallo, incluida lectura de bloques. No se acredita cierre del sprint.

## F02-S03 — validación adicional 2026-11-27

Suite Python 3.12: 31 pruebas ejecutadas, 30 correctas y una omitida por indisponibilidad de enlaces simbólicos. Se cubrieron JSON ausente e inválido, timeout, código incorrecto, ejecutable ausente, modificación durante ejecución, limpieza, error en el segundo bloque y conflictos de destino incluso creados durante la extracción. La prueba local publicó mediante enlace duro y comprobó que el destino existente conserva sus bytes. La integración simulada y la preparación real con tres archivos produjeron dos únicos y un duplicado con referencia conservada.

Se copiaron exclusivamente R01 y R02 a un directorio temporal y se añadió una copia de R01. Sus SHA-256 coincidieron con INC-005: R01 `beef844ab81ea4b3e0de0301c99e7b0625a6c0fb4d65e929e6c9f9db47d3398e`, R02 `5f3d8ebc3221555cece77e381a35f32bcbe7f529b2738b293a5ccad481abd1a6`. Ambos intentos de extracción fallaron antes de ejecutar el parser con `WinError 4551`: una directiva de Control de aplicaciones bloquea el ejecutable. No se generaron JSON nuevos. Para completar la validación debe autorizarse el ejecutable mediante la política administrada del equipo y repetirse la extracción; no se ha eludido el control. El primer intento del guion de comprobación identificaba el archivo por nombre, pero el orden eligió la copia como referencia; se corrigió para identificarlo por hash.

La publicación mediante `os.link` necesita un sistema de archivos compatible con enlaces duros y permisos adecuados; temporal y destino están en el mismo directorio. La semántica y soporte en Databricks Volumes no se han validado: se deberá diseñar y probar allí una publicación segura sin sobrescritura antes de migrar. Las comprobaciones de hash no impiden modificaciones concurrentes transitorias. F02-S02 queda validado en su alcance local con integración simulada; F02-S03 permanece pendiente de validación real y aceptación.

Capturas pendientes para documentación F02: CAP-F02-01, suite y resumen, ejecutar desde el proyecto `python -m unittest discover -s tests/unit -v`, guardar `docs/assets/screenshots/f02_suite.png`; demuestra pruebas locales. CAP-F02-02, bloqueo del binario, ejecutar `poc\tools\r6-dissect-updated.exe --help`, guardar `docs/assets/screenshots/f02_bloqueo_parser.png`; muestra la restricción actual si se reproduce. CAP-F02-03, tras autorizar el binario, capturar las dos extracciones realizadas por ParserReplay y hashes verificados, guardar `docs/assets/screenshots/f02_extracciones_r01_r02.png`; demuestra integración y trazabilidad. Las capturas no existen todavía y no acreditan por sí mismas competencias DP-750.

## INC-007 — WSL y compilación Linux (2026-11-28)

El usuario informó de la reparación de WSL, instalación de Ubuntu 24.04 y Go, y verificación SHA-256 de la descarga de Go; estos pasos no se repitieron ni se verificó aquí el hash de dicha descarga. El acceso inicial desde el sandbox devolvió `Wsl/E_ACCESSDENIED`; con acceso ampliado se observaron x86_64, Python 3.12.3, Git 2.43.0, Go 1.27.4 linux/amd64, commit `dec19fa786a4591b63cb44e12891a51461915557`, árbol del parser limpio y requisito `go 1.26.0`.

Se intentó `GOPROXY=off GOTOOLCHAIN=local /usr/local/go/bin/go build -o "$HOME/six-f02-s03/r6-dissect" .` desde `poc/tools/parser-source`. Falló con `module lookup disabled by GOPROXY=off`: faltan módulos en caché. No se descargaron dependencias; no se generó binario ni SHA-256, ni se pudieron ejecutar `file`, `--help` o extracciones reales. La restricción de no instalar dependencias debe resolverse antes de continuar. INC-007 y F02-S03 siguen abiertas.

`python3 -m unittest discover -s tests/unit -v`: 32 pruebas correctas, ninguna omitida. La primera ejecución tras añadir la prueba de limpieza falló por un mock que interceptaba también el borrado inicial; se corrigió y se repitió la suite. `python3 tests/unit/test_hashing.py`: 3 correctas. Las pruebas simuladas verifican enlace duro y conflicto sin sobrescritura en Linux; falta verificar el flujo con el ejecutable real y conservar el JSON incompleto de R02. No se procesaron REC reales en esta sesión. La limpieza conserva el diagnóstico original si también falla el borrado; si falla tras una publicación correcta, propaga el error. Se simplificó el rechazo de constantes JSON inválidas y se movió `unittest.main` al final. `.gitignore` excluye el clon y nuevos ejecutables en `poc/tools`; los binarios ya versionados permanecen intactos.

Capturas pendientes, sin inventar evidencia (ejecutar desde la raíz del proyecto en Ubuntu; guardar bajo `docs/assets/screenshots/`):

| ID | Contenido y comando | Competencia | Archivo recomendado |
| --- | --- | --- | --- |
| F02-S03-01 | `uname -m; python3 --version; git --version; /usr/local/go/bin/go version; git -C poc/tools/parser-source rev-parse HEAD` | Entorno y trazabilidad | `f02-s03-01-entorno.png` |
| F02-S03-02 | `python3 -m unittest discover -s tests/unit -v` | Pruebas y calidad | `f02-s03-02-pruebas.png` |
| F02-S03-03 | Tras compilar: `sha256sum "$HOME/six-f02-s03/r6-dissect"; file "$HOME/six-f02-s03/r6-dissect"; "$HOME/six-f02-s03/r6-dissect" --help` | Trazabilidad del ejecutable | `f02-s03-03-binario.png` |

La captura del flujo real queda pendiente de realizar la validación y registrar un comando reproducible con sus resultados.

## Resolución INC-007 y cierre F02-S03 — 2026-11-28

Con autorización excepcional se ejecutaron `GOTOOLCHAIN=local GOPROXY=https://proxy.golang.org GOSUMDB=sum.golang.org /usr/local/go/bin/go mod download`, `go mod verify` (all modules verified) y `go build -mod=readonly` con Go 1.27.4. El árbol del parser permaneció limpio. Binario Linux ELF x86-64 estático: SHA-256 `af9419d7892884821d9e3f9a392924b9de055f0e122c625fbe5da9a6b48b25cd`; `file` lo identificó y `--help` mostró uso (código 1 por solicitud de ayuda). INC-007 resuelta para la ejecución local; Smart App Control no se modificó.

En un directorio temporal Linux se copiaron exclusivamente R01, R02 y una copia de R01. Discovery y deduplicación produjeron 2 únicos, 1 duplicado y 0 incidencias, con los hashes de REC de INC-005. ParserReplay extrajo ambos correctamente: R01 ronda 0, site B Lockers/B CCTV Room, ganador CAG, 14 eventos; R02 ronda 1, sin site ni ganador, sin eventos y con marcador sin cambio. No se infirió empate ni causa. Los JSON válidos se conservaron sin alterar durante la prueba y el conflicto posterior rechazó la publicación sin cambiar sus bytes. R01: 9299 bytes, SHA-256 `d2a938556ef90916554dd6c80594a8c98a8a61075eb9e5e43d3d4fdd3b87774e`; R02: 6120 bytes, SHA-256 `d099ae0c69cef47d7e8ebc596d3fc769233ab7415b7018a856d8b09c1f4a695e`. Los archivos temporales fueron eliminados al concluir; no son evidencia persistente. Publicación real y conflictos funcionaron en el sistema temporal Linux mediante enlace duro. F02-S03 cerrada en el alcance local; sigue pendiente validar semántica en Databricks Volumes.

Captura F02-S03-03: desde `poc/tools/parser-source`, ejecutar `GOTOOLCHAIN=local /usr/local/go/bin/go mod verify`, `sha256sum "$HOME/six-f02-s03/r6-dissect"`, `file "$HOME/six-f02-s03/r6-dissect"` y `"$HOME/six-f02-s03/r6-dissect" --help`; guardar como `docs/assets/screenshots/f02-s03-03-binario.png`. Captura del flujo real pendiente de repetir con un guion reproducible persistente; no existe captura actual.

Decisión: incorporar un entorno virtual Python `.venv` al comenzar F03; no se ha creado ni se ha iniciado F03.

## F02 — cierre técnico local y validación incremental

El diseño aprobado de manifiesto y coordinador se implementó en esta sesión. La suite completa se ejecutó en WSL/Python 3.12.3: 36 pruebas correctas, ninguna omitida. `scripts/validar_f02.py` verificó la identidad del parser, copió exclusivamente R01, R02 y una copia de R01 a un directorio temporal y ejecutó dos veces el motor. Primera: 3 descubiertos, 2 únicos, 1 duplicado, 2 extracciones y 2 registros PROCESADO. Segunda: 2 omitidos y 0 extracciones; sin errores ni conflictos. R02 mantuvo JSON válido con ronda 1, sin site, ganador ni eventos. Los hashes de REC originales y JSON no cambiaron. Resultado real y hashes: `resultado_validacion_f02.json`. Las pruebas del parser comprueban además conflicto y ausencia de sobrescritura; la validación real comprueba que la segunda ejecución no modifica los JSON. Los archivos de trabajo temporales se eliminaron.

Cierre técnico local alcanzado; aceptación documental y capturas pendientes. Capítulo técnico, instrucciones y tabla consolidada de capturas: `../../technical/02_ingesta.md`. La compatibilidad de enlaces duros y estrategia de publicación en Databricks Volumes sigue sin validar. No se inició F03; `.venv` queda pendiente para entonces.
