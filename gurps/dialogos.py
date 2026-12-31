"""Diálogos de descrição e consulta, separados do fluxo de sessão."""
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from .janelas import preparar_janela, controles_janela

from .modelo import descricao_valida
from .widgets import (OURO, BORDA, FUNDO, MUTED, PAINEL, Quadro, Componentes,
                      RolagemEstavel, CaixaSelecao)


class DialogoDescricao(ctk.CTkToplevel, Componentes):
    def __init__(self, master, titulo, descricao="", ao_salvar=None):
        super().__init__(master)
        self.title(titulo)
        preparar_janela(self,(660,480),(440,320))
        self.configure(fg_color=FUNDO)
        self.ao_salvar, self.dono = ao_salvar, master.winfo_toplevel()
        self.grab_anterior=self.grab_current()
        self.transient(self.dono)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        label = self._label(self, titulo, 0, size=18)
        label.configure(wraplength=600)
        self.texto = ctk.CTkTextbox(self, wrap="word", fg_color=PAINEL)
        self.texto.grid(row=1, column=0, sticky="nsew", padx=14, pady=10)
        self.texto.insert("1.0", descricao or ("" if ao_salvar else "Sem descrição cadastrada."))
        if ao_salvar:
            self._botao(self, "Salvar descrição", self.salvar, 2, primary=True)
        else:
            self.texto.configure(state="disabled")
            self._botao(self, "Fechar", self.fechar, 2)
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        controles_janela(self,3)
        self.after(50, self.grab_set)

    def salvar(self):
        try:
            self.ao_salvar(descricao_valida(self.texto.get("1.0", "end-1c")))
            self.fechar()
        except ValueError as exc:
            messagebox.showerror("Descrição inválida", str(exc), parent=self)

    def fechar(self):
        self.grab_release()
        self.destroy()
        if self.grab_anterior and self.grab_anterior.winfo_exists():
            self.grab_anterior.grab_set()


class ConsultaFicha(ctk.CTkToplevel, Componentes):
    """Consulta sem alterar a ficha; os detalhes são abertos ao clicar."""
    def __init__(self, master, registro):
        super().__init__(master)
        p = getattr(registro, "ficha", registro)  # ficha solta (Jogador)
        self.title(f"Consulta — {p.nome}")
        preparar_janela(self,(700,650),(520,400))
        self.transient(master)
        self.configure(fg_color=FUNDO)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._label(self, p.nome, 0, size=23, color=OURO)
        rolagem = RolagemEstavel(self, fg_color=FUNDO)
        rolagem.grid(row=1, column=0, sticky="nsew")
        page = rolagem.conteudo
        page.grid_columnconfigure(0, weight=1)
        cabecalho = (f"{registro.equipe} · {registro.estado}\n"
                     if hasattr(registro, "equipe") else "")
        self._label(page, f"{cabecalho}ST {p.ST} · DX {p.DX} · IQ {p.IQ} · HT {p.HT}\nPV {p.pv_atual}/{p.pv} · PF {p.pf_atual}/{p.pf} · Vontade {p.vontade} · Percepção {p.percepcao}\nVel. {p.velocidade_basica:g} · Esquiva {p.esquiva_efetiva} · Deslocamento {p.deslocamento_efetivo}\nDano {' / '.join(p.dano)} · Carga {p.nome_carga}", 0)
        row = 1
        for titulo, itens in (("Perícias", p.pericias), ("Traços e desvantagens", p.tracos)):
            self._label(page, titulo, row, size=18, color=OURO)
            row += 1
            if not itens:
                self._label(page, "Nenhum registro.", row, color=MUTED)
                row += 1
            for item in itens:
                complemento = f"NH {item.nh(p)}" if hasattr(item, "nh") else f"{item.pontos:+} pts"
                self._botao(page, f"{item.nome} · {complemento}  → Detalhes", lambda obj=item:
                             DialogoDescricao(self, obj.nome, obj.descricao), row)
                row += 1
        self._label(page, "Armas e armaduras", row, size=18, color=OURO)
        row += 1
        for a in p.armas:
            detalhe = " · ".join(f"{s.nome}: {a.expressao(s, p.ST)} {s.tipo_dano} (NH {s.nh(p)})" for s in a.perfis)
            self._label(page, f"{a.nome}: {detalhe}", row, size=12).configure(wraplength=570)
            row += 1
        for a in p.armaduras:
            detalhe = " · ".join(f"{s.local} RD {s.notacao}" for s in a.protecoes)
            self._label(page, f"{a.nome}: {detalhe}", row, size=12).configure(wraplength=570)
            row += 1
        self._botao(self, "Fechar consulta", self.destroy, 2)
        controles_janela(self,3)
        self.after(50, self.grab_set)


class DialogoPontosIniciais(ctk.CTkToplevel, Componentes):
    """Etapa inicial da ficha: orçamento definido ANTES de abrir o editor.

    Também serve ao ajuste explícito posterior (modo ajuste=True), que só
    confirma com registro no histórico. Presets GURPS + valor livre; limite
    de desvantagens padrão −50% do total, editável; nível de poder derivado.
    """
    def __init__(self, master, ao_confirmar, *, titulo="Pontos iniciais da ficha",
                 pontos=150, limite=None, ajuste=False, historico=()):
        from .modelo import PRESETS_PONTOS, limite_desvantagens_padrao, nivel_poder, inteiro
        super().__init__(master)
        self.title(titulo)
        preparar_janela(self, (560, 520), (360, 420))
        self.configure(fg_color=FUNDO)
        self.transient(master.winfo_toplevel())
        self.ao_confirmar, self.ajuste = ao_confirmar, ajuste
        self._inteiro, self._padrao, self._nivel = inteiro, limite_desvantagens_padrao, nivel_poder
        self.grid_columnconfigure(0, weight=1)
        self._label(self, titulo, 0, size=18, color=OURO)
        self._label(self, ("Mudar o orçamento é uma ação registrada no histórico da ficha."
                           if ajuste else
                           "Defina o orçamento de criação. No editor ele fica fixo; "
                           "mudar depois só por ajuste explícito e registrado."),
                    1, size=12, color=MUTED).configure(wraplength=500)
        self._label(self, "Presets GURPS", 2, size=12, color=MUTED)
        grade = Quadro(self, fg_color=FUNDO)
        grade.grid(row=3, column=0, sticky="ew", padx=12)
        self.botoes_preset = {}
        for n, preset in enumerate(PRESETS_PONTOS):
            grade.grid_columnconfigure(n % 5, weight=1, uniform="presets")
            b = self._botao(grade, str(preset), lambda v=preset: self._preset(v),
                            n // 5, n % 5)
            self.botoes_preset[preset] = b
        self.pontos_entry = self._entrada(self, "Pontos iniciais (valor livre)", 4, 0,
                                          str(pontos), 160)
        self.limite_entry = self._entrada(
            self, "Limite de desvantagens (ex.: −75)", 5, 0,
            str(limite_desvantagens_padrao(pontos) if limite is None else limite), 160)
        self.nivel_label = self._label(self, "", 6, size=13, color=OURO)
        self.motivo_entry = None
        linha = 7
        if ajuste:
            self.motivo_entry = self._entrada(self, "Motivo do ajuste (opcional)", linha, 0, "", 320)
            linha += 1
            if historico:
                ultimos = "\n".join(
                    f"• {h.get('de')} → {h.get('para')} pts"
                    + (f" · {h.get('motivo')}" if h.get('motivo') else "")
                    for h in list(historico)[-4:])
                self._label(self, "Histórico:\n" + ultimos, linha, size=11,
                            color=MUTED).configure(wraplength=500)
                linha += 1
        botoes = Quadro(self, fg_color=FUNDO)
        botoes.grid(row=linha, column=0, sticky="e", padx=12, pady=10)
        from .widgets import botao
        botao(botoes, "Cancelar", self.destroy, tertiary=True).grid(row=0, column=0, padx=5)
        self.confirmar_btn = botao(
            botoes, "Registrar ajuste" if ajuste else "Criar e abrir o editor",
            self.confirmar, primary=True, width=190)
        self.confirmar_btn.grid(row=0, column=1, padx=5)
        controles_janela(self, linha + 1)
        for entrada in (self.pontos_entry, self.limite_entry):
            entrada.bind("<KeyRelease>", lambda _: self._atualizar_nivel(), add="+")
        self.bind("<Return>", lambda _: self.confirmar())
        self.bind("<Escape>", lambda _: self.destroy())
        self._atualizar_nivel()
        self.after(50, self.grab_set)

    def _preset(self, valor):
        for entrada, texto in ((self.pontos_entry, str(valor)),
                               (self.limite_entry, str(self._padrao(valor)))):
            entrada.delete(0, "end"); entrada.insert(0, texto)
        self._atualizar_nivel()

    def _atualizar_nivel(self):
        try:
            pontos = self._inteiro(self.pontos_entry.get(), "Pontos iniciais")
            self.nivel_label.configure(
                text=f"Nível de poder: {self._nivel(pontos)} · {pontos} pts · "
                     f"desvantagens até {self.limite_entry.get().strip() or '—'} pts")
        except ValueError:
            self.nivel_label.configure(text="Informe os pontos iniciais em número inteiro.")

    def confirmar(self):
        try:
            pontos = self._inteiro(self.pontos_entry.get(), "Pontos iniciais")
            limite = self._inteiro(self.limite_entry.get(), "Limite de desvantagens")
            if limite > 0:
                raise ValueError("O limite de desvantagens deve ser zero ou negativo (ex.: −75).")
        except ValueError as exc:
            messagebox.showerror("Confira os pontos", str(exc), parent=self)
            return
        motivo = self.motivo_entry.get().strip() if self.motivo_entry else ""
        self.destroy()
        self.ao_confirmar(pontos, limite, motivo)


class DialogoSelecaoFichas(ctk.CTkToplevel, Componentes):
    """Oferece as fichas extraídas de um arquivo para importar (Jogador).

    Fichas de personagem vêm marcadas; NPCs (ex.: inimigos do elenco de
    uma mesa completa) vêm desmarcados — importar é escolha do jogador,
    nunca arrasta a mesa inteira em silêncio.
    """

    def __init__(self, master, fichas, ao_confirmar, origem=""):
        super().__init__(master)
        self.title("Importar fichas")
        preparar_janela(self, (560, 520), (420, 360))
        self.transient(master.winfo_toplevel())
        self.configure(fg_color=FUNDO)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._label(self, "Quais fichas importar?", 0, size=18, color=OURO)
        self._label(self, (f"Extraídas de {origem}. " if origem else "")
                    + "Só as marcadas entram nas suas fichas; "
                      "cena, combate e dados do mestre ficam de fora.",
                    1, size=12, color=MUTED).configure(wraplength=500)
        rolagem = RolagemEstavel(self, fg_color=PAINEL)
        rolagem.grid(row=2, column=0, sticky="nsew", padx=12, pady=10)
        lista = rolagem.conteudo
        lista.grid_columnconfigure(0, weight=1)
        self.selecoes = {}
        for row, ficha in enumerate(fichas):
            var = tk.BooleanVar(value=ficha.tipo == "Personagem")
            check = CaixaSelecao(
                lista,
                text=f"{ficha.nome} · {ficha.tipo} · "
                     f"{ficha.pontos_gastos}/{ficha.pontos_iniciais} pts",
                variable=var)
            check.grid(row=row, column=0, sticky="w", padx=12, pady=8)
            self.selecoes[id(ficha)] = (var, ficha)
        self.ao_confirmar = ao_confirmar
        self._botao(self, "Importar selecionadas", self.confirmar, 3,
                    primary=True)
        controles_janela(self, 4)
        self.after(50, self.grab_set)

    def confirmar(self):
        escolhidas = [ficha for var, ficha in self.selecoes.values()
                      if var.get()]
        self.destroy()
        self.ao_confirmar(escolhidas)
