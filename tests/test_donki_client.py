import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import Mock, patch

import pytest
import requests
from requests.exceptions import HTTPError, RetryError

from src.ingestion.donki_client import buscar_eventos_flr, buscar_eventos_cme

DATAS = ("2026-11-01", "2026-11-05")

EVENTO_FLR = {"flrID": "2026-11-05T18:21:00-FLR-001", "classType": "M3.5"}
EVENTO_CME = {
    "activityID": "2026-11-05T20:00:00-CME-001",
    "startTime": "2026-11-05T20:00Z",
    "cmeAnalyses": [
        {"isMostAccurate": False, "speed": 798.0, "enlilList": []},
        {"isMostAccurate": True, "speed": 915.0,
         "enlilList": [{"impactList": [{"location": "BepiColombo"}]}]},
    ],
    "linkedEvents": [{"activityID": EVENTO_FLR["flrID"]}],
}


@pytest.mark.parametrize(
    "coletor,eventos",
    [(buscar_eventos_flr, [EVENTO_FLR]), (buscar_eventos_cme, [EVENTO_CME])],
    ids=["FLR", "CME"],
)
def test_http_200_com_eventos(coletor, eventos):
    resposta = Mock()
    resposta.status_code = 200
    resposta.json.return_value = eventos

    with patch("src.ingestion.donki_client.requests.Session.get", return_value=resposta) as mock_get:
        resultado = coletor(*DATAS)

    assert resultado == eventos
    mock_get.assert_called_once()
    assert mock_get.call_args.kwargs["params"] == {
        "startDate": DATAS[0], "endDate": DATAS[1]
    }
    assert mock_get.call_args.kwargs["timeout"] == 10
    resposta.raise_for_status.assert_called_once()
    resposta.json.assert_called_once()

    if coletor is buscar_eventos_cme:
        assert len(resultado[0]["cmeAnalyses"]) == 2
        assert resultado[0]["cmeAnalyses"][1]["enlilList"][0]["impactList"][0]["location"] == "BepiColombo"


@pytest.mark.parametrize("coletor", [buscar_eventos_flr, buscar_eventos_cme], ids=["FLR", "CME"])
def test_http_200_lista_vazia(coletor):
    resposta = Mock()
    resposta.status_code = 200
    resposta.json.return_value = []

    with patch("src.ingestion.donki_client.requests.Session.get", return_value=resposta):
        assert coletor(*DATAS) == []

    resposta.raise_for_status.assert_called_once()
    resposta.json.assert_called_once()


@pytest.mark.parametrize("coletor", [buscar_eventos_flr, buscar_eventos_cme], ids=["FLR", "CME"])
@pytest.mark.parametrize("status", [404, 500])
def test_erro_http(coletor, status):
    resposta = Mock()
    resposta.status_code = status
    resposta.raise_for_status.side_effect = HTTPError(f"HTTP {status}")

    with patch("src.ingestion.donki_client.requests.Session.get", return_value=resposta):
        with pytest.raises(HTTPError):
            coletor(*DATAS)

    resposta.raise_for_status.assert_called_once()
    resposta.json.assert_not_called()


@pytest.fixture
def servidor_simulado():
    servidores = []

    def criar(statuses):
        estado = {"chamadas": 0}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                indice = estado["chamadas"]
                estado["chamadas"] += 1
                status = statuses[min(indice, len(statuses) - 1)]
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps([EVENTO_FLR] if status == 200 else {"erro": status}).encode())

            def log_message(self, *args):
                pass

        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=servidor.serve_forever, daemon=True)
        thread.start()
        servidores.append((servidor, thread))
        return f"http://127.0.0.1:{servidor.server_port}/teste", estado

    yield criar

    for servidor, thread in servidores:
        servidor.shutdown()
        servidor.server_close()
        thread.join(timeout=2)


def chamar_com_servidor_local(coletor, endereco):
    """Redireciona apenas o teste para localhost sem modificar o coletor NASA."""
    get_original = requests.Session.get

    def get_redirecionado(sessao, url, **kwargs):
        return get_original(sessao, endereco, **kwargs)

    # O coletor monta o HTTPAdapter para HTTPS. Associamos o mesmo adaptador ao HTTP local.
    mount_original = requests.Session.mount

    def mount_local(sessao, prefixo, adaptador):
        mount_original(sessao, prefixo, adaptador)
        if prefixo == "https://":
            mount_original(sessao, "http://", adaptador)

    with patch("src.ingestion.donki_client.requests.Session.get", autospec=True, side_effect=get_redirecionado), \
         patch("src.ingestion.donki_client.requests.Session.mount", autospec=True, side_effect=mount_local), \
         patch("urllib3.util.retry.time.sleep", return_value=None):
        return coletor(*DATAS)


@pytest.mark.parametrize("coletor", [buscar_eventos_flr, buscar_eventos_cme], ids=["FLR", "CME"])
def test_retry_recupera_apos_falhas(coletor, servidor_simulado):
    endereco, estado = servidor_simulado([500, 503, 200])
    assert chamar_com_servidor_local(coletor, endereco) == [EVENTO_FLR]
    assert estado["chamadas"] == 3


@pytest.mark.parametrize("coletor", [buscar_eventos_flr, buscar_eventos_cme], ids=["FLR", "CME"])
def test_retry_esgota_tentativas(coletor, servidor_simulado):
    endereco, estado = servidor_simulado([500, 500, 500])
    with pytest.raises(RetryError):
        chamar_com_servidor_local(coletor, endereco)
    assert estado["chamadas"] == 3


@pytest.mark.parametrize("coletor", [buscar_eventos_flr, buscar_eventos_cme], ids=["FLR", "CME"])
def test_http_404_sem_retry(coletor, servidor_simulado):
    endereco, estado = servidor_simulado([404])
    with pytest.raises(HTTPError):
        chamar_com_servidor_local(coletor, endereco)
    assert estado["chamadas"] == 1
