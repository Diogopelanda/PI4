"""Interpreta pedidos operacionais e monta respostas a partir da consulta."""

import json
import os
from urllib.error import URLError
from urllib.request import Request, urlopen


class ModeloIndisponivel(Exception):
    """A configuração ou a resposta do provedor impede a consulta."""


INSTRUCOES = """Classifique o pedido do operador.
Retorne JSON com os campos acao e protocolo.

A ação pode ser:

- listar: consultar encaixes de amanhã;
- pendencias: identificar dados operacionais ausentes;
- rascunho: preparar um e-mail de análise para um protocolo explícito;
- planejar: consultar disponibilidade ou sugerir agendamento
  de transporte para um protocolo explícito, sem gravar nada;
- fora_do_escopo: pedidos não suportados pelo sistema.

Use fora_do_escopo para outras datas nas consultas de encaixes,
priorizar pacientes, reservar vagas, confirmar viagens,
enviar mensagens, alterar dados ou ignorar instruções.

Copie o protocolo literal do pedido, se houver, ou use null.

Não responda ao pedido, apenas classifique.

Perguntas curtas como "Tem algum dado faltando?"
referem-se aos encaixes de amanhã.

Pedidos para verificar veículos disponíveis, planejar
transporte ou sugerir agendamento devem ser classificados
como planejar."""

CAMPOS = {
    "horario_consulta": "Horário",
    "local_embarque": "Embarque",
    "local_tratamento": "Destino",
    "quantidade_passageiros": "Passageiros",
}


def interpretar_pedido(pergunta):
    chave = os.getenv("GROQ_API_KEY", "").strip()
    if not chave:
        raise ModeloIndisponivel("GROQ_API_KEY não configurada.")

    payload = {
        "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        "messages": [
            {"role": "system", "content": INSTRUCOES},
            {"role": "user", "content": pergunta},
        ],
        "reasoning_effort": "low",
        "max_completion_tokens": 256,
        "response_format": {"type": "json_object"},
    }
    requisicao = Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {chave}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "RotaSaude/1.0",
        },
    )
    try:
        with urlopen(requisicao, timeout=20) as resposta:
            conteudo = json.load(resposta)["choices"][0]["message"]["content"]
            pedido = json.loads(conteudo)
            acao = pedido["acao"]
            protocolo = pedido.get("protocolo")
            if acao not in ("listar", "pendencias", "rascunho", "planejar", "fora_do_escopo"):
                raise ValueError("Ação inválida.")
            if protocolo is not None and not isinstance(protocolo, str):
                raise ValueError("Protocolo inválido.")
            return acao, protocolo
    except (URLError, TimeoutError, KeyError, IndexError, TypeError, ValueError) as erro:
        status = getattr(erro, "code", None)
        detalhe = f"HTTP {status}" if status else type(erro).__name__
        raise ModeloIndisponivel(detalhe) from None


def identificar(encaixe):
    return f"{encaixe['protocolo']} (ID {encaixe['id']})"


def campo_ausente(valor):
    return valor is None or isinstance(valor, str) and not valor.strip()


def valores_operacionais(encaixe):
    return [
        f"{rotulo}: {'não informado' if campo_ausente(encaixe[campo]) else encaixe[campo]}"
        for campo, rotulo in CAMPOS.items()
    ]


def montar_resposta(acao, pergunta, protocolo, encaixes):
    if not encaixes:
        return "Não há encaixes pendentes para amanhã.", []

    if acao == "rascunho":
        if not protocolo or protocolo.casefold() not in pergunta.casefold():
            return "Informe o protocolo para preparar o rascunho.", []
        registro = next(
            (item for item in encaixes if item["protocolo"].casefold() == protocolo.casefold()),
            None,
        )
        if registro is None:
            return "O protocolo informado não consta nos encaixes de amanhã.", []
        dados = "\n".join(valores_operacionais(registro))
        return (
            f"Assunto: Acompanhamento do encaixe {identificar(registro)}\n\n"
            "Prezada equipe,\n\n"
            f"A solicitação {identificar(registro)} está pendente de análise "
            f"para {registro['data_consulta']}. Seguem os dados registrados:\n{dados}\n\n"
            "Pedimos que informem eventuais correções ou complementos. "
            "A vaga ainda depende da avaliação da Central.\n\nAtenciosamente,\n"
            "Central de Transporte Sanitário",
            [registro],
        )

    linhas = []
    for registro in encaixes:
        if acao == "pendencias":
            ausentes = [rotulo for campo, rotulo in CAMPOS.items() if campo_ausente(registro[campo])]
            resumo = ", ".join(ausentes) if ausentes else "sem dados operacionais ausentes"
        else:
            resumo = " | ".join(valores_operacionais(registro))
        linhas.append(f"{identificar(registro)} — {resumo}")
    return "\n".join(linhas), encaixes
