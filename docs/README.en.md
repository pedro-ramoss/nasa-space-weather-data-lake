# NASA Space Weather Data Lake

A small-scale data engineering portfolio pipeline for NASA DONKI solar flares, coronal mass ejections and geomagnetic storms. Python ingests raw JSON into local storage or Amazon S3 using daily deterministic keys and per-source checkpoints. Local PySpark produces deduplicated Silver and daily Gold Parquet tables. Athena external tables register metadata in Glue Data Catalog. A standalone HTML dashboard reads Gold data. Optional Lambda and EventBridge automate ingestion only.

See the root README for installation and commands. AWS deployment and live validation remain separate from the offline tests. This design assumes a single writer and a history small enough to fit in local memory.
