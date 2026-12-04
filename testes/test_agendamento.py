import unittest
from datetime import date, timedelta
from agendamento import validar_planejamento


class TestePlanejamento(unittest.TestCase):

    def setUp(self):
        self.r = dict(
            status='EM_ANALISE',
            tipo_solicitacao='ELETIVA',
            local_embarque='A',
            local_tratamento='B',
            horario_consulta='09:00:00',
            quantidade_passageiros=2,
            data_consulta=(
                date.today() + timedelta(days=1)
            ).isoformat()
        )

    def test_valido(self):
        resultado = validar_planejamento(
            self.r, '08:00', '11:00', 'CARRO'
        )
        self.assertEqual(
            resultado['quantidade_passageiros'], 2
        )

    def test_horario(self):
        with self.assertRaises(ValueError):
            validar_planejamento(
                self.r, '10:00', '11:00', 'CARRO'
            )

    def test_urgencia(self):
        self.r['tipo_solicitacao'] = 'URGENCIA'

        with self.assertRaises(ValueError):
            validar_planejamento(
                self.r, '08:00', '11:00', 'CARRO'
            )

    def test_agendada(self):
        self.r['status'] = 'AGENDADA'

        with self.assertRaises(ValueError):
            validar_planejamento(
                self.r, '08:00', '11:00', 'CARRO'
            )

    def test_ambulancia(self):
        with self.assertRaises(ValueError):
            validar_planejamento(
                self.r, '08:00', '11:00', 'AMBULANCIA'
            )


if __name__ == '__main__':
    unittest.main()