"""Editor transacional em tela própria: rascunho aplicado só ao confirmar.

Redesenho 2026-12-30: nada de painel deslizante sobre a lista. O editor
ocupa a área de conteúdo, com voltar claro, resumo fixo, abas próprias e
conteúdo com rolagem de altura natural (sem campos cortados).
"""
import tkinter as tk
from copy import deepcopy
from .ux import PilhaDesfazer, Dica
from .hub import resumo_rd
from tkinter import messagebox
import customtkinter as ctk

from .modelo import MULTIPLOS_CARGA, PersonagemGURPS, descricao_valida
from .sessoes import copiar_ficha
from .widgets import (ACENTO, BORDA, FUNDO, MUTED, OURO, PAINEL, PAINEL2, TEXTO,
                      VERMELHO, FONTE, Componentes, Quadro, RolagemEstavel, Rotulo,
                      botao, estilo_botao)
from .dialogos import DialogoDescricao
from .layout_ficha import LayoutFicha
from .legado import ErroArquivo
from .editor_equipamentos import PainelEquipamentos

ABAS = ("Ficha & Atributos", "Perícias & Traços", "Inventário & Carga", "Armas & Armaduras")


class _Abas:
    """Compatibilidade: editor.tabs.set('Perícias & Traços') continua valendo."""
    def __init__(self, editor):
        self._editor = editor

    def set(self, titulo):
        self._editor.mostrar_aba(titulo)

    def get(self):
        return self._editor.aba_atual


class EditorFicha(Quadro, Componentes, LayoutFicha):
    def __init__(self, master, ficha, ao_salvar, *, modelo=False, jogador=False):
        super().__init__(master.container, fg_color=FUNDO, corner_radius=0)
        self.controlador = master
        self.acoes_desfazer = PilhaDesfazer()
        self.personagem, self.ao_salvar, self.modelo = copiar_ficha(ficha), ao_salvar, modelo
        self.jogador = jogador
        self.sujo, self._sincronizando = False, True
        self.editores, self.linhas_pericia = {}, {}
        self.nova_pericia_descricao, self.novo_traco_descricao = "", ""
        self._atualizar_job = None
        self._focus_job = None
        self.grid(row=0, column=0, sticky='nsew')
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self._construir_cabecalho()
        self._construir_resumo()
        self._construir_abas()
        rodape = Quadro(self, fg_color=FUNDO, corner_radius=0)
        rodape.grid(row=4, column=0, sticky='ew', padx=16, pady=(6, 12))
        rodape.grid_columnconfigure(0, weight=1)
        self.undo_btn = botao(rodape, 'Desfazer exclusão', self.desfazer, tertiary=True, width=150)
        self.undo_btn.grid(row=0, column=0, sticky='w')
        self.undo_btn.configure(state='disabled')
        botao(rodape, 'Cancelar', self.cancelar, width=120).grid(row=0, column=1, padx=6)
        botao(rodape, 'Salvar ficha modelo' if modelo else 'Aplicar ficha',
              self.salvar, primary=True, width=170).grid(row=0, column=2)
        # conteúdo das abas
        self._construir_ficha()
        self._construir_pericias()
        self.pericia_nh_var.set(str(self.personagem.DX))
        self._construir_inventario()
        self.equipamentos = PainelEquipamentos(
            self.paginas["Armas & Armaduras"].conteudo, self)
        self.equipamentos.pack(fill='x')
        self.nome_var.set(self.personagem.nome)
        self.tipo_menu.set(self.personagem.tipo)
        if modelo:
            self.personagem.tipo = "NPC"
            self.tipo_menu.set("NPC")
            self.tipo_menu.configure(state="disabled")
        if jogador:
            # Edição Jogador: só fichas próprias, sem NPC.
            self.personagem.tipo = "Personagem"
            self.tipo_menu.configure(values=["Personagem"], state="disabled")
            self.tipo_menu.set("Personagem")
        for campo, e in self.editores.items():
            e.definir(getattr(self.personagem, campo), True)
        self._sincronizando = False
        self._renderizar_pericias()
        self._renderizar_tracos()
        self._renderizar_itens()
        self.mostrar_aba(ABAS[0])
        master._editor_aberto = True
        if hasattr(master, '_aplicar_sidebar'):
            master._aplicar_sidebar()  # some navegação inferior/3d6/rodapé
        self.adaptar(getattr(master, 'modo_layout', 'largo'))
        self._atualizar()
        self.lift()
        self._focus_job = self.after(80, self._focar)

    # ------------------------------------------------------------- estrutura
    def _construir_cabecalho(self):
        head = Quadro(self, fg_color=FUNDO, corner_radius=0)
        head.grid(row=0, column=0, sticky='ew', padx=16, pady=(14, 2))
        head.grid_columnconfigure(1, weight=1)
        voltar = botao(head, '← Voltar', self.cancelar, tertiary=True, width=96)
        voltar.grid(row=0, column=0, padx=(0, 8))
        Dica(voltar, 'Volta sem aplicar o rascunho (Esc)')
        self.cabecalho = Rotulo(head, text='', font=(FONTE, 18, 'bold'),
                                      text_color=TEXTO, anchor='w')
        self.cabecalho.grid(row=0, column=1, sticky='ew')
        self.pontos_label = Rotulo(head, text='', font=(FONTE, 12),
                                         text_color=MUTED, anchor='e')
        self.pontos_label.grid(row=0, column=2, sticky='e')
        self.resumo = Rotulo(self, text='', font=(FONTE, 11), text_color=MUTED,
                                   anchor='w')
        self.resumo.grid(row=1, column=0, sticky='ew', padx=20, pady=(0, 6))

    def _construir_resumo(self):
        # faixa fixa de derivados, sempre visível em qualquer aba
        self.barra_resumo = Quadro(self, fg_color=PAINEL,
                                   border_width=1, border_color=BORDA)
        self.barra_resumo.grid(row=2, column=0, sticky='ew', padx=16, pady=(0, 8))
        self.resumo_fixo = {}
        self._caixas_resumo = []
        titulos = ('PV', 'PF', 'Vontade', 'Percepção', 'Velocidade',
                   'Deslocamento', 'Esquiva', 'GdP', 'GeB', 'RD torso')
        for n, titulo in enumerate(titulos):
            col = n
            self.barra_resumo.grid_columnconfigure(col, weight=1, uniform='resumo')
            caixa = Quadro(self.barra_resumo, fg_color=PAINEL)
            caixa.grid(row=0, column=col, sticky='ew', padx=4, pady=6)
            self._caixas_resumo.append(caixa)
            Rotulo(caixa, text=titulo.upper(), font=(FONTE, 9, 'bold'),
                         text_color=MUTED, anchor='center').pack(fill='x')
            valor = Rotulo(caixa, text='—', font=(FONTE, 14, 'bold'),
                                 text_color=TEXTO, anchor='center')
            valor.pack(fill='x')
            self.resumo_fixo[titulo] = valor
        Dica(self.resumo_fixo['RD torso'],
             'Proteção do torso; a RD por localização continua valendo.')
        Dica(self.resumo_fixo['GeB'], 'Golpe em balanço (GeB, também chamado GdB).')

    def _construir_abas(self):
        corpo = Quadro(self, fg_color=FUNDO, corner_radius=0)
        corpo.grid(row=3, column=0, sticky='nsew')
        corpo.grid_columnconfigure(0, weight=1)
        corpo.grid_rowconfigure(1, weight=1)
        faixa = Quadro(corpo, fg_color=PAINEL,
                       border_width=1, border_color=BORDA)
        faixa.grid(row=0, column=0, sticky='ew', padx=16, pady=(0, 4))
        self.botoes_aba = {}
        for col, titulo in enumerate(ABAS):
            faixa.grid_columnconfigure(col, weight=1, uniform='abas')
            b = botao(faixa, titulo, lambda t=titulo: self.mostrar_aba(t),
                      tertiary=True, width=160)
            b.configure(height=36, font=(FONTE, 12))
            b.grid(row=0, column=col, sticky='ew', padx=3, pady=3)
            self.botoes_aba[titulo] = b
        self.paginas = {}
        self.aba_atual = ABAS[0]
        self.tabs = _Abas(self)
        for titulo in ABAS:
            page = RolagemEstavel(corpo, fg_color=FUNDO)
            page.grid(row=1, column=0, sticky='nsew')
            self.paginas[titulo] = page

    def adaptar(self, modo):
        """Uma coluna no estreito/toque; faixa de derivados e grupos refluem."""
        self.modo_layout = modo
        estreito = modo in ('estreito', 'toque')
        toque = modo == 'toque'
        # Faixa de derivados: 10 → 5×2 (estreito) → 5×2 compacta (toque).
        # Colunas fora do uso ficam com peso 0: com peso 1 nas 10 colunas,
        # as 5 vazias roubavam metade da largura e '10/10' truncava.
        cols_resumo = 5 if modo != 'largo' else 10
        for col in range(len(self._caixas_resumo)):
            ativa = col < cols_resumo
            self.barra_resumo.grid_columnconfigure(
                col, weight=1 if ativa else 0,
                uniform='resumo' if ativa else '', minsize=0)
        for n, caixa in enumerate(self._caixas_resumo):
            caixa.grid(row=n // cols_resumo, column=n % cols_resumo,
                       sticky='ew', padx=2 if toque else 4,
                       pady=4 if estreito else 6)
        # Abas: rótulos curtos e alvo de toque maior
        curtos = {"Ficha & Atributos": "Ficha", "Perícias & Traços": "Perícias",
                  "Inventário & Carga": "Inventário", "Armas & Armaduras": "Armas"}
        for titulo, botao_aba in self.botoes_aba.items():
            botao_aba.configure(text=curtos[titulo] if estreito else titulo,
                                height=46 if toque else 36)
        self.cabecalho.configure(font=(FONTE, 15 if estreito else 18, 'bold'),
                                 wraplength=230 if toque else 0)
        if toque:
            self.pontos_label.grid(row=1, column=1, columnspan=2, sticky='w')
        else:
            self.pontos_label.grid(row=0, column=2, columnspan=1, sticky='e')
        curtos_resumo = {'Vontade': 'VONT.', 'Percepção': 'PERC.', 'Velocidade': 'VEL.',
                         'Deslocamento': 'DESL.', 'Esquiva': 'ESQ.', 'RD torso': 'RD'}
        for titulo, valor in self.resumo_fixo.items():
            caixa = valor.master
            rotulo = caixa.winfo_children()[0]
            rotulo.configure(text=(curtos_resumo.get(titulo, titulo) if modo != 'largo'
                                   else titulo).upper(),
                             font=(FONTE, 8 if toque else 9, 'bold'))
            valor.configure(font=(FONTE, 12 if estreito else 14, 'bold'))
        self.pontos_label.configure(font=(FONTE, 11 if estreito else 12))
        self.resumo.configure(wraplength=340 if toque else (560 if estreito else 1100))
        # Grupos registrados nas abas
        for grupo in getattr(self, '_grupos_responsivos', []):
            widgets, colunas, row0, padx, pady = grupo[:5]
            seguidores = grupo[5] if len(grupo) > 5 else ()
            cols = colunas.get(modo, colunas['largo'])
            pai = widgets[0].master
            for col in range(max(colunas.values())):
                pai.grid_columnconfigure(col, weight=1 if col < cols else 0,
                                         uniform='grupo' if col < cols else '',
                                         minsize=0)
            for n, w in enumerate(widgets):
                w.grid(row=row0 + n // cols, column=n % cols,
                       sticky='ew', padx=padx, pady=pady)
            # Seguidores (botão/nota depois do grupo) fluem após a última
            # linha do grupo: com linha fixa, empilhar o grupo em 1 coluna
            # jogava PF/RD para baixo do botão 'Restaurar PV e PF' e da nota.
            linha = row0 + (len(widgets) + cols - 1) // cols
            coluna = 0
            for seguidor, span, s_padx, s_pady in seguidores:
                span = max(1, min(span, cols))
                if coluna + span > cols:
                    linha, coluna = linha + 1, 0
                seguidor.grid(row=linha, column=coluna, columnspan=span,
                              sticky='ew', padx=s_padx, pady=s_pady)
                coluna += span
                if coluna >= cols:
                    linha, coluna = linha + 1, 0
        # Pares rótulo+valor (secundárias e faixas de carga)
        for pares, cols in ((getattr(self, '_pares_metricas', []), 2 if estreito else 4),
                            (getattr(self, '_pares_faixas', []), 3 if estreito else 5)):
            for n, (rotulo, valor) in enumerate(pares):
                pai = rotulo.master
                for col in range(5):
                    pai.grid_columnconfigure(col, weight=1 if col < cols else 0,
                                             uniform='pares' if col < cols else '')
                rotulo.grid(row=1 + (n // cols) * 2, column=n % cols,
                            sticky='ew', padx=14, pady=(8, 0))
                valor.grid(row=2 + (n // cols) * 2, column=n % cols,
                           sticky='ew', padx=14, pady=(0, 8))
        # Cartões de traços lado a lado → empilhados (largura toda: a
        # segunda coluna com peso roubava metade e truncava o título)
        for n, card in enumerate(getattr(self, '_cartoes_tracos', [])):
            if n == 0:
                pai = card.master
                pai.grid_columnconfigure(0, weight=1, uniform='tracos')
                pai.grid_columnconfigure(
                    1, weight=0 if estreito else 1,
                    uniform='' if estreito else 'tracos', minsize=0)
            card.grid(row=n if estreito else 0, column=0 if estreito else n,
                      sticky='new', padx=6, pady=6)
        # Identidade: retrato + nome empilham no toque
        if hasattr(self, 'retrato_box'):
            if toque:
                self.retrato_box.grid(row=1, column=0, columnspan=4, sticky='w',
                                      padx=16, pady=(4, 8))
                self.nome_entry.master.grid(row=2, column=0, columnspan=4,
                                            sticky='ew', padx=8, pady=4)
                self.tipo_menu.master.grid(row=3, column=0, columnspan=2,
                                           sticky='ew', padx=8, pady=4)
                self.caixa_pontos.grid(row=3, column=2, columnspan=2,
                                       sticky='new', padx=12, pady=8)
                self.escolher_retrato_btn.grid(row=4, column=0, columnspan=2,
                                               sticky='ew', padx=8, pady=(2, 12))
                self.remover_retrato_btn.grid(row=4, column=2, columnspan=2,
                                              sticky='ew', padx=8, pady=(2, 12))
            else:
                self.retrato_box.grid(row=1, column=0, columnspan=1, sticky='n',
                                      padx=(16, 8), pady=(4, 14))
                self.nome_entry.master.grid(row=1, column=1, columnspan=1,
                                            sticky='new', padx=8, pady=4)
                self.tipo_menu.master.grid(row=1, column=2, columnspan=1,
                                           sticky='new', padx=8, pady=4)
                self.caixa_pontos.grid(row=1, column=3, columnspan=1,
                                       sticky='new', padx=12, pady=8)
                self.escolher_retrato_btn.grid(row=2, column=1, columnspan=1,
                                               sticky='w', padx=8, pady=(2, 12))
                self.remover_retrato_btn.grid(row=2, column=2, columnspan=1,
                                              sticky='w', padx=8, pady=(2, 12))
        for botao_rodape in (self.undo_btn,):
            botao_rodape.configure(height=46 if toque else 34)
        # Valores dependem do modo (ex.: RD sem a média no estreito):
        # sem isto, abrir já estreito mantinha o texto do modo anterior.
        if hasattr(self, 'resumo_fixo') and hasattr(self, 'metricas') \
                and not getattr(self, '_sincronizando', True):
            self._atualizar()

    def mostrar_aba(self, titulo):
        self.aba_atual = titulo
        for nome, page in self.paginas.items():
            page.grid() if nome == titulo else page.grid_remove()
            ativo = nome == titulo
            self.botoes_aba[nome].configure(
                fg_color=PAINEL2 if ativo else 'transparent',
                text_color=OURO if ativo else MUTED,
                font=(FONTE, 12, 'bold' if ativo else 'normal'))

    # ---------------------------------------------------------------- edição
    def _alterar(self, campo, valor):
        if self._sincronizando:
            return
        self.personagem.alterar(campo, valor)
        self._marcar()

    def _nome_mudou(self, *_):
        if self._sincronizando:
            return
        try:
            self.personagem.alterar("nome", self.nome_var.get())
            self.nome_entry.configure(border_color=BORDA)
            self._marcar()
        except ValueError:
            self.nome_entry.configure(border_color=VERMELHO)
            self.sujo = True

    def _marcar(self):
        self.sujo = True
        if self._atualizar_job is None:
            self._atualizar_job = self.after_idle(self._atualizar_agendado)

    def _atualizar_agendado(self):
        self._atualizar_job = None
        if self.winfo_exists():
            self._atualizar()

    def _atualizar(self):
        p = self.personagem
        self.cabecalho.configure(text=p.nome)
        avisos = p.avisos_pontos
        self.pontos_label.configure(
            text=f"{p.pontos_gastos}/{p.pontos_iniciais} pts · {p.pontos_restantes} restantes"
                 + ("  ⚠ " + " ".join(avisos) if avisos else ""),
            text_color=VERMELHO if avisos else MUTED)
        self.resumo.configure(text=" · ".join(f"{k}: {v:+}" for k, v in p.custos.items())
                              + f" · Limite de desvantagens: {p.limite_desvantagens} pts"
                              + f" · {p.nivel_de_poder}")
        if hasattr(self, "pontos_fixos_label"):
            self.pontos_fixos_label.configure(text=f"{p.pontos_iniciais} pts · {p.nivel_de_poder}")
            self.limite_label.configure(
                text=f"Gasto {p.pontos_gastos} · Restam {p.pontos_restantes} · "
                     f"Desvantagens {p.desvantagens_total} de {p.limite_desvantagens} pts"
                     + ("\n⚠ " + " ".join(avisos) if avisos else ""),
                text_color=VERMELHO if avisos else MUTED)
        fixos = (f'{p.pv_atual}/{p.pv}', f'{p.pf_atual}/{p.pf}', p.vontade, p.percepcao,
                 f'{p.velocidade_basica:g}', p.deslocamento_efetivo, p.esquiva_efetiva,
                 *p.dano, resumo_rd(p) if getattr(self, 'modo_layout', 'largo') == 'largo'
                 else resumo_rd(p).split(' ')[0])
        for label, valor in zip(self.resumo_fixo.values(), fixos):
            label.configure(text=str(valor))
        for campo, e in self.editores.items():
            e.definir(getattr(p, campo))
        valores = (p.pv, p.pf, p.vontade, p.percepcao, f"{p.velocidade_basica:g}",
                   p.deslocamento_basico, p.esquiva_base, " / ".join(p.dano))
        for label, valor in zip(self.metricas.values(), valores):
            label.configure(text=str(valor))
        if hasattr(self, "retrato_preview"):
            self.retrato_preview.atualizar(p.nome, p.retrato_base64)
            self.retrato_status.configure(
                text="Retrato definido — vai junto ao salvar e exportar."
                if p.retrato_base64 else "Sem retrato: os cartões mostram as iniciais.")
            self.remover_retrato_btn.configure(
                state="normal" if p.retrato_base64 else "disabled")
        for s in p.pericias:
            if s.id in self.linhas_pericia:
                self.linhas_pericia[s.id].configure(
                    text=f"{s.nome} · {s.atributo}{s.relativo:+} · {s.dificuldade} | NH {s.nh(p)} [{s.pontos} pts]")
        self.carga_label.configure(text=f"{p.nome_carga} · {p.peso_total:g} kg carregados")
        self.carga_barra.set(min(1, p.peso_total / p.base_carga))
        self.carga_detalhe.configure(
            text=f"BC: {p.base_carga:g} kg · Peso/BC: {p.peso_total/p.base_carga:.2f}× · "
                 f"Inventário: $ {p.custo_inventario:.2f}")
        self.carga_efetiva.configure(
            text=f"Esquiva efetiva: {p.esquiva_efetiva} · Deslocamento efetivo: {p.deslocamento_efetivo}")
        self.carga_aviso.configure(
            text="Acima de 10×BC: sem deslocamento normal." if p.sobrecarregado
            else "Valores efetivos incluem apenas carga.",
            text_color=VERMELHO if p.sobrecarregado else MUTED)
        for i, l in enumerate(self.faixas):
            l.configure(text=f"Até {p.base_carga*MULTIPLOS_CARGA[i]:g} kg\n"
                             f"Esq. −{i} · Desl. ×{(5-i)/5:g}",
                        text_color=OURO if i == p.nivel_carga else TEXTO)
        self._calcular_pericia()
        if hasattr(self, "equipamentos"):
            assinatura = (p.ST, p.DX, tuple((s.id, s.nome) for s in p.pericias),
                          tuple((a.id, a.nome, a.peso, a.equipada, a.carregada,
                                 tuple((x.nome, x.dano, x.tipo_dano) for x in a.perfis), a.alcance, a.maos) for a in p.armas),
                          tuple((a.id, a.nome, a.peso, a.equipada, a.carregada, a.cobertura,
                                       a.rd_geral, a.rd_geral_flexivel,
                                       tuple((x.local, x.notacao) for x in a.protecoes))
                                for a in p.armaduras), p.rd_geral)
            if assinatura != getattr(self, "_assinatura_equip", None):
                self._assinatura_equip = assinatura
                self.equipamentos.renderizar()

    def abrir_catalogo(self, categoria):
        """Insere do catálogo das bibliotecas ativas (ou aplica pacote pronto)."""
        from .bibliotecas import aplicar_pacote, inserir_na_ficha
        from .bibliotecas_ui import CatalogoBibliotecas
        bibliotecas = (self.controlador.bibliotecas_ativas()
                       if hasattr(self.controlador, "bibliotecas_ativas") else [])
        def inserir(entrada):
            try:
                if categoria == "pacotes":
                    resumo = aplicar_pacote(self.personagem, entrada)
                    partes = [f"{resumo[c]} {r}" for c, r in
                              (("tracos", "traços"), ("pericias", "perícias"),
                               ("itens", "itens")) if resumo[c]]
                    texto = f"Pacote “{entrada['nome']}” aplicado: " + (
                        ", ".join(partes) or "nada novo")
                    if resumo["ignoradas"]:
                        texto += (" · já tinha: " + ", ".join(resumo["ignoradas"]))
                    if resumo["avisos"]:
                        texto += " · ⚠ " + " ".join(resumo["avisos"])
                    self._renderizar_pericias()
                    self._renderizar_tracos()
                    self._renderizar_itens()
                else:
                    inserir_na_ficha(self.personagem, categoria, entrada)
                    texto = f"“{entrada['nome']}” inserido do catálogo."
                    if categoria == "pericias":
                        self._renderizar_pericias()
                    elif categoria == "itens":
                        self._renderizar_itens()
                    elif categoria in ("armas", "armaduras"):
                        if hasattr(self, "equipamentos"):
                            self.equipamentos.renderizar()
                    else:
                        self._renderizar_tracos()
            except ValueError as exc:
                messagebox.showerror("Catálogo", str(exc), parent=self)
                return False
            self._marcar()
            self._atualizar()
            if hasattr(self.controlador, "status"):
                self.controlador.status.configure(text=texto)
            return True
        return CatalogoBibliotecas(self, bibliotecas, categoria, inserir)

    def ajustar_pontos(self):
        """Ajuste explícito e registrado; nunca campo solto no editor."""
        from .dialogos import DialogoPontosIniciais
        p = self.personagem
        def confirmar(pontos, limite, motivo):
            if not messagebox.askyesno(
                    "Ajustar pontos iniciais",
                    f"Mudar o orçamento de {p.pontos_iniciais} para {pontos} pts "
                    f"(limite de desvantagens {limite} pts)? Fica registrado no histórico.",
                    parent=self):
                return
            try:
                mudou = p.ajustar_pontos_iniciais(pontos, limite, motivo)
            except ValueError as exc:
                messagebox.showerror("Confira os pontos", str(exc), parent=self)
                return
            if mudou:
                self._marcar()
                self._atualizar()
        return DialogoPontosIniciais(
            self, confirmar, titulo="Ajustar pontos iniciais",
            pontos=p.pontos_iniciais, limite=p.limite_desvantagens,
            ajuste=True, historico=p.historico_pontos)

    def escolher_retrato(self):
        from tkinter import filedialog
        from pathlib import Path
        from .retrato import processar_imagem
        caminho = filedialog.askopenfilename(
            parent=self, title="Retrato da ficha",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp *.gif")])
        if not caminho:
            return
        try:
            base64_texto, mime = processar_imagem(Path(caminho).read_bytes())
            self.personagem.alterar_retrato(base64_texto, mime)
        except Exception as exc:
            messagebox.showerror("Retrato", str(exc), parent=self)
            return
        self._marcar()

    def remover_retrato(self):
        self.personagem.alterar_retrato("", "")
        self._marcar()

    def descricao_nova(self, tipo):
        campo = "nova_pericia_descricao" if tipo == "pericia" else "novo_traco_descricao"
        botao_desc = self.pericia_desc_botao if tipo == "pericia" else self.traco_desc_botao

        def aplicar(valor):
            setattr(self, campo, descricao_valida(valor))
            botao_desc.configure(text="Descrição preenchida ✓" if valor else "Adicionar descrição…")
        return DialogoDescricao(self, "Descrição detalhada", getattr(self, campo), aplicar)

    def descrever(self, item):
        def aplicar(valor):
            item.descricao = descricao_valida(valor)
            self._marcar()
        return DialogoDescricao(self, item.nome, item.descricao, aplicar)

    def restaurar(self):
        p = self.personagem
        p.alterar("pv_atual", p.pv)
        p.alterar("pf_atual", p.pf)
        for campo in ("pv_atual", "pf_atual"):
            self.editores[campo].definir(getattr(p, campo), True)
        self._marcar()

    def salvar(self):
        try:
            for e in self.editores.values():
                if e.erro:
                    raise ValueError(e.erro)
            self.personagem.alterar("nome", self.nome_var.get())
            ficha = PersonagemGURPS.from_dict(self.personagem.to_dict())
            self.ao_salvar(ficha)
            self.sujo = False
            self.destroy()
            return True
        except (ValueError, OSError, ErroArquivo) as exc:
            messagebox.showerror("Não foi possível aplicar a ficha", str(exc), parent=self)
            return False

    def cancelar(self):
        if self.sujo and not messagebox.askyesno(
                "Descartar rascunho", "Descartar as alterações desta ficha?", parent=self):
            return
        self.destroy()

    def _focar(self):
        self._focus_job = None
        if self.winfo_exists():
            self.nome_entry.focus_set()
            self.controlador.titulo.configure(text='Editar ficha')
            self.controlador.subtitulo.configure(
                text='Rascunho — nada muda até aplicar a ficha.')
            self.controlador.rolador.grid_remove()
            self.controlador.footer.grid_remove()
            self.controlador.rolador.prioridade()
            for b, _rotulo, compacto in self.controlador.sidebar_acoes:
                b.configure(state='normal' if compacto == '✓' else 'disabled')
            for b in self.controlador.nav.values():
                b.configure(state='disabled')

    def remover_com_desfazer(self, colecao, ident, renderizar):
        lista = getattr(self.personagem, colecao)
        item = next(i for i in lista if i.id == ident)
        if not messagebox.askyesno(
                'Remover item',
                f'Remover {item.nome}? Você poderá desfazer antes de aplicar a ficha.',
                parent=self):
            return
        indice = lista.index(item)
        copia = deepcopy(item)

        def restaurar():
            destino = getattr(self.personagem, colecao)
            destino.insert(min(indice, len(destino)), deepcopy(copia))
            renderizar()
            self._marcar()
        setattr(self.personagem, colecao, [i for i in lista if i.id != ident])
        self.acoes_desfazer.adicionar('ficha', item.nome, restaurar)
        self.undo_btn.configure(state='normal')
        renderizar()
        self._marcar()

    def desfazer(self):
        if self.acoes_desfazer.desfazer('ficha'):
            self.undo_btn.configure(
                state='normal' if self.acoes_desfazer.ultimo('ficha') else 'disabled')

    def destroy(self):
        if self._atualizar_job:
            self.after_cancel(self._atualizar_job)
            self._atualizar_job = None
        if self._focus_job:
            self.after_cancel(self._focus_job)
            self._focus_job = None
        controlador = self.controlador
        super().destroy()
        if controlador is not None and not getattr(controlador, "_fechando", True) \
                and controlador.winfo_exists():
            if getattr(controlador, "editor", None) is self:
                controlador.editor = None
            for b, _rotulo, _compacto in controlador.sidebar_acoes:
                b.configure(state='normal')
            for b in controlador.nav.values():
                b.configure(state='normal')
            controlador._editor_aberto = False
            if hasattr(controlador, '_aplicar_sidebar'):
                controlador._aplicar_sidebar()  # volta navegação/3d6/rodapé
            controlador.rolador.prioridade()
            controlador.mostrar(controlador.pagina)
