"""Edição Jogador: coleção de fichas próprias, sem mesas/cena/combate.

Os dados vivem numa pasta própria (``dados-jogador`` ao lado do código ou
``%APPDATA%\\Escudo do Mestre — Jogador\\dados-jogador`` no executável
instalado), separados dos dados da versão completa: abrir o Jogador nunca
lê nem altera as mesas do mestre.

Formato em disco (``fichas.json``), versionado e validado por inteiro antes
de gravar (mesmo ``DocumentoJSON`` atômico das sessões)::

    {"formato": "escudo-jogador", "versao": 1,
     "fichas": [<PersonagemGURPS.to_dict()>, ...],
     "historico_testes": ["<registro 3d6>", ...]}

As fichas são exatamente as mesmas da versão completa: exportar daqui e
importar lá (e vice-versa) usa o formato ``escudo-ficha`` de
``gurps.intercambio``, sem conversão. As bibliotecas modulares de campanha
ficam em ``bibliotecas/`` dentro da mesma pasta, reaproveitando o
repositório existente — mas nenhuma biblioteca de inimigos é criada.
"""
from __future__ import annotations

from pathlib import Path

from .armazenamento import DocumentoJSON, RepositorioSessoes
from .modelo import PersonagemGURPS, texto

FORMATO_JOGADOR = "escudo-jogador"
VERSAO_FORMATO_JOGADOR = 1
MAX_HISTORICO_TESTES = 100


class ColecaoJogador:
    """Fichas próprias + histórico de testes 3d6 do jogador."""

    def __init__(self, fichas=None, historico_testes=None):
        self.fichas: list[PersonagemGURPS] = list(fichas or [])
        self.historico_testes: list[str] = list(historico_testes or [])
        self.validar()

    def validar(self):
        if not all(isinstance(f, PersonagemGURPS) for f in self.fichas):
            raise ValueError("Coleção de fichas inválida.")
        ids = [f.id for f in self.fichas]
        if len(ids) != len(set(ids)):
            raise ValueError("Há fichas com o mesmo identificador.")
        for ficha in self.fichas:
            PersonagemGURPS.from_dict(ficha.to_dict())
        if not isinstance(self.historico_testes, list) \
                or len(self.historico_testes) > MAX_HISTORICO_TESTES:
            raise ValueError("Histórico de testes inválido.")
        if any(not isinstance(r, str) or len(r) > 2000
               for r in self.historico_testes):
            raise ValueError("Registro de teste inválido.")

    def obter(self, ident) -> PersonagemGURPS:
        for ficha in self.fichas:
            if ficha.id == ident:
                return ficha
        raise ValueError("Ficha não encontrada.")

    def registrar_teste(self, registro: str):
        self.historico_testes = [texto(registro, "Registro", 2000),
                                 *self.historico_testes][:MAX_HISTORICO_TESTES]

    def to_dict(self) -> dict:
        return {"formato": FORMATO_JOGADOR, "versao": VERSAO_FORMATO_JOGADOR,
                "fichas": [f.to_dict() for f in self.fichas],
                "historico_testes": list(self.historico_testes)}

    @classmethod
    def from_dict(cls, dados) -> "ColecaoJogador":
        if not isinstance(dados, dict):
            raise ValueError("Arquivo de fichas do jogador inválido.")
        if dados.get("formato") not in (None, FORMATO_JOGADOR):
            raise ValueError("Arquivo não é da edição Jogador.")
        fichas_brutas = dados.get("fichas", [])
        if not isinstance(fichas_brutas, list):
            raise ValueError("Lista de fichas inválida.")
        fichas = [PersonagemGURPS.from_dict(f) for f in fichas_brutas]
        return cls(fichas, dados.get("historico_testes", []))


class RepositorioJogador:
    """Persistência da edição Jogador, isolada da versão completa."""

    def __init__(self, raiz: str | Path):
        self.raiz = Path(raiz).expanduser().resolve()
        self.documento = DocumentoJSON(self.raiz / "fichas.json",
                                       ColecaoJogador.from_dict,
                                       ColecaoJogador)
        # Só para as bibliotecas modulares (bibliotecas/<id>.json na mesma
        # pasta). Nenhum método de sessão/inimigos é chamado a partir daqui.
        self._bibliotecas = RepositorioSessoes(self.raiz)

    def carregar(self) -> ColecaoJogador:
        return self.documento.carregar()

    def salvar(self, colecao: ColecaoJogador):
        self.documento.salvar(colecao)

    # Bibliotecas modulares de campanha (catálogo do editor).
    def listar_bibliotecas(self):
        return self._bibliotecas.listar_bibliotecas()

    def salvar_biblioteca_campanha(self, biblioteca):
        return self._bibliotecas.salvar_biblioteca_campanha(biblioteca)

    def excluir_biblioteca_campanha(self, ident):
        return self._bibliotecas.excluir_biblioteca_campanha(ident)

    def restaurar_biblioteca_campanha(self, caminho_lixeira):
        return self._bibliotecas.restaurar_biblioteca_campanha(caminho_lixeira)
