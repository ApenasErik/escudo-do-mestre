"""Bibliotecas modulares de campanha: pacotes de conteúdo reutilizável.

Cada biblioteca é um JSON próprio, versionado, no formato
``escudo-biblioteca`` v1::

    {"formato": "escudo-biblioteca", "versao": 1,
     "biblioteca": {"id": "...", "nome": "...", "descricao": "...",
                    "autor": "...", "versao": "1.0", "ativa": true,
                    "itens": [...], "pericias": [...],
                    "vantagens": [...], "desvantagens": [...],
                    "pacotes": [...]}}

Entradas por categoria:
- item:        nome, peso (kg), custo ($), quantidade, descricao
- pericia:     nome, atributo, dificuldade, pontos, descricao
- vantagem:    nome, pontos (>0), descricao
- desvantagem: nome, pontos (<0), descricao
- pacote:      nome, descricao, tracos[], pericias[], itens[]
               (listas de entradas simples, sem id próprio)
- arma:        nome, categoria, peso, custo, alcance, maos, acc/cdt/rcl,
               perfis[{nome, dano, tipo_dano, nh_manual, aparar_mod}], descricao
               (dano: GdP/GeB± acompanha ST; dados fixos como 2d+2 também)
- armadura:    nome, peso, custo, camada, cobertura, rd_geral (proteção
               uniforme sem peça) ou protecoes[{local, rd, ...}], descricao

As bibliotecas vivem separadas das mesas (dados/bibliotecas/<id>.json).
A ativação é por mesa: ``Sessao.bibliotecas_ativas`` guarda os ids ativos
naquela campanha; ``ativa`` na biblioteca é o padrão para mesas novas e
para quando nenhuma mesa está aberta. Sem biblioteca nenhuma o programa
funciona como antes.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from uuid import uuid4

from .modelo import (BASES_PERICIA, DIFICULDADES, Item, Pericia, Traco,
                     decimal_finito, descricao_valida, inteiro, texto)
import re

_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$')


def id_biblioteca(valor):
    """Id de biblioteca/entrada: slug seguro p/ nome de arquivo, ou UUID."""
    valor = str(valor or '').strip()
    if not _ID_RE.match(valor):
        raise ValueError('ID de biblioteca inválido.')
    return valor

FORMATO = "escudo-biblioteca"
VERSAO = 1
CATEGORIAS = ("itens", "pericias", "vantagens", "desvantagens", "armas", "armaduras", "pacotes")
ROTULOS = {"itens": "Itens", "pericias": "Perícias", "vantagens": "Vantagens",
           "desvantagens": "Desvantagens", "armas": "Armas",
           "armaduras": "Armaduras", "pacotes": "Pacotes prontos"}


def _id(valor=None):
    return id_biblioteca(valor) if valor else str(uuid4())


def _entrada_item(dados, *, com_id=True):
    if not isinstance(dados, dict):
        raise ValueError("Item de biblioteca deve ser um objeto.")
    entrada = {"nome": texto(dados.get("nome"), "Item"),
               "peso": decimal_finito(dados.get("peso", 0), "Peso", 0),
               "custo": decimal_finito(dados.get("custo", 0), "Custo", 0),
               "quantidade": inteiro(dados.get("quantidade", 1), "Quantidade", 1),
               "descricao": descricao_valida(dados.get("descricao", ""))}
    if com_id:
        entrada["id"] = _id(dados.get("id"))
    return entrada


def _entrada_pericia(dados, *, com_id=True):
    if not isinstance(dados, dict):
        raise ValueError("Perícia de biblioteca deve ser um objeto.")
    atributo, dificuldade = dados.get("atributo", "DX"), dados.get("dificuldade", "Média")
    if atributo not in BASES_PERICIA or dificuldade not in DIFICULDADES:
        raise ValueError("Atributo ou dificuldade de perícia inválido.")
    pontos = inteiro(dados.get("pontos", 1), "Pontos da perícia", 1)
    if pontos not in (1, 2) and pontos % 4:
        raise ValueError("Custos de perícia: 1, 2, 4, 8, 12, 16…")
    entrada = {"nome": texto(dados.get("nome"), "Perícia"), "atributo": atributo,
               "dificuldade": dificuldade, "pontos": pontos,
               "descricao": descricao_valida(dados.get("descricao", ""))}
    if com_id:
        entrada["id"] = _id(dados.get("id"))
    return entrada


def _entrada_traco(dados, tipo, *, com_id=True):
    if not isinstance(dados, dict):
        raise ValueError("Traço de biblioteca deve ser um objeto.")
    pontos = inteiro(dados.get("pontos"), "Pontos do traço")
    if tipo == "Vantagem" and pontos <= 0:
        raise ValueError("Vantagem exige pontos positivos.")
    if tipo == "Desvantagem" and pontos >= 0:
        raise ValueError("Desvantagem exige pontos negativos.")
    entrada = {"nome": texto(dados.get("nome"), tipo), "pontos": pontos,
               "descricao": descricao_valida(dados.get("descricao", ""))}
    if com_id:
        entrada["id"] = _id(dados.get("id"))
    return entrada


def _entrada_pacote(dados):
    if not isinstance(dados, dict):
        raise ValueError("Pacote pronto deve ser um objeto.")
    def lista(chave, normalizar):
        bruto = dados.get(chave, [])
        if not isinstance(bruto, list):
            raise ValueError(f"Pacote: {chave} deve ser uma lista.")
        return [normalizar(x, com_id=False) for x in bruto]
    tracos = []
    for bruto in dados.get("tracos", []):
        if not isinstance(bruto, dict):
            raise ValueError("Pacote: traço deve ser um objeto.")
        tipo = bruto.get("tipo") or ("Vantagem" if inteiro(bruto.get("pontos"), "Pontos") > 0
                                     else "Desvantagem")
        if tipo not in ("Vantagem", "Qualidade", "Desvantagem", "Peculiaridade"):
            raise ValueError("Pacote: tipo de traço inválido.")
        base = _entrada_traco(bruto, "Vantagem" if tipo in ("Vantagem", "Qualidade")
                              else "Desvantagem", com_id=False)
        tracos.append({**base, "tipo": tipo})
    return {"id": _id(dados.get("id")), "nome": texto(dados.get("nome"), "Pacote"),
            "descricao": descricao_valida(dados.get("descricao", "")),
            "tracos": tracos,
            "pericias": lista("pericias", _entrada_pericia),
            "itens": lista("itens", _entrada_item)}


def _entrada_arma(dados, *, com_id=True):
    if not isinstance(dados, dict):
        raise ValueError("Arma de biblioteca deve ser um objeto.")
    from dataclasses import asdict as _asdict
    from .equipamentos import Arma
    bruto = {k: deepcopy(v) for k, v in dados.items()
             if k not in ("descricao", "id")}
    # Atalho de entrada simples: dano/tipo_dano no topo viram um perfil.
    if "perfis" not in bruto:
        bruto["perfis"] = [{"nome": bruto.pop("perfil", "Ataque"),
                            "dano": bruto.pop("dano", "GeB"),
                            "tipo_dano": bruto.pop("tipo_dano", "cr"),
                            "nh_manual": bruto.pop("nh_manual", 10),
                            "aparar_mod": bruto.pop("aparar_mod", 0)}]
    else:
        for chave in ("dano", "tipo_dano", "perfil", "nh_manual", "aparar_mod"):
            bruto.pop(chave, None)
    arma = Arma.from_dict(bruto)  # valida dano, categoria, mãos etc.
    entrada = _asdict(arma)
    entrada.pop("id", None)
    entrada["descricao"] = descricao_valida(dados.get("descricao", ""))
    if com_id:
        entrada["id"] = _id(dados.get("id"))
    return entrada


def _entrada_armadura(dados, *, com_id=True):
    if not isinstance(dados, dict):
        raise ValueError("Armadura de biblioteca deve ser um objeto.")
    from dataclasses import asdict as _asdict
    from .equipamentos import Armadura
    bruto = {k: deepcopy(v) for k, v in dados.items()
             if k not in ("descricao", "id")}
    # Atalho: rd no topo = RD geral (corpo todo), sem peça.
    if "rd" in bruto and "rd_geral" not in bruto:
        bruto["rd_geral"] = bruto.pop("rd")
    else:
        bruto.pop("rd", None)
    if bruto.get("rd_geral") is not None and "protecoes" not in bruto:
        bruto["protecoes"] = []
        bruto.setdefault("cobertura", "RD geral (corpo todo)")
    armadura = Armadura.from_dict(bruto)
    entrada = _asdict(armadura)
    entrada.pop("id", None)
    entrada["descricao"] = descricao_valida(dados.get("descricao", ""))
    if com_id:
        entrada["id"] = _id(dados.get("id"))
    return entrada


_NORMALIZADORES = {
    "itens": _entrada_item,
    "pericias": _entrada_pericia,
    "vantagens": lambda d: _entrada_traco(d, "Vantagem"),
    "desvantagens": lambda d: _entrada_traco(d, "Desvantagem"),
    "armas": _entrada_arma,
    "armaduras": _entrada_armadura,
    "pacotes": _entrada_pacote,
}


def normalizar_entrada(categoria, dados):
    if categoria not in _NORMALIZADORES:
        raise ValueError("Categoria de biblioteca desconhecida.")
    return _NORMALIZADORES[categoria](deepcopy(dados))


@dataclass
class BibliotecaCampanha:
    nome: str = "Nova biblioteca"
    descricao: str = ""
    autor: str = ""
    versao: str = "1.0"
    ativa: bool = True  # padrão p/ mesas novas e sem mesa aberta
    itens: list = field(default_factory=list)
    pericias: list = field(default_factory=list)
    vantagens: list = field(default_factory=list)
    desvantagens: list = field(default_factory=list)
    armas: list = field(default_factory=list)
    armaduras: list = field(default_factory=list)
    pacotes: list = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        self.id = id_biblioteca(self.id)
        self.nome = texto(self.nome, "Biblioteca")
        self.descricao = descricao_valida(self.descricao)
        self.autor = str(self.autor or "").strip()[:120]
        self.versao = str(self.versao or "1.0").strip()[:30] or "1.0"
        if not isinstance(self.ativa, bool):
            raise ValueError("Ativa deve ser verdadeiro ou falso.")
        for categoria in CATEGORIAS:
            bruto = getattr(self, categoria)
            if not isinstance(bruto, list):
                raise ValueError(f"{ROTULOS[categoria]}: lista inválida.")
            entradas = [normalizar_entrada(categoria, e) for e in bruto]
            if len({e["id"] for e in entradas}) != len(entradas):
                raise ValueError(f"{ROTULOS[categoria]}: ids duplicados.")
            setattr(self, categoria, entradas)

    @property
    def total_entradas(self):
        return sum(len(getattr(self, c)) for c in CATEGORIAS)

    def resumo(self):
        partes = [f"{len(getattr(self, c))} {ROTULOS[c].casefold()}"
                  for c in CATEGORIAS if getattr(self, c)]
        return " · ".join(partes) or "vazia"

    def obter(self, categoria, ident):
        for entrada in getattr(self, categoria):
            if entrada["id"] == ident:
                return entrada
        raise ValueError("Entrada não encontrada nesta biblioteca.")

    def adicionar(self, categoria, dados):
        entrada = normalizar_entrada(categoria, dados)
        getattr(self, categoria).append(entrada)
        return entrada

    def atualizar(self, categoria, ident, dados):
        entrada = normalizar_entrada(categoria, {**dados, "id": ident})
        lista = getattr(self, categoria)
        for pos, atual in enumerate(lista):
            if atual["id"] == ident:
                lista[pos] = entrada
                return entrada
        raise ValueError("Entrada não encontrada nesta biblioteca.")

    def remover(self, categoria, ident):
        lista = getattr(self, categoria)
        entrada = self.obter(categoria, ident)
        lista.remove(entrada)
        return entrada

    def to_dict(self):
        return {"formato": FORMATO, "versao": VERSAO, "biblioteca": asdict(self)}

    @classmethod
    def from_dict(cls, dados):
        if not isinstance(dados, dict):
            raise ValueError("Biblioteca deve ser um objeto JSON.")
        if dados.get("formato") == FORMATO:
            if dados.get("versao") != VERSAO:
                raise ValueError(f"Versão de biblioteca não suportada: {dados.get('versao')}.")
            dados = dados.get("biblioteca")
            if not isinstance(dados, dict):
                raise ValueError("Arquivo de biblioteca sem o pacote.")
        conhecidos = {f for f in cls.__dataclass_fields__}
        return cls(**{k: deepcopy(v) for k, v in dados.items() if k in conhecidos})


def ler_biblioteca(texto_ou_dict):
    """Aceita envelope escudo-biblioteca ou o pacote cru. Erro claro."""
    import json
    if isinstance(texto_ou_dict, (str, bytes)):
        try:
            dados = json.loads(texto_ou_dict)
        except (ValueError, UnicodeDecodeError):
            raise ValueError("Arquivo corrompido: não é um JSON válido.") from None
    else:
        dados = texto_ou_dict
    try:
        return BibliotecaCampanha.from_dict(dados)
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError(f"Arquivo não reconhecido como biblioteca do Escudo: {exc}") from None


# ── Uso na ficha ─────────────────────────────────────────────────────────────
def inserir_na_ficha(ficha, categoria, entrada):
    """Insere uma entrada do catálogo já preenchida; devolve o objeto criado."""
    if categoria == "pericias":
        if any(p.nome.casefold() == entrada["nome"].casefold() for p in ficha.pericias):
            raise ValueError(f"A ficha já tem a perícia “{entrada['nome']}”.")
        pericia = Pericia(entrada["nome"], entrada["atributo"], entrada["dificuldade"],
                          entrada["pontos"], descricao=entrada.get("descricao", ""))
        ficha.pericias.append(pericia)
        return pericia
    if categoria in ("vantagens", "desvantagens"):
        tipo = "Vantagem" if categoria == "vantagens" else "Desvantagem"
        traco = Traco(entrada["nome"], tipo, entrada["pontos"],
                      descricao=entrada.get("descricao", ""))
        ficha.tracos.append(traco)
        return traco
    if categoria == "itens":
        item = Item(entrada["nome"], entrada["peso"], entrada["custo"],
                    entrada.get("quantidade", 1))
        ficha.inventario.append(item)
        return item
    if categoria == "armas":
        from .equipamentos import Arma
        bruto = {k: deepcopy(v) for k, v in entrada.items()
                 if k not in ("descricao", "id")}
        arma = Arma.from_dict(bruto)  # id novo: editável sem tocar o catálogo
        ficha.armas.append(arma)
        return arma
    if categoria == "armaduras":
        from .equipamentos import Armadura
        bruto = {k: deepcopy(v) for k, v in entrada.items()
                 if k not in ("descricao", "id")}
        armadura = Armadura.from_dict(bruto)
        ficha.armaduras.append(armadura)
        return armadura
    raise ValueError("Categoria não inserível diretamente; use aplicar_pacote.")


def aplicar_pacote(ficha, pacote):
    """Aplica um pacote pronto de uma vez, sem duplicar perícia já existente.

    Valida numa cópia antes: se algo falhar, a ficha fica intacta. Pontos
    iniciais não mudam; estouros viram aviso (ficha.avisos_pontos), como no
    resto do editor.
    """
    from .sessoes import copiar_ficha
    candidato = copiar_ficha(ficha)
    resumo = {"tracos": 0, "pericias": 0, "itens": 0, "ignoradas": []}
    for bruto in pacote.get("tracos", []):
        candidato.tracos.append(Traco(bruto["nome"], bruto["tipo"], bruto["pontos"],
                                      descricao=bruto.get("descricao", "")))
        resumo["tracos"] += 1
    for bruto in pacote.get("pericias", []):
        if any(p.nome.casefold() == bruto["nome"].casefold() for p in candidato.pericias):
            resumo["ignoradas"].append(bruto["nome"])
            continue
        candidato.pericias.append(Pericia(bruto["nome"], bruto["atributo"],
                                          bruto["dificuldade"], bruto["pontos"],
                                          descricao=bruto.get("descricao", "")))
        resumo["pericias"] += 1
    for bruto in pacote.get("itens", []):
        candidato.inventario.append(Item(bruto["nome"], bruto["peso"], bruto["custo"],
                                         bruto.get("quantidade", 1)))
        resumo["itens"] += 1
    # Revalida a ficha inteira antes de tocar na original.
    from .modelo import PersonagemGURPS
    PersonagemGURPS.from_dict(candidato.to_dict())
    ficha.tracos, ficha.pericias, ficha.inventario = (
        candidato.tracos, candidato.pericias, candidato.inventario)
    resumo["avisos"] = ficha.avisos_pontos
    return resumo


def catalogo(bibliotecas, categoria, busca=""):
    """Entradas das bibliotecas dadas, com a origem, filtradas pela busca."""
    termo = (busca or "").strip().casefold()
    resultado = []
    for biblioteca in bibliotecas:
        for entrada in getattr(biblioteca, categoria):
            if termo and termo not in (entrada["nome"] + " " +
                                       entrada.get("descricao", "")).casefold():
                continue
            resultado.append((biblioteca, entrada))
    return resultado


# ── Biblioteca básica inicial ────────────────────────────────────────────────
def biblioteca_basica():
    """Exemplo funcional enxuto (DDCA/GURPS), descrições próprias e curtas.

    Vem ativa e pode ser desativada ou removida como qualquer outra;
    removida, não volta sozinha.
    """
    return BibliotecaCampanha(
        id="biblioteca-basica-ddca",
        nome="Biblioteca básica DDCA/GURPS",
        descricao="Itens de campo, perícias comuns, traços frequentes e pacotes "
                  "de arquétipo para agentes do Departamento de Coisas Anormais. "
                  "Edite, desative ou remova à vontade.",
        autor="Escudo do Mestre", versao="1.0", ativa=True,
        itens=[
            {"nome": "Lanterna tática", "peso": 0.3, "custo": 40,
             "descricao": "Feixe forte e curto; aguenta queda e chuva."},
            {"nome": "Kit de coleta de evidências", "peso": 1.5, "custo": 120,
             "descricao": "Luvas, sacos numerados, pinças, fita e etiquetas."},
            {"nome": "Rádio comunicador", "peso": 0.5, "custo": 150,
             "descricao": "Alcance urbano; canal cifrado da equipe."},
            {"nome": "Mochila de campo", "peso": 1.0, "custo": 80,
             "descricao": "Compartimentos para equipamento e amostras."},
            {"nome": "Kit de primeiros socorros", "peso": 1.0, "custo": 50,
             "descricao": "Curativos, antisséptico e material de imobilização."},
            {"nome": "Gravador digital", "peso": 0.1, "custo": 60,
             "descricao": "Registra depoimentos e sons do local."},
            {"nome": "Corda de escalada (15 m)", "peso": 2.5, "custo": 90,
             "descricao": "Para descidas, resgates e amarrações."},
            {"nome": "Cantil (1 L)", "peso": 1.1, "custo": 15,
             "descricao": "Água para uma noite de campo."},
        ],
        pericias=[
            {"nome": "Investigação", "atributo": "IQ", "dificuldade": "Média",
             "pontos": 4, "descricao": "Coletar e cruzar pistas de um caso."},
            {"nome": "Observação", "atributo": "Percepção", "dificuldade": "Média",
             "pontos": 4, "descricao": "Notar detalhes e vigiar sem ser visto."},
            {"nome": "Ocultismo", "atributo": "IQ", "dificuldade": "Média",
             "pontos": 2, "descricao": "Lendas, rituais e simbologia anômala."},
            {"nome": "Primeiros Socorros", "atributo": "IQ", "dificuldade": "Fácil",
             "pontos": 2, "descricao": "Estabilizar feridos até ajuda chegar."},
            {"nome": "Furtividade", "atributo": "DX", "dificuldade": "Média",
             "pontos": 4, "descricao": "Mover-se sem chamar atenção."},
            {"nome": "Interrogatório", "atributo": "IQ", "dificuldade": "Média",
             "pontos": 2, "descricao": "Extrair o que a testemunha sabe."},
            {"nome": "Condução (automóvel)", "atributo": "DX", "dificuldade": "Média",
             "pontos": 2, "descricao": "Dirigir sob pressão."},
            {"nome": "Briga", "atributo": "DX", "dificuldade": "Fácil",
             "pontos": 2, "descricao": "Socos, chutes e agarrões sem técnica formal."},
        ],
        vantagens=[
            {"nome": "Patrono (DDCA)", "pontos": 15,
             "descricao": "O Departamento fornece apoio, cobertura e recursos."},
            {"nome": "Contatos na polícia local", "pontos": 5,
             "descricao": "Alguém dentro da corporação que repassa informações."},
            {"nome": "Sorte", "pontos": 15,
             "descricao": "Uma vez por hora de jogo, refaça uma rolagem ruim."},
            {"nome": "Reflexos em Combate", "pontos": 15,
             "descricao": "Reage primeiro e se defende melhor sob surpresa."},
            {"nome": "Memória Eidética", "pontos": 5,
             "descricao": "Lembra detalhes vistos uma única vez."},
        ],
        desvantagens=[
            {"nome": "Dever (DDCA)", "pontos": -10,
             "descricao": "Ordens do Departamento vêm antes da vida pessoal."},
            {"nome": "Segredo (trabalho real)", "pontos": -10,
             "descricao": "Se a verdade vazar, a carreira e a cobertura acabam."},
            {"nome": "Curiosidade", "pontos": -5,
             "descricao": "Precisa investigar o que não devia."},
            {"nome": "Insônia", "pontos": -10,
             "descricao": "Noites mal dormidas cobram preço em campo."},
            {"nome": "Fobia (escuridão)", "pontos": -10,
             "descricao": "O escuro total trava; luz fraca incomoda."},
        ],
        armas=[
            {"nome": "Cassetete retrátil", "categoria": "Corpo a corpo",
             "peso": 0.5, "custo": 40, "alcance": "C", "maos": 1,
             "perfis": [{"nome": "Golpe", "dano": "GeB", "tipo_dano": "cr",
                         "nh_manual": 10, "aparar_mod": 0}],
             "descricao": "Contenção discreta; cabe no bolso do casaco."},
            {"nome": "Faca de campo", "categoria": "Corpo a corpo",
             "peso": 0.3, "custo": 60, "alcance": "C", "maos": 1,
             "perfis": [{"nome": "Corte", "dano": "GdP-1", "tipo_dano": "cut",
                         "nh_manual": 10, "aparar_mod": -1},
                        {"nome": "Ponta", "dano": "GdP", "tipo_dano": "imp",
                         "nh_manual": 10, "aparar_mod": -1}],
             "descricao": "Ferramenta e último recurso."},
            {"nome": "Pistola de serviço", "categoria": "Arma de fogo",
             "peso": 1.0, "custo": 600, "alcance": "150", "maos": 1,
             "acc": 2, "cdt": 3, "rcl": 2,
             "perfis": [{"nome": "Tiro", "dano": "2d+2", "tipo_dano": "pi",
                         "nh_manual": 10, "aparar_mod": None}],
             "descricao": "Arma padrão de agente autorizado."},
            {"nome": "Espingarda de contenção", "categoria": "Arma de fogo",
             "peso": 3.5, "custo": 500, "alcance": "40", "maos": 2,
             "acc": 3, "cdt": 2, "rcl": 1,
             "perfis": [{"nome": "Tiro", "dano": "1d+1", "tipo_dano": "pi",
                         "nh_manual": 10, "aparar_mod": None}],
             "descricao": "Munição de impacto para conter sem matar."},
        ],
        armaduras=[
            {"nome": "Colete balístico leve", "peso": 4.0, "custo": 400,
             "cobertura": "Só torso",
             "protecoes": [{"local": "Tronco", "rd": 8, "rd_secundaria": 2,
                            "tipos_secundarios": ["cr"], "flexivel": True}],
             "descricao": "Para sob o casaco; fraco contra impacto direto."},
            {"nome": "Jaqueta reforçada", "peso": 3.0, "custo": 250,
             "cobertura": "Torso, virilha, braços e pernas",
             "protecoes": [{"local": "Tronco", "rd": 2, "flexivel": True}],
             "descricao": "Tecido técnico com placas leves."},
            {"nome": "Traje de contenção (RD geral)", "peso": 13.0, "custo": 550,
             "cobertura": "RD geral (corpo todo)", "rd_geral": 4,
             "rd_geral_flexivel": True, "protecoes": [],
             "descricao": "Proteção uniforme no corpo todo, sem peça separada."},
        ],
        pacotes=[
            {"nome": "Agente de campo",
             "descricao": "Quem entra primeiro: observa, registra e sai vivo.",
             "tracos": [
                 {"nome": "Patrono (DDCA)", "tipo": "Vantagem", "pontos": 15},
                 {"nome": "Dever (DDCA)", "tipo": "Desvantagem", "pontos": -10}],
             "pericias": [
                 {"nome": "Observação", "atributo": "Percepção",
                  "dificuldade": "Média", "pontos": 4},
                 {"nome": "Furtividade", "atributo": "DX",
                  "dificuldade": "Média", "pontos": 4},
                 {"nome": "Briga", "atributo": "DX",
                  "dificuldade": "Fácil", "pontos": 2}],
             "itens": [
                 {"nome": "Lanterna tática", "peso": 0.3, "custo": 40},
                 {"nome": "Rádio comunicador", "peso": 0.5, "custo": 150},
                 {"nome": "Mochila de campo", "peso": 1.0, "custo": 80}]},
            {"nome": "Investigador",
             "descricao": "Reconstrói o caso a partir de pistas e depoimentos.",
             "tracos": [
                 {"nome": "Memória Eidética", "tipo": "Vantagem", "pontos": 5},
                 {"nome": "Curiosidade", "tipo": "Desvantagem", "pontos": -5}],
             "pericias": [
                 {"nome": "Investigação", "atributo": "IQ",
                  "dificuldade": "Média", "pontos": 4},
                 {"nome": "Interrogatório", "atributo": "IQ",
                  "dificuldade": "Média", "pontos": 2},
                 {"nome": "Ocultismo", "atributo": "IQ",
                  "dificuldade": "Média", "pontos": 2}],
             "itens": [
                 {"nome": "Kit de coleta de evidências", "peso": 1.5, "custo": 120},
                 {"nome": "Gravador digital", "peso": 0.1, "custo": 60}]},
            {"nome": "Suporte e contenção",
             "descricao": "Cuida da equipe, do perímetro e da saída limpa.",
             "tracos": [
                 {"nome": "Contatos na polícia local", "tipo": "Vantagem", "pontos": 5},
                 {"nome": "Segredo (trabalho real)", "tipo": "Desvantagem", "pontos": -10}],
             "pericias": [
                 {"nome": "Primeiros Socorros", "atributo": "IQ",
                  "dificuldade": "Fácil", "pontos": 2},
                 {"nome": "Condução (automóvel)", "atributo": "DX",
                  "dificuldade": "Média", "pontos": 2}],
             "itens": [
                 {"nome": "Kit de primeiros socorros", "peso": 1.0, "custo": 50},
                 {"nome": "Corda de escalada (15 m)", "peso": 2.5, "custo": 90},
                 {"nome": "Cantil (1 L)", "peso": 1.1, "custo": 15}]},
        ])
