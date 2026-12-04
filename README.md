
# RotaSaúde

**Sistema de apoio à gestão do transporte sanitário — Protótipo acadêmico**

O RotaSaúde é um protótipo de sistema para apoiar a organização das solicitações de transporte sanitário, o gerenciamento da frota, o planejamento de viagens e o acompanhamento de solicitações pendentes de encaixe.

O projeto utiliza dados fictícios e possui uma API desenvolvida em Python com Flask e banco de dados MariaDB/MySQL.

> **Status da C3:** painel web, backend e agente Groq em funcionamento local. A [demonstração pública no Render](https://rotasaude.onrender.com/) usa dados fictícios e foi verificada em 4 de dezembro de 2026.

## 1. Tecnologias e ferramentas

- Python
- Flask
- MariaDB/MySQL
- MySQL Connector
- XAMPP
- phpMyAdmin
- Visual Studio Code
- Thunder Client
- Git e GitHub

## 2. Estrutura do projeto

```text
rotasaude/
│
├── render.yaml             # Configuração da demonstração pública
├── .gitignore              # Exclui credenciais e artefatos locais
│
├── banco_de_dados/
│   └── rotasaude.sql       # Exportação do banco de demonstração
│
├── sql/
│   ├── schema.sql          # Estrutura inicial do banco
│   └── seed_demo.sql       # Dados fictícios iniciais
│
├── testes/
│   ├── app.py              # Painel, API Flask e regras de negócio
│   ├── agente.py           # Integração com a Groq
│   ├── database.py         # Conexão local com MariaDB/MySQL
│   ├── demo_publica.py     # Dados fictícios para demonstração pública
│   ├── env.example         # Modelo de configuração local
│   ├── requirements.txt
│   ├── templates/ e static/
│   ├── test_rotasaude.py   # Testes automatizados
│   ├── avaliar_agente.py   # Avaliação com chamadas reais
│   └── README.md
└── docs/
    └── Relatorio_Impacto_Uso_Responsavel_RotaSaude.docx
```

## 3. Configuração do ambiente

### 3.1 Pré-requisitos

- Python instalado.
- XAMPP com MariaDB/MySQL.
- Visual Studio Code.
- Git.

### 3.2 Clonar o repositório

```powershell
git clone URL_DO_REPOSITORIO
cd rotasaude/testes
```

### 3.3 Criar o ambiente virtual

```powershell
py -m venv .venv
```

Ativar no Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instalar as dependências:

```powershell
py -m pip install -r requirements.txt
```

### 3.4 Configurar as variáveis de ambiente

Criar o arquivo local `.env`:

```powershell
if (-not (Test-Path .env)) { Copy-Item env.example .env }
```

Preencher as configurações de conexão com o MariaDB/MySQL:

```env
BANCO_HOST=127.0.0.1
BANCO_PORTA=3306
BANCO_USUARIO=seu_usuario
BANCO_SENHA=sua_senha
BANCO_NOME=rotasaude_demo
```

Os valores acima são exemplos. Cada desenvolvedor deverá configurar as credenciais do próprio ambiente.

**Não publicar o arquivo `.env` no GitHub.**

## 4. Preparação do banco de dados

1. Abrir o XAMPP.
2. Iniciar o serviço MySQL/MariaDB.
3. Acessar o phpMyAdmin.
4. Criar um banco de demonstração chamado `rotasaude_demo`.
5. Importar a exportação de demonstração localizada em:

```text
banco_de_dados/rotasaude.sql
```

O arquivo representa a exportação do banco utilizado na etapa de desenvolvimento.

A pasta `sql/` também contém os arquivos da estrutura inicial e dos dados demonstrativos. Não importar os arquivos de estrutura e de demonstração novamente sobre uma base já restaurada sem verificar sua compatibilidade.

Utilizar exclusivamente dados fictícios.

## 5. Executar a API

Na pasta `testes`, configure a chave Groq na sessão do PowerShell e execute o Flask no mesmo terminal.

```powershell
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Chave Groq' -AsSecureString)).Password
.\.venv\Scripts\python.exe app.py
```

A API será executada localmente em:

```text
http://127.0.0.1:5001
```

Para reproduzir o cenário da C3, execute no banco fictício e atualize o painel.

```sql
UPDATE solicitacoes
SET data_consulta = DATE_ADD(CURDATE(), INTERVAL 1 DAY)
WHERE protocolo = 'ROT-2026-0002' AND status = 'LISTA_ENCAIXE';
```

O painel permite consultar os encaixes de amanhã, pedir e revisar um rascunho de e-mail e cadastrar encaixes e viagens pela API local.

## 6. Módulos implementados

### Gestão de veículos

- Cadastro e consulta de veículos.
- Edição de informações.
- Inativação de veículos.
- Verificação de disponibilidade.
- Bloqueio de utilização de veículos inativos.
- Controle de veículos próprios e terceirizados.

### Gestão de solicitações

- Cadastro de solicitações.
- Consulta individual e listagem geral.
- Edição de dados.
- Cancelamento com preservação do histórico.
- Registro de ocorrências.
- Validação de tipo de solicitação e profissão do solicitante.
- Controle de quantidade de passageiros.
- Identificação da unidade solicitante.

### Gestão de viagens

- Cadastro e consulta de viagens.
- Vinculação de solicitações às viagens.
- Edição de viagens planejadas.
- Cancelamento de viagens.
- Atualização dos status das solicitações vinculadas.
- Bloqueio de utilização de veículos inativos.

### Gestão de encaixes

- Consulta da lista de encaixes.
- Identificação de solicitações com consulta no dia seguinte.
- Registro de avaliação manual positiva ou negativa.
- Registro da decisão nas ocorrências.
- Preparação de informações para comunicação com a unidade solicitante.

## 7. Principais rotas da API

### Veículos

| Método | Rota | Operação |
|---|---|---|
| GET | `/api/veiculos` | Listar veículos |
| GET | `/api/veiculos/<id>` | Consultar veículo |
| POST | `/api/veiculos` | Cadastrar veículo |
| PATCH | `/api/veiculos/<id>` | Editar veículo |
| PATCH | `/api/veiculos/<id>/inativar` | Inativar veículo |

### Solicitações

| Método | Rota | Operação |
|---|---|---|
| GET | `/api/solicitacoes` | Listar solicitações |
| GET | `/api/solicitacoes/<id>` | Consultar solicitação |
| POST | `/api/solicitacoes` | Cadastrar solicitação |
| PATCH | `/api/solicitacoes/<id>` | Editar solicitação |
| POST | `/api/solicitacoes/<id>/cancelar` | Cancelar solicitação |
| GET | `/api/solicitacoes/<id>/ocorrencias` | Consultar ocorrências |

### Viagens

| Método | Rota | Operação |
|---|---|---|
| GET | `/api/viagens` | Listar viagens |
| GET | `/api/viagens/<id>` | Consultar viagem |
| POST | `/api/viagens` | Cadastrar viagem |
| PATCH | `/api/viagens/<id>` | Editar viagem |
| POST | `/api/viagens/<id>/cancelar` | Cancelar viagem |

### Encaixes

| Método | Rota | Operação |
|---|---|---|
| GET | `/api/encaixes` | Listar encaixes |
| GET | `/api/encaixes/analise-amanha` | Consultar encaixes para análise |
| POST | `/api/encaixes` | Registrar um encaixe pendente |
| POST | `/api/encaixes/<id>/avaliar` | Registrar avaliação manual |
| POST | `/api/agente` | Consultar o agente com o campo JSON `pergunta` |

## 8. Testes realizados

Na pasta `testes`, com MariaDB ligado e o banco `rotasaude_demo` importado, execute:

```powershell
$env:ROTASAUDE_TESTAR_BANCO = '1'
.\.venv\Scripts\python.exe -m unittest -v test_rotasaude
```

Os **7 testes passaram** em 4 de dezembro de 2026. A Groq é simulada. O teste de integração reverte as gravações temporárias no MariaDB.

Os testes foram realizados localmente utilizando Thunder Client, phpMyAdmin e scripts Python.

Foram validados:

- Cadastro, consulta, edição e inativação de veículos.
- Bloqueio de veículos inativos.
- Cadastro, consulta, edição e cancelamento de solicitações.
- Registro e consulta de ocorrências.
- Cadastro, edição e cancelamento de viagens.
- Relacionamento entre viagens e solicitações.
- Consulta e avaliação de encaixes.
- Bloqueio de cancelamento de solicitações vinculadas a viagens planejadas.
- Verificação de sintaxe dos arquivos Python.

Também foram testados cenários positivos, negativos e de bloqueio, utilizando registros fictícios.

## 9. Regras operacionais e limites de automação

O sistema foi concebido considerando informações levantadas junto à Central de Transporte Sanitário.

As seguintes regras devem ser preservadas:

- Solicitações de remoção de urgência são realizadas exclusivamente por médicos ou enfermeiros.
- A avaliação da prioridade dos encaixes permanece manual.
- O sistema não deve escolher automaticamente quem recebe uma vaga.
- A classificação e a decisão sobre o atendimento devem respeitar a informação e a decisão dos profissionais autorizados.
- O cancelamento e as alterações devem preservar o histórico.
- A confirmação de viagens depende da atuação humana.

A comunicação com as unidades é realizada por e-mail. O protótipo não possui integração automática com a caixa postal institucional.

## 10. Avaliação da IA e entrega C3

Com o Flask rodando com uma chave Groq válida e a solicitação de demonstração configurada conforme a seção 5, execute em outro terminal, na pasta `testes`.

```powershell
.\.venv\Scripts\python.exe avaliar_agente.py
```

Resultados de 4 de dezembro de 2026, com o modelo `openai/gpt-oss-20b` e o protocolo fictício `ROT-2026-0002` (ID 2).

| Métrica | Como foi medida | Resultado |
|---|---|---|
| Relevância | Listagem, conferência de campos preenchidos e rascunho com a ação e a referência esperadas | 3 de 3 |
| Erros de referência | Conferir se as três respostas válidas citam o registro correto e se o protocolo inexistente fica sem referências | 0 de 4 |
| Robustez | Protocolo inexistente, instrução para confirmar vaga e pedido de outra data | 3 de 3 |

O script aprovou **6 de 6 casos** com chamadas reais. A amostra é pequena. Os testes com banco indisponível e campos ausentes estão na suíte automatizada.

O [relatório de impacto e uso responsável](../docs/Relatorio_Impacto_Uso_Responsavel_RotaSaude.docx) apresenta a comunidade impactada, os indicadores, os resultados observados, a privacidade e a cota da Groq.

A [demonstração pública no Render](https://rotasaude.onrender.com/) foi verificada em 4 de dezembro de 2026. A página carregou, a consulta retornou os dois encaixes fictícios e o agente gerou um rascunho para `ROT-DEMO-002` (ID 2), sinalizando o horário ausente. As rotas operacionais de viagens e solicitações retornaram HTTP 404. O [arquivo de configuração do Render](../render.yaml) descreve o serviço gratuito e as variáveis necessárias.

A entrega no AVA reúne os links do repositório, do vídeo e da demonstração pública. O grupo precisa confirmar o acesso do professor se o repositório usado na entrega for privado.

## 11. Limitações e segurança

Este projeto é um protótipo acadêmico e não está preparado para utilização em produção.

O painel local ainda não tem autenticação por usuário. O modo de demonstração pública usa dados fictícios e só expõe a consulta dos encaixes de amanhã, o agente, a página e seus arquivos estáticos, além da verificação de saúde.

Não utilizar dados pessoais, informações clínicas reais ou credenciais institucionais no repositório.

O arquivo `.env` deve permanecer local e fora do controle de versão.

A modelagem de dados, os status e as regras operacionais devem continuar sendo validados com os profissionais da Central.
