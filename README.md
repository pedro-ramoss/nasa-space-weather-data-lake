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

## Execução

Python 3.12 e Java 17 recomendados. O perfil AWS deve ser configurado fora do repositório. Os endpoints CCMC não precisam de chave NASA.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m src.pipeline completo --inicio 2026-10-09 --fim 2026-10-10
python -m src.dashboard
```

O modo local consulta a NASA real e escreve em `dados/`. Para S3, após configurar o bucket e as permissões, use:

```bash
export AWS_PROFILE=nasa-dev
export AWS_DEFAULT_REGION=us-east-1
python -m src.pipeline completo --bucket SEU_BUCKET --inicio 2026-10-09 --fim 2026-10-10
python -m src.dashboard --bucket SEU_BUCKET
```

Mantenha a mesma data inicial em execuções incrementais e avance a data final. Não execute dois escritores simultaneamente. A ingestão revisita dois dias recentes, substitui arquivos diários e só avança o checkpoint após gravar os dados. Respostas vazias também são persistidas. Falhas interrompem a fonte afetada sem pular datas.

Silver normaliza identificadores, timestamps e indicadores, preserva o JSON original e deduplica por fonte e ID. Gold agrega por dia UTC e fonte. CME usa análises marcadas como mais precisas; GST usa o maior Kp informado. Valores ausentes permanecem nulos. Rejeições ficam em `qualidade/rejeitados.json`.

O processamento local carrega o histórico em memória e publica um Parquet por tabela. É adequado a um portfólio de pequeno volume, não a cargas distribuídas de grande escala. Não há transação entre as duas tabelas; em caso de falha, execute novamente a transformação antes de consultar. A janela de revisão não garante captura de alterações antigas.

## AWS e validação

Consulte [configuração AWS](docs/aws.md), [validação](docs/validacao.md) e [assuntos para estudo](docs/estudo.md). Nenhum recurso cloud foi provisionado como parte deste pacote. Os resultados reais devem ser registrados após execução.

[English overview](docs/README.en.md)
