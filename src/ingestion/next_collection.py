from datetime import timedelta

from src.ingestion.date_windows import interpretar_data


def determinar_proximo_periodo(ultima_data_concluida, data_limite):
    ultima = interpretar_data(ultima_data_concluida, "ultima_data_concluida")
    limite = interpretar_data(data_limite, "data_limite")
    if ultima > limite:
        raise ValueError("A ultima coleta nao pode ser posterior a data limite.")

    proxima = ultima + timedelta(days=1)
    if proxima > limite:
        return None
    return proxima.isoformat(), limite.isoformat()
