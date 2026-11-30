# Arquitectura de la entrega Databricks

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

El motor local genera JSON y manifiesto; se transfieren manualmente al Volume. El Job comienza en Bronze. Unity Catalog gobierna las capas. La adaptación a Spark independiente no forma parte de esta versión.
