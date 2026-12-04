-- RotaSaúde - esquema inicial (versão 0.1)
-- Compatível com MySQL 8.x e MariaDB recente.
-- Utilize somente dados fictícios/anônimos no protótipo acadêmico.

CREATE DATABASE IF NOT EXISTS rotasaude
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE rotasaude;

CREATE TABLE IF NOT EXISTS usuarios (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome_exibicao VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    perfil ENUM('ADMIN', 'OPERADOR') NOT NULL DEFAULT 'OPERADOR',
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS unidades_saude (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(160) NOT NULL,
    tipo VARCHAR(60) NULL,
    bairro VARCHAR(100) NULL,
    municipio VARCHAR(100) NOT NULL DEFAULT 'Vila Velha',
    ativa BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS locais (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome_referencia VARCHAR(160) NOT NULL,
    tipo ENUM('ORIGEM', 'DESTINO', 'AMBOS') NOT NULL DEFAULT 'AMBOS',
    bairro VARCHAR(100) NULL,
    endereco_referencia VARCHAR(255) NULL,
    latitude DECIMAL(10,7) NULL,
    longitude DECIMAL(10,7) NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT chk_local_latitude CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),
    CONSTRAINT chk_local_longitude CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS veiculos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    codigo_interno VARCHAR(40) NOT NULL UNIQUE,
    tipo VARCHAR(80) NOT NULL,
    capacidade_passageiros SMALLINT UNSIGNED NOT NULL,
    vagas_cadeira_rodas SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    suporta_maca BOOLEAN NOT NULL DEFAULT FALSE,
    status ENUM('ATIVO', 'MANUTENCAO', 'INATIVO') NOT NULL DEFAULT 'ATIVO',
    observacao_operacional VARCHAR(255) NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_veiculo_capacidade CHECK (capacidade_passageiros > 0),
    CONSTRAINT chk_veiculo_cadeiras CHECK (vagas_cadeira_rodas <= capacidade_passageiros)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS motoristas (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome_exibicao VARCHAR(120) NOT NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    observacao_operacional VARCHAR(255) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS solicitacoes (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    protocolo VARCHAR(40) NOT NULL UNIQUE,
    codigo_paciente VARCHAR(40) NOT NULL,
    unidade_solicitante_id BIGINT UNSIGNED NOT NULL,
    origem_local_id BIGINT UNSIGNED NOT NULL,
    destino_local_id BIGINT UNSIGNED NOT NULL,
    solicitada_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atendimento_em DATETIME NOT NULL,
    tipo_deslocamento ENUM('IDA', 'IDA_E_VOLTA') NOT NULL DEFAULT 'IDA',
    quantidade_acompanhantes TINYINT UNSIGNED NOT NULL DEFAULT 0,
    requer_cadeira_rodas BOOLEAN NOT NULL DEFAULT FALSE,
    requer_maca BOOLEAN NOT NULL DEFAULT FALSE,
    status ENUM(
      'RECEBIDA', 'EM_ANALISE', 'PENDENTE_INFORMACAO',
      'PROGRAMADA', 'CONCLUIDA', 'CANCELADA'
    ) NOT NULL DEFAULT 'RECEBIDA',
    observacao_operacional VARCHAR(500) NULL,
    criada_por BIGINT UNSIGNED NULL,
    atualizada_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_solicitacao_unidade FOREIGN KEY (unidade_solicitante_id)
      REFERENCES unidades_saude(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_solicitacao_origem FOREIGN KEY (origem_local_id)
      REFERENCES locais(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_solicitacao_destino FOREIGN KEY (destino_local_id)
      REFERENCES locais(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_solicitacao_usuario FOREIGN KEY (criada_por)
      REFERENCES usuarios(id) ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT chk_solicitacao_locais CHECK (origem_local_id <> destino_local_id),
    INDEX idx_solicitacoes_data_status (atendimento_em, status),
    INDEX idx_solicitacoes_unidade (unidade_solicitante_id),
    INDEX idx_solicitacoes_paciente_codigo (codigo_paciente)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS viagens (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    codigo_viagem VARCHAR(40) NOT NULL UNIQUE,
    data_viagem DATE NOT NULL,
    veiculo_id BIGINT UNSIGNED NOT NULL,
    motorista_id BIGINT UNSIGNED NULL,
    saida_prevista DATETIME NOT NULL,
    retorno_previsto DATETIME NULL,
    status ENUM('SUGERIDA', 'CONFIRMADA', 'EM_ANDAMENTO', 'CONCLUIDA', 'CANCELADA')
      NOT NULL DEFAULT 'SUGERIDA',
    distancia_estimada_km DECIMAL(8,2) NULL,
    criada_por BIGINT UNSIGNED NULL,
    confirmada_por BIGINT UNSIGNED NULL,
    criada_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_viagem_veiculo FOREIGN KEY (veiculo_id)
      REFERENCES veiculos(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_viagem_motorista FOREIGN KEY (motorista_id)
      REFERENCES motoristas(id) ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_viagem_criada_por FOREIGN KEY (criada_por)
      REFERENCES usuarios(id) ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_viagem_confirmada_por FOREIGN KEY (confirmada_por)
      REFERENCES usuarios(id) ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT chk_viagem_horarios CHECK (retorno_previsto IS NULL OR retorno_previsto >= saida_prevista),
    CONSTRAINT chk_viagem_distancia CHECK (distancia_estimada_km IS NULL OR distancia_estimada_km >= 0),
    INDEX idx_viagens_data_status (data_viagem, status),
    INDEX idx_viagens_veiculo_data (veiculo_id, data_viagem)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS viagem_solicitacoes (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    viagem_id BIGINT UNSIGNED NOT NULL,
    solicitacao_id BIGINT UNSIGNED NOT NULL,
    trecho ENUM('IDA', 'VOLTA') NOT NULL DEFAULT 'IDA',
    ordem_embarque SMALLINT UNSIGNED NOT NULL,
    embarque_previsto DATETIME NULL,
    desembarque_previsto DATETIME NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_vs_viagem FOREIGN KEY (viagem_id)
      REFERENCES viagens(id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_vs_solicitacao FOREIGN KEY (solicitacao_id)
      REFERENCES solicitacoes(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT uq_solicitacao_trecho UNIQUE (solicitacao_id, trecho),
    CONSTRAINT uq_viagem_ordem UNIQUE (viagem_id, ordem_embarque),
    CONSTRAINT chk_vs_horarios CHECK (
      desembarque_previsto IS NULL OR embarque_previsto IS NULL OR desembarque_previsto >= embarque_previsto
    ),
    INDEX idx_vs_viagem (viagem_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS manutencoes_veiculos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    veiculo_id BIGINT UNSIGNED NOT NULL,
    aberta_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    previsao_liberacao DATETIME NULL,
    liberada_em DATETIME NULL,
    descricao_operacional VARCHAR(500) NOT NULL,
    status ENUM('ABERTA', 'EM_ANDAMENTO', 'CONCLUIDA', 'CANCELADA') NOT NULL DEFAULT 'ABERTA',
    CONSTRAINT fk_manutencao_veiculo FOREIGN KEY (veiculo_id)
      REFERENCES veiculos(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_manutencao_veiculo_status (veiculo_id, status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS registros_agente (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    usuario_id BIGINT UNSIGNED NULL,
    ferramenta VARCHAR(100) NOT NULL,
    sucesso BOOLEAN NOT NULL,
    duracao_ms INT UNSIGNED NULL,
    categoria_erro VARCHAR(100) NULL,
    executado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_agente_usuario FOREIGN KEY (usuario_id)
      REFERENCES usuarios(id) ON UPDATE CASCADE ON DELETE SET NULL,
    INDEX idx_agente_data_sucesso (executado_em, sucesso)
    -- Não armazenar prompts completos, nomes de pacientes ou dados clínicos neste log.
) ENGINE=InnoDB;
