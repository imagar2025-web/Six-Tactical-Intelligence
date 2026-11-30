# Validaciones

- [Registro histórico F02](VALIDATION.md): pruebas y resolución de incidencias.
- [Resultado de ejecución F02](resultado_validacion_f02.json): tres entradas, dos contenidos únicos, segunda ejecución sin nuevas extracciones.
- [Pruebas unitarias](../../tests/unit/) y [validaciones Databricks](../../notebooks/).

Desde la raíz: `python -m unittest discover -s tests/unit -v`. Las pruebas Spark necesitan PySpark y Java compatibles; sin PySpark se omiten las correspondientes. Los resultados históricos no certifican una nueva ejecución del repositorio reorganizado.
