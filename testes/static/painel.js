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
    if (dados.planejamento) abrirPlanejamento(dados.planejamento);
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

const painelPlanejamento = document.querySelector('#planejamento');
function abrirPlanejamento(registro) {
  if (!painelPlanejamento) return;
  painelPlanejamento.hidden = false;
  const form = document.querySelector('#form-planejamento');
  form.reset();
  document.querySelector('#opcoes-planejamento').replaceChildren();
  document.querySelector('#estado-planejamento').textContent = '';
  document.querySelector('#dados-planejamento').textContent = registro ?
    `${registro.protocolo} | ${registro.data_consulta} ${registro.horario_consulta || 'Horário não informado'} | ${registro.local_embarque} → ${registro.local_tratamento} | ${registro.status}` : '';
  if (registro) form.elements.protocolo.value = registro.protocolo;
  painelPlanejamento.scrollIntoView({behavior:'smooth'});
}
if (painelPlanejamento) {
  const form = document.querySelector('#form-planejamento');
  const opcoes = document.querySelector('#opcoes-planejamento');
  const estado = document.querySelector('#estado-planejamento');
  const post = (url, dados) => consultar(url, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(dados)});
  document.querySelector('#abrir-planejamento').onclick = () => abrirPlanejamento();
  form.addEventListener('input', () => opcoes.replaceChildren());
  form.addEventListener('submit', async evento => {
    evento.preventDefault();
    opcoes.replaceChildren();
    const botao = form.querySelector('button');
    botao.disabled = true;
    estado.textContent = 'Consultando…';
    try {
      const dados = await post('/api/agendamento/sugerir', Object.fromEntries(new FormData(form)));
      const r = dados.registro;
      document.querySelector('#dados-planejamento').textContent = `${r.protocolo} | ${r.data_consulta} ${r.horario_consulta || 'Horário não informado'} | ${r.local_embarque} → ${r.local_tratamento} | ${r.status}`;
      estado.textContent = dados.veiculos.length ? 'Selecione um veículo após revisão.' : 'Nenhum veículo disponível.';
      for (const v of dados.veiculos) {
        const b = elemento('button', `${v.codigo} — ${v.capacidade} lugares`, 'secundario');
        b.type = 'button';
        b.onclick = async () => {
          if (!confirm(`Registrar viagem planejada para ${r.protocolo}, ${v.codigo}, ${dados.parametros.saida_prevista}–${dados.parametros.retorno_previsto}? Confirme a adequação operacional.`)) return;
          for (const item of opcoes.querySelectorAll('button')) item.disabled = true;
          try {
            if (dados.simulacao) {
              const resultado = await post('/api/agendamento/confirmar-demo', {...dados.parametros, protocolo:r.protocolo, veiculo_id:v.id});
             estado.textContent = `Agendamento simulado realizado com sucesso! Código: ${resultado.codigo_viagem}. Nenhuma reserva real foi realizada.`;
             alert(estado.textContent);
              return;
            }
            if (r.status === 'LISTA_ENCAIXE') {
              await post(`/api/encaixes/${r.id}/avaliar`, {resultado:'POSITIVA'});
              estado.textContent = 'Encaixe liberado; registrando viagem…';
            }
            const resultado = await post('/api/viagens', {...dados.parametros, veiculo_id:v.id, solicitacoes:[r.id], assistido:true});
            estado.textContent = `Viagem planejada: ${resultado.codigo_viagem}. Solicitação agendada.`;
          } catch (erro) {
            estado.textContent = `${erro.message} Consulte novamente; a liberação do encaixe pode ter sido registrada.`;
          } finally {
            opcoes.replaceChildren();
            carregarEncaixes();
          }
        };
        opcoes.append(b);
      }
    } catch (erro) { estado.textContent = erro.message; }
    finally { botao.disabled = false; }
  });
}
