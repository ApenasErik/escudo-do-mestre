"""Controlador desktop das duas edições, sobre o mesmo código/regras.

Completa (mestre): sessões, hub/cena/combate, elenco e biblioteca de
inimigos. Jogador (``edicao="jogador"``, entrada ``escudo_jogador.py``):
só fichas próprias, bibliotecas, testes 3d6 e sobre — as páginas e
ações do mestre nem são construídas, e os dados ficam em pasta própria
(ver ``gurps.jogador``). Editor, modelo e intercâmbio são os mesmos.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from copy import deepcopy
from .apresentacao import Apresentacao
from .ux import PilhaDesfazer
from .janelas import preparar_janela, controles_janela, DialogoTexto
from tkinter import filedialog, messagebox
import customtkinter as ctk

from .armazenamento import RepositorioSessoes, ErroArquivo
from .modelo import PersonagemGURPS, texto, inteiro
from .sessoes import BibliotecaInimigos, Sessao, EQUIPES, ESTADOS, copiar_ficha
from .widgets import ACENTO, BORDA, FUNDO, MUTED, OURO, PAINEL, TEXTO, VERMELHO, Componentes
from .dialogos import (ConsultaFicha, DialogoDescricao, DialogoPontosIniciais,
                      DialogoSelecaoFichas)
from .editor import EditorFicha
from .hub import CartaoPersonagem, RoladorSessao
from .widgets import CaixaSelecao, Quadro, RolagemEstavel, Rotulo
from .painel_ataque import PainelAtaque
from .caminhos import pasta_dados_jogador_padrao, pasta_dados_padrao
from .jogador import ColecaoJogador, RepositorioJogador
from . import intercambio
from .bibliotecas import BibliotecaCampanha, ler_biblioteca
from .bibliotecas_ui import DialogoBiblioteca, GerenciadorEntradas
from .marca import NOME_JOGADOR, VERSAO_APP, VERSAO_JOGADOR, aplicar_icone
import json as _json


class EscudoMestreApp(ctk.CTk, Apresentacao):
    # Fichas/histórico da edição Jogador (coleção vazia na completa).
    @property
    def fichas(self):
        return self.colecao_jogador.fichas

    @fichas.setter
    def fichas(self, valor):
        self.colecao_jogador.fichas = list(valor)

    @property
    def historico_testes(self):
        return self.colecao_jogador.historico_testes

    def __init__(self, raiz=None, edicao="completa"):
        if edicao not in ("completa", "jogador"):
            raise ValueError(f"Edição desconhecida: {edicao!r}")
        self.edicao = edicao
        self.jogador = edicao == "jogador"
        self.colecao_jogador = ColecaoJogador()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        super().__init__()
        self.title(f"{NOME_JOGADOR} v{VERSAO_JOGADOR} — GURPS 4ª Edição"
                   if self.jogador else
                   f"Escudo do Mestre v{VERSAO_APP} — GURPS 4ª Edição · Sessões")
        aplicar_icone(self)
        self.configure(fg_color=FUNDO)
        preparar_janela(self,(1366,860),(420,560))  # até formato celular
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        if raiz is None:
            raiz = (pasta_dados_jogador_padrao() if self.jogador
                    else pasta_dados_padrao())
        self.repo = (RepositorioJogador(raiz) if self.jogador
                     else RepositorioSessoes(raiz))
        self.sessao, self.sujo, self.editor = None, False, None
        self.cartoes, self.mapa_modelos = {}, {}
        self.acoes_desfazer = PilhaDesfazer()
        self.catalogo, self.problemas = [], []
        self.pagina = "Minhas fichas" if self.jogador else "Sessões"
        self._resize_job = None
        self._fechando = False
        self._layout_cartoes = None
        self._tamanho_janela = None
        erro_biblioteca = ""
        self.biblioteca = None  # biblioteca de inimigos: só na completa
        if not self.jogador:
            try:
                self.biblioteca = self.repo.carregar_biblioteca()
            except ErroArquivo as exc:
                self.biblioteca = BibliotecaInimigos()
                erro_biblioteca = str(exc)
        else:
            try:
                self.colecao_jogador = self.repo.carregar()
            except ErroArquivo as exc:
                # Arquivo preservado e bloqueado para gravação (DocumentoJSON).
                erro_biblioteca = str(exc)
        self.bibliotecas, self.problemas_bibliotecas = [], []
        try:
            self.bibliotecas, self.problemas_bibliotecas = \
                self.repo.listar_bibliotecas()
        except ErroArquivo as exc:
            erro_biblioteca = erro_biblioteca or str(exc)
        self._construir()
        self._render_bibliotecas()
        if self.jogador:
            self._render_fichas_jogador()
            self._render_testes_jogador()
            self.rolador.atualizar_jogador(self.fichas, self.historico_testes)
            self.mostrar("Minhas fichas")
        else:
            self._catalogo()
            self._render_biblioteca()
            self._render_elenco()
            self._render_cena()
            self.mostrar("Sessões")
        self.after_idle(lambda: self.adaptar_layout())
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.bind("<Control-s>", self._atalho_salvar)
        self.bind("<Control-k>", self.abrir_busca)
        self.bind("<Control-Return>", self._atalho_rolar)
        self.bind("<Escape>", self._atalho_fechar)
        self.bind("<Configure>", self._redimensionar, add=True)
        if erro_biblioteca:
            self.after(150, lambda: messagebox.showerror(
                "Fichas preservadas" if self.jogador else "Biblioteca preservada",
                erro_biblioteca, parent=self))


    def _contexto(self):
        if self.jogador:
            n = len(self.fichas)
            self.contexto.configure(
                text=f"Minhas fichas\n{n} ficha{'s' if n != 1 else ''}")
            self.subtitulo.configure(text=f"Jogador  ›  {self.pagina}")
            self.estado_salvo.configure(
                text="● Alterações não salvas" if self.sujo else "✓ Fichas salvas")
            self.title(f"{'* ' if self.sujo else ''}{NOME_JOGADOR} "
                       f"v{VERSAO_JOGADOR} — {self.pagina}")
            self.atualizar_desfazer()
            return
        s = self.sessao
        self.contexto.configure(text=f"{s.campanha or 'Campanha livre'}\n{s.nome}" if s else "Nenhuma sessão aberta")
        self.subtitulo.configure(text=f"Sessões  ›  {s.nome}  ›  {self.pagina}" if s else "Organize suas campanhas em sessões independentes.")
        self.estado_salvo.configure(text=("● Alterações não salvas" if self.sujo else "✓ Sessão salva") if s else "Abra uma sessão para jogar.")
        self.title(f"{'* ' if self.sujo else ''}Escudo do Mestre v{VERSAO_APP} — {s.nome if s else 'Sessões'}")
        self.atualizar_desfazer()

    def _catalogo(self):
        if self.jogador:
            return  # sem mesas/sessões nesta edição
        self.catalogo, self.problemas = self.repo.listar()
        self._render_sessoes()


    def dialogo_sessao(self, editar=False):
        if self.jogador:
            return None  # ação do mestre: não existe no Jogador
        if not self.validar_cena():
            return
        janela = ctk.CTkToplevel(self)
        janela.title("Renomear sessão" if editar else "Criar sessão")
        preparar_janela(janela,(560,310),(420,280))
        janela.transient(self)
        janela.configure(fg_color=FUNDO)
        janela.grid_columnconfigure(0, weight=1)
        nome = self._entrada(janela, "Nome da sessão", 0, 0, self.sessao.nome if editar else "Nova sessão")
        campanha = self._entrada(janela, "Campanha (opcional)", 1, 0, self.sessao.campanha if editar else "")
        def aplicar():
            try:
                if editar:
                    candidato = Sessao.from_dict(self.sessao.to_dict())
                    candidato.nome = texto(nome.get(), "Sessão")
                    candidato.campanha = campanha.get()
                    candidato = Sessao.from_dict(candidato.to_dict())
                    self.repo.salvar(candidato)
                    self.sessao, self.sujo = candidato, False
                    self._render_tudo()
                elif not self.criar_sessao(nome.get(), campanha.get()):
                    return
                janela.destroy()
                self._catalogo()
            except (ValueError, ErroArquivo) as exc:
                messagebox.showerror("Confira a sessão", str(exc), parent=janela)
        self._botao(janela, "Salvar", aplicar, 2, primary=True)
        controles_janela(janela,3)
        janela.after(60, janela.grab_set)

    def criar_sessao(self, nome, campanha=""):
        if self.jogador:
            return None  # ação do mestre: não existe no Jogador
        if not self._antes_trocar():
            return False
        try:
            nova = Sessao(nome, campanha)
            nova.bibliotecas_ativas = [b.id for b in self.bibliotecas if b.ativa]
            sessao = self.repo.criar(nova)
        except (ValueError, ErroArquivo) as exc:
            self._erro(exc)
            return False
        self.sessao, self.sujo = sessao, False
        self.acoes_desfazer.limpar(sessao.id)
        self._render_tudo()
        self._catalogo()
        self.mostrar("Escudo da Sessão")
        return True

    def renomear_ativa(self):
        if self._exigir_sessao():
            self.dialogo_sessao(editar=True)

    def recarregar(self):
        if not self._exigir_sessao():
            return False
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return False
        if not messagebox.askyesno("Recarregar sessão", "Reabrir a versão gravada e descartar alterações locais?", parent=self):
            return False
        try:
            sessao = self.repo.abrir(self.sessao.id)
        except (ErroArquivo, ValueError) as exc:
            self._erro(exc)
            return False
        self.sessao, self.sujo = sessao, False
        self.acoes_desfazer.limpar(sessao.id)
        self._render_tudo()
        self._catalogo()
        return True

    def abrir_sessao(self, ident):
        if not self._antes_trocar():
            return False
        try:
            sessao = self.repo.abrir(ident)
        except (ValueError, ErroArquivo) as exc:
            self._erro(exc)
            return False
        self.sessao, self.sujo = sessao, False
        self.acoes_desfazer.limpar(sessao.id)
        self._render_tudo()
        self.mostrar("Escudo da Sessão")
        self.status.configure(text=f"Sessão aberta: {sessao.nome}")
        return True

    def duplicar_dialogo(self, ident):
        nome = DialogoTexto(self, text="Nome da nova sessão:", title="Duplicar sessão").get_input()
        if nome is not None:
            self.duplicar_sessao(ident, nome)

    def duplicar_sessao(self, ident, nome):
        if not self._antes_trocar():
            return False
        try:
            origem = self.repo.abrir(ident)
            self.sessao = self.repo.criar(origem.duplicar(nome))
        except (ValueError, ErroArquivo) as exc:
            self._erro(exc)
            return False
        self.sujo = False
        self._render_tudo()
        self._catalogo()
        self.mostrar("Escudo da Sessão")
        return True

    def importar(self, versao):
        if not self._antes_trocar():
            return
        caminho = filedialog.askopenfilename(parent=self, title=f"Importar JSON v{versao}", filetypes=[("JSON ou backup", "*.json *.bak")])
        if not caminho:
            return
        try:
            self.sessao = (self.repo.importar_v1(caminho, "Sessão importada") if versao == 1 else self.repo.importar_v2(caminho))
        except (ValueError, ErroArquivo) as exc:
            self._erro(exc)
            return
        self.sujo = False
        self._render_tudo()
        self._catalogo()
        self.mostrar("Escudo da Sessão")
        self.status.configure(text="Importação concluída. O arquivo de origem foi preservado.")

    def _render_tudo(self):
        self._render_elenco()
        self._render_cena()
        self._modelos_rapidos()
        self._contexto()


    # ── Edição Jogador: fichas próprias ─────────────────────────────────
    def _obter_ficha_jogador(self, ident):
        return self.colecao_jogador.obter(ident)

    def _render_jogador(self):
        self._render_fichas_jogador()
        self._render_testes_jogador()
        if hasattr(self, "rolador"):
            self.rolador.atualizar_jogador(self.fichas, self.historico_testes)
        self._contexto()

    def registrar_teste_jogador(self, registro):
        self.colecao_jogador.registrar_teste(registro)
        self._render_testes_jogador()

    def testar_ficha(self, ident):
        self.mostrar("Testes")
        chave = next((k for k, v in self.rolador.mapa_pessoas.items()
                      if v == ident), None)
        if chave:
            self.rolador.pessoa.set(chave)
            self.rolador.alvos()
        self.rolador.definir_expandido(True)

    def duplicar_ficha(self, ident):
        if not self.jogador:
            return
        copia = copiar_ficha(self._obter_ficha_jogador(ident), novos_ids=True)
        nomes = {f.nome.casefold() for f in self.fichas}
        base_nome, n = f"{copia.nome} (cópia)", 2
        copia.nome = base_nome
        while copia.nome.casefold() in nomes:
            copia.nome = f"{base_nome} {n}"
            n += 1
        self.fichas.append(copia)
        self.marcar()
        self._render_jogador()
        self.status.configure(text=f"Ficha duplicada: {copia.nome}.")
        return copia

    def nova_ficha(self):
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return self.editor
        if self.jogador:
            if not self.validar_cena():
                return
            def salvar_jogador(ficha):
                ficha.tipo = "Personagem"
                self.fichas.append(ficha)
                self.marcar()
                self._render_jogador()
                self.status.configure(text=f"Ficha criada: {ficha.nome}.")
            def criar_jogador(pontos, limite, _motivo=""):
                ficha = PersonagemGURPS(pontos_iniciais=pontos,
                                        limite_desvantagens=limite)
                self.editor = EditorFicha(self, ficha, salvar_jogador,
                                          jogador=True)
            self.etapa_pontos = DialogoPontosIniciais(
                self, criar_jogador, titulo="Nova ficha — pontos iniciais")
            return self.etapa_pontos
        if not self._exigir_sessao() or not self.validar_cena():
            return
        ident_sessao = self.sessao.id
        def salvar(ficha):
            self._mesma_sessao(ident_sessao)
            self.sessao.escudo.adicionar(ficha, "Jogador" if ficha.tipo == "Personagem" else "Inimigo")
            self.marcar()
            self._render_elenco()
        def criar(pontos, limite, _motivo=""):
            ficha = PersonagemGURPS(pontos_iniciais=pontos, limite_desvantagens=limite)
            self.editor = EditorFicha(self, ficha, salvar)
        self.etapa_pontos = DialogoPontosIniciais(
            self, criar, titulo="Nova ficha — pontos iniciais")
        return self.etapa_pontos

    def editar_ficha(self, ident):
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return self.editor
        if not self.validar_cena():
            return
        if self.jogador:
            def salvar_jogador(ficha):
                ficha.tipo = "Personagem"
                for pos, atual in enumerate(self.fichas):
                    if atual.id == ident:
                        self.fichas[pos] = ficha
                        break
                else:
                    raise ValueError("A ficha não existe mais.")
                self.marcar()
                self._render_jogador()
            self.editor = EditorFicha(self, self._obter_ficha_jogador(ident),
                                      salvar_jogador, jogador=True)
            return self.editor
        ident_sessao = self.sessao.id
        def salvar(ficha):
            self._mesma_sessao(ident_sessao)
            self.sessao.escudo.atualizar_ficha(ficha)
            self.marcar()
            self._render_elenco()
            self._render_cena()
        self.editor = EditorFicha(self, self.sessao.escudo.obter(ident).ficha, salvar)
        return self.editor

    def _mesma_sessao(self, ident):
        if not self.sessao or self.sessao.id != ident:
            raise ValueError("A sessão ativa mudou. Reabra a ficha na sessão correta.")

    def consultar(self, ident):
        if self.jogador:
            return ConsultaFicha(self, self._obter_ficha_jogador(ident))
        return ConsultaFicha(self, self.sessao.escudo.obter(ident))

    def excluir_ficha(self, ident):
        if not self.validar_cena(): return
        if self.jogador:
            ficha = self._obter_ficha_jogador(ident)
            if not messagebox.askyesno(
                    "Excluir ficha",
                    f"Excluir {ficha.nome} das suas fichas? "
                    "Você poderá desfazer.", parent=self):
                return False
            indice = self.fichas.index(ficha)
            copia = deepcopy(ficha)
            self.fichas.remove(ficha)
            def restaurar():
                if any(f.id == ident for f in self.fichas):
                    raise ValueError("A ficha já foi restaurada.")
                self.fichas.insert(min(indice, len(self.fichas)), copia)
                self.marcar()
                self._render_jogador()
            self.acoes_desfazer.adicionar("jogador", f"Excluir {ficha.nome}",
                                          restaurar)
            self.marcar()
            self._render_jogador()
            self.status.configure(
                text=f"{ficha.nome} excluída. Use Desfazer para recuperar.")
            return True
        escudo=self.sessao.escudo
        registro=escudo.obter(ident)
        if not messagebox.askyesno("Excluir ficha", f"Excluir {registro.ficha.nome} desta sessão? Você poderá desfazer.", parent=self): return
        sid=self.sessao.id
        copia=deepcopy(registro)
        indice=escudo.personagens.index(registro)
        cena=escudo.em_cena.index(ident) if ident in escudo.em_cena else None
        turno=escudo.combate.ordem.index(ident) if ident in escudo.combate.ordem else None
        def restaurar():
            self._mesma_sessao(sid)
            e=self.sessao.escudo
            if any(r.id==ident for r in e.personagens): raise ValueError("A ficha já foi restaurada.")
            e.personagens.insert(min(indice,len(e.personagens)),deepcopy(copia))
            if cena is not None:
                atual=e.combate.atual
                e.em_cena.insert(min(cena,len(e.em_cena)),ident)
                e.sincronizar_ordem()
                if e.ordem_manual and turno is not None:
                    e.combate.ordem.remove(ident)
                    e.combate.ordem.insert(min(turno,len(e.combate.ordem)),ident)
                    if atual in e.combate.ordem:e.combate.indice=e.combate.ordem.index(atual)
            self.marcar();self._render_tudo()
        escudo.excluir(ident)
        self.acoes_desfazer.adicionar(sid,f"Excluir {registro.ficha.nome}",restaurar)
        self.marcar();self._render_tudo()
        self.status.configure(text=f"{registro.ficha.nome} removido. Use Desfazer para recuperar.")

    def alternar_cena(self, ident):
        if not self.validar_cena():
            return
        e = self.sessao.escudo
        e.sair(ident) if ident in e.em_cena else e.entrar(ident)
        self.marcar()
        self._render_elenco()
        self._render_cena()

    def sair_cena(self, ident):
        self.alternar_cena(ident)

    def seletor_elenco(self):
        if not self._exigir_sessao() or not self.validar_cena():
            return
        janela = ctk.CTkToplevel(self)
        janela.title("Adicionar personagens à cena")
        preparar_janela(janela,(560,520),(420,350))
        janela.transient(self)
        janela.configure(fg_color=FUNDO)
        janela.grid_columnconfigure(0, weight=1)
        janela.grid_rowconfigure(1, weight=1)
        self._label(janela, "Escolha jogadores, aliados e NPCs", 0, size=19)
        rolagem = RolagemEstavel(janela, fg_color=PAINEL)
        rolagem.grid(row=1, column=0, sticky="nsew", padx=12, pady=10)
        lista = rolagem.conteudo
        lista.grid_columnconfigure(0, weight=1)
        selecoes = {}
        registros = [r for r in self.sessao.escudo.personagens if r.id not in self.sessao.escudo.em_cena]
        if not registros:
            self._label(lista, "Todos já estão em cena. Crie fichas no menu Personagens.", 0, color=MUTED)
        for row, r in enumerate(registros):
            var = tk.BooleanVar(value=False)
            check = CaixaSelecao(lista, text=f"{r.ficha.nome} · {r.equipe}", variable=var)
            check.grid(row=row, column=0, sticky="w", padx=12, pady=10)
            selecoes[r.id] = var
        def aplicar():
            for ident, var in selecoes.items():
                if var.get():
                    self.sessao.escudo.entrar(ident)
            self.marcar()
            self._render_tudo()
            janela.destroy()
        self._botao(janela, "Adicionar selecionados", aplicar, 2, primary=True)
        controles_janela(janela,3)
        janela.after(50, janela.grab_set)


    def _redimensionar(self, evento):
        if evento.widget is self and (evento.width, evento.height) != self._tamanho_janela:
            self._tamanho_janela = (evento.width, evento.height)
            self._agendar_cartoes()

    def _agendar_cartoes(self):
        if self._fechando:return
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(100, self._apos_resize)

    def _apos_resize(self):
        self._resize_job = None
        # Reflow com debounce: arrastar a borda não reconstrói a cada pixel.
        from .widgets import largura_logica
        self.adaptar_layout(largura_logica(self))

    def _atualizar_hub(self):
        s = self.sessao
        modo = bool(s and s.escudo.modo_combate)
        self.modo_label.configure(text="Combate" if modo else "Cena livre", text_color=TEXTO)
        self.modo_botao.configure(text="Desativar combate" if modo else "Ativar modo de combate", state="normal" if s and s.escudo.em_cena else "disabled", border_color=OURO if s and s.escudo.em_cena else BORDA, text_color=OURO if s and s.escudo.em_cena else MUTED)
        if modo:
            self.acoes_combate.grid()
            combate = s.escudo.combate
            atual = s.escudo.obter(combate.atual).ficha.nome if combate.atual else "sem participantes"
            self.turno_label.configure(text=f"Rodada {combate.rodada} · Vez de {atual} · Ordem {'manual' if s.escudo.ordem_manual else 'por Velocidade/DX'}", wraplength=420)
        else:
            self.acoes_combate.grid_remove()
            self.turno_label.configure(text=f"{len(s.escudo.em_cena) if s else 0} participantes em cena")
        for ident, card in self.cartoes.items():
            card.atualizar(modo and s.escudo.combate.atual == ident)
        self.rolador.atualizar(s)
        self.ataque.atualizar(s)
        if modo:
            if not self.ataque.winfo_ismapped():
                self.ataque.pack(fill='x', padx=14, pady=7, before=self.cena_label)
        else:
            self.ataque.pack_forget()

    def vital(self, ident, campo, valor):
        if self.jogador:
            self._obter_ficha_jogador(ident).alterar(campo, valor)
            self.marcar()
            self._render_fichas_jogador()
            return
        self.sessao.escudo.obter(ident).ficha.alterar(campo, valor)
        self.marcar()
        if ident in self.cartoes:
            self.cartoes[ident].atualizar(self.sessao.escudo.modo_combate and self.sessao.escudo.combate.atual==ident)
        self.ataque.atualizar(self.sessao)

    def estado(self, ident, valor):
        if valor not in ESTADOS:
            raise ValueError("Status inválido.")
        self.sessao.escudo.obter(ident).estado = valor
        self.marcar()
        self._atualizar_hub()

    def equipe(self, ident, valor):
        if valor not in EQUIPES:
            raise ValueError("Equipe inválida.")
        self.sessao.escudo.obter(ident).equipe = valor
        self.marcar()
        self._atualizar_hub()
        self._render_elenco()

    def alternar_combate(self):
        if not self._exigir_sessao() or not self.validar_cena():
            return
        try:
            self.sessao.escudo.alternar_combate()
        except ValueError as exc:
            self._erro(exc)
            return
        self.marcar()
        self.ataque.nova_acao()
        self._dispor_cartoes()
        self._atualizar_hub()

    def proximo_turno(self):
        if self.sessao and self.validar_cena():
            try:
                self.sessao.escudo.proximo_turno()
                self.marcar()
                self._atualizar_hub()
            except ValueError as exc:
                self._erro(exc)

    def reordenar(self):
        if self.sessao and self.validar_cena():
            self.sessao.escudo.reordenar()
            self.marcar()
            self._dispor_cartoes()
            self._atualizar_hub()

    def mover_turno(self, ident, delta):
        if self.sessao and self.validar_cena():
            try:
                self.sessao.escudo.mover_turno(ident, delta)
                self.marcar()
                self._dispor_cartoes()
                self._atualizar_hub()
            except ValueError as exc:
                self._erro(exc)

    def reiniciar_encontro(self):
        if self.sessao and self.validar_cena() and messagebox.askyesno("Novo encontro", "Voltar à rodada 1? PV/PF e status serão mantidos.", parent=self):
            self.sessao.escudo.reiniciar_encontro()
            self.marcar()
            self._dispor_cartoes()
            self._atualizar_hub()


    def _modelos_rapidos(self):
        if not hasattr(self, "modelo_menu"):
            return
        anterior = self.mapa_modelos.get(self.modelo_menu.get())
        self.mapa_modelos = {f"{n+1}. {m.ficha.nome}": m.id for n, m in enumerate(self.biblioteca.modelos)}
        valores = list(self.mapa_modelos) or ["Crie uma ficha modelo na biblioteca"]
        self.modelo_menu.configure(values=valores)
        self.modelo_menu.set(next((k for k,v in self.mapa_modelos.items() if v == anterior), valores[0]))

    def _salvar_biblioteca(self, copia):
        self.repo.salvar_biblioteca(copia)
        self.biblioteca = copia
        self._render_biblioteca()
        self.status.configure(text="Biblioteca salva. As fichas em cena continuam independentes.")

    def novo_modelo(self):
        if self.jogador:
            return None  # ação do mestre: não existe no Jogador
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return self.editor
        def salvar(ficha):
            copia = BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
            copia.adicionar(ficha)
            self._salvar_biblioteca(copia)
        def criar(pontos, limite, _motivo=""):
            ficha = PersonagemGURPS(nome="Novo inimigo", tipo="NPC",
                                    pontos_iniciais=pontos, limite_desvantagens=limite)
            self.editor = EditorFicha(self, ficha, salvar, modelo=True)
        self.etapa_pontos = DialogoPontosIniciais(
            self, criar, titulo="Nova ficha modelo — pontos iniciais")
        return self.etapa_pontos

    def editar_modelo(self, ident):
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return self.editor
        def salvar(ficha):
            copia = BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
            copia.obter(ident).ficha = copiar_ficha(ficha, restaurar=True)
            copia.obter(ident).ficha.tipo = "NPC"
            self._salvar_biblioteca(copia)
        self.editor = EditorFicha(self, self.biblioteca.obter(ident).ficha, salvar, modelo=True)
        return self.editor

    def descrever_modelo(self, ident):
        m = self.biblioteca.obter(ident)
        def salvar(descricao):
            copia = BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
            copia.obter(ident).descricao = descricao
            try:
                self._salvar_biblioteca(copia)
            except ErroArquivo as exc:
                raise ValueError(str(exc)) from exc
        return DialogoDescricao(self, m.ficha.nome, m.descricao, salvar)

    def excluir_modelo(self, ident):
        if not messagebox.askyesno("Excluir ficha modelo", "Excluir da biblioteca? Inimigos em cena serão mantidos. Você poderá desfazer.", parent=self): return
        original=deepcopy(self.biblioteca.obter(ident))
        indice=self.biblioteca.modelos.index(self.biblioteca.obter(ident))
        copia=BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
        copia.modelos=[m for m in copia.modelos if m.id!=ident]
        try:self._salvar_biblioteca(copia)
        except ErroArquivo as exc:self._erro(exc);return
        def restaurar():
            copia=BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
            if any(m.id==ident for m in copia.modelos):raise ValueError("A ficha modelo já foi restaurada.")
            copia.modelos.insert(min(indice,len(copia.modelos)),deepcopy(original))
            self._salvar_biblioteca(copia)
        self.acoes_desfazer.adicionar('biblioteca',f'Excluir {original.ficha.nome}',restaurar)
        self.atualizar_desfazer()

    def para_biblioteca(self, ident):
        if not self.validar_cena():
            return
        copia = BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
        copia.adicionar(self.sessao.escudo.obter(ident).ficha)
        try:
            self._salvar_biblioteca(copia)
        except ErroArquivo as exc:
            self._erro(exc)

    def quantidade_dialogo(self, ident):
        if not self._exigir_sessao():
            return
        valor = DialogoTexto(self, text="Quantos inimigos adicionar à cena? (1 a 100)", title="Adicionar ficha modelo à cena").get_input()
        if valor is not None:
            self.instanciar(ident, valor)

    def instanciar_selecionado(self):
        ident = self.mapa_modelos.get(self.modelo_menu.get())
        if ident is None:
            self._erro("Crie primeiro uma ficha modelo na Biblioteca de Inimigos.")
            return
        self.instanciar(ident, self.quantidade.get())

    def instanciar(self, ident, quantidade=1):
        if not self._exigir_sessao() or not self.validar_cena():
            return []
        try:
            resultado = self.biblioteca.instanciar(ident, self.sessao, quantidade)
        except ValueError as exc:
            self._erro(exc)
            return []
        self.marcar()
        self._render_tudo()
        self.mostrar("Escudo da Sessão")
        self.status.configure(text=f"{len(resultado)} inimigo(s) adicionados à cena. O turno atual foi preservado.")
        return resultado

    def validar_cena(self):
        if self.jogador:
            for editores in getattr(self, "editores_vitais", {}).values():
                for e in editores.values():
                    if e.erro:
                        self._erro(e.erro)
                        return False
            return True
        for card in self.cartoes.values():
            for e in card.editores.values():
                if e.erro:
                    self._erro(e.erro)
                    return False
        return True

    def _exigir_sessao(self):
        if self.sessao:
            return True
        messagebox.showinfo("Selecione uma sessão", "Crie ou abra uma sessão primeiro.", parent=self)
        self.mostrar("Sessões")
        return False

    def _erro(self, exc):
        messagebox.showerror("Confira a operação", str(exc), parent=self)

    def marcar(self):
        self.sujo = True
        self._contexto()

    def salvar(self):
        if self.editor and self.editor.winfo_exists():
            if not self.editor.salvar():
                return False
        if self.jogador:
            if not self.validar_cena():
                return False
            try:
                self.repo.salvar(self.colecao_jogador)
            except ErroArquivo as exc:
                self._erro(exc)
                return False
            self.sujo = False
            self._contexto()
            self.status.configure(
                text=f"Fichas salvas às {datetime.now():%H:%M:%S}.")
            return True
        if not self.sessao:
            return True
        if not self.validar_cena():
            return False
        try:
            self.repo.salvar(self.sessao)
        except ErroArquivo as exc:
            self._erro(exc)
            return False
        self.sujo = False
        self._contexto()
        self._catalogo()
        self.status.configure(text=f"Sessão salva às {datetime.now():%H:%M:%S}: {self.sessao.nome}")
        return True

    def _antes_trocar(self):
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return False
        return self.validar_cena() and (not self.sujo or self.salvar())

    # ── Mesas: exportar / importar / deletar ────────────────────────────
    def exportar(self, ident=None):
        """Exporta a mesa (aberta ou da lista) inteira num JSON só."""
        if self.jogador:
            return None  # sem mesas nesta edição
        if ident is None:
            if not self._exigir_sessao() or not self.validar_cena():
                return
            sessao = self.sessao
        else:
            try:
                sessao = self.sessao if self.sessao and self.sessao.id == ident \
                    else self.repo.carregar(ident)
            except (ErroArquivo, ValueError) as exc:
                self._erro(exc)
                return
        caminho = filedialog.asksaveasfilename(
            parent=self, title=f"Exportar mesa — {sessao.nome}",
            initialfile=intercambio.nome_arquivo(sessao.nome + " mesa"),
            defaultextension=".json", filetypes=[("Mesa JSON", "*.json")])
        if not caminho:
            return
        try:
            Path(caminho).write_text(
                _json.dumps(intercambio.exportar_mesa(sessao, self.biblioteca,
                                                     self.bibliotecas),
                            ensure_ascii=False, indent=2), encoding="utf-8")
            self.status.configure(
                text=f"Mesa “{sessao.nome}” exportada com "
                     f"{len(sessao.escudo.personagens)} fichas.")
        except OSError as exc:
            self._erro(exc)

    def importar_mesa(self):
        if self.jogador:
            return None  # ação do mestre: não existe no Jogador
        caminho = filedialog.askopenfilename(
            parent=self, title="Importar mesa",
            filetypes=[("Mesa/sessão JSON", "*.json *.bak")])
        if not caminho:
            return
        try:
            sessao, modelos, previa, bibliotecas = intercambio.ler_mesa_completa(
                Path(caminho).read_text(encoding="utf-8"))
        except Exception as exc:
            messagebox.showerror("Importar mesa", str(exc), parent=self)
            return
        duplicada = any(s["nome"].casefold() == sessao.nome.casefold()
                        for s in self.catalogo)
        if duplicada:
            resposta = messagebox.askyesnocancel(
                "Mesa com mesmo nome",
                f"Prévia:\n{previa['resumo']}\n\nJá existe uma mesa chamada "
                f"“{sessao.nome}”.\nSim = substituir (a atual vai para a lixeira) · "
                "Não = manter as duas · Cancelar = não importar.", parent=self)
            if resposta is None:
                return
            estrategia = "substituir" if resposta else "manter"
        elif not messagebox.askyesno(
                "Importar mesa", f"Prévia:\n{previa['resumo']}\n\nImportar e abrir?",
                parent=self):
            return
        else:
            estrategia = "manter"
        self._importar_mesa(sessao, modelos, estrategia, bibliotecas)

    def _importar_mesa(self, sessao, modelos=(), estrategia="manter", bibliotecas=()):
        if not self._antes_trocar():
            return None
        try:
            # Modelos ligados ao elenco entram na biblioteca se ainda não existem.
            novos = [m for m in modelos
                     if all(m.id != atual.id for atual in self.biblioteca.modelos)]
            if novos:
                copia = BibliotecaInimigos.from_dict(self.biblioteca.to_dict())
                copia.modelos.extend(novos)
                self._salvar_biblioteca(copia)
            # Bibliotecas ligadas à mesa entram se ainda não existem aqui.
            for biblioteca in bibliotecas:
                if all(b.id != biblioteca.id for b in self.bibliotecas):
                    self.repo.salvar_biblioteca_campanha(biblioteca)
                    self.bibliotecas.append(biblioteca)
            if bibliotecas and sessao.bibliotecas_ativas is None:
                sessao.bibliotecas_ativas = [b.id for b in bibliotecas]
            self._render_bibliotecas()
            importada = self.repo.importar_mesa(sessao, estrategia)
        except (ErroArquivo, ValueError) as exc:
            self._erro(exc)
            return None
        self._catalogo()
        self.abrir_sessao(importada.id)
        self.status.configure(text=f"Mesa “{importada.nome}” importada e aberta.")
        return importada

    def excluir_mesa(self, ident):
        info = next((s for s in self.catalogo if s["id"] == ident), None)
        nome = info["nome"] if info else "esta mesa"
        aberta = bool(self.sessao and self.sessao.id == ident)
        aviso = f"Excluir a mesa “{nome}”"
        if info:
            aviso += f" ({info['personagens']} fichas)"
        aviso += "?\nEla vai para a lixeira dos dados e você poderá desfazer."
        if aberta:
            aviso += "\nÉ a mesa aberta: ela será fechada."
            if self.sujo:
                aviso += " As alterações não salvas serão perdidas."
        if not messagebox.askyesno("Excluir mesa", aviso, parent=self):
            return False
        return self._excluir_mesa(ident)

    def _excluir_mesa(self, ident):
        aberta = bool(self.sessao and self.sessao.id == ident)
        if aberta and self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return False
        try:
            lixeira = self.repo.excluir(ident)
        except ErroArquivo as exc:
            self._erro(exc)
            return False
        nome = self.sessao.nome if aberta else next(
            (s["nome"] for s in self.catalogo if s["id"] == ident), "Mesa")
        if aberta:
            self.sessao, self.sujo = None, False
            self.cartoes = {}
            self._render_tudo()
        def restaurar():
            self.repo.restaurar(lixeira)
            self._catalogo()
        self.acoes_desfazer.adicionar("sessoes", f"Excluir mesa {nome}", restaurar)
        self._catalogo()
        self.mostrar("Sessões")
        self.status.configure(
            text=f"Mesa “{nome}” excluída. Use Desfazer para recuperar.")
        return True


    # ── Exportar / importar fichas ──────────────────────────────────────
    def _ficha_por_id(self, ident, modelo=False):
        if self.jogador:
            return self._obter_ficha_jogador(ident)
        if modelo:
            return self.biblioteca.obter(ident).ficha
        return self.sessao.escudo.obter(ident).ficha

    def exportar_ficha(self, ident, modelo=False):
        try:
            ficha = self._ficha_por_id(ident, modelo)
        except Exception as exc:
            self._erro(exc); return
        caminho = filedialog.asksaveasfilename(parent=self, title="Exportar ficha",
            initialfile=intercambio.nome_arquivo(ficha.nome), defaultextension=".json",
            filetypes=[("Ficha JSON", "*.json")])
        if not caminho: return
        origem = "jogador" if self.jogador else "biblioteca" if modelo else "sessao"
        Path(caminho).write_text(_json.dumps(intercambio.exportar_ficha(ficha, origem),
                                              ensure_ascii=False, indent=2), encoding="utf-8")
        self.status.configure(text=f"Ficha {ficha.nome} exportada.")

    def exportar_html(self, ident, modelo=False):
        try:
            ficha = self._ficha_por_id(ident, modelo)
        except Exception as exc:
            self._erro(exc); return
        caminho = filedialog.asksaveasfilename(parent=self, title="Ficha imprimível",
            initialfile=intercambio.nome_arquivo(ficha.nome, "html"), defaultextension=".html",
            filetypes=[("HTML", "*.html")])
        if not caminho: return
        Path(caminho).write_text(intercambio.ficha_html(ficha), encoding="utf-8")
        self.status.configure(text=f"Ficha imprimível de {ficha.nome} gerada.")

    def exportar_pacote(self, modelo=False):
        fichas = ([m.ficha for m in self.biblioteca.modelos] if modelo
                  else [r.ficha for r in self.sessao.escudo.personagens] if self.sessao else [])
        if not fichas:
            messagebox.showinfo("Exportar fichas", "Não há fichas para exportar.", parent=self); return
        caminho = filedialog.asksaveasfilename(parent=self, title="Exportar pacote de fichas",
            initialfile="fichas-escudo.json", defaultextension=".json", filetypes=[("Pacote JSON", "*.json")])
        if not caminho: return
        Path(caminho).write_text(_json.dumps(intercambio.exportar_pacote(fichas, "biblioteca" if modelo else "sessao"),
                                              ensure_ascii=False, indent=2), encoding="utf-8")
        self.status.configure(text=f"{len(fichas)} ficha(s) exportada(s).")

    def importar_fichas(self, modelo=False):
        caminho = filedialog.askopenfilename(parent=self, title="Importar ficha(s)",
            filetypes=[("Ficha/pacote/sessão JSON", "*.json")])
        if not caminho: return
        try:
            novas = intercambio.ler_documento(Path(caminho).read_text(encoding="utf-8"))
        except Exception as exc:
            messagebox.showerror("Importar fichas", str(exc), parent=self); return
        previas = "\n".join("• " + intercambio.previa(f, caminho)["resumo"] for f in novas)
        existentes = ([m.ficha for m in self.biblioteca.modelos] if modelo
                      else [r.ficha for r in self.sessao.escudo.personagens] if self.sessao else [])
        duplicados = [f.nome for f in novas if any(e.nome.casefold() == f.nome.casefold() for e in existentes)]
        estrategia = "manter"
        if duplicados:
            resposta = messagebox.askyesnocancel("Fichas com mesmo nome",
                f"Prévia:\n{previas}\n\nJá existe: {', '.join(duplicados)}.\n"
                "Sim = substituir · Não = manter as duas com sufixo · Cancelar = não importar.", parent=self)
            if resposta is None: return
            estrategia = "substituir" if resposta else "manter"
        elif not messagebox.askyesno("Importar fichas", f"Prévia:\n{previas}\n\nImportar?", parent=self):
            return
        aceitas, substituidas = intercambio.resolver_duplicados(novas, existentes, estrategia)
        try:
            for ficha in substituidas:
                if modelo:
                    alvo = next(m for m in self.biblioteca.modelos if m.ficha.nome.casefold() == ficha.nome.casefold())
                    self.biblioteca.modelos.remove(alvo)
                else:
                    alvo = next(r for r in self.sessao.escudo.personagens if r.ficha.nome.casefold() == ficha.nome.casefold())
                    self.sessao.escudo.excluir(alvo.id)
            for ficha in aceitas:
                ficha.id = __import__("uuid").uuid4().__str__()
                if modelo:
                    self.biblioteca.adicionar(ficha)
                else:
                    self.sessao.escudo.adicionar(ficha)
        except Exception as exc:
            self._erro(exc); return
        if modelo:
            self._salvar_biblioteca(self.biblioteca)
        else:
            self.marcar()
        self._render_tudo()
        self.status.configure(text=f"{len(aceitas)} ficha(s) importada(s).")

    # ── Edição Jogador: importar / exportar fichas ───────────────────────
    def exportar_pacote_jogador(self, caminho=None):
        if not self.fichas:
            messagebox.showinfo("Exportar fichas",
                                "Você ainda não tem fichas para exportar.",
                                parent=self)
            return None
        if caminho is None:
            caminho = filedialog.asksaveasfilename(
                parent=self, title="Exportar minhas fichas",
                initialfile="minhas-fichas.json", defaultextension=".json",
                filetypes=[("Pacote JSON", "*.json")])
            if not caminho:
                return None
        Path(caminho).write_text(
            _json.dumps(intercambio.exportar_pacote(self.fichas, "jogador"),
                        ensure_ascii=False, indent=2), encoding="utf-8")
        self.status.configure(
            text=f"{len(self.fichas)} ficha(s) exportada(s). "
                 "Abrem na versão completa do mestre.")
        return caminho

    def importar_fichas_jogador(self, caminho=None):
        """Importa ficha/pacote/sessão/mesa completa, oferecendo as fichas.

        Numa mesa completa, só as fichas do elenco são oferecidas (NPCs
        desmarcados), com as bibliotecas ligadas acompanhando; cena,
        combate e dados do mestre não entram nem são alterados.
        """
        if caminho is None:
            caminho = filedialog.askopenfilename(
                parent=self, title="Importar ficha(s)",
                filetypes=[("Ficha/pacote/mesa JSON", "*.json *.bak")])
            if not caminho:
                return None
        try:
            fichas, bibliotecas, origem = intercambio.ler_fichas_e_bibliotecas(
                Path(caminho).read_text(encoding="utf-8"))
        except Exception as exc:
            messagebox.showerror("Importar fichas", str(exc), parent=self)
            return None
        self.dialogo_importar = DialogoSelecaoFichas(
            self, fichas,
            lambda escolhidas: self._importar_selecionadas(
                escolhidas, bibliotecas, origem),
            origem=origem)
        return self.dialogo_importar

    def _importar_selecionadas(self, escolhidas, bibliotecas=(), origem=""):
        if not escolhidas:
            self.status.configure(text="Nenhuma ficha selecionada para importar.")
            return []
        duplicados = [f.nome for f in escolhidas
                      if any(e.nome.casefold() == f.nome.casefold()
                             for e in self.fichas)]
        estrategia = "manter"
        if duplicados:
            resposta = messagebox.askyesnocancel(
                "Fichas com mesmo nome",
                f"Já existe: {', '.join(duplicados)}.\n"
                "Sim = substituir · Não = manter as duas com sufixo · "
                "Cancelar = não importar.", parent=self)
            if resposta is None:
                return []
            estrategia = "substituir" if resposta else "manter"
        aceitas, substituidas = intercambio.resolver_duplicados(
            escolhidas, self.fichas, estrategia)
        for ficha in substituidas:
            alvo = next(e for e in self.fichas
                        if e.nome.casefold() == ficha.nome.casefold())
            self.fichas.remove(alvo)
        for ficha in aceitas:
            ficha.id = __import__("uuid").uuid4().__str__()
            ficha.tipo = "Personagem"  # no Jogador, toda ficha é própria
            self.fichas.append(ficha)
        novas_bibliotecas = 0
        for biblioteca in bibliotecas:
            if all(b.id != biblioteca.id for b in self.bibliotecas):
                try:
                    self.repo.salvar_biblioteca_campanha(biblioteca)
                except ErroArquivo as exc:
                    self._erro(exc)
                    continue
                self.bibliotecas.append(biblioteca)
                novas_bibliotecas += 1
        if novas_bibliotecas:
            self.bibliotecas.sort(key=lambda b: b.nome.casefold())
            self._render_bibliotecas()
        self.marcar()
        self._render_jogador()
        self.status.configure(
            text=f"{len(aceitas)} ficha(s) importada(s)"
                 + (f" de {origem}" if origem else "")
                 + (f" · {novas_bibliotecas} biblioteca(s) ligada(s)"
                    if novas_bibliotecas else "") + ".")
        return aceitas

    # ── Bibliotecas modulares de campanha ────────────────────────────────
    def bibliotecas_ativas(self):
        """Ativas na mesa aberta; sem escolha na mesa, valem as padrão."""
        if self.sessao is not None and self.sessao.bibliotecas_ativas is not None:
            ids = set(self.sessao.bibliotecas_ativas)
            return [b for b in self.bibliotecas if b.id in ids]
        return [b for b in self.bibliotecas if b.ativa]

    def biblioteca_ativa(self, biblioteca):
        return any(b.id == biblioteca.id for b in self.bibliotecas_ativas())

    def _salvar_biblioteca_campanha(self, biblioteca):
        self.repo.salvar_biblioteca_campanha(biblioteca)
        for pos, atual in enumerate(self.bibliotecas):
            if atual.id == biblioteca.id:
                self.bibliotecas[pos] = biblioteca
                break
        else:
            self.bibliotecas.append(biblioteca)
        self.bibliotecas.sort(key=lambda b: b.nome.casefold())
        self._render_bibliotecas()

    def alternar_biblioteca(self, biblioteca):
        try:
            if self.sessao is not None:
                ativas = [b.id for b in self.bibliotecas_ativas()]
                if biblioteca.id in ativas:
                    ativas.remove(biblioteca.id)
                else:
                    ativas.append(biblioteca.id)
                self.sessao.bibliotecas_ativas = ativas
                self.marcar()
            else:
                copia = BibliotecaCampanha.from_dict(biblioteca.to_dict())
                copia.ativa = not copia.ativa
                self._salvar_biblioteca_campanha(copia)
                biblioteca = copia
        except (ErroArquivo, ValueError) as exc:
            self._erro(exc)
            return
        self._render_bibliotecas()
        self.status.configure(
            text=f"Biblioteca “{biblioteca.nome}” "
                 f"{'ativada' if self.biblioteca_ativa(biblioteca) else 'desativada'}"
                 + (" para suas fichas." if self.jogador else
                    f" na mesa {self.sessao.nome}." if self.sessao
                    else " como padrão para mesas novas."))

    def nova_biblioteca(self):
        def salvar(biblioteca):
            try:
                self._salvar_biblioteca_campanha(biblioteca)
            except (ErroArquivo, ValueError) as exc:
                self._erro(exc)
                return
            self.status.configure(text=f"Biblioteca “{biblioteca.nome}” criada.")
            self.gerenciar_entradas(biblioteca)
        return DialogoBiblioteca(self, BibliotecaCampanha(), salvar)

    def editar_biblioteca(self, biblioteca):
        def salvar(nova):
            try:
                self._salvar_biblioteca_campanha(nova)
            except (ErroArquivo, ValueError) as exc:
                self._erro(exc)
        return DialogoBiblioteca(self, biblioteca, salvar)

    def gerenciar_entradas(self, biblioteca):
        def salvar(atualizada):
            try:
                self._salvar_biblioteca_campanha(atualizada)
            except (ErroArquivo, ValueError) as exc:
                self._erro(exc)
        return GerenciadorEntradas(self, biblioteca, salvar)

    def exportar_biblioteca(self, biblioteca):
        caminho = filedialog.asksaveasfilename(
            parent=self, title=f"Exportar biblioteca — {biblioteca.nome}",
            initialfile=intercambio.nome_arquivo(biblioteca.nome + " biblioteca"),
            defaultextension=".json", filetypes=[("Biblioteca JSON", "*.json")])
        if not caminho:
            return
        try:
            Path(caminho).write_text(
                _json.dumps(biblioteca.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8")
            self.status.configure(text=f"Biblioteca “{biblioteca.nome}” exportada.")
        except OSError as exc:
            self._erro(exc)

    def importar_biblioteca(self):
        caminho = filedialog.askopenfilename(
            parent=self, title="Importar biblioteca",
            filetypes=[("Biblioteca JSON", "*.json *.bak")])
        if not caminho:
            return
        try:
            biblioteca = ler_biblioteca(Path(caminho).read_text(encoding="utf-8"))
        except Exception as exc:
            messagebox.showerror("Importar biblioteca", str(exc), parent=self)
            return
        existente = next((b for b in self.bibliotecas
                          if b.id == biblioteca.id
                          or b.nome.casefold() == biblioteca.nome.casefold()), None)
        if existente:
            resposta = messagebox.askyesnocancel(
                "Biblioteca já existe",
                f"Prévia: {biblioteca.nome} · {biblioteca.resumo()}\n\n"
                f"Já existe “{existente.nome}”.\n"
                "Sim = substituir · Não = manter as duas · Cancelar = não importar.",
                parent=self)
            if resposta is None:
                return
            if resposta:
                biblioteca.id = existente.id
            else:
                from uuid import uuid4
                biblioteca.id = str(uuid4())
                nomes = {b.nome.casefold() for b in self.bibliotecas}
                n = 2
                while f"{biblioteca.nome} ({n})".casefold() in nomes:
                    n += 1
                biblioteca.nome = f"{biblioteca.nome} ({n})"
        elif not messagebox.askyesno(
                "Importar biblioteca",
                f"Prévia: {biblioteca.nome} · {biblioteca.resumo()}\n\nImportar?",
                parent=self):
            return
        try:
            self._salvar_biblioteca_campanha(biblioteca)
        except (ErroArquivo, ValueError) as exc:
            self._erro(exc)
            return
        self.status.configure(text=f"Biblioteca “{biblioteca.nome}” importada.")

    def remover_biblioteca(self, biblioteca):
        if not messagebox.askyesno(
                "Remover biblioteca",
                f"Remover “{biblioteca.nome}” ({biblioteca.resumo()})?\n"
                "Ela vai para a lixeira dos dados e você poderá desfazer. "
                "Fichas que já usam o conteúdo não mudam.", parent=self):
            return False
        try:
            lixeira = self.repo.excluir_biblioteca_campanha(biblioteca.id)
        except ErroArquivo as exc:
            self._erro(exc)
            return False
        self.bibliotecas = [b for b in self.bibliotecas if b.id != biblioteca.id]
        if self.sessao is not None and self.sessao.bibliotecas_ativas:
            if biblioteca.id in self.sessao.bibliotecas_ativas:
                self.sessao.bibliotecas_ativas.remove(biblioteca.id)
                self.marcar()
        def restaurar():
            self.repo.restaurar_biblioteca_campanha(lixeira)
            self.bibliotecas, _ = self.repo.listar_bibliotecas()
            self._render_bibliotecas()
        self.acoes_desfazer.adicionar("bibliotecas",
                                      f"Remover biblioteca {biblioteca.nome}",
                                      restaurar)
        self._render_bibliotecas()
        self.atualizar_desfazer()
        self.status.configure(
            text=f"Biblioteca “{biblioteca.nome}” removida. Use Desfazer para recuperar.")
        return True

    def fechar(self):
        if self.editor and self.editor.winfo_exists():
            self.editor.cancelar()
            if self.editor.winfo_exists():return
        vitais_erro = (any(e.erro for editores in
                           getattr(self, "editores_vitais", {}).values()
                           for e in editores.values())
                       if self.jogador else
                       any(e.erro for c in self.cartoes.values()
                           for e in c.editores.values()))
        if self.sujo or vitais_erro:
            resposta = messagebox.askyesnocancel(
                "Salvar fichas" if self.jogador else "Salvar sessão",
                "Salvar suas fichas antes de fechar?" if self.jogador
                else "Salvar a sessão antes de fechar?", parent=self)
            if resposta is None or (resposta and not self.salvar()):
                return
        self.destroy()

    def contexto_desfazer(self):
        if self.jogador:
            return 'bibliotecas' if self.pagina == 'Bibliotecas' else 'jogador'
        if self.pagina == 'Biblioteca de Inimigos':
            return 'biblioteca'
        if self.pagina == 'Bibliotecas':
            return 'bibliotecas'
        if self.pagina == 'Sessões':
            return 'sessoes'
        return self.sessao.id if self.sessao else None

    def atualizar_desfazer(self):
        if not hasattr(self,'undo_btn'):return
        item=self.acoes_desfazer.ultimo(self.contexto_desfazer())
        self.undo_btn.configure(state='normal' if item else 'disabled', text='Desfazer exclusão' if item else 'Desfazer')

    def desfazer(self):
        if self.editor and self.editor.winfo_exists():return self.editor.desfazer()
        if not self.validar_cena():return False
        try:
            ok=self.acoes_desfazer.desfazer(self.contexto_desfazer())
            self.atualizar_desfazer()
            if ok:self.status.configure(text='Exclusão desfeita. As demais alterações foram mantidas.')
            return ok
        except (ValueError,ErroArquivo) as exc:self._erro(exc);return False

    def _atalho_salvar(self,_=None):
        self.salvar();return 'break'

    def _atalho_rolar(self,_=None):
        if self.editor and self.editor.winfo_exists():
            return 'break'
        self.rolador.definir_expandido(True)  # recolhido: expande e rola
        self.rolador.rolar();return 'break'

    def _atalho_fechar(self,_=None):
        if self.editor and self.editor.winfo_exists():self.editor.cancelar()
        return 'break'

    def destroy(self):
        self._fechando=True
        # A janela é dona de todos os timers deste interpretador Tk, inclusive
        # os de escala/tema do CTk. Evita callbacks em widgets já destruídos.
        for ident in self.tk.call('after','info'):
            self.after_cancel(ident)
        super().destroy()
