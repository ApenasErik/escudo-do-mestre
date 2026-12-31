"""Diálogos das bibliotecas modulares: entradas, pacote e catálogo do editor."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from .bibliotecas import CATEGORIAS, ROTULOS, catalogo
from .janelas import controles_janela, preparar_janela
from .modelo import BASES_PERICIA, DIFICULDADES
from .widgets import (BORDA, Componentes, FONTE, FUNDO, MUTED, OURO, PAINEL,
                      PAINEL2, Quadro, RolagemEstavel, Rotulo, TEXTO, botao)


def _resumo_entrada(categoria, entrada):
    if categoria == "itens":
        return (f"{entrada['nome']} · {entrada['peso']:g} kg · $ {entrada['custo']:g}"
                + (f" ×{entrada['quantidade']}" if entrada.get("quantidade", 1) != 1 else ""))
    if categoria == "pericias":
        return (f"{entrada['nome']} · {entrada['atributo']}/{entrada['dificuldade']} · "
                f"{entrada['pontos']} pts")
    if categoria == "armas":
        perfis = " · ".join(f"{x['nome']} {x['dano']} {x['tipo_dano']}"
                             for x in entrada.get("perfis", []))
        return (f"{entrada['nome']} · {perfis} · alcance "
                f"{entrada.get('alcance') or '—'} · {entrada.get('maos', 1)} mão(s) · "
                f"{entrada['peso']:g} kg · $ {entrada['custo']:g}")
    if categoria == "armaduras":
        if entrada.get("rd_geral") is not None:
            protecao = f"RD geral {entrada['rd_geral']} (corpo todo)"
        else:
            protecao = " · ".join(
                f"{x['local']} {x['rd']}" for x in entrada.get("protecoes", []))
        return (f"{entrada['nome']} · {protecao} · {entrada['peso']:g} kg · "
                f"$ {entrada['custo']:g}")
    if categoria in ("vantagens", "desvantagens"):
        return f"{entrada['nome']} · {entrada['pontos']:+} pts"
    partes = [f"{len(entrada.get(c, []))} {r}" for c, r in
              (("tracos", "traços"), ("pericias", "perícias"), ("itens", "itens"))
              if entrada.get(c)]
    return f"{entrada['nome']} · " + (" · ".join(partes) or "vazio")


class _Dialogo(ctk.CTkToplevel, Componentes):
    def __init__(self, master, titulo, tamanho=(640, 560), minimo=(420, 380)):
        super().__init__(master)
        self.title(titulo)
        preparar_janela(self, tamanho, minimo)
        self.transient(master)
        self.configure(fg_color=FUNDO)
        self.grid_columnconfigure(0, weight=1)
        self.after(50, self.grab_set)


class DialogoBiblioteca(_Dialogo):
    """Dados da biblioteca: nome, descrição, autor e versão."""

    def __init__(self, master, biblioteca, ao_salvar):
        super().__init__(master, "Biblioteca de campanha", (560, 420), (420, 340))
        self.biblioteca, self.ao_salvar = biblioteca, ao_salvar
        Rotulo(self, text="Biblioteca modular de campanha", font=(FONTE, 17, "bold"),
               text_color=TEXTO, anchor="w").grid(row=0, column=0, sticky="ew",
                                                  padx=16, pady=(14, 4))
        self.nome = self._entrada(self, "Nome", 1, 0, biblioteca.nome)
        self.autor = self._entrada(self, "Autor (opcional)", 2, 0, biblioteca.autor)
        self.versao = self._entrada(self, "Versão", 3, 0, biblioteca.versao, 120)
        Rotulo(self, text="DESCRIÇÃO", font=(FONTE, 10, "bold"), text_color=MUTED,
               anchor="w").grid(row=4, column=0, sticky="ew", padx=16, pady=(8, 0))
        self.descricao = ctk.CTkTextbox(self, height=90, fg_color=PAINEL,
                                        border_color=BORDA, border_width=1,
                                        font=(FONTE, 12), text_color=TEXTO)
        self.descricao.grid(row=5, column=0, sticky="ew", padx=16, pady=6)
        self.descricao.insert("1.0", biblioteca.descricao)
        self._botao(self, "Salvar biblioteca", self._salvar, 6, primary=True)
        controles_janela(self, 7)
        self.bind("<Escape>", lambda _: self.destroy())

    def _salvar(self):
        from .bibliotecas import BibliotecaCampanha
        try:
            dados = self.biblioteca.to_dict()["biblioteca"]
            dados.update(nome=self.nome.get(), autor=self.autor.get(),
                         versao=self.versao.get(),
                         descricao=self.descricao.get("1.0", "end").strip())
            nova = BibliotecaCampanha.from_dict(dados)
        except ValueError as exc:
            messagebox.showerror("Confira a biblioteca", str(exc), parent=self)
            return
        self.ao_salvar(nova)
        self.destroy()


class GerenciadorEntradas(_Dialogo):
    """Entradas de uma biblioteca, por categoria, com adicionar/editar/remover."""

    def __init__(self, master, biblioteca, ao_salvar):
        super().__init__(master, f"Entradas — {biblioteca.nome}", (760, 620), (440, 420))
        self.biblioteca, self.ao_salvar = biblioteca, ao_salvar
        self.categoria = "itens"
        self.grid_rowconfigure(2, weight=1)
        Rotulo(self, text=biblioteca.nome, font=(FONTE, 17, "bold"),
               text_color=TEXTO, anchor="w").grid(row=0, column=0, sticky="ew",
                                                  padx=16, pady=(14, 2))
        faixa = Quadro(self, fg_color=PAINEL, border_width=1, border_color=BORDA)
        faixa.grid(row=1, column=0, sticky="ew", padx=16, pady=6)
        self.botoes_categoria = {}
        for col, categoria in enumerate(CATEGORIAS):
            faixa.grid_columnconfigure(col, weight=1, uniform="catbib")
            b = botao(faixa, ROTULOS[categoria],
                      lambda c=categoria: self.mostrar_categoria(c),
                      tertiary=True, width=120)
            b.configure(height=36, font=(FONTE, 11))
            b.grid(row=0, column=col, sticky="ew", padx=2, pady=2)
            self.botoes_categoria[categoria] = b
        corpo = Quadro(self, fg_color=FUNDO)
        corpo.grid(row=2, column=0, sticky="nsew", padx=16)
        corpo.grid_columnconfigure(0, weight=1)
        corpo.grid_columnconfigure(1, weight=1)
        corpo.grid_rowconfigure(0, weight=1)
        self.lista = tk.Listbox(corpo, bg=PAINEL, fg=TEXTO, selectbackground=PAINEL2,
                                selectforeground=OURO, font=(FONTE, 12), bd=0,
                                highlightthickness=1, highlightcolor=BORDA,
                                activestyle="none")
        self.lista.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=6)
        self.lista.bind("<<ListboxSelect>>", lambda _: self._selecionou())
        self.formulario = Quadro(corpo, fg_color=FUNDO)
        self.formulario.grid(row=0, column=1, sticky="nsew", pady=6)
        self.formulario.grid_columnconfigure(0, weight=1)
        acoes = Quadro(self, fg_color=FUNDO)
        acoes.grid(row=3, column=0, sticky="ew", padx=16, pady=(4, 12))
        acoes.grid_columnconfigure(0, weight=1)
        botao(acoes, "+ Nova entrada", self.nova, primary=True).grid(row=0, column=1, padx=4)
        botao(acoes, "Salvar entrada", self.salvar_entrada).grid(row=0, column=2, padx=4)
        self.botao_remover = botao(acoes, "Remover", self.remover, tertiary=True)
        self.botao_remover.grid(row=0, column=3, padx=4)
        botao(acoes, "Fechar", self.destroy, tertiary=True).grid(row=0, column=4, padx=4)
        self.bind("<Escape>", lambda _: self.destroy())
        self.mostrar_categoria("itens")

    # -------------------------------------------------------------- listagem
    def mostrar_categoria(self, categoria):
        self.categoria = categoria
        for nome, b in self.botoes_categoria.items():
            ativo = nome == categoria
            b.configure(text_color=OURO if ativo else MUTED,
                        fg_color="#26221A" if ativo else PAINEL,
                        font=(FONTE, 11, "bold" if ativo else "normal"))
        self._listar()
        self._formulario(None)

    def _listar(self, selecionar=None):
        self.lista.delete(0, "end")
        for entrada in getattr(self.biblioteca, self.categoria):
            self.lista.insert("end", _resumo_entrada(self.categoria, entrada))
        if selecionar:
            for pos, entrada in enumerate(getattr(self.biblioteca, self.categoria)):
                if entrada["id"] == selecionar:
                    self.lista.selection_set(pos)
                    break

    def _selecionada(self):
        sel = self.lista.curselection()
        entradas = getattr(self.biblioteca, self.categoria)
        return entradas[sel[0]] if sel and sel[0] < len(entradas) else None

    def _selecionou(self):
        self._formulario(self._selecionada())

    def nova(self):
        self.lista.selection_clear(0, "end")
        self._formulario(None)
        self.campo_nome.focus_set()

    # -------------------------------------------------------------- formulário
    def _formulario(self, entrada):
        for filho in self.formulario.winfo_children():
            filho.destroy()
        self.editando = entrada["id"] if entrada else None
        f, linha = self.formulario, 0
        self.campo_nome = self._entrada(f, "Nome", linha, 0,
                                        entrada["nome"] if entrada else "")
        linha += 1
        self.campos = {}
        if self.categoria == "itens":
            for rotulo, chave, padrao in (("Peso (kg)", "peso", "0"),
                                          ("Custo ($)", "custo", "0"),
                                          ("Quantidade", "quantidade", "1")):
                self.campos[chave] = self._entrada(
                    f, rotulo, linha, 0,
                    str(entrada[chave]) if entrada else padrao, 120)
                linha += 1
        elif self.categoria == "pericias":
            self.campos["atributo"] = self._menu(f, "Atributo base", BASES_PERICIA,
                                                 linha, 0, None, 140)
            self.campos["atributo"].set(entrada["atributo"] if entrada else "DX")
            linha += 1
            self.campos["dificuldade"] = self._menu(f, "Dificuldade", DIFICULDADES,
                                                    linha, 0, None, 140)
            self.campos["dificuldade"].set(entrada["dificuldade"] if entrada else "Média")
            linha += 1
            self.campos["pontos"] = self._entrada(
                f, "Pontos (1, 2, 4, 8…)", linha, 0,
                str(entrada["pontos"]) if entrada else "4", 120)
            linha += 1
        elif self.categoria in ("vantagens", "desvantagens"):
            padrao = "5" if self.categoria == "vantagens" else "-5"
            self.campos["pontos"] = self._entrada(
                f, "Pontos", linha, 0,
                str(entrada["pontos"]) if entrada else padrao, 120)
            linha += 1
        elif self.categoria == "armas":
            from .equipamentos import CATEGORIAS_ARMA, NOMES_DANO
            perfil = (entrada["perfis"][0] if entrada and entrada.get("perfis")
                      else {"nome": "Ataque", "dano": "GeB", "tipo_dano": "cr",
                            "nh_manual": 10, "aparar_mod": 0})
            self.campos["categoria"] = self._menu(f, "Categoria", CATEGORIAS_ARMA,
                                                  linha, 0, None, 180)
            self.campos["categoria"].set(entrada["categoria"] if entrada
                                         else "Corpo a corpo")
            linha += 1
            for rotulo, chave, padrao in (
                    ("Dano editável (GeB+1 · 2d+2)", "dano", perfil["dano"]),
                    ("Alcance (C,1 · 25/50…)", "alcance",
                     entrada.get("alcance", "") if entrada else ""),
                    ("Mãos (1 ou 2)", "maos",
                     str(entrada.get("maos", 1)) if entrada else "1"),
                    ("Peso (kg)", "peso", str(entrada["peso"]) if entrada else "0"),
                    ("Custo ($)", "custo", str(entrada["custo"]) if entrada else "0"),
                    ("NH informado", "nh_manual", str(perfil.get("nh_manual") or 10))):
                self.campos[chave] = self._entrada(f, rotulo, linha, 0, padrao, 160)
                linha += 1
            self.campos["tipo_dano"] = self._menu(f, "Tipo de dano",
                                                  NOMES_DANO.values(), linha, 0,
                                                  None, 180)
            self.campos["tipo_dano"].set(NOMES_DANO[perfil["tipo_dano"]])
            linha += 1
            self._perfil_extra = (entrada.get("perfis", [])[1:]
                                  if entrada else [])
            self._perfil_nome = perfil["nome"]
        elif self.categoria == "armaduras":
            from .equipamentos import COBERTURAS
            self.campos["cobertura"] = self._menu(
                f, "Cobertura / RD geral", list(COBERTURAS), linha, 0, None, 220)
            self.campos["cobertura"].set(
                entrada.get("cobertura", "Por localização") if entrada
                else "RD geral (corpo todo)")
            linha += 1
            for rotulo, chave, padrao in (
                    ("RD geral (corpo todo, sem peça)", "rd_geral",
                     str(entrada["rd_geral"]) if entrada
                     and entrada.get("rd_geral") is not None else "4"),
                    ("Peso (kg)", "peso", str(entrada["peso"]) if entrada else "0"),
                    ("Custo ($)", "custo", str(entrada["custo"]) if entrada else "0")):
                self.campos[chave] = self._entrada(f, rotulo, linha, 0, padrao, 140)
                linha += 1
            Rotulo(f, text="RD geral dispensa peça. Para peças por localização, "
                           "edite a armadura já na ficha.",
                   font=(FONTE, 11), text_color=MUTED, anchor="w",
                   wraplength=300, justify="left").grid(
                       row=linha, column=0, sticky="ew", padx=8, pady=4)
            linha += 1
            self._protecoes_extra = (entrada.get("protecoes", [])
                                     if entrada else [])
        else:  # pacote: compõe a partir das entradas desta biblioteca
            Rotulo(f, text="Marque o que entra no pacote (desta biblioteca):",
                   font=(FONTE, 11), text_color=MUTED, anchor="w",
                   wraplength=300, justify="left").grid(
                       row=linha, column=0, sticky="ew", padx=8, pady=4)
            linha += 1
            self.selecoes_pacote = {}
            grupos = (("tracos", "Traços", self.biblioteca.vantagens +
                       self.biblioteca.desvantagens),
                      ("pericias", "Perícias", self.biblioteca.pericias),
                      ("itens", "Itens", self.biblioteca.itens))
            marcados = {g: {e["nome"] for e in (entrada.get(g, []) if entrada else [])}
                        for g, _r, _l in grupos}
            for chave, rotulo, entradas in grupos:
                Rotulo(f, text=rotulo.upper(), font=(FONTE, 10, "bold"),
                       text_color=MUTED, anchor="w").grid(
                           row=linha, column=0, sticky="ew", padx=8, pady=(6, 0))
                linha += 1
                caixa = tk.Listbox(f, bg=PAINEL, fg=TEXTO, selectmode="multiple",
                                   selectbackground=PAINEL2, selectforeground=OURO,
                                   font=(FONTE, 11), bd=0, highlightthickness=1,
                                   highlightcolor=BORDA, activestyle="none",
                                   height=max(2, min(5, len(entradas) or 2)))
                caixa.grid(row=linha, column=0, sticky="ew", padx=8, pady=2)
                linha += 1
                for pos, item in enumerate(entradas):
                    caixa.insert("end", _resumo_entrada(
                        "vantagens" if item["pontos"] > 0 else "desvantagens", item)
                        if chave == "tracos" else _resumo_entrada(chave, item))
                    if item["nome"] in marcados[chave]:
                        caixa.selection_set(pos)
                if not entradas:
                    caixa.insert("end", "(nada nesta categoria ainda)")
                    caixa.configure(state="disabled")
                self.selecoes_pacote[chave] = (caixa, entradas)
        Rotulo(f, text="DESCRIÇÃO", font=(FONTE, 10, "bold"), text_color=MUTED,
               anchor="w").grid(row=linha, column=0, sticky="ew", padx=8, pady=(8, 0))
        self.campo_descricao = ctk.CTkTextbox(f, height=70, fg_color=PAINEL,
                                              border_color=BORDA, border_width=1,
                                              font=(FONTE, 12), text_color=TEXTO)
        self.campo_descricao.grid(row=linha + 1, column=0, sticky="ew", padx=8, pady=4)
        if entrada:
            self.campo_descricao.insert("1.0", entrada.get("descricao", ""))

    def _dados_formulario(self):
        dados = {"nome": self.campo_nome.get(),
                 "descricao": self.campo_descricao.get("1.0", "end").strip()}
        if self.categoria == "pacotes":
            for chave, (caixa, entradas) in self.selecoes_pacote.items():
                escolhidas = []
                for pos in caixa.curselection():
                    item = dict(entradas[pos])
                    item.pop("id", None)
                    if chave == "tracos":
                        item["tipo"] = ("Vantagem" if item["pontos"] > 0
                                        else "Desvantagem")
                    escolhidas.append(item)
                dados[chave] = escolhidas
        else:
            for chave, campo in self.campos.items():
                dados[chave] = campo.get()
            if self.categoria == "armas":
                from .equipamentos import NOMES_DANO
                dados["perfis"] = [{
                    "nome": getattr(self, "_perfil_nome", "Ataque"),
                    "dano": dados.pop("dano"),
                    "tipo_dano": next(k for k, v in NOMES_DANO.items()
                                      if v == dados.pop("tipo_dano")),
                    "nh_manual": dados.pop("nh_manual"),
                    "aparar_mod": 0 if dados["categoria"] == "Corpo a corpo"
                    else None}, *getattr(self, "_perfil_extra", [])]
            elif self.categoria == "armaduras":
                if dados["cobertura"] in ("RD geral (corpo todo)", "Corpo todo"):
                    dados["cobertura"] = "RD geral (corpo todo)"
                    dados["protecoes"] = []
                else:
                    dados.pop("rd_geral", None)
                    dados["protecoes"] = getattr(self, "_protecoes_extra", []) or [
                        {"local": "Tronco", "rd": 2, "flexivel": False}]
        return dados

    def salvar_entrada(self):
        try:
            dados = self._dados_formulario()
            if self.editando:
                entrada = self.biblioteca.atualizar(self.categoria, self.editando, dados)
            else:
                entrada = self.biblioteca.adicionar(self.categoria, dados)
            self.ao_salvar(self.biblioteca)
        except ValueError as exc:
            messagebox.showerror("Confira a entrada", str(exc), parent=self)
            return
        self._listar(selecionar=entrada["id"])
        self._formulario(entrada)

    def remover(self):
        entrada = self._selecionada()
        if not entrada:
            return
        if not messagebox.askyesno(
                "Remover entrada",
                f"Remover “{entrada['nome']}” desta biblioteca?", parent=self):
            return
        self.biblioteca.remover(self.categoria, entrada["id"])
        self.ao_salvar(self.biblioteca)
        self._listar()
        self._formulario(None)


class CatalogoBibliotecas(_Dialogo):
    """Catálogo das bibliotecas ativas para inserir no editor (busca + inserir)."""

    def __init__(self, master, bibliotecas, categoria, ao_inserir):
        titulo = ("Pacotes prontos" if categoria == "pacotes"
                  else f"Catálogo · {ROTULOS[categoria]}")
        super().__init__(master, titulo, (620, 520), (420, 380))
        self.bibliotecas, self.categoria, self.ao_inserir = bibliotecas, categoria, ao_inserir
        self.grid_rowconfigure(2, weight=1)
        Rotulo(self, text=titulo, font=(FONTE, 17, "bold"), text_color=TEXTO,
               anchor="w").grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))
        self.busca_var = tk.StringVar()
        busca = ctk.CTkEntry(self, textvariable=self.busca_var, height=38,
                             placeholder_text="⌕  Buscar no catálogo",
                             placeholder_text_color=MUTED, border_color=BORDA,
                             fg_color=PAINEL, font=(FONTE, 12))
        busca.grid(row=1, column=0, sticky="ew", padx=16, pady=8)
        self.busca_var.trace_add("write", lambda *_: self._listar())
        self.lista = tk.Listbox(self, bg=PAINEL, fg=TEXTO, selectbackground=PAINEL2,
                                selectforeground=OURO, font=(FONTE, 12), bd=0,
                                highlightthickness=1, highlightcolor=BORDA,
                                activestyle="none")
        self.lista.grid(row=2, column=0, sticky="nsew", padx=16, pady=6)
        self.lista.bind("<Double-Button-1>", lambda _: self.inserir())
        self.detalhe = Rotulo(self, text="", font=(FONTE, 11), text_color=MUTED,
                              anchor="w", justify="left", wraplength=520)
        self.detalhe.grid(row=3, column=0, sticky="ew", padx=16, pady=2)
        self.lista.bind("<<ListboxSelect>>", lambda _: self._detalhar())
        acoes = Quadro(self, fg_color=FUNDO)
        acoes.grid(row=4, column=0, sticky="ew", padx=16, pady=(6, 14))
        acoes.grid_columnconfigure(0, weight=1)
        rotulo = "Aplicar pacote" if categoria == "pacotes" else "Inserir na ficha"
        botao(acoes, rotulo, self.inserir, primary=True).grid(row=0, column=1, padx=4)
        botao(acoes, "Fechar", self.destroy, tertiary=True).grid(row=0, column=2, padx=4)
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Return>", lambda _: self.inserir())
        self._listar()
        busca.focus_set()

    def _listar(self):
        self.resultados = catalogo(self.bibliotecas, self.categoria,
                                   self.busca_var.get())
        self.lista.delete(0, "end")
        for biblioteca, entrada in self.resultados:
            self.lista.insert("end", f"{_resumo_entrada(self.categoria, entrada)}"
                                     f"   ·   {biblioteca.nome}")
        if self.resultados:
            self.lista.selection_set(0)
        self._detalhar()

    def _detalhar(self):
        sel = self.lista.curselection()
        if not sel or not self.resultados:
            self.detalhe.configure(
                text="Nada encontrado. Ative uma biblioteca na aba Bibliotecas "
                     "ou ajuste a busca." if not self.resultados else "")
            return
        _biblioteca, entrada = self.resultados[sel[0]]
        self.detalhe.configure(text=entrada.get("descricao", "") or "Sem descrição.")

    def inserir(self):
        sel = self.lista.curselection()
        if not sel or not self.resultados:
            return
        _biblioteca, entrada = self.resultados[sel[0]]
        if self.ao_inserir(entrada):
            self.destroy()
