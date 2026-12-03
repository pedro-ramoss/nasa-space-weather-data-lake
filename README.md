# NASA Space Weather Data Lake

Pipeline de Engenharia de Dados para coleta e análise de eventos de clima espacial da NASA DONKI (FLR, CME e GST).

## Arquitetura

```mermaid
flowchart LR
 A[NASA DONKI] --> B[Python]
 B --> C[S3 Bronze JSON]
 B --> H[Checkpoint S3]
 C --> D[PySpark local]
 D --> E[S3 Silver Parquet]
 E --> F[S3 Gold Parquet]
 F --> G[Glue Catalog / Athena]
 F --> I[Dashboard HTML]
 J[EventBridge] --> K[Lambda]
 K --> B
 K --> L[CloudWatch]
```
