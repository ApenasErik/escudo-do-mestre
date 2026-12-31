"""Arquivos independentes por sessão, JSON atômico e importação v1 sem sobrescrever.

dados/sessoes/<uuid>/sessao.json contém Escudo > Personagens + cena/combate.
dados/biblioteca/inimigos.json contém somente modelos reutilizáveis.
O catálogo é obtido das pastas; não há índice global que possa ficar inconsistente.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from .legado import ErroArquivo, RepositorioJSON
from .sessoes import BibliotecaInimigos, EscudoSessao, PersonagemSessao, Sessao, id_seguro
from .bibliotecas import BibliotecaCampanha, biblioteca_basica, id_biblioteca


class DocumentoJSON:
    def __init__(self, caminho: Path, decodificar, padrao):
        self.caminho = Path(caminho).resolve()
        self.decodificar, self.padrao = decodificar, padrao
        self.original: bytes | None = None
        self.bloqueado = False

    def carregar(self):
        try:
            if not self.caminho.exists():
                self.original, self.bloqueado = None, False
                return self.padrao()
            bruto = self.caminho.read_bytes()
            def constante_invalida(valor):
                raise ValueError(f"Constante numérica inválida: {valor}")
            dados = json.loads(bruto.decode("utf-8-sig"), parse_constant=constante_invalida)
            obj = self.decodificar(dados)
            self.original, self.bloqueado = bruto, False
            return obj
        except (ValueError, TypeError, KeyError, OSError, UnicodeError, OverflowError, RecursionError) as exc:
            self.bloqueado = True
            raise ErroArquivo(f"Não foi possível ler {self.caminho.name}: {exc}. O original foi preservado.") from exc

    def salvar(self, objeto):
        if self.bloqueado:
            raise ErroArquivo("Arquivo bloqueado após erro de leitura. Recupere o backup ou escolha outra pasta de dados.")
        try:
            dados = objeto.to_dict()
            self.decodificar(dados)  # validação integral antes de tocar no disco
            atual = self.caminho.read_bytes() if self.caminho.exists() else None
            if atual != self.original:
                raise ErroArquivo("O arquivo mudou fora deste aplicativo. Salve uma cópia ou reabra a sessão para evitar sobrescrever alterações.")
            bruto = json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            if atual is not None:
                RepositorioJSON._gravar_atomico(self.caminho.with_suffix(".json.bak"), atual)
            RepositorioJSON._gravar_atomico(self.caminho, bruto)
            self.original = bruto
        except (OSError, ValueError, TypeError, KeyError) as exc:
            raise ErroArquivo(f"Não foi possível salvar {self.caminho.name}: {exc}") from exc


class RepositorioSessoes:
    def __init__(self, raiz: str | Path):
        self.raiz = Path(raiz).expanduser().resolve()
        self.documentos: dict[str, DocumentoJSON] = {}
        self.biblioteca_documento = DocumentoJSON(self.raiz/"biblioteca"/"inimigos.json",
                                                 BibliotecaInimigos.from_dict, BibliotecaInimigos)

    def caminho(self, ident):
        return self.raiz/"sessoes"/id_seguro(ident)/"sessao.json"

    def _documento(self, ident):
        def nao_encontrada():
            raise ValueError("Sessão não encontrada.")
        return DocumentoJSON(self.caminho(ident), Sessao.from_dict, nao_encontrada)

    def listar(self):
        """Lê sessões uma a uma; mantém só metadados no catálogo da interface."""
        catalogo, problemas = [], []
        for path in sorted((self.raiz/"sessoes").glob("*/sessao.json")):
            try:
                ident = id_seguro(path.parent.name)
                sessao = self._documento(ident).carregar()
                if sessao.id != ident:
                    raise ValueError("ID do arquivo difere da pasta.")
                catalogo.append({"id": ident, "nome": sessao.nome, "campanha": sessao.campanha,
                                 "personagens": len(sessao.escudo.personagens), "cena": len(sessao.escudo.em_cena),
                                 "atualizado": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")})
            except (ErroArquivo, ValueError) as exc:
                problemas.append(f"{path.parent.name}: {exc}")
        return sorted(catalogo, key=lambda s: (s["campanha"].casefold(), s["nome"].casefold())), problemas

    def abrir(self, ident) -> Sessao:
        documento = self._documento(ident)
        sessao = documento.carregar()
        if sessao.id != ident:
            raise ErroArquivo("A identidade da sessão não corresponde à pasta.")
        self.documentos[ident] = documento
        return sessao

    def criar(self, sessao: Sessao):
        if self.caminho(sessao.id).exists():
            raise ErroArquivo("Já existe uma sessão com este ID.")
        doc = self._documento(sessao.id)
        doc.salvar(sessao)
        self.documentos[sessao.id] = doc
        return sessao

    def salvar(self, sessao: Sessao):
        if sessao.id not in self.documentos:
            raise ErroArquivo("Abra ou crie a sessão antes de salvar.")
        self.documentos[sessao.id].salvar(sessao)

    # ── Bibliotecas modulares de campanha ────────────────────────────────
    # dados/bibliotecas/<id>.json, separadas das mesas. A biblioteca básica
    # é semeada só quando a pasta ainda não existe: removida, não volta.
    def _pasta_bibliotecas(self):
        return self.raiz / "bibliotecas"

    def _documento_biblioteca(self, ident):
        return DocumentoJSON(self._pasta_bibliotecas() / f"{id_biblioteca(ident)}.json",
                             BibliotecaCampanha.from_dict, lambda: None)

    def listar_bibliotecas(self):
        pasta = self._pasta_bibliotecas()
        if not pasta.is_dir():
            pasta.mkdir(parents=True, exist_ok=True)
            self.salvar_biblioteca_campanha(biblioteca_basica())
        bibliotecas, problemas = [], []
        for path in sorted(pasta.glob("*.json")):
            try:
                biblioteca = DocumentoJSON(path, BibliotecaCampanha.from_dict,
                                           lambda: None).carregar()
                if biblioteca is None or biblioteca.id != path.stem:
                    raise ValueError("ID do arquivo difere do nome.")
                bibliotecas.append(biblioteca)
            except (ErroArquivo, ValueError) as exc:
                problemas.append(f"{path.name}: {exc}")
        return sorted(bibliotecas, key=lambda b: b.nome.casefold()), problemas

    def salvar_biblioteca_campanha(self, biblioteca):
        pasta = self._pasta_bibliotecas()
        pasta.mkdir(parents=True, exist_ok=True)
        documento = self._documento_biblioteca(biblioteca.id)
        if documento.caminho.exists():
            documento.carregar()  # preserva arquivo inválido / detecta mudança externa
        documento.salvar(biblioteca)
        return biblioteca

    def excluir_biblioteca_campanha(self, ident):
        """Move para dados/lixeira/ (desfazível), como as mesas."""
        caminho = self._documento_biblioteca(ident).caminho
        if not caminho.is_file():
            raise ErroArquivo("Biblioteca não encontrada.")
        lixeira = self.raiz / "lixeira"
        lixeira.mkdir(parents=True, exist_ok=True)
        destino = lixeira / f"biblioteca-{ident}__{datetime.now():%Y%m%d-%H%M%S}.json"
        n = 2
        while destino.exists():
            destino = lixeira / f"biblioteca-{ident}__{datetime.now():%Y%m%d-%H%M%S}-{n}.json"
            n += 1
        shutil.move(str(caminho), str(destino))
        return destino

    def restaurar_biblioteca_campanha(self, caminho_lixeira):
        origem = Path(caminho_lixeira)
        biblioteca = DocumentoJSON(origem, BibliotecaCampanha.from_dict,
                                   lambda: None).carregar()
        if biblioteca is None:
            raise ErroArquivo("Biblioteca excluída não encontrada na lixeira.")
        destino = self._documento_biblioteca(biblioteca.id).caminho
        if destino.exists():
            raise ErroArquivo("Já existe uma biblioteca com este ID; restauração cancelada.")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origem), str(destino))
        return biblioteca.id

    def carregar_biblioteca(self):
        return self.biblioteca_documento.carregar()

    def salvar_biblioteca(self, biblioteca):
        self.biblioteca_documento.salvar(biblioteca)

    def importar_v1(self, caminho, nome="Sessão importada", campanha=""):
        origem = Path(caminho)
        if not origem.is_file():
            raise ErroArquivo("Arquivo de origem não encontrado.")
        personagens, combate = RepositorioJSON(origem).carregar()
        registros = [PersonagemSessao(p, "Jogador" if p.tipo == "Personagem" else "Inimigo") for p in personagens]
        cena = list(combate.ordem) if combate.ordem else [p.id for p in personagens]
        escudo = EscudoSessao(registros, cena, bool(combate.ordem), combate)
        sessao = Sessao(nome, campanha, escudo)
        return self.criar(sessao)

    def importar_v2(self, caminho):
        origem = DocumentoJSON(Path(caminho), Sessao.from_dict, lambda: None)
        sessao = origem.carregar()
        if sessao is None:
            raise ErroArquivo("Arquivo não encontrado.")
        # Importação sempre cria outra identidade: não sobrescreve sessões locais.
        return self.criar(sessao.duplicar(sessao.nome))

    def exportar(self, sessao, caminho):
        caminho = Path(caminho).resolve()
        if caminho == self.caminho(sessao.id).resolve():
            self.salvar(sessao)
            return
        doc = DocumentoJSON(caminho, Sessao.from_dict, lambda: None)
        if caminho.exists():
            doc.carregar()  # preserva um arquivo existente inválido
        doc.salvar(sessao)


    # ── Mesas: importar / exportar / deletar (com lixeira) ───────────────
    def carregar(self, ident) -> Sessao:
        """Lê uma mesa sem registrá-la como aberta (para exportar da lista)."""
        sessao = self._documento(ident).carregar()
        if sessao.id != ident:
            raise ErroArquivo("A identidade da sessão não corresponde à pasta.")
        return sessao

    def importar_mesa(self, sessao: Sessao, estrategia="manter") -> Sessao:
        """Grava a mesa importada com identidade nova, sem sobrescrever nada.

        estrategia: 'manter' (nome ganha sufixo se já existir), 'substituir'
        (a mesa de mesmo nome vai para a lixeira) ou 'cancelar' (ValueError).
        """
        if estrategia not in ("manter", "substituir", "cancelar"):
            raise ErroArquivo("Estratégia de mesa duplicada inválida.")
        catalogo, _ = self.listar()
        nomes = {s["nome"].casefold(): s for s in catalogo}
        existente = nomes.get(sessao.nome.casefold())
        nome = sessao.nome
        if existente:
            if estrategia == "cancelar":
                raise ErroArquivo(f"Já existe uma mesa chamada “{sessao.nome}”.")
            if estrategia == "substituir":
                self.excluir(existente["id"])
            else:
                n = 2
                while f"{sessao.nome} ({n})".casefold() in nomes:
                    n += 1
                nome = f"{sessao.nome} ({n})"
        return self.criar(sessao.duplicar(nome))

    def excluir(self, ident) -> Path:
        """Move a mesa para dados/lixeira/ (desfazível), sem apagar de vez."""
        pasta = self.caminho(ident).parent
        if not pasta.is_dir():
            raise ErroArquivo("Mesa não encontrada.")
        lixeira = self.raiz / "lixeira"
        lixeira.mkdir(parents=True, exist_ok=True)
        destino = lixeira / f"{ident}__{datetime.now():%Y%m%d-%H%M%S}"
        n = 2
        while destino.exists():
            destino = lixeira / f"{ident}__{datetime.now():%Y%m%d-%H%M%S}-{n}"
            n += 1
        shutil.move(str(pasta), str(destino))
        self.documentos.pop(ident, None)
        return destino

    def restaurar(self, caminho_lixeira) -> str:
        """Desfaz a exclusão: devolve a pasta da mesa para sessoes/<id>."""
        origem = Path(caminho_lixeira)
        ident = id_seguro(origem.name.split("__")[0])
        destino = self.caminho(ident).parent
        if destino.exists():
            raise ErroArquivo("Já existe uma mesa com este ID; restauração cancelada.")
        if not (origem / "sessao.json").is_file():
            raise ErroArquivo("A mesa excluída não foi encontrada na lixeira.")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origem), str(destino))
        return ident
