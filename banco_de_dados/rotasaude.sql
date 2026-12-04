-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Tempo de geração: 15/11/2026 às 02:05
-- Versão do servidor: 10.11.16-MariaDB
-- Versão do PHP: 8.3.36

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Banco de dados: `rotasaude`
--

-- --------------------------------------------------------

--
-- Estrutura para tabela `empresas_terceirizadas`
--

CREATE TABLE `empresas_terceirizadas` (
  `id` int(10) UNSIGNED NOT NULL,
  `nome` varchar(160) NOT NULL,
  `observacao` varchar(255) DEFAULT NULL,
  `ativa` tinyint(1) NOT NULL DEFAULT 1,
  `criada_em` timestamp NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `empresas_terceirizadas`
--

INSERT INTO `empresas_terceirizadas` (`id`, `nome`, `observacao`, `ativa`, `criada_em`) VALUES
(1, 'Empresa terceirizada 1', 'Fornecimento informado: 2 ambulâncias de urgência.', 1, '2026-11-14 15:59:13'),
(2, 'Empresa terceirizada 2', 'Fornecimento informado: 7 ambulâncias eletivas e 17 vans com capacidade para 12 passageiros.', 1, '2026-11-14 15:59:13');

-- --------------------------------------------------------

--
-- Estrutura para tabela `ocorrencias`
--

CREATE TABLE `ocorrencias` (
  `id` int(10) UNSIGNED NOT NULL,
  `solicitacao_id` int(10) UNSIGNED NOT NULL,
  `tipo` enum('ALTERACAO','CANCELAMENTO','ATRASO','AUSENCIA','OUTRA') NOT NULL,
  `descricao` varchar(500) NOT NULL,
  `registrada_em` timestamp NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `ocorrencias`
--

INSERT INTO `ocorrencias` (`id`, `solicitacao_id`, `tipo`, `descricao`, `registrada_em`) VALUES
(1, 1, 'OUTRA', 'Registro fictício de demonstração', '2026-11-14 15:56:07'),
(2, 5, 'CANCELAMENTO', 'Cancelamento para teste do RotaSaúde.', '2026-11-14 17:47:43'),
(3, 6, 'CANCELAMENTO', 'Cancelamento fictício para validar o registro de ocorrência.', '2026-11-14 20:59:09'),
(4, 7, 'OUTRA', 'Análise manual do encaixe: sem disponibilidade. Teste fictício: indisponibilidade de veículo.', '2026-11-15 00:21:51'),
(5, 8, 'OUTRA', 'Análise manual do encaixe: disponibilidade positiva.', '2026-11-15 00:38:43');

-- --------------------------------------------------------

--
-- Estrutura para tabela `solicitacoes`
--

CREATE TABLE `solicitacoes` (
  `id` int(10) UNSIGNED NOT NULL,
  `protocolo` varchar(30) NOT NULL,
  `codigo_paciente` varchar(30) NOT NULL,
  `unidade_id` int(10) UNSIGNED NOT NULL,
  `tipo_solicitacao` enum('ELETIVA','URGENCIA') NOT NULL,
  `profissao_solicitante` enum('MEDICO','ENFERMEIRO','OUTRO') NOT NULL,
  `tipo_atendimento` enum('CONSULTA','HEMODIALISE','OUTRO') NOT NULL DEFAULT 'CONSULTA',
  `descricao_atendimento` varchar(160) DEFAULT NULL,
  `data_consulta` date NOT NULL,
  `horario_consulta` time NOT NULL,
  `quantidade_passageiros` tinyint(3) UNSIGNED NOT NULL DEFAULT 1,
  `local_tratamento` varchar(180) NOT NULL,
  `local_embarque` varchar(180) NOT NULL,
  `status` enum('RECEBIDA','EM_ANALISE','AGENDADA','LISTA_ENCAIXE','CANCELADA','ATENDIDA') NOT NULL DEFAULT 'RECEBIDA',
  `confirmacao_email_enviada_em` datetime DEFAULT NULL,
  `observacao_operacional` varchar(500) DEFAULT NULL,
  `criada_em` timestamp NULL DEFAULT current_timestamp(),
  `atualizada_em` timestamp NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `solicitacoes`
--

INSERT INTO `solicitacoes` (`id`, `protocolo`, `codigo_paciente`, `unidade_id`, `tipo_solicitacao`, `profissao_solicitante`, `tipo_atendimento`, `descricao_atendimento`, `data_consulta`, `horario_consulta`, `quantidade_passageiros`, `local_tratamento`, `local_embarque`, `status`, `confirmacao_email_enviada_em`, `observacao_operacional`, `criada_em`, `atualizada_em`) VALUES
(1, 'ROT-2026-0001', 'PAC-DEMO-001', 1, 'ELETIVA', 'OUTRO', 'CONSULTA', 'Consulta especializada', '2026-11-19', '08:30:00', 1, 'Centro de Atendimento Simulado A', 'Endereço fictício A', 'AGENDADA', NULL, NULL, '2026-11-14 15:56:07', '2026-11-14 15:56:07'),
(2, 'ROT-2026-0002', 'PAC-DEMO-002', 1, 'ELETIVA', 'OUTRO', 'HEMODIALISE', NULL, '2026-11-19', '09:00:00', 1, 'Unidade de Hemodiálise Simulada', 'Endereço fictício B', 'LISTA_ENCAIXE', NULL, NULL, '2026-11-14 15:56:07', '2026-11-14 15:56:07'),
(3, 'ROT-2026-0003', 'PAC-DEMO-003', 2, 'ELETIVA', 'ENFERMEIRO', 'CONSULTA', 'Consulta de rotina', '2026-11-20', '10:00:00', 1, 'Centro de Atendimento Simulado B', 'Endereço fictício C', 'EM_ANALISE', NULL, NULL, '2026-11-14 15:56:07', '2026-11-14 19:12:20'),
(4, 'ROT-2026-0004', 'PAC-DEMO-004', 2, 'URGENCIA', 'MEDICO', 'OUTRO', 'Remoção fictícia para demonstração', '2026-11-18', '14:30:00', 2, 'Unidade de Atendimento Simulada', 'Endereço fictício D', 'RECEBIDA', NULL, NULL, '2026-11-14 15:56:07', '2026-11-14 21:52:06'),
(5, 'ROT-TESTE-001', 'PAC-DEMO-005', 1, 'ELETIVA', 'OUTRO', 'CONSULTA', 'Consulta especializada - dados atualizados', '2026-11-25', '09:00:00', 1, 'Unidade de atendimento simulada', 'Endereço fictício E - atualizado', 'CANCELADA', NULL, 'Cadastro para teste da aplicação.', '2026-11-14 16:53:19', '2026-11-14 17:47:43'),
(6, 'ROT-TESTE-2026-01', 'PAC-TESTE-001', 1, 'ELETIVA', 'MEDICO', 'CONSULTA', 'Consulta de cardiologia', '2026-11-20', '09:00:00', 1, 'Hospital de teste', 'Unidade de saúde de teste', 'CANCELADA', NULL, 'Observação atualizada pelo teste de edição.', '2026-11-14 20:48:52', '2026-11-14 20:59:09'),
(7, 'ROT-TESTE-ENCAIXE-NEG', 'PAC-TESTE-NEG', 1, 'ELETIVA', 'OUTRO', 'CONSULTA', 'Consulta fictícia para teste de encaixe', '2026-11-15', '10:00:00', 1, 'Hospital fictício de teste', 'Unidade de saúde fictícia', 'LISTA_ENCAIXE', NULL, 'Registro fictício para teste de avaliação negativa.', '2026-11-14 23:44:27', '2026-11-14 23:45:33'),
(8, 'ROT-TESTE-ENCAIXE-POS', 'PAC-TESTE-POS', 1, 'ELETIVA', 'OUTRO', 'CONSULTA', 'Consulta fictícia para teste de encaixe positivo', '2026-11-15', '11:00:00', 1, 'Hospital fictício de teste', 'Unidade de saúde fictícia', 'EM_ANALISE', NULL, 'Registro fictício para teste de avaliação positiva.', '2026-11-15 00:29:49', '2026-11-15 00:38:43');

-- --------------------------------------------------------

--
-- Estrutura para tabela `unidades_saude`
--

CREATE TABLE `unidades_saude` (
  `id` int(10) UNSIGNED NOT NULL,
  `nome` varchar(160) NOT NULL,
  `email_solicitante` varchar(190) DEFAULT NULL,
  `municipio` varchar(100) NOT NULL DEFAULT 'Vila Velha',
  `ativa` tinyint(1) NOT NULL DEFAULT 1,
  `criada_em` timestamp NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `unidades_saude`
--

INSERT INTO `unidades_saude` (`id`, `nome`, `email_solicitante`, `municipio`, `ativa`, `criada_em`) VALUES
(1, 'Unidade de Saúde Simulada A', 'unidade.a@example.test', 'Vila Velha', 1, '2026-11-14 15:56:07'),
(2, 'Unidade de Saúde Simulada B', 'unidade.b@example.test', 'Vila Velha', 1, '2026-11-14 15:56:07');

-- --------------------------------------------------------

--
-- Estrutura para tabela `veiculos`
--

CREATE TABLE `veiculos` (
  `id` int(10) UNSIGNED NOT NULL,
  `codigo` varchar(30) NOT NULL,
  `modelo` varchar(100) DEFAULT NULL,
  `placa` varchar(10) DEFAULT NULL,
  `tipo` enum('CARRO','VAN','AMBULANCIA') NOT NULL,
  `modalidade_ambulancia` enum('URGENCIA','ELETIVA') DEFAULT NULL,
  `origem_frota` enum('PROPRIA','TERCEIRIZADA') NOT NULL,
  `capacidade` smallint(5) UNSIGNED NOT NULL,
  `situacao` enum('DISPONIVEL','EM_USO','MANUTENCAO','INDISPONIVEL') NOT NULL DEFAULT 'DISPONIVEL',
  `ativo` tinyint(1) NOT NULL DEFAULT 1,
  `observacao` varchar(255) DEFAULT NULL,
  `criado_em` timestamp NULL DEFAULT current_timestamp(),
  `empresa_terceirizada_id` int(10) UNSIGNED DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `veiculos`
--

INSERT INTO `veiculos` (`id`, `codigo`, `modelo`, `placa`, `tipo`, `modalidade_ambulancia`, `origem_frota`, `capacidade`, `situacao`, `ativo`, `observacao`, `criado_em`, `empresa_terceirizada_id`) VALUES
(1, 'PROP-CAR-01', NULL, NULL, 'CARRO', NULL, 'PROPRIA', 4, 'DISPONIVEL', 1, 'Veículo fictício', '2026-11-14 15:56:07', NULL),
(2, 'PROP-VAN-01', NULL, NULL, 'VAN', NULL, 'PROPRIA', 12, 'DISPONIVEL', 1, 'Veículo fictício', '2026-11-14 15:56:07', NULL),
(3, 'PROP-AMB-01', NULL, NULL, 'AMBULANCIA', NULL, 'PROPRIA', 1, 'DISPONIVEL', 1, 'Ambulância fictícia', '2026-11-14 15:56:07', NULL),
(4, 'TERC-AMB-ELET-01', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'MANUTENCAO', 1, 'Veículo fictício em manutenção', '2026-11-14 15:56:07', 2),
(5, 'PROP-CAR-02', NULL, NULL, 'CARRO', NULL, 'PROPRIA', 4, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', NULL),
(6, 'PROP-CAR-03', NULL, NULL, 'CARRO', NULL, 'PROPRIA', 4, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', NULL),
(7, 'PROP-CAR-04', NULL, NULL, 'CARRO', NULL, 'PROPRIA', 4, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', NULL),
(8, 'PROP-VAN-02', NULL, NULL, 'VAN', NULL, 'PROPRIA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', NULL),
(9, 'PROP-AMB-02', NULL, NULL, 'AMBULANCIA', NULL, 'PROPRIA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', NULL),
(10, 'TERC-E1-AMB-URG-01', NULL, NULL, 'AMBULANCIA', 'URGENCIA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 1),
(11, 'TERC-E1-AMB-URG-02', NULL, NULL, 'AMBULANCIA', 'URGENCIA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 1),
(12, 'TERC-E2-AMB-ELET-02', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(13, 'TERC-E2-AMB-ELET-03', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(14, 'TERC-E2-AMB-ELET-04', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(15, 'TERC-E2-AMB-ELET-05', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(16, 'TERC-E2-AMB-ELET-06', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(17, 'TERC-E2-AMB-ELET-07', NULL, NULL, 'AMBULANCIA', 'ELETIVA', 'TERCEIRIZADA', 1, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(18, 'TERC-E2-VAN-01', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(19, 'TERC-E2-VAN-02', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(20, 'TERC-E2-VAN-03', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(21, 'TERC-E2-VAN-04', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(22, 'TERC-E2-VAN-05', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(23, 'TERC-E2-VAN-06', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(24, 'TERC-E2-VAN-07', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(25, 'TERC-E2-VAN-08', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(26, 'TERC-E2-VAN-09', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(27, 'TERC-E2-VAN-10', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(28, 'TERC-E2-VAN-11', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(29, 'TERC-E2-VAN-12', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(30, 'TERC-E2-VAN-13', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(31, 'TERC-E2-VAN-14', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(32, 'TERC-E2-VAN-15', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(33, 'TERC-E2-VAN-16', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(34, 'TERC-E2-VAN-17', NULL, NULL, 'VAN', NULL, 'TERCEIRIZADA', 12, 'DISPONIVEL', 1, NULL, '2026-11-14 16:12:23', 2),
(35, 'VEI-ZZZ9Z99', 'Veículo de demonstração atualizado', 'ZZZ9Z98', 'CARRO', NULL, 'PROPRIA', 4, 'INDISPONIVEL', 0, 'Registro temporário para teste do cadastro.', '2026-11-14 18:44:35', NULL);

-- --------------------------------------------------------

--
-- Estrutura para tabela `viagem_solicitacoes`
--

CREATE TABLE `viagem_solicitacoes` (
  `id` int(10) UNSIGNED NOT NULL,
  `viagem_id` int(10) UNSIGNED NOT NULL,
  `solicitacao_id` int(10) UNSIGNED NOT NULL,
  `criado_em` timestamp NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `viagem_solicitacoes`
--

INSERT INTO `viagem_solicitacoes` (`id`, `viagem_id`, `solicitacao_id`, `criado_em`) VALUES
(1, 1, 1, '2026-11-14 15:56:07'),
(2, 2, 3, '2026-11-14 18:28:29');

-- --------------------------------------------------------

--
-- Estrutura para tabela `viagens`
--

CREATE TABLE `viagens` (
  `id` int(10) UNSIGNED NOT NULL,
  `codigo_viagem` varchar(30) NOT NULL,
  `veiculo_id` int(10) UNSIGNED NOT NULL,
  `data_viagem` date NOT NULL,
  `saida_prevista` time NOT NULL,
  `retorno_previsto` time DEFAULT NULL,
  `status` enum('PLANEJADA','CONFIRMADA','EM_ANDAMENTO','CONCLUIDA','CANCELADA') NOT NULL DEFAULT 'PLANEJADA',
  `observacao` varchar(500) DEFAULT NULL,
  `criada_em` timestamp NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `viagens`
--

INSERT INTO `viagens` (`id`, `codigo_viagem`, `veiculo_id`, `data_viagem`, `saida_prevista`, `retorno_previsto`, `status`, `observacao`, `criada_em`) VALUES
(1, 'VIA-2026-0001', 2, '2026-11-19', '06:30:00', '11:30:00', 'PLANEJADA', 'Viagem fictícia para demonstração', '2026-11-14 15:56:07'),
(2, 'VIA-20261114152829152631', 8, '2026-11-20', '08:10:00', '12:10:00', 'CANCELADA', 'Horário atualizado para teste do sistema.\nCancelamento: Cancelamento para teste do RotaSaúde.', '2026-11-14 18:28:29');

--
-- Índices para tabelas despejadas
--

--
-- Índices de tabela `empresas_terceirizadas`
--
ALTER TABLE `empresas_terceirizadas`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `nome` (`nome`);

--
-- Índices de tabela `ocorrencias`
--
ALTER TABLE `ocorrencias`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_ocorrencia_solicitacao_data` (`solicitacao_id`,`registrada_em`);

--
-- Índices de tabela `solicitacoes`
--
ALTER TABLE `solicitacoes`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `protocolo` (`protocolo`),
  ADD KEY `idx_solicitacao_data_status` (`data_consulta`,`status`),
  ADD KEY `idx_solicitacao_unidade` (`unidade_id`),
  ADD KEY `idx_solicitacao_tipo` (`tipo_solicitacao`,`tipo_atendimento`);

--
-- Índices de tabela `unidades_saude`
--
ALTER TABLE `unidades_saude`
  ADD PRIMARY KEY (`id`);

--
-- Índices de tabela `veiculos`
--
ALTER TABLE `veiculos`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `codigo` (`codigo`),
  ADD UNIQUE KEY `uq_veiculos_placa` (`placa`),
  ADD KEY `fk_veiculo_empresa` (`empresa_terceirizada_id`);

--
-- Índices de tabela `viagem_solicitacoes`
--
ALTER TABLE `viagem_solicitacoes`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `uq_viagem_solicitacao` (`viagem_id`,`solicitacao_id`),
  ADD KEY `fk_vs_solicitacao` (`solicitacao_id`);

--
-- Índices de tabela `viagens`
--
ALTER TABLE `viagens`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `codigo_viagem` (`codigo_viagem`),
  ADD KEY `idx_viagem_data_status` (`data_viagem`,`status`),
  ADD KEY `idx_viagem_veiculo_data` (`veiculo_id`,`data_viagem`);

--
-- AUTO_INCREMENT para tabelas despejadas
--

--
-- AUTO_INCREMENT de tabela `empresas_terceirizadas`
--
ALTER TABLE `empresas_terceirizadas`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de tabela `ocorrencias`
--
ALTER TABLE `ocorrencias`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=6;

--
-- AUTO_INCREMENT de tabela `solicitacoes`
--
ALTER TABLE `solicitacoes`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=9;

--
-- AUTO_INCREMENT de tabela `unidades_saude`
--
ALTER TABLE `unidades_saude`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de tabela `veiculos`
--
ALTER TABLE `veiculos`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=36;

--
-- AUTO_INCREMENT de tabela `viagem_solicitacoes`
--
ALTER TABLE `viagem_solicitacoes`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de tabela `viagens`
--
ALTER TABLE `viagens`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- Restrições para tabelas despejadas
--

--
-- Restrições para tabelas `ocorrencias`
--
ALTER TABLE `ocorrencias`
  ADD CONSTRAINT `fk_ocorrencia_solicitacao` FOREIGN KEY (`solicitacao_id`) REFERENCES `solicitacoes` (`id`) ON UPDATE CASCADE;

--
-- Restrições para tabelas `solicitacoes`
--
ALTER TABLE `solicitacoes`
  ADD CONSTRAINT `fk_solicitacao_unidade` FOREIGN KEY (`unidade_id`) REFERENCES `unidades_saude` (`id`) ON UPDATE CASCADE;

--
-- Restrições para tabelas `veiculos`
--
ALTER TABLE `veiculos`
  ADD CONSTRAINT `fk_veiculo_empresa` FOREIGN KEY (`empresa_terceirizada_id`) REFERENCES `empresas_terceirizadas` (`id`) ON UPDATE CASCADE;

--
-- Restrições para tabelas `viagem_solicitacoes`
--
ALTER TABLE `viagem_solicitacoes`
  ADD CONSTRAINT `fk_vs_solicitacao` FOREIGN KEY (`solicitacao_id`) REFERENCES `solicitacoes` (`id`) ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_vs_viagem` FOREIGN KEY (`viagem_id`) REFERENCES `viagens` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Restrições para tabelas `viagens`
--
ALTER TABLE `viagens`
  ADD CONSTRAINT `fk_viagem_veiculo` FOREIGN KEY (`veiculo_id`) REFERENCES `veiculos` (`id`) ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
