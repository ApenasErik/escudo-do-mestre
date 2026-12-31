"""Casca da janela: barra lateral, cabeçalho, páginas e navegação.

Redesenho 2026-12-30 (limpo + dinâmico): uma janela só; cada página tem
barra de ferramentas fixa no topo e conteúdo com rolagem abaixo; trocar de
tela é instantâneo; o editor ocupa a área de conteúdo inteira.
"""
import tkinter as tk
import customtkinter as ctk
from .widgets import (Componentes, Quadro, RolagemEstavel, Rotulo, FUNDO, PAINEL,
                      PAINEL2, BORDA, TEXTO, MUTED, OURO, VERMELHO, LATERAL,
                      FONTE, botao, largura_logica, colunas_cartoes, ponto_quebra,
                      quebra_dinamica, EditorNumero, BarraProgresso)
from .ux import Icone, EstadoVazio, GradeCards, CartaoLista, Dica, menu_acoes
from .hub import RoladorSessao, CartaoPersonagem
from .painel_ataque import PainelAtaque
from .janelas import preparar_janela
from .marca import VERSAO_APP, VERSAO_JOGADOR, carregar_logo

# Edição Jogador: só fichas próprias, bibliotecas, testes e sobre.
# Nenhuma página de mestre (sessões/escudo/cena/combate/inimigos) existe aqui.
PAGINAS_JOGADOR = (('Minhas fichas', 'Minhas fichas', 'pessoa', 'Fichas'),
                   ('Bibliotecas', 'Bibliotecas', 'livro', 'Bibliotecas'),
                   ('Testes', 'Testes', 'dados', 'Testes'),
                   ('Sobre', 'Sobre', 'info', 'Sobre'))

PAGINAS = (('Sessões', 'Sessões', 'mochila', 'Sessões'),
           ('Escudo da Sessão', 'Escudo da sessão', 'escudo', 'Escudo'),
           ('Personagens', 'Personagens', 'pessoa', 'Elenco'),
           ('Biblioteca de Inimigos', 'Biblioteca de inimigos', 'espada', 'Inimigos'),
           ('Bibliotecas', 'Bibliotecas', 'livro', 'Bibliotecas'),
           ('Sobre', 'Sobre', 'info', 'Sobre'))


class Apresentacao(Componentes):
    def _paginas_edicao(self):
        return PAGINAS_JOGADOR if getattr(self, 'jogador', False) else PAGINAS

    # ------------------------------------------------------------------ casca
    def _construir(self):
        self.sidebar_recolhida = False
        self._sidebar_manual = False
        self._editor_aberto = False
        self.modo_layout = 'largo'
        self._construir_lateral()
        main = self.main = Quadro(self, fg_color=FUNDO, corner_radius=0)
        main.grid(row=0, column=1, sticky='nsew')
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        cab = Quadro(main, fg_color=FUNDO, corner_radius=0)
        cab.grid(row=0, column=0, sticky='ew', padx=20, pady=(16, 4))
        cab.grid_columnconfigure(0, weight=1)
        self.titulo = Rotulo(cab, text='Sessões', font=(FONTE, 22, 'bold'),
                                   text_color=TEXTO, anchor='w')
        self.titulo.grid(row=0, column=0, sticky='ew')
        self.subtitulo = Rotulo(cab, text='', font=(FONTE, 12),
                                      text_color=MUTED, anchor='w')
        self.subtitulo.grid(row=1, column=0, sticky='ew')
        self.container = Quadro(main, fg_color=FUNDO, corner_radius=0)
        self.container.grid(row=1, column=0, sticky='nsew')
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)
        self.paginas, self.rolagens = {}, {}
        for titulo, _rotulo, _icone, _curto in self._paginas_edicao():
            page = Quadro(self.container, fg_color=FUNDO, corner_radius=0)
            page.grid(row=0, column=0, sticky='nsew')
            page.grid_columnconfigure(0, weight=1)
            page.grid_rowconfigure(1, weight=1)
            rolagem = RolagemEstavel(page, fg_color=FUNDO)
            rolagem.grid(row=1, column=0, sticky='nsew')
            page._parent_canvas = rolagem
            self.paginas[titulo] = page
            self.rolagens[titulo] = rolagem
        if getattr(self, 'jogador', False):
            self._construir_minhas_fichas()
            self._construir_bibliotecas()
            self._construir_testes()
        else:
            self._construir_sessoes()
            self._construir_hub()
            self._construir_elenco()
            self._construir_biblioteca()
            self._construir_bibliotecas()
        self._construir_sobre()
        self.rolador = RoladorSessao(main, self)
        self.rolador.grid(row=2, column=0, sticky='ew', padx=16, pady=(6, 4))
        footer = self.footer = Quadro(main, fg_color=FUNDO, corner_radius=0)
        footer.grid(row=3, column=0, sticky='ew', padx=20, pady=(0, 8))
        footer.grid_columnconfigure(0, weight=1)
        self.status = Rotulo(footer, text=('Crie ou importe sua ficha para começar.'
                                           if getattr(self, 'jogador', False)
                                           else 'Abra uma sessão para começar.'),
                                   font=(FONTE, 11), text_color=MUTED, anchor='w')
        self.status.grid(row=0, column=0, sticky='ew')
        self.undo_btn = botao(footer, 'Desfazer', self.desfazer, tertiary=True, width=110)
        self.undo_btn.grid(row=0, column=1)
        self.undo_btn.configure(state='disabled')
        Dica(self.undo_btn, 'Restaura a última exclusão.')
        self._construir_nav_inferior()

    def _construir_nav_inferior(self):
        """Menu de navegação inferior (estilo celular) do modo recolhido.

        Fica bem embaixo; a barra de testes 3d6 fica acima dela. No editor
        ela some junto com a 3d6 — o ← Voltar do editor é a saída clara.
        """
        barra = self.nav_inferior = Quadro(self, fg_color=LATERAL, corner_radius=0,
                                           border_width=1, border_color=BORDA)
        barra.grid(row=1, column=0, columnspan=2, sticky='ew')
        barra.grid_remove()
        self.nav_inferior_itens = {}
        itens = [(titulo, curto, icone, lambda t=titulo: self.mostrar(t))
                 for titulo, _rotulo, icone, curto in self._paginas_edicao()]
        itens.append(('Mais', 'Mais', 'dados', None))
        for col, (nome, curto, icone, comando) in enumerate(itens):
            barra.grid_columnconfigure(col, weight=1, uniform='navinf')
            item = Quadro(barra, fg_color=LATERAL, corner_radius=0)
            item.grid(row=0, column=col, sticky='nsew', padx=2, pady=(2, 4))
            indicador = Quadro(item, fg_color=LATERAL, corner_radius=0, height=3)
            indicador.pack(fill='x', pady=(0, 4))
            icon = Icone(item, icone, 22, LATERAL, MUTED)
            icon.pack()
            rotulo = Rotulo(item, text=curto, font=(FONTE, 10), text_color=MUTED,
                            anchor='center')
            rotulo.pack(fill='x', pady=(2, 2))
            if comando is None:
                comando = lambda w=item: self._menu_mais(w)
            for w in (item, indicador, icon, rotulo):
                w.bind('<Button-1>', lambda _e, c=comando: c())
            self.nav_inferior_itens[nome] = (item, indicador, icon, rotulo)

    def _menu_mais(self, widget):
        if getattr(self, 'jogador', False):
            acoes = [('Buscar…  Ctrl+K', self.abrir_busca),
                     ('+ Nova ficha', self.nova_ficha),
                     ('Salvar  Ctrl+S', self.salvar),
                     ('Importar ficha…', self.importar_fichas_jogador),
                     ('Exportar minhas fichas…', self.exportar_pacote_jogador),
                     ('Sobre o Escudo do Mestre — Jogador',
                      lambda: self.mostrar('Sobre'))]
        else:
            acoes = [('Buscar…  Ctrl+K', self.abrir_busca),
                     ('+ Nova sessão', self.dialogo_sessao),
                     ('Salvar  Ctrl+S', self.salvar),
                     ('Exportar mesa…', self.exportar),
                     ('Sobre o Escudo do Mestre', lambda: self.mostrar('Sobre'))]
        if str(self.undo_btn.cget('state')) == 'normal':
            acoes.append(('Desfazer exclusão', self.desfazer))
        if self._sidebar_manual and self.modo_layout not in ('estreito', 'toque'):
            acoes += [None, ('Expandir menu lateral', self.alternar_sidebar)]
        menu_acoes(widget, acoes, acima=True)

    def _construir_lateral(self):
        side = self.sidebar = Quadro(self, width=236, fg_color=LATERAL,
                                           corner_radius=0, border_width=1, border_color=BORDA)
        side.grid(row=0, column=0, sticky='nsew')
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(6, weight=1)
        topo = Quadro(side, fg_color=LATERAL)
        topo.grid(row=0, column=0, sticky='ew', padx=14, pady=(16, 2))
        topo.grid_columnconfigure(1, weight=1)
        self._logo_lateral = carregar_logo(40)
        if self._logo_lateral is not None:
            self.sidebar_icone = tk.Label(topo, image=self._logo_lateral,
                                          bg=LATERAL, bd=0, highlightthickness=0)
        else:
            self.sidebar_icone = Icone(topo, 'escudo', 26, LATERAL, OURO)
        self.sidebar_icone.grid(row=0, column=0, rowspan=2, padx=(0, 10))
        self.sidebar_titulo = Rotulo(topo, text='Escudo do Mestre',
                                           font=(FONTE, 11, 'bold'), text_color=TEXTO, anchor='w')
        self.sidebar_titulo.grid(row=0, column=1, sticky='ew')
        self.sidebar_edicao = Rotulo(
            topo,
            text=(f'Edição Jogador · v{VERSAO_JOGADOR}'
                  if getattr(self, 'jogador', False)
                  else f'GURPS 4ª ed. · v{VERSAO_APP}'),
                                           font=(FONTE, 10), text_color=MUTED, anchor='w')
        self.sidebar_edicao.grid(row=1, column=1, sticky='ew')
        self.sidebar_toggle = botao(topo, '☰', self.alternar_sidebar, tertiary=True, width=34)
        self.sidebar_toggle.grid(row=0, column=2, rowspan=2)
        Dica(self.sidebar_toggle, 'Recolher / expandir o menu')
        self.contexto = Rotulo(side, text='Nenhuma sessão aberta', font=(FONTE, 12),
                                     text_color=OURO, anchor='w', justify='left', wraplength=180)
        self.contexto.grid(row=1, column=0, sticky='ew', padx=16, pady=(12, 4))
        navbox = Quadro(side, fg_color=LATERAL)
        navbox.grid(row=2, column=0, sticky='ew', padx=8, pady=8)
        navbox.grid_columnconfigure(0, weight=1)
        self.nav, self.nav_frames = {}, {}
        for row, (titulo, rotulo, icone, _curto) in enumerate(self._paginas_edicao()):
            f = Quadro(navbox, fg_color=LATERAL)
            f.grid(row=row, column=0, sticky='ew', pady=2)
            f.grid_columnconfigure(1, weight=1)
            icon = Icone(f, icone, 20, LATERAL, MUTED)
            icon.grid(row=0, column=0, padx=(12, 4), pady=9)
            icon.bind('<Button-1>', lambda _, t=titulo: self.mostrar(t))
            Dica(icon, rotulo)
            b = botao(f, rotulo, lambda t=titulo: self.mostrar(t), tertiary=True, width=150)
            b.configure(anchor='w', height=38, font=(FONTE, 12))
            b.grid(row=0, column=1, sticky='ew', padx=(0, 6))
            self.nav[titulo] = b
            self.nav_frames[titulo] = (f, icon)
        self.sidebar_acoes = []
        acoes_laterais = (
            (('Buscar…  Ctrl+K', '⌕', self.abrir_busca, 3),
             ('+ Nova ficha', '+', self.nova_ficha, 4),
             ('Salvar  Ctrl+S', '✓', self.salvar, 7),
             ('Exportar fichas…', '↗', self.exportar_pacote_jogador, 8))
            if getattr(self, 'jogador', False) else
            (('Buscar…  Ctrl+K', '⌕', self.abrir_busca, 3),
             ('+ Nova sessão', '+', self.dialogo_sessao, 4),
             ('Salvar  Ctrl+S', '✓', self.salvar, 7),
             ('Exportar mesa…', '↗', self.exportar, 8)))
        for rotulo, compacto, comando, linha in acoes_laterais:
            b = botao(side, rotulo, comando, tertiary=True, width=180)
            b.configure(anchor='w', height=34)
            b.grid(row=linha, column=0, sticky='ew', padx=14, pady=2)
            self.sidebar_acoes.append((b, rotulo, compacto))
            Dica(b, rotulo)
        self.estado_salvo = Rotulo(side, text='', font=(FONTE, 11),
                                         text_color=MUTED, anchor='w', wraplength=180)
        self.estado_salvo.grid(row=9, column=0, sticky='ew', padx=16, pady=(6, 14))

    def alternar_sidebar(self):
        self._sidebar_manual = not self._sidebar_manual
        self._aplicar_sidebar()

    def _aplicar_sidebar(self):
        """Recolhida (estreito/toque ou manual) = navegação inferior.

        Largo/médio expandido mantém a lateral à esquerda. A barra 3d6 fica
        acima da navegação inferior; o rodapé de status some no modo
        recolhido (Desfazer vai para o menu Mais). No editor, navegação
        inferior, 3d6 e rodapé somem juntos — sobra o ← Voltar.
        O conteúdo nunca fica atrás da barra: ela ocupa linha própria da
        grade da janela, fora da área de rolagem.
        """
        recolhida = self.sidebar_recolhida = (
            self._sidebar_manual or getattr(self, 'modo_layout', 'largo') in ('estreito', 'toque'))
        editando = getattr(self, '_editor_aberto', False)
        if recolhida:
            self.sidebar.grid_remove()
            self.main.grid(row=0, column=0, columnspan=2, sticky='nsew')
            if editando:
                self.nav_inferior.grid_remove()
            else:
                self.nav_inferior.grid(row=1, column=0, columnspan=2, sticky='ew')
            self.footer.grid_remove()
        else:
            self.nav_inferior.grid_remove()
            self.sidebar.grid(row=0, column=0, sticky='nsew')
            self.main.grid(row=0, column=1, columnspan=1, sticky='nsew')
            if editando:
                self.footer.grid_remove()
            else:
                self.footer.grid()
        if editando:
            self.rolador.grid_remove()
        else:
            self.rolador.grid()
        self._agendar_cartoes()

    def mostrar(self, pagina):
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return
        if pagina not in self.paginas:
            # Página de outra edição (ex.: escudo/combate no Jogador): não existe.
            pagina = 'Minhas fichas' if getattr(self, 'jogador', False) else 'Sessões'
        self.pagina = pagina
        for nome, page in self.paginas.items():
            page.grid() if nome == pagina else page.grid_remove()
            ativo = nome == pagina
            frame, icon = self.nav_frames[nome]
            cor = '#26221A' if ativo else LATERAL
            frame.configure(fg_color=cor, border_width=1 if ativo else 0, border_color=OURO)
            icon.configure(bg=cor)
            self.nav[nome].configure(text_color=OURO if ativo else MUTED, fg_color=cor,
                                     font=(FONTE, 12, 'bold' if ativo else 'normal'))
            item, indicador, icon, rotulo = self.nav_inferior_itens[nome]
            fundo = '#26221A' if ativo else LATERAL
            item.configure(fg_color=fundo)
            indicador.configure(fg_color=OURO if ativo else LATERAL)
            icon.configure(bg=fundo)
            for desenho in icon.find_all():
                if icon.type(desenho) == 'line':
                    icon.itemconfigure(desenho, fill=OURO if ativo else MUTED)
                else:
                    icon.itemconfigure(desenho, outline=OURO if ativo else MUTED)
            rotulo.configure(text_color=OURO if ativo else MUTED, fg_color=fundo,
                             font=(FONTE, 10, 'bold' if ativo else 'normal'))
        self.titulo.configure(text=pagina)
        if getattr(self, 'jogador', False) and pagina == 'Testes':
            self._render_testes_jogador()
        if getattr(self, 'jogador', False) and pagina == 'Minhas fichas':
            self._render_fichas_jogador()
        self._contexto()
        self.rolador.prioridade()
        self.atualizar_desfazer()
        self.after_idle(self._dispor_cartoes)

    # ------------------------------------------------------------- ferramentas
    def _ferramentas(self, pagina):
        """Barra fixa no topo da página (não rola junto)."""
        barra = Quadro(self.paginas[pagina], fg_color=FUNDO, corner_radius=0)
        barra.grid(row=0, column=0, sticky='ew', padx=14, pady=(8, 2))
        barra.grid_columnconfigure(0, weight=1)
        return barra

    def _busca(self, barra, coluna, placeholder, ao_mudar):
        var = tk.StringVar()
        entrada = ctk.CTkEntry(barra, textvariable=var, width=280, height=36,
                               placeholder_text=placeholder, placeholder_text_color=MUTED, border_color=BORDA,
                               fg_color=PAINEL, font=(FONTE, 12))
        entrada.grid(row=0, column=coluna, sticky='w', padx=4, pady=4)
        var.trace_add('write', lambda *_: self._agendar_render(
            f'_job_{coluna}_{id(var)}', ao_mudar))
        return entrada, var

    def _agendar_render(self, atributo, funcao):
        job = getattr(self, atributo, None)
        if job:
            self.after_cancel(job)
        setattr(self, atributo, self.after(160, lambda: (setattr(self, atributo, None), funcao())))

    # ---------------------------------------------------------------- sessões
    def _construir_sessoes(self):
        barra = self._ferramentas('Sessões')
        self.busca_sessao, self.busca_sessao_var = self._busca(
            barra, 0, '⌕  Buscar sessão ou campanha', self._render_sessoes)
        self.criar_sessao_btn = botao(barra, '+ Criar sessão', self.dialogo_sessao, primary=True)
        self.criar_sessao_btn.grid(row=0, column=1, padx=4, pady=4)
        m = self.menu_sessoes_btn = botao(barra, '⋯', lambda: self.menu_sessoes(m), tertiary=True, width=38)
        m.grid(row=0, column=2, padx=2, pady=4)
        Dica(m, 'Importar, atualizar e gerenciar sessão')
        conteudo = self.rolagens['Sessões'].conteudo
        self.lista_sessoes = Quadro(conteudo, fg_color=FUNDO)
        self.lista_sessoes.pack(fill='x', padx=14, pady=6)
        self.lista_sessoes.grid_columnconfigure(0, weight=1)
        self.problemas_label = Rotulo(conteudo, text='', font=(FONTE, 11),
                                            text_color=VERMELHO, anchor='w', justify='left',
                                            wraplength=280)
        self.problemas_label.pack(fill='x', padx=20, pady=4)
        quebra_dinamica(self.problemas_label)

    def menu_sessoes(self, widget):
        menu_acoes(widget, [('Importar mesa…', self.importar_mesa),
                            ('Importar fichas antigas (v1)', lambda: self.importar(1)),
                            ('Atualizar lista', self._catalogo), None,
                            ('Renomear mesa aberta', self.renomear_ativa),
                            ('Recarregar mesa aberta', self.recarregar)])

    def _render_sessoes(self):
        if not hasattr(self, 'lista_sessoes'):
            return
        self._limpar(self.lista_sessoes)
        busca = self.busca_sessao_var.get().casefold().strip()
        lista = [s for s in self.catalogo if busca in (s['nome'] + ' ' + s['campanha']).casefold()]
        if not lista:
            vazio = EstadoVazio(self.lista_sessoes, 'Sua próxima aventura começa aqui',
                                'Crie uma sessão independente para organizar o elenco, a cena e os encontros.',
                                'Criar sessão', self.dialogo_sessao)
            vazio.grid(row=0, column=0, sticky='ew', pady=14)
            return
        for row, s in enumerate(lista):
            card = Quadro(self.lista_sessoes, fg_color=PAINEL,
                          border_width=1, border_color=BORDA)
            card.grid(row=row, column=0, sticky='ew', pady=5)
            card.grid_columnconfigure(0, weight=1)
            ativa = self.sessao and self.sessao.id == s['id']
            nome = Rotulo(card, text=s['nome'] + ('  ·  aberta' if ativa else ''),
                                font=(FONTE, 16, 'bold'), text_color=OURO if ativa else TEXTO,
                                anchor='w')
            estreito = getattr(self, 'modo_layout', 'largo') in ('estreito', 'toque')
            nome.grid(row=0, column=0, columnspan=4 if estreito else 1,
                      sticky='ew', padx=16, pady=(12, 0))
            detalhe = Rotulo(card, text=f"{s['campanha'] or 'Campanha livre'} · {s['personagens']} fichas · {s['cena']} em cena",
                         font=(FONTE, 12), text_color=MUTED, anchor='w')
            detalhe.grid(row=1, column=0, columnspan=4 if estreito else 1,
                         sticky='ew', padx=16, pady=(0, 12 if not estreito else 4))
            abrir = botao(card, 'Abrir escudo', lambda i=s['id']: self.abrir_sessao(i),
                          primary=not ativa)
            abrir.grid(row=2 if estreito else 0, column=0 if estreito else 1,
                       columnspan=2 if estreito else 1, rowspan=1 if estreito else 2,
                       sticky='ew' if estreito else '', padx=8, pady=12)
            dup = botao(card, 'Duplicar', lambda i=s['id']: self.duplicar_dialogo(i),
                        tertiary=True, width=90)
            dup.grid(row=2 if estreito else 0, column=2, rowspan=1 if estreito else 2,
                     sticky='ew' if estreito else '', padx=4, pady=12)
            menu = botao(card, '⋯', lambda: None, tertiary=True, width=36)
            menu.configure(command=lambda i=s['id'], m=menu: menu_acoes(m, [
                ('Abrir escudo', lambda: self.abrir_sessao(i)),
                ('Duplicar mesa', lambda: self.duplicar_dialogo(i)),
                ('Exportar mesa…', lambda: self.exportar(i)), None,
                ('Excluir mesa', lambda: self.excluir_mesa(i), True)]))
            menu.grid(row=2 if estreito else 0, column=3, rowspan=1 if estreito else 2, padx=(0, 12), pady=12)
            Dica(menu, 'Exportar, duplicar ou excluir esta mesa')
            for w in (card, nome):
                w.bind('<Button-1>', lambda _, i=s['id']: self.abrir_sessao(i))
        self.problemas_label.configure(
            text=('Arquivos preservados com problemas:\n' + '\n'.join(self.problemas))
            if self.problemas else '')

    # ------------------------------------------------------- elenco/biblioteca
    def _construir_elenco(self):
        barra = self._ferramentas('Personagens')
        self.elenco_dica = Rotulo(barra, text='Elenco da sessão — clique numa ficha para editar.',
                     font=(FONTE, 12), text_color=MUTED, anchor='w')
        self.elenco_dica.grid(row=0, column=0, sticky='ew', padx=6)
        self.criar_ficha_btn = botao(barra, '+ Criar ficha', self.nova_ficha, primary=True)
        self.criar_ficha_btn.grid(row=0, column=1, padx=4, pady=4)
        m = self.menu_elenco_btn = botao(barra, '⋯', lambda: menu_acoes(m, [
            ('Importar ficha…', lambda: self.importar_fichas(False)),
            ('Exportar pacote de fichas…', lambda: self.exportar_pacote(False))]),
            tertiary=True, width=38)
        m.grid(row=0, column=2, padx=2, pady=4)
        self.lista_elenco = GradeCards(self.rolagens['Personagens'].conteudo)
        self.lista_elenco.pack(fill='x', padx=8, pady=6)

    def _construir_biblioteca(self):
        barra = self._ferramentas('Biblioteca de Inimigos')
        self.busca_modelo, self.busca_modelo_var = self._busca(
            barra, 0, '⌕  Buscar nome ou descrição', self._render_biblioteca)
        self.criar_modelo_btn = botao(barra, '+ Criar ficha modelo', self.novo_modelo, primary=True)
        self.criar_modelo_btn.grid(row=0, column=1, padx=4, pady=4)
        m = self.menu_biblioteca_btn = botao(barra, '⋯', lambda: menu_acoes(m, [
            ('Importar ficha…', lambda: self.importar_fichas(True)),
            ('Exportar pacote de fichas…', lambda: self.exportar_pacote(True))]),
            tertiary=True, width=38)
        m.grid(row=0, column=2, padx=2, pady=4)
        self.lista_modelos = GradeCards(self.rolagens['Biblioteca de Inimigos'].conteudo)
        self.lista_modelos.pack(fill='x', padx=8, pady=6)

    def _cards_lista(self, grade, atributo, itens):
        """Reaproveita cards por id: recriar a lista inteira a cada ação era o engasgo."""
        antigos = getattr(self, atributo, {})
        novos = {}
        for ident, ficha, legenda, acoes, abrir in itens:
            card = antigos.pop(ident, None)
            if card is None or not card.winfo_exists():
                card = CartaoLista(grade, ficha, legenda, acoes, abrir)
            else:
                card.atualizar(ficha, legenda, acoes, abrir)
            novos[ident] = card
        for card in antigos.values():
            if card.winfo_exists():
                card.destroy()
        setattr(self, atributo, novos)
        return list(novos.values())

    def _vazio(self, grade, atributo, mostrar, titulo, detalhe, acao, comando):
        vazio = getattr(self, atributo, None)
        if mostrar:
            if vazio is None or not vazio.winfo_exists():
                vazio = EstadoVazio(grade, titulo, detalhe, acao, comando)
                setattr(self, atributo, vazio)
            vazio.acao.configure(text=acao, command=comando)
            vazio.grid(row=0, column=0, columnspan=3, sticky='ew', padx=6, pady=14)
        elif vazio is not None and vazio.winfo_exists():
            vazio.grid_remove()

    def _render_elenco(self):
        lista = self.sessao.escudo.personagens if self.sessao else []
        itens = []
        for r in lista:
            em_cena = r.id in self.sessao.escudo.em_cena
            acoes = [('Editar ficha', lambda i=r.id: self.editar_ficha(i)),
                     ('Retirar da cena' if em_cena else 'Adicionar à cena',
                      lambda i=r.id: self.alternar_cena(i)),
                     ('Exportar ficha…', lambda i=r.id: self.exportar_ficha(i)),
                     ('Ficha imprimível (HTML)…', lambda i=r.id: self.exportar_html(i)),
                     ('Consultar', lambda i=r.id: self.consultar(i)),
                     ('Salvar como ficha modelo', lambda i=r.id: self.para_biblioteca(i)),
                     None, ('Excluir ficha', lambda i=r.id: self.excluir_ficha(i), True)]
            itens.append((r.id, r.ficha, r.equipe + (' · Em cena' if em_cena else ''),
                          acoes, lambda i=r.id: self.editar_ficha(i)))
        cards = self._cards_lista(self.lista_elenco, '_cards_elenco', itens)
        self._vazio(self.lista_elenco, '_vazio_elenco', not lista,
                    'Quem faz parte desta aventura?',
                    'Crie uma ficha para o elenco desta sessão.',
                    'Criar ficha' if self.sessao else 'Criar sessão',
                    self.nova_ficha if self.sessao else self.dialogo_sessao)
        self.lista_elenco.definir(cards)

    def _render_biblioteca(self):
        if not hasattr(self, 'lista_modelos'):
            return
        busca = self.busca_modelo_var.get().strip().casefold()
        lista = [m for m in self.biblioteca.modelos
                 if busca in (m.ficha.nome + ' ' + m.descricao).casefold()]
        itens = []
        for m in lista:
            acoes = [('Adicionar à cena…', lambda i=m.id: self.quantidade_dialogo(i)),
                     ('Editar ficha modelo', lambda i=m.id: self.editar_modelo(i)),
                     ('Exportar ficha…', lambda i=m.id: self.exportar_ficha(i, True)),
                     ('Ficha imprimível (HTML)…', lambda i=m.id: self.exportar_html(i, True)),
                     ('Descrição', lambda i=m.id: self.descrever_modelo(i)),
                     None, ('Excluir ficha modelo', lambda i=m.id: self.excluir_modelo(i), True)]
            itens.append((m.id, m.ficha, 'Ficha modelo · reutilizável', acoes,
                          lambda i=m.id: self.editar_modelo(i)))
        cards = self._cards_lista(self.lista_modelos, '_cards_biblioteca', itens)
        self._vazio(self.lista_modelos, '_vazio_biblioteca', not lista,
                    'Prepare os encontros da campanha',
                    'As fichas modelo podem ser usadas em qualquer sessão; cada inimigo '
                    'adicionado à cena tem PV, PF e status próprios.',
                    'Criar ficha modelo', self.novo_modelo)
        self.lista_modelos.definir(cards)
        self._modelos_rapidos()


    # ------------------------------------------------- edição Jogador
    def _construir_minhas_fichas(self):
        barra = self._ferramentas('Minhas fichas')
        self.busca_ficha, self.busca_ficha_var = self._busca(
            barra, 0, '⌕  Buscar minha ficha', self._render_fichas_jogador)
        self.criar_ficha_btn = botao(barra, '+ Criar ficha', self.nova_ficha,
                                     primary=True)
        self.criar_ficha_btn.grid(row=0, column=1, padx=4, pady=4)
        m = self.menu_fichas_btn = botao(barra, '⋯', lambda: menu_acoes(m, [
            ('Importar ficha…', self.importar_fichas_jogador),
            ('Exportar minhas fichas…', self.exportar_pacote_jogador)]),
            tertiary=True, width=38)
        m.grid(row=0, column=2, padx=2, pady=4)
        Dica(m, 'Importar ficha/mesa ou exportar suas fichas')
        self.lista_fichas = GradeCards(self.rolagens['Minhas fichas'].conteudo)
        self.lista_fichas.pack(fill='x', padx=8, pady=6)

    def _render_fichas_jogador(self):
        if not hasattr(self, 'lista_fichas'):
            return
        busca = self.busca_ficha_var.get().strip().casefold()
        lista = [f for f in self.fichas if busca in f.nome.casefold()]
        itens = []
        for ficha in lista:
            acoes = [('Editar ficha', lambda i=ficha.id: self.editar_ficha(i)),
                     ('Testar (3d6)…', lambda i=ficha.id: self.testar_ficha(i)),
                     ('Ajustar PV/PF…', lambda: self.mostrar('Testes')),
                     ('Duplicar ficha', lambda i=ficha.id: self.duplicar_ficha(i)),
                     ('Exportar ficha…', lambda i=ficha.id: self.exportar_ficha(i)),
                     ('Ficha imprimível (HTML)…',
                      lambda i=ficha.id: self.exportar_html(i)),
                     ('Consultar', lambda i=ficha.id: self.consultar(i)),
                     None, ('Excluir ficha',
                            lambda i=ficha.id: self.excluir_ficha(i), True)]
            itens.append((ficha.id, ficha,
                          f'{ficha.pontos_gastos}/{ficha.pontos_iniciais} pts',
                          acoes, lambda i=ficha.id: self.editar_ficha(i)))
        cards = self._cards_lista(self.lista_fichas, '_cards_fichas', itens)
        self._vazio(self.lista_fichas, '_vazio_fichas', not lista,
                    'Sua ficha, do seu jeito',
                    'Crie uma ficha com pontos iniciais ou importe a que o '
                    'mestre enviou — inclusive de uma mesa completa.',
                    'Criar ficha', self.nova_ficha)
        self.lista_fichas.definir(cards)

    def _construir_testes(self):
        barra = self._ferramentas('Testes')
        dica = Rotulo(barra,
                      text='Testes 3d6 das suas fichas e ajuste de PV/PF. '
                           'O rolador fica na barra 🎲 Testes, logo abaixo.',
                      font=(FONTE, 12), text_color=MUTED, anchor='w',
                      justify='left', wraplength=280)
        dica.grid(row=0, column=0, sticky='ew', padx=6)
        quebra_dinamica(dica)
        self.abrir_rolador_btn = botao(
            barra, '🎲 Abrir rolador 3d6',
            lambda: self.rolador.definir_expandido(True), primary=True)
        self.abrir_rolador_btn.grid(row=0, column=1, padx=4, pady=4)
        conteudo = self.rolagens['Testes'].conteudo
        conteudo.grid_columnconfigure(0, weight=1)
        self.lista_testes = Quadro(conteudo, fg_color=FUNDO)
        self.lista_testes.pack(fill='x', padx=14, pady=6)
        self.lista_testes.grid_columnconfigure(0, weight=1)
        Rotulo(conteudo, text='HISTÓRICO DE TESTES', font=(FONTE, 11, 'bold'),
               text_color=MUTED, anchor='w').pack(fill='x', padx=20,
                                                   pady=(10, 0))
        self.historico_testes_label = Rotulo(
            conteudo, text='', font=(FONTE, 11), text_color=MUTED,
            anchor='w', justify='left', wraplength=280)
        self.historico_testes_label.pack(fill='x', padx=20, pady=(2, 12))
        quebra_dinamica(self.historico_testes_label)
        self.editores_vitais = {}

    def _render_testes_jogador(self):
        if not hasattr(self, 'lista_testes'):
            return
        self._limpar(self.lista_testes)
        self.editores_vitais = {}
        if not self.fichas:
            vazio = EstadoVazio(self.lista_testes, 'Nenhuma ficha para testar',
                                'Crie ou importe uma ficha em Minhas fichas.',
                                'Ir para Minhas fichas',
                                lambda: self.mostrar('Minhas fichas'))
            vazio.grid(row=0, column=0, sticky='ew', pady=14)
        estreito = getattr(self, 'modo_layout', 'largo') in ('estreito', 'toque')
        for row, ficha in enumerate(self.fichas):
            card = Quadro(self.lista_testes, fg_color=PAINEL,
                          border_width=1, border_color=BORDA)
            card.grid(row=row, column=0, sticky='ew', pady=5)
            if estreito:
                for col in range(4):
                    card.grid_columnconfigure(col, weight=1, uniform='vitais')
            else:
                card.grid_columnconfigure(0, weight=1, minsize=240)
                card.grid_columnconfigure(1, minsize=170)
                card.grid_columnconfigure(2, minsize=170)
                card.grid_columnconfigure(3, minsize=120)
            nome = Rotulo(card, text=ficha.nome, font=(FONTE, 15, 'bold'),
                          text_color=TEXTO, anchor='w')
            nome.grid(row=0, column=0, columnspan=4 if estreito else 1,
                      sticky='ew', padx=16, pady=(12, 0))
            detalhe = Rotulo(
                card,
                text=f'ST {ficha.ST}   DX {ficha.DX}   IQ {ficha.IQ}   '
                     f'HT {ficha.HT}\nEsquiva {ficha.esquiva_efetiva}   '
                     f'Deslocamento {ficha.deslocamento_efetivo}',
                font=(FONTE, 12), text_color=MUTED, anchor='w')
            detalhe.grid(row=1, column=0, columnspan=4 if estreito else 1,
                         sticky='ew', padx=16, pady=(0, 10 if not estreito else 4))
            editores = {}
            for col, (campo, titulo, cor, maximo) in enumerate((
                    ('pv_atual', 'PV', VERMELHO, ficha.pv),
                    ('pf_atual', 'PF', '#92B5D6', ficha.pf))):
                editor = EditorNumero(
                    card, f'{titulo} / {maximo}',
                    lambda v, i=ficha.id, c=campo: self.vital(i, c, v),
                    compacto=True)
                editor.grid(row=2 if estreito else 0,
                            column=col * 2 if estreito else col + 1,
                            columnspan=2 if estreito else 1,
                            rowspan=1 if estreito else 2,
                            sticky='ew', padx=8, pady=(2, 4))
                editor.definir(getattr(ficha, campo), True)
                barra = BarraProgresso(card, height=4, progress_color=cor,
                                       fg_color=BORDA)
                barra.configure(width=120)  # canvas nativo pede ~378px
                barra.grid(row=3 if estreito else 2,
                           column=col * 2 if estreito else col + 1,
                           columnspan=2 if estreito else 1,
                           sticky='ew', padx=8, pady=(0, 10))
                barra.set(max(0, min(1, getattr(ficha, campo) / maximo))
                          if maximo else 0)
                editores[campo] = editor
            self.editores_vitais[ficha.id] = editores
            testar = botao(card, 'Testar 3d6',
                           lambda i=ficha.id: self.testar_ficha(i),
                           primary=True, width=110)
            testar.grid(row=4 if estreito else 0, column=0 if estreito else 3,
                        columnspan=4 if estreito else 1,
                        rowspan=1 if estreito else 2,
                        sticky='ew' if estreito else '', padx=8,
                        pady=(2, 12) if estreito else 12)
        historico = getattr(self, 'historico_testes', [])
        self.historico_testes_label.configure(
            text='\n'.join('• ' + r for r in historico[:20])
            if historico else 'Os últimos testes aparecerão aqui.')

    # ------------------------------------------- bibliotecas de campanha
    def _construir_sobre(self):
        conteudo = self.rolagens['Sobre'].conteudo
        conteudo.grid_columnconfigure(0, weight=1)
        cartao = Quadro(conteudo, fg_color=PAINEL, border_width=1,
                        border_color=BORDA)
        cartao.grid(row=0, column=0, sticky='ew', padx=20, pady=(18, 12))
        cartao.grid_columnconfigure(0, weight=1)
        self._logo_sobre = carregar_logo(256)
        if self._logo_sobre is not None:
            tk.Label(cartao, image=self._logo_sobre, bg=PAINEL, bd=0,
                     highlightthickness=0).grid(row=0, column=0, pady=(22, 6))
        jogador = getattr(self, 'jogador', False)
        Rotulo(cartao,
               text='Escudo do Mestre — Jogador' if jogador else 'Escudo do Mestre',
               font=(FONTE, 24, 'bold'),
               text_color=TEXTO, anchor='center').grid(row=1, column=0, pady=2)
        Rotulo(cartao,
               text=(f'Edição Jogador · versão {VERSAO_JOGADOR} · GURPS 4ª edição'
                     if jogador else f'Versão {VERSAO_APP} · GURPS 4ª edição'),
               font=(FONTE, 13), text_color=OURO,
               anchor='center').grid(row=2, column=0, pady=(0, 16))
        secoes = ((
            ('O que é',
             'Edição do jogador do Escudo do Mestre, para GURPS: suas fichas '
             'completas, bibliotecas modulares com catálogo, testes 3d6 e '
             'ajuste de PV/PF — sem mesas, cena, combate ou inimigos do '
             'mestre. A ficha exportada aqui abre na versão completa do '
             'mestre, e a dele abre aqui (inclusive extraindo suas fichas '
             'de uma mesa completa).'),
            ('Principais recursos',
             '• Fichas com pontos iniciais fixos, retrato, atributos, '
             'perícias, traços, inventário e carga, armas e armaduras, '
             'RD geral, ataques básicos sem arma e orçamento.\n'
             '• Bibliotecas modulares (itens, perícias, vantagens, '
             'desvantagens, armas, armaduras e pacotes prontos) com '
             'catálogo direto no editor.\n'
             '• Rolador 3d6 dos seus testes, com histórico, e ajuste de '
             'PV/PF na página Testes.\n'
             '• Importar e exportar fichas em JSON e ficha imprimível.\n'
             '• Interface responsiva, do monitor ao formato de celular, '
             'com navegação inferior no modo recolhido.'),
            ('Seus dados',
             'Tudo fica guardado localmente, na pasta própria desta edição '
             '(dados-jogador ao lado do programa; no Windows instalado, '
             '%APPDATA%\\Escudo do Mestre — Jogador\\dados-jogador), '
             'separada dos dados da versão completa. Nada é enviado para '
             'a internet e o aplicativo funciona sem conexão.'),
            ('Créditos e licença',
             'Escudo do Mestre — Jogador, projeto de Apenas Erik. '
             'Logo: dados poliédricos em anel, arte do autor. '
             'Licença Apache-2.0 (arquivo LICENSE). '
             'GURPS é marca da Steve Jackson Games; este é um projeto de '
             'fã, sem afiliação, e não reproduz texto dos livros.'),
        ) if jogador else (
            ('O que é',
             'Gerenciador de mesa de RPG para GURPS: sessões independentes '
             'por campanha, fichas completas, cena e combate, testes 3d6 e '
             'bibliotecas modulares de campanha — pacotes de conteúdo '
             '(itens, perícias, vantagens, desvantagens, armas, armaduras '
             'e pacotes prontos), como mini data packs que você ativa por '
             'mesa, importa e exporta.'),
            ('Principais recursos',
             '• Fichas com pontos iniciais fixos, retrato, ataques básicos '
             'sem arma, RD geral e ficha imprimível.\n'
             '• Escudo da sessão com cena, ordem de turnos e resolução de '
             'ataques por etapas.\n'
             '• Biblioteca de inimigos e bibliotecas modulares com '
             'catálogo direto no editor.\n'
             '• Importar e exportar fichas, mesas e bibliotecas em JSON.\n'
             '• Interface responsiva, do monitor ao formato de celular, '
             'com navegação inferior no modo recolhido.'),
            ('Seus dados',
             'Tudo fica guardado localmente, na pasta dados ao lado do '
             'programa (sessões, biblioteca de inimigos, bibliotecas e '
             'lixeira). Nada é enviado para a internet e o aplicativo '
             'funciona sem conexão. Para levar uma mesa para outro '
             'computador, exporte a mesa ou copie a pasta dados.'),
            ('Créditos',
             'Escudo do Mestre, projeto de Apenas Erik. '
             'Logo: dados poliédricos em anel, arte do autor. '
             'GURPS é marca da Steve Jackson Games; este é um projeto de '
             'fã, sem afiliação, e não reproduz texto dos livros.'),
        ))
        linha = 1
        for titulo, texto in secoes:
            bloco = Quadro(conteudo, fg_color=FUNDO, corner_radius=0)
            bloco.grid(row=linha, column=0, sticky='ew', padx=20, pady=6)
            bloco.grid_columnconfigure(0, weight=1)
            Rotulo(bloco, text=titulo, font=(FONTE, 15, 'bold'),
                   text_color=OURO, anchor='w').grid(row=0, column=0, sticky='ew')
            corpo = Rotulo(bloco, text=texto, font=(FONTE, 12),
                           text_color=TEXTO, anchor='w', justify='left',
                           wraplength=280)
            corpo.grid(row=1, column=0, sticky='ew', pady=(4, 8))
            quebra_dinamica(corpo)
            linha += 1

    def _construir_bibliotecas(self):
        barra = self._ferramentas('Bibliotecas')
        self.busca_biblioteca, self.busca_biblioteca_var = self._busca(
            barra, 0, '⌕  Buscar biblioteca', self._render_bibliotecas)
        self.criar_biblioteca_btn = botao(barra, '+ Nova biblioteca',
                                          self.nova_biblioteca, primary=True)
        self.criar_biblioteca_btn.grid(row=0, column=1, padx=4, pady=4)
        m = self.menu_bibliotecas_btn = botao(barra, '⋯', lambda: menu_acoes(m, [
            ('Importar biblioteca…', self.importar_biblioteca)]),
            tertiary=True, width=38)
        m.grid(row=0, column=2, padx=2, pady=4)
        Dica(m, 'Importar um pacote de biblioteca (.json)')
        conteudo = self.rolagens['Bibliotecas'].conteudo
        nota = Rotulo(conteudo,
                      text=('Pacotes modulares de campanha: itens, perícias, vantagens, '
                            'desvantagens e pacotes prontos. Ative para usar o '
                            'catálogo ao editar suas fichas.'
                            if getattr(self, 'jogador', False) else
                            'Pacotes modulares de campanha: itens, perícias, vantagens, '
                            'desvantagens e pacotes prontos. Ative por mesa e use o '
                            'catálogo ao editar uma ficha.'),
                      font=(FONTE, 12), text_color=MUTED, anchor='w',
                      justify='left', wraplength=280)
        nota.pack(fill='x', padx=20, pady=(8, 2))
        quebra_dinamica(nota)
        self.lista_bibliotecas = Quadro(conteudo, fg_color=FUNDO)
        self.lista_bibliotecas.pack(fill='x', padx=14, pady=6)
        self.lista_bibliotecas.grid_columnconfigure(0, weight=1)

    def _render_bibliotecas(self):
        if not hasattr(self, 'lista_bibliotecas'):
            return
        self._limpar(self.lista_bibliotecas)
        busca = self.busca_biblioteca_var.get().casefold().strip()
        lista = [b for b in self.bibliotecas
                 if busca in (b.nome + ' ' + b.descricao).casefold()]
        if not lista:
            vazio = EstadoVazio(self.lista_bibliotecas, 'Nenhuma biblioteca por aqui',
                                'Crie um pacote de campanha ou importe um arquivo '
                                'de biblioteca para usar o catálogo nas fichas.',
                                'Nova biblioteca', self.nova_biblioteca)
            vazio.grid(row=0, column=0, sticky='ew', pady=14)
            return
        estreito = getattr(self, 'modo_layout', 'largo') in ('estreito', 'toque')
        for row, biblioteca in enumerate(lista):
            ativa = self.biblioteca_ativa(biblioteca)
            card = Quadro(self.lista_bibliotecas, fg_color=PAINEL,
                          border_width=1, border_color=OURO if ativa else BORDA)
            card.grid(row=row, column=0, sticky='ew', pady=5)
            card.grid_columnconfigure(0, weight=1)
            nome = Rotulo(card, text=biblioteca.nome + ('  ·  ativa' if ativa else ''),
                          font=(FONTE, 16, 'bold'),
                          text_color=OURO if ativa else TEXTO, anchor='w')
            nome.grid(row=0, column=0, columnspan=4 if estreito else 1,
                      sticky='ew', padx=16, pady=(12, 0))
            detalhe = Rotulo(
                card,
                text=(biblioteca.descricao + '\n' if biblioteca.descricao else '')
                     + biblioteca.resumo()
                     + (f" · {biblioteca.autor}" if biblioteca.autor else '')
                     + f" · v{biblioteca.versao}",
                font=(FONTE, 12), text_color=MUTED, anchor='w', justify='left',
                wraplength=280)
            detalhe.grid(row=1, column=0, columnspan=4 if estreito else 1,
                         sticky='ew', padx=16, pady=(2, 12 if not estreito else 4))
            quebra_dinamica(detalhe)
            alternar = botao(card, 'Desativar' if ativa else 'Ativar',
                             lambda b=biblioteca: self.alternar_biblioteca(b),
                             primary=not ativa, width=110)
            alternar.grid(row=2 if estreito else 0, column=0 if estreito else 1,
                          columnspan=2 if estreito else 1,
                          rowspan=1 if estreito else 2,
                          sticky='ew' if estreito else '', padx=8, pady=12)
            Dica(alternar, 'Ativa para suas fichas'
                 if getattr(self, 'jogador', False) else
                 'Ativa nesta mesa' if self.sessao else
                 'Padrão para mesas novas (nenhuma mesa aberta)')
            entradas = botao(card, 'Entradas…',
                             lambda b=biblioteca: self.gerenciar_entradas(b),
                             tertiary=True, width=100)
            entradas.grid(row=2 if estreito else 0, column=2,
                          rowspan=1 if estreito else 2,
                          sticky='ew' if estreito else '', padx=4, pady=12)
            menu = botao(card, '⋯', lambda: None, tertiary=True, width=36)
            menu.configure(command=lambda b=biblioteca, m=menu: menu_acoes(m, [
                ('Entradas…', lambda: self.gerenciar_entradas(b)),
                ('Editar dados da biblioteca…', lambda: self.editar_biblioteca(b)),
                ('Exportar biblioteca…', lambda: self.exportar_biblioteca(b)), None,
                ('Remover biblioteca', lambda: self.remover_biblioteca(b), True)]))
            menu.grid(row=2 if estreito else 0, column=3,
                      rowspan=1 if estreito else 2, padx=(0, 12), pady=12)
            Dica(menu, 'Exportar, editar ou remover esta biblioteca')

    # ------------------------------------------------------------------- hub
    def _construir_hub(self):
        barra = self._ferramentas('Escudo da Sessão')
        info = self.hub_info = Quadro(barra, fg_color=FUNDO)
        info.grid(row=0, column=0, sticky='ew', padx=6)
        self.modo_label = Rotulo(info, text='Cena livre', font=(FONTE, 16, 'bold'),
                                       text_color=TEXTO, anchor='w')
        self.modo_label.pack(anchor='w')
        self.turno_label = Rotulo(info, text='', font=(FONTE, 12),
                                        text_color=MUTED, anchor='w')
        self.turno_label.pack(anchor='w')
        self.acoes_combate = Quadro(barra, fg_color=FUNDO)
        self.acoes_combate.grid(row=0, column=1, padx=4)
        prox = self.proximo_turno_btn = botao(self.acoes_combate, 'Próximo turno →', self.proximo_turno, primary=True)
        prox.grid(row=0, column=0, padx=4)
        more = self.menu_combate_btn = botao(self.acoes_combate, '⋯', lambda: menu_acoes(more, [
            ('Ordenar por Velocidade / DX', self.reordenar),
            ('Novo encontro', self.reiniciar_encontro)]), tertiary=True, width=38)
        more.grid(row=0, column=1)
        self.adicionar_btn = botao(barra, '+ Adicionar', self.alternar_adicao)
        self.adicionar_btn.grid(row=0, column=2, padx=4, pady=4)
        self.adicao_aberta = False
        self.modo_botao = botao(barra, 'Ativar modo de combate', self.alternar_combate, width=190)
        self.modo_botao.grid(row=0, column=3, padx=4, pady=4)
        Dica(self.modo_botao, 'Alterna combate sem apagar PV, PF, status ou ordem dos turnos.')
        conteudo = self.rolagens['Escudo da Sessão'].conteudo
        entrada = self.adicao_area = Quadro(conteudo, fg_color=PAINEL,
                                            border_width=1, border_color=BORDA)
        entrada.pack(fill='x', padx=14, pady=7)
        entrada.grid_columnconfigure(1, weight=1)
        self._botao(entrada, '+ Do elenco', self.seletor_elenco, 0, 0)
        self.modelo_menu = self._menu(entrada, 'FICHA MODELO', ['—'], 0, 1, largura=200)
        self.quantidade = self._entrada(entrada, 'QTDE.', 0, 2, '1', 55)
        self._botao(entrada, 'Adicionar à cena', self.instanciar_selecionado, 0, 3, primary=True)
        self.adicao_area.pack_forget()
        self.ataque = PainelAtaque(conteudo, self)
        self.ataque.pack(fill='x', padx=14, pady=7)
        self.cena_label = Rotulo(conteudo, text='PARTICIPANTES DA CENA',
                                       font=(FONTE, 11, 'bold'), text_color=MUTED, anchor='w')
        self.cena_label.pack(fill='x', padx=20, pady=(10, 0))
        self.cards_area = Quadro(conteudo, fg_color=FUNDO)
        self.cards_area.pack(fill='x', padx=8, pady=4)
        quebra_dinamica(Rotulo(
            conteudo, text='PV e PF são editáveis nos cartões. No combate, ↑ e ↓ '
                           'alteram a ordem sem trocar a vez atual.',
            font=(FONTE, 11), text_color=MUTED, anchor='w', justify='left',
            wraplength=280)).pack(fill='x', padx=20, pady=(2, 12))

    def alternar_adicao(self):
        self.adicao_aberta = not self.adicao_aberta
        if self.adicao_aberta:
            # volta para o topo do conteúdo, antes do painel de ataque
            antes = self.ataque if self.ataque.winfo_ismapped() else self.cena_label
            self.adicao_area.pack(fill='x', padx=14, pady=7, before=antes)
        else:
            self.adicao_area.pack_forget()
        self.adicionar_btn.configure(text='Fechar adição' if self.adicao_aberta else '+ Adicionar')

    def _render_cena(self):
        em_cena = self.sessao.escudo.em_cena if self.sessao else []
        antigos = dict(self.cartoes)
        self.cartoes = {}
        for ident in em_cena:
            registro = self.sessao.escudo.obter(ident)
            card = antigos.pop(ident, None)
            if card is None or not card.winfo_exists():
                card = CartaoPersonagem(self.cards_area, registro, self)
            else:
                card.registro = registro
            self.cartoes[ident] = card
        for card in antigos.values():
            if card.winfo_exists():
                card.destroy()
        if not em_cena:
            if not self.sessao:
                titulo, acao, comando = 'Abra uma aventura', 'Criar sessão', self.dialogo_sessao
            elif not self.sessao.escudo.personagens:
                titulo, acao, comando = 'A cena está pronta para começar', 'Criar ficha', self.nova_ficha
            else:
                titulo, acao, comando = 'Quem está nesta cena?', 'Adicionar do elenco', self.seletor_elenco
            self._vazio(self.cards_area, 'vazio_cena', True, titulo,
                        'Jogadores, aliados e inimigos compartilham este espaço.', acao, comando)
        else:
            self._vazio(self.cards_area, 'vazio_cena', False, '', '', '', lambda: None)
        self._layout_cartoes = None
        self._dispor_cartoes()
        self._atualizar_hub()

    def _dispor_cartoes(self):
        if not hasattr(self, 'cards_area'):
            return  # edição Jogador não tem cena/cartões de sessão
        largura = largura_logica(self.cards_area)
        cols = colunas_cartoes(largura)
        e = self.sessao.escudo if self.sessao else None
        ordem = (e.combate.ordem if e.modo_combate else e.em_cena) if e else []
        chave = (cols, tuple(ordem))
        if chave == self._layout_cartoes:
            return
        self._layout_cartoes = chave
        for col in range(3):
            self.cards_area.grid_columnconfigure(
                col, weight=1 if col < cols else 0, uniform='cena' if col < cols else '')
        for pos, ident in enumerate(ordem):
            if ident in self.cartoes:
                self.cartoes[ident].grid(row=pos // cols, column=pos % cols,
                                         sticky='new', padx=6, pady=6)

    # ------------------------------------------------------- responsivo
    def adaptar_layout(self, largura=None):
        """Pontos de quebra largo/médio/estreito/toque; sem rolagem horizontal."""
        if largura is None:
            largura = largura_logica(self)
        modo = ponto_quebra(largura)
        if getattr(self, '_largura_adaptada', None) is not None and \
                abs(largura - self._largura_adaptada) < 2 and modo == self.modo_layout:
            return False  # rolagem/hover não disparam reflow
        self._largura_adaptada = largura
        mudou = modo != self.modo_layout
        self.modo_layout = modo
        estreito = modo in ('estreito', 'toque')
        toque = modo == 'toque'
        self._aplicar_sidebar()
        self.titulo.configure(font=(FONTE, 17 if estreito else 22, 'bold'))
        self.subtitulo.configure(wraplength=max(220, int(largura - (40 if estreito else 280))))
        for entrada in (getattr(self, 'busca_sessao', None), getattr(self, 'busca_modelo', None),
                        getattr(self, 'busca_biblioteca', None),
                        getattr(self, 'busca_ficha', None)):
            if entrada is not None:
                entrada.configure(width=150 if toque else (190 if estreito else 280),
                                  height=44 if toque else 36)
        rotulos = ((getattr(self, 'criar_sessao_btn', None), '+ Sessão' if estreito else '+ Criar sessão'),
                   (getattr(self, 'criar_ficha_btn', None), '+ Ficha' if estreito else '+ Criar ficha'),
                   (getattr(self, 'criar_modelo_btn', None), '+ Modelo' if estreito else '+ Criar ficha modelo'),
                   (getattr(self, 'criar_biblioteca_btn', None), '+ Biblioteca' if estreito else '+ Nova biblioteca'),
                   (getattr(self, 'modo_botao', None), 'Combate' if estreito else None),
                   (getattr(self, 'proximo_turno_btn', None), 'Turno →' if estreito else 'Próximo turno →'),
                   (getattr(self, 'abrir_rolador_btn', None), '🎲 Rolador' if estreito else '🎲 Abrir rolador 3d6'))
        for botao_ref, texto in rotulos:
            if texto and botao_ref is not None:
                botao_ref.configure(text=texto)
        if getattr(self, 'jogador', False):
            if mudou:
                self._render_testes_jogador()
        else:
            if not estreito:
                self._atualizar_hub()  # restaura o rótulo completo do botão de combate
            self.elenco_dica.configure(
                text='Toque numa ficha para editar.' if estreito
                else 'Elenco da sessão — clique numa ficha para editar.')
        # Barra do hub: em estreito/toque os botões descem para a segunda linha.
        if getattr(self, 'jogador', False):
            barra = None
        else:
            barra = self.hub_info.master
        if barra is not None:
            combate = bool(self.sessao and self.sessao.escudo.modo_combate)
            if estreito:
                self.hub_info.grid(row=0, column=0, columnspan=4, sticky='ew', padx=6)
                for col in range(4):
                    barra.grid_columnconfigure(col, weight=1, uniform='hub')
                self.acoes_combate.grid(row=1, column=0, columnspan=2, sticky='ew', padx=4, pady=2)
                self.adicionar_btn.grid(row=1, column=2, sticky='ew', padx=4, pady=2)
                self.modo_botao.grid(row=1, column=3, sticky='ew', padx=4, pady=2)
            else:
                self.hub_info.grid(row=0, column=0, columnspan=1, sticky='ew', padx=6)
                barra.grid_columnconfigure(0, weight=1, uniform='')
                for col in (1, 2, 3):
                    barra.grid_columnconfigure(col, weight=0, uniform='')
                self.acoes_combate.grid(row=0, column=1, columnspan=1, padx=4, pady=0)
                self.adicionar_btn.grid(row=0, column=2, padx=4, pady=4)
                self.modo_botao.grid(row=0, column=3, padx=4, pady=4)
            if not combate:
                self.acoes_combate.grid_remove()
        # Alvos de toque maiores; nenhuma ação depende só de hover (⋯ sempre visível).
        altura = 44 if toque else 34
        for nome in ('criar_sessao_btn', 'criar_ficha_btn', 'criar_modelo_btn',
                     'criar_biblioteca_btn', 'menu_bibliotecas_btn',
                     'menu_sessoes_btn', 'menu_elenco_btn', 'menu_biblioteca_btn',
                     'menu_fichas_btn', 'abrir_rolador_btn',
                     'adicionar_btn', 'modo_botao', 'proximo_turno_btn', 'menu_combate_btn'):
            w = getattr(self, nome, None)
            if w is not None:
                w.configure(height=altura)
        if mudou:
            self._render_sessoes()
            self._render_bibliotecas()
        if hasattr(self, 'rolador'):
            self.rolador.adaptar(modo)
        if self.editor and self.editor.winfo_exists():
            self.editor.adaptar(modo)
        self._dispor_cartoes()
        for grade in (getattr(self, 'lista_elenco', None), getattr(self, 'lista_modelos', None),
                      getattr(self, 'lista_fichas', None)):
            if grade is not None:
                grade._colunas = None
                grade.dispor()
        return mudou

    # ------------------------------------------------------------------ busca
    def abrir_busca(self, _=None):
        if self.editor and self.editor.winfo_exists():
            return 'break'
        existente = getattr(self, 'busca_global', None)
        if existente and existente.winfo_exists():
            existente.lift()
            return 'break'
        janela = self.busca_global = ctk.CTkToplevel(self)
        janela.title('Buscar no Escudo · Ctrl+K')
        preparar_janela(janela, (620, 460), (440, 310))
        janela.transient(self)
        janela.configure(fg_color=FUNDO)
        janela.grid_columnconfigure(0, weight=1)
        janela.grid_rowconfigure(2, weight=1)
        Rotulo(janela, text=('Encontre uma das suas fichas ou uma biblioteca'
                             if getattr(self, 'jogador', False) else
                             'Encontre uma ficha, sessão ou ficha modelo'),
                     font=(FONTE, 16, 'bold'), text_color=TEXTO, anchor='w').grid(
                         row=0, column=0, sticky='ew', padx=16, pady=(14, 4))
        query = tk.StringVar()
        entrada = ctk.CTkEntry(janela, textvariable=query, height=38,
                               placeholder_text='Digite um nome…', border_color=BORDA,
                               fg_color=PAINEL, font=(FONTE, 12))
        entrada.grid(row=1, column=0, sticky='ew', padx=16, pady=8)
        lista = tk.Listbox(janela, bg=PAINEL, fg=TEXTO, selectbackground=PAINEL2,
                           selectforeground=OURO, font=(FONTE, 12), bd=0,
                           highlightthickness=1, highlightcolor=BORDA, activestyle='none')
        lista.grid(row=2, column=0, sticky='nsew', padx=16, pady=6)
        Rotulo(janela, text='↑ ↓ selecionar · Enter abrir · Esc fechar',
                     font=(FONTE, 11), text_color=MUTED, anchor='w').grid(
                         row=3, column=0, sticky='ew', padx=16, pady=(2, 12))
        itens = []
        if getattr(self, 'jogador', False):
            itens += [(f'Ficha · {f.nome}', lambda i=f.id: self.editar_ficha(i))
                      for f in self.fichas]
            itens += [(f'Biblioteca · {b.nome}', lambda: self.mostrar('Bibliotecas'))
                      for b in getattr(self, 'bibliotecas', [])]
        if not getattr(self, 'jogador', False):
            if self.sessao:
                itens += [(f'Ficha · {r.ficha.nome}', lambda i=r.id: self.editar_ficha(i))
                          for r in self.sessao.escudo.personagens]
            itens += [(f'Ficha modelo · {m.ficha.nome}', lambda i=m.id: self.editar_modelo(i))
                      for m in self.biblioteca.modelos]
            itens += [(f"Sessão · {s['nome']} / {s['campanha']}",
                       lambda i=s['id']: self.abrir_sessao(i)) for s in self.catalogo]
            itens += [(f'Biblioteca · {b.nome}', lambda: self.mostrar('Bibliotecas'))
                      for b in getattr(self, 'bibliotecas', [])]
        resultados = []

        def atualizar(*_):
            resultados[:] = [x for x in itens if query.get().casefold() in x[0].casefold()]
            lista.delete(0, 'end')
            for titulo, _ in resultados:
                lista.insert('end', titulo)
            if resultados:
                lista.selection_set(0)

        def abrir(_=None):
            sel = lista.curselection()
            if sel and resultados:
                acao = resultados[sel[0]][1]
                janela.destroy()
                acao()
            return 'break'

        def mover(delta):
            if resultados:
                sel = lista.curselection()
                idx = max(0, min(len(resultados) - 1, (sel[0] if sel else 0) + delta))
                lista.selection_clear(0, 'end')
                lista.selection_set(idx)
                lista.see(idx)
            return 'break'

        query.trace_add('write', atualizar)
        atualizar()
        entrada.bind('<Down>', lambda _: mover(1))
        entrada.bind('<Up>', lambda _: mover(-1))
        janela.bind('<Return>', abrir)
        lista.bind('<Double-Button-1>', abrir)
        janela.bind('<Escape>', lambda _: janela.destroy())
        janela.after(60, lambda: (janela.grab_set(), entrada.focus_set()))
        return 'break'
