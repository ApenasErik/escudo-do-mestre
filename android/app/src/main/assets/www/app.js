"use strict";
/* Escudo do Mestre Android — app completo e independente (offline).
   Mesmas regras e formatos JSON do desktop v3.2.0 (ver regras.js).
   Dados próprios no aparelho (localStorage); exportar/importar por
   arquivo JSON, com retrato embutido, nos dois sentidos. */
const R = window.EscudoRegras;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => (Math.round(n * 100) / 100).toString().replace(".", ",");
const sinal = n => (n > 0 ? "+" + n : "" + n);

/* ── Estado ───────────────────────────────────────────────────────────── */
function estadoVazio() {
  return { v: 2, mesas: [], modelos: [], fichasSoltas: [], bibliotecas: [],
    mesaAberta: null, semeada: false,
    lixeira: { mesas: [], bibliotecas: [], fichas: [], modelos: [] } };
}
let estado = estadoVazio();
function carregar() {
  try {
    const bruto = localStorage.getItem("escudo-android-v2");
    if (bruto) { estado = Object.assign(estadoVazio(), JSON.parse(bruto)); }
    else migrarV1();
  } catch (e) { estado = estadoVazio(); }
  estado.mesas = (estado.mesas || []).map(m => { try { return R.normalizarSessao(m); } catch (e) { return null; } }).filter(Boolean);
  estado.modelos = (estado.modelos || []).map(m => { try { return R.normalizarModelo(m); } catch (e) { return null; } }).filter(Boolean);
  estado.fichasSoltas = (estado.fichasSoltas || []).map(f => { try { return R.normalizarFicha(f); } catch (e) { return null; } }).filter(Boolean);
  estado.bibliotecas = (estado.bibliotecas || []).map(b => { try { return R.normalizarBiblioteca(b); } catch (e) { return null; } }).filter(Boolean);
  if (!estado.semeada) {
    estado.semeada = true;
    if (!estado.bibliotecas.some(b => b.id === "biblioteca-basica-ddca"))
      estado.bibliotecas.push(R.normalizarBiblioteca(window.BIBLIOTECA_BASICA));
  }
  if (!estado.mesas.some(m => m.id === estado.mesaAberta))
    estado.mesaAberta = estado.mesas.length ? estado.mesas[0].id : null;
  salvar();
}
function migrarV1() {
  /* APK anterior (só leitura): mesas {nome,campanha,fichas,emCena} e fichas soltas. */
  try {
    const antigo = JSON.parse(localStorage.getItem("escudo-android") || "null");
    if (!antigo) return;
    for (const m of antigo.mesas || []) {
      const personagens = (m.fichas || []).map(f => ({ ficha: f, equipe: "Jogador",
        estado: "Pronto", origem_modelo: null }));
      estado.mesas.push(R.normalizarSessao({ nome: m.nome || "Mesa importada",
        campanha: m.campanha || "",
        escudo: { personagens, em_cena: (m.emCena || []).filter(id =>
          personagens.some(p => p.ficha.id === id)) },
        bibliotecas_ativas: null, id: R.uuid() }));
    }
    estado.fichasSoltas = (antigo.fichas || []).map(f => R.normalizarFicha(f));
  } catch (e) { /* dados antigos ilegíveis: começa limpo, sem travar */ }
}
function salvar() {
  try { localStorage.setItem("escudo-android-v2", JSON.stringify(estado)); }
  catch (e) { toast("Não consegui guardar no aparelho (armazenamento cheio?). Exporte um JSON."); }
}
function mesaAberta() { return estado.mesas.find(m => m.id === estado.mesaAberta) || null; }
function bibliotecasAtivas(sessao) {
  const s = sessao || mesaAberta();
  if (!s || s.bibliotecas_ativas === null)
    return estado.bibliotecas.filter(b => b.ativa);
  return estado.bibliotecas.filter(b => s.bibliotecas_ativas.includes(b.id));
}

/* ── Toast / modal ────────────────────────────────────────────────────── */
let toastTimer = null, desfazerAtual = null;
function toast(msg, desfazer) {
  const el = $("#toast");
  desfazerAtual = desfazer || null;
  el.innerHTML = `<span class="cresce">${esc(msg)}</span>` +
    (desfazer ? `<button onclick="executarDesfazer()">Desfazer</button>` : "") +
    `<button onclick="fecharToast()">OK</button>`;
  el.classList.add("aberto");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(fecharToast, desfazer ? 9000 : 4200);
}
window.fecharToast = () => { $("#toast").classList.remove("aberto"); desfazerAtual = null; };
window.executarDesfazer = () => { const f = desfazerAtual; fecharToast(); if (f) f(); };
function abrirModal(html) {
  $("#modal-conteudo").innerHTML = html;
  $("#modal").classList.add("aberto");
  $("#modal .folha").scrollTop = 0;
}
window.fecharModal = () => $("#modal").classList.remove("aberto");
function campo(id, rotulo, valor, tipo, extra) {
  return `<label for="${id}">${esc(rotulo)}</label>
    <input id="${id}" type="${tipo || "text"}" value="${esc(valor ?? "")}" ${extra || ""}>`;
}
function campoSelect(id, rotulo, opcoes, valor) {
  return `<label for="${id}">${esc(rotulo)}</label><select id="${id}">` +
    opcoes.map(o => {
      const [v, r] = Array.isArray(o) ? o : [o, o];
      return `<option value="${esc(v)}" ${String(v) === String(valor) ? "selected" : ""}>${esc(r)}</option>`;
    }).join("") + `</select>`;
}
function campoArea(id, rotulo, valor) {
  return `<label for="${id}">${esc(rotulo)}</label>
    <textarea id="${id}">${esc(valor || "")}</textarea>`;
}
const val = id => { const e = document.getElementById(id); return e ? e.value : ""; };
const valNum = id => Number(String(val(id)).replace(",", "."));
const marcado = id => { const e = document.getElementById(id); return !!(e && e.checked); };
function botoesModal(salvarRotulo, salvarFn) {
  return `<div class="acoes"><button onclick="fecharModal()">Cancelar</button>
    <button class="primario" onclick="${salvarFn}">${esc(salvarRotulo)}</button></div>`;
}
function tentar(fn) { try { fn(); } catch (e) { toast(e.message); } }

/* ── Exportar / importar arquivos ─────────────────────────────────────── */
function exportarArquivo(nome, objeto) {
  const texto = JSON.stringify(objeto, null, 1);
  if (window.EscudoAndroid && EscudoAndroid.salvarArquivo) {
    EscudoAndroid.salvarArquivo(nome, texto);
    toast("Escolha onde guardar " + nome);
    return;
  }
  const url = URL.createObjectURL(new Blob([texto], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url; a.download = nome; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
  toast("Exportado: " + nome);
}
window.importarArquivos = () => document.getElementById("arquivo").click();
function importarMesa(dados) {
  const { sessao, modelos, previa, bibliotecas } = R.lerMesaCompleta(dados);
  const existente = estado.mesas.find(m =>
    m.nome.toLowerCase() === sessao.nome.toLowerCase());
  if (existente) {
    if (confirm(`Já existe a mesa “${sessao.nome}” (${previa.resumo}).\n\n` +
        "OK = substituir a atual (ela vai para a lixeira, com Desfazer).\n" +
        "Cancelar = manter as duas.")) {
      estado.lixeira.mesas.push(existente);
      estado.mesas = estado.mesas.filter(m => m !== existente);
    } else {
      let n = 2;
      while (estado.mesas.some(m =>
        m.nome.toLowerCase() === (sessao.nome + " (" + n + ")").toLowerCase())) n++;
      sessao.nome = sessao.nome + " (" + n + ")";
      sessao.id = R.uuid();
    }
  }
  for (const modelo of modelos)
    if (!estado.modelos.some(m => m.id === modelo.id)) estado.modelos.push(modelo);
  for (const bib of bibliotecas)
    if (!estado.bibliotecas.some(b => b.id === bib.id)) estado.bibliotecas.push(bib);
  estado.mesas.push(sessao);
  estado.mesaAberta = sessao.id;
  return "mesa " + sessao.nome;
}
function importarBiblioteca(dados) {
  const bib = R.lerBiblioteca(dados);
  const existente = estado.bibliotecas.find(b => b.id === bib.id);
  if (existente) {
    if (confirm(`A biblioteca “${bib.nome}” já existe neste aparelho.\n\n` +
        "OK = substituir pela importada (a atual vai para a lixeira).\n" +
        "Cancelar = manter as duas (a importada ganha outro id).")) {
      estado.lixeira.bibliotecas.push(existente);
      estado.bibliotecas = estado.bibliotecas.filter(b => b !== existente);
    } else bib.id = bib.id + "-" + R.uuid().slice(0, 8);
  }
  estado.bibliotecas.push(bib);
  return "biblioteca " + bib.nome;
}
function importarDados(dados) {
  if (dados && dados.formato === "escudo-biblioteca") return importarBiblioteca(dados);
  if (dados && (dados.formato === "escudo-mesa" ||
      (dados.escudo && Array.isArray(dados.escudo.personagens) &&
       (dados.versao === 2 || dados.versao === 3))))
    return importarMesa(dados);
  const fichas = R.lerDocumento(dados);
  const { aceitas } = R.resolverDuplicados(fichas, estado.fichasSoltas, "manter");
  for (const f of aceitas) { f.id = R.uuid(); estado.fichasSoltas.push(f); }
  return aceitas.length + (aceitas.length === 1 ? " ficha" : " fichas") +
    " (em Fichas › Soltas)";
}
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("arquivo").addEventListener("change", async ev => {
    const msgs = [];
    for (const arq of ev.target.files) {
      try { msgs.push(importarDados(JSON.parse(await arq.text()))); }
      catch (e) { msgs.push(arq.name + ": " + e.message); }
    }
    salvar(); ev.target.value = ""; render();
    if (msgs.length) toast("Importado: " + msgs.join(", "));
  });
});

/* ── Navegação e telas ────────────────────────────────────────────────── */
let tela = { nome: "mesas" };
let ed = null;        // editor aberto
let atk = null;       // painel de ataque
let busca = { mesas: "", fichas: "", bibliotecas: "", catalogo: "" };
let abaFichas = "elenco";
let bibAberta = null, abaBib = "itens";
window.ir = nome => { tela = { nome }; render(); window.scrollTo(0, 0); };
window.voltar = () => {
  if ($("#modal").classList.contains("aberto")) { fecharModal(); return true; }
  if (ed) { cancelarEditor(); return true; }
  if (bibAberta) { bibAberta = null; render(); return true; }
  if (tela.nome !== "mesas") { ir("mesas"); return true; }
  return false;
};
function render() {
  document.body.classList.toggle("sem-nav", !!ed);
  const mesa = mesaAberta();
  $("#chip-mesa").innerHTML = mesa && !ed
    ? `<span class="tag ouro">${esc(mesa.nome)}</span>` : "";
  const itens = [["mesas", "▦", "Mesas"], ["escudo", "🛡", "Escudo"],
    ["fichas", "👤", "Fichas"], ["bibliotecas", "📚", "Bibliotecas"],
    ["sobre", "ℹ", "Sobre"]];
  $("#nav").innerHTML = itens.map(([n, i, r]) =>
    `<button class="${tela.nome === n ? "ativo" : ""}" onclick="ir('${n}')">
     <span class="ico">${i}</span>${r}</button>`).join("");
  renderTestes();
  const app = $("#app");
  if (ed) app.innerHTML = viewEditor();
  else if (tela.nome === "mesas") app.innerHTML = viewMesas();
  else if (tela.nome === "escudo") app.innerHTML = viewEscudo();
  else if (tela.nome === "fichas") app.innerHTML = viewFichas();
  else if (tela.nome === "bibliotecas") app.innerHTML = bibAberta ? viewBiblioteca() : viewBibliotecas();
  else if (tela.nome === "sobre") app.innerHTML = viewSobre();
}
function retratoHTML(f) {
  if (f.retrato_base64)
    return `<img class="retrato" src="data:${esc(f.retrato_mime || "image/jpeg")};base64,${f.retrato_base64}" alt="">`;
  return `<div class="iniciais">${esc(R.iniciais(f.nome))}</div>`;
}
function retratoGrandeHTML(f) {
  if (f.retrato_base64)
    return `<img class="retrato-grande" src="data:${esc(f.retrato_mime || "image/jpeg")};base64,${f.retrato_base64}" alt="Retrato de ${esc(f.nome)}">`;
  return `<div class="iniciais-grande">${esc(R.iniciais(f.nome))}</div>`;
}
function stat(rotulo, valor) {
  return `<div class="stat"><span>${esc(rotulo)}</span><b>${esc(valor)}</b></div>`;
}
function campoBusca(chave, rotulo) {
  return `<input type="search" placeholder="${esc(rotulo)}" value="${esc(busca[chave])}"
    oninput="busca['${chave}']=this.value;renderMantendoFoco(this)">`;
}
window.renderMantendoFoco = el => {
  const pos = el.selectionStart, chave = el.placeholder;
  render();
  const novo = document.querySelector(`input[placeholder="${chave}"]`);
  if (novo) { novo.focus(); novo.setSelectionRange(pos, pos); }
};
const contemBusca = (chave, texto) =>
  !busca[chave] || texto.toLowerCase().includes(busca[chave].trim().toLowerCase());

/* ── Rolador 3d6 recolhido/expandido ──────────────────────────────────── */
let testes = { aberto: false, personagem: "", pericia: "", nh: 10, mod: 0,
  ultimo: null, historico: [] };
function fichasParaTeste() {
  const lista = [];
  const mesa = mesaAberta();
  if (mesa) for (const r of mesa.escudo.personagens)
    lista.push({ chave: "elenco:" + r.ficha.id, ficha: r.ficha, origem: mesa.nome });
  for (const m of estado.modelos)
    lista.push({ chave: "modelo:" + m.id, ficha: m.ficha, origem: "Modelo" });
  for (const f of estado.fichasSoltas)
    lista.push({ chave: "solta:" + f.id, ficha: f, origem: "Solta" });
  return lista;
}
function renderTestes() {
  const el = $("#testes");
  if (ed) { el.innerHTML = ""; return; }
  const ultimo = testes.ultimo
    ? ` · ${testes.ultimo.dados.join("+")}=${testes.ultimo.total} · ${esc(testes.ultimo.classificacao)}` : "";
  let h = `<button class="aba" onclick="alternarTestes()">🎲 Testes${ultimo}
    <span style="float:right">${testes.aberto ? "▾" : "▸"}</span></button>`;
  if (testes.aberto) {
    const lista = fichasParaTeste();
    const atual = lista.find(x => x.chave === testes.personagem);
    h += `<div class="painel">
      <div class="duas"><div>${campoSelect("t-personagem", "Personagem (opcional)",
        [["", "— livre —"], ...lista.map(x => [x.chave, x.ficha.nome + " (" + x.origem + ")"])],
        testes.personagem)}</div>
      <div>${campoSelect("t-pericia", "Perícia / alvo",
        [["", "—"], ...(atual ? atual.ficha.pericias.map(p =>
          [String(R.nhPericia(atual.ficha, p)), p.nome + " (NH " + R.nhPericia(atual.ficha, p) + ")"]) : [])],
        testes.pericia)}</div></div>
      <div class="duas"><div>${campo("t-nh", "NH", testes.nh, "number")}</div>
      <div>${campo("t-mod", "Modificador", testes.mod, "number")}</div></div>
      <div class="acoes"><button class="primario" onclick="rolarTeste()">🎲 Rolar 3d6</button></div>
      <div id="t-resultado">${testes.ultimo ? resultadoTesteHTML(testes.ultimo) : ""}</div>
      ${testes.historico.length ? `<p class="muted">${testes.historico.map(esc).join("<br>")}</p>` : ""}
    </div>`;
  }
  el.innerHTML = h;
  const selP = document.getElementById("t-personagem");
  if (selP) selP.onchange = () => { testes.personagem = selP.value; testes.pericia = ""; renderTestes(); };
  const selPer = document.getElementById("t-pericia");
  if (selPer) selPer.onchange = () => {
    testes.pericia = selPer.value;
    if (selPer.value) { testes.nh = +selPer.value; document.getElementById("t-nh").value = selPer.value; }
  };
}
window.alternarTestes = () => { testes.aberto = !testes.aberto; renderTestes(); };
function resultadoTesteHTML(r) {
  return `<div class="dados">${r.dados.join(" · ")}</div>
    <p class="resultado"><b>${r.total}</b> contra NH ${r.nhEfetivo} — <b>${esc(r.classificacao)}</b><br>
    <span class="muted">margem ${sinal(r.margem)}</span></p>`;
}
window.rolarTeste = () => tentar(() => {
  testes.nh = R.inteiro(val("t-nh") || 10, "NH");
  testes.mod = R.inteiro(val("t-mod") || 0, "Modificador");
  testes.ultimo = R.rolar3d6(testes.nh, testes.mod);
  const lista = fichasParaTeste();
  const atual = lista.find(x => x.chave === testes.personagem);
  testes.historico.unshift(
    (atual ? atual.ficha.nome + " · " : "") +
    `${testes.ultimo.dados.join("+")}=${testes.ultimo.total}/NH ${testes.ultimo.nhEfetivo}: ${testes.ultimo.classificacao}`);
  testes.historico = testes.historico.slice(0, 8);
  const mesa = mesaAberta();
  if (mesa) { R.registrarRolagem(mesa, testes.historico[0]); salvar(); }
  renderTestes();
});

/* ── Mesas ────────────────────────────────────────────────────────────── */
function viewMesas() {
  let h = `<h2>Mesas</h2>${campoBusca("mesas", "Buscar mesa…")}
    <div class="acoes"><button class="primario" onclick="modalNovaMesa()">＋ Nova mesa</button>
    <button onclick="importarArquivos()">Importar JSON</button></div>`;
  const lista = estado.mesas.filter(m => contemBusca("mesas", m.nome + " " + m.campanha));
  if (!lista.length)
    h += `<div class="vazio">Nenhuma mesa ainda.<br>Crie uma mesa ou importe o JSON
      exportado do computador. Tudo fica guardado no aparelho, sem internet.</div>`;
  for (const m of lista) {
    const aberta = m.id === estado.mesaAberta;
    h += `<div class="cartao ${aberta ? "turno-atual" : ""}">
      <div class="flex"><div class="cresce"><h3>${esc(m.nome)}</h3>
      <span class="muted">${esc(m.campanha || "Sem campanha")} ·
      ${m.escudo.personagens.length} fichas · ${m.escudo.em_cena.length} em cena</span></div>
      ${aberta ? `<span class="tag ouro">aberta</span>` : ""}</div>
      <div class="acoes">
        <button class="primario" onclick="abrirMesa('${m.id}')">${aberta ? "Ir para o Escudo" : "Abrir"}</button>
        <button onclick="modalEditarMesa('${m.id}')">Editar</button>
        <button onclick="duplicarMesa('${m.id}')">Duplicar</button>
        <button onclick="exportarMesa('${m.id}')">Exportar</button>
        <button class="perigo" onclick="excluirMesa('${m.id}')">Excluir</button>
      </div></div>`;
  }
  if (estado.lixeira.mesas.length)
    h += `<p class="muted">Lixeira: ${estado.lixeira.mesas.length} mesa(s) excluída(s) —
      <button onclick="restaurarUltimaMesa()">restaurar a última</button></p>`;
  return h;
}
window.abrirMesa = id => { estado.mesaAberta = id; salvar(); ir("escudo"); };
window.modalNovaMesa = () => abrirModal(`<h2>Nova mesa</h2>
  ${campo("m-nome", "Nome da mesa", "")}${campo("m-campanha", "Campanha (opcional)", "")}
  ${botoesModal("Criar e abrir", "criarMesa()")}`);
window.criarMesa = () => tentar(() => {
  const mesa = R.novaSessao(val("m-nome").trim() || "Nova mesa", val("m-campanha"));
  estado.mesas.push(mesa); estado.mesaAberta = mesa.id;
  salvar(); fecharModal(); ir("escudo");
});
window.modalEditarMesa = id => {
  const m = estado.mesas.find(x => x.id === id);
  abrirModal(`<h2>Editar mesa</h2>${campo("m-nome", "Nome da mesa", m.nome)}
    ${campo("m-campanha", "Campanha", m.campanha)}
    ${botoesModal("Salvar", `salvarMesa('${id}')`)}`);
};
window.salvarMesa = id => tentar(() => {
  const m = estado.mesas.find(x => x.id === id);
  m.nome = R.texto(val("m-nome"), "Sessão");
  m.campanha = val("m-campanha").trim().slice(0, 120);
  salvar(); fecharModal(); render();
});
window.duplicarMesa = id => tentar(() => {
  const m = estado.mesas.find(x => x.id === id);
  const copia = R.normalizarSessao(R.clone(m));
  copia.id = R.uuid(); copia.nome = (m.nome + " (cópia)").slice(0, 120);
  const mapa = {};
  for (const r of copia.escudo.personagens) {
    const antigo = r.ficha.id;
    r.ficha = R.copiarFicha(r.ficha, { novosIds: true });
    mapa[antigo] = r.ficha.id;
  }
  copia.escudo.em_cena = copia.escudo.em_cena.map(i => mapa[i]);
  copia.escudo.combate.ordem = copia.escudo.combate.ordem.map(i => mapa[i]);
  estado.mesas.push(copia); salvar(); render();
  toast("Mesa duplicada: " + copia.nome);
});
window.exportarMesa = id => {
  const m = estado.mesas.find(x => x.id === id);
  exportarArquivo(R.nomeArquivo("mesa-" + m.nome),
    R.exportarMesa(m, estado.modelos, estado.bibliotecas));
};
window.excluirMesa = id => {
  const m = estado.mesas.find(x => x.id === id);
  if (!confirm(`Excluir a mesa “${m.nome}” com ${m.escudo.personagens.length} fichas?\n` +
      "Ela vai para a lixeira e dá para desfazer.")) return;
  estado.lixeira.mesas.push(m);
  estado.mesas = estado.mesas.filter(x => x !== m);
  if (estado.mesaAberta === id)
    estado.mesaAberta = estado.mesas.length ? estado.mesas[0].id : null;
  salvar(); render();
  toast("Mesa excluída: " + m.nome, () => {
    estado.lixeira.mesas = estado.lixeira.mesas.filter(x => x !== m);
    estado.mesas.push(m); estado.mesaAberta = m.id; salvar(); render();
  });
};
window.restaurarUltimaMesa = () => {
  const m = estado.lixeira.mesas.pop();
  if (!m) return;
  estado.mesas.push(m); estado.mesaAberta = m.id; salvar(); render();
};

/* ── Fichas (elenco / modelos / soltas) ───────────────────────────────── */
function cartaoFichaHTML(f, botoes, extra) {
  const d = R.derivados(f);
  return `<div class="cartao"><div class="flex">${retratoHTML(f)}
    <div class="cresce"><h3>${esc(f.nome)}</h3>
    <span class="tag">${esc(f.tipo)}</span><span class="tag">${d.pontosGastos}/${f.pontos_iniciais} pts</span>
    ${extra || ""}
    <br><span class="muted">ST ${f.ST} DX ${f.DX} IQ ${f.IQ} HT ${f.HT} ·
    PV ${f.pv_atual}/${d.pv} · PF ${f.pf_atual}/${d.pf} · Esquiva ${d.esquivaEfetiva} ·
    RD média ${fmt(d.rdMedia)} · Vel. ${fmt(d.velocidade)}</span>
    ${d.avisos.length ? `<br><span class="tag vermelho">⚠ ${esc(d.avisos.join(" "))}</span>` : ""}
    </div></div><div class="acoes">${botoes}</div></div>`;
}
function viewFichas() {
  const mesa = mesaAberta();
  let h = `<h2>Fichas</h2>
    <div class="abas">
      <button class="${abaFichas === "elenco" ? "ativo" : ""}" onclick="abaFichas='elenco';render()">Elenco${mesa ? " · " + esc(mesa.nome) : ""}</button>
      <button class="${abaFichas === "modelos" ? "ativo" : ""}" onclick="abaFichas='modelos';render()">Modelos / inimigos</button>
      <button class="${abaFichas === "soltas" ? "ativo" : ""}" onclick="abaFichas='soltas';render()">Soltas</button>
    </div>${campoBusca("fichas", "Buscar ficha…")}
    <div class="acoes"><button class="primario" onclick="modalPontosIniciais('${abaFichas}')">＋ Nova ficha</button>
    <button onclick="importarArquivos()">Importar JSON</button>
    ${abaFichas === "modelos" && estado.modelos.length
      ? `<button onclick="exportarModelos()">Exportar modelos</button>` : ""}</div>`;
  if (abaFichas === "elenco") {
    if (!mesa) return h + `<div class="vazio">Nenhuma mesa aberta.<br>
      Crie ou abra uma mesa na aba Mesas.</div>`;
    const lista = mesa.escudo.personagens.filter(r => contemBusca("fichas", r.ficha.nome));
    if (!lista.length) h += `<div class="vazio">Elenco vazio nesta mesa.</div>`;
    for (const r of lista) {
      const emCena = mesa.escudo.em_cena.includes(r.ficha.id);
      h += cartaoFichaHTML(r.ficha, `
        <button class="primario" onclick="editarFichaElenco('${r.ficha.id}')">Editar</button>
        <button onclick="alternarCena('${r.ficha.id}')">${emCena ? "Sair da cena" : "Entrar na cena"}</button>
        <button onclick="exportarFichaElenco('${r.ficha.id}')">Exportar</button>
        <button onclick="salvarComoModelo('${r.ficha.id}')">Salvar modelo</button>
        <button onclick="duplicarFichaElenco('${r.ficha.id}')">Duplicar</button>
        <button class="perigo" onclick="excluirFichaElenco('${r.ficha.id}')">Excluir</button>`,
        `<span class="tag">${esc(r.equipe)}</span><span class="tag">${esc(r.estado)}</span>` +
        (emCena ? `<span class="tag verde">em cena</span>` : ""));
    }
  } else if (abaFichas === "modelos") {
    const lista = estado.modelos.filter(m => contemBusca("fichas", m.ficha.nome));
    if (!lista.length) h += `<div class="vazio">Nenhum modelo ainda.<br>
      Crie uma ficha aqui ou salve uma do elenco como modelo.</div>`;
    for (const m of lista)
      h += cartaoFichaHTML(m.ficha, `
        <button class="primario" onclick="editarModelo('${m.id}')">Editar</button>
        <button onclick="modalInstanciar('${m.id}')" ${mesa ? "" : "disabled"}>Adicionar à mesa</button>
        <button onclick="exportarFichaObjeto('modelo','${m.id}')">Exportar</button>
        <button class="perigo" onclick="excluirModelo('${m.id}')">Excluir</button>`,
        m.descricao ? `<br><span class="muted">${esc(m.descricao)}</span>` : "");
  } else {
    const lista = estado.fichasSoltas.filter(f => contemBusca("fichas", f.nome));
    if (!lista.length) h += `<div class="vazio">Nenhuma ficha solta.<br>
      Fichas importadas de JSON aparecem aqui.</div>`;
    for (const f of lista)
      h += cartaoFichaHTML(f, `
        <button class="primario" onclick="editarSolta('${f.id}')">Editar</button>
        <button onclick="adicionarSoltaAMesa('${f.id}')" ${mesa ? "" : "disabled"}>Adicionar à mesa</button>
        <button onclick="exportarFichaObjeto('solta','${f.id}')">Exportar</button>
        <button onclick="soltoParaModelo('${f.id}')">Virar modelo</button>
        <button class="perigo" onclick="excluirSolta('${f.id}')">Excluir</button>`);
  }
  return h;
}
window.exportarFichaObjeto = (tipo, id) => {
  const f = tipo === "modelo"
    ? estado.modelos.find(m => m.id === id).ficha
    : estado.fichasSoltas.find(x => x.id === id);
  exportarArquivo(R.nomeArquivo("ficha-" + f.nome), R.exportarFicha(f));
};
window.exportarFichaElenco = id => {
  const r = mesaAberta().escudo.personagens.find(x => x.ficha.id === id);
  exportarArquivo(R.nomeArquivo("ficha-" + r.ficha.nome), R.exportarFicha(r.ficha));
};
window.exportarModelos = () =>
  exportarArquivo("modelos-inimigos.json",
    R.exportarPacote(estado.modelos.map(m => m.ficha)));
window.alternarCena = id => tentar(() => {
  const mesa = mesaAberta(), e = mesa.escudo;
  if (e.em_cena.includes(id)) {
    e.em_cena = e.em_cena.filter(i => i !== id);
    const pos = e.combate.ordem.indexOf(id);
    if (pos >= 0) {
      e.combate.ordem.splice(pos, 1);
      if (!e.combate.ordem.length) { e.combate.indice = 0; e.combate.rodada = 1; }
      else if (pos < e.combate.indice) e.combate.indice--;
      else if (e.combate.indice >= e.combate.ordem.length) { e.combate.indice = 0; e.combate.rodada++; }
    }
    if (e.modo_combate && !e.em_cena.length) e.modo_combate = false;
  } else {
    e.em_cena.push(id);
    if (e.modo_combate) R.sincronizarOrdem(mesa);
  }
  salvar(); render();
});
window.salvarComoModelo = id => tentar(() => {
  const r = mesaAberta().escudo.personagens.find(x => x.ficha.id === id);
  const ficha = R.copiarFicha(r.ficha, { novosIds: true, restaurar: true });
  ficha.tipo = "NPC";
  estado.modelos.push({ ficha, descricao: "", id: R.uuid() });
  salvar(); toast("Modelo salvo: " + ficha.nome);
});
window.duplicarFichaElenco = id => tentar(() => {
  const mesa = mesaAberta();
  const r = mesa.escudo.personagens.find(x => x.ficha.id === id);
  const copia = R.copiarFicha(r.ficha, { novosIds: true, restaurar: true });
  copia.nome = (copia.nome + " (cópia)").slice(0, 120);
  mesa.escudo.personagens.push({ ficha: copia, equipe: r.equipe,
    estado: "Pronto", origem_modelo: r.origem_modelo });
  salvar(); render();
});
window.excluirFichaElenco = id => {
  const mesa = mesaAberta();
  const r = mesa.escudo.personagens.find(x => x.ficha.id === id);
  if (!confirm(`Excluir “${r.ficha.nome}” do elenco desta mesa? Dá para desfazer.`)) return;
  const estavaEmCena = mesa.escudo.em_cena.includes(id);
  if (estavaEmCena) alternarCenaSilencioso(mesa, id);
  mesa.escudo.personagens = mesa.escudo.personagens.filter(x => x !== r);
  salvar(); render();
  toast("Ficha excluída: " + r.ficha.nome, () => {
    mesa.escudo.personagens.push(r);
    if (estavaEmCena) { mesa.escudo.em_cena.push(id); if (mesa.escudo.modo_combate) R.sincronizarOrdem(mesa); }
    salvar(); render();
  });
};
function alternarCenaSilencioso(mesa, id) {
  const e = mesa.escudo;
  e.em_cena = e.em_cena.filter(i => i !== id);
  e.combate.ordem = e.combate.ordem.filter(i => i !== id);
  if (e.combate.indice >= e.combate.ordem.length) e.combate.indice = 0;
  if (!e.em_cena.length) e.modo_combate = false;
}
window.excluirModelo = id => {
  const m = estado.modelos.find(x => x.id === id);
  if (!confirm(`Excluir o modelo “${m.ficha.nome}”? Dá para desfazer.`)) return;
  estado.modelos = estado.modelos.filter(x => x !== m);
  estado.lixeira.modelos.push(m); salvar(); render();
  toast("Modelo excluído: " + m.ficha.nome, () => {
    estado.modelos.push(m); salvar(); render();
  });
};
window.excluirSolta = id => {
  const f = estado.fichasSoltas.find(x => x.id === id);
  if (!confirm(`Excluir a ficha “${f.nome}”? Dá para desfazer.`)) return;
  estado.fichasSoltas = estado.fichasSoltas.filter(x => x !== f);
  salvar(); render();
  toast("Ficha excluída: " + f.nome, () => {
    estado.fichasSoltas.push(f); salvar(); render();
  });
};
window.adicionarSoltaAMesa = id => tentar(() => {
  const mesa = mesaAberta();
  const f = estado.fichasSoltas.find(x => x.id === id);
  const copia = R.copiarFicha(f, { novosIds: true });
  mesa.escudo.personagens.push({ ficha: copia, equipe: "Jogador",
    estado: "Pronto", origem_modelo: null });
  salvar(); toast(copia.nome + " entrou no elenco de " + mesa.nome);
});
window.soltoParaModelo = id => tentar(() => {
  const f = estado.fichasSoltas.find(x => x.id === id);
  const ficha = R.copiarFicha(f, { novosIds: true, restaurar: true });
  ficha.tipo = "NPC";
  estado.modelos.push({ ficha, descricao: "", id: R.uuid() });
  salvar(); toast("Modelo criado: " + ficha.nome);
});
window.modalInstanciar = id => {
  const m = estado.modelos.find(x => x.id === id);
  abrirModal(`<h2>Adicionar à mesa</h2>
    <p class="muted">${esc(m.ficha.nome)} entra em cena com PV/PF cheios,
    numerado (#1, #2…) como no computador.</p>
    ${campo("i-qtd", "Quantidade (1–100)", 1, "number", 'min="1" max="100"')}
    ${campoSelect("i-equipe", "Equipe", R.EQUIPES, "Inimigo")}
    ${botoesModal("Adicionar", `instanciarModelo('${id}')`)}`);
};
window.instanciarModelo = id => tentar(() => {
  const mesa = mesaAberta();
  const modelo = estado.modelos.find(x => x.id === id);
  const qtd = R.inteiro(val("i-qtd"), "Quantidade", 1);
  if (qtd > 100) throw new Error("Insira até 100 inimigos por operação.");
  const nomes = new Set(mesa.escudo.personagens.map(r => r.ficha.nome.toLowerCase()));
  const base = modelo.ficha.nome.slice(0, 105);
  let numero = 1;
  for (let i = 0; i < qtd; i++) {
    while (nomes.has((base + " #" + numero).toLowerCase())) numero++;
    const ficha = R.copiarFicha(modelo.ficha, { novosIds: true, restaurar: true });
    ficha.nome = base + " #" + numero; ficha.tipo = "NPC";
    nomes.add(ficha.nome.toLowerCase()); numero++;
    mesa.escudo.personagens.push({ ficha, equipe: val("i-equipe"),
      estado: "Pronto", origem_modelo: modelo.id });
    mesa.escudo.em_cena.push(ficha.id);
  }
  if (mesa.escudo.modo_combate) R.sincronizarOrdem(mesa);
  salvar(); fecharModal(); ir("escudo");
});

/* ── Etapa de pontos iniciais ─────────────────────────────────────────── */
let pontosEscolha = { destino: "elenco", total: 150 };
window.modalPontosIniciais = destino => {
  if (destino === "elenco" && !mesaAberta()) {
    toast("Abra uma mesa primeiro (aba Mesas)."); return;
  }
  pontosEscolha = { destino, total: 150 };
  abrirModal(`<h2>Pontos iniciais</h2>
    <p class="muted">O orçamento nasce fixo: depois, só muda pelo botão
    “Ajustar pontos iniciais”, com registro no histórico da ficha.</p>
    <div class="chips" id="p-presets">${R.PRESETS_PONTOS.map(p =>
      `<button class="${p === 150 ? "ativo" : ""}" onclick="escolherPreset(${p},this)">${p}</button>`).join("")}</div>
    ${campo("p-total", "Total de pontos (ou valor livre)", 150, "number")}
    ${campo("p-limite", "Limite de desvantagens (padrão −50%)", -75, "number")}
    <p>Nível de poder: <b id="p-nivel">${R.nivelPoder(150)}</b></p>
    ${campo("p-nome", "Nome", destino === "modelos" ? "Novo inimigo" : "Novo aventureiro")}
    ${campoSelect("p-tipo", "Tipo", ["Personagem", "NPC"],
      destino === "modelos" ? "NPC" : "Personagem")}
    ${destino === "elenco" ? campoSelect("p-equipe", "Equipe", R.EQUIPES, "Jogador") : ""}
    ${botoesModal("Criar e editar ficha", "confirmarPontosIniciais()")}`);
  const total = document.getElementById("p-total");
  total.oninput = () => {
    const v = parseInt(total.value, 10);
    if (isFinite(v)) {
      document.getElementById("p-limite").value = R.limiteDesvantagensPadrao(v);
      document.getElementById("p-nivel").textContent = R.nivelPoder(v);
    }
  };
};
window.escolherPreset = (p, botao) => {
  document.querySelectorAll("#p-presets button").forEach(b => b.classList.remove("ativo"));
  botao.classList.add("ativo");
  document.getElementById("p-total").value = p;
  document.getElementById("p-limite").value = R.limiteDesvantagensPadrao(p);
  document.getElementById("p-nivel").textContent = R.nivelPoder(p);
};
window.confirmarPontosIniciais = () => tentar(() => {
  const ficha = R.novaFicha(R.inteiro(val("p-total"), "Pontos iniciais"),
    R.inteiro(val("p-limite"), "Limite de desvantagens"),
    val("p-nome").trim() || "Novo aventureiro", val("p-tipo"));
  const destino = pontosEscolha.destino;
  fecharModal();
  abrirEditor(ficha, { tipo: "nova-" + destino,
    equipe: destino === "elenco" ? val("p-equipe") : undefined });
});

/* ── Editor de ficha ──────────────────────────────────────────────────── */
function abrirEditor(ficha, destino) {
  ed = { ficha: R.normalizarFicha(R.clone(ficha)), destino, aba: "ficha",
    historico: [], sujo: false };
  render(); window.scrollTo(0, 0);
}
window.editarFichaElenco = id => {
  const r = mesaAberta().escudo.personagens.find(x => x.ficha.id === id);
  abrirEditor(r.ficha, { tipo: "elenco", id });
};
window.editarModelo = id => {
  const m = estado.modelos.find(x => x.id === id);
  abrirEditor(m.ficha, { tipo: "modelo", id });
};
window.editarSolta = id => {
  const f = estado.fichasSoltas.find(x => x.id === id);
  abrirEditor(f, { tipo: "solta", id });
};
function edMutar(fn) {
  const antes = R.clone(ed.ficha);
  try {
    fn(ed.ficha);
    ed.ficha = R.normalizarFicha(ed.ficha);
    ed.historico.push(antes);
    if (ed.historico.length > 60) ed.historico.shift();
    ed.sujo = true;
    const rolagem = window.scrollY;
    render(); window.scrollTo(0, rolagem);
  } catch (e) { ed.ficha = antes; toast(e.message); }
}
window.edDesfazer = () => {
  if (!ed.historico.length) return;
  ed.ficha = ed.historico.pop();
  render();
};
window.cancelarEditor = () => {
  if (ed && ed.sujo && !confirm("Descartar as alterações desta ficha?")) return;
  ed = null; render(); window.scrollTo(0, 0);
};
window.aplicarEditor = () => tentar(() => {
  const ficha = R.normalizarFicha(ed.ficha);
  const destino = ed.destino;
  if (destino.tipo === "elenco") {
    const r = mesaAberta().escudo.personagens.find(x => x.ficha.id === destino.id);
    r.ficha = ficha;
  } else if (destino.tipo === "modelo") {
    estado.modelos.find(x => x.id === destino.id).ficha = ficha;
  } else if (destino.tipo === "solta") {
    const i = estado.fichasSoltas.findIndex(x => x.id === destino.id);
    estado.fichasSoltas[i] = ficha;
  } else if (destino.tipo === "nova-elenco") {
    mesaAberta().escudo.personagens.push({ ficha, equipe: destino.equipe || "Jogador",
      estado: "Pronto", origem_modelo: null });
  } else if (destino.tipo === "nova-modelos") {
    estado.modelos.push({ ficha, descricao: "", id: R.uuid() });
  } else if (destino.tipo === "nova-soltas") {
    estado.fichasSoltas.push(ficha);
  }
  salvar();
  const nome = ficha.nome;
  ed = null; tela = { nome: "fichas" };
  abaFichas = destino.tipo.includes("modelo") ? "modelos"
    : destino.tipo.includes("solta") ? "soltas" : "elenco";
  render(); window.scrollTo(0, 0);
  toast("Ficha salva: " + nome);
});
function barraPontosHTML(f) {
  const d = R.derivados(f);
  const pct = f.pontos_iniciais > 0
    ? Math.min(100, Math.max(0, d.pontosGastos / f.pontos_iniciais * 100)) : 100;
  return `<div class="barra-pontos ${d.avisos.length ? "estouro" : ""}">
    <b>${d.pontosGastos}/${f.pontos_iniciais} pts</b> · restam <b>${d.pontosRestantes}</b> ·
    desvantagens ${d.desvantagensTotal}/${f.limite_desvantagens} · ${esc(d.nivelPoder)}
    <div class="trilho"><div class="preenchimento" style="width:${pct}%"></div></div>
    <span class="muted">Atributos ${d.custos["Atributos"]} · Secundárias ${d.custos["Secundárias"]} ·
    Perícias ${d.custos["Perícias"]} · Vantagens ${d.custos["Vantagens"]} ·
    Desvantagens ${d.custos["Desvantagens"]}</span>
    ${d.avisos.map(a => `<div>⚠ ${esc(a)}</div>`).join("")}
  </div>`;
}
function viewEditor() {
  const f = ed.ficha, d = R.derivados(f);
  const abas = [["ficha", "Ficha & Atributos"], ["pericias", "Perícias & Traços"],
    ["inventario", "Inventário & Carga"], ["armas", "Armas & Armaduras"]];
  let h = `<button class="voltar" onclick="cancelarEditor()">← Voltar</button>
    <div class="flex">${retratoHTML(f)}<div class="cresce">
    <h3 style="font-size:20px">${esc(f.nome)}</h3>
    <span class="tag">${esc(f.tipo)}</span><span class="tag">${f.pontos_iniciais} pts iniciais</span>
    ${ed.sujo ? `<span class="tag ouro">alterações não aplicadas</span>` : ""}</div></div>
    ${barraPontosHTML(f)}
    <div class="grade">
      ${stat("PV", f.pv_atual + "/" + d.pv)}${stat("PF", f.pf_atual + "/" + d.pf)}
      ${stat("Vontade", d.vontade)}${stat("Percepção", d.percepcao)}
      ${stat("Velocidade", fmt(d.velocidade))}${stat("Desloc.", d.deslocamentoEfetivo)}
      ${stat("Esquiva", d.esquivaEfetiva)}${stat("GdP/GeB", d.gdp + "/" + d.geb)}
      ${stat("RD média", fmt(d.rdMedia))}${stat("Carga", fmt(d.peso) + " kg")}
    </div>
    <div class="abas">${abas.map(([n, r]) =>
      `<button class="${ed.aba === n ? "ativo" : ""}" onclick="ed.aba='${n}';render()">${r}</button>`).join("")}</div>`;
  if (ed.aba === "ficha") h += editorAbaFicha(f, d);
  else if (ed.aba === "pericias") h += editorAbaPericias(f, d);
  else if (ed.aba === "inventario") h += editorAbaInventario(f, d);
  else h += editorAbaArmas(f, d);
  h += `<div class="rodape-editor">
    <button onclick="edDesfazer()" ${ed.historico.length ? "" : "disabled"}>↩ Desfazer</button>
    <button onclick="cancelarEditor()">Cancelar</button>
    <button class="primario" onclick="aplicarEditor()">Aplicar</button></div>`;
  return h;
}
function stepperHTML(rotulo, valor, fnMenos, fnMais, extra) {
  return `<div class="atributo"><div class="rot">${esc(rotulo)}</div>
    <div class="stepper"><button onclick="${fnMenos}" aria-label="diminuir">−</button>
    <b>${esc(valor)}</b><button onclick="${fnMais}" aria-label="aumentar">＋</button></div>
    ${extra ? `<div class="custo">${esc(extra)}</div>` : ""}</div>`;
}
window.edAtributo = (campo, delta) => edMutar(f => {
  const novo = R.alterarCampo(f, campo, f[campo] + delta);
  Object.assign(f, novo);
});
window.edSecundaria = (campo, delta) => edMutar(f => {
  const novo = R.alterarCampo(f, campo, Math.round((f[campo] + delta) * 100) / 100);
  Object.assign(f, novo);
});
window.edCampoTexto = (campo, valor) => edMutar(f => { f[campo] = valor; });
window.edCampoNumero = (campo, valor) => edMutar(f => { f[campo] = R.inteiro(valor, campo); });
function editorAbaFicha(f, d) {
  const custoAtr = a => sinal((f[a] - 10) * R.ATRIBUTOS[a]) + " pts";
  let h = `<div class="cartao"><h3>Identidade</h3>
    <div class="flex">${retratoGrandeHTML(f)}<div class="cresce">
    <p class="muted">${f.retrato_base64
      ? "Retrato da ficha (recortado quadrado, 256 px, embutido no JSON)."
      : "Sem retrato: a ficha usa o avatar de iniciais. Escolha uma foto da galeria."}</p>
    <div class="acoes">
    <button class="ouro" onclick="document.getElementById('arquivo-retrato').click()">${f.retrato_base64 ? "Trocar retrato…" : "Escolher retrato…"}</button>
    ${f.retrato_base64 ? `<button class="perigo" onclick="edMutar(f=>{f.retrato_base64='';f.retrato_mime=''})">Remover retrato</button>` : ""}</div>
    </div></div>
    ${campo("e-nome", "Nome", f.nome)}
    <div class="acoes"><button onclick="edCampoTexto('nome',val('e-nome'))">Renomear</button></div>
    ${campoSelect("e-tipo", "Tipo", ["Personagem", "NPC"], f.tipo)}
    <div class="acoes"><button onclick="edCampoTexto('tipo',val('e-tipo'))">Aplicar tipo</button>
    <button onclick="modalAjustarPontos()">Ajustar pontos iniciais…</button></div>
    ${f.historico_pontos.length ? `<p class="muted">Histórico de pontos:<br>${
      f.historico_pontos.map(x => `${esc(String(x.quando || "").replace("T", " "))}: ${x.de} → ${x.para} pts` +
        (x.motivo ? " · " + esc(x.motivo) : "")).join("<br>")}</p>` : ""}
    </div>
    <h2>Atributos</h2><div class="grade" style="grid-template-columns:1fr 1fr">
    ${["ST", "DX", "IQ", "HT"].map(a => stepperHTML(a, f[a],
      `edAtributo('${a}',-1)`, `edAtributo('${a}',1)`, custoAtr(a))).join("")}
    </div>
    <h2>Secundárias (ajustes)</h2><div class="grade" style="grid-template-columns:1fr 1fr">
    ${stepperHTML("PV (ST " + sinal(f.pv_mod) + ")", d.pv, "edSecundaria('pv_mod',-1)", "edSecundaria('pv_mod',1)", sinal(f.pv_mod * 2) + " pts")}
    ${stepperHTML("PF (HT " + sinal(f.pf_mod) + ")", d.pf, "edSecundaria('pf_mod',-1)", "edSecundaria('pf_mod',1)", sinal(f.pf_mod * 3) + " pts")}
    ${stepperHTML("Vontade (" + sinal(f.vontade_mod) + ")", d.vontade, "edSecundaria('vontade_mod',-1)", "edSecundaria('vontade_mod',1)", sinal(f.vontade_mod * 5) + " pts")}
    ${stepperHTML("Percepção (" + sinal(f.percepcao_mod) + ")", d.percepcao, "edSecundaria('percepcao_mod',-1)", "edSecundaria('percepcao_mod',1)", sinal(f.percepcao_mod * 5) + " pts")}
    ${stepperHTML("Velocidade (" + sinal(f.velocidade_mod) + ")", fmt(d.velocidade), "edSecundaria('velocidade_mod',-0.25)", "edSecundaria('velocidade_mod',0.25)", sinal(Math.round(f.velocidade_mod * 20)) + " pts")}
    ${stepperHTML("Desloc. (" + sinal(f.deslocamento_mod) + ")", d.deslocamentoBasico, "edSecundaria('deslocamento_mod',-1)", "edSecundaria('deslocamento_mod',1)", sinal(f.deslocamento_mod * 5) + " pts")}
    </div>
    <div class="cartao"><h3>Vitais e proteção</h3>
    <div class="duas"><div>${campo("e-pv-atual", "PV atual (máx. " + d.pv + ")", f.pv_atual, "number")}</div>
    <div>${campo("e-pf-atual", "PF atual (máx. " + d.pf + ")", f.pf_atual, "number")}</div></div>
    <div class="acoes"><button onclick="edCampoNumero('pv_atual',val('e-pv-atual'))">Aplicar PV</button>
    <button onclick="edCampoNumero('pf_atual',val('e-pf-atual'))">Aplicar PF</button>
    <button onclick="edMutar(f=>{const dd=R.derivados(f);f.pv_atual=dd.pv;f.pf_atual=dd.pf})">Restaurar PV e PF</button></div>
    ${campo("e-rd-geral", "RD geral inata (corpo todo)", f.rd_geral, "number", 'min="0"')}
    <div class="acoes"><button onclick="edCampoNumero('rd_geral',val('e-rd-geral'))">Aplicar RD geral</button></div>
    <p class="muted">RD média ponderada: <b>${fmt(d.rdMedia)}</b> · Esquiva efetiva
    <b>${d.esquivaEfetiva}</b> (base ${d.esquivaBase} − carga) · Carga ${esc(d.nomeCarga)}
    (${fmt(d.peso)} kg de ${fmt(d.baseCarga)} kg de base)</p></div>
    <div class="cartao"><h3>Defesas (ajustes)</h3>
    ${campoSelect("e-bloqueio", "Perícia de Bloqueio",
      [["", "— nenhuma —"], ...f.pericias.map(p => [p.id, p.nome + " (NH " + R.nhPericia(f, p) + ")"])],
      f.pericia_bloqueio_id || "")}
    <div class="duas"><div>${campo("e-bloqueio-mod", "Mod. de Bloqueio", f.bloqueio_mod, "number")}</div>
    <div>${campo("e-esquiva-mod", "Mod. de Esquiva", f.esquiva_mod, "number")}</div></div>
    ${campo("e-bonus-defesa", "Bônus de defesa (BD)", f.bonus_defesa, "number")}
    <div class="acoes"><button onclick="edAplicarDefesas()">Aplicar defesas</button></div>
    <p class="muted">${Object.entries(R.defesasDisponiveis(f))
      .map(([n, v]) => esc(n) + " <b>" + v + "</b>").join(" · ") || "Sem defesas."}</p></div>`;
  return h;
}
window.edAplicarDefesas = () => edMutar(f => {
  f.pericia_bloqueio_id = val("e-bloqueio") || null;
  f.bloqueio_mod = R.inteiro(val("e-bloqueio-mod") || 0, "Mod. de Bloqueio");
  f.esquiva_mod = R.inteiro(val("e-esquiva-mod") || 0, "Mod. de Esquiva");
  f.bonus_defesa = R.inteiro(val("e-bonus-defesa") || 0, "Bônus de defesa");
});
window.modalAjustarPontos = () => {
  const f = ed.ficha;
  abrirModal(`<h2>Ajustar pontos iniciais</h2>
    <p class="muted">Mudança explícita e registrada no histórico da ficha
    (de ${f.pontos_iniciais} pts, limite ${f.limite_desvantagens}).</p>
    ${campo("a-total", "Novo total de pontos", f.pontos_iniciais, "number")}
    ${campo("a-limite", "Novo limite de desvantagens", f.limite_desvantagens, "number")}
    ${campo("a-motivo", "Motivo (opcional)", "")}
    ${botoesModal("Confirmar ajuste", "confirmarAjustePontos()")}`);
};
window.confirmarAjustePontos = () => {
  edMutar(f => R.ajustarPontosIniciais(f, val("a-total"), val("a-limite"), val("a-motivo")));
  fecharModal();
};
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("arquivo-retrato").addEventListener("change", ev => {
    const arq = ev.target.files[0];
    ev.target.value = "";
    if (!arq || !ed) return;
    const aplicar = (fonte, largura, altura) => {
      const lado = Math.min(largura, altura);
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 256;
      canvas.getContext("2d").drawImage(fonte,
        (largura - lado) / 2, (altura - lado) / 2, lado, lado, 0, 0, 256, 256);
      const base64 = canvas.toDataURL("image/jpeg", 0.82).split(",")[1];
      edMutar(f => { f.retrato_base64 = base64; f.retrato_mime = "image/jpeg"; });
      toast("Retrato atualizado (não esqueça de Aplicar a ficha).");
    };
    const viaImg = () => {
      const img = new Image();
      img.onload = () => { aplicar(img, img.width, img.height); URL.revokeObjectURL(img.src); };
      img.onerror = () => toast("Não consegui ler essa imagem; use PNG, JPG ou WebP.");
      img.src = URL.createObjectURL(arq);
    };
    // createImageBitmap com from-image respeita a orientação EXIF da foto.
    if (window.createImageBitmap) {
      createImageBitmap(arq, { imageOrientation: "from-image" })
        .then(bmp => { aplicar(bmp, bmp.width, bmp.height); bmp.close(); })
        .catch(viaImg);
    } else viaImg();
  });
});

function linhaEditavel(titulo, detalhe, direita, fnEditar, fnExcluir) {
  return `<div class="linha"><div class="cresce"><b>${esc(titulo)}</b>
    ${detalhe ? `<br><span class="muted">${detalhe}</span>` : ""}</div>
    <b>${esc(direita)}</b>
    <button onclick="${fnEditar}">Editar</button>
    <button class="perigo" onclick="${fnExcluir}">✕</button></div>`;
}
function editorAbaPericias(f, d) {
  let h = `<h2>Perícias</h2><div class="acoes">
    <button class="primario" onclick="modalPericia()">＋ Perícia</button>
    <button onclick="modalCatalogo('pericias')">Do catálogo…</button>
    <button onclick="modalCatalogo('pacotes')">Pacote pronto…</button></div>`;
  h += f.pericias.length ? `<div class="cartao">` + f.pericias.map(p =>
    linhaEditavel(p.nome,
      esc(p.atributo) + "/" + esc(p.dificuldade) + " · " + p.pontos + " pts" +
        (p.descricao ? " · " + esc(p.descricao) : ""),
      "NH " + R.nhPericia(f, p),
      `modalPericia('${p.id}')`, `edRemover('pericias','${p.id}')`)).join("") + `</div>`
    : `<div class="vazio">Nenhuma perícia.</div>`;
  h += `<h2>Vantagens e desvantagens</h2><div class="acoes">
    <button class="primario" onclick="modalTraco()">＋ Traço</button>
    <button onclick="modalCatalogo('vantagens')">Vantagem do catálogo…</button>
    <button onclick="modalCatalogo('desvantagens')">Desvantagem do catálogo…</button></div>`;
  h += f.tracos.length ? `<div class="cartao">` + f.tracos.map(t =>
    linhaEditavel(t.nome,
      esc(t.tipo) + (t.descricao ? " · " + esc(t.descricao) : ""),
      sinal(t.pontos) + " pts",
      `modalTraco('${t.id}')`, `edRemover('tracos','${t.id}')`)).join("") + `</div>`
    : `<div class="vazio">Nenhum traço.</div>`;
  return h;
}
window.edRemover = (colecao, id) => edMutar(f => {
  const item = f[colecao].find(x => x.id === id);
  f[colecao] = f[colecao].filter(x => x.id !== id);
  if (colecao === "pericias") {
    if (f.pericia_bloqueio_id === id) f.pericia_bloqueio_id = null;
    for (const arma of f.armas) for (const perfil of arma.perfis)
      if (perfil.pericia_id === id) { perfil.pericia_id = null; perfil.nh_manual = 10; }
  }
  toast("Removido: " + (item ? item.nome : "") + " (Desfazer no rodapé)");
});
window.modalPericia = id => {
  const p = id ? ed.ficha.pericias.find(x => x.id === id) : null;
  abrirModal(`<h2>${p ? "Editar" : "Nova"} perícia</h2>
    ${campo("pe-nome", "Nome", p ? p.nome : "")}
    <div class="duas"><div>${campoSelect("pe-atributo", "Atributo base",
      R.BASES_PERICIA, p ? p.atributo : "DX")}</div>
    <div>${campoSelect("pe-dificuldade", "Dificuldade",
      Object.keys(R.DIFICULDADES), p ? p.dificuldade : "Média")}</div></div>
    ${campoSelect("pe-pontos", "Pontos investidos",
      [1, 2, 4, 8, 12, 16, 20, 24, 28, 32, 40].map(v => [v, v + " pts"]),
      p ? p.pontos : 2)}
    <p class="muted" id="pe-nh"></p>
    ${campoArea("pe-descricao", "Descrição (opcional)", p ? p.descricao : "")}
    ${botoesModal("Salvar perícia", `salvarPericia('${id || ""}')`)}`);
  const atualizar = () => {
    const parcial = { atributo: val("pe-atributo"), dificuldade: val("pe-dificuldade"),
      pontos: +val("pe-pontos") };
    document.getElementById("pe-nh").textContent =
      "NH resultante: " + R.nhPericia(ed.ficha, parcial) +
      " (" + parcial.atributo + " " + R.atributoValor(ed.ficha, parcial.atributo) +
      " " + sinal(R.relativoPericia(parcial)) + ")";
  };
  ["pe-atributo", "pe-dificuldade", "pe-pontos"].forEach(i =>
    document.getElementById(i).onchange = atualizar);
  atualizar();
};
window.salvarPericia = id => {
  edMutar(f => {
    const dados = { nome: val("pe-nome"), atributo: val("pe-atributo"),
      dificuldade: val("pe-dificuldade"), pontos: +val("pe-pontos"),
      descricao: val("pe-descricao") };
    if (id) {
      const i = f.pericias.findIndex(x => x.id === id);
      f.pericias[i] = R.normalizarPericia({ ...dados, id });
    } else {
      if (f.pericias.some(p => p.nome.toLowerCase() === dados.nome.trim().toLowerCase()))
        throw new Error("Esta perícia já existe. Use outro nome para uma especialização.");
      f.pericias.push(R.normalizarPericia(dados));
    }
  });
  fecharModal();
};
window.modalTraco = id => {
  const t = id ? ed.ficha.tracos.find(x => x.id === id) : null;
  abrirModal(`<h2>${t ? "Editar" : "Novo"} traço</h2>
    ${campo("tr-nome", "Nome", t ? t.nome : "")}
    <div class="duas"><div>${campoSelect("tr-tipo", "Tipo", R.TIPOS_TRACO,
      t ? t.tipo : "Vantagem")}</div>
    <div>${campo("tr-pontos", "Pontos (+ vantagem / − desvantagem)",
      t ? t.pontos : 5, "number")}</div></div>
    ${campoArea("tr-descricao", "Descrição (opcional)", t ? t.descricao : "")}
    ${botoesModal("Salvar traço", `salvarTraco('${id || ""}')`)}`);
};
window.salvarTraco = id => {
  edMutar(f => {
    const dados = { nome: val("tr-nome"), tipo: val("tr-tipo"),
      pontos: R.inteiro(val("tr-pontos"), "Custo do traço"),
      descricao: val("tr-descricao") };
    if (id) {
      const i = f.tracos.findIndex(x => x.id === id);
      f.tracos[i] = R.normalizarTraco({ ...dados, id });
    } else f.tracos.push(R.normalizarTraco(dados));
  });
  fecharModal();
};
function editorAbaInventario(f, d) {
  let h = `<h2>Inventário e carga</h2>
    <div class="cartao"><b>${fmt(d.peso)} kg</b> carregados · base de carga
    ${fmt(d.baseCarga)} kg · <b>${esc(d.nomeCarga)}</b> ·
    deslocamento efetivo ${d.deslocamentoEfetivo} · esquiva ${d.esquivaEfetiva}<br>
    <span class="muted">Valor total do equipamento: $${fmt(d.custoInventario)}</span></div>
    <div class="acoes"><button class="primario" onclick="modalItem()">＋ Item</button>
    <button onclick="modalCatalogo('itens')">Do catálogo…</button></div>`;
  h += f.inventario.length ? `<div class="cartao">` + f.inventario.map(i =>
    linhaEditavel(i.nome + (i.quantidade > 1 ? " ×" + i.quantidade : ""),
      fmt(i.peso) + " kg · $" + fmt(i.custo) + (i.carregado ? "" : " · não carregado"),
      fmt(i.peso * i.quantidade) + " kg",
      `modalItem('${i.id}')`, `edRemover('inventario','${i.id}')`)).join("") + `</div>`
    : `<div class="vazio">Inventário vazio.</div>`;
  return h;
}
window.modalItem = id => {
  const i = id ? ed.ficha.inventario.find(x => x.id === id) : null;
  abrirModal(`<h2>${i ? "Editar" : "Novo"} item</h2>
    ${campo("it-nome", "Nome", i ? i.nome : "")}
    <div class="duas"><div>${campo("it-peso", "Peso (kg)", i ? i.peso : 0, "number", 'step="0.1" min="0"')}</div>
    <div>${campo("it-custo", "Custo ($)", i ? i.custo : 0, "number", 'step="1" min="0"')}</div></div>
    ${campo("it-qtd", "Quantidade", i ? i.quantidade : 1, "number", 'min="1"')}
    <label class="check"><input type="checkbox" id="it-carregado"
      ${!i || i.carregado ? "checked" : ""}> Carregado (conta na carga)</label>
    ${botoesModal("Salvar item", `salvarItem('${id || ""}')`)}`);
};
window.salvarItem = id => {
  edMutar(f => {
    const dados = { nome: val("it-nome"), peso: valNum("it-peso"),
      custo: valNum("it-custo"), quantidade: R.inteiro(val("it-qtd"), "Quantidade", 1),
      carregado: marcado("it-carregado") };
    if (id) {
      const i = f.inventario.findIndex(x => x.id === id);
      f.inventario[i] = R.normalizarItem({ ...dados, id });
    } else f.inventario.push(R.normalizarItem(dados));
  });
  fecharModal();
};
function editorAbaArmas(f, d) {
  let h = `<h2>Armas</h2><div class="acoes">
    <button class="primario" onclick="modalArma()">＋ Arma</button>
    <button onclick="modalCatalogo('armas')">Arma do catálogo…</button></div>`;
  h += f.armas.length ? f.armas.map(a => `<div class="cartao">
    <div class="flex"><div class="cresce"><h3>${esc(a.nome)}</h3>
    <span class="muted">${esc(a.categoria)} · ${fmt(a.peso)} kg · $${fmt(a.custo)}` +
    (a.alcance ? ` · alcance ${esc(a.alcance)}` : "") + ` · ${a.maos} mão(s)` +
    (a.categoria === "Arma de fogo" ? ` · Acc ${a.acc} CdT ${a.cdt} Rcl ${a.rcl}` : "") +
    (a.equipada ? "" : " · não equipada") + `</span></div>
    <button onclick="modalArma('${a.id}')">Editar</button>
    <button class="perigo" onclick="edRemover('armas','${a.id}')">✕</button></div>` +
    a.perfis.map(p => `<div class="linha"><span>${esc(p.nome)}
      <span class="muted">${esc(p.dano)} → ${esc(R.expressaoDano(p, f.ST))} ${esc(p.tipo_dano)}</span></span>
      <b>NH ${R.nhPerfil(f, p)}</b></div>`).join("") + `</div>`).join("")
    : `<div class="vazio">Nenhuma arma registrada.</div>`;
  h += `<h2>Ataques básicos</h2><div class="cartao">` +
    R.ataquesBasicos(f).map(a => {
      const p = a.perfis[0];
      return `<div class="linha"><span>${esc(a.nome)}
        <span class="muted">${esc(p.nome)}</span></span>
        <b>NH ${R.nhPerfil(f, p)} · ${esc(R.expressaoDano(p, f.ST))} ${esc(p.tipo_dano)}</b></div>`;
    }).join("") + `</div>
    <h2>Armaduras</h2><div class="acoes">
    <button class="primario" onclick="modalArmadura()">＋ Armadura</button>
    <button onclick="modalCatalogo('armaduras')">Armadura do catálogo…</button></div>`;
  h += f.armaduras.length ? f.armaduras.map(a => `<div class="cartao">
    <div class="flex"><div class="cresce"><h3>${esc(a.nome)}</h3>
    <span class="muted">${esc(a.cobertura)} · ${fmt(a.peso)} kg · $${fmt(a.custo)} ·
    camada ${a.camada}${a.equipada ? "" : " · não vestida"}</span><br>
    <b>${a.rd_geral !== null ? "RD geral " + a.rd_geral + (a.rd_geral_flexivel ? "*" : "") + " (corpo todo, sem peça)"
      : a.protecoes.map(p => esc(p.local) + " " + R.notacaoProtecao(p)).join(", ")}</b></div>
    <button onclick="modalArmadura('${a.id}')">Editar</button>
    <button class="perigo" onclick="edRemover('armaduras','${a.id}')">✕</button></div></div>`).join("")
    : `<div class="vazio">Nenhuma armadura.</div>`;
  h += `<p class="muted">RD média ponderada: <b>${fmt(d.rdMedia)}</b> ·
    RD geral inata da ficha: ${f.rd_geral} (aba Ficha & Atributos).</p>`;
  return h;
}
function perfilRowHTML(p, f) {
  p = p || { nome: "Ataque", dano: "GeB+1", tipo_dano: "cut",
    pericia_id: null, nh_manual: 10, aparar_mod: 0, id: "" };
  return `<div class="cartao perfil-row" data-id="${esc(p.id || "")}">
    ${campo("", "Nome do perfil", p.nome).replace('id=""', 'class="pf-nome"')}
    <div class="duas"><div><label>Dano editável (GdP/GeB± ou 2d+2)</label>
      <input class="pf-dano" value="${esc(p.dano)}"></div>
    <div><label>Tipo de dano</label><select class="pf-tipo">${
      Object.entries(R.NOMES_DANO).map(([v, r]) =>
        `<option value="${v}" ${v === p.tipo_dano ? "selected" : ""}>${esc(r)}</option>`).join("")
    }</select></div></div>
    <label>NH: perícia vinculada ou manual</label>
    <select class="pf-pericia"><option value="">— NH manual —</option>${
      (f ? f.pericias : []).map(per =>
        `<option value="${per.id}" ${per.id === p.pericia_id ? "selected" : ""}>${esc(per.nome)} (NH ${R.nhPericia(f, per)})</option>`).join("")
    }</select>
    <div class="duas"><div><label>NH manual</label>
      <input class="pf-nh" type="number" value="${p.nh_manual ?? 10}"></div>
    <div><label>Mod. de Aparar (vazio = não apara)</label>
      <input class="pf-aparar" type="number" value="${p.aparar_mod ?? ""}"></div></div>
    <div class="acoes"><button class="perigo" onclick="this.closest('.perfil-row').remove()">Remover perfil</button></div>
  </div>`;
}
window.modalArma = id => modalArmaGenerico(id, null);
function modalArmaGenerico(id, destinoBib) {
  const fonte = destinoBib
    ? estado.bibliotecas.find(b => b.id === destinoBib).armas.find(x => x.id === id)
    : (id ? ed.ficha.armas.find(x => x.id === id) : null);
  const a = fonte || { nome: "", categoria: "Corpo a corpo", peso: 0, custo: 0,
    alcance: "", maos: 1, acc: 0, cdt: 1, rcl: 1, carregada: true, equipada: true,
    perfis: [null], descricao: "" };
  abrirModal(`<h2>${fonte ? "Editar" : "Nova"} arma</h2>
    ${campo("ar-nome", "Nome", a.nome)}
    ${campoSelect("ar-categoria", "Categoria", R.CATEGORIAS_ARMA, a.categoria)}
    <div class="duas"><div>${campo("ar-peso", "Peso (kg)", a.peso, "number", 'step="0.1" min="0"')}</div>
    <div>${campo("ar-custo", "Custo ($)", a.custo, "number", 'min="0"')}</div></div>
    <div class="duas"><div>${campo("ar-alcance", "Alcance (ex.: C,1 · 25/50)", a.alcance)}</div>
    <div>${campoSelect("ar-maos", "Mãos", [[1, "1 mão"], [2, "2 mãos"]], a.maos)}</div></div>
    <div class="duas"><div>${campo("ar-acc", "Acc (arma de fogo)", a.acc, "number", 'min="0"')}</div>
    <div>${campo("ar-cdt", "CdT", a.cdt, "number", 'min="1"')}</div></div>
    ${campo("ar-rcl", "Rcl", a.rcl, "number", 'min="1"')}
    <label class="check"><input type="checkbox" id="ar-carregada" ${a.carregada ? "checked" : ""}> Carregada</label>
    <label class="check"><input type="checkbox" id="ar-equipada" ${a.equipada ? "checked" : ""}> Equipada</label>
    ${destinoBib ? campoArea("ar-descricao", "Descrição", a.descricao || "") : ""}
    <h2>Perfis de ataque</h2><div id="ar-perfis">${
      a.perfis.map(p => perfilRowHTML(p, ed ? ed.ficha : null)).join("")}</div>
    <div class="acoes"><button onclick="adicionarPerfilRow()">＋ Perfil</button></div>
    <p class="muted">Dano editável: GdP/GeB± acompanha a ST; dados fixos
    (2d+2, 1d-1, 6dx2) valem como escritos. Arma de fogo exige dados fixos.</p>
    ${botoesModal("Salvar arma", `salvarArma('${id || ""}','${destinoBib || ""}')`)}`);
}
window.adicionarPerfilRow = () => {
  document.getElementById("ar-perfis").insertAdjacentHTML("beforeend",
    perfilRowHTML(null, ed ? ed.ficha : null));
};
function lerArmaDoFormulario() {
  const perfis = [...document.querySelectorAll(".perfil-row")].map(row => {
    const aparar = row.querySelector(".pf-aparar").value;
    const periciaId = row.querySelector(".pf-pericia").value;
    return { nome: row.querySelector(".pf-nome").value,
      dano: row.querySelector(".pf-dano").value,
      tipo_dano: row.querySelector(".pf-tipo").value,
      pericia_id: periciaId || null,
      nh_manual: periciaId ? null : R.inteiro(row.querySelector(".pf-nh").value || 10, "NH informado", 1),
      aparar_mod: aparar === "" ? null : R.inteiro(aparar, "Modificador de Aparar"),
      id: row.dataset.id || undefined };
  });
  if (!perfis.length) throw new Error("A arma precisa de pelo menos um perfil de ataque.");
  return { nome: val("ar-nome"), categoria: val("ar-categoria"),
    peso: valNum("ar-peso"), custo: valNum("ar-custo"), alcance: val("ar-alcance"),
    maos: +val("ar-maos"), acc: R.inteiro(val("ar-acc") || 0, "Acc", 0),
    cdt: R.inteiro(val("ar-cdt") || 1, "CdT", 1), rcl: R.inteiro(val("ar-rcl") || 1, "Rcl", 1),
    carregada: marcado("ar-carregada"), equipada: marcado("ar-equipada"), perfis };
}
window.salvarArma = (id, destinoBib) => {
  if (destinoBib) {
    tentar(() => {
      const dados = { ...lerArmaDoFormulario(), descricao: val("ar-descricao") };
      salvarEntradaBib(destinoBib, "armas", id, dados);
      fecharModal(); render();
    });
    return;
  }
  edMutar(f => {
    const dados = lerArmaDoFormulario();
    if (id) {
      const i = f.armas.findIndex(x => x.id === id);
      f.armas[i] = R.normalizarArma({ ...dados, id });
    } else f.armas.push(R.normalizarArma(dados));
  });
  fecharModal();
};
function protecaoRowHTML(p) {
  p = p || { local: "Tronco", rd: 2, rd_secundaria: null,
    tipos_secundarios: ["cr"], flexivel: false };
  return `<div class="cartao protecao-row">
    <div class="duas"><div><label>Localização</label><select class="pr-local">${
      Object.keys(R.LOCAIS).map(l =>
        `<option ${l === p.local ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></div>
    <div><label>RD (ex.: 4, 4/2, 4/2*)</label>
      <input class="pr-rd" value="${esc(R.notacaoProtecao(p))}"></div></div>
    <label>Tipos que usam a 2ª RD (separados por vírgula)</label>
    <input class="pr-tipos" value="${esc((p.tipos_secundarios || ["cr"]).join(","))}">
    <div class="acoes"><button class="perigo"
      onclick="this.closest('.protecao-row').remove()">Remover localização</button></div>
  </div>`;
}
window.modalArmadura = id => modalArmaduraGenerico(id, null);
function modalArmaduraGenerico(id, destinoBib) {
  const fonte = destinoBib
    ? estado.bibliotecas.find(b => b.id === destinoBib).armaduras.find(x => x.id === id)
    : (id ? ed.ficha.armaduras.find(x => x.id === id) : null);
  const a = fonte || { nome: "", peso: 0, custo: 0, camada: 0,
    cobertura: "Por localização", rd_geral: null, rd_geral_flexivel: false,
    carregada: true, equipada: true, protecoes: [null], descricao: "" };
  const rdGeral = a.rd_geral !== null && a.rd_geral !== undefined;
  abrirModal(`<h2>${fonte ? "Editar" : "Nova"} armadura</h2>
    ${campo("am-nome", "Nome", a.nome)}
    ${campoSelect("am-cobertura", "Cobertura", Object.keys(R.COBERTURAS), a.cobertura)}
    <div id="am-rd-geral" style="display:${rdGeral || a.cobertura === "RD geral (corpo todo)" ? "block" : "none"}">
      ${campo("am-rd", "RD geral (corpo todo, sem peça)", a.rd_geral ?? 2, "number", 'min="0"')}
      <label class="check"><input type="checkbox" id="am-rd-flex"
        ${a.rd_geral_flexivel ? "checked" : ""}> Flexível (trauma contundente)</label>
    </div>
    <div id="am-protecoes" style="display:${rdGeral ? "none" : "block"}">
      <h2>Proteções por localização</h2>
      <div id="am-lista">${(a.protecoes.length ? a.protecoes : [null])
        .map(protecaoRowHTML).join("")}</div>
      <div class="acoes"><button onclick="adicionarProtecaoRow()">＋ Localização</button></div>
    </div>
    <div class="duas"><div>${campo("am-peso", "Peso (kg)", a.peso, "number", 'step="0.1" min="0"')}</div>
    <div>${campo("am-custo", "Custo ($)", a.custo, "number", 'min="0"')}</div></div>
    ${campo("am-camada", "Camada (maior = mais externa)", a.camada, "number", 'min="0"')}
    <label class="check"><input type="checkbox" id="am-carregada" ${a.carregada ? "checked" : ""}> Carregada</label>
    <label class="check"><input type="checkbox" id="am-equipada" ${a.equipada ? "checked" : ""}> Vestida</label>
    ${destinoBib ? campoArea("am-descricao", "Descrição", a.descricao || "") : ""}
    ${botoesModal("Salvar armadura", `salvarArmadura('${id || ""}','${destinoBib || ""}')`)}`);
  document.getElementById("am-cobertura").onchange = ev => {
    const geral = ev.target.value === "RD geral (corpo todo)";
    document.getElementById("am-rd-geral").style.display = geral ? "block" : "none";
    document.getElementById("am-protecoes").style.display = geral ? "none" : "block";
  };
}
window.adicionarProtecaoRow = () =>
  document.getElementById("am-lista").insertAdjacentHTML("beforeend", protecaoRowHTML(null));
function lerArmaduraDoFormulario() {
  const cobertura = val("am-cobertura");
  const base = { nome: val("am-nome"), cobertura,
    peso: valNum("am-peso"), custo: valNum("am-custo"),
    camada: R.inteiro(val("am-camada") || 0, "Camada", 0),
    carregada: marcado("am-carregada"), equipada: marcado("am-equipada") };
  if (cobertura === "RD geral (corpo todo)") {
    return { ...base, rd_geral: R.inteiro(val("am-rd"), "RD geral", 0),
      rd_geral_flexivel: marcado("am-rd-flex"), protecoes: [] };
  }
  const protecoes = [...document.querySelectorAll(".protecao-row")].map(row => {
    const tipos = row.querySelector(".pr-tipos").value.split(",")
      .map(t => t.trim()).filter(Boolean);
    return R.lerProtecao(row.querySelector(".pr-local").value,
      row.querySelector(".pr-rd").value, tipos.length ? tipos : ["cr"]);
  });
  return { ...base, rd_geral: null, rd_geral_flexivel: false, protecoes };
}
window.salvarArmadura = (id, destinoBib) => {
  if (destinoBib) {
    tentar(() => {
      const dados = { ...lerArmaduraDoFormulario(), descricao: val("am-descricao") };
      salvarEntradaBib(destinoBib, "armaduras", id, dados);
      fecharModal(); render();
    });
    return;
  }
  edMutar(f => {
    const dados = lerArmaduraDoFormulario();
    if (id) {
      const i = f.armaduras.findIndex(x => x.id === id);
      f.armaduras[i] = R.normalizarArmadura({ ...dados, id });
    } else f.armaduras.push(R.normalizarArmadura(dados));
  });
  fecharModal();
};

/* ── Catálogo das bibliotecas ativas ──────────────────────────────────── */
let catalogoCategoria = "pericias";
window.modalCatalogo = categoria => {
  catalogoCategoria = categoria;
  busca.catalogo = "";
  abrirModal(`<h2>${categoria === "pacotes" ? "Pacote pronto" : "Do catálogo"} ·
    ${esc(R.ROTULOS_BIB[categoria])}</h2>
    <p class="muted">Bibliotecas ativas nesta mesa: ${
      bibliotecasAtivas().map(b => esc(b.nome)).join(", ") || "nenhuma"}.
    Ative/desative na aba Bibliotecas.</p>
    <input type="search" placeholder="Buscar no catálogo…"
      oninput="busca.catalogo=this.value;renderCatalogoLista()">
    <div id="catalogo-lista"></div>
    <div class="acoes"><button onclick="fecharModal()">Fechar</button></div>`);
  renderCatalogoLista();
};
window.renderCatalogoLista = () => {
  const el = document.getElementById("catalogo-lista");
  if (!el) return;
  const itens = R.catalogo(bibliotecasAtivas(), catalogoCategoria, busca.catalogo);
  el.innerHTML = itens.length ? itens.map(({ biblioteca, entrada }) =>
    `<div class="linha"><div class="cresce"><b>${esc(entrada.nome)}</b>
     <br><span class="muted">${esc(resumoEntrada(catalogoCategoria, entrada))} ·
     ${esc(biblioteca.nome)}</span>
     ${entrada.descricao ? `<br><span class="muted">${esc(entrada.descricao)}</span>` : ""}</div>
     <button class="primario" onclick="inserirDoCatalogo('${biblioteca.id}','${entrada.id}')">Inserir</button></div>`
  ).join("") : `<div class="vazio">Nada no catálogo ativo para esta busca.</div>`;
};
function resumoEntrada(categoria, e) {
  if (categoria === "itens") return fmt(e.peso) + " kg · $" + fmt(e.custo);
  if (categoria === "pericias") return e.atributo + "/" + e.dificuldade + " · " + e.pontos + " pts";
  if (categoria === "vantagens" || categoria === "desvantagens") return sinal(e.pontos) + " pts";
  if (categoria === "armas") return e.categoria + " · " +
    e.perfis.map(p => p.nome + " " + p.dano + " " + p.tipo_dano).join(", ");
  if (categoria === "armaduras") return e.rd_geral !== null && e.rd_geral !== undefined
    ? "RD geral " + e.rd_geral + " (corpo todo)"
    : e.cobertura + " · " + e.protecoes.map(p => p.local + " " + R.notacaoProtecao(p)).join(", ");
  if (categoria === "pacotes") return (e.tracos.length + " traços · " +
    e.pericias.length + " perícias · " + e.itens.length + " itens");
  return "";
}
window.inserirDoCatalogo = (bibId, entradaId) => {
  const bib = estado.bibliotecas.find(b => b.id === bibId);
  const entrada = bib[catalogoCategoria].find(e => e.id === entradaId);
  if (catalogoCategoria === "pacotes") {
    edMutar(f => {
      const resumo = R.aplicarPacote(f, entrada);
      toast("Pacote “" + entrada.nome + "” aplicado: " + resumo.tracos + " traços, " +
        resumo.pericias + " perícias, " + resumo.itens + " itens" +
        (resumo.ignoradas.length ? " · já tinha: " + resumo.ignoradas.join(", ") : "") +
        (resumo.avisos.length ? " · ⚠ " + resumo.avisos.join(" ") : ""));
    });
  } else {
    edMutar(f => R.inserirNaFicha(f, catalogoCategoria, R.clone(entrada)));
    toast("Inserido: " + entrada.nome);
  }
  fecharModal();
};

/* ── Escudo: cena e combate ───────────────────────────────────────────── */
function viewEscudo() {
  const mesa = mesaAberta();
  if (!mesa) return `<h2>Escudo da sessão</h2>
    <div class="vazio">Nenhuma mesa aberta.<br>Crie ou abra uma mesa na aba Mesas.</div>
    <div class="acoes"><button class="primario" onclick="ir('mesas')">Ir para Mesas</button></div>`;
  const e = mesa.escudo;
  const emCena = e.em_cena.map(id => e.personagens.find(r => r.ficha.id === id)).filter(Boolean);
  const fora = e.personagens.filter(r => !e.em_cena.includes(r.ficha.id));
  let h = `<h2>Escudo · ${esc(mesa.nome)}</h2>
    <p class="muted">${esc(mesa.campanha || "")} ${e.modo_combate
      ? `· <b>combate</b> · rodada ${e.combate.rodada}` : "· cena livre"}</p>
    <div class="acoes">
      <button class="${e.modo_combate ? "" : "primario"}" onclick="alternarCombate()"
        ${emCena.length ? "" : "disabled"}>${e.modo_combate ? "Encerrar combate" : "⚔ Iniciar combate"}</button>
      <button onclick="modalPontosIniciais('elenco')">＋ Nova ficha</button>
      <button onclick="ir('fichas')">Elenco e modelos</button>
    </div>`;
  if (e.modo_combate) h += viewCombate(mesa, emCena);
  h += `<h2>Em cena (${emCena.length})</h2>`;
  h += emCena.length ? emCena.map(r => cartaoCena(mesa, r)).join("")
    : `<div class="vazio">Ninguém em cena. Traga alguém do elenco abaixo.</div>`;
  if (fora.length) {
    h += `<h2>Fora de cena</h2>` + fora.map(r => {
      const d = R.derivados(r.ficha);
      return `<div class="cartao"><div class="flex">${retratoHTML(r.ficha)}
        <div class="cresce"><h3>${esc(r.ficha.nome)}</h3>
        <span class="muted">${esc(r.equipe)} · PV ${r.ficha.pv_atual}/${d.pv} ·
        PF ${r.ficha.pf_atual}/${d.pf}</span></div>
        <button class="primario" onclick="alternarCena('${r.ficha.id}')">Entrar</button>
        <button onclick="editarFichaElenco('${r.ficha.id}')">Editar</button></div></div>`;
    }).join("");
  }
  if (e.historico.length)
    h += `<h2>Histórico</h2><div class="cartao">${e.historico.slice(0, 20)
      .map(x => `<div class="linha"><span>${esc(x)}</span></div>`).join("")}</div>`;
  return h;
}
function cartaoCena(mesa, r) {
  const f = r.ficha, d = R.derivados(f), e = mesa.escudo;
  const atual = e.modo_combate && e.combate.ordem[e.combate.indice] === f.id;
  const pctPv = Math.max(0, Math.min(100, f.pv_atual / d.pv * 100));
  return `<div class="cartao ${atual ? "turno-atual" : ""}">
    <div class="flex">${retratoHTML(f)}<div class="cresce">
      <h3>${esc(f.nome)} ${atual ? `<span class="tag ouro">turno</span>` : ""}</h3>
      <span class="tag">${esc(r.equipe)}</span><span class="tag">${esc(r.estado)}</span>
      <span class="muted">Vel. ${fmt(d.velocidade)} · Esquiva ${d.esquivaEfetiva} ·
      RD média ${fmt(d.rdMedia)} · Desloc. ${d.deslocamentoEfetivo}</span>
      <div class="barra-vida ${f.pv_atual < d.pv / 3 ? "baixa" : ""}"><div style="width:${pctPv}%"></div></div>
    </div></div>
    <div class="duas">
      <div><label>PV ${f.pv_atual}/${d.pv}</label><div class="stepper">
        <button onclick="ajustarVital('${f.id}','pv_atual',-1)">−</button>
        <b>${f.pv_atual}</b>
        <button onclick="ajustarVital('${f.id}','pv_atual',1)">＋</button></div></div>
      <div><label>PF ${f.pf_atual}/${d.pf}</label><div class="stepper">
        <button onclick="ajustarVital('${f.id}','pf_atual',-1)">−</button>
        <b>${f.pf_atual}</b>
        <button onclick="ajustarVital('${f.id}','pf_atual',1)">＋</button></div></div>
    </div>
    <div class="duas">
      <div>${campoSelect("estado-" + f.id, "Estado", R.ESTADOS, r.estado)}</div>
      <div>${campoSelect("equipe-" + f.id, "Equipe", R.EQUIPES, r.equipe)}</div>
    </div>
    <div class="acoes">
      <button onclick="aplicarEstadoEquipe('${f.id}')">Aplicar estado/equipe</button>
      <button onclick="editarFichaElenco('${f.id}')">Editar ficha</button>
      <button onclick="alternarCena('${f.id}')">Sair da cena</button>
    </div></div>`;
}
window.ajustarVital = (id, campo, delta) => tentar(() => {
  const r = mesaAberta().escudo.personagens.find(x => x.ficha.id === id);
  const d = R.derivados(r.ficha);
  const maximo = campo === "pv_atual" ? d.pv : d.pf;
  r.ficha[campo] = Math.min(maximo, r.ficha[campo] + delta);
  r.ficha = R.normalizarFicha(r.ficha);
  salvar(); render();
});
window.aplicarEstadoEquipe = id => {
  const r = mesaAberta().escudo.personagens.find(x => x.ficha.id === id);
  r.estado = val("estado-" + id); r.equipe = val("equipe-" + id);
  salvar(); render();
};
window.alternarCombate = () => tentar(() => {
  const mesa = mesaAberta(), e = mesa.escudo;
  if (!e.modo_combate && !e.em_cena.length)
    throw new Error("Adicione ao menos um personagem à cena.");
  e.modo_combate = !e.modo_combate;
  if (e.modo_combate) { R.sincronizarOrdem(mesa); atk = null; }
  salvar(); render();
});
function viewCombate(mesa, emCena) {
  const e = mesa.escudo;
  const porId = {};
  for (const r of e.personagens) porId[r.ficha.id] = r;
  let h = `<div class="cartao"><h3>⚔ Combate · rodada ${e.combate.rodada}</h3>
    <p class="muted">Iniciativa por velocidade básica (desempate: DX).</p>` +
    e.combate.ordem.map((id, i) => {
      const r = porId[id], d = R.derivados(r.ficha);
      const atual = i === e.combate.indice;
      return `<div class="linha"><span>${atual ? "▶ " : ""}<b>${esc(r.ficha.nome)}</b>
        <span class="muted">vel. ${fmt(d.velocidade)} · PV ${r.ficha.pv_atual}/${d.pv} ·
        ${esc(r.estado)}</span></span>
        <button onclick="moverTurno('${id}',-1)" ${i === 0 ? "disabled" : ""}>↑</button>
        <button onclick="moverTurno('${id}',1)" ${i === e.combate.ordem.length - 1 ? "disabled" : ""}>↓</button></div>`;
    }).join("") +
    `<div class="acoes">
      <button class="primario" onclick="proximoTurno()">Próximo turno →</button>
      <button onclick="reordenarIniciativa()">Reordenar por velocidade</button>
      <button onclick="reiniciarEncontro()">Reiniciar encontro</button>
    </div></div>`;
  h += viewPainelAtaque(mesa, emCena);
  return h;
}
window.proximoTurno = () => {
  const e = mesaAberta().escudo;
  e.combate.indice = (e.combate.indice + 1) % e.combate.ordem.length;
  if (e.combate.indice === 0) e.combate.rodada++;
  salvar(); render();
};
window.moverTurno = (id, delta) => {
  const e = mesaAberta().escudo;
  const ordem = e.combate.ordem, atual = ordem[e.combate.indice];
  const origem = ordem.indexOf(id), destino = origem + delta;
  if (destino < 0 || destino >= ordem.length) return;
  [ordem[origem], ordem[destino]] = [ordem[destino], ordem[origem]];
  e.combate.indice = ordem.indexOf(atual);
  e.ordem_manual = true;
  salvar(); render();
};
window.reordenarIniciativa = () => {
  const mesa = mesaAberta();
  mesa.escudo.ordem_manual = false;
  R.sincronizarOrdem(mesa);
  salvar(); render();
};
window.reiniciarEncontro = () => {
  const mesa = mesaAberta();
  R.sincronizarOrdem(mesa);
  mesa.escudo.combate.indice = 0;
  mesa.escudo.combate.rodada = 1;
  atk = null;
  salvar(); render();
};

/* ── Painel de ataque / defesas / dano ────────────────────────────────── */
function armasDoAtacante(f) {
  return [...f.armas.filter(a => a.equipada && a.carregada), ...R.ataquesBasicos(f)];
}
function viewPainelAtaque(mesa, emCena) {
  if (emCena.length < 2)
    return `<div class="cartao"><h3>Painel de ataque</h3>
      <p class="muted">Coloque ao menos dois personagens em cena para resolver um golpe.</p></div>`;
  const e = mesa.escudo;
  if (!atk) {
    const atacanteId = e.combate.ordem[e.combate.indice] || emCena[0].ficha.id;
    const defensor = emCena.find(r => r.ficha.id !== atacanteId);
    atk = { etapa: "escolha", atacanteId, defensorId: defensor.ficha.id,
      armaPerfil: "", local: "Tronco", mod: 0 };
  }
  const atacante = emCena.find(r => r.ficha.id === atk.atacanteId) || emCena[0];
  const defensor = emCena.find(r => r.ficha.id === atk.defensorId) ||
    emCena.find(r => r.ficha.id !== atacante.ficha.id);
  atk.atacanteId = atacante.ficha.id; atk.defensorId = defensor.ficha.id;
  const armas = armasDoAtacante(atacante.ficha);
  const opcoesArma = [];
  for (const arma of armas) for (const perfil of arma.perfis)
    opcoesArma.push([arma.id + "|" + perfil.id,
      arma.nome + " / " + perfil.nome + " · NH " + R.nhPerfil(atacante.ficha, perfil) +
      " · " + R.expressaoDano(perfil, atacante.ficha.ST) + " " + perfil.tipo_dano]);
  if (!opcoesArma.some(([v]) => v === atk.armaPerfil)) atk.armaPerfil = opcoesArma[0][0];
  const [armaId, perfilId] = atk.armaPerfil.split("|");
  const arma = armas.find(a => a.id === armaId);
  const perfil = arma.perfis.find(p => p.id === perfilId);
  const nhBase = R.nhPerfil(atacante.ficha, perfil);
  const nhEfetivo = nhBase + atk.mod + R.LOCAIS[atk.local];
  let h = `<div class="cartao"><h3>🎯 Painel de ataque</h3>
    <div class="duas"><div>${campoSelect("at-atacante", "Atacante",
      emCena.map(r => [r.ficha.id, r.ficha.nome]), atk.atacanteId)}</div>
    <div>${campoSelect("at-defensor", "Defensor",
      emCena.map(r => [r.ficha.id, r.ficha.nome]), atk.defensorId)}</div></div>
    ${campoSelect("at-arma", "Arma / ataque", opcoesArma, atk.armaPerfil)}
    <div class="duas"><div>${campoSelect("at-local", "Local visado",
      Object.entries(R.LOCAIS).map(([l, m]) => [l, l + (m ? " (" + m + ")" : "")]), atk.local)}</div>
    <div>${campo("at-mod", "Modificador do ataque", atk.mod, "number")}</div></div>
    <p>NH efetivo: <b>${nhEfetivo}</b> <span class="muted">(NH ${nhBase} ${sinal(atk.mod)} mod.
    ${sinal(R.LOCAIS[atk.local])} local) · dano ${esc(R.expressaoDano(perfil, atacante.ficha.ST))}
    ${esc(perfil.tipo_dano)} · RD do defensor no local:
    ${R.rdNoLocal(defensor.ficha, atk.local, perfil.tipo_dano)}</span></p>`;
  if (atk.etapa === "escolha") {
    h += `<div class="acoes"><button class="primario" onclick="rolarAtaque()">🎲 Rolar ataque 3d6</button></div>`;
  } else {
    h += `<div class="aviso">${atk.observacoes.map(esc).join("<br>")}</div>`;
    if (atk.etapa === "defesa") {
      const defesas = R.defesasDisponiveis(defensor.ficha, defensor.estado, arma.categoria);
      h += `<h3>Defesa de ${esc(defensor.ficha.nome)}</h3>` +
        (Object.keys(defesas).length
          ? campoSelect("at-defesa", "Defesa ativa",
              Object.entries(defesas).map(([n, v]) => [n, n + " · " + v]), atk.defesaNome || Object.keys(defesas)[0]) +
            campo("at-defesa-mod", "Modificador de defesa", 0, "number") +
            `<div class="acoes"><button class="primario" onclick="rolarDefesa()">🎲 Rolar defesa</button>
             <button onclick="semDefesa()">Sem defesa</button></div>`
          : `<p class="muted">Sem defesa ativa disponível (${esc(defensor.estado)}).</p>
             <div class="acoes"><button class="primario" onclick="semDefesa()">Ir para o dano</button></div>`);
    }
    if (atk.etapa === "dano" || atk.etapa === "previa") {
      h += `<h3>Dano</h3>
        ${atk.ataque.classificacao === "Sucesso Decisivo"
          ? `<label class="check"><input type="checkbox" id="at-critico"
             ${atk.criticoConfirmado ? "checked" : ""}>
             Resolvi a tabela de críticos e confirmo os ajustes</label>` : ""}
        <div class="duas"><div>${campo("at-bruto", "Dano bruto manual (vazio = rolar)", "", "number", 'min="0"')}</div>
        <div>${campo("at-rd-manual", "RD total manual (opcional)", "", "number", 'min="0"')}</div></div>
        <label class="check"><input type="checkbox" id="at-rd-flex"> RD manual flexível (trauma)</label>
        ${campo("at-mult", "Multiplicador manual (opcional)", "", "number", 'step="0.5" min="0"')}
        <div class="acoes"><button class="primario" onclick="calcularDanoAtaque()">Calcular dano</button></div>`;
      if (atk.etapa === "previa" && atk.dano) {
        const d = atk.dano;
        h += `<div class="aviso"><b>Prévia:</b> bruto ${d.bruto} ${esc(perfil.tipo_dano)} −
          RD ${d.rd} = penetrante ${d.penetrante} · ×${fmt(d.multiplicador)} ·
          trauma ${d.trauma} · <b>ferimento ${d.ferimento} PV</b><br>
          <span class="muted">${d.detalhes.map(esc).join("<br>")}</span><br>
          PV de ${esc(defensor.ficha.nome)}: ${defensor.ficha.pv_atual} →
          ${defensor.ficha.pv_atual - d.ferimento}</div>
          <div class="acoes"><button class="primario" onclick="aplicarDanoAtaque()">Aplicar ferimento</button>
          <button onclick="cancelarAtaque()">Cancelar ação</button></div>`;
      }
    }
    if (atk.etapa === "encerrado")
      h += `<div class="acoes"><button class="primario" onclick="cancelarAtaque()">Nova ação</button></div>`;
  }
  h += `</div>`;
  setTimeout(() => {
    const ligar = (id, fn) => { const el = document.getElementById(id); if (el) el.onchange = fn; };
    ligar("at-atacante", ev => { atk = { etapa: "escolha", atacanteId: ev.target.value,
      defensorId: atk.defensorId === ev.target.value ? "" : atk.defensorId,
      armaPerfil: "", local: atk.local, mod: atk.mod }; render(); });
    ligar("at-defensor", ev => { atk.defensorId = ev.target.value; render(); });
    ligar("at-arma", ev => { atk.armaPerfil = ev.target.value; render(); });
    ligar("at-local", ev => { atk.local = ev.target.value; render(); });
    ligar("at-mod", ev => { atk.mod = parseInt(ev.target.value, 10) || 0; render(); });
  }, 0);
  return h;
}
function contextoAtaque() {
  const mesa = mesaAberta(), e = mesa.escudo;
  const atacante = e.personagens.find(r => r.ficha.id === atk.atacanteId);
  const defensor = e.personagens.find(r => r.ficha.id === atk.defensorId);
  const [armaId, perfilId] = atk.armaPerfil.split("|");
  const arma = armasDoAtacante(atacante.ficha).find(a => a.id === armaId);
  const perfil = arma.perfis.find(p => p.id === perfilId);
  return { mesa, atacante, defensor, arma, perfil };
}
window.rolarAtaque = () => tentar(() => {
  const { atacante, defensor, arma, perfil } = contextoAtaque();
  if (atacante.ficha.id === defensor.ficha.id)
    throw new Error("Selecione atacante e defensor diferentes, ambos em cena.");
  atk.mod = R.inteiro(val("at-mod") || 0, "Modificador do ataque");
  const nh = R.nhPerfil(atacante.ficha, perfil) + atk.mod + R.LOCAIS[atk.local];
  if (nh < 3) throw new Error("NH efetivo inferior a 3: o ataque não pode ser tentado (B345).");
  atk.localVisado = atk.local;
  atk.ataque = R.rolar3d6(nh, 0);
  atk.observacoes = [`${atacante.ficha.nome} → ${defensor.ficha.nome} · ${arma.nome}/${perfil.nome} · ${atk.local}` +
    ` · ataque ${atk.ataque.dados.join("+")}=${atk.ataque.total}/NH ${nh}: ${atk.ataque.classificacao}`];
  const r = atk.ataque;
  if (r.classificacao === "Sucesso Decisivo") {
    atk.etapa = "dano";
    atk.observacoes.push("Acerto decisivo: sem defesa ativa. Resolva a tabela de críticos e confirme os ajustes antes do dano.");
  } else if (r.classificacao === "Sucesso") atk.etapa = "defesa";
  else if (r.classificacao === "Fracasso" && r.margem === -1 && r.total < 17 &&
      ["Crânio", "Rosto", "Pescoço", "Virilha", "Órgãos vitais"].includes(atk.local)) {
    atk.local = "Tronco"; atk.etapa = "defesa";
    atk.observacoes.push("Errou o local visado por 1: acerto no tronco (B398–399).");
  } else {
    atk.etapa = "encerrado";
    if (r.classificacao === "Falha Crítica")
      atk.observacoes.push("Resolva a tabela de falhas críticas da arma.");
    registrarAtaque();
  }
  render();
});
window.rolarDefesa = () => tentar(() => {
  const { defensor, arma } = contextoAtaque();
  const nome = val("at-defesa");
  const defesas = R.defesasDisponiveis(defensor.ficha, defensor.estado, arma.categoria);
  if (!(nome in defesas)) throw new Error("Defesa indisponível para este alvo/ataque.");
  const mod = R.inteiro(val("at-defesa-mod") || 0, "Modificador de defesa");
  atk.defesaNome = nome;
  atk.defesa = R.rolar3d6(defesas[nome] + mod, 0);
  atk.observacoes.push(`${nome}: ${atk.defesa.dados.join("+")}=${atk.defesa.total}/` +
    `${atk.defesa.nhEfetivo}: ${atk.defesa.classificacao}`);
  if (atk.defesa.classificacao === "Sucesso Decisivo")
    atk.observacoes.push(arma.categoria === "Corpo a corpo"
      ? "Defesa decisiva: consulte a falha crítica do atacante (B381)."
      : "Defesa decisiva contra ataque à distância: sem efeito adicional (B381).");
  if (atk.defesa.classificacao === "Falha Crítica")
    atk.observacoes.push("Defesa crítica falhou: resolva os efeitos adicionais de B381.");
  atk.etapa = ["Sucesso", "Sucesso Decisivo"].includes(atk.defesa.classificacao)
    ? "encerrado" : "dano";
  if (atk.etapa === "encerrado") registrarAtaque();
  render();
});
window.semDefesa = () => {
  atk.defesaNome = "Sem defesa (decisão do mestre)";
  atk.observacoes.push(atk.defesaNome + ".");
  atk.etapa = "dano";
  render();
};
window.calcularDanoAtaque = () => tentar(() => {
  const { atacante, defensor, perfil } = contextoAtaque();
  atk.criticoConfirmado = marcado("at-critico");
  if (atk.ataque.classificacao === "Sucesso Decisivo" && !atk.criticoConfirmado)
    throw new Error("Resolva e confirme os efeitos da tabela de críticos antes de calcular.");
  let bruto;
  if (val("at-bruto") !== "") { bruto = R.inteiro(val("at-bruto"), "Dano bruto", 0); atk.dadosDano = []; }
  else {
    const rolagem = R.rolarDano(R.expressaoDano(perfil, atacante.ficha.ST), perfil.tipo_dano);
    atk.dadosDano = rolagem.dados; bruto = rolagem.total;
  }
  atk.dano = R.calcularDano(defensor.ficha, bruto, perfil.tipo_dano, atk.local, {
    rdManual: val("at-rd-manual") === "" ? null : val("at-rd-manual"),
    flexivelManual: marcado("at-rd-flex"),
    multiplicadorManual: val("at-mult") === "" ? null : val("at-mult") });
  atk.etapa = "previa";
  render();
});
function registrarAtaque(extra) {
  const mesa = mesaAberta();
  R.registrarRolagem(mesa, (atk.observacoes.join(" · ") + (extra || "")).slice(0, 1850));
  salvar();
}
window.aplicarDanoAtaque = () => tentar(() => {
  const { defensor } = contextoAtaque();
  const antes = defensor.ficha.pv_atual;
  const depois = antes - atk.dano.ferimento;
  defensor.ficha = R.alterarCampo(defensor.ficha, "pv_atual", depois);
  atk.observacoes.push(`bruto ${atk.dano.bruto} − RD ${atk.dano.rd} = ${atk.dano.penetrante}` +
    ` · ferimento ${atk.dano.ferimento} · PV ${antes} → ${depois} · aplicado`);
  registrarAtaque();
  atk = null;
  render();
  toast("Ferimento aplicado: PV " + antes + " → " + depois);
});
window.cancelarAtaque = () => { atk = null; render(); };

/* ── Bibliotecas modulares ────────────────────────────────────────────── */
function bibAtivaNaMesa(bib) {
  const mesa = mesaAberta();
  if (!mesa || mesa.bibliotecas_ativas === null) return bib.ativa;
  return mesa.bibliotecas_ativas.includes(bib.id);
}
function viewBibliotecas() {
  const mesa = mesaAberta();
  let h = `<h2>Bibliotecas modulares</h2>
    <p class="muted">Pacotes de campanha (mini data packs) com itens, perícias,
    traços, armas, armaduras e pacotes prontos. ${mesa
      ? "O botão Ativar vale para a mesa aberta (“" + esc(mesa.nome) + "”)."
      : "Sem mesa aberta, ativar/desativar muda o padrão das mesas novas."}</p>
    ${campoBusca("bibliotecas", "Buscar biblioteca…")}
    <div class="acoes"><button class="primario" onclick="modalNovaBiblioteca()">＋ Nova biblioteca</button>
    <button onclick="importarArquivos()">Importar JSON</button></div>`;
  const lista = estado.bibliotecas.filter(b =>
    contemBusca("bibliotecas", b.nome + " " + b.descricao));
  if (!lista.length) h += `<div class="vazio">Nenhuma biblioteca.</div>`;
  for (const b of lista) {
    const ativa = bibAtivaNaMesa(b);
    h += `<div class="cartao"><div class="flex"><div class="cresce">
      <h3>${esc(b.nome)}</h3>
      <span class="muted">${esc(R.resumoBiblioteca(b))} · versão ${esc(b.versao)}` +
      (b.autor ? " · " + esc(b.autor) : "") + `</span>
      ${b.descricao ? `<br><span class="muted">${esc(b.descricao)}</span>` : ""}
      </div><span class="tag ${ativa ? "verde" : ""}">${ativa ? "ativa" : "inativa"}</span></div>
      <div class="acoes">
        <button class="primario" onclick="alternarBiblioteca('${b.id}')">${ativa ? "Desativar" : "Ativar"}</button>
        <button onclick="bibAberta='${b.id}';abaBib='itens';render()">Abrir</button>
        <button onclick="exportarBiblioteca('${b.id}')">Exportar</button>
        <button class="perigo" onclick="excluirBiblioteca('${b.id}')">Excluir</button>
      </div></div>`;
  }
  if (estado.lixeira.bibliotecas.length)
    h += `<p class="muted">Lixeira: ${estado.lixeira.bibliotecas.length} biblioteca(s) —
      <button onclick="restaurarUltimaBiblioteca()">restaurar a última</button></p>`;
  return h;
}
window.alternarBiblioteca = id => {
  const mesa = mesaAberta();
  const bib = estado.bibliotecas.find(b => b.id === id);
  if (!mesa) { bib.ativa = !bib.ativa; }
  else {
    if (mesa.bibliotecas_ativas === null)
      mesa.bibliotecas_ativas = estado.bibliotecas.filter(b => b.ativa).map(b => b.id);
    if (mesa.bibliotecas_ativas.includes(id))
      mesa.bibliotecas_ativas = mesa.bibliotecas_ativas.filter(x => x !== id);
    else mesa.bibliotecas_ativas.push(id);
  }
  salvar(); render();
};
window.modalNovaBiblioteca = () => abrirModal(`<h2>Nova biblioteca</h2>
  ${campo("b-nome", "Nome", "")}${campoArea("b-descricao", "Descrição", "")}
  <div class="duas"><div>${campo("b-autor", "Autor", "")}</div>
  <div>${campo("b-versao", "Versão", "1.0")}</div></div>
  ${botoesModal("Criar biblioteca", "criarBiblioteca()")}`);
window.criarBiblioteca = () => tentar(() => {
  const bib = R.normalizarBiblioteca({ nome: val("b-nome") || "Nova biblioteca",
    descricao: val("b-descricao"), autor: val("b-autor"),
    versao: val("b-versao") || "1.0", ativa: true });
  estado.bibliotecas.push(bib);
  const mesa = mesaAberta();
  if (mesa && mesa.bibliotecas_ativas !== null) mesa.bibliotecas_ativas.push(bib.id);
  salvar(); fecharModal(); bibAberta = bib.id; render();
});
window.exportarBiblioteca = id => {
  const b = estado.bibliotecas.find(x => x.id === id);
  exportarArquivo(R.nomeArquivo("biblioteca-" + b.nome), R.bibliotecaParaDict(b));
};
window.excluirBiblioteca = id => {
  const b = estado.bibliotecas.find(x => x.id === id);
  if (!confirm(`Excluir a biblioteca “${b.nome}” (${R.resumoBiblioteca(b)})?\n` +
      "Ela vai para a lixeira e dá para desfazer.")) return;
  estado.lixeira.bibliotecas.push(b);
  estado.bibliotecas = estado.bibliotecas.filter(x => x !== b);
  salvar(); render();
  toast("Biblioteca excluída: " + b.nome, () => {
    estado.lixeira.bibliotecas = estado.lixeira.bibliotecas.filter(x => x !== b);
    estado.bibliotecas.push(b); salvar(); render();
  });
};
window.restaurarUltimaBiblioteca = () => {
  const b = estado.lixeira.bibliotecas.pop();
  if (!b) return;
  estado.bibliotecas.push(b); salvar(); render();
};
function viewBiblioteca() {
  const b = estado.bibliotecas.find(x => x.id === bibAberta);
  if (!b) { bibAberta = null; return viewBibliotecas(); }
  let h = `<button class="voltar" onclick="bibAberta=null;render()">← Bibliotecas</button>
    <h2>${esc(b.nome)}</h2>
    <p class="muted">${esc(R.resumoBiblioteca(b))} · versão ${esc(b.versao)}` +
    (b.autor ? " · " + esc(b.autor) : "") + ` · ${bibAtivaNaMesa(b) ? "ativa" : "inativa"} nesta mesa</p>
    ${b.descricao ? `<p>${esc(b.descricao)}</p>` : ""}
    <div class="acoes">
      <button onclick="alternarBiblioteca('${b.id}')">${bibAtivaNaMesa(b) ? "Desativar" : "Ativar"}</button>
      <button onclick="modalEditarBiblioteca('${b.id}')">Editar dados</button>
      <button onclick="exportarBiblioteca('${b.id}')">Exportar</button>
    </div>
    <div class="abas">${R.CATEGORIAS_BIB.map(c =>
      `<button class="${abaBib === c ? "ativo" : ""}" onclick="abaBib='${c}';render()">
       ${esc(R.ROTULOS_BIB[c])} (${b[c].length})</button>`).join("")}</div>
    <div class="acoes"><button class="primario"
      onclick="modalEntradaBib('${abaBib}')">＋ ${esc({ itens: "Item", pericias: "Perícia",
        vantagens: "Vantagem", desvantagens: "Desvantagem", armas: "Arma",
        armaduras: "Armadura", pacotes: "Pacote pronto" }[abaBib])}</button></div>`;
  const entradas = b[abaBib];
  h += entradas.length ? `<div class="cartao">` + entradas.map(e =>
    linhaEditavel(e.nome,
      esc(resumoEntrada(abaBib, e)) + (e.descricao ? " · " + esc(e.descricao) : ""),
      "", `modalEntradaBib('${abaBib}','${e.id}')`,
      `excluirEntradaBib('${abaBib}','${e.id}')`)).join("") + `</div>`
    : `<div class="vazio">Nenhuma entrada nesta categoria.</div>`;
  return h;
}
window.modalEditarBiblioteca = id => {
  const b = estado.bibliotecas.find(x => x.id === id);
  abrirModal(`<h2>Editar biblioteca</h2>
    ${campo("b-nome", "Nome", b.nome)}${campoArea("b-descricao", "Descrição", b.descricao)}
    <div class="duas"><div>${campo("b-autor", "Autor", b.autor)}</div>
    <div>${campo("b-versao", "Versão", b.versao)}</div></div>
    <label class="check"><input type="checkbox" id="b-ativa" ${b.ativa ? "checked" : ""}>
      Ativa por padrão em mesas novas</label>
    ${botoesModal("Salvar", `salvarBiblioteca('${id}')`)}`);
};
window.salvarBiblioteca = id => tentar(() => {
  const b = estado.bibliotecas.find(x => x.id === id);
  b.nome = R.texto(val("b-nome"), "Biblioteca");
  b.descricao = R.descricaoValida(val("b-descricao"));
  b.autor = val("b-autor").trim().slice(0, 120);
  b.versao = val("b-versao").trim().slice(0, 30) || "1.0";
  b.ativa = marcado("b-ativa");
  salvar(); fecharModal(); render();
});
function salvarEntradaBib(bibId, categoria, entradaId, dados) {
  const bib = estado.bibliotecas.find(b => b.id === bibId);
  const entrada = R.normalizarEntradaBib(categoria,
    entradaId ? { ...dados, id: entradaId } : dados);
  if (entradaId) {
    const i = bib[categoria].findIndex(e => e.id === entradaId);
    bib[categoria][i] = entrada;
  } else bib[categoria].push(entrada);
  salvar();
  return entrada;
}
window.excluirEntradaBib = (categoria, entradaId) => {
  const bib = estado.bibliotecas.find(b => b.id === bibAberta);
  const entrada = bib[categoria].find(e => e.id === entradaId);
  if (!confirm(`Excluir “${entrada.nome}” desta biblioteca? Dá para desfazer.`)) return;
  bib[categoria] = bib[categoria].filter(e => e.id !== entradaId);
  salvar(); render();
  toast("Entrada excluída: " + entrada.nome, () => {
    bib[categoria].push(entrada); salvar(); render();
  });
};
window.modalEntradaBib = (categoria, entradaId) => {
  const bib = estado.bibliotecas.find(b => b.id === bibAberta);
  const e = entradaId ? bib[categoria].find(x => x.id === entradaId) : null;
  if (categoria === "armas") return modalArmaGenerico(entradaId || "", bib.id);
  if (categoria === "armaduras") return modalArmaduraGenerico(entradaId || "", bib.id);
  if (categoria === "pacotes") return modalPacoteBib(e);
  let campos = campo("eb-nome", "Nome", e ? e.nome : "");
  if (categoria === "itens") {
    campos += `<div class="duas"><div>${campo("eb-peso", "Peso (kg)", e ? e.peso : 0, "number", 'step="0.1" min="0"')}</div>
      <div>${campo("eb-custo", "Custo ($)", e ? e.custo : 0, "number", 'min="0"')}</div></div>
      ${campo("eb-qtd", "Quantidade", e ? e.quantidade : 1, "number", 'min="1"')}`;
  } else if (categoria === "pericias") {
    campos += `<div class="duas"><div>${campoSelect("eb-atributo", "Atributo base",
        R.BASES_PERICIA, e ? e.atributo : "DX")}</div>
      <div>${campoSelect("eb-dificuldade", "Dificuldade",
        Object.keys(R.DIFICULDADES), e ? e.dificuldade : "Média")}</div></div>
      ${campoSelect("eb-pontos", "Pontos", [1, 2, 4, 8, 12, 16, 20, 24]
        .map(v => [v, v + " pts"]), e ? e.pontos : 2)}`;
  } else {
    campos += campo("eb-pontos",
      categoria === "vantagens" ? "Pontos (positivos)" : "Pontos (negativos)",
      e ? e.pontos : (categoria === "vantagens" ? 5 : -5), "number");
  }
  campos += campoArea("eb-descricao", "Descrição (opcional)", e ? e.descricao : "");
  abrirModal(`<h2>${e ? "Editar" : "Nova entrada"} · ${esc(R.ROTULOS_BIB[categoria])}</h2>
    ${campos}
    ${botoesModal("Salvar entrada", `salvarEntradaBibForm('${categoria}','${entradaId || ""}')`)}`);
};
window.salvarEntradaBibForm = (categoria, entradaId) => tentar(() => {
  let dados = { nome: val("eb-nome"), descricao: val("eb-descricao") };
  if (categoria === "itens")
    dados = { ...dados, peso: valNum("eb-peso"), custo: valNum("eb-custo"),
      quantidade: R.inteiro(val("eb-qtd"), "Quantidade", 1) };
  else if (categoria === "pericias")
    dados = { ...dados, atributo: val("eb-atributo"),
      dificuldade: val("eb-dificuldade"), pontos: +val("eb-pontos") };
  else dados = { ...dados, pontos: R.inteiro(val("eb-pontos"), "Pontos do traço") };
  salvarEntradaBib(bibAberta, categoria, entradaId || null, dados);
  fecharModal(); render();
});
function modalPacoteBib(pacote) {
  const bib = estado.bibliotecas.find(b => b.id === bibAberta);
  const marcadoPacote = (lista, entrada) => pacote && lista.some(x =>
    x.nome.toLowerCase() === entrada.nome.toLowerCase());
  const grupo = (titulo, categoria, listaPacote, tipo) => `
    <h2>${titulo}</h2>` + (bib[categoria].length
      ? bib[categoria].map(e => `<label class="check">
          <input type="checkbox" class="pacote-check" data-categoria="${categoria}"
            data-id="${e.id}" ${marcadoPacote(listaPacote, e) ? "checked" : ""}>
          ${esc(e.nome)} <span class="muted">${esc(resumoEntrada(categoria, e))}</span></label>`).join("")
      : `<p class="muted">Nenhuma entrada nesta categoria ainda.</p>`);
  abrirModal(`<h2>${pacote ? "Editar" : "Novo"} pacote pronto</h2>
    <p class="muted">O pacote se compõe marcando entradas desta biblioteca;
    aplicar numa ficha não duplica perícia já existente.</p>
    ${campo("pc-nome", "Nome do pacote", pacote ? pacote.nome : "")}
    ${campoArea("pc-descricao", "Descrição", pacote ? pacote.descricao : "")}
    ${grupo("Vantagens", "vantagens", pacote ? pacote.tracos : [])}
    ${grupo("Desvantagens", "desvantagens", pacote ? pacote.tracos : [])}
    ${grupo("Perícias", "pericias", pacote ? pacote.pericias : [])}
    ${grupo("Itens", "itens", pacote ? pacote.itens : [])}
    ${botoesModal("Salvar pacote", `salvarPacoteBib('${pacote ? pacote.id : ""}')`)}`);
}
window.salvarPacoteBib = entradaId => tentar(() => {
  const bib = estado.bibliotecas.find(b => b.id === bibAberta);
  const escolhidas = { vantagens: [], desvantagens: [], pericias: [], itens: [] };
  document.querySelectorAll(".pacote-check:checked").forEach(check => {
    const categoria = check.dataset.categoria;
    const entrada = bib[categoria].find(e => e.id === check.dataset.id);
    const copia = R.clone(entrada); delete copia.id;
    if (categoria === "vantagens" || categoria === "desvantagens")
      copia.tipo = categoria === "vantagens" ? "Vantagem" : "Desvantagem";
    escolhidas[categoria].push(copia);
  });
  salvarEntradaBib(bib.id, "pacotes", entradaId || null, {
    nome: val("pc-nome"), descricao: val("pc-descricao"),
    tracos: [...escolhidas.vantagens, ...escolhidas.desvantagens],
    pericias: escolhidas.pericias, itens: escolhidas.itens });
  fecharModal(); render();
});

/* ── Sobre ────────────────────────────────────────────────────────────── */
function viewSobre() {
  return `<div style="text-align:center;padding:18px 0 4px">
    <img src="logo.png" style="width:124px" alt="">
    <h2 style="color:var(--texto)">Escudo do Mestre</h2>
    <p class="muted">Versão 3.2.1 · GURPS 4ª edição · Android</p></div>
  <div class="cartao"><h3>O que é</h3>
    <p>Gerenciador de mesa de RPG para GURPS, completo e independente no celular:
    mesas, fichas com pontos iniciais fixos e editor inteiro, cena e combate por
    turnos com painel de ataque e defesas, testes 3d6 e bibliotecas modulares de
    campanha (mini data packs) que você ativa por mesa, importa e exporta.</p></div>
  <div class="cartao"><h3>Seus dados</h3>
    <p>Tudo fica guardado no aparelho, sem internet. Mesas, fichas e bibliotecas
    exportam em JSON no mesmo formato do programa de computador — retrato embutido
    incluído — e um arquivo exportado de um lado abre no outro.</p></div>
  <div class="cartao"><h3>Créditos</h3>
    <p>Escudo do Mestre, projeto de Apenas Erik. Logo: dados poliédricos em anel,
    arte do autor. GURPS é marca da Steve Jackson Games; este é um projeto de fã,
    sem afiliação, e não reproduz texto dos livros.</p></div>`;
}

/* ── Início ───────────────────────────────────────────────────────────── */
carregar();
render();
