"""Agregados de domínio: Sessão > Escudo > Personagens; biblioteca compartilhada.

Não há referências mutáveis entre sessões ou entre uma instância e seu modelo.
Todos os comandos operam em um único agregado, sem depender da interface.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from uuid import UUID, uuid4

from .modelo import Combate, PersonagemGURPS, descricao_valida, inteiro, texto

EQUIPES = ("Jogador", "Aliado", "Inimigo", "Neutro")
ESTADOS = ("Pronto", "Ferido", "Caído", "Concentrando", "Atordoado", "Inconsciente", "Morto", "Em fuga")


def novo_id() -> str:
    return str(uuid4())


def id_seguro(valor: str) -> str:
    """UUID canônico: também impede que IDs externos componham caminhos arbitrários."""
    if not isinstance(valor, str):
        raise ValueError("ID de sessão/modelo inválido.")
    try:
        if str(UUID(valor)) != valor:
            raise ValueError
    except (ValueError, AttributeError):
        raise ValueError("ID de sessão/modelo deve ser um UUID canônico.") from None
    return valor


def copiar_ficha(ficha: PersonagemGURPS, *, novos_ids=False, restaurar=False) -> PersonagemGURPS:
    copia = PersonagemGURPS.from_dict(ficha.to_dict())
    if novos_ids:
        copia.id = novo_id()
        mapa_pericias = {p.id: novo_id() for p in copia.pericias}
        for p in copia.pericias:
            p.id = mapa_pericias[p.id]
        if copia.pericia_bloqueio_id:
            copia.pericia_bloqueio_id = mapa_pericias[copia.pericia_bloqueio_id]
        for lista in (copia.tracos, copia.inventario, copia.armas, copia.armaduras):
            for item in lista:
                item.id = novo_id()
        for arma in copia.armas:
            for perfil in arma.perfis:
                perfil.id = novo_id()
                if perfil.pericia_id:
                    perfil.pericia_id = mapa_pericias[perfil.pericia_id]
    if restaurar:
        copia.pv_atual, copia.pf_atual = copia.pv, copia.pf
    return copia


@dataclass
class PersonagemSessao:
    ficha: PersonagemGURPS
    equipe: str = "Jogador"
    estado: str = "Pronto"
    origem_modelo: str | None = None

    def __post_init__(self):
        if not isinstance(self.ficha, PersonagemGURPS):
            raise ValueError("Ficha de sessão inválida.")
        if self.equipe not in EQUIPES or self.estado not in ESTADOS:
            raise ValueError("Equipe ou status inválido.")
        if self.origem_modelo is not None:
            id_seguro(self.origem_modelo)

    @property
    def id(self):
        return self.ficha.id

    @classmethod
    def from_dict(cls, dados):
        dados = dict(dados)
        dados["ficha"] = PersonagemGURPS.from_dict(dados["ficha"])
        return cls(**dados)


@dataclass
class EscudoSessao:
    personagens: list[PersonagemSessao] = field(default_factory=list)
    em_cena: list[str] = field(default_factory=list)
    modo_combate: bool = False
    combate: Combate = field(default_factory=Combate)
    historico: list[str] = field(default_factory=list)
    ordem_manual: bool = False

    def validar(self):
        if not isinstance(self.personagens, list) or not all(isinstance(p, PersonagemSessao) for p in self.personagens):
            raise ValueError("Elenco de sessão inválido.")
        for registro in self.personagens:
            PersonagemSessao.from_dict(asdict(registro))
        ids = {p.id for p in self.personagens}
        if len(ids) != len(self.personagens):
            raise ValueError("IDs de personagens duplicados na sessão.")
        if not isinstance(self.em_cena, list) or not all(isinstance(i, str) for i in self.em_cena):
            raise ValueError("Participantes em cena inválidos.")
        if len(set(self.em_cena)) != len(self.em_cena) or any(i not in ids for i in self.em_cena):
            raise ValueError("A cena contém personagens repetidos ou ausentes.")
        if type(self.modo_combate) is not bool or type(self.ordem_manual) is not bool:
            raise ValueError("Modo de combate inválido.")
        Combate(**asdict(self.combate))
        if any(i not in self.em_cena for i in self.combate.ordem):
            raise ValueError("Turnos apontam para um personagem fora da cena.")
        if self.modo_combate and set(self.combate.ordem) != set(self.em_cena):
            raise ValueError("Todos os personagens em cena devem participar do combate ativo.")
        if not isinstance(self.historico, list) or len(self.historico) > 100:
            raise ValueError("O histórico aceita até 100 registros.")
        if any(not isinstance(s, str) or len(s) > 2000 for s in self.historico):
            raise ValueError("Registro de rolagem inválido.")

    @classmethod
    def from_dict(cls, dados):
        dados = dict(dados)
        dados["personagens"] = [PersonagemSessao.from_dict(d) for d in dados.get("personagens", [])]
        dados["combate"] = Combate(**dados.get("combate", {}))
        resultado = cls(**dados)
        resultado.validar()
        return resultado

    def obter(self, ident: str) -> PersonagemSessao:
        for p in self.personagens:
            if p.id == ident:
                return p
        raise ValueError("Personagem não encontrado nesta sessão.")

    def adicionar(self, ficha: PersonagemGURPS, equipe="Jogador", *, cena=False, origem=None):
        if any(p.id == ficha.id for p in self.personagens):
            raise ValueError("Esta ficha já está nesta sessão.")
        registro = PersonagemSessao(copiar_ficha(ficha), equipe, origem_modelo=origem)
        self.personagens.append(registro)
        if cena:
            self.entrar(registro.id)
        return registro

    def atualizar_ficha(self, ficha: PersonagemGURPS):
        registro = self.obter(ficha.id)
        registro.ficha = copiar_ficha(ficha)
        # Alterações de atributos não deslocam o turno corrente. Reordenar é explícito.

    def entrar(self, ident: str):
        self.obter(ident)
        if ident not in self.em_cena:
            self.em_cena.append(ident)
            if self.modo_combate:
                self.sincronizar_ordem()

    def sair(self, ident: str):
        if ident in self.em_cena:
            self.em_cena.remove(ident)
            self.combate.remover(ident)

    def excluir(self, ident: str):
        self.obter(ident)
        self.sair(ident)
        self.personagens = [p for p in self.personagens if p.id != ident]

    def reordenar(self):
        """Ordena iniciativa preservando o ator ativo e a rodada."""
        self.ordem_manual = False
        atual = self.combate.atual
        ordem = sorted(self.em_cena, key=lambda i: (-self.obter(i).ficha.velocidade_basica,
                                                   -self.obter(i).ficha.DX))
        self.combate.ordem = ordem
        self.combate.indice = ordem.index(atual) if atual in ordem else 0
        if not ordem:
            self.combate.rodada = 1

    def sincronizar_ordem(self):
        if not self.ordem_manual:
            self.reordenar()
            return
        for ident in self.em_cena:
            if ident not in self.combate.ordem:
                self.combate.ordem.append(ident)

    def mover_turno(self, ident, delta):
        if not self.modo_combate:
            raise ValueError("Ative o combate para editar a ordem.")
        delta = inteiro(delta, "Direção")
        if delta not in (-1, 1) or ident not in self.combate.ordem:
            raise ValueError("Participante ou direção inválida.")
        ordem, atual = self.combate.ordem, self.combate.atual
        origem = ordem.index(ident)
        destino = origem + delta
        if not 0 <= destino < len(ordem):
            return
        ordem[origem], ordem[destino] = ordem[destino], ordem[origem]
        self.combate.indice = ordem.index(atual)
        self.ordem_manual = True

    def alternar_combate(self):
        if not self.modo_combate and not self.em_cena:
            raise ValueError("Adicione ao menos um personagem à cena.")
        self.modo_combate = not self.modo_combate
        if self.modo_combate:
            self.sincronizar_ordem()
        return self.modo_combate

    def proximo_turno(self):
        if not self.modo_combate:
            raise ValueError("Ative o modo de combate primeiro.")
        self.combate.avancar()

    def reiniciar_encontro(self):
        self.sincronizar_ordem()
        self.combate.indice, self.combate.rodada = 0, 1

    def registrar_rolagem(self, registro: str):
        self.historico = [texto(registro, "Registro", 2000), *self.historico][:100]


@dataclass
class Sessao:
    nome: str = "Nova sessão"
    campanha: str = ""
    escudo: EscudoSessao = field(default_factory=EscudoSessao)
    # Bibliotecas modulares ativas nesta mesa (ids). None = ainda não
    # escolhido nesta mesa: valem as bibliotecas marcadas como padrão
    # (ativa=True), o que também migra mesas antigas sem o campo.
    bibliotecas_ativas: list | None = None
    id: str = field(default_factory=novo_id)

    def __post_init__(self):
        self.nome = texto(self.nome, "Sessão")
        self.id = id_seguro(self.id)
        if not isinstance(self.campanha, str) or len(self.campanha) > 120:
            raise ValueError("Campanha deve ter até 120 caracteres.")
        self.campanha = self.campanha.strip()
        if not isinstance(self.escudo, EscudoSessao):
            raise ValueError("Escudo inválido.")
        if self.bibliotecas_ativas is not None:
            if not isinstance(self.bibliotecas_ativas, list) or not all(
                    isinstance(i, str) for i in self.bibliotecas_ativas):
                raise ValueError("Bibliotecas ativas inválidas.")
            from .bibliotecas import id_biblioteca
            self.bibliotecas_ativas = list(dict.fromkeys(
                id_biblioteca(i) for i in self.bibliotecas_ativas))
        self.escudo.validar()

    def to_dict(self):
        return {"versao": 3, **asdict(self)}

    @classmethod
    def from_dict(cls, dados):
        if not isinstance(dados, dict) or type(dados.get("versao")) is not int or dados["versao"] not in (2, 3):
            raise ValueError("Esperado formato de sessão versão 2 ou 3.")
        dados = dict(dados)
        dados.pop("versao")
        conhecidos = {f for f in cls.__dataclass_fields__}
        dados = {k: v for k, v in dados.items() if k in conhecidos}
        return cls(**{**dados, "escudo": EscudoSessao.from_dict(dados["escudo"])})

    @classmethod
    def carregar_dict(cls, dados):
        return cls.from_dict(dados)

    def duplicar(self, nome: str):
        copia = Sessao.carregar_dict(self.to_dict())
        copia.id, copia.nome = novo_id(), texto(nome, "Sessão")
        mapa = {}
        for p in copia.escudo.personagens:
            ident = p.id
            p.ficha = copiar_ficha(p.ficha, novos_ids=True)
            mapa[ident] = p.id
        copia.escudo.em_cena = [mapa[i] for i in copia.escudo.em_cena]
        copia.escudo.combate.ordem = [mapa[i] for i in copia.escudo.combate.ordem]
        return copia


@dataclass
class ModeloInimigo:
    ficha: PersonagemGURPS
    descricao: str = ""
    id: str = field(default_factory=novo_id)

    def __post_init__(self):
        self.id = id_seguro(self.id)
        self.descricao = descricao_valida(self.descricao)
        if not isinstance(self.ficha, PersonagemGURPS):
            raise ValueError("Ficha do modelo inválida.")

    @classmethod
    def from_dict(cls, dados):
        dados = dict(dados)
        dados["ficha"] = PersonagemGURPS.from_dict(dados["ficha"])
        return cls(**dados)


@dataclass
class BibliotecaInimigos:
    modelos: list[ModeloInimigo] = field(default_factory=list)

    def validar(self):
        if not isinstance(self.modelos, list) or not all(isinstance(m, ModeloInimigo) for m in self.modelos):
            raise ValueError("Lista de modelos inválida.")
        if len({m.id for m in self.modelos}) != len(self.modelos):
            raise ValueError("IDs de modelos duplicados.")
        for m in self.modelos:
            ModeloInimigo.from_dict(asdict(m))

    def to_dict(self):
        self.validar()
        return {"versao": 3, "modelos": [asdict(m) for m in self.modelos]}

    @classmethod
    def from_dict(cls, dados):
        if not isinstance(dados, dict) or type(dados.get("versao")) is not int or dados["versao"] not in (2, 3):
            raise ValueError("Formato da biblioteca deve ser versão 2 ou 3.")
        if not isinstance(dados.get("modelos"), list) or set(dados) != {"versao", "modelos"}:
            raise ValueError("Biblioteca inválida.")
        resultado = cls([ModeloInimigo.from_dict(d) for d in dados["modelos"]])
        resultado.validar()
        return resultado

    def obter(self, ident):
        for m in self.modelos:
            if m.id == ident:
                return m
        raise ValueError("Modelo não encontrado.")

    def adicionar(self, ficha, descricao=""):
        modelo = ModeloInimigo(copiar_ficha(ficha, novos_ids=True, restaurar=True), descricao)
        modelo.ficha.tipo = "NPC"
        self.modelos.append(modelo)
        return modelo

    def instanciar(self, ident, sessao: Sessao, quantidade=1) -> list[PersonagemSessao]:
        quantidade = inteiro(quantidade, "Quantidade", 1)
        if quantidade > 100:
            raise ValueError("Insira até 100 inimigos por operação.")
        modelo = self.obter(ident)
        nomes = {p.ficha.nome.casefold() for p in sessao.escudo.personagens}
        base = modelo.ficha.nome[:105]
        resultado, numero = [], 1
        # Prepara todas as cópias antes de alterar a sessão.
        for _ in range(quantidade):
            while f"{base} #{numero}".casefold() in nomes:
                numero += 1
            ficha = copiar_ficha(modelo.ficha, novos_ids=True, restaurar=True)
            ficha.nome, ficha.tipo = f"{base} #{numero}", "NPC"
            nomes.add(ficha.nome.casefold())
            numero += 1
            resultado.append(PersonagemSessao(ficha, "Inimigo", origem_modelo=modelo.id))
        sessao.escudo.personagens.extend(resultado)
        sessao.escudo.em_cena.extend(p.id for p in resultado)
        if sessao.escudo.modo_combate:
            sessao.escudo.sincronizar_ordem()
        return resultado
