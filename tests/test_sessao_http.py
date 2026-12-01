import pytest
import requests
from requests.adapters import HTTPAdapter

from src.ingestion.donki_client import (
    buscar_eventos_flr,
    buscar_eventos_cme,
    buscar_eventos_gst,
    criar_sessao_http,
)

COLETORES = [
    pytest.param(buscar_eventos_flr, id="FLR"),
    pytest.param(buscar_eventos_cme, id="CME"),
    pytest.param(buscar_eventos_gst, id="GST"),
]

def test_criar_sessao_http_configurada():
    sessao = criar_sessao_http()
    try:
        assert isinstance(sessao, requests.Session)
        adaptador = sessao.get_adapter("https://ccmc.gsfc.nasa.gov")
        assert isinstance(adaptador, HTTPAdapter)
        retry = adaptador.max_retries
        assert retry.total == 2
        assert retry.backoff_factor == 1
        assert set(retry.status_forcelist) == {429, 500, 502, 503, 504}
    finally:
        sessao.close()

@pytest.mark.parametrize("coletor", COLETORES)
@pytest.mark.parametrize("cenario", ["sucesso", "erro_http", "erro_conexao"])
def test_sessao_fecha_apos_consulta(monkeypatch, coletor, cenario):
    sessoes_fechadas = []
    original_close = requests.Session.close

    def registrar_fechamento(self):
        sessoes_fechadas.append(self)
        return original_close(self)

    def simular_get(self, url, **kwargs):
        assert kwargs["timeout"] == 10
        assert kwargs["params"] == {
            "startDate": "2026-10-01",
            "endDate": "2026-10-31",
        }
        if cenario == "erro_conexao":
            raise requests.exceptions.ConnectionError("Falha de conexao simulada")

        resposta = requests.Response()
        resposta.status_code = 200 if cenario == "sucesso" else 404
        resposta.url = url
        resposta._content = b'[{"evento": "simulado"}]'
        return resposta

    monkeypatch.setattr(requests.Session, "close", registrar_fechamento)
    monkeypatch.setattr(requests.Session, "get", simular_get)

    if cenario == "sucesso":
        assert coletor("2026-10-01", "2026-10-31") == [{"evento": "simulado"}]
    elif cenario == "erro_http":
        with pytest.raises(requests.exceptions.HTTPError):
            coletor("2026-10-01", "2026-10-31")
    else:
        with pytest.raises(requests.exceptions.ConnectionError):
            coletor("2026-10-01", "2026-10-31")

    assert len(sessoes_fechadas) == 1, "A sessao deve ser encerrada exatamente uma vez"
