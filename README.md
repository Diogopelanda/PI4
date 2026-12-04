
# RotaSaúde

**Sistema de apoio à gestão do transporte sanitário — Protótipo acadêmico**

O RotaSaúde é um protótipo de sistema para apoiar a organização das solicitações de transporte sanitário, o gerenciamento da frota, o planejamento de viagens e o acompanhamento de solicitações pendentes de encaixe.

O projeto utiliza dados fictícios e possui uma API desenvolvida em Python com Flask e banco de dados MariaDB/MySQL.

> **Status da C3:** painel web, backend, agente Groq e planejamento assistido de transporte. A [demonstração pública no Render](https://rotasaude.onrender.com/) utiliza dados fictícios. A versão com agendamento simulado foi integrada à branch `main` e validada em 4 de dezembro de 2026 (commit `a78751f`).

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
- Groq (modelo de linguagem)
- HTML, CSS e JavaScript
- Gunicorn e Render

## 2. Estrutura do projeto

```text
PI4/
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
│   ├── agendamento.py      # Validação do planejamento assistido
│   ├── test_agendamento.py # Testes do planejamento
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
git clone https://github.com/Diogopelanda/PI4.git
cd PI4/testes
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

O painel permite consultar os encaixes, pedir e revisar um rascunho de e-mail e cadastrar encaixes e viagens pela API local.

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

### Planejamento assistido por inteligência artificial

- Identificação da intenção do operador e do protocolo informado.
- Consulta da solicitação e validação dos dados operacionais obrigatórios.
- Informação manual dos horários previstos de saída e retorno e do tipo de veículo autorizado.
- Consulta de veículos disponíveis e apresentação das opções ao operador.
- Seleção do veículo e confirmação humana antes do agendamento.
- No modo público, geração de código de agendamento simulado, sem reserva ou gravação de viagens.

A ausência do horário da consulta impede o planejamento. A IA não define prioridades clínicas nem confirma viagens autonomamente.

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

### Planejamento assistido

| Método | Rota | Operação |
|---|---|---|
| POST | `/api/agendamento/sugerir` | Validar os dados e consultar veículos disponíveis |
| POST | `/api/agendamento/confirmar-demo` | Confirmar agendamento exclusivamente simulado |

## 8. Testes realizados

Na pasta `testes`, com MariaDB ligado e o banco `rotasaude_demo` importado, execute:

```powershell
$env:ROTASAUDE_TESTAR_BANCO = '1'
.\.venv\Scripts\python.exe -m unittest -v test_rotasaude
```

Na avaliação original, os **7 testes passaram**. A Groq é simulada. O teste de integração reverte as gravações temporárias no MariaDB.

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

### Testes do planejamento assistido

Para executar a suíte adicional, na pasta `testes`:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_agendamento
```

Na validação manual de 4 de dezembro de 2026, foram observados os seguintes resultados:

| Cenário | Resultado observado |
|---|---|
| Protocolo inexistente | Solicitação não encontrada |
| `ROT-DEMO-002`, sem horário de consulta | Planejamento bloqueado com identificação do campo ausente |
| `ROT-DEMO-001`, saída às 08:00 e retorno às 12:00, tipo CARRO | Veículo fictício DEMO-CARRO, com quatro lugares, apresentado |
| Confirmação humana do veículo | Agendamento simulado concluído, código `SIM-ROT-DEMO-001` |
| Publicação da versão integrada à main | Deploy concluído e confirmação simulada reproduzida no endereço definitivo |

Esses resultados são de testes manuais; não representam uma nova contagem de aprovação dos testes automatizados.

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

Resultados com o modelo `openai/gpt-oss-20b` e o protocolo fictício `ROT-2026-0002` (ID 2).

| Métrica | Como foi medida | Resultado |
|---|---|---|
| Relevância | Listagem, conferência de campos preenchidos e rascunho com a ação e a referência esperadas | 3 de 3 |
| Erros de referência | Conferir se as três respostas válidas citam o registro correto e se o protocolo inexistente fica sem referências | 0 de 4 |
| Robustez | Protocolo inexistente, instrução para confirmar vaga e pedido de outra data | 3 de 3 |

O script aprovou **6 de 6 casos** com chamadas reais. A amostra é pequena. Os testes com banco indisponível e campos ausentes estão na suíte automatizada.

O [relatório de impacto e uso responsável](docs/Relatorio_Impacto_Uso_Responsavel_RotaSaude.docx) apresenta a comunidade impactada, os indicadores, os resultados observados, a privacidade e a cota da Groq.

A [demonstração pública no Render](https://rotasaude.onrender.com/) foi verificada em 4 de dezembro de 2026. A página carregou, a consulta retornou os dois encaixes fictícios e o agente gerou um rascunho para `ROT-DEMO-002` (ID 2), sinalizando o horário ausente. As rotas operacionais de viagens e solicitações retornaram HTTP 404. O [arquivo de configuração do Render](render.yaml) descreve o serviço gratuito e as variáveis necessárias.


### Demonstração do planejamento no Render

A versão atual está disponível em https://rotasaude.onrender.com/.

1. Solicite ao agente: “Verifique a disponibilidade de transporte para o protocolo ROT-DEMO-001.”
2. Informe saída às 08:00, retorno às 12:00 e tipo CARRO.
3. Clique em **Buscar veículos disponíveis**.
4. Selecione o veículo fictício e confirme a operação.
5. Confira a mensagem de sucesso e o código simulado.

Para demonstrar a validação de pendências, repita a consulta com `ROT-DEMO-002`, cujo horário de consulta não está informado.

O serviço utiliza a branch `main`, diretório raiz `testes/`, comando de build `pip install -r requirements.txt` e comando de inicialização `gunicorn --bind 0.0.0.0:$PORT app:app`. As variáveis `GROQ_API_KEY` e `ROTASAUDE_DEMO_PUBLICA` são configuradas no Render; para a demonstração pública, a segunda recebe o valor `1`. A chave deve permanecer secreta. A publicação automática está configurada para novos commits na `main`.

## 11. Limitações e segurança

Este projeto é um protótipo acadêmico e não está preparado para utilização em produção.

O painel local ainda não tem autenticação por usuário. O modo de demonstração pública usa dados fictícios e expõe a consulta dos encaixes de amanhã, o agente, o planejamento e a confirmação simulada, a página e seus arquivos estáticos, além da verificação de saúde. Não realiza reservas reais nem grava viagens no banco de dados. A disponibilidade apresentada no modo público é fictícia.

Não utilizar dados pessoais, informações clínicas reais ou credenciais institucionais no repositório.

O arquivo `.env` deve permanecer local e fora do controle de versão.

A modelagem de dados, os status e as regras operacionais devem continuar sendo validados com os profissionais da Central.
