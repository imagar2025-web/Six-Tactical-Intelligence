# Lakeflow Job

Según los resultados comunicados, el Job se ejecutó manualmente en Serverless con environment version 6 y seis tareas secuenciales:

`01_bronze → 05_validacion_bronze → 02_silver → 06_validacion_silver → 03_gold → 07_validacion_gold`.

La ejecución satisfactoria comunicada duró 4 minutos y 39 segundos, con seis tareas satisfactorias, 212 consultas, 17.992 filas leídas y 1.362 filas escritas acumuladas. Una prueba controlada con `catalogo-invalido` duró 17 segundos: Bronze falló y las tareas dependientes no se ejecutaron. Una ejecución distinta fue cancelada por el usuario y no corresponde al fallo controlado. No se ha acreditado una ejecución de recuperación en este registro. Los resultados proceden de capturas comunicadas; no se verificó el workspace durante esta tarea.

El historial muestra 18 segundos para el fallo y el detalle 17; la diferencia se conserva como se observó. Los recuentos del Job son acumulados, no filas únicas. La opción de optimización visible no constituye una comparación de rendimiento.

![Configuración y dependencias del Job](../assets/screenshots/job-01-configuracion.png)

Figura 1. Seis tareas secuenciales en Serverless y environment version 6.

![Historial del Job](../assets/screenshots/job-03-historial.png)

Figura 2. Ejecuciones satisfactoria, cancelada y fallo controlado como registros distintos.

![Ejecución satisfactoria del Job](../assets/screenshots/job-02-ejecucion-correcta.png)

Figura 3. Seis tareas satisfactorias, duración y métricas acumuladas; identificadores ocultos.

![Fallo controlado del Job](../assets/screenshots/job-04-fallo-controlado.png)

Figura 4. Fallo en Bronze y tareas dependientes sin ejecutar; identificadores ocultos.
