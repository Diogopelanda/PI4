"""Planejamento assistido de transporte eletivo."""

from datetime import date, time


def validar_planejamento(registro, saida, retorno, tipo):

    if registro['status'] not in (
        'RECEBIDA',
        'EM_ANALISE',
        'LISTA_ENCAIXE'
    ):
        raise ValueError(
            'Solicitação não disponível para planejamento.'
        )

    if registro['tipo_solicitacao'] != 'ELETIVA':
        raise ValueError(
            'Urgências exigem avaliação manual especializada.'
        )

    campos = (
        'local_embarque',
        'local_tratamento',
        'horario_consulta',
        'quantidade_passageiros'
    )

    if not all(registro.get(c) for c in campos):
        raise ValueError(
            'Complete os dados operacionais antes de planejar.'
        )

    if int(registro['quantidade_passageiros']) <= 0:
        raise ValueError(
            'Quantidade de passageiros inválida.'
        )

    if tipo not in ('CARRO', 'VAN'):
        raise ValueError(
            'Selecione carro ou van após avaliação operacional.'
        )

    dia = date.fromisoformat(
        str(registro['data_consulta'])
    )

    if dia < date.today():
        raise ValueError(
            'A data da consulta já passou.'
        )

    inicio = time.fromisoformat(saida)
    fim = time.fromisoformat(retorno)

    consulta = time.fromisoformat(
        str(registro['horario_consulta'])
    )

    if not inicio < consulta < fim:
        raise ValueError(
            'A saída deve anteceder a consulta '
            'e o retorno deve ser posterior.'
        )

    return {
        'data_viagem': dia.isoformat(),
        'saida_prevista': inicio.strftime('%H:%M:%S'),
        'retorno_previsto': fim.strftime('%H:%M:%S'),
        'quantidade_passageiros': int(
            registro['quantidade_passageiros']
        ),
        'tipo_veiculo': tipo
    }