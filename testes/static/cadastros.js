"use strict";

const formEncaixe = document.querySelector("#form-encaixe");
const formViagem = document.querySelector("#form-viagem");
const listaViagem = document.querySelector("#solicitacoes-viagem");
let solicitacoesDisponiveis = [];

function preencherOpcoes(campo, itens, rotulo) {
  campo.replaceChildren(new Option("Selecione", ""));
  for (const item of itens) campo.add(new Option(rotulo(item), item.id));
}

function exibirSolicitacoes() {
  const data = formViagem.elements.data_viagem.value;
  const visiveis = solicitacoesDisponiveis.filter(
    (item) => item.data_consulta === data && ["RECEBIDA", "EM_ANALISE"].includes(item.status)
  );
  listaViagem.replaceChildren();
  if (!visiveis.length) {
    listaViagem.textContent = data ? "Nenhuma solicitação liberada para essa data." : "Selecione a data da viagem.";
  }
  for (const item of visiveis) {
    const rotulo = document.createElement("label");
    const caixa = document.createElement("input");
    caixa.type = "checkbox";
    caixa.name = "solicitacoes";
    caixa.value = item.id;
    rotulo.append(caixa, ` ${item.protocolo} · ${item.quantidade_passageiros} passageiro(s)`);
    listaViagem.append(rotulo);
  }
}

async function carregarOpcoes(form, carregar) {
  const estado = form.querySelector("[role='status']");
  try {
    await carregar();
  } catch (erro) {
    estado.textContent = erro.message;
  }
}

formEncaixe.closest("details").addEventListener("toggle", () => {
  const unidades = formEncaixe.elements.unidade_id;
  if (formEncaixe.closest("details").open && unidades.options.length === 1) {
    carregarOpcoes(formEncaixe, async () => {
      const dados = await consultar("/api/unidades");
      preencherOpcoes(unidades, dados.unidades, (item) => item.nome);
    });
  }
});

formViagem.closest("details").addEventListener("toggle", () => {
  if (!formViagem.closest("details").open) return;
  carregarOpcoes(formViagem, async () => {
    const [{ veiculos }, { solicitacoes }] = await Promise.all([
      consultar("/api/veiculos"), consultar("/api/solicitacoes"),
    ]);
    preencherOpcoes(formViagem.elements.veiculo_id,
      veiculos.filter((item) => item.ativo && item.situacao === "DISPONIVEL"),
      (item) => `${item.codigo} · ${item.capacidade} passageiro(s)`);
    solicitacoesDisponiveis = solicitacoes;
    exibirSolicitacoes();
  });
});

function atualizarDescricao() {
  const precisaDescricao = formEncaixe.elements.tipo_atendimento.value !== "HEMODIALISE";
  document.querySelector("#descricao-atendimento").hidden = !precisaDescricao;
  formEncaixe.elements.descricao_atendimento.disabled = !precisaDescricao;
  formEncaixe.elements.descricao_atendimento.required = precisaDescricao;
}

formEncaixe.elements.tipo_atendimento.addEventListener("change", atualizarDescricao);
formViagem.elements.data_viagem.addEventListener("change", exibirSolicitacoes);

async function salvarCadastro(form, url, dados, depoisDeSalvar) {
  const botao = form.querySelector("[type='submit']");
  const estado = form.querySelector("[role='status']");
  if (botao.disabled) return;
  botao.disabled = true;
  estado.textContent = "Salvando…";
  try {
    const resultado = await consultar(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(dados),
    });
    form.reset();
    estado.textContent = `${resultado.mensagem} ${resultado.codigo_viagem || resultado.protocolo}`;
    depoisDeSalvar(resultado);
  } catch (erro) {
    estado.textContent = erro.message;
  } finally {
    botao.disabled = false;
  }
}

formEncaixe.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const dados = Object.fromEntries(new FormData(formEncaixe));
  dados.tipo_solicitacao = "ELETIVA";
  salvarCadastro(formEncaixe, "/api/encaixes", dados, () => {
    atualizarDescricao();
    carregarEncaixes();
  });
});

formViagem.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const campos = new FormData(formViagem);
  const dados = { ...Object.fromEntries(campos), solicitacoes: campos.getAll("solicitacoes") };
  if (!dados.solicitacoes.length) {
    formViagem.querySelector("[role='status']").textContent = "Selecione pelo menos uma solicitação.";
    return;
  }
  salvarCadastro(formViagem, "/api/viagens", dados, (resultado) => {
    solicitacoesDisponiveis = solicitacoesDisponiveis.filter(
      (item) => !resultado.solicitacoes_vinculadas.includes(item.id)
    );
    exibirSolicitacoes();
  });
});
