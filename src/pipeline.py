import argparse
import logging
import os
from datetime import datetime, timezone, timedelta

from src.ingestion.incremental import executar_incremental
from src.storage.armazenamento import Local, S3


def lambda_handler(event, context):
    logging.getLogger().setLevel(logging.INFO)
    fim = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    resultado = executar_incremental(S3(os.environ['NASA_BUCKET']), os.environ['NASA_INICIO'], fim)
    if resultado['falhas']:
        raise RuntimeError(str(resultado))
    return resultado


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('etapa', choices=['ingestao', 'transformacao', 'completo'])
    parser.add_argument('--bucket')
    parser.add_argument('--local', default='dados')
    parser.add_argument('--inicio')
    parser.add_argument('--fim')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    storage = S3(args.bucket) if args.bucket else Local(args.local)
    if args.etapa != 'transformacao':
        if not args.inicio or not args.fim:
            parser.error('Informe inicio e fim')
        resultado = executar_incremental(storage, args.inicio, args.fim)
        print(resultado)
        if resultado['falhas']:
            raise SystemExit(1)
    if args.etapa != 'ingestao':
        from src.processing.transformacoes import transformar
        print(transformar(storage))


if __name__ == '__main__':
    main()
