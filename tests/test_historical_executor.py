"""Bloco 2: coletores simulados; nenhuma consulta HTTP real."""

import requests
import pytest

import src.ingestion.historical_executor as modulo
from src.ingestion.historical_executor import executar_historico


def test_execucao_sequencial_tres_fontes_duas_janelas(capsys):
    ordem = []
    dados = {
        "FLR": [{"flrID": "F1", "linkedEvents": [{"activityID": "C1"}]}],
        "CME": [{"activityID": "C1", "cmeAnalyses": [{"speed": 915}]}],
        "GST": [{"gstID": "G1", "allKpIndex": [{"kpIndex": 7}, {"kpIndex": 6.67}]}],
    }

    def construir(fonte):
        def coletor(inicio, fim):
            ordem.append((fonte, inicio, fim))
            return dados[fonte]
        return coletor

    saida = executar_historico("2026-10-09", "2026-10-10", 1,
                               coletores={fonte: construir(fonte) for fonte in dados})

    assert ordem == [
        (fonte, dia, dia)
        for dia in ("2026-10-09", "2026-10-10")
        for fonte in ("FLR", "CME", "GST")
    ]
    assert saida["resumo"] == {
        "total": 6, "sucessos": 6, "vazios": 0, "falhas": 0, "total_eventos": 6
    }
    # O JSON aninhado original nao pode ser achatado, modificado nem perdido.
    assert saida["resultados"][2]["eventos"] is dados["GST"]
    assert len(saida["resultados"][2]["eventos"][0]["allKpIndex"]) == 2
    assert capsys.readouterr().out.count("[SUCESSO]") == 6


@pytest.mark.parametrize("tipo_erro", [requests.exceptions.Timeout, requests.exceptions.HTTPError,
                                       requests.exceptions.ConnectionError])
def test_falha_esperada_nao_impede_proximas_unidades(tipo_erro):
    chamadas = []

    def flr(inicio, fim):
        chamadas.append(("FLR", inicio, fim))
        if inicio == "2026-10-09":
            raise tipo_erro("Falha simulada")
        return [{"flrID": "F1"}]

    def gst(inicio, fim):
        chamadas.append(("GST", inicio, fim))
        return []

    saida = executar_historico("2026-10-09", "2026-10-10", 1,
                               coletores={"FLR": flr, "GST": gst})

    assert len(chamadas) == 4
    assert [r["status"] for r in saida["resultados"]] == ["falha", "vazio", "sucesso", "vazio"]
    assert saida["resultados"][0]["eventos"] is None
    assert tipo_erro.__name__ in saida["resultados"][0]["erro"]
    assert saida["resumo"] == {
        "total": 4, "sucessos": 1, "vazios": 2, "falhas": 1, "total_eventos": 1
    }


@pytest.mark.parametrize("erro", [ValueError("Erro de programacao"), RuntimeError("Erro inesperado")])
def test_erros_de_programacao_nao_sao_escondidos(erro):
    def quebrado(*args):
        raise erro

    with pytest.raises(type(erro), match=str(erro)):
        executar_historico("2026-10-09", "2026-10-10", 1, coletores={"FLR": quebrado})


def test_retorno_json_invalido_nao_e_tratado_como_sucesso():
    with pytest.raises(TypeError, match="lista JSON"):
        executar_historico("2026-10-09", "2026-10-09", 1,
                           coletores={"GST": lambda a, b: {"gstID": "nao-e-lista"}})


@pytest.mark.parametrize("coletores", [{}, {"FLR": "nao-callable"}, {None: lambda *_: []}])
def test_configuracoes_invalidas_de_coletores(coletores):
    with pytest.raises(ValueError):
        executar_historico("2026-10-09", "2026-10-10", 1, coletores=coletores)


def test_integra_verdadeiros_coletores_por_padrao_usando_mocks(monkeypatch):
    chamadas = []

    def falso(fonte):
        def coletor(inicio, fim):
            chamadas.append((fonte, inicio, fim))
            return []
        return coletor

    monkeypatch.setattr(modulo, "buscar_eventos_flr", falso("FLR"))
    monkeypatch.setattr(modulo, "buscar_eventos_cme", falso("CME"))
    monkeypatch.setattr(modulo, "buscar_eventos_gst", falso("GST"))

    saida = executar_historico("2026-10-09", "2026-10-10", 1)
    assert len(chamadas) == 6
    assert {nome for nome, *_ in chamadas} == {"FLR", "CME", "GST"}
    assert saida["resumo"]["vazios"] == 6
    assert saida["resumo"]["falhas"] == 0
