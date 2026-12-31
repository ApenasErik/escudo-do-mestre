"use strict";
/* Escudo do Mestre — regras GURPS e formatos JSON (camada pura, sem DOM).
   Espelho do núcleo Python do desktop (gurps/modelo.py, equipamentos.py,
   resolucao.py, sessoes.py, bibliotecas.py, intercambio.py, retrato.py):
   mesmos derivados, custos, validações e envelopes escudo-mesa /
   escudo-ficha / escudo-pacote-fichas / escudo-biblioteca v1, para um
   arquivo exportado de um lado abrir no outro. Testável no Node. */
(function (global) {

const VERSAO_APP = "3.2.0";
const ATRIBUTOS = { ST: 10, DX: 20, IQ: 20, HT: 10 };
const BASES_PERICIA = ["ST", "DX", "IQ", "HT", "Vontade", "Percepção"];
const DIFICULDADES = { "Fácil": 0, "Média": 1, "Difícil": 2, "Muito Difícil": 3 };
const CARGAS = ["Nenhuma", "Leve", "Média", "Pesada", "Muito Pesada"];
const MULTIPLOS_CARGA = [1, 2, 3, 6, 10];
const TIPOS_TRACO = ["Vantagem", "Qualidade", "Desvantagem", "Peculiaridade"];
const PRESETS_PONTOS = [25, 50, 75, 100, 150, 200, 250, 300, 400];
const TIPOS_DANO = { "cr": 1.0, "pi-": .5, "pi": 1.0, "pi+": 1.5, "pi++": 2.0, "cut": 1.5, "imp": 2.0 };
const NOMES_DANO = { "cr": "Contusão · cr", "pi-": "Perfuração pequena · pi-", "pi": "Perfuração · pi",
  "pi+": "Perfuração grande · pi+", "pi++": "Perfuração enorme · pi++", "cut": "Corte · cut", "imp": "Empalamento · imp" };
const CATEGORIAS_ARMA = ["Corpo a corpo", "Distância muscular", "Arma de fogo"];
const LOCAIS = { "Tronco": 0, "Crânio": -7, "Rosto": -5, "Pescoço": -5,
  "Braço direito": -2, "Braço esquerdo": -2, "Perna direita": -2, "Perna esquerda": -2,
  "Mão direita": -4, "Mão esquerda": -4, "Pé direito": -4, "Pé esquerdo": -4,
  "Virilha": -3, "Órgãos vitais": -3 };
const COBERTURAS = { "Por localização": 1.0, "RD geral (corpo todo)": 2.5, "Só torso": 1.0,
  "Torso e virilha": 1.2, "Torso, virilha, braços e pernas": 2.0, "Corpo todo": 2.5 };
const LOCAIS_COBERTURA = {
  "RD geral (corpo todo)": Object.keys(LOCAIS),
  "Só torso": ["Tronco", "Órgãos vitais"],
  "Torso e virilha": ["Tronco", "Órgãos vitais", "Virilha"],
  "Torso, virilha, braços e pernas": ["Tronco", "Órgãos vitais", "Virilha",
    "Braço direito", "Braço esquerdo", "Perna direita", "Perna esquerda"],
  "Corpo todo": Object.keys(LOCAIS) };
const EQUIPES = ["Jogador", "Aliado", "Inimigo", "Neutro"];
const ESTADOS = ["Pronto", "Ferido", "Caído", "Concentrando", "Atordoado", "Inconsciente", "Morto", "Em fuga"];
const CATEGORIAS_BIB = ["itens", "pericias", "vantagens", "desvantagens", "armas", "armaduras", "pacotes"];
const ROTULOS_BIB = { itens: "Itens", pericias: "Perícias", vantagens: "Vantagens",
  desvantagens: "Desvantagens", armas: "Armas", armaduras: "Armaduras", pacotes: "Pacotes prontos" };
const DANO_ST = {1:["1d-6","1d-5"],2:["1d-6","1d-5"],3:["1d-5","1d-4"],4:["1d-5","1d-4"],
  5:["1d-4","1d-3"],6:["1d-4","1d-3"],7:["1d-3","1d-2"],8:["1d-3","1d-2"],9:["1d-2","1d-1"],
  10:["1d-2","1d"],11:["1d-1","1d+1"],12:["1d-1","1d+2"],13:["1d","2d-1"],14:["1d","2d"],
  15:["1d+1","2d+1"],16:["1d+1","2d+2"],17:["1d+2","3d-1"],18:["1d+2","3d"],19:["2d-1","3d+1"],
  20:["2d-1","3d+2"],21:["2d","4d-1"],22:["2d","4d"],23:["2d+1","4d+1"],24:["2d+1","4d+2"],
  25:["2d+2","5d-1"],26:["2d+2","5d"],27:["3d-1","5d+1"],28:["3d-1","5d+1"],29:["3d","5d+2"],
  30:["3d","5d+2"],31:["3d+1","6d-1"],32:["3d+1","6d-1"],33:["3d+2","6d"],34:["3d+2","6d"],
  35:["4d-1","6d+1"],36:["4d-1","6d+1"],37:["4d","6d+2"],38:["4d","6d+2"],39:["4d+1","7d-1"],
  40:["4d+1","7d-1"],45:["5d","7d+1"],50:["5d+2","8d-1"],55:["6d","8d+1"],60:["7d-1","9d"],
  65:["7d+1","9d+2"],70:["8d","10d"],75:["8d+2","10d+2"],80:["9d","11d"],85:["9d+2","11d+2"],
  90:["10d","12d"],95:["10d+2","12d+2"],100:["11d","13d"]};

function clone(o) { return JSON.parse(JSON.stringify(o)); }
function uuid() {
  if (global.crypto && crypto.randomUUID) return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, c => {
    const r = Math.random() * 16 | 0, v = c === "x" ? r : (r & 0x3 | 0x8);
    return v.toString(16); });
}
const RE_UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function erro(msg) { throw new Error(msg); }

function inteiro(valor, nome, minimo) {
  nome = nome || "Valor";
  if (typeof valor === "boolean" || valor === null || valor === undefined || valor === "")
    erro(nome + ": informe um número inteiro.");
  const numero = Number(String(valor).trim().replace(",", "."));
  if (!isFinite(numero) || numero !== Math.trunc(numero) || Math.abs(numero) > 1e9)
    erro(nome + ": informe um inteiro entre -10⁹ e 10⁹.");
  if (minimo !== undefined && numero < minimo) erro(nome + ": o mínimo é " + minimo + ".");
  return numero;
}
function decimalFinito(valor, nome, minimo) {
  nome = nome || "Valor";
  if (typeof valor === "boolean" || valor === null || valor === undefined || valor === "")
    erro(nome + ": informe um número válido.");
  const numero = Number(String(valor).trim().replace(",", "."));
  if (!isFinite(numero) || Math.abs(numero) > 1e18)
    erro(nome + ": informe um número finito até 10¹⁸.");
  if (minimo !== undefined && numero < minimo) erro(nome + ": o mínimo é " + minimo + ".");
  return numero;
}
function texto(valor, nome, limite) {
  nome = nome || "Nome"; limite = limite || 120;
  if (typeof valor !== "string" || !valor.trim()) erro(nome + " não pode ficar vazio.");
  if (valor.trim().length > limite) erro(nome + ": use até " + limite + " caracteres.");
  return valor.trim();
}
function descricaoValida(valor) {
  if (valor === undefined || valor === null) valor = "";
  if (typeof valor !== "string" || valor.length > 20000)
    erro("A descrição deve ser texto com até 20.000 caracteres.");
  return valor.trim();
}
function booleano(valor, nome) {
  if (typeof valor !== "boolean") erro(nome + " deve ser verdadeiro ou falso.");
  return valor;
}

function limiteDesvantagensPadrao(pontos) {
  const v = -Math.floor(Math.abs(inteiro(pontos, "Pontos iniciais")) / 2);
  return v === 0 ? 0 : v;
}
function nivelPoder(pontos) {
  pontos = inteiro(pontos, "Pontos iniciais");
  const faixas = [[25,"Comum"],[50,"Competente"],[75,"Excepcional"],[100,"Herói menor"],
    [150,"Herói"],[200,"Herói maior"],[300,"Épico"],[400,"Lendário"]];
  for (const [teto, rotulo] of faixas) if (pontos <= teto) return rotulo;
  return "Cósmico";
}
function danoBasico(st) {
  st = inteiro(st, "ST", 1);
  if (st > 100) { const e = Math.floor((st - 100) / 10); return [(11 + e) + "d", (13 + e) + "d"]; }
  let k = 1; for (const c of Object.keys(DANO_ST)) if (st >= +c) k = Math.max(k, +c);
  return DANO_ST[k].slice();
}
function custoPericia(base, dificuldade, nh) {
  if (!(dificuldade in DIFICULDADES)) erro("Dificuldade desconhecida.");
  base = inteiro(base, "Atributo"); nh = inteiro(nh, "NH");
  const degrau = nh - base + DIFICULDADES[dificuldade];
  if (degrau < 0) erro("O menor NH comprado é " + (base - DIFICULDADES[dificuldade]) + " (1 ponto).");
  return degrau < 3 ? [1, 2, 4][degrau] : 4 * (degrau - 1);
}
function relativoPericia(p) {
  const degrau = p.pontos === 1 ? 0 : p.pontos === 2 ? 1 : 1 + Math.floor(p.pontos / 4);
  return degrau - DIFICULDADES[p.dificuldade];
}
function atributoValor(f, nome) {
  if (nome in ATRIBUTOS) return f[nome];
  if (nome === "Vontade") return f.IQ + (f.vontade_mod || 0);
  if (nome === "Percepção") return f.IQ + (f.percepcao_mod || 0);
  erro("Atributo desconhecido.");
}
function nhPericia(f, p) { return atributoValor(f, p.atributo) + relativoPericia(p); }

/* ── Equipamentos ─────────────────────────────────────────────────────── */
function lerDados(expressao) {
  if (typeof expressao !== "string" || expressao.length > 60)
    erro("Dano: use, por exemplo, 1d-1, 2d6+2 ou 6dx2.");
  const m = /^(\d+)d(?:6)?([+-]\d+)?(?:[x×*](\d+))?$/.exec(expressao.toLowerCase().replace(/ /g, ""));
  if (!m) erro("Dano: use Nd±M (ex.: 2d+1) ou NdxK (ex.: 6dx2).");
  const n = +m[1], mod = +(m[2] || 0), mult = +(m[3] || 1);
  if (!(n >= 1 && n <= 10000) || Math.abs(mod) > 1000000 || !(mult >= 1 && mult <= 1000))
    erro("Expressão de dano fora dos limites suportados.");
  return [n, mod, mult];
}
function formatarDados(n, mod, mult) {
  mod = mod || 0; mult = mult || 1;
  return n + "d" + (mod ? (mod > 0 ? "+" + mod : "" + mod) : "") + (mult !== 1 ? "x" + mult : "");
}
const RE_ST = /^(gdp|geb)([+-]\d+)?$/;
function ehDanoST(dano) { return RE_ST.test(String(dano).toLowerCase().replace(/ /g, "")); }
function expressaoST(expressao, st) {
  const m = RE_ST.exec(String(expressao).toLowerCase().replace(/ /g, ""));
  if (!m) erro("Dano: use GdP, GeB, GdP-1, GeB+2 ou dados fixos como 2d+2.");
  const [n, mod, mult] = lerDados(danoBasico(st)[m[1] === "geb" ? 1 : 0]);
  return formatarDados(n, mod + inteiro(m[2] || 0, "Modificador da arma"), mult);
}
function expressaoDano(perfil, st) {
  if (ehDanoST(perfil.dano)) return expressaoST(perfil.dano, st);
  return formatarDados(...lerDados(perfil.dano));
}
function rolarDano(expressao, tipo, rng) {
  if (!(tipo in TIPOS_DANO)) erro("Tipo de dano inválido.");
  const [n, mod, mult] = lerDados(expressao);
  const dados = [];
  for (let i = 0; i < n; i++) dados.push(1 + Math.floor((rng || Math.random)() * 6));
  const soma = dados.reduce((a, b) => a + b, 0);
  return { dados, total: Math.max(tipo === "cr" ? 0 : 1, (soma + mod) * mult) };
}
function nhPerfil(f, perfil) {
  if (perfil.pericia_id) {
    const p = (f.pericias || []).find(p => p.id === perfil.pericia_id);
    if (!p) erro("A perícia vinculada ao perfil " + perfil.nome + " não existe.");
    return nhPericia(f, p);
  }
  return perfil.nh_manual;
}

function normalizarPerfil(d) {
  if (!d || typeof d !== "object") erro("Perfil de ataque inválido.");
  const p = {
    nome: texto(d.nome === undefined ? "Ataque" : d.nome, "Perfil"),
    dano: texto(d.dano === undefined ? "GeB+1" : d.dano, "Dano", 60),
    tipo_dano: d.tipo_dano === undefined ? "cut" : d.tipo_dano,
    pericia_id: d.pericia_id === undefined ? null : d.pericia_id,
    nh_manual: d.nh_manual === undefined ? 10 : d.nh_manual,
    aparar_mod: d.aparar_mod === undefined ? 0 : d.aparar_mod,
    id: texto(d.id || uuid(), "ID") };
  if (!(p.tipo_dano in TIPOS_DANO)) erro("Tipo de dano inválido.");
  if (p.pericia_id !== null) { p.pericia_id = texto(p.pericia_id, "Perícia vinculada"); p.nh_manual = null; }
  else if (p.nh_manual === null) erro("Vincule uma perícia ou informe o NH predefinido.");
  else p.nh_manual = inteiro(p.nh_manual, "NH informado", 1);
  if (p.aparar_mod !== null) p.aparar_mod = inteiro(p.aparar_mod, "Modificador de Aparar");
  return p;
}
function normalizarArma(d) {
  if (!d || typeof d !== "object") erro("Arma inválida.");
  const a = {
    nome: texto(d.nome === undefined ? "Nova arma" : d.nome, "Arma"),
    categoria: d.categoria === undefined ? "Corpo a corpo" : d.categoria,
    peso: decimalFinito(d.peso === undefined ? 0 : d.peso, "Peso", 0),
    custo: decimalFinito(d.custo === undefined ? 0 : d.custo, "Custo", 0),
    carregada: d.carregada === undefined ? true : booleano(d.carregada, "Carregada"),
    equipada: d.equipada === undefined ? true : booleano(d.equipada, "Equipada"),
    perfis: (d.perfis === undefined ? [{}] : d.perfis).map(normalizarPerfil),
    acc: inteiro(d.acc === undefined ? 0 : d.acc, "Acc", 0),
    cdt: inteiro(d.cdt === undefined ? 1 : d.cdt, "CdT", 1),
    rcl: inteiro(d.rcl === undefined ? 1 : d.rcl, "Rcl", 1),
    alcance: String(d.alcance || "").trim().slice(0, 40),
    maos: inteiro(d.maos === undefined ? 1 : d.maos, "Mãos", 1),
    id: texto(d.id || uuid(), "ID") };
  if (a.maos > 2) erro("Mãos: 1 ou 2.");
  if (!CATEGORIAS_ARMA.includes(a.categoria)) erro("Categoria de arma inválida.");
  if (a.equipada && !a.carregada) erro("Uma arma equipada precisa estar carregada.");
  if (!Array.isArray(d.perfis === undefined ? [1] : d.perfis) || !a.perfis.length)
    erro("A arma precisa de pelo menos um perfil de ataque.");
  if (new Set(a.perfis.map(p => p.id)).size !== a.perfis.length) erro("IDs de perfis repetidos.");
  for (const p of a.perfis) {
    if (a.categoria === "Arma de fogo" && ehDanoST(p.dano))
      erro("Arma de fogo: dano em dados fixos, como 2d+2.");
    expressaoDano(p, 10);
    if (a.categoria !== "Corpo a corpo") p.aparar_mod = null;
  }
  return a;
}
function normalizarProtecao(d) {
  if (!d || typeof d !== "object") erro("Proteção inválida.");
  const p = {
    local: d.local === undefined ? "Tronco" : d.local,
    rd: inteiro(d.rd === undefined ? 0 : d.rd, "RD", 0),
    rd_secundaria: (d.rd_secundaria === undefined || d.rd_secundaria === null)
      ? null : inteiro(d.rd_secundaria, "RD secundária", 0),
    tipos_secundarios: d.tipos_secundarios === undefined ? ["cr"] : d.tipos_secundarios,
    flexivel: d.flexivel === undefined ? false : booleano(d.flexivel, "Armadura flexível") };
  if (!(p.local in LOCAIS)) erro("Localização inválida.");
  if (!Array.isArray(p.tipos_secundarios) || p.tipos_secundarios.some(t => !(t in TIPOS_DANO)))
    erro("Tipos de dano da RD secundária inválidos.");
  if (p.rd_secundaria !== null && !p.tipos_secundarios.length)
    erro("Informe quais tipos de dano usam a segunda RD.");
  return p;
}
function valorProtecao(p, tipo) {
  return (p.rd_secundaria !== null && p.tipos_secundarios.includes(tipo)) ? p.rd_secundaria : p.rd;
}
function notacaoProtecao(p) {
  return p.rd + (p.rd_secundaria !== null ? "/" + p.rd_secundaria : "") + (p.flexivel ? "*" : "");
}
function lerProtecao(local, valor, tipos, flexivel) {
  const m = /^(\d+)(?:\/(\d+))?(\*)?$/.exec(String(valor).trim());
  if (!m) erro("RD: use um inteiro, 4/2 ou 4/2*.");
  return normalizarProtecao({ local, rd: +m[1],
    rd_secundaria: m[2] !== undefined ? +m[2] : null,
    tipos_secundarios: tipos || ["cr"], flexivel: !!flexivel || !!m[3] });
}
function normalizarArmadura(d) {
  if (!d || typeof d !== "object") erro("Armadura inválida.");
  const a = {
    nome: texto(d.nome === undefined ? "Nova armadura" : d.nome, "Armadura"),
    peso: decimalFinito(d.peso === undefined ? 0 : d.peso, "Peso", 0),
    custo: decimalFinito(d.custo === undefined ? 0 : d.custo, "Custo", 0),
    carregada: d.carregada === undefined ? true : booleano(d.carregada, "Carregada"),
    equipada: d.equipada === undefined ? true : booleano(d.equipada, "Equipada"),
    camada: inteiro(d.camada === undefined ? 0 : d.camada, "Camada", 0),
    protecoes: (d.protecoes === undefined ? [{}] : d.protecoes).map(normalizarProtecao),
    cobertura: d.cobertura === undefined ? "Por localização" : d.cobertura,
    rd_geral: (d.rd_geral === undefined || d.rd_geral === null) ? null : inteiro(d.rd_geral, "RD geral", 0),
    rd_geral_flexivel: d.rd_geral_flexivel === undefined ? false : d.rd_geral_flexivel,
    id: texto(d.id || uuid(), "ID") };
  if (a.equipada && !a.carregada) erro("Uma armadura vestida precisa estar carregada.");
  if (!a.protecoes.length && a.rd_geral === null &&
      !["RD geral (corpo todo)", "Corpo todo"].includes(a.cobertura))
    erro("Cadastre pelo menos uma localização de proteção, ou escolha RD geral (corpo todo).");
  if (new Set(a.protecoes.map(p => p.local)).size !== a.protecoes.length)
    erro("Localização repetida nesta armadura.");
  if (!(a.cobertura in COBERTURAS)) erro("Cobertura inválida.");
  if (a.rd_geral !== null) {
    booleano(a.rd_geral_flexivel, "RD geral flexível");
    if (a.cobertura === "Por localização") a.cobertura = "RD geral (corpo todo)";
  }
  return a;
}
function camadasProtecao(f, local, tipo) {
  if (!(local in LOCAIS) || !(tipo in TIPOS_DANO)) erro("Localização ou tipo de dano inválido.");
  const localArmadura = local === "Órgãos vitais" ? "Tronco" : local;
  const camadas = [];
  const ordenadas = (f.armaduras || []).slice().sort((x, y) => y.camada - x.camada);
  for (const a of ordenadas) {
    if (!(a.equipada && a.carregada)) continue;
    const cobertura = a.cobertura || "Por localização";
    if (a.rd_geral !== null && a.rd_geral !== undefined) {
      camadas.push([a.nome + " (RD geral)", a.rd_geral, !!a.rd_geral_flexivel]);
    } else if (cobertura !== "Por localização") {
      const base = a.protecoes.find(p => p.local === "Tronco") || a.protecoes[0];
      if (!base) continue;
      if ((LOCAIS_COBERTURA[cobertura] || []).includes(local))
        camadas.push([a.nome + " (" + cobertura.toLowerCase() + ")", valorProtecao(base, tipo), base.flexivel]);
    } else {
      for (const p of a.protecoes)
        if (p.local === localArmadura) camadas.push([a.nome, valorProtecao(p, tipo), p.flexivel]);
    }
  }
  if (f.rd_geral) camadas.push(["RD geral", f.rd_geral, false]);
  if (local === "Crânio") camadas.push(["Osso do crânio", 2, false]);
  return camadas;
}
function rdNoLocal(f, local, tipo) {
  return camadasProtecao(f, local, tipo || "cr").reduce((s, c) => s + c[1], 0);
}
function rdMedia(f, tipo) {
  tipo = tipo || "cr";
  const torso = Math.max(rdNoLocal(f, "Tronco", tipo), rdNoLocal(f, "Virilha", tipo));
  const bracos = (rdNoLocal(f, "Braço direito", tipo) + rdNoLocal(f, "Braço esquerdo", tipo)) / 2;
  const pernas = (rdNoLocal(f, "Perna direita", tipo) + rdNoLocal(f, "Perna esquerda", tipo)) / 2;
  const cabeca = (rdNoLocal(f, "Crânio", tipo) + rdNoLocal(f, "Pescoço", tipo)) / 2;
  const extremidades = ["Mão direita", "Mão esquerda", "Pé direito", "Pé esquerdo"]
    .reduce((s, l) => s + rdNoLocal(f, l, tipo), 0) / 4;
  return Math.round((0.50 * torso + 0.15 * bracos + 0.20 * pernas + 0.10 * cabeca + 0.05 * extremidades) * 100) / 100;
}
function periciaPorNome(f, nomes) {
  for (const nome of nomes)
    for (const p of f.pericias || [])
      if (p.nome.toLowerCase() === nome.toLowerCase() ||
          p.nome.toLowerCase().startsWith(nome.toLowerCase() + " (")) return p;
  return null;
}
function bonusDanoMarcial(f, pericia) {
  if (!pericia) return 0;
  const relativo = nhPericia(f, pericia) - f.DX;
  const porDado = relativo >= 2 ? 2 : relativo >= 1 ? 1 : 0;
  return porDado * lerDados(danoBasico(f.ST)[1])[0];
}
function ataquesBasicos(f) {
  const briga = periciaPorNome(f, ["Briga"]);
  const karate = periciaPorNome(f, ["Karatê", "Karate"]);
  const boxe = periciaPorNome(f, ["Boxe"]);
  const judo = periciaPorNome(f, ["Judô", "Judo"]);
  const melhor = lista => lista.filter(Boolean)
    .sort((a, b) => nhPericia(f, b) - nhPericia(f, a))[0] || null;
  const socoSkill = melhor([karate, boxe, briga]);
  const chuteSkill = melhor([karate, briga]);
  const agarrarSkill = melhor([judo, briga]);
  const bonusSoco = (socoSkill === karate || socoSkill === boxe) ? bonusDanoMarcial(f, socoSkill) : 0;
  const bonusChute = chuteSkill === karate ? bonusDanoMarcial(f, chuteSkill) : 0;
  const perfil = (nome, dano, nh, aparar, id) => ({ nome, dano, tipo_dano: "cr",
    pericia_id: null, nh_manual: Math.max(1, nh), aparar_mod: aparar, id });
  const arma = (id, nome, perfis) => ({ nome, categoria: "Corpo a corpo", peso: 0, custo: 0,
    carregada: true, equipada: true, perfis, acc: 0, cdt: 1, rcl: 1, alcance: "", maos: 1, id });
  const sinal = n => (n >= 0 ? "+" + n : "" + n);
  return [
    arma("basico-soco", "Soco (básico)", [perfil("Soco · alcance C", "GeB" + sinal(-1 + bonusSoco),
      socoSkill ? nhPericia(f, socoSkill) : f.DX, -3, "basico-soco-perfil")]),
    arma("basico-chute", "Chute (básico)", [perfil("Chute · alcance C,1 · falha crítica pode derrubar",
      "GeB" + sinal(bonusChute), chuteSkill ? nhPericia(f, chuteSkill) : f.DX - 2, null, "basico-chute-perfil")]),
    arma("basico-agarrar", "Agarrar (básico)", [perfil("Agarrar · disputa de ST/DX", "GeB-2",
      agarrarSkill ? nhPericia(f, agarrarSkill) : f.DX, null, "basico-agarrar-perfil")]),
    arma("basico-empurrar", "Empurrar/Derrubar (básico)", [perfil("Empurrar · teste de ST", "GeB-1",
      f.ST, null, "basico-empurrar-perfil")])];
}

/* ── Ficha ────────────────────────────────────────────────────────────── */
const MIMES_RETRATO = { "image/jpeg": [0xff, 0xd8], "image/png": [0x89, 0x50, 0x4e, 0x47],
  "image/webp": [0x52, 0x49, 0x46, 0x46], "image/gif": [0x47, 0x49, 0x46, 0x38] };
function validarRetrato(base64, mime) {
  if (!base64) return ["", ""];
  if (!(mime in MIMES_RETRATO)) erro("Retrato: use imagem PNG, JPG, WebP ou GIF.");
  if (base64.length > 400000) erro("Retrato grande demais; use uma imagem menor.");
  let bruto;
  try { bruto = typeof atob === "function" ? atob(base64)
        : Buffer.from(base64, "base64").toString("binary"); }
  catch (e) { erro("Retrato corrompido (base64 inválido)."); }
  const assinatura = MIMES_RETRATO[mime];
  for (let i = 0; i < assinatura.length; i++)
    if (bruto.charCodeAt(i) !== assinatura[i]) erro("Retrato não corresponde ao formato declarado.");
  return [base64, mime];
}
function iniciais(nome) {
  const partes = String(nome).split(/\s+/).filter(Boolean);
  return partes.slice(0, 2).map(p => p[0]).join("").toUpperCase() || "?";
}
function normalizarPericia(d) {
  if (!d || typeof d !== "object") erro("Perícia inválida.");
  const p = { nome: texto(d.nome, "Perícia"), atributo: d.atributo, dificuldade: d.dificuldade,
    pontos: inteiro(d.pontos, "Pontos da perícia", 1), id: texto(d.id || uuid(), "ID"),
    descricao: descricaoValida(d.descricao || "") };
  if (!BASES_PERICIA.includes(p.atributo) || !(p.dificuldade in DIFICULDADES))
    erro("Atributo ou dificuldade de perícia inválido.");
  if (p.pontos !== 1 && p.pontos !== 2 && p.pontos % 4)
    erro("Custos de perícia: 1, 2, 4, 8, 12, 16…");
  return p;
}
function normalizarTraco(d) {
  if (!d || typeof d !== "object") erro("Traço inválido.");
  const t = { nome: texto(d.nome, "Traço"), tipo: d.tipo,
    pontos: inteiro(d.pontos, "Custo do traço"), id: texto(d.id || uuid(), "ID"),
    descricao: descricaoValida(d.descricao || "") };
  if (!TIPOS_TRACO.includes(t.tipo)) erro("Tipo de traço inválido.");
  if (TIPOS_TRACO.slice(0, 2).includes(t.tipo) && t.pontos <= 0)
    erro("Vantagens e qualidades exigem custo positivo.");
  if (TIPOS_TRACO.slice(2).includes(t.tipo) && t.pontos >= 0)
    erro("Desvantagens e peculiaridades exigem custo negativo.");
  return t;
}
function normalizarItem(d) {
  if (!d || typeof d !== "object") erro("Item inválido.");
  return { nome: texto(d.nome, "Item"),
    peso: decimalFinito(d.peso, "Peso", 0), custo: decimalFinito(d.custo, "Custo", 0),
    quantidade: inteiro(d.quantidade === undefined ? 1 : d.quantidade, "Quantidade", 1),
    carregado: d.carregado === undefined ? true : booleano(d.carregado, "Carregado"),
    id: texto(d.id || uuid(), "ID") };
}
function normalizarFicha(dados) {
  if (!dados || typeof dados !== "object" || Array.isArray(dados))
    erro("Ficha deve ser um objeto JSON.");
  const d = clone(dados);
  const atributosAntigos = d.atributos;
  if (atributosAntigos && typeof atributosAntigos === "object")
    for (const k of ["ST", "DX", "IQ", "HT"]) if (d[k] === undefined) d[k] = atributosAntigos[k] ?? 10;
  const tinhaPontos = "pontos_iniciais" in d;
  const tinhaLimite = "limite_desvantagens" in d && d.limite_desvantagens !== null;
  const lista = (campo, fn) => {
    const bruto = d[campo] === undefined ? [] : d[campo];
    if (!Array.isArray(bruto)) erro(campo + ": lista inválida.");
    return bruto.map(fn);
  };
  const f = {
    nome: texto(d.nome === undefined ? "Novo aventureiro" : d.nome),
    tipo: d.tipo === undefined ? "Personagem" : d.tipo,
    pontos_iniciais: inteiro(d.pontos_iniciais === undefined ? 150 : d.pontos_iniciais, "Pontos iniciais"),
    limite_desvantagens: null,
    historico_pontos: d.historico_pontos === undefined ? [] : d.historico_pontos,
    ST: 10, DX: 10, IQ: 10, HT: 10,
    pv_mod: 0, pf_mod: 0, vontade_mod: 0, percepcao_mod: 0,
    velocidade_mod: 0, deslocamento_mod: 0, pv_atual: null, pf_atual: null,
    pericias: lista("pericias", normalizarPericia),
    tracos: lista("tracos", normalizarTraco),
    inventario: lista("inventario", normalizarItem),
    id: texto(d.id || uuid(), "ID"),
    armas: lista("armas", normalizarArma),
    armaduras: lista("armaduras", normalizarArmadura),
    pericia_bloqueio_id: d.pericia_bloqueio_id === undefined ? null : d.pericia_bloqueio_id,
    bloqueio_mod: inteiro(d.bloqueio_mod || 0, "bloqueio_mod"),
    bonus_defesa: inteiro(d.bonus_defesa || 0, "bonus_defesa"),
    esquiva_mod: inteiro(d.esquiva_mod || 0, "esquiva_mod"),
    rd_geral: inteiro(d.rd_geral || 0, "RD geral", 0),
    retrato_base64: "", retrato_mime: "" };
  if (!["Personagem", "NPC"].includes(f.tipo)) erro("Tipo deve ser Personagem ou NPC.");
  f.limite_desvantagens = tinhaLimite
    ? inteiro(d.limite_desvantagens, "Limite de desvantagens")
    : limiteDesvantagensPadrao(f.pontos_iniciais);
  if (f.limite_desvantagens > 0)
    erro("O limite de desvantagens deve ser zero ou negativo (ex.: −75).");
  if (!Array.isArray(f.historico_pontos) || f.historico_pontos.some(h => !h || typeof h !== "object"))
    erro("Histórico de pontos inválido.");
  f.historico_pontos = f.historico_pontos.map(h => ({ ...h }));
  for (const k of Object.keys(ATRIBUTOS)) f[k] = inteiro(d[k] === undefined ? 10 : d[k], k, 1);
  for (const k of ["pv_mod", "pf_mod", "vontade_mod", "percepcao_mod", "deslocamento_mod"])
    f[k] = inteiro(d[k] || 0, k);
  f.velocidade_mod = decimalFinito(d.velocidade_mod || 0, "Mod. de velocidade");
  if (!Number.isInteger(f.velocidade_mod * 4))
    erro("A velocidade deve ser ajustada em passos de 0,25.");
  const der = derivados(f);
  if (Math.min(der.pv, der.pf, der.vontade, der.percepcao) < 1)
    erro("PV, PF, Vontade e Percepção precisam ser ≥ 1.");
  if (der.velocidade < 0.25 || der.deslocamentoBasico < 0)
    erro("Velocidade mínima: 0,25; deslocamento mínimo: 0.");
  f.pv_atual = (d.pv_atual === undefined || d.pv_atual === null) ? der.pv : inteiro(d.pv_atual, "PV atual");
  f.pf_atual = (d.pf_atual === undefined || d.pf_atual === null) ? der.pf : inteiro(d.pf_atual, "PF atual");
  if (f.pv_atual > der.pv || f.pf_atual > der.pf)
    erro("PV/PF atuais não podem superar seus máximos.");
  for (const colecao of [f.pericias, f.tracos, f.inventario, f.armas, f.armaduras])
    if (new Set(colecao.map(i => i.id)).size !== colecao.length) erro("IDs duplicados na ficha.");
  if (new Set(f.pericias.map(p => p.nome.toLowerCase())).size !== f.pericias.length)
    erro("Perícias com nomes duplicados na ficha.");
  [f.retrato_base64, f.retrato_mime] = validarRetrato(d.retrato_base64 || "", d.retrato_mime || "");
  for (const arma of f.armas) for (const perfil of arma.perfis) nhPerfil(f, perfil);
  if (f.pericia_bloqueio_id !== null &&
      !f.pericias.some(p => p.id === f.pericia_bloqueio_id))
    erro("A perícia de Bloqueio não existe nesta ficha.");
  if (!tinhaPontos) {
    f.pontos_iniciais = derivados(f).pontosGastos;
    if (!tinhaLimite) f.limite_desvantagens = limiteDesvantagensPadrao(f.pontos_iniciais);
  }
  return f;
}
function derivados(f) {
  const pv = f.ST + (f.pv_mod || 0), pf = f.HT + (f.pf_mod || 0);
  const vontade = f.IQ + (f.vontade_mod || 0), percepcao = f.IQ + (f.percepcao_mod || 0);
  const velocidade = (f.HT + f.DX) / 4 + (f.velocidade_mod || 0);
  const deslocamentoBasico = Math.trunc(velocidade) + (f.deslocamento_mod || 0);
  const esquivaBase = Math.trunc(velocidade) + 3;
  const baseCarga = f.ST * f.ST / 10;
  const peso = (f.inventario || []).reduce((s, i) => s + (i.carregado ? i.peso * i.quantidade : 0), 0)
    + (f.armas || []).reduce((s, a) => s + (a.carregada ? a.peso : 0), 0)
    + (f.armaduras || []).reduce((s, a) => s + (a.carregada ? a.peso : 0), 0);
  let nivelCarga = 4;
  for (let i = 0; i < MULTIPLOS_CARGA.length; i++)
    if (peso <= baseCarga * MULTIPLOS_CARGA[i] + 1e-9) { nivelCarga = i; break; }
  const sobrecarregado = peso > 10 * baseCarga + 1e-9;
  const custos = {
    "Atributos": Object.entries(ATRIBUTOS).reduce((s, [a, c]) => s + (f[a] - 10) * c, 0),
    "Secundárias": (f.pv_mod || 0) * 2 + (f.pf_mod || 0) * 3 + (f.vontade_mod || 0) * 5
      + (f.percepcao_mod || 0) * 5 + Math.round((f.velocidade_mod || 0) * 20)
      + (f.deslocamento_mod || 0) * 5,
    "Perícias": (f.pericias || []).reduce((s, p) => s + p.pontos, 0),
    "Vantagens": (f.tracos || []).filter(t => t.pontos > 0).reduce((s, t) => s + t.pontos, 0),
    "Desvantagens": (f.tracos || []).filter(t => t.pontos < 0).reduce((s, t) => s + t.pontos, 0) };
  const pontosGastos = Object.values(custos).reduce((a, b) => a + b, 0);
  const pontosRestantes = (f.pontos_iniciais || 0) - pontosGastos;
  const desvantagensTotal = custos["Desvantagens"];
  const avisos = [];
  if (pontosRestantes < 0) avisos.push("Orçamento estourado em " + Math.abs(pontosRestantes) + " pts.");
  if (desvantagensTotal < (f.limite_desvantagens || 0))
    avisos.push("Desvantagens " + desvantagensTotal + " pts abaixo do limite de " +
      f.limite_desvantagens + " pts.");
  const periciaBloqueio = (f.pericias || []).find(p => p.id === f.pericia_bloqueio_id);
  const [gdp, geb] = danoBasico(f.ST);
  return { pv, pf, vontade, percepcao, velocidade, deslocamentoBasico, esquivaBase,
    baseCarga, peso, nivelCarga, sobrecarregado,
    nomeCarga: sobrecarregado ? "Sobrecarga (>10×BC)" : CARGAS[nivelCarga],
    esquivaEfetiva: Math.max(1, esquivaBase - nivelCarga),
    deslocamentoEfetivo: (sobrecarregado || deslocamentoBasico === 0) ? 0
      : Math.max(1, Math.floor(deslocamentoBasico * (5 - nivelCarga) / 5)),
    gdp, geb, custos, pontosGastos, pontosRestantes, desvantagensTotal, avisos,
    estourouOrcamento: pontosRestantes < 0,
    estourouDesvantagens: desvantagensTotal < (f.limite_desvantagens || 0),
    nivelPoder: nivelPoder(f.pontos_iniciais || 0),
    bloqueioBase: periciaBloqueio
      ? Math.floor(nhPericia(f, periciaBloqueio) / 2) + 3 + (f.bloqueio_mod || 0) : null,
    rdMedia: rdMedia(f),
    custoInventario: (f.inventario || []).reduce((s, i) => s + i.custo * i.quantidade, 0)
      + (f.armas || []).reduce((s, a) => s + a.custo, 0)
      + (f.armaduras || []).reduce((s, a) => s + a.custo, 0) };
}
function novaFicha(pontosIniciais, limite, nome, tipo) {
  return normalizarFicha({ nome: nome || "Novo aventureiro", tipo: tipo || "Personagem",
    pontos_iniciais: pontosIniciais,
    limite_desvantagens: (limite === undefined || limite === null)
      ? limiteDesvantagensPadrao(pontosIniciais) : limite });
}
function ajustarPontosIniciais(f, novoTotal, novoLimite, motivo) {
  novoTotal = inteiro(novoTotal, "Pontos iniciais");
  const limite = (novoLimite === undefined || novoLimite === null)
    ? limiteDesvantagensPadrao(novoTotal) : inteiro(novoLimite, "Limite de desvantagens");
  if (limite > 0) erro("O limite de desvantagens deve ser zero ou negativo (ex.: −75).");
  if (novoTotal === f.pontos_iniciais && limite === f.limite_desvantagens) return false;
  f.historico_pontos.push({ de: f.pontos_iniciais, para: novoTotal,
    limite_de: f.limite_desvantagens, limite_para: limite,
    quando: new Date().toISOString().slice(0, 19),
    motivo: String(motivo || "").trim().slice(0, 200) });
  f.pontos_iniciais = novoTotal; f.limite_desvantagens = limite;
  return true;
}
/* Mudar ST/pv_mod (ou HT/pf_mod) desloca o atual junto, preservando a lesão. */
function alterarCampo(f, campo, valor) {
  const copia = clone(f);
  if (campo === "ST" || campo === "pv_mod")
    copia.pv_atual = f.pv_atual + inteiro(valor) - f[campo];
  if (campo === "HT" || campo === "pf_mod")
    copia.pf_atual = f.pf_atual + inteiro(valor) - f[campo];
  copia[campo] = valor;
  return normalizarFicha(copia);
}
function copiarFicha(f, opcoes) {
  opcoes = opcoes || {};
  const copia = normalizarFicha(clone(f));
  if (opcoes.novosIds) {
    copia.id = uuid();
    const mapa = {};
    for (const p of copia.pericias) { mapa[p.id] = uuid(); p.id = mapa[p.id]; }
    if (copia.pericia_bloqueio_id) copia.pericia_bloqueio_id = mapa[copia.pericia_bloqueio_id];
    for (const lista of [copia.tracos, copia.inventario, copia.armas, copia.armaduras])
      for (const item of lista) item.id = uuid();
    for (const arma of copia.armas) for (const perfil of arma.perfis) {
      perfil.id = uuid();
      if (perfil.pericia_id) perfil.pericia_id = mapa[perfil.pericia_id];
    }
  }
  if (opcoes.restaurar) {
    const d = derivados(copia); copia.pv_atual = d.pv; copia.pf_atual = d.pf;
  }
  return normalizarFicha(copia);
}

/* ── Testes 3d6 e resolução de dano ───────────────────────────────────── */
function avaliarTeste(dados, nh, modificador) {
  if (!Array.isArray(dados) || dados.length !== 3 ||
      dados.some(d => !Number.isInteger(d) || d < 1 || d > 6))
    erro("Informe exatamente três dados de 1 a 6.");
  const efetivo = inteiro(nh, "NH") + inteiro(modificador || 0, "Modificador");
  const total = dados.reduce((a, b) => a + b, 0);
  let classe;
  if (total <= 4 || (total === 5 && efetivo >= 15) || (total === 6 && efetivo >= 16))
    classe = "Sucesso Decisivo";
  else if (total === 18 || (total === 17 && efetivo <= 15) || total - efetivo >= 10)
    classe = "Falha Crítica";
  else if (total === 17 || total > efetivo) classe = "Fracasso";
  else classe = "Sucesso";
  return { dados: dados.slice(), total, nhEfetivo: efetivo, classificacao: classe,
    margem: efetivo - total };
}
function rolar3d6(nh, modificador, rng) {
  const dados = [0, 0, 0].map(() => 1 + Math.floor((rng || Math.random)() * 6));
  return avaliarTeste(dados, nh, modificador);
}
function multiplicadorLocal(tipo, local) {
  if (!(tipo in TIPOS_DANO) || !(local in LOCAIS)) erro("Tipo de dano ou local inválido.");
  if (local === "Crânio") return 4.0;
  if (local === "Órgãos vitais") {
    if (!["imp", "pi-", "pi", "pi+", "pi++"].includes(tipo))
      erro("Órgãos vitais exigem empalamento ou perfuração neste painel.");
    return 3.0;
  }
  if (/^(Braço|Perna|Mão|Pé)/.test(local) && ["imp", "pi+", "pi++"].includes(tipo)) return 1.0;
  if (local === "Pescoço") {
    if (tipo === "cr") return 1.5;
    if (tipo === "cut") return 2.0;
  }
  return TIPOS_DANO[tipo];
}
function calcularDano(alvo, bruto, tipo, local, opcoes) {
  opcoes = opcoes || {}; local = local || "Tronco";
  bruto = inteiro(bruto, "Dano bruto", 0);
  let mult = multiplicadorLocal(tipo, local);
  let camadas = camadasProtecao(alvo, local, tipo);
  const detalhes = [];
  if (opcoes.rdManual !== undefined && opcoes.rdManual !== null) {
    camadas = [["RD total informada pelo mestre", inteiro(opcoes.rdManual, "RD total", 0),
      !!opcoes.flexivelManual]];
    detalhes.push("RD total substituída pelo mestre.");
  }
  if (opcoes.multiplicadorManual !== undefined && opcoes.multiplicadorManual !== null) {
    mult = decimalFinito(opcoes.multiplicadorManual, "Multiplicador", 0);
    if (mult === 0) erro("O multiplicador de ferimento precisa ser positivo.");
    detalhes.push("Multiplicador substituído pelo mestre: ×" + mult + ".");
  }
  const totalRd = camadas.reduce((s, c) => s + c[1], 0);
  let restante = bruto, trauma = 0;
  for (const [nome, rd, flexivel] of camadas) {
    detalhes.push(nome + ": RD " + rd + (flexivel ? "*" : ""));
    if (restante > 0 && restante <= rd && flexivel)
      trauma = Math.floor(restante / (tipo === "cr" ? 5 : 10));
    restante = Math.max(0, restante - rd);
  }
  const penetrante = Math.max(0, bruto - totalRd);
  let ferimento;
  if (penetrante) { trauma = 0; ferimento = Math.max(1, Math.floor(penetrante * mult)); }
  else ferimento = trauma;
  const der = derivados(alvo);
  let limite = null;
  if (/^(Braço|Perna)/.test(local)) limite = Math.floor(der.pv / 2) + 1;
  else if (/^(Mão|Pé)/.test(local)) limite = Math.floor(der.pv / 3) + 1;
  if (limite !== null && ferimento >= limite) {
    detalhes.push("Lesão incapacitante neste membro. Limite por golpe: " + limite +
      " PV; avalie mutilação antes do limite.");
    ferimento = Math.min(ferimento, limite);
  }
  if (trauma) detalhes.push("Trauma por contusão: " + trauma + " PV, sem multiplicador.");
  if (ferimento > der.pv / 2)
    detalhes.push("Ferimento grave: avalie teste de HT, queda e atordoamento.");
  return { bruto, rd: totalRd, penetrante, multiplicador: mult, ferimento, trauma,
    limite, local, detalhes };
}
function defesasDisponiveis(f, estado, categoriaAtaque) {
  estado = estado || "Pronto"; categoriaAtaque = categoriaAtaque || "Corpo a corpo";
  if (estado === "Inconsciente" || estado === "Morto") return {};
  const der = derivados(f);
  const ajuste = (f.bonus_defesa || 0) - (estado === "Atordoado" ? 4 : 0);
  let esquiva = der.esquivaEfetiva + (f.esquiva_mod || 0);
  if (f.pv_atual < der.pv / 3) esquiva = Math.ceil(esquiva / 2);
  if (f.pf_atual < der.pf / 3) esquiva = Math.ceil(esquiva / 2);
  const opcoes = { "Esquiva": esquiva + ajuste };
  if (categoriaAtaque === "Arma de fogo") return opcoes;
  if (der.bloqueioBase !== null) opcoes["Bloqueio"] = der.bloqueioBase + ajuste;
  if (categoriaAtaque === "Corpo a corpo") {
    for (const arma of [...(f.armas || []), ...ataquesBasicos(f)]) {
      if (!(arma.equipada && arma.carregada)) continue;
      for (const p of arma.perfis)
        if (p.aparar_mod !== null)
          opcoes["Aparar · " + arma.nome + " / " + p.nome + " [" + p.id.slice(0, 6) + "]"] =
            Math.floor(nhPerfil(f, p) / 2) + 3 + p.aparar_mod + ajuste;
    }
  }
  return opcoes;
}

/* ── Sessões / mesas / modelos ────────────────────────────────────────── */
function idSeguro(valor) {
  if (typeof valor !== "string" || !RE_UUID.test(valor))
    erro("ID de sessão/modelo deve ser um UUID canônico.");
  return valor.toLowerCase();
}
function normalizarRegistro(d) {
  if (!d || typeof d !== "object") erro("Personagem de sessão inválido.");
  const r = { ficha: normalizarFicha(d.ficha),
    equipe: d.equipe === undefined ? "Jogador" : d.equipe,
    estado: d.estado === undefined ? "Pronto" : d.estado,
    origem_modelo: (d.origem_modelo === undefined || d.origem_modelo === null)
      ? null : idSeguro(d.origem_modelo) };
  if (!EQUIPES.includes(r.equipe) || !ESTADOS.includes(r.estado))
    erro("Equipe ou status inválido.");
  return r;
}
function normalizarSessao(dados) {
  if (!dados || typeof dados !== "object") erro("Sessão inválida.");
  if (dados.versao !== undefined && ![2, 3].includes(dados.versao))
    erro("Esperado formato de sessão versão 2 ou 3.");
  const esc = dados.escudo || {};
  const personagens = (esc.personagens || []).map(normalizarRegistro);
  const ids = personagens.map(p => p.ficha.id);
  if (new Set(ids).size !== ids.length) erro("IDs de personagens duplicados na sessão.");
  const emCena = esc.em_cena || [];
  if (!Array.isArray(emCena) || emCena.some(i => typeof i !== "string") ||
      new Set(emCena).size !== emCena.length || emCena.some(i => !ids.includes(i)))
    erro("A cena contém personagens repetidos ou ausentes.");
  const combateBruto = esc.combate || {};
  const combate = { ordem: combateBruto.ordem || [],
    indice: inteiro(combateBruto.indice || 0, "Turno", 0),
    rodada: inteiro(combateBruto.rodada === undefined ? 1 : combateBruto.rodada, "Rodada", 1) };
  if (new Set(combate.ordem).size !== combate.ordem.length)
    erro("Participantes de combate duplicados.");
  if ((combate.ordem.length && combate.indice >= combate.ordem.length) ||
      (!combate.ordem.length && combate.indice)) erro("Índice de turno fora da lista.");
  if (combate.ordem.some(i => !emCena.includes(i)))
    erro("Turnos apontam para um personagem fora da cena.");
  const modoCombate = !!esc.modo_combate;
  if (modoCombate && (combate.ordem.length !== emCena.length ||
      combate.ordem.some(i => !emCena.includes(i))))
    erro("Todos os personagens em cena devem participar do combate ativo.");
  const historico = esc.historico || [];
  if (!Array.isArray(historico) || historico.length > 100 ||
      historico.some(s => typeof s !== "string" || s.length > 2000))
    erro("Histórico de rolagem inválido.");
  let bibliotecasAtivas = (dados.bibliotecas_ativas === undefined)
    ? null : dados.bibliotecas_ativas;
  if (bibliotecasAtivas !== null) {
    if (!Array.isArray(bibliotecasAtivas) || bibliotecasAtivas.some(i => typeof i !== "string"))
      erro("Bibliotecas ativas inválidas.");
    bibliotecasAtivas = [...new Set(bibliotecasAtivas.map(idBiblioteca))];
  }
  if (typeof dados.campanha === "string" && dados.campanha.length > 120)
    erro("Campanha deve ter até 120 caracteres.");
  return { nome: texto(dados.nome === undefined ? "Nova sessão" : dados.nome, "Sessão"),
    campanha: String(dados.campanha || "").trim(),
    escudo: { personagens, em_cena: emCena.slice(), modo_combate: modoCombate,
      combate, historico: historico.slice(), ordem_manual: !!esc.ordem_manual },
    bibliotecas_ativas: bibliotecasAtivas,
    id: dados.id ? idSeguro(dados.id) : uuid() };
}
function sessaoParaDict(s) { return { versao: 3, ...clone(s) }; }
function novaSessao(nome, campanha) {
  return normalizarSessao({ nome: nome || "Nova sessão", campanha: campanha || "",
    escudo: {}, bibliotecas_ativas: null, id: uuid() });
}
function normalizarModelo(d) {
  if (!d || typeof d !== "object") erro("Modelo inválido.");
  return { ficha: normalizarFicha(d.ficha), descricao: descricaoValida(d.descricao || ""),
    id: d.id ? idSeguro(d.id) : uuid() };
}
function ordemIniciativa(sessao) {
  const porId = {};
  for (const r of sessao.escudo.personagens) porId[r.ficha.id] = r.ficha;
  return sessao.escudo.em_cena.slice().sort((a, b) => {
    const fa = porId[a], fb = porId[b];
    return (derivados(fb).velocidade - derivados(fa).velocidade) || (fb.DX - fa.DX);
  });
}
function sincronizarOrdem(sessao) {
  const e = sessao.escudo;
  if (!e.ordem_manual) {
    const atual = e.combate.ordem[e.combate.indice];
    e.combate.ordem = ordemIniciativa(sessao);
    e.combate.indice = e.combate.ordem.includes(atual) ? e.combate.ordem.indexOf(atual) : 0;
    if (!e.combate.ordem.length) e.combate.rodada = 1;
  } else {
    for (const id of e.em_cena) if (!e.combate.ordem.includes(id)) e.combate.ordem.push(id);
    e.combate.ordem = e.combate.ordem.filter(id => e.em_cena.includes(id));
    if (e.combate.indice >= e.combate.ordem.length) e.combate.indice = 0;
  }
}
function registrarRolagem(sessao, registro) {
  sessao.escudo.historico = [texto(registro, "Registro", 2000),
    ...sessao.escudo.historico].slice(0, 100);
}

/* ── Bibliotecas modulares ────────────────────────────────────────────── */
const RE_ID_BIB = /^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/;
function idBiblioteca(valor) {
  valor = String(valor || "").trim();
  if (!RE_ID_BIB.test(valor)) erro("ID de biblioteca inválido.");
  return valor;
}
function entradaItem(d, comId) {
  if (!d || typeof d !== "object") erro("Item de biblioteca deve ser um objeto.");
  const e = { nome: texto(d.nome, "Item"),
    peso: decimalFinito(d.peso === undefined ? 0 : d.peso, "Peso", 0),
    custo: decimalFinito(d.custo === undefined ? 0 : d.custo, "Custo", 0),
    quantidade: inteiro(d.quantidade === undefined ? 1 : d.quantidade, "Quantidade", 1),
    descricao: descricaoValida(d.descricao || "") };
  if (comId !== false) e.id = d.id ? idBiblioteca(d.id) : uuid();
  return e;
}
function entradaPericia(d, comId) {
  if (!d || typeof d !== "object") erro("Perícia de biblioteca deve ser um objeto.");
  const atributo = d.atributo || "DX", dificuldade = d.dificuldade || "Média";
  if (!BASES_PERICIA.includes(atributo) || !(dificuldade in DIFICULDADES))
    erro("Atributo ou dificuldade de perícia inválido.");
  const pontos = inteiro(d.pontos === undefined ? 1 : d.pontos, "Pontos da perícia", 1);
  if (pontos !== 1 && pontos !== 2 && pontos % 4) erro("Custos de perícia: 1, 2, 4, 8, 12, 16…");
  const e = { nome: texto(d.nome, "Perícia"), atributo, dificuldade, pontos,
    descricao: descricaoValida(d.descricao || "") };
  if (comId !== false) e.id = d.id ? idBiblioteca(d.id) : uuid();
  return e;
}
function entradaTraco(d, tipo, comId) {
  if (!d || typeof d !== "object") erro("Traço de biblioteca deve ser um objeto.");
  const pontos = inteiro(d.pontos, "Pontos do traço");
  if (tipo === "Vantagem" && pontos <= 0) erro("Vantagem exige pontos positivos.");
  if (tipo === "Desvantagem" && pontos >= 0) erro("Desvantagem exige pontos negativos.");
  const e = { nome: texto(d.nome, tipo), pontos, descricao: descricaoValida(d.descricao || "") };
  if (comId !== false) e.id = d.id ? idBiblioteca(d.id) : uuid();
  return e;
}
function entradaPacote(d) {
  if (!d || typeof d !== "object") erro("Pacote pronto deve ser um objeto.");
  const lista = (chave, fn) => {
    const bruto = d[chave] || [];
    if (!Array.isArray(bruto)) erro("Pacote: " + chave + " deve ser uma lista.");
    return bruto.map(x => fn(x, false));
  };
  const tracos = (d.tracos || []).map(bruto => {
    if (!bruto || typeof bruto !== "object") erro("Pacote: traço deve ser um objeto.");
    const tipo = bruto.tipo || (inteiro(bruto.pontos, "Pontos") > 0 ? "Vantagem" : "Desvantagem");
    if (!TIPOS_TRACO.includes(tipo)) erro("Pacote: tipo de traço inválido.");
    const base = entradaTraco(bruto,
      ["Vantagem", "Qualidade"].includes(tipo) ? "Vantagem" : "Desvantagem", false);
    return { ...base, tipo };
  });
  return { id: d.id ? idBiblioteca(d.id) : uuid(), nome: texto(d.nome, "Pacote"),
    descricao: descricaoValida(d.descricao || ""), tracos,
    pericias: lista("pericias", entradaPericia), itens: lista("itens", entradaItem) };
}
function entradaArma(d) {
  if (!d || typeof d !== "object") erro("Arma de biblioteca deve ser um objeto.");
  const bruto = clone(d); delete bruto.descricao; delete bruto.id;
  if (!("perfis" in bruto)) {
    bruto.perfis = [{ nome: bruto.perfil || "Ataque", dano: bruto.dano || "GeB",
      tipo_dano: bruto.tipo_dano || "cr",
      nh_manual: bruto.nh_manual === undefined ? 10 : bruto.nh_manual,
      aparar_mod: bruto.aparar_mod === undefined ? 0 : bruto.aparar_mod }];
  }
  for (const k of ["dano", "tipo_dano", "perfil", "nh_manual", "aparar_mod"]) delete bruto[k];
  const arma = normalizarArma(bruto);
  delete arma.id;
  arma.descricao = descricaoValida(d.descricao || "");
  arma.id = d.id ? idBiblioteca(d.id) : uuid();
  return arma;
}
function entradaArmadura(d) {
  if (!d || typeof d !== "object") erro("Armadura de biblioteca deve ser um objeto.");
  const bruto = clone(d); delete bruto.descricao; delete bruto.id;
  if ("rd" in bruto && !("rd_geral" in bruto)) bruto.rd_geral = bruto.rd;
  delete bruto.rd;
  if (bruto.rd_geral !== undefined && bruto.rd_geral !== null && !("protecoes" in bruto)) {
    bruto.protecoes = [];
    if (!bruto.cobertura) bruto.cobertura = "RD geral (corpo todo)";
  }
  const armadura = normalizarArmadura(bruto);
  delete armadura.id;
  armadura.descricao = descricaoValida(d.descricao || "");
  armadura.id = d.id ? idBiblioteca(d.id) : uuid();
  return armadura;
}
const NORMALIZADORES_BIB = { itens: d => entradaItem(d), pericias: d => entradaPericia(d),
  vantagens: d => entradaTraco(d, "Vantagem"), desvantagens: d => entradaTraco(d, "Desvantagem"),
  armas: entradaArma, armaduras: entradaArmadura, pacotes: entradaPacote };
function normalizarEntradaBib(categoria, dados) {
  if (!(categoria in NORMALIZADORES_BIB)) erro("Categoria de biblioteca desconhecida.");
  return NORMALIZADORES_BIB[categoria](clone(dados));
}
function normalizarBiblioteca(dados) {
  if (!dados || typeof dados !== "object") erro("Biblioteca deve ser um objeto JSON.");
  let d = dados;
  if (d.formato === "escudo-biblioteca") {
    if (d.versao !== 1) erro("Versão de biblioteca não suportada: " + d.versao + ".");
    d = d.biblioteca;
    if (!d || typeof d !== "object") erro("Arquivo de biblioteca sem o pacote.");
  }
  const b = { nome: texto(d.nome === undefined ? "Nova biblioteca" : d.nome, "Biblioteca"),
    descricao: descricaoValida(d.descricao || ""),
    autor: String(d.autor || "").trim().slice(0, 120),
    versao: String(d.versao || "1.0").trim().slice(0, 30) || "1.0",
    ativa: d.ativa === undefined ? true : booleano(d.ativa, "Ativa"),
    id: d.id ? idBiblioteca(d.id) : uuid() };
  for (const categoria of CATEGORIAS_BIB) {
    const bruto = d[categoria] === undefined ? [] : d[categoria];
    if (!Array.isArray(bruto)) erro(ROTULOS_BIB[categoria] + ": lista inválida.");
    b[categoria] = bruto.map(e => normalizarEntradaBib(categoria, e));
    if (new Set(b[categoria].map(e => e.id)).size !== b[categoria].length)
      erro(ROTULOS_BIB[categoria] + ": ids duplicados.");
  }
  return b;
}
function bibliotecaParaDict(b) {
  return { formato: "escudo-biblioteca", versao: 1, biblioteca: clone(b) };
}
function resumoBiblioteca(b) {
  const partes = CATEGORIAS_BIB.filter(c => b[c].length)
    .map(c => b[c].length + " " + ROTULOS_BIB[c].toLowerCase());
  return partes.join(" · ") || "vazia";
}
function inserirNaFicha(f, categoria, entrada) {
  if (categoria === "pericias") {
    if (f.pericias.some(p => p.nome.toLowerCase() === entrada.nome.toLowerCase()))
      erro("A ficha já tem a perícia “" + entrada.nome + "”.");
    const p = normalizarPericia({ nome: entrada.nome, atributo: entrada.atributo,
      dificuldade: entrada.dificuldade, pontos: entrada.pontos,
      descricao: entrada.descricao || "" });
    f.pericias.push(p); return p;
  }
  if (categoria === "vantagens" || categoria === "desvantagens") {
    const t = normalizarTraco({ nome: entrada.nome,
      tipo: categoria === "vantagens" ? "Vantagem" : "Desvantagem",
      pontos: entrada.pontos, descricao: entrada.descricao || "" });
    f.tracos.push(t); return t;
  }
  if (categoria === "itens") {
    const i = normalizarItem({ nome: entrada.nome, peso: entrada.peso,
      custo: entrada.custo, quantidade: entrada.quantidade || 1 });
    f.inventario.push(i); return i;
  }
  if (categoria === "armas" || categoria === "armaduras") {
    const bruto = clone(entrada); delete bruto.descricao; delete bruto.id;
    const obj = categoria === "armas" ? normalizarArma(bruto) : normalizarArmadura(bruto);
    f[categoria].push(obj); return obj;
  }
  erro("Categoria não inserível diretamente; use aplicarPacote.");
}
function aplicarPacote(f, pacote) {
  const candidato = copiarFicha(f);
  const resumo = { tracos: 0, pericias: 0, itens: 0, ignoradas: [] };
  for (const bruto of pacote.tracos || []) {
    candidato.tracos.push(normalizarTraco({ nome: bruto.nome, tipo: bruto.tipo,
      pontos: bruto.pontos, descricao: bruto.descricao || "" }));
    resumo.tracos++;
  }
  for (const bruto of pacote.pericias || []) {
    if (candidato.pericias.some(p => p.nome.toLowerCase() === bruto.nome.toLowerCase())) {
      resumo.ignoradas.push(bruto.nome); continue;
    }
    candidato.pericias.push(normalizarPericia({ nome: bruto.nome, atributo: bruto.atributo,
      dificuldade: bruto.dificuldade, pontos: bruto.pontos, descricao: bruto.descricao || "" }));
    resumo.pericias++;
  }
  for (const bruto of pacote.itens || []) {
    candidato.inventario.push(normalizarItem({ nome: bruto.nome, peso: bruto.peso,
      custo: bruto.custo, quantidade: bruto.quantidade || 1 }));
    resumo.itens++;
  }
  const validado = normalizarFicha(candidato);
  f.tracos = validado.tracos; f.pericias = validado.pericias; f.inventario = validado.inventario;
  resumo.avisos = derivados(f).avisos;
  return resumo;
}
function catalogo(bibliotecas, categoria, busca) {
  const termo = String(busca || "").trim().toLowerCase();
  const resultado = [];
  for (const biblioteca of bibliotecas)
    for (const entrada of biblioteca[categoria] || [])
      if (!termo || (entrada.nome + " " + (entrada.descricao || "")).toLowerCase().includes(termo))
        resultado.push({ biblioteca, entrada });
  return resultado;
}

/* ── Intercâmbio (exportar/importar) ──────────────────────────────────── */
function nomeArquivo(nome, extensao) {
  const limpo = String(nome).normalize("NFKD").replace(/[̀-ͯ]/g, "")
    .replace(/[^A-Za-z0-9]+/g, "-").replace(/^-+|-+$/g, "").toLowerCase() || "ficha";
  return limpo + "." + (extensao || "json");
}
function agoraISO() { return new Date().toISOString().slice(0, 19); }
function exportarFicha(f, origem) {
  return { formato: "escudo-ficha", versao: 1, exportado_em: agoraISO(),
    origem: origem || "", ficha: clone(normalizarFicha(f)) };
}
function exportarPacote(fichas, origem) {
  return { formato: "escudo-pacote-fichas", versao: 1, exportado_em: agoraISO(),
    origem: origem || "", fichas: fichas.map(f => clone(normalizarFicha(f))) };
}
function exportarMesa(sessao, modelos, bibliotecas) {
  const referenciados = new Set(sessao.escudo.personagens
    .map(r => r.origem_modelo).filter(Boolean));
  const ligados = (modelos || []).filter(m => referenciados.has(m.id));
  const ativas = sessao.bibliotecas_ativas;
  const ligadas = (bibliotecas || []).filter(b =>
    ativas === null ? b.ativa : ativas.includes(b.id));
  return { formato: "escudo-mesa", versao: 1, exportado_em: agoraISO(),
    sessao: sessaoParaDict(normalizarSessao(sessao)),
    modelos: ligados.map(m => clone(normalizarModelo(m))),
    bibliotecas: ligadas.map(b => clone(normalizarBiblioteca(b))) };
}
function lerJSON(textoOuDict) {
  if (typeof textoOuDict === "string") {
    try { return JSON.parse(textoOuDict); }
    catch (e) { erro("Arquivo corrompido: não é um JSON válido."); }
  }
  return textoOuDict;
}
function fichaDe(dados) {
  try { return normalizarFicha(dados); }
  catch (e) { erro("Ficha inválida: " + e.message); }
}
function lerDocumento(textoOuDict) {
  const dados = lerJSON(textoOuDict);
  if (Array.isArray(dados)) {
    if (!dados.length) erro("Arquivo sem nenhuma ficha.");
    return dados.map(d => fichaDe(d && d.ficha ? d.ficha : d));
  }
  if (!dados || typeof dados !== "object")
    erro("Arquivo não reconhecido como ficha do Escudo do Mestre.");
  if (dados.formato === "escudo-ficha") return [fichaDe(dados.ficha)];
  if (dados.formato === "escudo-pacote-fichas") {
    if (!Array.isArray(dados.fichas) || !dados.fichas.length) erro("Pacote sem fichas.");
    return dados.fichas.map(fichaDe);
  }
  const fichas = [];
  const escudo = dados.escudo || {};
  for (const registro of (escudo.personagens || []))
    if (registro && registro.ficha) fichas.push(fichaDe(registro.ficha));
  if (dados.sessao && dados.sessao.escudo)
    for (const registro of (dados.sessao.escudo.personagens || []))
      if (registro && registro.ficha) fichas.push(fichaDe(registro.ficha));
  for (const modelo of (Array.isArray(dados.modelos) ? dados.modelos : []))
    if (modelo && modelo.ficha) fichas.push(fichaDe(modelo.ficha));
  if (dados.ficha) fichas.push(fichaDe(dados.ficha));
  if (fichas.length) return fichas;
  if ("nome" in dados && ["ST", "DX", "pericias", "atributos"].some(k => k in dados))
    return [fichaDe(dados)];
  erro("Arquivo não reconhecido: não é ficha, pacote nem sessão do Escudo do Mestre.");
}
function previaMesa(sessao, exportadoEm) {
  const e = sessao.escudo;
  return { nome: sessao.nome, campanha: sessao.campanha,
    personagens: e.personagens.length, cena: e.em_cena.length,
    exportado_em: exportadoEm || "",
    resumo: sessao.nome + (sessao.campanha ? " · " + sessao.campanha : "") +
      " · " + e.personagens.length + " fichas · " + e.em_cena.length + " em cena" +
      (exportadoEm ? " · exportada em " + exportadoEm : "") };
}
function lerMesaCompleta(textoOuDict) {
  let dados = lerJSON(textoOuDict);
  if (!dados || typeof dados !== "object" || Array.isArray(dados))
    erro("Arquivo não reconhecido como mesa do Escudo do Mestre.");
  let exportadoEm = "", modelosBrutos = [], bibliotecasBrutas = [];
  if (dados.formato === "escudo-mesa") {
    exportadoEm = String(dados.exportado_em || "");
    modelosBrutos = dados.modelos || [];
    bibliotecasBrutas = dados.bibliotecas || [];
    dados = dados.sessao;
    if (!dados || typeof dados !== "object") erro("Mesa inválida: falta a sessão no arquivo.");
  }
  if (![2, 3].includes(dados.versao) || !dados.escudo ||
      !Array.isArray(dados.escudo.personagens))
    erro("Arquivo não reconhecido como mesa do Escudo do Mestre: " +
      "esperado formato de sessão versão 2 ou 3.");
  try {
    const sessao = normalizarSessao(dados);
    const modelos = modelosBrutos.map(normalizarModelo);
    const bibliotecas = bibliotecasBrutas.map(normalizarBiblioteca);
    return { sessao, modelos, previa: previaMesa(sessao, exportadoEm), bibliotecas };
  } catch (e) {
    erro("Arquivo não reconhecido como mesa do Escudo do Mestre: " + e.message);
  }
}
function lerBiblioteca(textoOuDict) {
  const dados = lerJSON(textoOuDict);
  try { return normalizarBiblioteca(dados); }
  catch (e) { erro("Arquivo não reconhecido como biblioteca do Escudo: " + e.message); }
}
function resolverDuplicados(novas, existentes, estrategia) {
  estrategia = estrategia || "manter";
  const nomes = new Map(existentes.map(f => [f.nome.toLowerCase(), f]));
  const aceitas = [], substituidas = [];
  for (const ficha of novas) {
    const chave = ficha.nome.toLowerCase();
    if (!nomes.has(chave)) { aceitas.push(ficha); nomes.set(chave, ficha); }
    else if (estrategia === "cancelar") continue;
    else if (estrategia === "substituir") {
      substituidas.push(nomes.get(chave)); aceitas.push(ficha); nomes.set(chave, ficha);
    } else {
      let n = 2;
      while (nomes.has((ficha.nome + " (" + n + ")").toLowerCase())) n++;
      const copia = copiarFicha(ficha);
      copia.nome = ficha.nome + " (" + n + ")";
      aceitas.push(copia); nomes.set(copia.nome.toLowerCase(), copia);
    }
  }
  return { aceitas, substituidas };
}

const api = { VERSAO_APP, ATRIBUTOS, BASES_PERICIA, DIFICULDADES, CARGAS, TIPOS_TRACO,
  PRESETS_PONTOS, TIPOS_DANO, NOMES_DANO, CATEGORIAS_ARMA, LOCAIS, COBERTURAS,
  EQUIPES, ESTADOS, CATEGORIAS_BIB, ROTULOS_BIB,
  clone, uuid, inteiro, decimalFinito, texto, descricaoValida,
  limiteDesvantagensPadrao, nivelPoder, danoBasico, custoPericia, relativoPericia,
  atributoValor, nhPericia, lerDados, formatarDados, ehDanoST, expressaoDano, rolarDano,
  nhPerfil, normalizarPerfil, normalizarArma, normalizarProtecao, valorProtecao,
  notacaoProtecao, lerProtecao, normalizarArmadura, camadasProtecao, rdNoLocal, rdMedia,
  ataquesBasicos, validarRetrato, iniciais, normalizarPericia, normalizarTraco,
  normalizarItem, normalizarFicha, derivados, novaFicha, ajustarPontosIniciais,
  alterarCampo, copiarFicha, avaliarTeste, rolar3d6, multiplicadorLocal, calcularDano,
  defesasDisponiveis, normalizarRegistro, normalizarSessao, sessaoParaDict, novaSessao,
  normalizarModelo, ordemIniciativa, sincronizarOrdem, registrarRolagem,
  idBiblioteca, normalizarEntradaBib, normalizarBiblioteca, bibliotecaParaDict,
  resumoBiblioteca, inserirNaFicha, aplicarPacote, catalogo,
  nomeArquivo, exportarFicha, exportarPacote, exportarMesa, lerDocumento,
  previaMesa, lerMesaCompleta, lerBiblioteca, resolverDuplicados };

if (typeof module !== "undefined" && module.exports) module.exports = api;
global.EscudoRegras = api;
})(typeof window !== "undefined" ? window : globalThis);
