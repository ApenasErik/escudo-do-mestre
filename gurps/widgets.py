"""Sistema visual do Escudo do Mestre: tema, botões, campos e rolagem.

Fluidez (2026-12-30): dentro das áreas de rolagem só entram widgets nativos
leves (tk.Frame/Label/Button/Entry). Cada widget do CustomTkinter é um
canvas próprio com cantos arredondados e transparência; com dezenas de
cartões eram >2.000 canvases numa página, e rolar a janela embutida no
canvas deformava (fantasmas/esticamento) e travava no Windows. O CTk fica
na casca fixa (janela, menus suspensos, barra de rolagem), fora da rolagem.
A API visual (fg_color/text_color/border_color/width/height em px) é a
mesma de antes, traduzida aqui para o Tk nativo.
"""
import sys
import time
import tkinter as tk
from typing import Callable
import customtkinter as ctk
from .modelo import inteiro, decimal_finito

# Paleta contida: fundo quente escuro, um acento verde (ação), dourado (destaque).
FUNDO = "#101314"        # fundo da janela
PAINEL = "#1A1E20"       # cartões
PAINEL2 = "#22282B"      # campos / cartões internos
BORDA = "#31383C"
TEXTO = "#EDEAE2"
MUTED = "#9AA3A6"
ACENTO = "#7FBF92"       # ação primária
ACENTO_HOVER = "#97D1A8"
OURO = "#D9B878"         # destaque / tela ativa
VERMELHO = "#E88A86"
LATERAL = "#15181A"      # barra lateral
FONTE = "Segoe UI"


def _escala(widget):
    """Escala de DPI do CTk para dimensionar fontes/pixels dos widgets nativos."""
    try:
        from customtkinter.windows.widgets.scaling import ScalingTracker
        return ScalingTracker.get_widget_scaling(widget) or 1
    except Exception:
        return 1


def _fonte(widget, fonte):
    """(família, tamanho, estilo?) com tamanho em px lógicos -> px reais."""
    if not fonte:
        return fonte
    familia, tamanho, *estilo = fonte
    px = -max(8, round(abs(tamanho) * _escala(widget)))
    return (familia, px, *estilo)


def _traduzir(kwargs, fundo_padrao=None):
    """Traduz opções estilo CTk para opções do Tk nativo."""
    saida = {}
    for chave, valor in kwargs.items():
        if chave == "fg_color":
            saida["bg"] = fundo_padrao if valor == "transparent" else valor
        elif chave == "text_color":
            saida["fg"] = valor
        elif chave == "border_color":
            saida["highlightbackground"] = valor
            saida["highlightcolor"] = valor
        elif chave == "border_width":
            saida["highlightthickness"] = valor
        elif chave in ("corner_radius", "hover_color", "placeholder_text",
                       "placeholder_text_color"):
            continue
        else:
            saida[chave] = valor
    return saida


class Quadro(tk.Frame):
    """tk.Frame com a API de cores do CTk (sem canvas, sem transparência)."""
    def __init__(self, master, fg_color=FUNDO, corner_radius=0, border_width=0,
                 border_color=BORDA, **kwargs):
        bg = FUNDO if fg_color == "transparent" else fg_color
        self._bg_logico = bg
        for dim in ("width", "height"):  # px lógicos -> físicos (fonte já escala)
            if kwargs.get(dim):
                kwargs[dim] = round(kwargs[dim] * _escala(master))
        super().__init__(master, bg=bg, bd=0, highlightthickness=border_width,
                         highlightbackground=border_color, highlightcolor=border_color,
                         **_traduzir(kwargs))

    def configure(self, **kwargs):
        if "fg_color" in kwargs:
            cor = kwargs.pop("fg_color")
            self._bg_logico = FUNDO if cor == "transparent" else cor
            kwargs["bg"] = self._bg_logico
        for dim in ("width", "height"):
            if kwargs.get(dim):
                kwargs[dim] = round(kwargs[dim] * _escala(self))
        return super().configure(**_traduzir(kwargs))

    config = configure


class Rotulo(tk.Label):
    """tk.Label com text_color/fg_color do CTk; fundo sólido sempre."""
    def __init__(self, master, text="", font=(FONTE, 12), text_color=TEXTO,
                 fg_color=None, anchor="w", justify="left", wraplength=0, **kwargs):
        bg = fg_color or getattr(master, "_bg_logico", None) or FUNDO
        if bg == "transparent":
            bg = FUNDO
        self._bg_logico = bg
        super().__init__(master, text=text, font=_fonte(master, font), fg=text_color,
                         bg=bg, anchor=anchor, justify=justify,
                         wraplength=round(wraplength * _escala(master)) if wraplength else 0, bd=0, padx=0, pady=0,
                         **_traduzir(kwargs))

    def configure(self, **kwargs):
        if "font" in kwargs:
            kwargs["font"] = _fonte(self, kwargs["font"])
        if "fg_color" in kwargs:
            cor = kwargs.pop("fg_color")
            self._bg_logico = FUNDO if cor == "transparent" else cor
            kwargs["bg"] = self._bg_logico
        return super().configure(**_traduzir(kwargs))

    config = configure


def quebra_dinamica(rotulo, margem=8):
    """wraplength acompanha a largura real do rótulo (px físicos).

    wraplength fixo maior que o contêiner (ex.: 520 num cartão de 380, ou
    ampliado pela escala de 125%) faz o Tk centralizar/cortar o texto nas
    bordas em vez de quebrar. Aqui a quebra segue o <Configure>: o rótulo
    já nasce com wraplength pequeno para não inflar a largura pedida.
    """
    def _ajustar(evento):
        alvo = max(120, evento.width - margem)
        if abs(int(rotulo.cget('wraplength') or 0) - alvo) > 2:
            # configure() do Rotulo não escala wraplength: valor físico.
            rotulo.configure(wraplength=alvo)
    if not int(rotulo.cget('wraplength') or 0):
        rotulo.configure(wraplength=280)
    rotulo.bind('<Configure>', _ajustar, add='+')
    return rotulo


class BotaoLeve(tk.Button):
    """tk.Button plano: 1 widget, sem canvas nem cantos transparentes."""
    def __init__(self, master, text, command, width=140, height=34,
                 font=(FONTE, 12), fg_color=PAINEL2, text_color=TEXTO,
                 hover_color="#2B3337", border_color=BORDA, border_width=1,
                 anchor="center", **kwargs):
        self._bg = PAINEL2 if fg_color == "transparent" else fg_color
        self._fg = text_color
        self._hover = hover_color
        self._transparente = fg_color == "transparent"
        fundo_pai = getattr(master, "_bg_logico", FUNDO)
        if self._transparente:
            self._bg = fundo_pai
        chars = max(len(text) + 1, round(width / 8.5)) if width else 0
        super().__init__(
            master, text=text, command=command, font=_fonte(master, font),
            bg=self._bg, fg=self._fg, activebackground=hover_color,
            activeforeground=self._fg, disabledforeground=MUTED,
            relief="flat", bd=0, highlightthickness=border_width,
            highlightbackground=border_color, highlightcolor=OURO,
            width=chars, anchor=anchor, cursor="hand2",
            padx=6, pady=max(2, (height - 22) // 2), **_traduzir(kwargs))
        self.bind("<Enter>", self._entrou, add="+")
        self.bind("<Leave>", self._saiu, add="+")

    def _entrou(self, _=None):
        if str(self.cget("state")) != "disabled" and not RolagemEstavel.rolando():
            super().configure(bg=self._hover)

    def _saiu(self, _=None):
        super().configure(bg=self._bg)

    def configure(self, **kwargs):
        if "fg_color" in kwargs:
            cor = kwargs.pop("fg_color")
            self._transparente = cor == "transparent"
            self._bg = getattr(self.master, "_bg_logico", FUNDO) if self._transparente else cor
            kwargs["bg"] = self._bg
        if "hover_color" in kwargs:
            self._hover = kwargs.pop("hover_color")
            kwargs["activebackground"] = self._hover
        if "text_color" in kwargs:
            self._fg = kwargs.pop("text_color")
            kwargs["fg"] = self._fg
            kwargs["activeforeground"] = self._fg
        if "font" in kwargs:
            kwargs["font"] = _fonte(self, kwargs["font"])
        if "width" in kwargs and kwargs["width"]:
            kwargs["width"] = max(len(str(self.cget("text"))) + 1,
                                  round(kwargs["width"] / 8.5))
        if "height" in kwargs:
            altura = kwargs.pop("height")
            kwargs["pady"] = max(2, (altura - 22) // 2)
        return super().configure(**_traduzir(kwargs))

    config = configure


class EntradaLeve(tk.Entry):
    """tk.Entry plano com a API de cores do CTk."""
    def __init__(self, master, width=140, height=34, font=(FONTE, 12),
                 fg_color=PAINEL2, text_color=TEXTO, border_color=BORDA,
                 justify="left", **kwargs):
        self._bg_logico = PAINEL2 if fg_color == "transparent" else fg_color
        super().__init__(
            master, font=_fonte(master, font), bg=self._bg_logico, fg=text_color,
            insertbackground=TEXTO, disabledbackground=PAINEL, disabledforeground=MUTED,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=border_color, highlightcolor=OURO,
            width=max(4, round(width / 7.5)) if width else 20, justify=justify,
            **_traduzir(kwargs))

    def configure(self, **kwargs):
        if "font" in kwargs:
            kwargs["font"] = _fonte(self, kwargs["font"])
        if "height" in kwargs:
            kwargs.pop("height")
        if "width" in kwargs and kwargs["width"]:
            kwargs["width"] = max(4, round(kwargs["width"] / 7.5))
        if "fg_color" in kwargs:
            cor = kwargs.pop("fg_color")
            self._bg_logico = PAINEL2 if cor == "transparent" else cor
            kwargs["bg"] = self._bg_logico
        if "text_color" in kwargs:
            kwargs["fg"] = kwargs.pop("text_color")
        return super().configure(**_traduzir(kwargs))

    config = configure


class CaixaSelecao(tk.Checkbutton):
    """tk.Checkbutton plano (o CTkCheckBox é outro canvas por item)."""
    def __init__(self, master, text="", variable=None, command=None, width=0, **kwargs):
        bg = getattr(master, "_bg_logico", FUNDO)
        super().__init__(master, text=text, variable=variable, command=command,
                         font=_fonte(master, (FONTE, 12)), bg=bg, fg=TEXTO,
                         activebackground=bg, activeforeground=TEXTO,
                         selectcolor=PAINEL2, relief="flat", bd=0,
                         highlightthickness=0, anchor="w", cursor="hand2",
                         **_traduzir(kwargs))


class BarraProgresso(tk.Canvas):
    """Barra de PV/PF/carga num canvas nativo mínimo, redesenho só ao mudar."""
    def __init__(self, master, height=4, progress_color=ACENTO, fg_color=BORDA, **kwargs):
        bg = getattr(master, "_bg_logico", FUNDO)
        super().__init__(master, height=height, bg=bg, bd=0, highlightthickness=0)
        self._cor, self._trilho, self._fracao = progress_color, fg_color, 0.0
        self.bind("<Configure>", lambda _: self._desenhar(), add="+")

    def set(self, fracao):
        fracao = max(0.0, min(1.0, float(fracao)))
        if abs(fracao - self._fracao) < 0.001:
            return
        self._fracao = fracao
        self._desenhar()

    def _desenhar(self):
        largura, altura = self.winfo_width(), self.winfo_height()
        if largura <= 1:
            return
        self.delete("all")
        self.create_rectangle(0, 0, largura, altura, fill=self._trilho, outline="")
        if self._fracao > 0:
            self.create_rectangle(0, 0, largura * self._fracao, altura,
                                  fill=self._cor, outline="")

    def configure(self, **kwargs):
        if "progress_color" in kwargs:
            self._cor = kwargs.pop("progress_color")
        if "fg_color" in kwargs:
            self._trilho = kwargs.pop("fg_color")
        resultado = super().configure(**_traduzir(kwargs))
        self._desenhar()
        return resultado

    config = configure


def foco_visivel(widget):
    """Foco de teclado visível; Enter/Espaço acionam botões."""
    if isinstance(widget, BotaoLeve):
        widget.bind('<FocusIn>', lambda _: widget.configure(
            highlightbackground=OURO, highlightthickness=2), add='+')
        widget.bind('<FocusOut>', lambda _: widget.configure(
            highlightbackground=BORDA,
            highlightthickness=getattr(widget, '_borda_base', 1)), add='+')
    elif isinstance(widget, ctk.CTkButton):
        widget._canvas.configure(takefocus=1)
        widget.bind('<FocusIn>', lambda _: widget.configure(border_color=OURO, border_width=2), add='+')
        widget.bind('<FocusOut>', lambda _: widget.configure(
            border_color=BORDA, border_width=getattr(widget, '_borda_base', 1)), add='+')
        for evento in ('<Return>', '<space>'):
            widget.bind(evento, lambda _: widget.invoke(), add='+')
    elif isinstance(widget, (EntradaLeve, ctk.CTkEntry)):
        widget.bind('<FocusIn>', lambda _: widget.configure(border_color=OURO), add='+')
        widget.bind('<FocusOut>', lambda _: widget.configure(border_color=BORDA), add='+')
    return widget


def estilo_botao(b, primary=False, tertiary=False):
    b._borda_base = 0 if primary or tertiary else 1
    if primary:
        b.configure(fg_color=ACENTO, text_color="#0E1510", hover_color=ACENTO_HOVER,
                    border_color=BORDA, border_width=0)
    elif tertiary:
        b.configure(fg_color="transparent", text_color=MUTED, hover_color=PAINEL2,
                    border_color=BORDA, border_width=0)
    else:
        b.configure(fg_color=PAINEL2, text_color=TEXTO, hover_color="#2B3337",
                    border_color=BORDA, border_width=1)


def botao(master, text, command, primary=False, tertiary=False, destructive=False, width=140):
    b = BotaoLeve(master, text=text, command=command, height=34, width=width,
                  font=(FONTE, 12, "bold" if primary else "normal"))
    estilo_botao(b, primary, tertiary)
    if destructive:
        b.bind('<Enter>', lambda _: b.configure(text_color=VERMELHO), add='+')
        b.bind('<Leave>', lambda _: b.configure(text_color=MUTED if tertiary else TEXTO), add='+')
    return foco_visivel(b)


def largura_logica(widget):
    return widget.winfo_width() / _escala(widget)


def ponto_quebra(largura: float) -> str:
    """Pontos de quebra do layout (preparo para celular): largo/médio/estreito/toque."""
    if largura >= 1180:
        return "largo"
    if largura >= 860:
        return "medio"
    if largura >= 600:
        return "estreito"
    return "toque"


def colunas_cartoes(largura: float) -> int:
    return 3 if largura >= 1080 else (2 if largura >= 640 else 1)


class MenuEstavel(ctk.CTkOptionMenu):
    """CTk 5.2.2 não remove o callback de escala do DropdownMenu ao destruí-lo."""
    def destroy(self):
        from customtkinter.windows.widgets.scaling import CTkScalingBaseClass
        CTkScalingBaseClass.destroy(self._dropdown_menu)
        super().destroy()


class EditorNumero(Quadro):
    """− valor + com rótulo acima; texto inválido fica visível, sem mutar o modelo."""
    def __init__(self, master, titulo, comando: Callable, passo=1, compacto=False):
        super().__init__(master, fg_color=getattr(master, "_bg_logico", FUNDO))
        self.comando, self.passo, self.erro, self.silencio = comando, passo, "", False
        self.grid_columnconfigure(1, weight=1)
        self.rotulo = Rotulo(self, text=titulo, text_color=MUTED, anchor="w",
                             font=(FONTE, 11))
        self.rotulo.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        self.menos = BotaoLeve(self, text="−", width=30, height=32,
                               fg_color=PAINEL2, hover_color="#2B3337", text_color=TEXTO,
                               command=lambda: self.somar(-self.passo))
        self.menos.grid(row=1, column=0, padx=(0, 5))
        self.var = tk.StringVar()
        self.entry = EntradaLeve(self, textvariable=self.var, width=52 if compacto else 64,
                                 height=32, justify="center", border_color=BORDA,
                                 fg_color=PAINEL2, font=(FONTE, 13, "bold"))
        self.entry.grid(row=1, column=1, sticky="ew")
        self.mais = BotaoLeve(self, text="+", width=30, height=32,
                              fg_color=PAINEL2, hover_color="#2B3337", text_color=TEXTO,
                              command=lambda: self.somar(self.passo))
        self.mais.grid(row=1, column=2, padx=(5, 0))
        self.var.trace_add("write", self.mudou)
        foco_visivel(self.entry); foco_visivel(self.menos); foco_visivel(self.mais)

    def mudou(self, *_):
        if self.silencio:
            return
        try:
            valor = decimal_finito(self.var.get()) if self.passo != 1 else inteiro(self.var.get())
            self.comando(valor)
            self.erro = ""
            self.entry.configure(border_color=BORDA)
        except ValueError as exc:
            self.erro = str(exc)
            self.entry.configure(border_color=VERMELHO)

    def focado(self):
        foco = self.focus_get()
        return foco is not None and (foco == self.entry or str(foco).startswith(str(self.entry) + "."))

    def definir(self, valor, forcar=False):
        if not forcar and (self.focado() or self.erro):
            return
        texto = f"{valor:g}" if isinstance(valor, float) else str(valor)
        if not forcar and self.var.get() == texto and not self.erro:
            return
        self.silencio = True
        self.var.set(texto)
        self.silencio = False
        self.erro = ""
        self.entry.configure(border_color=BORDA)

    def somar(self, delta):
        try:
            atual = decimal_finito(self.var.get())
            novo = atual + delta
            if self.passo == 1:
                novo = inteiro(novo)
            self.comando(novo)
            self.definir(novo, True)
        except ValueError as exc:
            self.erro = str(exc)
            self.entry.configure(border_color=VERMELHO)


class Componentes:
    """Ajudantes de construção: rótulo, botão, cartão, campo e menu em grade."""
    def _label(self, master, text, row, column=0, size=13, color=TEXTO, **grid):
        label = Rotulo(master, text=text, text_color=color, anchor="w", justify="left",
                       font=(FONTE, size))
        label.grid(row=row, column=column, padx=12, pady=3, sticky="ew", **grid)
        if len(text) > 40:  # notas longas quebram pela largura real, sem corte
            quebra_dinamica(label)
        return label

    def _botao(self, master, text, command, row, column=0, primary=False, tertiary=False, **grid):
        destrutivo = any(p in text.casefold() for p in ('excluir', 'remover'))
        b = botao(master, text, command, primary, tertiary or destrutivo, destrutivo)
        b.grid(row=row, column=column, sticky="ew", padx=6, pady=5, **grid)
        return b

    def _card(self, master, row, column=0, **grid):
        card = Quadro(master, fg_color=PAINEL, border_width=1, border_color=BORDA)
        card.grid(row=row, column=column, sticky="ew", padx=6, pady=6, **grid)
        card.grid_columnconfigure(0, weight=1)
        return card

    def _secao(self, master, titulo=None):
        """Cartão empilhado (pack) para páginas com rolagem: altura natural."""
        card = Quadro(master, fg_color=PAINEL, border_width=1, border_color=BORDA)
        card.pack(fill="x", padx=14, pady=7)
        card.grid_columnconfigure(0, weight=1)
        if titulo:
            Rotulo(card, text=titulo, font=(FONTE, 15, "bold"), text_color=TEXTO,
                   anchor="w").grid(row=0, column=0, columnspan=8, sticky="ew",
                                    padx=16, pady=(14, 4))
        return card

    def _entrada(self, master, titulo, row, column, valor="", largura=120):
        box = Quadro(master, fg_color=getattr(master, "_bg_logico", FUNDO))
        box.grid(row=row, column=column, sticky="new", padx=8, pady=4)
        box.grid_columnconfigure(0, weight=1)
        self._label(box, titulo, 0, size=11, color=MUTED)
        entry = EntradaLeve(box, width=largura, height=34, border_color=BORDA,
                            fg_color=PAINEL2, font=(FONTE, 12))
        entry.grid(row=1, column=0, sticky="ew")
        entry.insert(0, valor)
        foco_visivel(entry)
        return entry

    def _menu(self, master, titulo, values, row, column, command=None, largura=145):
        box = Quadro(master, fg_color=getattr(master, "_bg_logico", FUNDO))
        box.grid(row=row, column=column, sticky="new", padx=8, pady=4)
        box.grid_columnconfigure(0, weight=1)
        self._label(box, titulo, 0, size=11, color=MUTED)
        menu = MenuEstavel(box, values=list(values), width=largura, height=34, command=command,
                           fg_color=PAINEL2, button_color=BORDA, button_hover_color="#3A4348",
                           dropdown_fg_color=PAINEL, dropdown_hover_color=PAINEL2,
                           text_color=TEXTO, font=(FONTE, 12), dynamic_resizing=False)
        menu.grid(row=1, column=0, sticky="ew")
        return menu

    def _limpar(self, frame):
        for child in frame.winfo_children():
            child.destroy()


class RolagemEstavel(Quadro):
    """Área com rolagem vertical SEM canvas: recorte + place.

    Causa real da deformação no Windows do Erik (DPI 125%, 1920x1080,
    reproduzido em 2026-12-30): o conteúdo era uma janela embutida num
    tk.Canvas (create_window) rolada em passos animados fracionados a cada
    12 ms. No Windows, rolar janela embutida em canvas com escala de DPI
    redesenha com fantasmas/esticamento. Agora o conteúdo é um frame comum
    dentro de um frame-recorte, deslocado com place(y=-deslocamento): são
    janelas filhas normais movidas pelo sistema, sem canvas e sem animação
    — a roda aplica o passo de uma vez.
    """
    _instancias = {}
    _ultima_rolagem = 0.0

    @classmethod
    def rolando(cls):
        return time.monotonic() - cls._ultima_rolagem < 0.18

    def __init__(self, master, fg_color=FUNDO, **kwargs):
        super().__init__(master, fg_color=fg_color, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.recorte = Quadro(self, fg_color=fg_color)
        self.recorte.grid(row=0, column=0, sticky="nsew")
        self.conteudo = Quadro(self.recorte, fg_color=fg_color)
        self.conteudo.place(x=0, y=0)
        self.canvas = self  # compatibilidade: yview/yview_moveto/cget abaixo
        self._parent_canvas = self
        self.barra = ctk.CTkScrollbar(self, orientation="vertical",
                                      command=self._comando_barra, width=14,
                                      button_color=BORDA, button_hover_color="#454F54",
                                      fg_color=fg_color)
        self.barra.grid(row=0, column=1, sticky="ns")
        self._deslocamento = 0
        self._recorte_tamanho = (0, 0)
        self._conteudo_req = (0, 0)
        self._aplicado = None
        self.recorte.bind("<Configure>", self._redimensionou)
        self.conteudo.bind("<Configure>", self._redimensionou)
        raiz = self.winfo_toplevel()
        areas = self._instancias.setdefault(raiz, set())
        if not areas:
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                raiz.bind_all(seq, self._despachar_roda, add="+")
        areas.add(self)

    # -- geometria ---------------------------------------------------------
    def _redimensionou(self, _evento=None):
        self._aplicar()

    def _aplicar(self):
        if not self.winfo_exists():
            return
        largura = self.recorte.winfo_width()
        altura_recorte = self.recorte.winfo_height()
        if largura <= 1 or altura_recorte <= 1:
            return
        altura = max(self.conteudo.winfo_reqheight(), altura_recorte)
        maximo = max(0, altura - altura_recorte)
        self._deslocamento = max(0, min(self._deslocamento, maximo))
        estado = (largura, altura, self._deslocamento)
        if estado != self._aplicado:
            self._aplicado = estado
            self.conteudo.place_configure(x=0, y=-self._deslocamento,
                                          width=largura, height=altura)
        if altura > 0:
            self.barra.set(self._deslocamento / altura,
                           (self._deslocamento + altura_recorte) / altura)

    @property
    def _precisa_rolar(self):
        return self.conteudo.winfo_reqheight() > self.recorte.winfo_height() + 2

    def rolar_para_topo(self):
        self._deslocamento = 0
        self._aplicar()

    # -- interface estilo canvas (testes e barra) ---------------------------
    def yview(self):
        altura = max(self.conteudo.winfo_reqheight(), 1)
        return (self._deslocamento / altura,
                (self._deslocamento + self.recorte.winfo_height()) / altura)

    def yview_moveto(self, fracao):
        altura = self.conteudo.winfo_reqheight()
        self._deslocamento = round(float(fracao) * altura)
        RolagemEstavel._ultima_rolagem = time.monotonic()
        self._aplicar()

    def yview_scroll(self, numero, o_que="units"):
        passo = int(numero) * (48 if o_que == "units" else self.recorte.winfo_height())
        self._deslocamento += passo
        RolagemEstavel._ultima_rolagem = time.monotonic()
        self._aplicar()

    def cget(self, chave):
        if chave == "scrollregion":
            return (0, 0, self.recorte.winfo_width(),
                    max(self.conteudo.winfo_reqheight(), self.recorte.winfo_height()))
        return super().cget(chave)

    def _comando_barra(self, *args):
        if not args:
            return
        if args[0] == "moveto":
            self.yview_moveto(float(args[1]))
        elif args[0] == "scroll":
            self.yview_scroll(int(args[1]), args[2] if len(args) > 2 else "units")

    # -- roda do mouse: passo direto, sem animação --------------------------
    @classmethod
    def _despachar_roda(cls, event):
        widget = event.widget
        while widget is not None:
            if isinstance(widget, (tk.Text, tk.Listbox)):
                return
            if isinstance(widget, RolagemEstavel):
                if widget.winfo_ismapped():
                    widget._roda(event)
                return
            widget = getattr(widget, "master", None)

    def _roda(self, event):
        if not self._precisa_rolar:
            return
        num, delta = getattr(event, "num", None), getattr(event, "delta", 0)
        if num in (4, 5):
            pixels = -48 if num == 4 else 48
        elif sys.platform == "darwin":
            pixels = -int(delta) * 8
        else:
            pixels = -int(delta / 120 * 48) or (-1 if delta > 0 else 1)
        self._deslocamento += pixels
        RolagemEstavel._ultima_rolagem = time.monotonic()
        self._aplicar()

    def destroy(self):
        try:
            raiz = self.winfo_toplevel()
        except tk.TclError:
            raiz = None
        areas = self._instancias.get(raiz)
        if areas is not None:
            areas.discard(self)
            if not areas:
                del self._instancias[raiz]
        try:
            super().destroy()
        except tk.TclError:
            pass
