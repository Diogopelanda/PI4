
import os

import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def obter_conexao():
    """Estabelece conexão com o banco de dados RotaSaúde."""

    conexao = mysql.connector.connect(
        host=os.getenv("BANCO_HOST", "127.0.0.1"),
        port=int(os.getenv("BANCO_PORTA", "3306")),
        user=os.getenv("BANCO_USUARIO", "root"),
        password=os.getenv("BANCO_SENHA", ""),
        database=os.getenv("BANCO_NOME", "rotasaude"),
        charset="utf8mb4",
        connection_timeout=5
    )

    return conexao
