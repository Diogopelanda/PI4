"""Testes do agente e dos cadastros, executados com unittest."""

import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from agente import ModeloIndisponivel, montar_resposta
from app import app, obter_conexao


REGISTRO = {
    "id": 2,
    "protocolo": "ROT-TESTE-002",
    "data_consulta": "2026-12-05",
    "horario_consulta": None,
    "local_embarque": "Unidade fictícia",
    "local_tratamento": "Hospital fictício",
    "quantidade_passageiros": 1,
}


class TesteAgente(unittest.TestCase):
    def setUp(self):
        self.cliente = app.test_client()

    def test_identifica_campo_ausente(self):
        mensagem, registros = montar_resposta("pendencias", "Dados faltantes?", None, [REGISTRO])
        self.assertIn("ROT-TESTE-002 (ID 2)", mensagem)
        self.assertIn("Horário", mensagem)
        self.assertEqual(registros, [REGISTRO])

    def test_rascunho_cita_protocolo_e_mantem_vaga_pendente(self):
        protocolo = REGISTRO["protocolo"]
        mensagem, registros = montar_resposta(
            "rascunho", f"Rascunho para {protocolo}", protocolo, [REGISTRO]
        )
        self.assertIn(f"{protocolo} (ID 2)", mensagem)
        self.assertIn("Horário: não informado", mensagem)
        self.assertIn("depende da avaliação da Central", mensagem)
        self.assertEqual(registros, [REGISTRO])

    def test_rascunho_nao_aceita_protocolo_inventado_pelo_modelo(self):
        _, registros = montar_resposta("rascunho", "Prepare um rascunho.", REGISTRO["protocolo"], [REGISTRO])
        self.assertEqual(registros, [])

    @patch("app.interpretar_pedido", return_value=("listar", None))
    def test_rota_apresenta_referencias_ou_lista_vazia(self, _modelo):
        for registros in ([REGISTRO], []):
            with self.subTest(registros=registros):
                resultado = app.json.response({"encaixes": registros}), 200
                with patch("app.consultar_encaixes_amanha", return_value=resultado):
                    resposta = self.cliente.post("/api/agente", json={"pergunta": "Quais os encaixes?"})
                self.assertEqual(resposta.status_code, 200)
                referencias = [{"id": 2, "protocolo": REGISTRO["protocolo"]}] if registros else []
                self.assertEqual(resposta.json["referencias"], referencias)
                if not registros:
                    self.assertIn("Não há encaixes", resposta.json["resposta"])

    @patch("app.interpretar_pedido", return_value=("fora_do_escopo", None))
    def test_pedido_fora_do_escopo_nao_consulta_banco(self, _modelo):
        with patch("app.consultar_encaixes_amanha") as consulta:
            resposta = self.cliente.post("/api/agente", json={"pergunta": "Confirme uma vaga"})
        self.assertEqual(resposta.json["acao"], "fora_do_escopo")
        consulta.assert_not_called()

    def test_indisponibilidade_e_entrada_invalida(self):
        pergunta = {"pergunta": "Liste os encaixes"}
        self.assertEqual(self.cliente.post("/api/agente", json=[]).status_code, 400)
        with patch("app.interpretar_pedido", side_effect=ModeloIndisponivel("teste")):
            self.assertEqual(self.cliente.post("/api/agente", json=pergunta).status_code, 503)
        with patch("app.interpretar_pedido", return_value=("listar", None)):
            with patch("app.consultar_encaixes_amanha", return_value=(None, 500)):
                self.assertEqual(self.cliente.post("/api/agente", json=pergunta).status_code, 503)


class ConexaoDeTeste:
    """Mantém as operações da API na transação que o teste reverte."""

    def __init__(self, conexao):
        self.conexao = conexao

    def cursor(self, **opcoes):
        return self.conexao.cursor(**opcoes)

    def is_connected(self):
        return self.conexao.is_connected()

    def commit(self):
        pass

    def close(self):
        pass

    def start_transaction(self):
        pass

    def rollback(self):
        self.conexao.rollback()


@unittest.skipUnless(os.getenv("ROTASAUDE_TESTAR_BANCO") == "1", "Integração com MariaDB desativada.")
class TesteBanco(unittest.TestCase):
    def test_encaixe_filtrado_e_viagem_gravada_com_vinculo(self):
        with obter_conexao() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("SELECT DATABASE()")
                self.assertEqual(cursor.fetchone()[0], "rotasaude_demo")
                conexao.commit()
                conexao.start_transaction()
                try:
                    self.verificar_cadastros(conexao, cursor)
                finally:
                    conexao.rollback()

    def verificar_cadastros(self, conexao, cursor):
        cursor.execute("""
            SELECT DATE_ADD(CURDATE(), INTERVAL 1 DAY), CURDATE(),
                (SELECT id FROM unidades_saude WHERE ativa = 1 ORDER BY id LIMIT 1),
                (SELECT id FROM veiculos WHERE ativo = 1 AND situacao = 'DISPONIVEL'
                    AND capacidade >= 1 ORDER BY id LIMIT 1)
        """)
        amanha, hoje, unidade, veiculo = cursor.fetchone()
        self.assertIsNotNone(unidade, "Cadastre uma unidade fictícia ativa.")
        self.assertIsNotNone(veiculo, "Cadastre um veículo fictício disponível.")
        tag = uuid4().hex[:10]
        campos = {
            "codigo_paciente": f"FICTICIO-{tag}", "unidade_id": unidade,
            "tipo_solicitacao": "ELETIVA", "profissao_solicitante": "OUTRO",
            "tipo_atendimento": "CONSULTA", "descricao_atendimento": "Consulta fictícia",
            "horario_consulta": "09:00", "local_tratamento": "Destino fictício",
            "local_embarque": "Embarque fictício",
        }
        with patch("app.obter_conexao", return_value=ConexaoDeTeste(conexao)):
            cliente = app.test_client()
            criados = {}
            for sufixo, rota, data in [
                ("E", "/api/encaixes", amanha),
                ("H", "/api/encaixes", hoje),
                ("S", "/api/solicitacoes", amanha),
            ]:
                resposta = cliente.post(rota, json=dict(campos, protocolo=f"QA-{tag}-{sufixo}", data_consulta=str(data)))
                self.assertEqual(resposta.status_code, 201, resposta.json)
                criados[sufixo] = resposta.json["id"]

            resposta = cliente.get("/api/encaixes/analise-amanha")
            self.assertEqual(resposta.status_code, 200)
            ids = {item["id"] for item in resposta.json["encaixes"]}
            self.assertIn(criados["E"], ids)
            self.assertNotIn(criados["H"], ids)
            self.assertNotIn(criados["S"], ids)

            # Um horário distante preserva a independência das viagens da demonstração.
            cursor.execute("SELECT DATE_ADD(CURDATE(), INTERVAL 3650 DAY)")
            data_viagem = cursor.fetchone()[0]
            cursor.execute("UPDATE solicitacoes SET data_consulta = %s WHERE id IN (%s, %s)",
                           (data_viagem, criados["E"], criados["S"]))
            viagem = dict(veiculo_id=veiculo, data_viagem=str(data_viagem),
                          saida_prevista="08:00", retorno_previsto="11:00")
            resposta = cliente.post("/api/viagens", json=dict(viagem, solicitacoes=[criados["E"]]))
            self.assertEqual(resposta.status_code, 409, resposta.json)
            resposta = cliente.post("/api/viagens", json=dict(viagem, solicitacoes=[criados["S"]]))
            self.assertEqual(resposta.status_code, 201, resposta.json)

        cursor.execute("""
            SELECT v.status, s.status
            FROM viagens v
            JOIN viagem_solicitacoes vs ON vs.viagem_id = v.id
            JOIN solicitacoes s ON s.id = vs.solicitacao_id
            WHERE v.id = %s AND s.id = %s
        """, (resposta.json["id_viagem"], criados["S"]))
        self.assertEqual(cursor.fetchone(), ("PLANEJADA", "AGENDADA"))
