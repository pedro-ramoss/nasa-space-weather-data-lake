"""Bloco 1: testes de janelas, todos independentes da internet."""

from datetime import date, timedelta

import pytest

from src.ingestion.date_windows import gerar_janelas


@pytest.mark.parametrize(
    "inicio,fim,tamanho,esperado",
    [
        ("2026-01-01", "2026-01-14", 7,
         [("2026-01-01", "2026-01-07"), ("2026-01-08", "2026-01-14")]),
        ("2026-01-01", "2026-01-20", 7,
         [("2026-01-01", "2026-01-07"), ("2026-01-08", "2026-01-14"), ("2026-01-15", "2026-01-20")]),
        ("2026-01-01", "2026-01-01", 7, [("2026-01-01", "2026-01-01")]),
        ("2026-01-30", "2026-02-03", 3,
         [("2026-01-30", "2026-02-01"), ("2026-02-02", "2026-02-03")]),
        ("2024-02-28", "2024-03-01", 2,
         [("2024-02-28", "2024-02-29"), ("2024-03-01", "2024-03-01")]),
        ("2026-12-30", "2027-01-02", 2,
         [("2026-12-30", "2026-12-31"), ("2027-01-01", "2027-01-02")]),
        ("9999-12-31", "9999-12-31", 1,
         [("9999-12-31", "9999-12-31")]),
    ],
    ids=["14-dias", "20-dias", "dia-unico", "virada-mes", "ano-bissexto", "virada-ano", "limite-date"],
)
def test_resultados_exatos(inicio, fim, tamanho, esperado):
    assert gerar_janelas(inicio, fim, tamanho) == esperado


@pytest.mark.parametrize(
    "inicio,fim,tamanho",
    [
        ("2026-01-20", "2026-01-01", 7),
        ("2026-01-01", "2026-01-20", 0),
        ("2026-01-01", "2026-01-20", -2),
        ("2026-01-01", "2026-01-20", 1.5),
        ("2026-01-01", "2026-01-20", True),
        ("2026-02-30", "2026-03-01", 2),
        ("2026-01-01", "2026-13-01", 2),
        ("2026/01/01", "2026-01-20", 2),
        ("2026-1-1", "2026-01-20", 2),
        (None, "2026-01-20", 2),
    ],
)
def test_entradas_invalidas(inicio, fim, tamanho):
    with pytest.raises(ValueError):
        gerar_janelas(inicio, fim, tamanho)


@pytest.mark.parametrize(
    "inicio,fim,tamanho",
    [
        ("2026-01-01", "2026-01-20", 7),
        ("2026-01-30", "2026-02-03", 3),
        ("2024-02-28", "2024-03-01", 2),
        ("2026-12-30", "2027-01-02", 3),
        ("2023-01-01", "2026-12-31", 60),
        ("2026-01-01", "2026-01-10", 1),
    ],
)
def test_invariantes_sem_lacunas_ou_sobreposicoes(inicio, fim, tamanho):
    janelas = gerar_janelas(inicio, fim, tamanho)
    assert janelas[0][0] == inicio
    assert janelas[-1][1] == fim

    todos_os_dias = []
    for indice, (inicio_janela, fim_janela) in enumerate(janelas):
        a = date.fromisoformat(inicio_janela)
        b = date.fromisoformat(fim_janela)
        assert 1 <= (b - a).days + 1 <= tamanho
        if indice > 0:
            anterior = date.fromisoformat(janelas[indice - 1][1])
            assert a == anterior + timedelta(days=1)
        for deslocamento in range((b - a).days + 1):
            todos_os_dias.append(a + timedelta(days=deslocamento))

    a = date.fromisoformat(inicio)
    b = date.fromisoformat(fim)
    esperado = [a + timedelta(days=n) for n in range((b - a).days + 1)]
    assert todos_os_dias == esperado
