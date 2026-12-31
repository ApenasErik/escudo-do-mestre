#!/usr/bin/env python3
"""Escudo do Mestre — GURPS 4ª Edição.

Python 3.10+ | pip install customtkinter==5.2.2
Domínio GURPS reutilizável, independente da interface e da persistência.

Regras e persistência independem de Tk; a interface é importada sob demanda.
Referências: GURPS Basic Set (4e), pp. 16–17, 170, 348; GURPS Lite (4e).
"""
from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass, field, replace
from decimal import Decimal, InvalidOperation
from uuid import uuid4
from datetime import datetime


# ─── Regras de negócio (sem dependências gráficas) ───────────────────────────

ATRIBUTOS = {"ST": 10, "DX": 20, "IQ": 20, "HT": 10}
BASES_PERICIA = (*ATRIBUTOS, "Vontade", "Percepção")
DIFICULDADES = {"Fácil": 0, "Média": 1, "Difícil": 2, "Muito Difícil": 3}
CARGAS = ("Nenhuma", "Leve", "Média", "Pesada", "Muito Pesada")
MULTIPLOS_CARGA = (1, 2, 3, 6, 10)
TIPOS_TRACO = ("Vantagem", "Qualidade", "Desvantagem", "Peculiaridade")
PRESETS_PONTOS = (25, 50, 75, 100, 150, 200, 250, 300, 400)

def limite_desvantagens_padrao(pontos_iniciais: int) -> int:
    """Padrão GURPS: desvantagens até −50% do total inicial (truncado)."""
    return -(abs(inteiro(pontos_iniciais, "Pontos iniciais")) // 2)

def nivel_poder(pontos_iniciais: int) -> str:
    pontos = inteiro(pontos_iniciais, "Pontos iniciais")
    for teto, rotulo in ((25, "Comum"), (50, "Competente"), (75, "Excepcional"),
                         (100, "Herói menor"), (150, "Herói"), (200, "Herói maior"),
                         (300, "Épico"), (400, "Lendário")):
        if pontos <= teto:
            return rotulo
    return "Cósmico"

# ST 1–20: valores solicitados, preservados literalmente.
DANO_ST = {
    1: ("1d-6", "1d-5"), 2: ("1d-6", "1d-5"),
    3: ("1d-5", "1d-4"), 4: ("1d-5", "1d-4"),
    5: ("1d-4", "1d-3"), 6: ("1d-4", "1d-3"),
    7: ("1d-3", "1d-2"), 8: ("1d-3", "1d-2"),
    9: ("1d-2", "1d-1"), 10: ("1d-2", "1d"),
    11: ("1d-1", "1d+1"), 12: ("1d-1", "1d+2"),
    13: ("1d", "2d-1"), 14: ("1d", "2d"),
    15: ("1d+1", "2d+1"), 16: ("1d+1", "2d+2"),
    17: ("1d+2", "3d-1"), 18: ("1d+2", "3d"),
    19: ("2d-1", "3d+1"), 20: ("2d-1", "3d+2"),
    21: ("2d", "4d-1"), 22: ("2d", "4d"),
    23: ("2d+1", "4d+1"), 24: ("2d+1", "4d+2"),
    25: ("2d+2", "5d-1"), 26: ("2d+2", "5d"),
    27: ("3d-1", "5d+1"), 28: ("3d-1", "5d+1"),
    29: ("3d", "5d+2"), 30: ("3d", "5d+2"),
    31: ("3d+1", "6d-1"), 32: ("3d+1", "6d-1"),
    33: ("3d+2", "6d"), 34: ("3d+2", "6d"),
    35: ("4d-1", "6d+1"), 36: ("4d-1", "6d+1"),
    37: ("4d", "6d+2"), 38: ("4d", "6d+2"),
    39: ("4d+1", "7d-1"), 40: ("4d+1", "7d-1"),
    45: ("5d", "7d+1"), 50: ("5d+2", "8d-1"),
    55: ("6d", "8d+1"), 60: ("7d-1", "9d"),
    65: ("7d+1", "9d+2"), 70: ("8d", "10d"),
    75: ("8d+2", "10d+2"), 80: ("9d", "11d"),
    85: ("9d+2", "11d+2"), 90: ("10d", "12d"),
    95: ("10d+2", "12d+2"), 100: ("11d", "13d"),
}


def inteiro(valor, nome="Valor", minimo=None) -> int:
    """Não aceita booleanos nem trunca números fracionários."""
    if isinstance(valor, bool):
        raise ValueError(f"{nome}: informe um número inteiro.")
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
        if not numero.is_finite() or numero != numero.to_integral_value():
            raise ValueError
        # Proteção de entrada, sem limitar ST aos valores humanos usuais.
        if abs(numero) > 10**9:
            raise ValueError
        resultado = int(numero)
    except (ValueError, InvalidOperation):
        raise ValueError(f"{nome}: informe um inteiro entre -10⁹ e 10⁹.") from None
    if minimo is not None and resultado < minimo:
        raise ValueError(f"{nome}: o mínimo é {minimo}.")
    return resultado


def decimal_finito(valor, nome="Valor", minimo=None) -> float:
    if isinstance(valor, bool):
        raise ValueError(f"{nome}: informe um número válido.")
    try:
        numero = float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: informe um número válido.") from None
    if not math.isfinite(numero) or abs(numero) > 10**18:
        raise ValueError(f"{nome}: informe um número finito até 10¹⁸.")
    if minimo is not None and numero < minimo:
        raise ValueError(f"{nome}: o mínimo é {minimo}.")
    return numero


def texto(valor, nome="Nome", limite=120) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} não pode ficar vazio.")
    if len(valor.strip()) > limite:
        raise ValueError(f"{nome}: use até {limite} caracteres.")
    return valor.strip()


def descricao_valida(valor) -> str:
    """Descrições são opcionais, multilinha e não executam HTML ou código."""
    if not isinstance(valor, str) or len(valor) > 20000:
        raise ValueError("A descrição deve ser texto com até 20.000 caracteres.")
    return valor.strip()


def dano_basico(st: int) -> tuple[str, str]:
    """Tabela até 100; lacunas usam a linha inferior; >100: +1d/10 ST completos.

    Entre 41 e 99, os intervalos não publicados usam o patamar inferior
    (ex.: 41–44 usam 40). Essa convenção é explicitada no manual.
    """
    st = inteiro(st, "ST", 1)
    if st > 100:
        extra = (st - 100) // 10
        return f"{11 + extra}d", f"{13 + extra}d"
    return DANO_ST[max(k for k in DANO_ST if k <= st)]


def custo_pericia(base: int, dificuldade: str, nh: int) -> int:
    if dificuldade not in DIFICULDADES:
        raise ValueError("Dificuldade desconhecida.")
    base, nh = inteiro(base, "Atributo"), inteiro(nh, "NH")
    degrau = nh - base + DIFICULDADES[dificuldade]
    if degrau < 0:
        minimo = base - DIFICULDADES[dificuldade]
        raise ValueError(f"O menor NH comprado é {minimo} (1 ponto).")
    return (1, 2, 4)[degrau] if degrau < 3 else 4 * (degrau - 1)


@dataclass
class Pericia:
    nome: str
    atributo: str
    dificuldade: str
    pontos: int
    id: str = field(default_factory=lambda: str(uuid4()))
    descricao: str = ""

    def __post_init__(self):
        self.descricao = descricao_valida(self.descricao)
        self.nome = texto(self.nome, "Perícia")
        self.id = texto(self.id, "ID")
        if self.atributo not in BASES_PERICIA or self.dificuldade not in DIFICULDADES:
            raise ValueError("Atributo ou dificuldade de perícia inválido.")
        self.pontos = inteiro(self.pontos, "Pontos da perícia", 1)
        if self.pontos not in (1, 2) and self.pontos % 4:
            raise ValueError("Custos de perícia: 1, 2, 4, 8, 12, 16…")

    @property
    def relativo(self) -> int:
        degrau = {1: 0, 2: 1}.get(self.pontos, 1 + self.pontos // 4)
        return degrau - DIFICULDADES[self.dificuldade]

    def nh(self, personagem: PersonagemGURPS) -> int:
        return personagem.atributo(self.atributo) + self.relativo


@dataclass
class Traco:
    nome: str
    tipo: str
    pontos: int
    id: str = field(default_factory=lambda: str(uuid4()))
    descricao: str = ""

    def __post_init__(self):
        self.descricao = descricao_valida(self.descricao)
        self.nome, self.id = texto(self.nome, "Traço"), texto(self.id, "ID")
        if self.tipo not in TIPOS_TRACO:
            raise ValueError("Tipo de traço inválido.")
        self.pontos = inteiro(self.pontos, "Custo do traço")
        if self.tipo in TIPOS_TRACO[:2] and self.pontos <= 0:
            raise ValueError("Vantagens e qualidades exigem custo positivo.")
        if self.tipo in TIPOS_TRACO[2:] and self.pontos >= 0:
            raise ValueError("Desvantagens e peculiaridades exigem custo negativo.")


@dataclass
class Item:
    nome: str
    peso: float
    custo: float
    quantidade: int = 1
    carregado: bool = True
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        self.nome, self.id = texto(self.nome, "Item"), texto(self.id, "ID")
        self.peso = decimal_finito(self.peso, "Peso", 0)
        self.custo = decimal_finito(self.custo, "Custo", 0)
        self.quantidade = inteiro(self.quantidade, "Quantidade", 1)
        if not isinstance(self.carregado, bool):
            raise ValueError("Carregado deve ser verdadeiro ou falso.")


@dataclass
class PersonagemGURPS:
    nome: str = "Novo aventureiro"
    tipo: str = "Personagem"
    pontos_iniciais: int = 150
    limite_desvantagens: int | None = None  # negativo; None = −50% do total
    historico_pontos: list = field(default_factory=list)
    ST: int = 10
    DX: int = 10
    IQ: int = 10
    HT: int = 10
    pv_mod: int = 0
    pf_mod: int = 0
    vontade_mod: int = 0
    percepcao_mod: int = 0
    velocidade_mod: float = 0.0
    deslocamento_mod: int = 0
    pv_atual: int | None = None
    pf_atual: int | None = None
    pericias: list[Pericia] = field(default_factory=list)
    tracos: list[Traco] = field(default_factory=list)
    inventario: list[Item] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))
    armas: list = field(default_factory=list)
    armaduras: list = field(default_factory=list)
    pericia_bloqueio_id: str | None = None
    bloqueio_mod: int = 0
    bonus_defesa: int = 0
    esquiva_mod: int = 0
    rd_geral: int = 0  # proteção uniforme no corpo todo (inata ou da campanha)
    retrato_base64: str = ""
    retrato_mime: str = ""

    def __post_init__(self):
        from .equipamentos import Arma, Armadura
        self.nome, self.id = texto(self.nome), texto(self.id, "ID")
        if self.tipo not in ("Personagem", "NPC"):
            raise ValueError("Tipo deve ser Personagem ou NPC.")
        self.pontos_iniciais = inteiro(self.pontos_iniciais, "Pontos iniciais")
        if self.limite_desvantagens is None:
            self.limite_desvantagens = limite_desvantagens_padrao(self.pontos_iniciais)
        self.limite_desvantagens = inteiro(self.limite_desvantagens, "Limite de desvantagens")
        if self.limite_desvantagens > 0:
            raise ValueError("O limite de desvantagens deve ser zero ou negativo (ex.: −75).")
        if not isinstance(self.historico_pontos, list) or not all(
                isinstance(h, dict) for h in self.historico_pontos):
            raise ValueError("Histórico de pontos inválido.")
        self.historico_pontos = [dict(h) for h in self.historico_pontos]
        for nome in ATRIBUTOS:
            setattr(self, nome, inteiro(getattr(self, nome), nome, 1))
        for nome in ("pv_mod", "pf_mod", "vontade_mod", "percepcao_mod", "deslocamento_mod"):
            setattr(self, nome, inteiro(getattr(self, nome), nome))
        self.velocidade_mod = decimal_finito(self.velocidade_mod, "Mod. de velocidade")
        if not (self.velocidade_mod * 4).is_integer():
            raise ValueError("A velocidade deve ser ajustada em passos de 0,25.")
        if min(self.pv, self.pf, self.vontade, self.percepcao) < 1:
            raise ValueError("PV, PF, Vontade e Percepção precisam ser ≥ 1.")
        if self.velocidade_basica < 0.25 or self.deslocamento_basico < 0:
            raise ValueError("Velocidade mínima: 0,25; deslocamento mínimo: 0.")
        self.pv_atual = self.pv if self.pv_atual is None else inteiro(self.pv_atual, "PV atual")
        self.pf_atual = self.pf if self.pf_atual is None else inteiro(self.pf_atual, "PF atual")
        if self.pv_atual > self.pv or self.pf_atual > self.pf:
            raise ValueError("PV/PF atuais não podem superar seus máximos.")
        for colecao, classe in ((self.pericias, Pericia), (self.tracos, Traco), (self.inventario, Item),
                               (self.armas, Arma), (self.armaduras, Armadura)):
            if not isinstance(colecao, list) or not all(isinstance(i, classe) for i in colecao):
                raise ValueError(f"Lista de {classe.__name__} inválida.")
            if len({i.id for i in colecao}) != len(colecao):
                raise ValueError("IDs duplicados na ficha.")
        if len({p.nome.casefold() for p in self.pericias}) != len(self.pericias):
            raise ValueError("Perícias com nomes duplicados na ficha.")
        for campo in ("bloqueio_mod", "bonus_defesa", "esquiva_mod"):
            setattr(self, campo, inteiro(getattr(self, campo), campo))
        self.rd_geral = inteiro(self.rd_geral, "RD geral", 0)
        from .retrato import validar_retrato
        self.retrato_base64, self.retrato_mime = validar_retrato(self.retrato_base64 or "", self.retrato_mime or "")
        for arma in self.armas:
            for perfil in arma.perfis:
                perfil.nh(self)  # referências quebradas nunca viram NH padrão silenciosamente
        if self.pericia_bloqueio_id is not None and not any(p.id == self.pericia_bloqueio_id for p in self.pericias):
            raise ValueError("A perícia de Bloqueio não existe nesta ficha.")

    @property
    def pv(self): return self.ST + self.pv_mod
    @property
    def pf(self): return self.HT + self.pf_mod
    @property
    def vontade(self): return self.IQ + self.vontade_mod
    @property
    def percepcao(self): return self.IQ + self.percepcao_mod
    @property
    def velocidade_basica(self): return (self.HT + self.DX) / 4 + self.velocidade_mod
    @property
    def deslocamento_basico(self): return int(self.velocidade_basica) + self.deslocamento_mod
    @property
    def esquiva_base(self): return int(self.velocidade_basica) + 3
    @property
    def base_carga(self): return self.ST ** 2 / 10.0
    @property
    def dano(self): return dano_basico(self.ST)

    def atributo(self, nome: str) -> int:
        if nome in ATRIBUTOS:
            return getattr(self, nome)
        if nome == "Vontade": return self.vontade
        if nome == "Percepção": return self.percepcao
        raise ValueError("Atributo desconhecido.")

    @property
    def peso_total(self) -> float:
        # Decimal evita que 0,1 + 0,2 atravesse um limite de carga por erro binário.
        comuns = sum((Decimal(str(i.peso)) * i.quantidade for i in self.inventario if i.carregado), Decimal(0))
        equipamentos = sum((Decimal(str(i.peso)) for i in [*self.armas, *self.armaduras] if i.carregada), Decimal(0))
        return float(comuns + equipamentos)

    @property
    def custo_inventario(self):
        return float(sum((Decimal(str(i.custo)) * i.quantidade for i in self.inventario), Decimal(0))
                     + sum((Decimal(str(i.custo)) for i in [*self.armas, *self.armaduras]), Decimal(0)))

    @property
    def bloqueio_base(self):
        p = next((p for p in self.pericias if p.id == self.pericia_bloqueio_id), None)
        return p.nh(self) // 2 + 3 + self.bloqueio_mod if p else None

    @property
    def nivel_carga(self) -> int:
        for nivel, multiplicador in enumerate(MULTIPLOS_CARGA):
            if self.peso_total <= self.base_carga * multiplicador:
                return nivel
        return 4

    @property
    def sobrecarregado(self): return self.peso_total > 10 * self.base_carga
    @property
    def nome_carga(self): return "Sobrecarga (>10×BC)" if self.sobrecarregado else CARGAS[self.nivel_carga]
    @property
    def esquiva_efetiva(self): return max(1, self.esquiva_base - self.nivel_carga)
    @property
    def deslocamento_efetivo(self):
        # >10×BC está fora das cinco faixas: não permite deslocamento normal.
        if self.sobrecarregado or self.deslocamento_basico == 0:
            return 0
        return max(1, self.deslocamento_basico * (5 - self.nivel_carga) // 5)

    @property
    def custos(self) -> dict[str, int]:
        return {
            "Atributos": sum((getattr(self, a) - 10) * custo for a, custo in ATRIBUTOS.items()),
            "Secundárias": (self.pv_mod * 2 + self.pf_mod * 3 + self.vontade_mod * 5
                            + self.percepcao_mod * 5 + round(self.velocidade_mod * 20)
                            + self.deslocamento_mod * 5),
            "Perícias": sum(p.pontos for p in self.pericias),
            "Vantagens": sum(t.pontos for t in self.tracos if t.pontos > 0),
            "Desvantagens": sum(t.pontos for t in self.tracos if t.pontos < 0),
        }

    @property
    def pontos_gastos(self): return sum(self.custos.values())
    @property
    def pontos_restantes(self): return self.pontos_iniciais - self.pontos_gastos
    @property
    def desvantagens_total(self): return self.custos["Desvantagens"]
    @property
    def estourou_orcamento(self): return self.pontos_restantes < 0
    @property
    def estourou_desvantagens(self): return self.desvantagens_total < self.limite_desvantagens
    @property
    def nivel_de_poder(self): return nivel_poder(self.pontos_iniciais)
    @property
    def avisos_pontos(self) -> list[str]:
        avisos = []
        if self.estourou_orcamento:
            avisos.append(f"Orçamento estourado em {abs(self.pontos_restantes)} pts.")
        if self.estourou_desvantagens:
            avisos.append(f"Desvantagens {self.desvantagens_total} pts abaixo do limite "
                          f"de {self.limite_desvantagens} pts.")
        return avisos

    def ajustar_pontos_iniciais(self, novo_total, novo_limite=None, motivo="") -> bool:
        """Única via para mudar o orçamento depois da criação: explícita e registrada."""
        novo_total = inteiro(novo_total, "Pontos iniciais")
        limite = (limite_desvantagens_padrao(novo_total) if novo_limite is None
                  else inteiro(novo_limite, "Limite de desvantagens"))
        if limite > 0:
            raise ValueError("O limite de desvantagens deve ser zero ou negativo (ex.: −75).")
        if novo_total == self.pontos_iniciais and limite == self.limite_desvantagens:
            return False
        self.historico_pontos.append({
            "de": self.pontos_iniciais, "para": novo_total,
            "limite_de": self.limite_desvantagens, "limite_para": limite,
            "quando": datetime.now().isoformat(timespec="seconds"),
            "motivo": str(motivo or "").strip()[:200]})
        self.pontos_iniciais, self.limite_desvantagens = novo_total, limite
        return True

    def alterar(self, campo: str, valor):
        """Valida uma cópia antes de aplicar; mudanças de máximo preservam lesões."""
        if campo in ("pontos_iniciais", "limite_desvantagens", "historico_pontos"):
            raise ValueError("Pontos iniciais são fixos no editor; use "
                             "'Ajustar pontos iniciais' para mudar com registro.")
        editaveis = {*ATRIBUTOS, "nome", "tipo", "pv_mod", "pf_mod",
                     "vontade_mod", "percepcao_mod", "velocidade_mod", "deslocamento_mod",
                     "pv_atual", "pf_atual", "rd_geral", "retrato_base64", "retrato_mime"}
        if campo not in editaveis:
            raise ValueError("Campo não editável.")
        dados = {campo: valor}
        if campo in ("ST", "pv_mod"):
            dados["pv_atual"] = self.pv_atual + inteiro(valor) - getattr(self, campo)
        if campo in ("HT", "pf_mod"):
            dados["pf_atual"] = self.pf_atual + inteiro(valor) - getattr(self, campo)
        candidato = replace(self, **dados)
        for nome in dados:
            setattr(self, nome, getattr(candidato, nome))

    def alterar_retrato(self, base64_texto: str, mime: str):
        """Troca base64+mime juntos: validar um sem o outro apagava/quebrava o retrato."""
        from .retrato import validar_retrato
        self.retrato_base64, self.retrato_mime = validar_retrato(base64_texto or "", mime or "")

    def adicionar_pericia(self, nome, atributo, dificuldade, nh, descricao="") -> Pericia:
        if any(p.nome.casefold() == str(nome).strip().casefold() for p in self.pericias):
            raise ValueError("Esta perícia já existe. Use outro nome para uma especialização.")
        p = Pericia(nome, atributo, dificuldade, custo_pericia(self.atributo(atributo), dificuldade, nh), descricao=descricao)
        self.pericias.append(p)
        return p

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, dados: dict) -> PersonagemGURPS:
        from .equipamentos import Arma, Armadura
        if not isinstance(dados, dict):
            raise ValueError("Ficha deve ser um objeto JSON.")
        dados = dict(dados)
        for campo, classe in (("pericias", Pericia), ("tracos", Traco), ("inventario", Item)):
            lista = dados.get(campo, [])
            if not isinstance(lista, list) or not all(isinstance(i, dict) for i in lista):
                raise ValueError(f"{campo}: lista inválida.")
            dados[campo] = [classe(**i) for i in lista]
        for campo, classe in (("armas", Arma), ("armaduras", Armadura)):
            lista = dados.get(campo, [])
            if not isinstance(lista, list) or not all(isinstance(i, dict) for i in lista):
                raise ValueError(f"{campo}: lista inválida.")
            dados[campo] = [classe.from_dict(i) for i in lista]
        conhecidos = {f for f in cls.__dataclass_fields__}
        ficha = cls(**{k: v for k, v in dados.items() if k in conhecidos})
        if "pontos_iniciais" not in dados:
            # Ficha antiga sem orçamento: o total já gasto vira o ponto de partida,
            # sem inventar folga nem estourar a ficha migrada.
            ficha.pontos_iniciais = ficha.pontos_gastos
            if "limite_desvantagens" not in dados:
                ficha.limite_desvantagens = limite_desvantagens_padrao(ficha.pontos_iniciais)
        return ficha


@dataclass(frozen=True)
class ResultadoTeste:
    dados: tuple[int, int, int]
    nh_efetivo: int
    classificacao: str
    margem: int  # NH - total; pode divergir do resultado em falhas automáticas.

    @property
    def total(self): return sum(self.dados)


def avaliar_teste(dados, nh: int, modificador: int = 0) -> ResultadoTeste:
    dados = tuple(dados)
    if len(dados) != 3 or any(type(d) is not int or not 1 <= d <= 6 for d in dados):
        raise ValueError("Informe exatamente três dados de 1 a 6.")
    efetivo = inteiro(nh, "NH") + inteiro(modificador, "Modificador")
    total = sum(dados)
    if total <= 4 or (total == 5 and efetivo >= 15) or (total == 6 and efetivo >= 16):
        classe = "Sucesso Decisivo"
    elif total == 18 or (total == 17 and efetivo <= 15) or total - efetivo >= 10:
        classe = "Falha Crítica"
    elif total == 17 or total > efetivo:
        classe = "Fracasso"
    else:
        classe = "Sucesso"
    return ResultadoTeste(dados, efetivo, classe, efetivo - total)


def rolar_3d6(nh: int, modificador: int = 0, rng=None) -> ResultadoTeste:
    gerador = rng if rng is not None else random
    return avaliar_teste(tuple(gerador.randint(1, 6) for _ in range(3)), nh, modificador)


@dataclass
class Combate:
    ordem: list[str] = field(default_factory=list)
    indice: int = 0
    rodada: int = 1

    def __post_init__(self):
        if not isinstance(self.ordem, list) or not all(isinstance(i, str) for i in self.ordem):
            raise ValueError("Ordem de combate inválida.")
        if len(set(self.ordem)) != len(self.ordem):
            raise ValueError("Participantes de combate duplicados.")
        self.indice = inteiro(self.indice, "Turno", 0)
        self.rodada = inteiro(self.rodada, "Rodada", 1)
        if (self.ordem and self.indice >= len(self.ordem)) or (not self.ordem and self.indice):
            raise ValueError("Índice de turno fora da lista.")

    @property
    def atual(self): return self.ordem[self.indice] if self.ordem else None

    def importar(self, personagens: list[PersonagemGURPS]):
        # Empate absoluto preserva a ordem do elenco; não sorteia novamente a cada render.
        self.ordem = [p.id for p in sorted(personagens, key=lambda p: (-p.velocidade_basica, -p.DX))]
        self.indice, self.rodada = 0, 1

    def avancar(self):
        if self.ordem:
            self.indice = (self.indice + 1) % len(self.ordem)
            if self.indice == 0: self.rodada += 1

    def remover(self, ident: str):
        if ident not in self.ordem: return
        pos = self.ordem.index(ident)
        self.ordem.pop(pos)
        if not self.ordem:
            self.indice, self.rodada = 0, 1
        elif pos < self.indice:
            self.indice -= 1
        elif self.indice >= len(self.ordem):
            self.indice = 0
            self.rodada += 1


