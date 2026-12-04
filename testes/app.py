import os
import re
from flask import Flask, jsonify, render_template, request
from mysql.connector import Error
from datetime import datetime
from agente import ModeloIndisponivel, interpretar_pedido, montar_resposta
from database import obter_conexao
from agendamento import validar_planejamento
from demo_publica import encaixes_demo

app = Flask(__name__)
app.config["DEMO_PUBLICA"] = os.getenv("ROTASAUDE_DEMO_PUBLICA") == "1"
ROTAS_DEMO = {"painel", "static", "verificar_sistema", "consultar_encaixes_amanha", "consultar_agente", "sugerir_agendamento", "confirmar_demo"}


@app.before_request
def restringir_rotas_na_demo():
    if app.config["DEMO_PUBLICA"] and request.endpoint not in ROTAS_DEMO:
        return jsonify({"erro": "Rota não disponível nesta demonstração."}), 404


@app.get("/")
def painel():
    return render_template("painel.html", demo_publica=app.config["DEMO_PUBLICA"])


@app.get("/api/saude")
def verificar_sistema():
    """Verifica se a aplicação está funcionando."""

    return jsonify({
        "situacao": "Funcionando",
        "projeto": "RotaSaúde"
    }), 200


@app.get("/api/unidades")
def listar_unidades():
    try:
        with obter_conexao() as conexao, conexao.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT id, nome FROM unidades_saude WHERE ativa = 1 ORDER BY nome")
            return jsonify({"unidades": cursor.fetchall()})
    except Error:
        app.logger.exception("Erro ao consultar unidades.")
        return jsonify({"erro": "Não foi possível consultar as unidades."}), 503


@app.get("/api/solicitacoes")
def listar_solicitacoes():
    """Lista as solicitações cadastradas no banco."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                s.id,
                s.protocolo,
                s.tipo_solicitacao,
                s.tipo_atendimento,
                s.quantidade_passageiros,

                DATE_FORMAT(
                    s.data_consulta, '%Y-%m-%d'
                ) AS data_consulta,

                TIME_FORMAT(
                    s.horario_consulta, '%H:%i:%s'
                ) AS horario_consulta,

                s.local_tratamento,
                s.local_embarque,
                s.status,
                u.nome AS unidade_solicitante

            FROM solicitacoes s

            INNER JOIN unidades_saude u
                ON s.unidade_id = u.id

            ORDER BY
                s.data_consulta,
                s.horario_consulta
        """

        cursor_sql.execute(comando_sql)
        solicitacoes = cursor_sql.fetchall()

        return jsonify({
            "total": len(solicitacoes),
            "solicitacoes": solicitacoes
        }), 200

    except Error as erro:
        app.logger.exception("Erro ao consultar solicitações.")

        return jsonify({
            "erro": "Não foi possível consultar as solicitações."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/solicitacoes", defaults={"status_inicial": "RECEBIDA"})
@app.post("/api/encaixes", defaults={"status_inicial": "LISTA_ENCAIXE"})
def cadastrar_solicitacao(status_inicial):
    """Cadastra uma nova solicitação de transporte."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Envie os dados da solicitação em formato JSON."
        }), 400

    campos_obrigatorios = [
        "protocolo",
        "codigo_paciente",
        "unidade_id",
        "tipo_solicitacao",
        "profissao_solicitante",
        "tipo_atendimento",
        "data_consulta",
        "horario_consulta",
        "local_tratamento",
        "local_embarque"
    ]

    campos_ausentes = [
        campo for campo in campos_obrigatorios
        if dados.get(campo) is None
        or dados.get(campo) == ""
    ]

    if campos_ausentes:
        return jsonify({
            "erro": "Existem campos obrigatórios não preenchidos.",
            "campos_ausentes": campos_ausentes
        }), 400

    # Validar os campos que devem receber textos.
    campos_texto = [
        "protocolo",
        "codigo_paciente",
        "tipo_solicitacao",
        "profissao_solicitante",
        "tipo_atendimento",
        "data_consulta",
        "horario_consulta",
        "local_tratamento",
        "local_embarque"
    ]

    for campo in campos_texto:
        if not isinstance(dados[campo], str):
            return jsonify({
                "erro": f"O campo {campo} deve conter texto."
            }), 400

    # Padronizar os textos.
    protocolo = dados["protocolo"].strip()
    codigo_paciente = dados["codigo_paciente"].strip()

    tipo_solicitacao = dados["tipo_solicitacao"].strip().upper()

    profissao = dados[
        "profissao_solicitante"
    ].strip().upper()

    tipo_atendimento = dados[
        "tipo_atendimento"
    ].strip().upper()

    local_tratamento = dados["local_tratamento"].strip()
    local_embarque = dados["local_embarque"].strip()

    # Verificar se os textos obrigatórios não ficaram vazios.
    textos_obrigatorios = {
        "protocolo": protocolo,
        "codigo_paciente": codigo_paciente,
        "local_tratamento": local_tratamento,
        "local_embarque": local_embarque
    }

    campos_vazios = [
        campo for campo, valor in textos_obrigatorios.items()
        if not valor
    ]

    if campos_vazios:
        return jsonify({
            "erro": "Existem campos obrigatórios sem preenchimento.",
            "campos_ausentes": campos_vazios
        }), 400

    # Validar tamanho dos campos conforme o banco.
    limites_campos = {
        "protocolo": 30,
        "codigo_paciente": 30,
        "local_tratamento": 180,
        "local_embarque": 180
    }

    for campo, limite in limites_campos.items():
        if len(textos_obrigatorios[campo]) > limite:
            return jsonify({
                "erro": f"O campo {campo} ultrapassa {limite} caracteres."
            }), 400

    # Validar o tipo da solicitação.
    if tipo_solicitacao not in ("ELETIVA", "URGENCIA"):
        return jsonify({
            "erro": "Tipo de solicitação inválido."
        }), 400

    if status_inicial == "LISTA_ENCAIXE" and tipo_solicitacao != "ELETIVA":
        return jsonify({"erro": "O cadastro direto de encaixe aceita solicitações eletivas."}), 400

    # Validar a profissão do solicitante.
    if profissao not in ("MEDICO", "ENFERMEIRO", "OUTRO"):
        return jsonify({
            "erro": "Profissão do solicitante inválida."
        }), 400

    # Validar a modalidade de atendimento.
    if tipo_atendimento not in (
        "CONSULTA",
        "HEMODIALISE",
        "OUTRO"
    ):
        return jsonify({
            "erro": "Tipo de atendimento inválido."
        }), 400

    # Urgências só podem ser solicitadas por médicos ou enfermeiros.
    if (
        tipo_solicitacao == "URGENCIA"
        and profissao not in ("MEDICO", "ENFERMEIRO")
    ):
        return jsonify({
            "erro": (
                "Solicitações de remoção de urgência "
                "devem ser realizadas por médicos ou enfermeiros."
            )
        }), 400

    # A descrição deve identificar a consulta ou outro atendimento.
    descricao_atendimento = dados.get("descricao_atendimento")

    if descricao_atendimento is not None:
        if not isinstance(descricao_atendimento, str):
            return jsonify({
                "erro": "A descrição do atendimento deve conter texto."
            }), 400

        descricao_atendimento = descricao_atendimento.strip()

    if (
        tipo_atendimento in ("CONSULTA", "OUTRO")
        and not descricao_atendimento
    ):
        return jsonify({
            "erro": (
                "Informe a especialidade da consulta "
                "ou a descrição do atendimento."
            )
        }), 400

    if descricao_atendimento and len(descricao_atendimento) > 160:
        return jsonify({
            "erro": "A descrição deve possuir até 160 caracteres."
        }), 400

    # Validar a quantidade de passageiros.
    quantidade_passageiros = dados.get(
        "quantidade_passageiros", 1
    )

    try:
        if isinstance(quantidade_passageiros, bool):
            raise ValueError

        if not isinstance(
            quantidade_passageiros, (int, str)
        ):
            raise ValueError

        quantidade_passageiros = int(
            quantidade_passageiros
        )

        if not 1 <= quantidade_passageiros <= 255:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "erro": (
                "A quantidade de passageiros deve ser "
                "um número inteiro entre 1 e 255."
            )
        }), 400

    # Validar data, horário e unidade solicitante.
    try:
        data_consulta = datetime.strptime(
            dados["data_consulta"], "%Y-%m-%d"
        ).date()

        horario_consulta = None

        for formato in ("%H:%M:%S", "%H:%M"):
            try:
                horario_consulta = datetime.strptime(
                    dados["horario_consulta"], formato
                ).time()
                break
            except ValueError:
                continue

        if horario_consulta is None:
            raise ValueError("Horário inválido.")

        unidade_id = int(dados["unidade_id"])

        if unidade_id <= 0:
            raise ValueError("Unidade inválida.")

    except (ValueError, TypeError):
        return jsonify({
            "erro": (
                "Verifique a data, o horário e a unidade informados."
            )
        }), 400

    # Validar a observação operacional.
    observacao_operacional = dados.get(
        "observacao_operacional"
    )

    if observacao_operacional is not None:
        if not isinstance(observacao_operacional, str):
            return jsonify({
                "erro": "A observação deve conter texto."
            }), 400

        observacao_operacional = observacao_operacional.strip()

        if len(observacao_operacional) > 500:
            return jsonify({
                "erro": "A observação deve possuir até 500 caracteres."
            }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor()

        comando_sql = """
            INSERT INTO solicitacoes (
                protocolo,
                codigo_paciente,
                unidade_id,
                tipo_solicitacao,
                profissao_solicitante,
                tipo_atendimento,
                descricao_atendimento,
                data_consulta,
                horario_consulta,
                quantidade_passageiros,
                local_tratamento,
                local_embarque,
                observacao_operacional,
                status
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s
            )
        """

        valores = (
            protocolo,
            codigo_paciente,
            unidade_id,
            tipo_solicitacao,
            profissao,
            tipo_atendimento,
            descricao_atendimento,
            data_consulta,
            horario_consulta,
            quantidade_passageiros,
            local_tratamento,
            local_embarque,
            observacao_operacional,
            status_inicial
        )

        cursor_sql.execute(comando_sql, valores)
        conexao.commit()

        return jsonify({
            "mensagem": "Solicitação cadastrada com sucesso!",
            "id": cursor_sql.lastrowid,
            "protocolo": protocolo,
            "tipo_solicitacao": tipo_solicitacao,
            "tipo_atendimento": tipo_atendimento,
            "quantidade_passageiros": quantidade_passageiros,
            "status": status_inicial
        }), 201

    except Error as erro:
        if conexao is not None:
            conexao.rollback()

        if erro.errno == 1062:
            return jsonify({
                "erro": "Este protocolo já está cadastrado."
            }), 409

        if erro.errno == 1452:
            return jsonify({
                "erro": "A unidade de saúde informada não existe."
            }), 400

        app.logger.exception("Erro ao cadastrar solicitação.")

        return jsonify({
            "erro": "Não foi possível cadastrar a solicitação."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/solicitacoes/<int:id_solicitacao>")
def consultar_solicitacao(id_solicitacao):
    """Consulta uma solicitação específica pelo identificador."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                s.id,
                s.protocolo,
                s.codigo_paciente,
                s.tipo_solicitacao,
                s.profissao_solicitante,
                s.tipo_atendimento,
                s.descricao_atendimento,
                s.quantidade_passageiros,

                CAST(s.data_consulta AS CHAR) AS data_consulta,
                CAST(s.horario_consulta AS CHAR) AS horario_consulta,

                s.local_tratamento,
                s.local_embarque,
                s.status,
                s.observacao_operacional,
                u.nome AS unidade_solicitante

            FROM solicitacoes s

            INNER JOIN unidades_saude u
                ON s.unidade_id = u.id

            WHERE s.id = %s
        """

        cursor_sql.execute(comando_sql, (id_solicitacao,))
        solicitacao = cursor_sql.fetchone()

        if solicitacao is None:
            return jsonify({
                "erro": "Solicitação não encontrada."
            }), 404

        return jsonify(solicitacao), 200

    except Error as erro:
        app.logger.exception("Erro ao consultar solicitação.")

        return jsonify({
            "erro": "Não foi possível consultar a solicitação."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.patch("/api/solicitacoes/<int:id_solicitacao>")
def editar_solicitacao(id_solicitacao):
    """Atualiza os dados de uma solicitação existente."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict) or not dados:
        return jsonify({
            "erro": "Informe os dados que deseja atualizar."
        }), 400

    campos_permitidos = {
        "codigo_paciente": "codigo_paciente",
        "unidade_id": "unidade_id",
        "tipo_solicitacao": "tipo_solicitacao",
        "profissao_solicitante": "profissao_solicitante",
        "tipo_atendimento": "tipo_atendimento",
        "descricao_atendimento": "descricao_atendimento",
        "data_consulta": "data_consulta",
        "horario_consulta": "horario_consulta",
        "quantidade_passageiros": "quantidade_passageiros",
        "local_tratamento": "local_tratamento",
        "local_embarque": "local_embarque",
        "observacao_operacional": "observacao_operacional"
    }

    campos_invalidos = set(dados) - set(campos_permitidos)

    if campos_invalidos:
        return jsonify({
            "erro": "Existem campos que não podem ser alterados.",
            "campos_invalidos": sorted(campos_invalidos)
        }), 400

    campos_obrigatorios = {
        "codigo_paciente",
        "unidade_id",
        "tipo_solicitacao",
        "profissao_solicitante",
        "tipo_atendimento",
        "data_consulta",
        "horario_consulta",
        "local_tratamento",
        "local_embarque"
    }

    for campo in campos_obrigatorios.intersection(dados):
        valor = dados[campo]

        if valor is None or str(valor).strip() == "":
            return jsonify({
                "erro": f"O campo {campo} não pode ficar vazio."
            }), 400

    try:
        if "unidade_id" in dados:
            dados["unidade_id"] = int(dados["unidade_id"])

            if dados["unidade_id"] <= 0:
                raise ValueError

        if "tipo_solicitacao" in dados:
            dados["tipo_solicitacao"] = dados[
                "tipo_solicitacao"
            ].upper()

            if dados["tipo_solicitacao"] not in (
                "ELETIVA", "URGENCIA"
            ):
                raise ValueError

        if "profissao_solicitante" in dados:
            dados["profissao_solicitante"] = dados[
                "profissao_solicitante"
            ].upper()

            if dados["profissao_solicitante"] not in (
                "MEDICO", "ENFERMEIRO", "OUTRO"
            ):
                raise ValueError

        if "tipo_atendimento" in dados:
            dados["tipo_atendimento"] = dados[
                "tipo_atendimento"
            ].upper()

            if dados["tipo_atendimento"] not in (
                "CONSULTA", "HEMODIALISE", "OUTRO"
            ):
                raise ValueError

        if "quantidade_passageiros" in dados:
            quantidade = dados["quantidade_passageiros"]

            if isinstance(quantidade, bool) or not isinstance(
                quantidade, (int, str)
            ):
                raise ValueError

            quantidade = int(quantidade)

            if not 1 <= quantidade <= 255:
                raise ValueError

            dados["quantidade_passageiros"] = quantidade

        if "data_consulta" in dados:
            dados["data_consulta"] = datetime.strptime(
                dados["data_consulta"], "%Y-%m-%d"
            ).date()

        if "horario_consulta" in dados:
            horario = dados["horario_consulta"]

            if not isinstance(horario, str):
                raise ValueError

            horario_convertido = None

            for formato in ("%H:%M:%S", "%H:%M"):
                try:
                    horario_convertido = datetime.strptime(
                        horario, formato
                    ).time()
                    break
                except ValueError:
                    continue

            if horario_convertido is None:
                raise ValueError

            dados["horario_consulta"] = horario_convertido

        for campo in (
            "codigo_paciente",
            "local_tratamento",
            "local_embarque"
        ):
            if campo in dados:
                dados[campo] = dados[campo].strip()

        if "descricao_atendimento" in dados:
            if dados["descricao_atendimento"] == "":
                dados["descricao_atendimento"] = None

        if "observacao_operacional" in dados:
            if dados["observacao_operacional"] == "":
                dados["observacao_operacional"] = None

    except (ValueError, TypeError, AttributeError):
        return jsonify({
            "erro": "Verifique os valores informados nos campos."
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        cursor_sql.execute(
            """
            SELECT tipo_solicitacao, profissao_solicitante
            FROM solicitacoes
            WHERE id = %s
            """,
            (id_solicitacao,)
        )

        solicitacao_atual = cursor_sql.fetchone()

        if solicitacao_atual is None:
            return jsonify({
                "erro": "Solicitação não encontrada."
            }), 404

        tipo_solicitacao = dados.get(
            "tipo_solicitacao",
            solicitacao_atual["tipo_solicitacao"]
        )

        profissao = dados.get(
            "profissao_solicitante",
            solicitacao_atual["profissao_solicitante"]
        )

        if (
            tipo_solicitacao == "URGENCIA"
            and profissao not in ("MEDICO", "ENFERMEIRO")
        ):
            return jsonify({
                "erro": (
                    "Solicitações de remoção de urgência "
                    "devem ser realizadas por médicos ou enfermeiros."
                )
            }), 400

        comandos_atualizacao = []
        valores = []

        for campo, coluna in campos_permitidos.items():
            if campo in dados:
                comandos_atualizacao.append(f"{coluna} = %s")
                valores.append(dados[campo])

        valores.append(id_solicitacao)

        comando_sql = f"""
            UPDATE solicitacoes
            SET {", ".join(comandos_atualizacao)}
            WHERE id = %s
        """

        cursor_sql.execute(comando_sql, tuple(valores))
        conexao.commit()

        return jsonify({
            "mensagem": "Solicitação atualizada com sucesso!",
            "id": id_solicitacao
        }), 200

    except Error as erro:
        if conexao is not None:
            conexao.rollback()

        if erro.errno == 1452:
            return jsonify({
                "erro": "A unidade de saúde informada não existe."
            }), 400

        app.logger.exception("Erro ao atualizar solicitação.")

        return jsonify({
            "erro": "Não foi possível atualizar a solicitação."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/solicitacoes/<int:id_solicitacao>/cancelar")
def cancelar_solicitacao(id_solicitacao):
    """Cancela uma solicitação e registra a ocorrência."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Informe o motivo do cancelamento."
        }), 400

    motivo = dados.get("motivo")

    if not isinstance(motivo, str) or not motivo.strip():
        return jsonify({
            "erro": "O motivo do cancelamento é obrigatório."
        }), 400

    motivo = motivo.strip()

    if len(motivo) > 500:
        return jsonify({
            "erro": "O motivo deve possuir até 500 caracteres."
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor()

        # Verificar se a solicitação existe.
        comando_sql = """
            SELECT status
            FROM solicitacoes
            WHERE id = %s
            FOR UPDATE
        """

        cursor_sql.execute(
            comando_sql,
            (id_solicitacao,)
        )

        solicitacao = cursor_sql.fetchone()

        if solicitacao is None:
            return jsonify({
                "erro": "Solicitação não encontrada."
            }), 404

        if solicitacao[0] == "CANCELADA":
            return jsonify({
                "erro": "Esta solicitação já está cancelada."
            }), 409

        # Verificar se existe uma viagem planejada vinculada.
        cursor_sql.execute(
            """
            SELECT v.id
            FROM viagens AS v

            INNER JOIN viagem_solicitacoes AS vs
                ON vs.viagem_id = v.id

            WHERE vs.solicitacao_id = %s
              AND v.status = 'PLANEJADA'

            LIMIT 1
            """,
            (id_solicitacao,)
        )

        viagem_planejada = cursor_sql.fetchone()

        if viagem_planejada is not None:
            return jsonify({
                "erro": (
                    "Esta solicitação está vinculada a uma "
                    "viagem planejada. Cancele a viagem "
                    "antes de cancelar a solicitação."
                )
            }), 409

        # Atualizar a situação da solicitação.
        cursor_sql.execute(
            """
            UPDATE solicitacoes
            SET status = 'CANCELADA'
            WHERE id = %s
            """,
            (id_solicitacao,)
        )

        # Registrar o motivo na tabela de ocorrências.
        cursor_sql.execute(
            """
            INSERT INTO ocorrencias (
                solicitacao_id,
                tipo,
                descricao
            )
            VALUES (%s, 'CANCELAMENTO', %s)
            """,
            (id_solicitacao, motivo)
        )

        conexao.commit()

        return jsonify({
            "mensagem": "Solicitação cancelada com sucesso!",
            "id": id_solicitacao,
            "situacao": "CANCELADA"
        }), 200

    except Error as erro:
        if conexao is not None:
            conexao.rollback()

        app.logger.exception("Erro ao cancelar solicitação.")

        return jsonify({
            "erro": "Não foi possível cancelar a solicitação."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/solicitacoes/<int:id_solicitacao>/ocorrencias")
def consultar_ocorrencias(id_solicitacao):
    """Consulta as ocorrências de uma solicitação."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        # Verificar se a solicitação existe.
        cursor_sql.execute(
            """
            SELECT id
            FROM solicitacoes
            WHERE id = %s
            """,
            (id_solicitacao,)
        )

        if cursor_sql.fetchone() is None:
            return jsonify({
                "erro": "Solicitação não encontrada."
            }), 404

        # Consultar o histórico de ocorrências.
        comando_sql = """
            SELECT
                id,
                solicitacao_id,
                tipo,
                descricao,
                CAST(registrada_em AS CHAR) AS registrada_em
            FROM ocorrencias
            WHERE solicitacao_id = %s
            ORDER BY registrada_em DESC
        """

        cursor_sql.execute(
            comando_sql,
            (id_solicitacao,)
        )

        ocorrencias = cursor_sql.fetchall()

        return jsonify({
            "solicitacao_id": id_solicitacao,
            "total": len(ocorrencias),
            "ocorrencias": ocorrencias
        }), 200

    except Error:
        app.logger.exception("Erro ao consultar ocorrências.")

        return jsonify({
            "erro": "Não foi possível consultar as ocorrências."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/agenda/verificar-disponibilidade")
def verificar_disponibilidade():
    """Verifica quais veículos podem atender uma viagem."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Informe os dados da viagem."
        }), 400

    campos_obrigatorios = [
        "data_viagem",
        "saida_prevista",
        "retorno_previsto",
        "quantidade_passageiros"
    ]

    campos_ausentes = [
        campo for campo in campos_obrigatorios
        if dados.get(campo) in (None, "")
    ]

    if campos_ausentes:
        return jsonify({
            "erro": "Preencha todos os campos obrigatórios.",
            "campos_ausentes": campos_ausentes
        }), 400

    try:
        data_viagem = datetime.strptime(
            dados["data_viagem"], "%Y-%m-%d"
        ).date()

        saida_prevista = None
        retorno_previsto = None

        for formato in ("%H:%M", "%H:%M:%S"):
            try:
                saida_prevista = datetime.strptime(
                    dados["saida_prevista"], formato
                ).time()

                break
            except ValueError:
                continue

        for formato in ("%H:%M", "%H:%M:%S"):
            try:
                retorno_previsto = datetime.strptime(
                    dados["retorno_previsto"], formato
                ).time()

                break
            except ValueError:
                continue

        quantidade_passageiros = int(
            dados["quantidade_passageiros"]
        )

        if saida_prevista is None or retorno_previsto is None:
            raise ValueError("Horário inválido.")

        if saida_prevista >= retorno_previsto:
            return jsonify({
                "erro": "O retorno deve ocorrer depois da saída."
            }), 400

        if quantidade_passageiros <= 0:
            raise ValueError("Quantidade de passageiros inválida.")

        tipo_veiculo = dados.get("tipo_veiculo")

        if tipo_veiculo:
            tipo_veiculo = tipo_veiculo.upper()

            if tipo_veiculo not in (
                "CARRO", "VAN", "AMBULANCIA"
            ):
                raise ValueError("Tipo de veículo inválido.")

    except (ValueError, TypeError):
        return jsonify({
            "erro": "Verifique a data, os horários e a quantidade de passageiros."
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                v.id,
                v.codigo,
                v.tipo,
                v.modalidade_ambulancia,
                v.origem_frota,
                v.capacidade,
                v.situacao,
                e.nome AS empresa

            FROM veiculos v

            LEFT JOIN empresas_terceirizadas e
                ON v.empresa_terceirizada_id = e.id

            WHERE v.situacao = 'DISPONIVEL'
              AND v.ativo = 1
              AND v.capacidade >= %s

              AND (
                  %s IS NULL
                  OR v.tipo = %s
              )

              AND NOT EXISTS (
                  SELECT 1
                  FROM viagens viagem

                  WHERE viagem.veiculo_id = v.id
                    AND viagem.data_viagem = %s

                    AND viagem.status IN (
                        'PLANEJADA',
                        'CONFIRMADA',
                        'EM_ANDAMENTO'
                    )

                    AND viagem.saida_prevista < %s

                    AND COALESCE(
                        viagem.retorno_previsto,
                        '23:59:59'
                    ) > %s
              )

            ORDER BY v.capacidade ASC, v.codigo ASC
        """

        cursor_sql.execute(
            comando_sql,
            (
                quantidade_passageiros,
                tipo_veiculo,
                tipo_veiculo,
                data_viagem,
                retorno_previsto,
                saida_prevista
            )
        )

        veiculos_disponiveis = cursor_sql.fetchall()

        return jsonify({
            "data_viagem": data_viagem.isoformat(),
            "quantidade_passageiros": quantidade_passageiros,
            "total_veiculos_disponiveis": len(
                veiculos_disponiveis
            ),
            "veiculos": veiculos_disponiveis
        }), 200

    except Error:
        app.logger.exception(
            "Erro ao verificar disponibilidade dos veículos."
        )

        return jsonify({
            "erro": "Não foi possível verificar a disponibilidade."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/viagens")
def cadastrar_viagem():
    """Cadastra uma viagem e associa as solicitações selecionadas."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Envie os dados da viagem em formato JSON."
        }), 400

    campos_obrigatorios = [
        "veiculo_id",
        "data_viagem",
        "saida_prevista",
        "retorno_previsto",
        "solicitacoes"
    ]

    campos_ausentes = [
        campo for campo in campos_obrigatorios
        if campo not in dados or dados[campo] is None
    ]

    if campos_ausentes:
        return jsonify({
            "erro": "Preencha os campos obrigatórios.",
            "campos_ausentes": campos_ausentes
        }), 400

    if not isinstance(dados["solicitacoes"], list):
        return jsonify({
            "erro": "As solicitações devem ser informadas em uma lista."
        }), 400

    if not dados["solicitacoes"]:
        return jsonify({
            "erro": "Selecione pelo menos uma solicitação."
        }), 400

    try:
        veiculo_id = int(dados["veiculo_id"])
        ids_solicitacoes = [
            int(identificador)
            for identificador in dados["solicitacoes"]
        ]

        if veiculo_id <= 0 or any(
            identificador <= 0
            for identificador in ids_solicitacoes
        ):
            raise ValueError

        if len(ids_solicitacoes) != len(set(ids_solicitacoes)):
            return jsonify({
                "erro": "Existem solicitações repetidas na seleção."
            }), 400

        data_viagem = datetime.strptime(
            dados["data_viagem"], "%Y-%m-%d"
        ).date()

        saida_prevista = None
        retorno_previsto = None

        for formato in ("%H:%M", "%H:%M:%S"):
            try:
                saida_prevista = datetime.strptime(
                    dados["saida_prevista"], formato
                ).time()
                break
            except ValueError:
                continue

        for formato in ("%H:%M", "%H:%M:%S"):
            try:
                retorno_previsto = datetime.strptime(
                    dados["retorno_previsto"], formato
                ).time()
                break
            except ValueError:
                continue

        if saida_prevista is None or retorno_previsto is None:
            raise ValueError

        if saida_prevista >= retorno_previsto:
            return jsonify({
                "erro": "O horário de retorno deve ser posterior à saída."
            }), 400

    except (ValueError, TypeError):
        return jsonify({
            "erro": "Verifique os identificadores, a data e os horários."
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        conexao.start_transaction()
        cursor_sql = conexao.cursor(dictionary=True)

        # 1. Verificar e bloquear o veículo durante a operação.
        cursor_sql.execute(
            """
            SELECT id, codigo, capacidade, situacao, ativo, tipo
            FROM veiculos
            WHERE id = %s
            FOR UPDATE
            """,
            (veiculo_id,)
        )

        veiculo = cursor_sql.fetchone()

        if veiculo is None:
            return jsonify({
                "erro": "Veículo não encontrado."
            }), 404

        if veiculo["ativo"] == 0:
            return jsonify({
                "erro": "Este veículo está inativo e não pode receber novas viagens."
            }), 409

        if veiculo["situacao"] != "DISPONIVEL":
            return jsonify({
                "erro": "O veículo não está disponível para planejamento."
            }), 409

        # 2. Verificar conflito de horário do veículo.
        cursor_sql.execute(
            """
            SELECT id, codigo_viagem
            FROM viagens
            WHERE veiculo_id = %s
              AND data_viagem = %s
              AND status IN (
                  'PLANEJADA',
                  'CONFIRMADA',
                  'EM_ANDAMENTO'
              )
              AND saida_prevista < %s
              AND COALESCE(
                  retorno_previsto, '23:59:59'
              ) > %s
            LIMIT 1
            FOR UPDATE
            """,
            (
                veiculo_id,
                data_viagem,
                retorno_previsto,
                saida_prevista
            )
        )

        conflito = cursor_sql.fetchone()

        if conflito:
            return jsonify({
                "erro": "O veículo já possui outra viagem nesse horário.",
                "viagem_conflitante": conflito["codigo_viagem"]
            }), 409

        # 3. Consultar as solicitações selecionadas.
        marcadores = ", ".join(
            ["%s"] * len(ids_solicitacoes)
        )

        comando_solicitacoes = f"""
            SELECT
                id,
                protocolo,
                data_consulta,
                quantidade_passageiros,
                tipo_solicitacao, local_embarque, local_tratamento,
                CAST(horario_consulta AS CHAR) AS horario_consulta,
                status
            FROM solicitacoes
            WHERE id IN ({marcadores})
            FOR UPDATE
        """

        cursor_sql.execute(
            comando_solicitacoes,
            tuple(ids_solicitacoes)
        )

        solicitacoes = cursor_sql.fetchall()

        if len(solicitacoes) != len(ids_solicitacoes):
            return jsonify({
                "erro": "Uma ou mais solicitações não foram encontradas."
            }), 404

        # 4. Conferir a situação e a data das solicitações.
        total_passageiros = 0

        for solicitacao in solicitacoes:

            if solicitacao["status"] not in (
                "RECEBIDA",
                "EM_ANALISE"
            ):
                return jsonify({
                    "erro": (
                        f"A solicitação {solicitacao['protocolo']} "
                        "não está liberada para agendamento. "
                        "Solicitações da lista de encaixe dependem "
                        "de análise manual."
                    )
                }), 409

            if solicitacao["data_consulta"] != data_viagem:
                return jsonify({
                    "erro": (
                        f"A data da viagem não corresponde à data "
                        f"da consulta da solicitação "
                        f"{solicitacao['protocolo']}."
                    )
                }), 400

            if dados.get('assistido') is True:
                try:
                    validar_planejamento(solicitacao, saida_prevista.isoformat(), retorno_previsto.isoformat(), dados.get('tipo_veiculo'))
                    if veiculo['tipo'] != dados.get('tipo_veiculo'):
                        raise ValueError('Tipo de veículo incompatível.')
                except (ValueError, TypeError) as erro:
                    return jsonify({'erro': str(erro)}), 409

            total_passageiros += int(
                solicitacao["quantidade_passageiros"]
            )

        # 5. Verificar se as solicitações já pertencem
        # a outra viagem ainda ativa.
        cursor_sql.execute(
            f"""
            SELECT vs.solicitacao_id
            FROM viagem_solicitacoes vs
            INNER JOIN viagens v
                ON vs.viagem_id = v.id
            WHERE vs.solicitacao_id IN ({marcadores})
              AND v.status IN (
                  'PLANEJADA',
                  'CONFIRMADA',
                  'EM_ANDAMENTO'
              )
            FOR UPDATE
            """,
            tuple(ids_solicitacoes)
        )

        solicitacoes_vinculadas = cursor_sql.fetchall()

        if solicitacoes_vinculadas:
            return jsonify({
                "erro": "Uma ou mais solicitações já estão vinculadas a uma viagem ativa."
            }), 409

        # 6. Verificar a capacidade do veículo.
        if total_passageiros > veiculo["capacidade"]:
            return jsonify({
                "erro": "A quantidade de passageiros ultrapassa a capacidade do veículo.",
                "capacidade_veiculo": veiculo["capacidade"],
                "total_passageiros": total_passageiros
            }), 409

        # 7. Criar o código da viagem.
        codigo_viagem = (
            "VIA-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
        )

        # 8. Cadastrar a viagem.
        cursor_sql.execute(
            """
            INSERT INTO viagens (
                codigo_viagem,
                veiculo_id,
                data_viagem,
                saida_prevista,
                retorno_previsto,
                status,
                observacao
            )
            VALUES (%s, %s, %s, %s, %s, 'PLANEJADA', %s)
            """,
            (
                codigo_viagem,
                veiculo_id,
                data_viagem,
                saida_prevista,
                retorno_previsto,
                dados.get("observacao")
            )
        )

        id_viagem = cursor_sql.lastrowid

        # 9. Vincular as solicitações à viagem.
        for solicitacao in solicitacoes:
            cursor_sql.execute(
                """
                INSERT INTO viagem_solicitacoes (
                    viagem_id,
                    solicitacao_id
                )
                VALUES (%s, %s)
                """,
                (id_viagem, solicitacao["id"])
            )

        # 10. Atualizar a situação das solicitações.
        cursor_sql.execute(
            f"""
            UPDATE solicitacoes
            SET status = 'AGENDADA'
            WHERE id IN ({marcadores})
            """,
            tuple(ids_solicitacoes)
        )

        conexao.commit()

        return jsonify({
            "mensagem": "Viagem planejada com sucesso!",
            "id_viagem": id_viagem,
            "codigo_viagem": codigo_viagem,
            "veiculo": veiculo["codigo"],
            "total_passageiros": total_passageiros,
            "capacidade_veiculo": veiculo["capacidade"],
            "solicitacoes_vinculadas": ids_solicitacoes,
            "situacao": "PLANEJADA"
        }), 201

    except Error:
        if conexao is not None:
            conexao.rollback()

        app.logger.exception("Erro ao cadastrar viagem.")

        return jsonify({
            "erro": "Não foi possível cadastrar a viagem."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/viagens")
def listar_viagens():
    """Lista as viagens cadastradas e suas informações."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                v.id,
                v.codigo_viagem,
                CAST(v.data_viagem AS CHAR) AS data_viagem,
                CAST(v.saida_prevista AS CHAR) AS saida_prevista,
                CAST(v.retorno_previsto AS CHAR) AS retorno_previsto,
                v.status,
                ve.codigo AS codigo_veiculo,
                ve.tipo AS tipo_veiculo,
                ve.capacidade,
                e.nome AS empresa,

                (
                    SELECT COUNT(*)
                    FROM viagem_solicitacoes vs
                    WHERE vs.viagem_id = v.id
                ) AS total_solicitacoes,

                (
                    SELECT COALESCE(SUM(s.quantidade_passageiros), 0)
                    FROM viagem_solicitacoes vs
                    INNER JOIN solicitacoes s
                        ON s.id = vs.solicitacao_id
                    WHERE vs.viagem_id = v.id
                ) AS total_passageiros

            FROM viagens v

            INNER JOIN veiculos ve
                ON ve.id = v.veiculo_id

            LEFT JOIN empresas_terceirizadas e
                ON e.id = ve.empresa_terceirizada_id

            ORDER BY v.data_viagem DESC, v.saida_prevista DESC
        """

        cursor_sql.execute(comando_sql)
        viagens = cursor_sql.fetchall()

        return jsonify({
            "total": len(viagens),
            "viagens": viagens
        }), 200

    except Error:
        app.logger.exception("Erro ao consultar viagens.")

        return jsonify({
            "erro": "Não foi possível consultar as viagens."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/viagens/<int:id_viagem>")
def consultar_viagem(id_viagem):
    """Consulta os detalhes de uma viagem e suas solicitações."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                v.id,
                v.codigo_viagem,
                CAST(v.data_viagem AS CHAR) AS data_viagem,
                CAST(v.saida_prevista AS CHAR) AS saida_prevista,
                CAST(v.retorno_previsto AS CHAR) AS retorno_previsto,
                v.status,
                v.observacao,
                ve.codigo AS codigo_veiculo,
                ve.tipo AS tipo_veiculo,
                ve.capacidade,
                ve.origem_frota,
                e.nome AS empresa

            FROM viagens v

            INNER JOIN veiculos ve
                ON ve.id = v.veiculo_id

            LEFT JOIN empresas_terceirizadas e
                ON e.id = ve.empresa_terceirizada_id

            WHERE v.id = %s
        """

        cursor_sql.execute(comando_sql, (id_viagem,))
        viagem = cursor_sql.fetchone()

        if viagem is None:
            return jsonify({
                "erro": "Viagem não encontrada."
            }), 404

        cursor_sql.execute(
            """
            SELECT
                s.id,
                s.protocolo,
                s.tipo_atendimento,
                s.quantidade_passageiros,
                s.status

            FROM viagem_solicitacoes vs

            INNER JOIN solicitacoes s
                ON s.id = vs.solicitacao_id

            WHERE vs.viagem_id = %s
            ORDER BY s.protocolo
            """,
            (id_viagem,)
        )

        solicitacoes = cursor_sql.fetchall()

        viagem["solicitacoes"] = solicitacoes
        viagem["total_solicitacoes"] = len(solicitacoes)
        viagem["total_passageiros"] = sum(
            int(s["quantidade_passageiros"])
            for s in solicitacoes
        )

        return jsonify(viagem), 200

    except Error:
        app.logger.exception("Erro ao consultar os detalhes da viagem.")

        return jsonify({
            "erro": "Não foi possível consultar a viagem."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/veiculos")
def listar_veiculos():
    """Lista os veículos cadastrados e suas empresas."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                v.id,
                v.codigo,
                v.modelo,
                v.placa,
                v.tipo,
                v.modalidade_ambulancia,
                v.origem_frota,
                v.capacidade,
                v.situacao,
                v.ativo,
                v.observacao,
                v.empresa_terceirizada_id,
                e.nome AS empresa

            FROM veiculos v

            LEFT JOIN empresas_terceirizadas e
                ON v.empresa_terceirizada_id = e.id

            ORDER BY v.tipo, v.codigo
        """

        cursor_sql.execute(comando_sql)
        veiculos = cursor_sql.fetchall()

        return jsonify({
            "total": len(veiculos),
            "veiculos": veiculos
        }), 200

    except Error:
        app.logger.exception("Erro ao consultar veículos.")

        return jsonify({
            "erro": "Não foi possível consultar os veículos."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/veiculos/<int:id_veiculo>")
def consultar_veiculo(id_veiculo):
    """Consulta um veículo específico."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                v.id,
                v.codigo,
                v.modelo,
                v.placa,
                v.tipo,
                v.modalidade_ambulancia,
                v.origem_frota,
                v.capacidade,
                v.situacao,
                v.observacao,
                v.empresa_terceirizada_id,
                e.nome AS empresa

            FROM veiculos v

            LEFT JOIN empresas_terceirizadas e
                ON v.empresa_terceirizada_id = e.id

            WHERE v.id = %s
        """

        cursor_sql.execute(comando_sql, (id_veiculo,))
        veiculo = cursor_sql.fetchone()

        if veiculo is None:
            return jsonify({
                "erro": "Veículo não encontrado."
            }), 404

        return jsonify(veiculo), 200

    except Error:
        app.logger.exception("Erro ao consultar veículo.")

        return jsonify({
            "erro": "Não foi possível consultar o veículo."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/veiculos")
def cadastrar_veiculo():
    """Cadastra um veículo com capacidade definida pelo tipo."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Informe os dados do veículo em formato JSON."
        }), 400

    campos_obrigatorios = [
        "modelo",
        "placa",
        "tipo",
        "origem_frota"
    ]

    campos_ausentes = [
        campo for campo in campos_obrigatorios
        if not isinstance(dados.get(campo), str)
        or not dados[campo].strip()
    ]

    if campos_ausentes:
        return jsonify({
            "erro": "Preencha todos os campos obrigatórios.",
            "campos_ausentes": campos_ausentes
        }), 400

    modelo = dados["modelo"].strip()
    placa = re.sub(
        r"[^A-Z0-9]",
        "",
        dados["placa"].upper()
    )

    tipo = dados["tipo"].upper()
    origem_frota = dados["origem_frota"].upper()

    capacidades = {
        "CARRO": 4,
        "VAN": 12,
        "AMBULANCIA": 1
    }

    if tipo not in capacidades:
        return jsonify({
            "erro": "Tipo de veículo inválido."
        }), 400

    if origem_frota not in ("PROPRIA", "TERCEIRIZADA"):
        return jsonify({
            "erro": "Origem da frota inválida."
        }), 400

    if len(placa) != 7:
        return jsonify({
            "erro": "A placa deve conter sete letras ou números."
        }), 400

    if len(modelo) > 100:
        return jsonify({
            "erro": "O modelo deve possuir até 100 caracteres."
        }), 400

    capacidade = capacidades[tipo]
    modalidade = dados.get("modalidade_ambulancia")
    empresa_id = dados.get("empresa_terceirizada_id")

    if modalidade:
        modalidade = modalidade.upper()

    if tipo == "AMBULANCIA":
        if modalidade not in (None, "URGENCIA", "ELETIVA"):
            return jsonify({
                "erro": "Modalidade de ambulância inválida."
            }), 400

        if origem_frota == "TERCEIRIZADA" and not modalidade:
            return jsonify({
                "erro": "Informe a modalidade da ambulância terceirizada."
            }), 400

    else:
        modalidade = None

    if origem_frota == "PROPRIA":
        if empresa_id is not None:
            return jsonify({
                "erro": "Veículos próprios não devem possuir empresa vinculada."
            }), 400

        empresa_id = None

    else:
        if empresa_id in (None, ""):
            return jsonify({
                "erro": "Selecione a empresa terceirizada."
            }), 400

        try:
            empresa_id = int(empresa_id)

            if empresa_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            return jsonify({
                "erro": "Identificador da empresa inválido."
            }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        # Verificar se a placa já está cadastrada.
        cursor_sql.execute(
            "SELECT id FROM veiculos WHERE placa = %s",
            (placa,)
        )

        if cursor_sql.fetchone():
            return jsonify({
                "erro": "Esta placa já está cadastrada."
            }), 409

        # Verificar a empresa terceirizada.
        if empresa_id is not None:
            cursor_sql.execute(
                """
                SELECT id
                FROM empresas_terceirizadas
                WHERE id = %s AND ativa = 1
                """,
                (empresa_id,)
            )

            if cursor_sql.fetchone() is None:
                return jsonify({
                    "erro": "Empresa não encontrada ou inativa."
                }), 400

        # Gerar identificação interna automaticamente.
        codigo = f"VEI-{placa}"

        comando_sql = """
            INSERT INTO veiculos (
                codigo,
                modelo,
                placa,
                tipo,
                modalidade_ambulancia,
                origem_frota,
                capacidade,
                situacao,
                observacao,
                empresa_terceirizada_id
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, 'DISPONIVEL', %s, %s
            )
        """

        valores = (
            codigo,
            modelo,
            placa,
            tipo,
            modalidade,
            origem_frota,
            capacidade,
            dados.get("observacao"),
            empresa_id
        )

        cursor_sql.execute(comando_sql, valores)
        conexao.commit()

        return jsonify({
            "mensagem": "Veículo cadastrado com sucesso!",
            "id": cursor_sql.lastrowid,
            "codigo": codigo,
            "modelo": modelo,
            "placa": placa,
            "capacidade": capacidade
        }), 201

    except Error as erro:
        if conexao is not None:
            conexao.rollback()

        if erro.errno == 1062:
            return jsonify({
                "erro": "A placa ou o código informado já está cadastrado."
            }), 409

        app.logger.exception("Erro ao cadastrar veículo.")

        return jsonify({
            "erro": "Não foi possível cadastrar o veículo."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.patch("/api/veiculos/<int:id_veiculo>")
def editar_veiculo(id_veiculo):
    """Atualiza as informações de um veículo cadastrado."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict) or not dados:
        return jsonify({
            "erro": "Informe os dados que deseja atualizar."
        }), 400

    campos_permitidos = {
        "modelo",
        "placa",
        "tipo",
        "origem_frota",
        "modalidade_ambulancia",
        "empresa_terceirizada_id",
        "situacao",
        "observacao"
    }

    campos_invalidos = set(dados) - campos_permitidos

    if campos_invalidos:
        return jsonify({
            "erro": "Existem campos que não podem ser alterados.",
            "campos_invalidos": sorted(campos_invalidos)
        }), 400

    capacidades = {
        "CARRO": 4,
        "VAN": 12,
        "AMBULANCIA": 1
    }

    situacoes_validas = {
        "DISPONIVEL",
        "EM_USO",
        "MANUTENCAO",
        "INDISPONIVEL"
    }

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        conexao.start_transaction()
        cursor_sql = conexao.cursor(dictionary=True)

        # Buscar o veículo e bloquear sua edição durante a operação.
        cursor_sql.execute(
            """
            SELECT *
            FROM veiculos
            WHERE id = %s
            FOR UPDATE
            """,
            (id_veiculo,)
        )

        veiculo_atual = cursor_sql.fetchone()

        if veiculo_atual is None:
            return jsonify({
                "erro": "Veículo não encontrado."
            }), 404

        if veiculo_atual["ativo"] == 0:
            return jsonify({
                "erro": "Não é possível editar um veículo inativo."
            }), 409

        # Obter os valores atualizados ou manter os atuais.
        tipo = dados.get("tipo", veiculo_atual["tipo"])
        origem = dados.get(
            "origem_frota",
            veiculo_atual["origem_frota"]
        )

        tipo = tipo.upper()
        origem = origem.upper()

        if tipo not in capacidades:
            return jsonify({
                "erro": "Tipo de veículo inválido."
            }), 400

        if origem not in ("PROPRIA", "TERCEIRIZADA"):
            return jsonify({
                "erro": "Origem da frota inválida."
            }), 400

        modalidade = dados.get(
            "modalidade_ambulancia",
            veiculo_atual["modalidade_ambulancia"]
        )

        if modalidade:
            modalidade = modalidade.upper()

        if tipo == "AMBULANCIA":
            if modalidade not in (None, "URGENCIA", "ELETIVA"):
                return jsonify({
                    "erro": "Modalidade de ambulância inválida."
                }), 400

            if origem == "TERCEIRIZADA" and not modalidade:
                return jsonify({
                    "erro": "Informe a modalidade da ambulância terceirizada."
                }), 400
        else:
            modalidade = None

        # Definir a empresa responsável.
        empresa_id = dados.get(
            "empresa_terceirizada_id",
            veiculo_atual["empresa_terceirizada_id"]
        )

        if origem == "PROPRIA":
            empresa_id = None

        elif empresa_id in (None, ""):
            return jsonify({
                "erro": "Selecione a empresa terceirizada."
            }), 400

        else:
            empresa_id = int(empresa_id)

            cursor_sql.execute(
                """
                SELECT id
                FROM empresas_terceirizadas
                WHERE id = %s AND ativa = 1
                """,
                (empresa_id,)
            )

            if cursor_sql.fetchone() is None:
                return jsonify({
                    "erro": "Empresa não encontrada ou inativa."
                }), 400

        # Verificar se a placa já pertence a outro veículo.
        placa = dados.get("placa")

        if placa is not None:
            if not isinstance(placa, str):
                return jsonify({
                    "erro": "A placa informada é inválida."
                }), 400

            placa = re.sub(
                r"[^A-Z0-9]",
                "",
                placa.upper()
            )

            if len(placa) != 7:
                return jsonify({
                    "erro": "A placa deve conter sete letras ou números."
                }), 400

            cursor_sql.execute(
                """
                SELECT id
                FROM veiculos
                WHERE placa = %s AND id <> %s
                """,
                (placa, id_veiculo)
            )

            if cursor_sql.fetchone():
                return jsonify({
                    "erro": "Esta placa já pertence a outro veículo."
                }), 409

        # Impedir mudanças estruturais durante viagens ativas.
        campos_estruturais = {
            "tipo",
            "origem_frota",
            "modalidade_ambulancia",
            "empresa_terceirizada_id"
        }

        if campos_estruturais.intersection(dados):
            cursor_sql.execute(
                """
                SELECT id
                FROM viagens
                WHERE veiculo_id = %s
                  AND status IN (
                      'PLANEJADA',
                      'CONFIRMADA',
                      'EM_ANDAMENTO'
                  )
                LIMIT 1
                """,
                (id_veiculo,)
            )

            if cursor_sql.fetchone():
                return jsonify({
                    "erro": (
                        "Não é possível alterar as características "
                        "do veículo enquanto houver viagens ativas."
                    )
                }), 409

        # Validar o modelo.
        if "modelo" in dados:
            modelo = dados["modelo"]

            if (
                not isinstance(modelo, str)
                or not modelo.strip()
                or len(modelo.strip()) > 100
            ):
                return jsonify({
                    "erro": "Informe um modelo válido de até 100 caracteres."
                }), 400

            dados["modelo"] = modelo.strip()

        # Validar situação operacional.
        situacao = dados.get(
            "situacao",
            veiculo_atual["situacao"]
        )

        situacao = situacao.upper()

        if situacao not in situacoes_validas:
            return jsonify({
                "erro": "Situação operacional inválida."
            }), 400

        # Preparar os campos para atualização.
        valores_atualizacao = {
            "tipo": tipo,
            "origem_frota": origem,
            "modalidade_ambulancia": modalidade,
            "empresa_terceirizada_id": empresa_id,
            "capacidade": capacidades[tipo],
            "situacao": situacao
        }

        for campo in (
            "modelo",
            "placa",
            "observacao"
        ):
            if campo in dados:
                valores_atualizacao[campo] = dados[campo]

        if "modelo" in dados:
            valores_atualizacao["modelo"] = dados["modelo"]

        # Montar a atualização somente com campos permitidos.
        campos_sql = [
            f"{campo} = %s"
            for campo in valores_atualizacao
        ]

        comando_sql = f"""
            UPDATE veiculos
            SET {", ".join(campos_sql)}
            WHERE id = %s
        """

        valores = list(valores_atualizacao.values())
        valores.append(id_veiculo)

        cursor_sql.execute(comando_sql, tuple(valores))
        conexao.commit()

        return jsonify({
            "mensagem": "Veículo atualizado com sucesso!",
            "id": id_veiculo,
            "capacidade": capacidades[tipo]
        }), 200

    except Error as erro:
        if conexao is not None:
            conexao.rollback()

        if erro.errno == 1062:
            return jsonify({
                "erro": "A placa informada já está cadastrada."
            }), 409

        app.logger.exception("Erro ao editar veículo.")

        return jsonify({
            "erro": "Não foi possível atualizar o veículo."
        }), 500

    except (ValueError, TypeError):
        if conexao is not None:
            conexao.rollback()

        return jsonify({
            "erro": "Verifique os valores informados."
        }), 400

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.patch("/api/veiculos/<int:id_veiculo>/inativar")
def inativar_veiculo(id_veiculo):
    """Inativa um veículo sem excluir seu histórico."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        conexao.start_transaction()
        cursor_sql = conexao.cursor(dictionary=True)

        cursor_sql.execute(
            """
            SELECT id, ativo
            FROM veiculos
            WHERE id = %s
            FOR UPDATE
            """,
            (id_veiculo,)
        )

        veiculo = cursor_sql.fetchone()

        if veiculo is None:
            return jsonify({
                "erro": "Veículo não encontrado."
            }), 404

        if veiculo["ativo"] == 0:
            return jsonify({
                "erro": "Este veículo já está inativo."
            }), 409

        # Verificar viagens que ainda estão em andamento
        # ou planejadas para o futuro.
        cursor_sql.execute(
            """
            SELECT id
            FROM viagens
            WHERE veiculo_id = %s
              AND status IN (
                  'PLANEJADA',
                  'CONFIRMADA',
                  'EM_ANDAMENTO'
              )
            LIMIT 1
            """,
            (id_veiculo,)
        )

        viagem_ativa = cursor_sql.fetchone()

        if viagem_ativa:
            return jsonify({
                "erro": (
                    "Não é possível inativar o veículo "
                    "porque ele possui uma viagem ativa."
                )
            }), 409

        cursor_sql.execute(
            """
            UPDATE veiculos
            SET ativo = 0,
                situacao = 'INDISPONIVEL'
            WHERE id = %s
            """,
            (id_veiculo,)
        )

        conexao.commit()

        return jsonify({
            "mensagem": "Veículo inativado com sucesso!",
            "id": id_veiculo,
            "ativo": False
        }), 200

    except Error:
        if conexao is not None:
            conexao.rollback()

        app.logger.exception("Erro ao inativar veículo.")

        return jsonify({
            "erro": "Não foi possível inativar o veículo."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.patch("/api/viagens/<int:id_viagem>")
def editar_viagem(id_viagem):
    """Edita uma viagem que ainda está planejada."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict) or not dados:
        return jsonify({
            "erro": "Informe os dados que deseja atualizar."
        }), 400

    campos_permitidos = {
        "veiculo_id",
        "data_viagem",
        "saida_prevista",
        "retorno_previsto",
        "observacao"
    }

    campos_invalidos = set(dados) - campos_permitidos

    if campos_invalidos:
        return jsonify({
            "erro": "Existem campos que não podem ser alterados.",
            "campos_invalidos": sorted(campos_invalidos)
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        conexao.start_transaction()
        cursor_sql = conexao.cursor(dictionary=True)

        # Buscar a viagem.
        cursor_sql.execute(
            """
            SELECT *
            FROM viagens
            WHERE id = %s
            FOR UPDATE
            """,
            (id_viagem,)
        )

        viagem = cursor_sql.fetchone()

        if viagem is None:
            conexao.rollback()
            return jsonify({
                "erro": "Viagem não encontrada."
            }), 404

        if viagem["status"] != "PLANEJADA":
            conexao.rollback()
            return jsonify({
                "erro": (
                    "Somente viagens planejadas podem ser editadas."
                )
            }), 409

        # Manter os dados atuais quando não houver alteração.
        veiculo_id = dados.get(
            "veiculo_id", viagem["veiculo_id"]
        )

        data_viagem = dados.get(
            "data_viagem", viagem["data_viagem"]
        )

        saida = dados.get(
            "saida_prevista", viagem["saida_prevista"]
        )

        retorno = dados.get(
            "retorno_previsto", viagem["retorno_previsto"]
        )

        observacao = dados.get(
            "observacao", viagem["observacao"]
        )

        try:
            veiculo_id = int(veiculo_id)

            if veiculo_id <= 0:
                raise ValueError

            if isinstance(data_viagem, str):
                data_viagem = datetime.strptime(
                    data_viagem, "%Y-%m-%d"
                ).date()

            def converter_horario(valor):
                if hasattr(valor, "total_seconds"):
                    return (datetime.min + valor).time()

                if hasattr(valor, "hour"):
                    return valor

                for formato in ("%H:%M", "%H:%M:%S"):
                    try:
                        return datetime.strptime(
                            valor, formato
                        ).time()
                    except ValueError:
                        continue

                raise ValueError("Horário inválido.")

            saida = converter_horario(saida)
            retorno = converter_horario(retorno)

            if saida >= retorno:
                raise ValueError(
                    "O retorno deve ser posterior à saída."
                )

            if observacao is not None:
                if not isinstance(observacao, str):
                    raise ValueError

                if len(observacao) > 500:
                    raise ValueError

        except (ValueError, TypeError):
            conexao.rollback()
            return jsonify({
                "erro": "Verifique a data, os horários e os demais dados."
            }), 400

        # Consultar as solicitações vinculadas à viagem.
        cursor_sql.execute(
            """
            SELECT
                s.id,
                s.protocolo,
                s.data_consulta,
                s.quantidade_passageiros
            FROM viagem_solicitacoes vs
            INNER JOIN solicitacoes s
                ON s.id = vs.solicitacao_id
            WHERE vs.viagem_id = %s
            FOR UPDATE
            """,
            (id_viagem,)
        )

        solicitacoes = cursor_sql.fetchall()

        if not solicitacoes:
            conexao.rollback()
            return jsonify({
                "erro": "A viagem não possui solicitações vinculadas."
            }), 409

        # A data da viagem deve corresponder às consultas.
        for solicitacao in solicitacoes:
            if solicitacao["data_consulta"] != data_viagem:
                conexao.rollback()
                return jsonify({
                    "erro": (
                        "A nova data da viagem não corresponde "
                        "à data de atendimento de todas as solicitações."
                    ),
                    "protocolo": solicitacao["protocolo"]
                }), 400

        total_passageiros = sum(
            int(s["quantidade_passageiros"])
            for s in solicitacoes
        )

        # Verificar o veículo escolhido.
        cursor_sql.execute(
            """
            SELECT id, codigo, capacidade, situacao, ativo
            FROM veiculos
            WHERE id = %s
            FOR UPDATE
            """,
            (veiculo_id,)
        )

        veiculo = cursor_sql.fetchone()

        if veiculo is None or veiculo["ativo"] == 0:
            conexao.rollback()
            return jsonify({
                "erro": "Veículo não encontrado ou inativo."
            }), 409

        if veiculo["situacao"] != "DISPONIVEL":
            conexao.rollback()
            return jsonify({
                "erro": "O veículo não está disponível."
            }), 409

        if total_passageiros > veiculo["capacidade"]:
            conexao.rollback()
            return jsonify({
                "erro": "A capacidade do veículo é insuficiente.",
                "total_passageiros": total_passageiros,
                "capacidade_veiculo": veiculo["capacidade"]
            }), 409

        # Verificar conflito com outras viagens.
        cursor_sql.execute(
            """
            SELECT id, codigo_viagem
            FROM viagens
            WHERE veiculo_id = %s
              AND id <> %s
              AND data_viagem = %s
              AND status IN (
                  'PLANEJADA',
                  'CONFIRMADA',
                  'EM_ANDAMENTO'
              )
              AND saida_prevista < %s
              AND COALESCE(
                  retorno_previsto, '23:59:59'
              ) > %s
            LIMIT 1
            FOR UPDATE
            """,
            (
                veiculo_id,
                id_viagem,
                data_viagem,
                retorno,
                saida
            )
        )

        conflito = cursor_sql.fetchone()

        if conflito:
            conexao.rollback()
            return jsonify({
                "erro": "O veículo já possui outra viagem nesse horário.",
                "viagem_conflitante": conflito["codigo_viagem"]
            }), 409

        # Atualizar a viagem.
        cursor_sql.execute(
            """
            UPDATE viagens
            SET veiculo_id = %s,
                data_viagem = %s,
                saida_prevista = %s,
                retorno_previsto = %s,
                observacao = %s
            WHERE id = %s
            """,
            (
                veiculo_id,
                data_viagem,
                saida,
                retorno,
                observacao,
                id_viagem
            )
        )

        conexao.commit()

        return jsonify({
            "mensagem": "Viagem atualizada com sucesso!",
            "id_viagem": id_viagem,
            "veiculo": veiculo["codigo"],
            "total_passageiros": total_passageiros,
            "capacidade_veiculo": veiculo["capacidade"]
        }), 200

    except Error:
        if conexao is not None:
            conexao.rollback()

        app.logger.exception("Erro ao editar viagem.")

        return jsonify({
            "erro": "Não foi possível atualizar a viagem."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/viagens/<int:id_viagem>/cancelar")
def cancelar_viagem(id_viagem):
    """Cancela uma viagem e libera suas solicitações para reavaliação."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Informe o motivo do cancelamento."
        }), 400

    motivo = dados.get("motivo")

    if not isinstance(motivo, str) or not motivo.strip():
        return jsonify({
            "erro": "O motivo do cancelamento é obrigatório."
        }), 400

    motivo = motivo.strip()

    if len(motivo) > 500:
        return jsonify({
            "erro": "O motivo deve possuir até 500 caracteres."
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        conexao.start_transaction()
        cursor_sql = conexao.cursor(dictionary=True)

        # Buscar e bloquear a viagem.
        cursor_sql.execute(
            """
            SELECT id, status, observacao
            FROM viagens
            WHERE id = %s
            FOR UPDATE
            """,
            (id_viagem,)
        )

        viagem = cursor_sql.fetchone()

        if viagem is None:
            conexao.rollback()
            return jsonify({
                "erro": "Viagem não encontrada."
            }), 404

        if viagem["status"] == "CANCELADA":
            conexao.rollback()
            return jsonify({
                "erro": "Esta viagem já está cancelada."
            }), 409

        if viagem["status"] not in ("PLANEJADA", "CONFIRMADA"):
            conexao.rollback()
            return jsonify({
                "erro": (
                    "Somente viagens planejadas ou confirmadas "
                    "podem ser canceladas."
                )
            }), 409

        # Preservar a observação anterior e acrescentar o motivo.
        anotacao_cancelamento = f"Cancelamento: {motivo}"

        if viagem["observacao"]:
            nova_observacao = (
                f"{viagem['observacao']}\n{anotacao_cancelamento}"
            )
        else:
            nova_observacao = anotacao_cancelamento

        if len(nova_observacao) > 500:
            conexao.rollback()
            return jsonify({
                "erro": (
                    "O motivo não cabe no campo de observações. "
                    "Reduza o texto ou revise a observação anterior."
                )
            }), 400

        # Registrar o cancelamento.
        cursor_sql.execute(
            """
            UPDATE viagens
            SET status = 'CANCELADA',
                observacao = %s
            WHERE id = %s
            """,
            (nova_observacao, id_viagem)
        )

        # Retornar as solicitações para análise manual.
        cursor_sql.execute(
            """
            UPDATE solicitacoes s
            INNER JOIN viagem_solicitacoes vs
                ON vs.solicitacao_id = s.id
            SET s.status = 'EM_ANALISE'
            WHERE vs.viagem_id = %s
              AND s.status = 'AGENDADA'
            """,
            (id_viagem,)
        )

        total_liberadas = cursor_sql.rowcount

        # Preservar o histórico e confirmar tudo em conjunto.
        conexao.commit()

        return jsonify({
            "mensagem": "Viagem cancelada com sucesso!",
            "id_viagem": id_viagem,
            "situacao": "CANCELADA",
            "solicitacoes_reencaminhadas": total_liberadas,
            "situacao_solicitacoes": "EM_ANALISE"
        }), 200

    except Error:
        if conexao is not None:
            conexao.rollback()

        app.logger.exception("Erro ao cancelar viagem.")

        return jsonify({
            "erro": "Não foi possível cancelar a viagem."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/encaixes")
def listar_encaixes():
    """Lista as solicitações que aguardam disponibilidade."""

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                s.id,
                s.protocolo,
                s.codigo_paciente,
                s.tipo_solicitacao,
                s.tipo_atendimento,
                s.descricao_atendimento,
                CAST(s.data_consulta AS CHAR) AS data_consulta,
                CAST(s.horario_consulta AS CHAR) AS horario_consulta,
                s.quantidade_passageiros,
                s.local_tratamento,
                s.local_embarque,
                s.status,
                u.nome AS unidade_solicitante,
                u.email_solicitante,
                DATEDIFF(
                    s.data_consulta, CURDATE()
                ) AS dias_ate_consulta

            FROM solicitacoes s

            INNER JOIN unidades_saude u
                ON u.id = s.unidade_id

            WHERE s.status = 'LISTA_ENCAIXE'

            ORDER BY s.data_consulta, s.horario_consulta
        """

        cursor_sql.execute(comando_sql)
        encaixes = cursor_sql.fetchall()

        return jsonify({
            "total": len(encaixes),
            "encaixes": encaixes
        }), 200

    except Error:
        app.logger.exception("Erro ao consultar lista de encaixe.")

        return jsonify({
            "erro": "Não foi possível consultar a lista de encaixe."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.get("/api/encaixes/analise-amanha")
def consultar_encaixes_amanha():
    """Lista os encaixes cuja consulta ocorre no dia seguinte."""

    if app.config["DEMO_PUBLICA"]:
        registros = encaixes_demo()
        return jsonify({
            "data_analise": "Um dia antes da consulta",
            "total": len(registros),
            "encaixes": registros,
        }), 200

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        cursor_sql = conexao.cursor(dictionary=True)

        comando_sql = """
            SELECT
                s.id,
                s.codigo_paciente,
                s.protocolo,
                s.tipo_solicitacao,
                s.tipo_atendimento,
                s.descricao_atendimento,
                CAST(s.data_consulta AS CHAR) AS data_consulta,
                CAST(s.horario_consulta AS CHAR) AS horario_consulta,
                s.quantidade_passageiros,
                s.local_tratamento,
                s.local_embarque,
                s.status,
                u.nome AS unidade_solicitante,
                u.email_solicitante

            FROM solicitacoes s

            INNER JOIN unidades_saude u
                ON u.id = s.unidade_id

            WHERE s.status = 'LISTA_ENCAIXE'
              AND s.data_consulta = DATE_ADD(
                  CURDATE(), INTERVAL 1 DAY
              )

            ORDER BY s.horario_consulta
        """

        cursor_sql.execute(comando_sql)
        encaixes = cursor_sql.fetchall()

        return jsonify({
            "data_analise": "Um dia antes da consulta",
            "total": len(encaixes),
            "encaixes": encaixes
        }), 200

    except Error:
        app.logger.exception(
            "Erro ao consultar encaixes para análise."
        )

        return jsonify({
            "erro": "Não foi possível consultar os encaixes."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


@app.post("/api/encaixes/<int:id_solicitacao>/avaliar")
def avaliar_encaixe(id_solicitacao):
    """Registra a análise manual de uma solicitação em encaixe."""

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Informe o resultado da análise."
        }), 400

    resultado = dados.get("resultado")
    observacao = dados.get("observacao", "")

    if resultado not in ("POSITIVA", "NEGATIVA"):
        return jsonify({
            "erro": "Informe POSITIVA ou NEGATIVA."
        }), 400

    if not isinstance(observacao, str):
        return jsonify({
            "erro": "A observação precisa ser um texto."
        }), 400

    observacao = observacao.strip()

    if resultado == "NEGATIVA" and not observacao:
        return jsonify({
            "erro": "Informe o motivo da indisponibilidade."
        }), 400

    if len(observacao) > 400:
        return jsonify({
            "erro": "A observação deve possuir até 400 caracteres."
        }), 400

    conexao = None
    cursor_sql = None

    try:
        conexao = obter_conexao()
        conexao.start_transaction()
        cursor_sql = conexao.cursor(dictionary=True)

        # Buscar solicitação e unidade responsável.
        cursor_sql.execute(
            """
            SELECT
                s.id,
                s.protocolo,
                s.status,
                s.data_consulta,
                u.nome AS unidade_solicitante,
                u.email_solicitante

            FROM solicitacoes s

            INNER JOIN unidades_saude u
                ON u.id = s.unidade_id

            WHERE s.id = %s

            FOR UPDATE
            """,
            (id_solicitacao,)
        )

        solicitacao = cursor_sql.fetchone()

        if solicitacao is None:
            conexao.rollback()
            return jsonify({
                "erro": "Solicitação não encontrada."
            }), 404

        if solicitacao["status"] != "LISTA_ENCAIXE":
            conexao.rollback()
            return jsonify({
                "erro": "A solicitação não está na lista de encaixe."
            }), 409

        # Conferir se a análise ocorre um dia antes.
        cursor_sql.execute(
            """
            SELECT DATE_ADD(
                CURDATE(), INTERVAL 1 DAY
            ) AS data_analise
            """
        )

        data_analise = cursor_sql.fetchone()["data_analise"]

        if solicitacao["data_consulta"] != data_analise:
            conexao.rollback()
            return jsonify({
                "erro": "A análise deve ocorrer um dia antes da consulta.",
                "data_consulta": solicitacao["data_consulta"].isoformat(),
                "data_permitida": data_analise.isoformat()
            }), 409

        # Registrar a decisão positiva ou negativa.
        if resultado == "POSITIVA":

            if not solicitacao["email_solicitante"]:
                conexao.rollback()
                return jsonify({
                    "erro": (
                        "A unidade não possui e-mail cadastrado. "
                        "Atualize o cadastro antes de confirmar."
                    )
                }), 409

            novo_status = "EM_ANALISE"

            descricao = (
                "Análise manual do encaixe: disponibilidade positiva."
            )

        else:

            novo_status = "LISTA_ENCAIXE"

            descricao = (
                "Análise manual do encaixe: sem disponibilidade. "
                + observacao
            )

        # Registrar a ocorrência.
        cursor_sql.execute(
            """
            INSERT INTO ocorrencias (
                solicitacao_id,
                tipo,
                descricao
            )
            VALUES (%s, 'OUTRA', %s)
            """,
            (id_solicitacao, descricao)
        )

        # Atualizar a situação.
        cursor_sql.execute(
            """
            UPDATE solicitacoes
            SET status = %s
            WHERE id = %s
            """,
            (novo_status, id_solicitacao)
        )

        conexao.commit()

        return jsonify({
            "mensagem": "Análise registrada com sucesso!",
            "protocolo": solicitacao["protocolo"],
            "resultado": resultado,
            "situacao": novo_status,
            "unidade": solicitacao["unidade_solicitante"],
            "preparar_email": resultado == "POSITIVA",
            "email_solicitante": (
                solicitacao["email_solicitante"]
                if resultado == "POSITIVA"
                else None
            ),
            "email_enviado": False
        }), 200

    except Error:
        if conexao is not None:
            conexao.rollback()

        app.logger.exception("Erro ao avaliar solicitação.")

        return jsonify({
            "erro": "Não foi possível registrar a análise."
        }), 500

    finally:
        if cursor_sql is not None:
            cursor_sql.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


def buscar_protocolo(protocolo):
    if app.config["DEMO_PUBLICA"]:
        return next((r for r in encaixes_demo() if r["protocolo"].casefold() == protocolo.casefold()), None), 200
    resposta, status = listar_solicitacoes()
    if status != 200:
        return None, status
    return next((r for r in resposta.get_json()['solicitacoes']
                 if r['protocolo'].casefold() == protocolo.casefold()), None), 200


@app.post("/api/agendamento/sugerir")
def sugerir_agendamento():
    dados = request.get_json(silent=True) or {}
    if not isinstance(dados, dict) or not isinstance(dados.get('protocolo'), str):
        return jsonify({'erro': 'Informe o protocolo.'}), 400
    registro, status = buscar_protocolo(dados['protocolo'])
    if status != 200:
        return jsonify({'erro': 'Banco indisponível.'}), 503
    if not registro:
        return jsonify({'erro': 'Protocolo não encontrado.'}), 404
    try:
        parametros = validar_planejamento(registro, dados.get('saida_prevista', ''),
                                         dados.get('retorno_previsto', ''), dados.get('tipo_veiculo'))
    except (ValueError, TypeError) as erro:
        return jsonify({'erro': str(erro)}), 400
    if app.config["DEMO_PUBLICA"]:
        capacidade = 4 if parametros["tipo_veiculo"] == "CARRO" else 12
        veiculos = [{"id": 1, "codigo": "DEMO-" + parametros["tipo_veiculo"], "capacidade": capacidade}] if capacidade >= parametros["quantidade_passageiros"] else []
        return jsonify({"registro": registro, "parametros": parametros, "veiculos": veiculos, "simulacao": True})
    # Reutiliza a consulta existente, sem gravar dados.
    with app.test_request_context(json=parametros):
        resposta, status = verificar_disponibilidade()
    if status != 200:
        return resposta, status
    return jsonify({'registro': registro, 'parametros': parametros,
                    'veiculos': resposta.get_json()['veiculos']})


@app.post("/api/agendamento/confirmar-demo")
def confirmar_demo():
    if not app.config["DEMO_PUBLICA"]:
        return jsonify({"erro": "Disponível apenas na demonstração."}), 404
    resposta = sugerir_agendamento()
    if isinstance(resposta, tuple):
        return resposta
    dados = resposta.get_json()
    if not dados["veiculos"] or request.get_json().get("veiculo_id") != dados["veiculos"][0]["id"]:
        return jsonify({"erro": "Veículo fictício indisponível."}), 400
    return jsonify({"codigo_viagem": "SIM-" + dados["registro"]["protocolo"], "simulacao": True})


@app.post("/api/agente")
def consultar_agente():
    dados = request.get_json(silent=True)
    pergunta = dados.get("pergunta") if isinstance(dados, dict) else None
    if not isinstance(pergunta, str) or not pergunta.strip() or len(pergunta) > 500:
        return jsonify({"erro": "Informe uma pergunta de até 500 caracteres."}), 400

    try:
        acao, protocolo = interpretar_pedido(pergunta)
    except ModeloIndisponivel as erro:
        app.logger.warning("Falha na classificação do agente: %s", erro)
        return jsonify({"erro": "O modelo de IA está indisponível no momento."}), 503

    if acao == "planejar":
        if not protocolo or protocolo.casefold() not in pergunta.casefold():
            return jsonify({'acao': acao, 'resposta': 'Informe o protocolo literal da solicitação.', 'referencias': []})
        registro, status = buscar_protocolo(protocolo)
        if status != 200:
            return jsonify({'erro': 'Banco indisponível.'}), 503
        if not registro:
            return jsonify({'acao': acao, 'resposta': 'Protocolo não encontrado.', 'referencias': []})
        return jsonify({'acao': acao, 'resposta': 'Solicitação encontrada. Revise os dados e informe os horários e o veículo autorizado.', 'referencias': [], 'planejamento': registro})

    if acao == "fora_do_escopo":
        return jsonify({
            "acao": acao,
            "resposta": "Posso listar encaixes de amanhã, conferir dados ausentes "
                        "ou preparar um rascunho de e-mail para um protocolo.",
            "referencias": [],
        })

    consulta, status = consultar_encaixes_amanha()
    if status != 200:
        return jsonify({"erro": "A consulta de encaixes está indisponível no momento."}), 503

    resposta, registros = montar_resposta(acao, pergunta, protocolo, consulta.get_json()["encaixes"])
    return jsonify({
        "acao": acao,
        "resposta": resposta,
        "referencias": [{"id": item["id"], "protocolo": item["protocolo"]} for item in registros],
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True
    )
