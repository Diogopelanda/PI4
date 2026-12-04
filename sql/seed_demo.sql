-- Dados inteiramente fictícios para testar a aplicação. Não representam a operação real da CTS.
USE rotasaude;

INSERT INTO unidades_saude (nome, tipo, bairro) VALUES
('Unidade de Saúde Simulada A', 'UBS', 'Bairro Modelo'),
('Unidade de Saúde Simulada B', 'UBS', 'Bairro Exemplo');

INSERT INTO locais (nome_referencia, tipo, bairro, latitude, longitude) VALUES
('Ponto de embarque simulado A', 'ORIGEM', 'Bairro Modelo', NULL, NULL),
('Centro de atendimento simulado A', 'DESTINO', 'Centro', NULL, NULL),
('Ponto de embarque simulado B', 'ORIGEM', 'Bairro Exemplo', NULL, NULL),
('Centro de atendimento simulado B', 'DESTINO', 'Centro', NULL, NULL);

INSERT INTO veiculos (codigo_interno, tipo, capacidade_passageiros, vagas_cadeira_rodas, suporta_maca, status) VALUES
('VEIC-SIM-001', 'Van acessível simulada', 8, 2, FALSE, 'ATIVO'),
('VEIC-SIM-002', 'Veículo comum simulado', 4, 0, FALSE, 'ATIVO'),
('VEIC-SIM-003', 'Veículo em manutenção simulado', 4, 0, FALSE, 'MANUTENCAO');

INSERT INTO motoristas (nome_exibicao) VALUES
('Motorista Simulado 01'),
('Motorista Simulado 02');

INSERT INTO solicitacoes (
  protocolo, codigo_paciente, unidade_solicitante_id, origem_local_id, destino_local_id,
  atendimento_em, tipo_deslocamento, quantidade_acompanhantes,
  requer_cadeira_rodas, status
) VALUES
('SIM-2026-0001', 'PAC-SIM-001', 1, 1, 2, '2026-11-10 08:00:00', 'IDA_E_VOLTA', 1, TRUE, 'RECEBIDA'),
('SIM-2026-0002', 'PAC-SIM-002', 2, 3, 4, '2026-11-10 09:30:00', 'IDA', 0, FALSE, 'RECEBIDA');
