import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from src.storage.armazenamento import Local, S3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bucket')
    parser.add_argument('--local', default='dados')
    parser.add_argument('--saida', default='dashboard.html')
    args = parser.parse_args()
    import pandas as pd
    import plotly.express as px
    storage = S3(args.bucket) if args.bucket else Local(args.local)
    with TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / 'gold.parquet'
        arquivo.write_bytes(storage.ler('gold/atividade_diaria/dados.parquet'))
        dados = pd.read_parquet(arquivo).sort_values('dia')
    graficos = [px.bar(dados, x='dia', y='total_eventos', color='fonte', title='Eventos por dia'),
                px.line(dados[dados.fonte == 'CME'], x='dia', y='velocidade_maxima', title='Velocidade máxima CME (km/s)'),
                px.line(dados[dados.fonte == 'GST'], x='dia', y='kp_maximo', title='Índice Kp máximo')]
    html = '<html lang="pt-BR"><meta charset="utf-8"><title>NASA Space Weather</title><h1>NASA Space Weather</h1>'
    for i, grafico in enumerate(graficos):
        html += grafico.to_html(full_html=False, include_plotlyjs=(i == 0))
    Path(args.saida).write_text(html + '</html>', encoding='utf-8')


if __name__ == '__main__':
    main()
