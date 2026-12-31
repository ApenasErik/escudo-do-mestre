"""Conteúdo das abas do editor: seções empilhadas, grade consistente.

Cada aba rola com altura natural; nada é espremido para caber no viewport.
"""
from tkinter import messagebox
import tkinter as tk
import customtkinter as ctk
from .modelo import (ATRIBUTOS, BASES_PERICIA, DIFICULDADES, TIPOS_TRACO, CARGAS,
                     Item, Traco, inteiro, custo_pericia)
from .widgets import (BarraProgresso, CaixaSelecao, Quadro, Rotulo, botao,
                      EditorNumero, PAINEL, PAINEL2, BORDA, TEXTO, MUTED, OURO, FONTE,
                      quebra_dinamica)


def _nota(master, texto, row, columnspan=8):
    # wraplength inicial pequeno + quebra pela largura real: 820 fixo
    # inflava a largura pedida e cortava o texto no estreito/celular.
    nota = Rotulo(master, text=texto, font=(FONTE, 11), text_color=MUTED, anchor='w',
           justify='left', wraplength=280)
    nota.grid(row=row, column=0, columnspan=columnspan, sticky='ew',
              padx=16, pady=(4, 12))
    quebra_dinamica(nota)
    return nota


class LayoutFicha:
    def _registrar_grupo(self, widgets, colunas, row0=1, padx=8, pady=8,
                         seguidores=()):
        """Grupo que reflui por ponto de quebra: colunas por modo de layout.

        seguidores: (widget, span_em_colunas, padx, pady) colocados em fluxo
        logo depois do grupo, para botão/nota não sobreporem os campos
        quando o grupo empilha em menos colunas.
        """
        if not hasattr(self, "_grupos_responsivos"):
            self._grupos_responsivos = []
        self._grupos_responsivos.append(
            (list(widgets), colunas, row0, padx, pady, list(seguidores)))

    # ---------------------------------------------------------- Ficha & Atributos
    def _construir_ficha(self):
        self._grupos_responsivos = []
        page = self.paginas["Ficha & Atributos"].conteudo
        identidade = self._secao(page, "Identidade")
        identidade.grid_columnconfigure(1, weight=3)
        identidade.grid_columnconfigure(2, weight=1)
        identidade.grid_columnconfigure(3, weight=1)
        from .ux import Avatar
        retrato_box = self.retrato_box = Quadro(identidade, fg_color=PAINEL)
        retrato_box.grid(row=1, column=0, padx=(16, 8), pady=(4, 14), sticky='n')
        self.retrato_preview = Avatar(retrato_box, self.personagem.nome, 84,
                                      self.personagem.retrato_base64,
                                      self.personagem.retrato_mime)
        self.retrato_preview.pack()
        self.retrato_status = Rotulo(retrato_box, text="", font=(FONTE, 10),
                                           text_color=MUTED, wraplength=150, justify="center")
        self.retrato_status.pack(pady=(6, 4))
        escolher = self.escolher_retrato_btn = botao(identidade, "Escolher retrato…", self.escolher_retrato, width=170)
        escolher.grid(row=2, column=1, sticky='w', padx=8, pady=(2, 12))
        self.remover_retrato_btn = botao(identidade, "Remover retrato",
                                         self.remover_retrato, tertiary=True, width=150)
        self.remover_retrato_btn.grid(row=2, column=2, sticky='w', pady=(2, 12))
        self.nome_entry = self._entrada(identidade, "Nome do personagem", 1, 1)
        self.nome_var = tk.StringVar()
        self.nome_entry.configure(textvariable=self.nome_var)
        self.nome_var.trace_add("write", self._nome_mudou)
        self.tipo_menu = self._menu(identidade, "Tipo", ["Personagem", "NPC"], 1, 2,
                                    lambda v: self._alterar("tipo", v))
        # Orçamento fixo: definido na etapa inicial, somente leitura aqui.
        caixa_pontos = Quadro(identidade, fg_color=PAINEL)
        caixa_pontos.grid(row=1, column=3, padx=12, pady=8, sticky="new")
        caixa_pontos.grid_columnconfigure(0, weight=1)
        Rotulo(caixa_pontos, text="PONTOS INICIAIS (FIXOS)", font=(FONTE, 10, "bold"),
               text_color=MUTED, anchor="w").grid(row=0, column=0, sticky="ew")
        self.pontos_fixos_label = Rotulo(caixa_pontos, text="", font=(FONTE, 16, "bold"),
                                         text_color=OURO, anchor="w")
        self.pontos_fixos_label.grid(row=1, column=0, sticky="ew")
        self.limite_label = Rotulo(caixa_pontos, text="", font=(FONTE, 11),
                                   text_color=MUTED, anchor="w", wraplength=190)
        self.limite_label.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        self.ajustar_pontos_btn = botao(caixa_pontos, "Ajustar pontos iniciais…",
                                        self.ajustar_pontos, tertiary=True, width=190)
        self.ajustar_pontos_btn.grid(row=3, column=0, sticky="ew")
        self.caixa_pontos = caixa_pontos


        attrs = self._secao(page, "Atributos")
        caixas_atributos = []
        for col, (nome, custo) in enumerate(ATRIBUTOS.items()):
            attrs.grid_columnconfigure(col, weight=1, uniform="atributos")
            caixa = Quadro(attrs, fg_color=PAINEL2)
            caixas_atributos.append(caixa)
            caixa.grid(row=1, column=col, sticky='ew', padx=8, pady=(4, 14))
            caixa.grid_columnconfigure(0, weight=1)
            e = EditorNumero(caixa, f"{nome} · {custo} pts/nível",
                             lambda v, n=nome: self._alterar(n, v))
            e.grid(row=0, column=0, sticky='ew', padx=12, pady=10)
            e.entry.configure(font=(FONTE, 16, 'bold'), height=38)
            self.editores[nome] = e
        self._registrar_grupo(caixas_atributos,
                              {"largo": 4, "medio": 4, "estreito": 2, "toque": 2}, 1, 8, 8)

        metricas = self._secao(page, "Características secundárias")
        self.metricas = {}
        self._pares_metricas = []
        for n, titulo in enumerate(("PV", "PF", "Vontade", "Percepção", "Velocidade",
                                    "Deslocamento", "Esquiva", "Dano GdP / GeB")):
            col, row = n % 4, 1 + (n // 4) * 2
            metricas.grid_columnconfigure(col, weight=1, uniform="metricas")
            rotulo_metrica = Rotulo(metricas, text=titulo.upper(), font=(FONTE, 10, 'bold'),
                   text_color=MUTED, anchor='w')
            rotulo_metrica.grid(row=row, column=col, sticky='ew', padx=16, pady=(8, 0))
            self.metricas[titulo] = Rotulo(
                metricas, text="—", font=(FONTE, 20, 'bold'), text_color=OURO, anchor='w')
            self.metricas[titulo].grid(row=row + 1, column=col, sticky='ew',
                                       padx=16, pady=(0, 8))
            self._pares_metricas.append((rotulo_metrica, self.metricas[titulo]))

        mods = self._secao(page, "Ajustes comprados")
        definicoes = [("pv_mod", "Mod. PV · 2 pts/nível", 1),
                      ("pf_mod", "Mod. PF · 3 pts/nível", 1),
                      ("vontade_mod", "Mod. Vontade · 5 pts/nível", 1),
                      ("percepcao_mod", "Mod. Percepção · 5 pts/nível", 1),
                      ("velocidade_mod", "Mod. Velocidade · 5 pts/0,25", .25),
                      ("deslocamento_mod", "Mod. Deslocamento · 5 pts/nível", 1)]
        editores_mods = []
        for n, (campo, titulo, passo) in enumerate(definicoes):
            mods.grid_columnconfigure(n % 3, weight=1, uniform="mods")
            e = EditorNumero(mods, titulo, lambda v, c=campo: self._alterar(c, v), passo=passo)
            e.grid(row=1 + n // 3, column=n % 3, sticky="ew", padx=14, pady=8)
            self.editores[campo] = e
            editores_mods.append(e)
        nota_mods = _nota(mods, "Ajustes somam ao valor derivado do atributo e custam pontos.", 3)
        self._registrar_grupo(editores_mods,
                              {"largo": 3, "medio": 3, "estreito": 2, "toque": 1}, 1, 14, 8,
                              seguidores=[(nota_mods, 99, 16, (4, 12))])

        vitais = self._secao(page, "Vitais e proteção")
        editores_vitais = []
        for col, (campo, titulo) in enumerate((("pv_atual", "PV atual"),
                                               ("pf_atual", "PF atual"),
                                               ("rd_geral", "RD geral (corpo todo)"))):
            vitais.grid_columnconfigure(col, weight=1, uniform="vitais")
            e = EditorNumero(vitais, titulo, lambda v, c=campo: self._alterar(c, v))
            e.grid(row=1, column=col, padx=14, pady=8, sticky="ew")
            self.editores[campo] = e
            editores_vitais.append(e)
        restaurar_btn = self._botao(vitais, "Restaurar PV e PF", self.restaurar, 2, 0)
        nota_vitais = _nota(vitais, "Alterar máximos preserva a quantidade de PV/PF perdidos. "
                      "Valores atuais podem ser negativos. A RD geral soma às camadas "
                      "de armadura em todo o corpo.", 3)
        self._registrar_grupo(editores_vitais,
                              {"largo": 3, "medio": 3, "estreito": 2, "toque": 1}, 1, 14, 8,
                              seguidores=[(restaurar_btn, 1, 14, 5),
                                          (nota_vitais, 99, 16, (4, 12))])

    # ---------------------------------------------------------- Perícias & Traços
    def _construir_pericias(self):
        page = self.paginas["Perícias & Traços"].conteudo
        calc = self._secao(page, "Adicionar perícia")
        calc.grid_columnconfigure(0, weight=3)
        for col in (1, 2, 3):
            calc.grid_columnconfigure(col, weight=1)
        self.pericia_nome = self._entrada(calc, "Nome / especialização", 1, 0)
        self.pericia_base = self._menu(calc, "Atributo base", BASES_PERICIA, 1, 1,
                                       lambda _: self._calcular_pericia(), 115)
        self.pericia_base.set("DX")
        self.pericia_dif = self._menu(calc, "Dificuldade", DIFICULDADES, 1, 2,
                                      lambda _: self._calcular_pericia())
        self.pericia_nh = self._entrada(calc, "Nível final", 1, 3, "10", 65)
        self.pericia_nh_var = tk.StringVar(value="10")
        self.pericia_nh.configure(textvariable=self.pericia_nh_var)
        self.pericia_nh_var.trace_add("write", lambda *_: self._calcular_pericia())
        self.pericia_calculo = self._label(calc, "", 2, color=OURO, columnspan=2)
        self.pericia_desc_botao = self._botao(
            calc, "Descrição da perícia…", lambda: self.descricao_nova("pericia"), 2, 2)
        adicionar_pericia_btn = self._botao(
            calc, "+ Adicionar perícia", self.adicionar_pericia, 2, 3, primary=True)
        catalogo_pericia_btn = self._botao(
            calc, "Do catálogo…", lambda: self.abrir_catalogo("pericias"), 3, 2)
        pacote_btn = self._botao(
            calc, "Pacote pronto…", lambda: self.abrir_catalogo("pacotes"), 3, 3)
        nota_pericia = _nota(calc, "Pontos investidos são mantidos; o nível acompanha o atributo. "
                    "Não inclui níveis predefinidos ou técnicas.", 3)
        self._registrar_grupo(
            [self.pericia_nome.master, self.pericia_base.master,
             self.pericia_dif.master, self.pericia_nh.master],
            {"largo": 4, "medio": 4, "estreito": 2, "toque": 1}, 1, 8, 4,
            seguidores=[(self.pericia_calculo, 2, 12, 3),
                        (self.pericia_desc_botao, 1, 6, 5),
                        (adicionar_pericia_btn, 1, 6, 5),
                        (catalogo_pericia_btn, 1, 6, 5),
                        (pacote_btn, 1, 6, 5),
                        (nota_pericia, 99, 16, (4, 12))])
        self.lista_pericias = self._secao(page, "Perícias da ficha")
        self.lista_pericias.grid_columnconfigure(0, weight=1)

        tracos = self._secao(page, "Adicionar traço")
        tracos.grid_columnconfigure(0, weight=3)
        for col in (1, 2, 3):
            tracos.grid_columnconfigure(col, weight=1)
        self.traco_nome = self._entrada(tracos, "Nome", 1, 0)
        self.traco_tipo = self._menu(tracos, "Tipo", TIPOS_TRACO, 1, 1, self._tipo_traco)
        self.traco_custo = self._entrada(tracos, "Custo em pontos", 1, 2, "5", 95)
        adicionar_traco_btn = self._botao(
            tracos, "+ Adicionar traço", self.adicionar_traco, 1, 3, primary=True)
        self.traco_desc_botao = self._botao(
            tracos, "Descrição do traço…", lambda: self.descricao_nova("traco"), 2, 0,
            columnspan=2)
        catalogo_vantagem_btn = self._botao(
            tracos, "Vantagens do catálogo…",
            lambda: self.abrir_catalogo("vantagens"), 2, 2)
        catalogo_desvantagem_btn = self._botao(
            tracos, "Desvantagens do catálogo…",
            lambda: self.abrir_catalogo("desvantagens"), 2, 3)
        self._registrar_grupo(
            [self.traco_nome.master, self.traco_tipo.master, self.traco_custo.master,
             adicionar_traco_btn],
            {"largo": 4, "medio": 4, "estreito": 2, "toque": 1}, 1, 8, 4,
            seguidores=[(self.traco_desc_botao, 2, 6, 5),
                        (catalogo_vantagem_btn, 1, 6, 5),
                        (catalogo_desvantagem_btn, 1, 6, 5)])
        inferior = Quadro(page, fg_color="transparent")
        inferior.pack(fill='x', padx=8, pady=2)
        inferior.grid_columnconfigure(0, weight=1, uniform="tracos")
        inferior.grid_columnconfigure(1, weight=1, uniform="tracos")
        self.lista_tracos, self.tracos_somas = {}, {}
        self._cartoes_tracos = []
        for col, (chave, titulo) in enumerate(
                (("positivo", "Vantagens & Qualidades"),
                 ("negativo", "Desvantagens & Peculiaridades"))):
            card = Quadro(inferior, fg_color="#1A1E20",
                          border_width=1, border_color=BORDA)
            card.grid(row=0, column=col, sticky='new', padx=6, pady=6)
            self._cartoes_tracos.append(card)
            card.grid_columnconfigure(0, weight=1)
            self.tracos_somas[chave] = Rotulo(
                card, text=titulo, font=(FONTE, 14, 'bold'), text_color=TEXTO, anchor='w')
            self.tracos_somas[chave].grid(row=0, column=0, sticky='ew', padx=16, pady=(14, 6))
            lista = Quadro(card, fg_color=PAINEL)
            lista.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 10))
            lista.grid_columnconfigure(0, weight=1)
            self.lista_tracos[chave] = lista

    # ---------------------------------------------------------- Inventário & Carga
    def _construir_inventario(self):
        page = self.paginas["Inventário & Carga"].conteudo
        form = self._secao(page, "Adicionar item")
        form.grid_columnconfigure(0, weight=3)
        for col in (1, 2, 3):
            form.grid_columnconfigure(col, weight=1)
        self.item_nome = self._entrada(form, "Nome", 1, 0)
        self.item_peso = self._entrada(form, "Peso unitário (kg)", 1, 1, "0", 95)
        self.item_custo = self._entrada(form, "Custo unitário ($)", 1, 2, "0", 95)
        self.item_qtd = self._entrada(form, "Quantidade", 1, 3, "1", 80)
        nota_item = _nota(form, "Desmarque “Carregado” para deixar o item guardado sem removê-lo da ficha.", 2)
        adicionar_item_btn = self._botao(
            form, "+ Adicionar item", self.adicionar_item, 2, 3, primary=True)
        catalogo_item_btn = self._botao(
            form, "Do catálogo…", lambda: self.abrir_catalogo("itens"), 2, 2)
        self._registrar_grupo(
            [self.item_nome.master, self.item_peso.master,
             self.item_custo.master, self.item_qtd.master],
            {"largo": 4, "medio": 4, "estreito": 2, "toque": 1}, 1, 8, 4,
            seguidores=[(nota_item, 3, 16, (4, 12)),
                        (catalogo_item_btn, 1, 6, 5),
                        (adicionar_item_btn, 1, 6, 5)])

        carga = self._secao(page, "Carga")
        self.carga_label = self._label(carga, "", 1, size=17, color=OURO)
        self.carga_barra = BarraProgresso(carga, progress_color=OURO, height=10)
        self.carga_barra.grid(row=2, column=0, sticky="ew", padx=16, pady=8)
        self.carga_detalhe = self._label(carga, "", 3, color=MUTED)
        self.carga_efetiva = self._label(carga, "", 4, size=16, color=TEXTO)
        self.carga_aviso = self._label(carga, "", 5, color=MUTED, size=12)

        tabela = self._secao(page, "Faixas de carga")
        self.faixas = []
        self._pares_faixas = []
        for col, nome in enumerate(CARGAS):
            tabela.grid_columnconfigure(col, weight=1, uniform="carga")
            rotulo_faixa = Rotulo(tabela, text=nome.upper(), font=(FONTE, 10, 'bold'),
                   text_color=MUTED, anchor='w')
            rotulo_faixa.grid(row=1, column=col, sticky='ew', padx=14, pady=(6, 0))
            faixa = Rotulo(tabela, text="", font=(FONTE, 12), text_color=TEXTO,
                           anchor='w', justify='left')
            faixa.grid(row=2, column=col, sticky='ew', padx=14, pady=(0, 12))
            self.faixas.append(faixa)
            self._pares_faixas.append((rotulo_faixa, faixa))
        self.lista_itens = self._secao(page, "Itens")
        self.lista_itens.grid_columnconfigure(0, weight=1)

    # ---------------------------------------------------------- listas
    def _linha(self, frame, row, texto, acoes):
        label = Rotulo(frame, text=texto, font=(FONTE, 12), text_color=TEXTO,
                       anchor='w', justify='left', wraplength=280)
        label.grid(row=row, column=0, sticky='ew', padx=16, pady=7)
        quebra_dinamica(label)
        for col, (rotulo, comando, destrutivo) in enumerate(acoes, 1):
            b = botao(frame, rotulo, comando, tertiary=True, destructive=destrutivo,
                      width=92 if len(rotulo) > 2 else 34)
            b.configure(height=30)
            b.grid(row=row, column=col, padx=4, pady=5)
        return label

    def _renderizar_pericias(self):
        for child in list(self.lista_pericias.winfo_children())[1:]:
            child.destroy()
        self.linhas_pericia = {}
        p = self.personagem
        if not p or not p.pericias:
            self._label(self.lista_pericias,
                        "Adicione a primeira perícia pelo formulário acima.", 1, color=MUTED)
            return
        for row, pericia in enumerate(p.pericias, 1):
            label = self._linha(
                self.lista_pericias, row, "",
                [("Detalhes…", lambda obj=pericia: self.descrever(obj), False),
                 ("Remover", lambda ident=pericia.id: self.remover("pericias", ident), True)])
            label.bind("<Button-1>", lambda _, obj=pericia: self.descrever(obj))
            self.linhas_pericia[pericia.id] = label

    def _renderizar_tracos(self):
        for frame in self.lista_tracos.values():
            self._limpar(frame)
        p = self.personagem
        for chave, positivo in (("positivo", True), ("negativo", False)):
            lista = [t for t in p.tracos if (t.pontos > 0) == positivo] if p else []
            titulo = "Vantagens & Qualidades" if positivo else "Desvantagens & Peculiaridades"
            self.tracos_somas[chave].configure(
                text=f"{titulo}  ·  {sum(t.pontos for t in lista):+} pts")
            frame = self.lista_tracos[chave]
            if not lista:
                self._label(frame, "Nenhum traço adicionado.", 0, color=MUTED)
            for row, t in enumerate(lista):
                label = self._linha(
                    frame, row, f"{t.nome}  [{t.pontos:+}]\n{t.tipo}",
                    [("Detalhes", lambda obj=t: self.descrever(obj), False),
                     ("×", lambda ident=t.id: self.remover("tracos", ident), True)])
                label.bind("<Button-1>", lambda _, obj=t: self.descrever(obj))

    def _renderizar_itens(self):
        for child in list(self.lista_itens.winfo_children())[1:]:
            child.destroy()
        p = self.personagem
        if not p or not p.inventario:
            self._label(self.lista_itens, "Inventário vazio. Adicione equipamentos acima.",
                        1, color=MUTED)
            return
        for row, item in enumerate(p.inventario, 1):
            label = Rotulo(
                self.lista_itens,
                text=f"{item.nome} ×{item.quantidade}  ·  {item.peso*item.quantidade:g} kg  ·  "
                     f"$ {item.custo*item.quantidade:.2f}",
                font=(FONTE, 12), text_color=TEXTO, anchor='w', justify='left', wraplength=280)
            label.grid(row=row, column=0, sticky='ew', padx=16, pady=7)
            quebra_dinamica(label)
            check = CaixaSelecao(self.lista_itens, text="Carregado",
                                    command=lambda i=item: self._alternar_item(i))
            check.grid(row=row, column=1, padx=8, pady=6)
            if item.carregado:
                check.select()
            b = botao(self.lista_itens, "Remover",
                      lambda ident=item.id: self.remover("inventario", ident),
                      tertiary=True, destructive=True, width=92)
            b.configure(height=30)
            b.grid(row=row, column=2, padx=8, pady=5)

    # ---------------------------------------------------------- formulários
    def _calcular_pericia(self):
        p = self.personagem
        if not p:
            self.pericia_calculo.configure(text="Selecione um personagem.", text_color=MUTED)
            return
        try:
            base = p.atributo(self.pericia_base.get())
            nh = inteiro(self.pericia_nh.get(), "NH")
            custo = custo_pericia(base, self.pericia_dif.get(), nh)
            self.pericia_calculo.configure(
                text=f"Base {base} → Nível {nh} ({nh-base:+})  ·  {custo} pontos",
                text_color=OURO)
        except ValueError as exc:
            self.pericia_calculo.configure(text=str(exc), text_color="#E88A86")

    def _tipo_traco(self, tipo):
        self.traco_custo.delete(0, "end")
        self.traco_custo.insert(0, {"Vantagem": "5", "Qualidade": "1",
                                    "Desvantagem": "-5", "Peculiaridade": "-1"}[tipo])

    def _executar_formulario(self, acao):
        if not self.personagem:
            messagebox.showinfo("Elenco vazio", "Crie um personagem primeiro.", parent=self)
            return False
        try:
            acao()
            self._marcar()
            return True
        except ValueError as exc:
            messagebox.showerror("Confira os dados", str(exc), parent=self)
            return False

    def adicionar_pericia(self):
        if self._executar_formulario(lambda: self.personagem.adicionar_pericia(
                self.pericia_nome.get(), self.pericia_base.get(), self.pericia_dif.get(),
                self.pericia_nh.get(), self.nova_pericia_descricao)):
            self.pericia_nome.delete(0, "end")
            self.nova_pericia_descricao = ""
            self.pericia_desc_botao.configure(text="Descrição da perícia…")
            self._renderizar_pericias()
            self._atualizar()

    def adicionar_traco(self):
        if self._executar_formulario(lambda: self.personagem.tracos.append(
                Traco(self.traco_nome.get(), self.traco_tipo.get(), self.traco_custo.get(),
                      descricao=self.novo_traco_descricao))):
            self.traco_nome.delete(0, "end")
            self.novo_traco_descricao = ""
            self.traco_desc_botao.configure(text="Descrição do traço…")
            self._renderizar_tracos()

    def adicionar_item(self):
        if self._executar_formulario(lambda: self.personagem.inventario.append(
                Item(self.item_nome.get(), self.item_peso.get(), self.item_custo.get(),
                     self.item_qtd.get()))):
            self.item_nome.delete(0, "end")
            self._renderizar_itens()

    def remover(self, colecao, ident):
        p = self.personagem
        if not p:
            return
        if colecao == "pericias" and (p.pericia_bloqueio_id == ident or any(
                s.pericia_id == ident for a in p.armas for s in a.perfis)):
            messagebox.showerror(
                "Perícia em uso",
                "Altere o vínculo da arma ou do Bloqueio antes de remover esta perícia.",
                parent=self)
            return
        renderizar = {"pericias": self._renderizar_pericias,
                      "tracos": self._renderizar_tracos,
                      "inventario": self._renderizar_itens}[colecao]
        self.remover_com_desfazer(colecao, ident, renderizar)

    def _alternar_item(self, item):
        item.carregado = not item.carregado
        self._marcar()
