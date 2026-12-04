"use strict";

const lista = document.querySelector("#encaixes");
const estadoLista = document.querySelector("#estado-lista");
const atualizar = document.querySelector("#atualizar");
const formulario = document.querySelector("#formulario");
const pergunta = document.querySelector("#pergunta");
const conversa = document.querySelector("#conversa");
const estadoAgente = document.querySelector("#estado-agente");
const revisao = document.querySelector("#revisao");
const rascunho = document.querySelector("#rascunho");
const estadoCopia = document.querySelector("#estado-copia");

function elemento(tag, texto, classe) {
  const no = document.createElement(tag);
  no.textContent = texto;
  if (classe) no.className = classe;
  return no;
}

async function consultar(url, opcoes) {
  const resposta = await fetch(url, opcoes);
  const dados = await resposta.json().catch(() => null);
  if (!resposta.ok || !dados) {
    throw new Error(dados?.erro || "Não foi possível completar a consulta.");
  }
  return dados;
}

function criarRegistro(registro) {
  const item = elemento("li", "");
  const linha = elemento("div", "", "registro");
  const identificador = elemento("div", "", "identificador");
  identificador.append(
    elemento("strong", registro.protocolo),
    elemento("span", `ID ${registro.id}`)
  );
  const botao = elemento("button", "Pedir rascunho", "secundario");
  botao.type = "button";
  botao.dataset.pergunta = `Prepare um rascunho de e-mail para ${registro.protocolo}.`;
  botao.disabled = document.querySelector("#enviar").disabled;
  linha.append(identificador, botao);

  const detalhes = document.createElement("dl");
  for (const [rotulo, valor] of [
    ["Horário", registro.horario_consulta?.slice(0, 5)],
    ["Embarque", registro.local_embarque],
    ["Destino", registro.local_tratamento],
    ["Passageiros", registro.quantidade_passageiros],
  ]) {
    detalhes.append(
      elemento("dt", rotulo),
      elemento("dd", String(valor ?? "").trim() || "Não informado")
    );
  }
  item.append(linha, detalhes);
  return item;
}

async function carregarEncaixes() {
  atualizar.disabled = true;
  estadoLista.textContent = "Consultando encaixes…";
  try {
    const { encaixes } = await consultar("/api/encaixes/analise-amanha");
    lista.replaceChildren(...encaixes.map(criarRegistro));
    estadoLista.textContent = encaixes.length
      ? `${encaixes.length} ${encaixes.length === 1 ? "solicitação pendente" : "solicitações pendentes"}`
      : "Nenhum encaixe pendente para amanhã.";
  } catch {
    lista.replaceChildren();
    estadoLista.textContent = "Não foi possível carregar a lista. Tente atualizar.";
  } finally {
    atualizar.disabled = false;
  }
}

function adicionarMensagem(autor, texto, classe) {
  const mensagem = elemento("div", "", `mensagem ${classe}`);
  mensagem.append(elemento("strong", autor), elemento("p", texto));
  conversa.append(mensagem);
  conversa.scrollTop = conversa.scrollHeight;
}

function bloquearEnvio(bloqueado) {
  for (const botao of document.querySelectorAll("#enviar, [data-pergunta]")) {
    botao.disabled = bloqueado;
  }
}

async function enviar(texto) {
  texto = texto.trim();
  if (!texto || document.querySelector("#enviar").disabled) return;

  bloquearEnvio(true);
  adicionarMensagem("Você", texto, "operador");
  estadoAgente.textContent = "Consultando o agente…";
  try {
    const dados = await consultar("/api/agente", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pergunta: texto }),
    });
    if (dados.acao === "rascunho" && dados.referencias.length) {
      rascunho.value = dados.resposta;
      revisao.hidden = false;
      estadoCopia.textContent = "";
      adicionarMensagem("Agente", "Rascunho disponível para revisão abaixo.", "assistente");
      rascunho.focus();
    } else {
      adicionarMensagem("Agente", dados.resposta, "assistente");
    }
    estadoAgente.textContent = "";
  } catch (erro) {
    estadoAgente.textContent = erro.message;
  } finally {
    bloquearEnvio(false);
  }
}

atualizar.addEventListener("click", carregarEncaixes);
formulario.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const texto = pergunta.value;
  pergunta.value = "";
  enviar(texto);
});
document.addEventListener("click", (evento) => {
  const botao = evento.target.closest("[data-pergunta]");
  if (botao) enviar(botao.dataset.pergunta);
});
document.querySelector("#copiar").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(rascunho.value);
    estadoCopia.textContent = "Rascunho copiado.";
  } catch {
    rascunho.focus();
    rascunho.select();
    estadoCopia.textContent = "Texto selecionado. Pressione Ctrl+C para copiar.";
  }
});

carregarEncaixes();
