import requests

from src.ingestion.date_windows import gerar_janelas
from src.ingestion.donki_client import (
    buscar_eventos_flr,
    buscar_eventos_cme,
    buscar_eventos_gst,
)


def executar_historico(data_inicio, data_fim, tamanho_janela, coletores=None):
    if coletores is None:
        coletores = {
            "FLR": buscar_eventos_flr,
            "CME": buscar_eventos_cme,
            "GST": buscar_eventos_gst,
        }

    if not coletores or not isinstance(coletores, dict):
        raise ValueError("Informe um dicionario nao vazio de coletores.")
    if not all(isinstance(nome, str) and nome and callable(fn) for nome, fn in coletores.items()):
        raise ValueError("Cada coletor precisa de nome e funcao validos.")

    janelas = gerar_janelas(data_inicio, data_fim, tamanho_janela)
    resultados = []
    resumo = {"total": 0, "sucessos": 0, "vazios": 0, "falhas": 0, "total_eventos": 0}

    for inicio, fim in janelas:
        for fonte, coletor in coletores.items():
            registro = {
                "fonte": fonte,
                "data_inicio": inicio,
                "data_fim": fim,
                "status": None,
                "quantidade_eventos": 0,
                "eventos": None,
                "erro": None,
            }
            try:
                eventos = coletor(inicio, fim)
            except requests.exceptions.RequestException as exc:
                registro["status"] = "falha"
                registro["erro"] = f"{type(exc).__name__}: {exc}"
                resumo["falhas"] += 1
            else:
                if not isinstance(eventos, list):
                    raise TypeError(f"O coletor {fonte} deve retornar uma lista JSON.")
                registro["eventos"] = eventos
                registro["quantidade_eventos"] = len(eventos)
                resumo["total_eventos"] += len(eventos)
                if eventos:
                    registro["status"] = "sucesso"
                    resumo["sucessos"] += 1
                else:
                    registro["status"] = "vazio"
                    resumo["vazios"] += 1

            resumo["total"] += 1
            resultados.append(registro)
            print(
                f"[{registro['status'].upper()}] {fonte} "
                f"{inicio} a {fim} | eventos={registro['quantidade_eventos']}"
                + (f" | erro={registro['erro']}" if registro["erro"] else "")
            )

    return {"resultados": resultados, "resumo": resumo}


if __name__ == "__main__":
    saida = executar_historico("2026-10-09", "2026-10-10", 1)
    print("\nRESUMO:", saida["resumo"])
