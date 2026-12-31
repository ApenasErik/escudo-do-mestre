"""Resolução de um golpe/projétil com estado explícito e aplicação única.

Humanoides comuns: B369–381, B398–400, B420–421. Manobras, alcance,
choque, tabelas de críticos e exceções de criaturas são decisões do mestre.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from .modelo import PersonagemGURPS, ResultadoTeste, avaliar_teste, inteiro
from .equipamentos import LOCAIS, TIPOS_DANO, ataques_basicos, camadas_protecao, rolar_dano


@dataclass(frozen=True)
class ResultadoDano:
    bruto: int
    rd: int
    penetrante: int
    multiplicador: float
    ferimento: int
    trauma: int
    limite: int | None
    local: str
    detalhes: tuple[str, ...]


def multiplicador_local(tipo, local):
    if tipo not in TIPOS_DANO or local not in LOCAIS:
        raise ValueError("Tipo de dano ou local inválido.")
    if local == "Crânio":
        return 4.0
    if local == "Órgãos vitais":
        if tipo not in ("imp", "pi-", "pi", "pi+", "pi++"):
            raise ValueError("Órgãos vitais exigem empalamento ou perfuração neste painel.")
        return 3.0
    if local.startswith(("Braço", "Perna", "Mão", "Pé")) and tipo in ("imp", "pi+", "pi++"):
        return 1.0
    if local == "Pescoço":
        if tipo == "cr": return 1.5
        if tipo == "cut": return 2.0
    return TIPOS_DANO[tipo]


def calcular_dano(alvo, bruto, tipo, local="Tronco", *, rd_manual=None,
                  flexivel_manual=False, multiplicador_manual=None):
    bruto = inteiro(bruto, "Dano bruto", 0)
    mult = multiplicador_local(tipo, local)
    camadas = camadas_protecao(alvo, local, tipo)
    detalhes = []
    if rd_manual is not None:
        # Substituição explícita representa a proteção TOTAL, inclusive RD natural.
        camadas = [("RD total informada pelo mestre", inteiro(rd_manual, "RD total", 0), bool(flexivel_manual))]
        detalhes.append("RD total substituída pelo mestre.")
    if multiplicador_manual is not None:
        from .modelo import decimal_finito
        mult = decimal_finito(multiplicador_manual, "Multiplicador", 0)
        if mult == 0:
            raise ValueError("O multiplicador de ferimento precisa ser positivo.")
        detalhes.append(f"Multiplicador substituído pelo mestre: ×{mult:g}.")
    total_rd = sum(rd for _, rd, _ in camadas)
    restante, trauma = bruto, 0
    for nome, rd, flexivel in camadas:
        detalhes.append(f"{nome}: RD {rd}{'*' if flexivel else ''}")
        if restante > 0 and restante <= rd and flexivel:
            trauma = restante // (5 if tipo == "cr" else 10)
        restante = max(0, restante-rd)
    penetrante = max(0, bruto-total_rd)
    # Blunt trauma não soma a dano penetrante, nem recebe multiplicador.
    if penetrante:
        trauma = 0
        ferimento = max(1, math.floor(penetrante*mult))
    else:
        ferimento = trauma
    limite = None
    if local.startswith(("Braço", "Perna")):
        limite = alvo.pv//2+1
    elif local.startswith(("Mão", "Pé")):
        limite = alvo.pv//3+1
    if limite is not None and ferimento >= limite:
        detalhes.append(f"Lesão incapacitante neste membro. Limite por golpe: {limite} PV; avalie mutilação antes do limite.")
        ferimento = min(ferimento, limite)
    if trauma:
        detalhes.append(f"Trauma por contusão: {trauma} PV, sem multiplicador.")
    if ferimento > alvo.pv/2:
        detalhes.append("Ferimento grave: avalie teste de HT, queda e atordoamento.")
    return ResultadoDano(bruto, total_rd, penetrante, mult, ferimento, trauma, limite, local, tuple(detalhes))


def avaliar_defesa(dados, nh):
    # B347/B374/B381: os mesmos limiares, usando o valor da DEFESA efetiva,
    # não o NH da perícia da arma. Defesa pode ser tentada mesmo abaixo de 3.
    return avaliar_teste(dados, nh)


def defesas_disponiveis(personagem, estado="Pronto", categoria_ataque="Corpo a corpo"):
    """Valores básicos + BD/ajustes registrados. Situação adicional é manual."""
    if estado in ("Inconsciente", "Morto"):
        return {}
    ajuste = personagem.bonus_defesa - (4 if estado == "Atordoado" else 0)
    esquiva = personagem.esquiva_efetiva + personagem.esquiva_mod
    # B419/B426: reduções de PV e PF se acumulam; arredondar para cima.
    if personagem.pv_atual < personagem.pv/3:
        esquiva = math.ceil(esquiva/2)
    if personagem.pf_atual < personagem.pf/3:
        esquiva = math.ceil(esquiva/2)
    opcoes = {"Esquiva": esquiva+ajuste}
    if categoria_ataque == "Arma de fogo":
        return opcoes  # armas/escudos comuns não aparam nem bloqueiam balas (B375–376)
    if personagem.bloqueio_base is not None:
        opcoes["Bloqueio"] = personagem.bloqueio_base+ajuste
    if categoria_ataque == "Corpo a corpo":
        for arma in [*personagem.armas, *ataques_basicos(personagem)]:
            if arma.equipada and arma.carregada:
                for p in arma.perfis:
                    if p.aparar_mod is not None:
                        opcoes[f"Aparar · {arma.nome} / {p.nome} [{p.id[:6]}]"] = p.nh(personagem)//2+3+p.aparar_mod+ajuste
    return opcoes


class ResolucaoAtaque:
    """Rascunho de ação. Só aplicar() pode alterar o personagem original.

    Congela ficha/arma/local ao iniciar. Alterações nas fichas antes de aplicar
    invalidam o rascunho em vez de calcular com uma mistura de estados.
    """
    def __init__(self, sessao, atacante_id, defensor_id, arma_id, perfil_id, local="Tronco", modificador=0):
        e = sessao.escudo
        if not e.modo_combate:
            raise ValueError("Ative o modo de combate.")
        if atacante_id == defensor_id or any(i not in e.em_cena for i in (atacante_id, defensor_id)):
            raise ValueError("Selecione atacante e defensor diferentes, ambos em cena.")
        self.id, self.sessao_id = str(uuid4()), sessao.id
        self.atacante_id, self.defensor_id = atacante_id, defensor_id
        self._origem_a = e.obter(atacante_id).ficha.to_dict()
        self._origem_d = e.obter(defensor_id).ficha.to_dict()
        self.atacante = PersonagemGURPS.from_dict(self._origem_a)
        self.defensor = PersonagemGURPS.from_dict(self._origem_d)
        self.estado_defensor = e.obter(defensor_id).estado
        self.arma = next((a for a in [*self.atacante.armas, *ataques_basicos(self.atacante)]
                          if a.id == arma_id and a.equipada and a.carregada), None)
        if self.arma is None:
            raise ValueError("Selecione uma arma equipada.")
        self.perfil = next((p for p in self.arma.perfis if p.id == perfil_id), None)
        if self.perfil is None:
            raise ValueError("Perfil de ataque não encontrado.")
        multiplicador_local(self.perfil.tipo_dano, local)
        self.local = self.local_visado = local
        self.modificador = inteiro(modificador, "Modificador do ataque")
        self.nh = self.perfil.nh(self.atacante) + self.modificador + LOCAIS[local]
        if self.nh < 3:
            raise ValueError("NH efetivo inferior a 3: o ataque não pode ser tentado (B345).")
        self.etapa = "ataque"
        self.ataque = self.defesa = self.dano = None
        self.defesa_nome = ""
        self.critico_confirmado = False
        self.observacoes = []
        self.dados_dano = ()

    def _exigir(self, etapa):
        if self.etapa != etapa:
            raise ValueError(f"Esta ação está na etapa '{self.etapa}', não '{etapa}'.")

    def testar_ataque(self, dados=None):
        self._exigir("ataque")
        self.ataque = avaliar_teste(dados if dados is not None else [random.randint(1, 6) for _ in range(3)], self.nh)
        if self.ataque.classificacao == "Sucesso Decisivo":
            self.etapa = "dano"
            self.observacoes.append("Acerto decisivo: sem defesa ativa. Resolva a tabela de críticos e confirme os ajustes antes do dano.")
        elif self.ataque.classificacao == "Sucesso":
            self.etapa = "defesa"
        elif self.ataque.classificacao == "Fracasso" and self.ataque.margem == -1 and self.ataque.total < 17 and self.local in ("Crânio", "Rosto", "Pescoço", "Virilha", "Órgãos vitais"):
            self.local = "Tronco"
            self.etapa = "defesa"
            self.observacoes.append("Errou o local visado por 1: acerto no tronco (B398–399).")
        else:
            self.etapa = "encerrado"
            if self.ataque.classificacao == "Falha Crítica":
                self.observacoes.append("Resolva a tabela de falhas críticas da arma.")
        return self.ataque

    def testar_defesa(self, nome, modificador=0, dados=None):
        self._exigir("defesa")
        opcoes = defesas_disponiveis(self.defensor, self.estado_defensor, self.arma.categoria)
        if nome not in opcoes:
            raise ValueError("Defesa indisponível para este alvo/ataque.")
        self.defesa = avaliar_defesa(dados if dados is not None else [random.randint(1, 6) for _ in range(3)],
                                     opcoes[nome] + inteiro(modificador, "Modificador de defesa"))
        self.defesa_nome = nome
        self.etapa = "encerrado" if self.defesa.classificacao in ("Sucesso", "Sucesso Decisivo") else "dano"
        if self.defesa.classificacao == "Sucesso Decisivo":
            self.observacoes.append("Defesa decisiva: consulte a falha crítica do atacante (B381)." if self.arma.categoria == "Corpo a corpo" else
                                    "Defesa decisiva contra ataque à distância: sem efeito adicional (B381).")
        if self.defesa.classificacao == "Falha Crítica":
            self.observacoes.append("Defesa crítica falhou: resolva os efeitos adicionais de B381.")
        return self.defesa

    def sem_defesa(self):
        self._exigir("defesa")
        self.defesa_nome = "Sem defesa (decisão do mestre)"
        self.etapa = "dano"

    def calcular(self, bruto=None, *, critico_confirmado=False, **ajustes):
        if self.etapa not in ("dano", "previa"):
            raise ValueError("Resolva ataque e defesa antes do dano.")
        if self.ataque.classificacao == "Sucesso Decisivo" and not critico_confirmado:
            raise ValueError("Resolva e confirme os efeitos da tabela de críticos antes de calcular.")
        if bruto is None:
            self.dados_dano, bruto = rolar_dano(self.arma.expressao(self.perfil, self.atacante.ST), self.perfil.tipo_dano)
        else:
            self.dados_dano = ()
        self.dano = calcular_dano(self.defensor, bruto, self.perfil.tipo_dano, self.local, **ajustes)
        self.critico_confirmado = critico_confirmado
        self.etapa = "previa"
        return self.dano

    def aplicar(self, sessao):
        self._exigir("previa")
        e = sessao.escudo
        if sessao.id != self.sessao_id or not e.modo_combate:
            raise ValueError("A sessão ou o modo de combate mudou. Inicie outra ação.")
        if any(i not in e.em_cena for i in (self.atacante_id, self.defensor_id)):
            raise ValueError("Um participante saiu da cena. Inicie outra ação.")
        a, d = e.obter(self.atacante_id), e.obter(self.defensor_id)
        if a.ficha.to_dict() != self._origem_a or d.ficha.to_dict() != self._origem_d or d.estado != self.estado_defensor:
            raise ValueError("Uma ficha ou o status do alvo mudou após o ataque. Inicie outra ação.")
        antes = d.ficha.pv_atual
        depois = antes - self.dano.ferimento
        d.ficha.alterar("pv_atual", depois)
        self.etapa = "aplicado"
        e.registrar_rolagem(self.resumo() + f" · PV {antes} → {depois} · aplicado [{self.id[:8]}]")
        return self.dano.ferimento

    def resumo(self):
        r = self.ataque
        base = f"{datetime.now():%d/%m %H:%M:%S} · {self.atacante.nome} → {self.defensor.nome} · {self.arma.nome}/{self.perfil.nome} · {self.local}"
        if r:
            base += f" · ataque {list(r.dados)}={r.total}/NH {r.nh_efetivo}: {r.classificacao}"
        if self.defesa:
            base += f" · {self.defesa_nome}: {list(self.defesa.dados)}={self.defesa.total}/{self.defesa.nh_efetivo}: {self.defesa.classificacao}"
        elif self.defesa_nome:
            base += f" · {self.defesa_nome}"
        if self.dano:
            d = self.dano
            base += f" · bruto {d.bruto} {self.perfil.tipo_dano} − RD {d.rd} = {d.penetrante} · ×{d.multiplicador:g} · trauma {d.trauma} · ferimento {d.ferimento}"
        return base[:1850]
