import pytest
from src.storage.armazenamento import Local, gravar_json


def test_transformacao(tmp_path):
    pytest.importorskip('pyspark')
    from src.processing.transformacoes import transformar
    storage = Local(tmp_path)
    evento = {'flrID': 'F1', 'beginTime': '2026-01-01T12:00Z', 'classType': 'M1.0'}
    gravar_json(storage, 'bronze/FLR/2026-01-01.json', [evento, evento, {}])
    assert transformar(storage) == {'eventos': 1, 'rejeitados': 1}
    assert storage.ler('gold/atividade_diaria/dados.parquet')[:4] == b'PAR1'
