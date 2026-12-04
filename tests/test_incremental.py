import requests
from src.ingestion.incremental import executar_incremental
from src.storage.armazenamento import Local, ler_json


def test_recuperacao(tmp_path):
    storage = Local(tmp_path)
    def falha(a, b):
        if a.endswith('02'):
            raise requests.Timeout()
        return []
    args = (storage, '2026-01-01', '2026-01-03')
    assert executar_incremental(*args, {'FLR': falha, 'GST': lambda *_: []})['falhas'] == 1
    assert ler_json(storage, 'estado/FLR.json')['ultima_data'] == '2026-01-01'
    assert ler_json(storage, 'estado/GST.json')['ultima_data'] == '2026-01-03'
    executar_incremental(*args, {'FLR': lambda *_: [], 'GST': lambda *_: []})
    assert len(storage.listar('bronze/')) == 6
    executar_incremental(*args, {'FLR': lambda *_: [], 'GST': lambda *_: []})
    assert len(storage.listar('bronze/')) == 6


def test_falha_gravacao(tmp_path):
    class Falha(Local):
        def gravar(self, chave, dados):
            if chave.startswith('bronze/'):
                raise OSError('falha')
            super().gravar(chave, dados)
    storage = Falha(tmp_path)
    assert executar_incremental(storage, '2026-01-01', '2026-01-01', {'FLR': lambda *_: []})['falhas'] == 1
    assert not storage.listar('estado/')


def test_resposta_invalida(tmp_path):
    storage = Local(tmp_path)
    resumo = executar_incremental(storage, '2026-01-01', '2026-01-01', {'FLR': lambda *_: {'erro': 'x'}, 'GST': lambda *_: []})
    assert resumo['falhas'] == 1
    assert resumo['sucessos'] == 1
    assert ler_json(storage, 'estado/GST.json')['ultima_data'] == '2026-01-01'
