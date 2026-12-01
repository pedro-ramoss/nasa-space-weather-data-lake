import json
from io import BytesIO

import pytest
import requests
from urllib3.connectionpool import HTTPSConnectionPool
from urllib3.exceptions import NewConnectionError
from urllib3.response import HTTPResponse

from src.ingestion.donki_client import (
    buscar_eventos_flr,
    buscar_eventos_cme,
    buscar_eventos_gst,
)


GST_EXEMPLO = {
    "gstID": "2026-10-10T15:00:00-GST-001",
    "startTime": "2026-10-10T15:00Z",
    "allKpIndex": [
        {"kpIndex": 7, "observedTime": "2026-10-10T18:00Z", "source": "NOAA"},
        {"kpIndex": 6.67, "observedTime": "2026-10-10T21:00Z", "source": "NOAA"},
    ],
    "linkedEvents": [{"activityID": "2026-10-10T14:33:00-IPS-001"}],
    "sentNotifications": [{"messageID": "20261010-AL-006"}],
    "versionId": 1,
}


def simular_api(monkeypatch, sequencia, dados=None):
    tentativas = []
    respostas = iter(sequencia)

    def responder(self, conexao, metodo, url, *args, **kwargs):
        resposta = next(respostas)
        tentativas.append({"metodo": metodo, "url": url, "resultado": resposta})
        if resposta == "sem_conexao":
            raise NewConnectionError(conexao, "Falha de conexão simulada")

        return HTTPResponse(
            body=BytesIO(json.dumps(dados if dados is not None else []).encode()),
            headers={"Content-Type": "application/json"},
            status=resposta,
            preload_content=False,
        )

    monkeypatch.setattr(HTTPSConnectionPool, "_make_request", responder)
    monkeypatch.setattr("urllib3.util.retry.time.sleep", lambda _: None)
    return tentativas


@pytest.mark.parametrize(
    "coletor, tipo, campo_id",
    [
        (buscar_eventos_flr, "FLR", "flrID"),
        (buscar_eventos_cme, "CME", "activityID"),
        (buscar_eventos_gst, "GST", "gstID"),
    ],
    ids=["FLR", "CME", "GST"],
)
def test_parametrizado_tres_coletores(monkeypatch, coletor, tipo, campo_id):
    dados = [{campo_id: "EVENTO-001", "campos_aninhados": [{"valor": 1}]}]
    tentativas = simular_api(monkeypatch, [200], dados)

    resultado = coletor("2026-10-01", "2026-10-31")

    assert resultado == dados
    assert len(tentativas) == 1
    assert tentativas[0]["metodo"] == "GET"
    assert f"/DONKI-API/get/{tipo}" in tentativas[0]["url"]
    assert "startDate=2026-10-01" in tentativas[0]["url"]
    assert "endDate=2026-10-31" in tentativas[0]["url"]


def test_gst_200_preserva_dois_kp_e_campos_aninhados(monkeypatch):
    tentativas = simular_api(monkeypatch, [200], [GST_EXEMPLO])

    resultado = buscar_eventos_gst("2026-10-01", "2026-10-31")

    assert resultado == [GST_EXEMPLO]
    assert len(resultado[0]["allKpIndex"]) == 2
    assert [item["kpIndex"] for item in resultado[0]["allKpIndex"]] == [7, 6.67]
    assert resultado[0]["linkedEvents"] == GST_EXEMPLO["linkedEvents"]
    assert resultado[0]["sentNotifications"] == GST_EXEMPLO["sentNotifications"]
    assert len(tentativas) == 1
