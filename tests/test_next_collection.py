"""Bonus opcional: calculo independente, sem integracao no executor."""

import pytest

from src.ingestion.next_collection import determinar_proximo_periodo


@pytest.mark.parametrize(
    "ultima,limite,esperado",
    [
        ("2026-10-08", "2026-10-10", ("2026-10-09", "2026-10-10")),
        ("2026-10-10", "2026-10-10", None),
        ("2026-01-31", "2026-02-02", ("2026-02-01", "2026-02-02")),
        ("2024-02-28", "2024-03-01", ("2024-02-29", "2024-03-01")),
    ],
    ids=["novos-dias", "sem-novos-dias", "virada-mes", "bissexto"],
)
def test_proximo_periodo(ultima, limite, esperado):
    assert determinar_proximo_periodo(ultima, limite) == esperado


@pytest.mark.parametrize("ultima,limite", [
    ("2026-11-01", "2026-10-01"),
    ("2026-02-30", "2026-03-01"),
])
def test_entrada_invalida(ultima, limite):
    with pytest.raises(ValueError):
        determinar_proximo_periodo(ultima, limite)
