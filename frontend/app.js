// SIG-Log Fleet - frontend simples (HTML + CSS + JS)
// Usa a API do Lucas em API_URL. Se a API estiver fora do ar, entra em MODO DEMONSTRAÇÃO
// (dados em memória), para o frontend poder ser testado e ensaiado sem o backend.

const API_URL = "http://localhost:8000";
let modoDemo = false;
let rotasSessao = [];
let veiculos = [], viagens = [], manutencoes = [];
let sessao = null; // { token, perfil, email }

// Usuários do modo demonstração (no sistema real, quem valida é POST /auth/login)
const USUARIOS_DEMO = {
  "admin@siglog.com": { senha: "123456", perfil: "ADMIN", nome: "Administrador" },
  "operador@siglog.com": { senha: "123456", perfil: "OPERADOR", nome: "Operador" },
};

// ---------- utilidades ----------
const $ = (id) => document.getElementById(id);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const chip = (s) => `<span class="chip ${esc(s)}">${esc(s.replace("_", " ").toLowerCase())}</span>`;
const nomeVeiculo = (id) => (veiculos.find((v) => v.id === id) || {}).identificacao || id;
const nomeRota = (id) => { const r = rotasSessao.find((x) => x.id === id); return r ? `${r.origem} → ${r.destino}` : id; };

function aviso(msg, ok = false) {
  const el = $("aviso");
  el.textContent = msg; el.className = "aviso" + (ok ? " ok" : ""); el.hidden = false;
  clearTimeout(aviso.t); aviso.t = setTimeout(() => (el.hidden = true), 5000);
}

// ---------- camada de API (com modo demonstração) ----------
async function api(metodo, caminho, corpo) {
  if (!modoDemo) {
    try {
      const resp = await fetch(API_URL + caminho, {
        method: metodo,
        headers: {
          "Content-Type": "application/json",
          ...(sessao && sessao.token ? { Authorization: "Bearer " + sessao.token } : {}),
        },
        body: corpo ? JSON.stringify(corpo) : undefined,
      });
      const dados = await resp.json().catch(() => ({}));
      if (resp.status === 401 && sessao) { sair(); throw Object.assign(new Error("Sessão expirada. Entre novamente."), { negocio: true }); }
      if (resp.status === 403) throw Object.assign(new Error("Seu perfil não tem permissão para essa ação."), { negocio: true });
      if (!resp.ok) throw Object.assign(new Error(dados.message || "Erro na requisição"), { negocio: true });
      return dados;
    } catch (e) {
      if (e.negocio) throw e;
      modoDemo = true; atualizarModo();
    }
  }
  return demo(metodo, caminho, corpo);
}

function atualizarModo() {
  $("modo").textContent = modoDemo ? "Modo demonstração (API fora do ar)" : "Conectado à API";
}

// ---------- backend de demonstração ----------
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : String(Date.now() + Math.random()));
function erro(msg) { throw Object.assign(new Error(msg), { negocio: true }); }
function demo(m, p, b) {
  if (p === "/auth/login") {
    const u = USUARIOS_DEMO[(b.email || "").toLowerCase()];
    if (!u || u.senha !== b.senha) erro("E-mail ou senha inválidos");
    return { token: "demo-" + uid(), perfil: u.perfil, nome: u.nome };
  }
  if (sessao && sessao.perfil !== "ADMIN" && m === "POST" && p === "/vehicles") erro("Seu perfil não tem permissão para essa ação.");
  const [, rec, id, acao] = p.split("?")[0].split("/");
  if (rec === "vehicles") {
    if (m === "GET") return veiculos;
    if (m === "POST") {
      if (veiculos.some((v) => v.identificacao === b.identificacao)) erro("Já existe veículo com essa identificação");
      const v = { id: uid(), ...b, status: "DISPONIVEL" }; veiculos.push(v); return v;
    }
  }
  if (rec === "routes" && m === "POST") {
    if (b.origem.trim().toLowerCase() === b.destino.trim().toLowerCase()) erro("Origem e destino devem ser diferentes");
    return { id: uid(), ...b, status: "PLANEJADA" };
  }
  if (rec === "trips") {
    if (m === "GET") return viagens;
    if (m === "POST" && !id) {
      const v = veiculos.find((x) => x.id === b.veiculo_id), r = rotasSessao.find((x) => x.id === b.rota_id);
      if (!v || v.status !== "DISPONIVEL") erro("O veículo não está disponível"); // RN01/RN03
      if (r && v.modal !== r.modal) erro("O modal do veículo é diferente do modal da rota"); // RN02
      const t = { id: uid(), ...b, status: "AGENDADA" }; viagens.push(t); return t;
    }
    const t = viagens.find((x) => x.id === id), v = t && veiculos.find((x) => x.id === t.veiculo_id);
    if (acao === "start") {
      if (t.status !== "AGENDADA") erro("A viagem não está agendada");
      t.status = "EM_ANDAMENTO"; v.status = "EM_VIAGEM"; return t; // RN04
    }
    if (acao === "complete") {
      if (t.status !== "EM_ANDAMENTO") erro("A viagem não está em andamento"); // RN05
      t.status = "CONCLUIDA"; v.status = "DISPONIVEL"; return t;
    }
  }
  if (rec === "maintenance") {
    if (m === "GET") return manutencoes;
    if (m === "POST" && !id) {
      const v = veiculos.find((x) => x.id === b.veiculo_id);
      if (v.status === "EM_VIAGEM") erro("Veículo em viagem não pode entrar em manutenção"); // RN06
      v.status = "MANUTENCAO";
      const mt = { id: uid(), ...b, status: "ABERTA" }; manutencoes.push(mt); return mt;
    }
    if (acao === "close") {
      const mt = manutencoes.find((x) => x.id === id); mt.status = "ENCERRADA";
      veiculos.find((x) => x.id === mt.veiculo_id).status = "DISPONIVEL"; return mt;
    }
  }
  erro("Operação não suportada no modo demonstração");
}

// ---------- login e perfis ----------
// ADMIN: tudo. OPERADOR: rotas, viagens e manutenções; não cadastra veículos.
function aplicarPerfil() {
  const admin = sessao.perfil === "ADMIN";
  document.querySelectorAll(".so-admin").forEach((el) => (el.hidden = !admin));
  $("usuario-info").textContent = `${sessao.email} (${admin ? "administrador" : "operador"})`;
}

async function entrar(email, senha) {
  const r = await api("POST", "/auth/login", { email, senha });
  sessao = { token: r.token, perfil: r.perfil, email };
  sessionStorage.setItem("fleet_sessao", JSON.stringify(sessao));
  $("login").hidden = true;
  aplicarPerfil();
  await carregar();
}

function sair() {
  sessao = null; sessionStorage.removeItem("fleet_sessao");
  veiculos = []; viagens = []; manutencoes = []; rotasSessao = [];
  $("login").hidden = false;
}

$("f-login").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const d = Object.fromEntries(new FormData(ev.target));
  $("login-erro").hidden = true;
  try { await entrar(d.email.trim(), d.senha); ev.target.reset(); }
  catch (e) { $("login-erro").textContent = e.message; $("login-erro").hidden = false; }
});
$("btn-sair").addEventListener("click", sair);

// ---------- carregar dados ----------
async function carregar() {
  try {
    veiculos = await api("GET", "/vehicles");
    viagens = await api("GET", "/trips");
    // Obs.: o contrato não tem GET /maintenance; a lista de manutenções vem da sessão.
  } catch (e) { aviso(e.message); }
  atualizarModo(); desenhar();
}

// ---------- desenho das telas ----------
function linhas(tbody, itens, colunas, vazio) {
  $(tbody).innerHTML = itens.length ? itens.map(colunas).join("") : `<tr><td class="vazio" colspan="5">${vazio}</td></tr>`;
}

function desenhar() {
  const fm = $("f-modal").value, fs = $("f-status").value;
  const filtrados = veiculos.filter((v) => (!fm || v.modal === fm) && (!fs || v.status === fs));
  const cont = (s) => veiculos.filter((v) => v.status === s).length;
  $("resumo").innerHTML = ["DISPONIVEL", "EM_VIAGEM", "MANUTENCAO"].map((s) => `<div><strong>${cont(s)}</strong><span>${s.replace("_", " ").toLowerCase()}</span></div>`).join("");
  linhas("t-veiculos", filtrados, (v) => `<tr><td>${esc(v.identificacao)}</td><td>${esc(v.modal)}</td><td>${esc(v.capacidade_kg)} kg</td><td>${chip(v.status)}</td></tr>`, "Nenhum veículo encontrado. Cadastre o primeiro abaixo.");

  linhas("t-rotas", rotasSessao, (r) => `<tr><td>${esc(r.origem)}</td><td>${esc(r.destino)}</td><td>${esc(r.modal)}</td><td>${chip(r.status)}</td><td></td></tr>`, "Nenhuma rota planejada ainda.");

  const opcoes = (lista, rotulo) => lista.map((x) => `<option value="${esc(x.id)}">${esc(rotulo(x))}</option>`).join("");
  $("s-rota").innerHTML = opcoes(rotasSessao, (r) => `${r.origem} → ${r.destino} (${r.modal})`);
  $("s-veiculo").innerHTML = opcoes(veiculos.filter((v) => v.status === "DISPONIVEL"), (v) => `${v.identificacao} (${v.modal})`);
  $("s-manut").innerHTML = opcoes(veiculos, (v) => `${v.identificacao} - ${v.status.toLowerCase()}`);

  linhas("t-viagens", viagens, (t) => `<tr><td>${esc(nomeRota(t.rota_id))}</td><td>${esc(nomeVeiculo(t.veiculo_id))}</td><td>${chip(t.status)}</td><td>` +
    (t.status === "AGENDADA" ? `<button data-acao="start" data-id="${esc(t.id)}">Iniciar viagem</button>` : "") +
    (t.status === "EM_ANDAMENTO" ? `<button data-acao="complete" data-id="${esc(t.id)}">Concluir viagem</button>` : "") + `</td></tr>`, "Nenhuma viagem criada. Planeje uma rota e crie a viagem.");

  linhas("t-manut", manutencoes, (m) => `<tr><td>${esc(nomeVeiculo(m.veiculo_id))}</td><td>${esc(m.tipo)}</td><td>${chip(m.status)}</td><td>` +
    (m.status === "ABERTA" ? `<button class="sec" data-acao="close" data-id="${esc(m.id)}">Encerrar manutenção</button>` : "") + `</td></tr>`, "Nenhuma manutenção registrada.");
}

// ---------- eventos ----------
document.querySelectorAll("#nav button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#nav button").forEach((x) => x.classList.toggle("on", x === b));
  document.querySelectorAll(".view").forEach((s) => (s.hidden = s.id !== b.dataset.view));
}));
["f-modal", "f-status"].forEach((id) => $(id).addEventListener("change", desenhar));

function enviar(idForm, fn) {
  $(idForm).addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const dados = Object.fromEntries(new FormData(ev.target));
    try { await fn(dados); ev.target.reset(); } catch (e) { aviso(e.message); }
  });
}

enviar("f-veiculo", async (d) => {
  d.capacidade_kg = Number(d.capacidade_kg);
  await api("POST", "/vehicles", d); aviso("Veículo cadastrado", true); await carregar();
});
enviar("f-rota", async (d) => {
  if (!d.pedido_id) delete d.pedido_id;
  const r = await api("POST", "/routes", d);
  rotasSessao.push({ ...d, ...r }); aviso("Rota planejada", true); desenhar();
});
enviar("f-viagem", async (d) => {
  await api("POST", "/trips", d); aviso("Viagem criada", true); await carregar();
});
enviar("f-manut", async (d) => {
  const mt = await api("POST", "/maintenance", d);
  if (!modoDemo) manutencoes.push({ ...d, ...mt });
  aviso("Manutenção aberta", true); await carregar();
});

document.addEventListener("click", async (ev) => {
  const b = ev.target.closest("button[data-acao]"); if (!b) return;
  const { acao, id } = b.dataset;
  try {
    if (acao === "close") {
      const mt = await api("POST", `/maintenance/${id}/close`);
      const local = manutencoes.find((x) => x.id === id); if (local) local.status = mt.status || "ENCERRADA";
      aviso("Manutenção encerrada", true);
    } else {
      await api("POST", `/trips/${id}/${acao}`);
      aviso(acao === "start" ? "Viagem iniciada" : "Viagem concluída", true);
    }
    await carregar();
  } catch (e) { aviso(e.message); }
});

// início: restaura a sessão (se houver) ou mostra o login
try { sessao = JSON.parse(sessionStorage.getItem("fleet_sessao")); } catch { sessao = null; }
if (sessao) { aplicarPerfil(); carregar(); } else { $("login").hidden = false; }
