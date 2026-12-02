from datetime import datetime, timedelta
import re


def interpretar_data(valor, nome="data"):
    if not isinstance(valor, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        raise ValueError(f"{nome} deve estar no formato YYYY-MM-DD.")
    try:
        return datetime.strptime(valor, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{nome} nao e uma data valida: {valor}.") from exc


def gerar_janelas(data_inicio, data_fim, tamanho_janela):
    inicio = interpretar_data(data_inicio, "data_inicio")
    fim = interpretar_data(data_fim, "data_fim")

    if inicio > fim:
        raise ValueError("A data inicial nao pode ser maior que a final.")
    if isinstance(tamanho_janela, bool) or not isinstance(tamanho_janela, int) or tamanho_janela <= 0:
        raise ValueError("O tamanho da janela deve ser um inteiro positivo.")

    janelas = []
    atual = inicio

    while atual <= fim:
        dias_restantes = (fim - atual).days + 1
        fim_da_janela = (
            fim if tamanho_janela >= dias_restantes
            else atual + timedelta(days=tamanho_janela - 1)
        )
        janelas.append((atual.isoformat(), fim_da_janela.isoformat()))
        if fim_da_janela == fim:
            break
        atual = fim_da_janela + timedelta(days=1)

    return janelas
