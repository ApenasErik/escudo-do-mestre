"""Equipamentos e expressões de dano; sem dependência de Tk.

Regras: Basic Set 4e, B269–287, B378–379. Peso pertence ao equipamento,
nunca ao perfil: uma espada com dois ataques pesa uma única vez.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from uuid import uuid4

from .modelo import dano_basico, decimal_finito, inteiro, texto

TIPOS_DANO = {"cr": 1.0, "pi-": .5, "pi": 1.0, "pi+": 1.5, "pi++": 2.0,
              "cut": 1.5, "imp": 2.0}
NOMES_DANO = {"cr": "Contusão · cr", "pi-": "Perfuração pequena · pi-",
              "pi": "Perfuração · pi", "pi+": "Perfuração grande · pi+",
              "pi++": "Perfuração enorme · pi++", "cut": "Corte · cut", "imp": "Empalamento · imp"}
CATEGORIAS_ARMA = ("Corpo a corpo", "Distância muscular", "Arma de fogo")
LOCAIS = {"Tronco": 0, "Crânio": -7, "Rosto": -5, "Pescoço": -5,
          "Braço direito": -2, "Braço esquerdo": -2, "Perna direita": -2, "Perna esquerda": -2,
          "Mão direita": -4, "Mão esquerda": -4, "Pé direito": -4, "Pé esquerdo": -4,
          "Virilha": -3, "Órgãos vitais": -3}


def booleano(valor, nome):
    if type(valor) is not bool:
        raise ValueError(f"{nome} deve ser verdadeiro ou falso.")
    return valor


def ler_dados(expressao: str) -> tuple[int, int, int]:
    """Gramática fechada: Nd[6]±M ou Nd±M x K; nunca usa eval."""
    if not isinstance(expressao, str) or len(expressao) > 60:
        raise ValueError("Dano: use, por exemplo, 1d-1, 2d6+2 ou 6dx2.")
    m = re.fullmatch(r"(\d+)d(?:6)?([+-]\d+)?(?:[x×*](\d+))?", expressao.lower().replace(" ", ""))
    if not m:
        raise ValueError("Dano: use Nd±M (ex.: 2d+1) ou NdxK (ex.: 6dx2).")
    n, mod, mult = int(m[1]), int(m[2] or 0), int(m[3] or 1)
    if not 1 <= n <= 10000 or abs(mod) > 1000000 or not 1 <= mult <= 1000:
        raise ValueError("Expressão de dano fora dos limites suportados.")
    return n, mod, mult


def formatar_dados(n, mod=0, mult=1):
    return f"{n}d" + (f"{mod:+}" if mod else "") + (f"x{mult}" if mult != 1 else "")


def expressao_st(expressao: str, st: int) -> str:
    m = re.fullmatch(r"(gdp|geb)([+-]\d+)?", expressao.lower().replace(" ", ""))
    if not m:
        raise ValueError("Dano: use GdP, GeB, GdP-1, GeB+2 ou dados fixos como 2d+2.")
    n, mod, mult = ler_dados(dano_basico(st)[m[1] == "geb"])
    return formatar_dados(n, mod + inteiro(m[2] or 0, "Modificador da arma"), mult)


def rolar_dano(expressao: str, tipo: str, rng=None) -> tuple[tuple[int, ...], int]:
    if tipo not in TIPOS_DANO:
        raise ValueError("Tipo de dano inválido.")
    n, mod, mult = ler_dados(expressao)
    dados = tuple((rng or random).randint(1, 6) for _ in range(n))
    # B378: dano mínimo zero para contusão, um para os outros tipos suportados.
    return dados, max(0 if tipo == "cr" else 1, (sum(dados) + mod) * mult)


@dataclass
class PerfilAtaque:
    nome: str = "Ataque"
    dano: str = "GeB+1"
    tipo_dano: str = "cut"
    pericia_id: str | None = None
    nh_manual: int | None = 10
    aparar_mod: int | None = 0  # None: este perfil não permite aparar
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        self.nome, self.id = texto(self.nome, "Perfil"), texto(self.id, "ID")
        self.dano = texto(self.dano, "Dano", 60)
        if self.tipo_dano not in TIPOS_DANO:
            raise ValueError("Tipo de dano inválido.")
        if self.pericia_id is not None:
            self.pericia_id = texto(self.pericia_id, "Perícia vinculada")
            self.nh_manual = None
        elif self.nh_manual is None:
            raise ValueError("Vincule uma perícia ou informe o NH predefinido.")
        else:
            self.nh_manual = inteiro(self.nh_manual, "NH informado", 1)
        if self.aparar_mod is not None:
            self.aparar_mod = inteiro(self.aparar_mod, "Modificador de Aparar")

    def nh(self, personagem):
        if self.pericia_id:
            for p in personagem.pericias:
                if p.id == self.pericia_id:
                    return p.nh(personagem)
            raise ValueError(f"A perícia vinculada ao perfil {self.nome} não existe.")
        return self.nh_manual


@dataclass
class Arma:
    nome: str = "Nova arma"
    categoria: str = "Corpo a corpo"
    peso: float = 0.0
    custo: float = 0.0
    carregada: bool = True
    equipada: bool = True
    perfis: list[PerfilAtaque] = field(default_factory=lambda: [PerfilAtaque()])
    acc: int = 0
    cdt: int = 1
    rcl: int = 1
    alcance: str = ""  # ex.: "C,1", "25/50", "100" (texto livre de consulta)
    maos: int = 1
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        self.nome, self.id = texto(self.nome, "Arma"), texto(self.id, "ID")
        self.alcance = str(self.alcance or "").strip()[:40]
        self.maos = inteiro(self.maos, "Mãos", 1)
        if self.maos > 2:
            raise ValueError("Mãos: 1 ou 2.")
        if self.categoria not in CATEGORIAS_ARMA:
            raise ValueError("Categoria de arma inválida.")
        self.peso, self.custo = decimal_finito(self.peso, "Peso", 0), decimal_finito(self.custo, "Custo", 0)
        booleano(self.carregada, "Carregada")
        booleano(self.equipada, "Equipada")
        if self.equipada and not self.carregada:
            raise ValueError("Uma arma equipada precisa estar carregada.")
        self.acc, self.cdt, self.rcl = inteiro(self.acc, "Acc", 0), inteiro(self.cdt, "CdT", 1), inteiro(self.rcl, "Rcl", 1)
        if not isinstance(self.perfis, list) or not self.perfis or not all(isinstance(p, PerfilAtaque) for p in self.perfis):
            raise ValueError("A arma precisa de pelo menos um perfil de ataque.")
        if len({p.id for p in self.perfis}) != len(self.perfis):
            raise ValueError("IDs de perfis repetidos.")
        for p in self.perfis:
            if self.categoria == "Arma de fogo" and re.fullmatch(
                    r"(gdp|geb)([+-]\d+)?", p.dano.lower().replace(" ", "")):
                raise ValueError("Arma de fogo: dano em dados fixos, como 2d+2.")
            self.expressao(p, 10)
            if self.categoria != "Corpo a corpo":
                p.aparar_mod = None

    def expressao(self, perfil, st):
        """Dano editável em qualquer categoria: GdP/GeB± acompanha a ST;
        dados fixos (2d+2, 1d-1, 6dx2) valem como escritos, mesmo em
        arma muscular — é o que permite corrigir o dano de uma arma
        registrada sem trocar a categoria dela."""
        if re.fullmatch(r"(gdp|geb)([+-]\d+)?",
                        perfil.dano.lower().replace(" ", "")):
            return expressao_st(perfil.dano, st)
        return formatar_dados(*ler_dados(perfil.dano))

    @classmethod
    def from_dict(cls, dados):
        d = dict(dados)
        d["perfis"] = [PerfilAtaque(**{k: v for k, v in p.items() if k in PerfilAtaque.__dataclass_fields__})
                       for p in d.get("perfis", [])]
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Protecao:
    local: str = "Tronco"
    rd: int = 0
    rd_secundaria: int | None = None
    tipos_secundarios: list[str] = field(default_factory=lambda: ["cr"])
    flexivel: bool = False

    def __post_init__(self):
        if self.local not in LOCAIS:
            raise ValueError("Localização inválida.")
        self.rd = inteiro(self.rd, "RD", 0)
        if self.rd_secundaria is not None:
            self.rd_secundaria = inteiro(self.rd_secundaria, "RD secundária", 0)
        if not isinstance(self.tipos_secundarios, list) or any(t not in TIPOS_DANO for t in self.tipos_secundarios):
            raise ValueError("Tipos de dano da RD secundária inválidos.")
        if self.rd_secundaria is not None and not self.tipos_secundarios:
            raise ValueError("Informe quais tipos de dano usam a segunda RD.")
        booleano(self.flexivel, "Armadura flexível")

    def valor(self, tipo):
        return self.rd_secundaria if self.rd_secundaria is not None and tipo in self.tipos_secundarios else self.rd

    @property
    def notacao(self):
        return str(self.rd) + (f"/{self.rd_secundaria}" if self.rd_secundaria is not None else "") + ("*" if self.flexivel else "")

    @classmethod
    def ler(cls, local, valor, tipos=None, flexivel=False):
        m = re.fullmatch(r"(\d+)(?:/(\d+))?(\*)?", str(valor).strip())
        if not m:
            raise ValueError("RD: use um inteiro, 4/2 ou 4/2*.")
        return cls(local, int(m[1]), int(m[2]) if m[2] is not None else None,
                   tipos if tipos is not None else ["cr"], flexivel or bool(m[3]))


@dataclass
class Armadura:
    nome: str = "Nova armadura"
    peso: float = 0.0
    custo: float = 0.0
    carregada: bool = True
    equipada: bool = True
    camada: int = 0  # números maiores são externos; desempate segue ordem da lista
    protecoes: list[Protecao] = field(default_factory=lambda: [Protecao()])
    cobertura: str = "Por localização"
    rd_geral: int | None = None  # proteção uniforme sem peça (cobertura RD geral)
    rd_geral_flexivel: bool = False
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        self.nome, self.id = texto(self.nome, "Armadura"), texto(self.id, "ID")
        self.peso, self.custo = decimal_finito(self.peso, "Peso", 0), decimal_finito(self.custo, "Custo", 0)
        self.camada = inteiro(self.camada, "Camada", 0)
        booleano(self.carregada, "Carregada")
        booleano(self.equipada, "Equipada")
        if self.equipada and not self.carregada:
            raise ValueError("Uma armadura vestida precisa estar carregada.")
        if not isinstance(self.protecoes, list) or not all(isinstance(p, Protecao) for p in self.protecoes):
            raise ValueError("Proteções inválidas.")
        if not self.protecoes and self.rd_geral is None and self.cobertura not in ("RD geral (corpo todo)", "Corpo todo"):
            raise ValueError("Cadastre pelo menos uma localização de proteção, "
                             "ou escolha RD geral (corpo todo).")
        if len({p.local for p in self.protecoes}) != len(self.protecoes):
            raise ValueError("Localização repetida nesta armadura.")
        if self.cobertura not in COBERTURAS:
            raise ValueError("Cobertura inválida.")
        if self.rd_geral is not None:
            self.rd_geral = inteiro(self.rd_geral, "RD geral", 0)
            booleano(self.rd_geral_flexivel, "RD geral flexível")
            if self.cobertura == "Por localização":
                self.cobertura = "RD geral (corpo todo)"

    @classmethod
    def from_dict(cls, dados):
        d = dict(dados)
        d["protecoes"] = [Protecao(**{k: v for k, v in p.items() if k in Protecao.__dataclass_fields__})
                          for p in d.get("protecoes", [])]
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


def camadas_protecao(personagem, local, tipo):
    """Retorna (nome, RD, flexível), de fora para dentro, incluindo o crânio."""
    if local not in LOCAIS or tipo not in TIPOS_DANO:
        raise ValueError("Localização ou tipo de dano inválido.")
    local_armadura = "Tronco" if local == "Órgãos vitais" else local
    camadas = []
    for a in sorted(personagem.armaduras, key=lambda a: a.camada, reverse=True):
        if a.equipada and a.carregada:
            cobertura = getattr(a, "cobertura", "Por localização")
            if getattr(a, "rd_geral", None) is not None:
                # RD geral: protege o corpo todo sozinho, sem peça.
                camadas.append((f"{a.nome} (RD geral)", a.rd_geral,
                                bool(getattr(a, "rd_geral_flexivel", False))))
            elif cobertura != "Por localização":
                # RD da peça (registrada no tronco) vale para toda a cobertura.
                base = next((p for p in a.protecoes if p.local == "Tronco"),
                            a.protecoes[0] if a.protecoes else None)
                if base is None:
                    continue
                if local in LOCAIS_COBERTURA[cobertura]:
                    camadas.append((f"{a.nome} ({cobertura.lower()})", base.valor(tipo), base.flexivel))
            else:
                for p in a.protecoes:
                    if p.local == local_armadura:
                        camadas.append((a.nome, p.valor(tipo), p.flexivel))
    if getattr(personagem, "rd_geral", 0):
        camadas.append(("RD geral", personagem.rd_geral, False))
    if local == "Crânio":
        camadas.append(("Osso do crânio", 2, False))
    return camadas


# ─── RD geral, cobertura e ataques básicos ───────────────────────────────────

COBERTURAS = {
    "Por localização": 1.0,
    "RD geral (corpo todo)": 2.5,
    "Só torso": 1.0,
    "Torso e virilha": 1.2,
    "Torso, virilha, braços e pernas": 2.0,
    "Corpo todo": 2.5,
}
LOCAIS_COBERTURA = {
    "RD geral (corpo todo)": set(LOCAIS),
    "Só torso": {"Tronco", "Órgãos vitais"},
    "Torso e virilha": {"Tronco", "Órgãos vitais", "Virilha"},
    "Torso, virilha, braços e pernas": {"Tronco", "Órgãos vitais", "Virilha",
                                        "Braço direito", "Braço esquerdo", "Perna direita", "Perna esquerda"},
    "Corpo todo": set(LOCAIS),
}
# Tabela rápida de RD uniforme: RD -> (peso kg, custo $)
TABELA_RD_UNIFORME = {1: (3, 75), 2: (6, 150), 3: (9, 300), 4: (13, 550), 5: (17, 900),
                      6: (22, 1400), 7: (28, 2100), 8: (35, 3000), 10: (50, 5000), 12: (65, 8000)}


def sugestao_rd_uniforme(rd: int) -> tuple[float, float]:
    """Peso e custo sugeridos para armadura de RD uniforme no corpo todo."""
    rd = inteiro(rd, "RD", 0)
    if rd == 0:
        return 0.0, 0.0
    if rd in TABELA_RD_UNIFORME:
        peso, custo = TABELA_RD_UNIFORME[rd]
        return float(peso), float(custo)
    if rd <= 8:  # fórmula de bolso
        return rd * 2 + rd ** 2 / 4, float(rd ** 2 * 35)
    peso, custo = TABELA_RD_UNIFORME[12]
    return peso + (rd - 12) * 8, custo + (rd - 12) * 1500


def aplicar_cobertura(peso_torso: float, custo_torso: float, cobertura: str) -> tuple[float, float]:
    if cobertura not in COBERTURAS:
        raise ValueError("Cobertura inválida.")
    mult = COBERTURAS[cobertura]
    return round(decimal_finito(peso_torso, "Peso", 0) * mult, 2), round(decimal_finito(custo_torso, "Custo", 0) * mult, 2)


def rd_no_local(personagem, local: str, tipo: str = "cr") -> int:
    return sum(rd for _, rd, _ in camadas_protecao(personagem, local, tipo))


def rd_media(personagem, tipo: str = "cr") -> float:
    """Média ponderada pela chance de cada localização ser atingida sem mira."""
    torso = max(rd_no_local(personagem, "Tronco", tipo), rd_no_local(personagem, "Virilha", tipo))
    bracos = (rd_no_local(personagem, "Braço direito", tipo) + rd_no_local(personagem, "Braço esquerdo", tipo)) / 2
    pernas = (rd_no_local(personagem, "Perna direita", tipo) + rd_no_local(personagem, "Perna esquerda", tipo)) / 2
    cabeca = (rd_no_local(personagem, "Crânio", tipo) + rd_no_local(personagem, "Pescoço", tipo)) / 2
    extremidades = sum(rd_no_local(personagem, l, tipo) for l in
                       ("Mão direita", "Mão esquerda", "Pé direito", "Pé esquerdo")) / 4
    return round(0.50 * torso + 0.15 * bracos + 0.20 * pernas + 0.10 * cabeca + 0.05 * extremidades, 2)


def _pericia(personagem, *nomes):
    for nome in nomes:
        for p in personagem.pericias:
            if p.nome.casefold() == nome.casefold() or p.nome.casefold().startswith(nome.casefold() + " ("):
                return p
    return None


def _bonus_dano_marcial(personagem, pericia) -> int:
    """Karatê/Boxe: +1 por dado se NH >= DX+1, +2 por dado se NH >= DX+2."""
    if pericia is None:
        return 0
    relativo = pericia.nh(personagem) - personagem.DX
    por_dado = 2 if relativo >= 2 else 1 if relativo >= 1 else 0
    dados = ler_dados(dano_basico(personagem.ST)[1])[0]
    return por_dado * dados


def ataques_basicos(personagem) -> list[Arma]:
    """Soco, chute, agarrar e empurrar: sempre presentes, nunca excluíveis."""
    briga = _pericia(personagem, "Briga")
    karate = _pericia(personagem, "Karatê", "Karate")
    boxe = _pericia(personagem, "Boxe")
    judo = _pericia(personagem, "Judô", "Judo")
    soco_skill = max((p for p in (karate, boxe, briga) if p), key=lambda p: p.nh(personagem), default=None)
    chute_skill = max((p for p in (karate, briga) if p), key=lambda p: p.nh(personagem), default=None)
    agarrar_skill = max((p for p in (judo, briga) if p), key=lambda p: p.nh(personagem), default=None)
    bonus_soco = _bonus_dano_marcial(personagem, soco_skill) if soco_skill in (karate, boxe) else 0
    bonus_chute = _bonus_dano_marcial(personagem, chute_skill) if chute_skill is karate else 0

    def perfil(nome, dano, nh, aparar, ident):
        return PerfilAtaque(nome=nome, dano=dano, tipo_dano="cr", nh_manual=max(1, nh),
                            aparar_mod=aparar, id=ident)

    def arma(ident, nome, perfis):
        return Arma(nome=nome, categoria="Corpo a corpo", peso=0.0, custo=0.0,
                    carregada=True, equipada=True, perfis=perfis, id=ident)

    return [
        arma("basico-soco", "Soco (básico)", [perfil(
            "Soco · alcance C", f"GeB{-1 + bonus_soco:+}", soco_skill.nh(personagem) if soco_skill else personagem.DX, -3, "basico-soco-perfil")]),
        arma("basico-chute", "Chute (básico)", [perfil(
            "Chute · alcance C,1 · falha crítica pode derrubar", f"GeB{bonus_chute:+}",
            chute_skill.nh(personagem) if chute_skill else personagem.DX - 2, None, "basico-chute-perfil")]),
        arma("basico-agarrar", "Agarrar (básico)", [perfil(
            "Agarrar · disputa de ST/DX", "GeB-2", agarrar_skill.nh(personagem) if agarrar_skill else personagem.DX, None, "basico-agarrar-perfil")]),
        arma("basico-empurrar", "Empurrar/Derrubar (básico)", [perfil(
            "Empurrar · teste de ST", "GeB-1", personagem.ST, None, "basico-empurrar-perfil")]),
    ]


def ataques_todos(personagem) -> list[Arma]:
    """Armas equipadas + ataques básicos, para o painel de combate."""
    return [a for a in personagem.armas if a.equipada and a.carregada] + ataques_basicos(personagem)
