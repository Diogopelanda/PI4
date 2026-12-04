"""Dados fictícios regenerados a cada consulta da demonstração pública."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import sqlite3


FUSO_DEMO = timezone(timedelta(hours=-3))


def encaixes_demo():
    hoje = datetime.now(FUSO_DEMO).date()
    amanha = (hoje + timedelta(days=1)).isoformat()
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.row_factory = sqlite3.Row
        banco.execute("""
            CREATE TABLE encaixes (
                id INTEGER PRIMARY KEY, protocolo TEXT, data_consulta TEXT,
                horario_consulta TEXT, local_embarque TEXT, local_tratamento TEXT,
                quantidade_passageiros INTEGER, status TEXT
            )
        """)
        banco.executemany("INSERT INTO encaixes VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
            (1, "ROT-DEMO-001", amanha, "09:00:00", "Unidade de Saúde Fictícia A",
             "Centro de Atendimento Simulado", 1, "LISTA_ENCAIXE"),
            (2, "ROT-DEMO-002", amanha, None, "Unidade de Saúde Fictícia B",
             "Hospital Simulado", 2, "LISTA_ENCAIXE"),
            (3, "ROT-DEMO-003", hoje.isoformat(), "10:00:00", "Unidade de Saúde Fictícia A",
             "Hospital Simulado", 1, "LISTA_ENCAIXE"),
        ])
        return [dict(registro, tipo_solicitacao="ELETIVA") for registro in banco.execute("""
            SELECT id, protocolo, data_consulta, horario_consulta, local_embarque,
                   local_tratamento, quantidade_passageiros, status
            FROM encaixes
            WHERE data_consulta = ? AND status = 'LISTA_ENCAIXE'
            ORDER BY horario_consulta IS NULL, horario_consulta, id
        """, (amanha,))]
