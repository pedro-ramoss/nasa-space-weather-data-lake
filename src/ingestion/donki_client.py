
import requests

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def criar_sessao_http():
    retry_config = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504]
    )

    adaptador = HTTPAdapter(max_retries=retry_config)

    sessao = requests.Session()
    sessao.mount("https://", adaptador)

    return sessao


def buscar_eventos_flr(data_inicio, data_fim):
    url = "https://ccmc.gsfc.nasa.gov/DONKI-API/get/FLR"

    params = {
        "startDate": data_inicio,
        "endDate": data_fim
    }

    with criar_sessao_http() as sessao:
        resposta = sessao.get(url, params=params, timeout=10)
        resposta.raise_for_status()
        return resposta.json()


def buscar_eventos_cme(data_inicio, data_fim):
    url = "https://ccmc.gsfc.nasa.gov/DONKI-API/get/CME"

    params = {
        "startDate": data_inicio,
        "endDate": data_fim
    }

    with criar_sessao_http() as sessao:
        resposta = sessao.get(url, params=params, timeout=10)
        resposta.raise_for_status()
        return resposta.json()


def buscar_eventos_gst(data_inicio, data_fim):
    url = "https://ccmc.gsfc.nasa.gov/DONKI-API/get/GST"

    params = {
        "startDate": data_inicio,
        "endDate": data_fim
    }

    with criar_sessao_http() as sessao:
        resposta = sessao.get(url, params=params, timeout=10)
        resposta.raise_for_status()
        return resposta.json()


if __name__ == "__main__":
    eventos_flr = buscar_eventos_flr("2026-11-01", "2026-11-05")
    eventos_cme = buscar_eventos_cme("2026-11-01", "2026-11-05")
    eventos_gst = buscar_eventos_gst("2026-10-01", "2026-10-31")

    print(eventos_flr)
    print(eventos_cme)
    print(eventos_gst)
