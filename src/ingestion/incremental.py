import logging
from datetime import timedelta

import requests

from src.ingestion.date_windows import interpretar_data, gerar_janelas
from src.ingestion.donki_client import buscar_eventos_flr, buscar_eventos_cme, buscar_eventos_gst
from src.ingestion.next_collection import determinar_proximo_periodo
from src.storage.armazenamento import gravar_json, ler_json


COLETORES = {'FLR': buscar_eventos_flr, 'CME': buscar_eventos_cme, 'GST': buscar_eventos_gst}


def executar_incremental(storage, inicio, fim, coletores=None, lookback=2):
    primeiro = interpretar_data(inicio)
    limite = interpretar_data(fim)
    if primeiro > limite or lookback < 0:
        raise ValueError('Periodo ou lookback invalido')
    resumo = {'sucessos': 0, 'falhas': 0, 'eventos': 0}
    for fonte, coletor in (COLETORES if coletores is None else coletores).items():
        chave_estado = f'estado/{fonte}.json'
        try:
            estado = ler_json(storage, chave_estado)
            ultima = interpretar_data(estado['ultima_data'])
            if estado['inicio'] != inicio or ultima < primeiro or ultima > limite:
                raise ValueError('Checkpoint incompativel com o periodo')
            periodo = determinar_proximo_periodo(ultima.isoformat(), fim)
            proxima = interpretar_data(periodo[0]) if periodo else ultima + timedelta(days=1)
            atual = max(primeiro, proxima - timedelta(days=lookback))
        except FileNotFoundError:
            ultima = primeiro - timedelta(days=1)
            atual = primeiro
        if atual > limite:
            continue
        for dia, _ in gerar_janelas(atual.isoformat(), fim, 1):
            try:
                eventos = coletor(dia, dia)
                if not isinstance(eventos, list) or not all(isinstance(e, dict) for e in eventos):
                    raise ValueError('Resposta invalida')
                gravar_json(storage, f'bronze/{fonte}/{dia}.json', eventos)
                data = interpretar_data(dia)
                if data > ultima:
                    gravar_json(storage, chave_estado, {'inicio': inicio, 'ultima_data': dia})
                    ultima = data
                resumo['sucessos'] += 1
                resumo['eventos'] += len(eventos)
                logging.info('fonte=%s data=%s eventos=%s', fonte, dia, len(eventos))
            except (requests.RequestException, OSError, ValueError) as exc:
                logging.error('fonte=%s data=%s erro=%s', fonte, dia, type(exc).__name__)
                resumo['falhas'] += 1
                break
    return resumo
