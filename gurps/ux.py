"""Pequenos componentes de apresentação; nenhuma regra de combate vive aqui."""
from __future__ import annotations
import hashlib
import tkinter as tk
import customtkinter as ctk
from .widgets import (FUNDO, PAINEL, PAINEL2, BORDA, TEXTO, MUTED, OURO, VERMELHO, FONTE,
                      Quadro, Rotulo, BotaoLeve, RolagemEstavel, largura_logica,
                      colunas_cartoes, quebra_dinamica)

CORES_ESTADO = {
    'Pronto': '#B9C4CE', 'Ferido': '#F38986', 'Caído': '#D5AD69',
    'Concentrando': '#A4B9F5', 'Atordoado': '#D4ACF0',
    'Inconsciente': '#9BACC4', 'Morto': '#A1A1A1', 'Em fuga': '#E8B873',
}


class Dica:
    """Tooltip discreto, também acessível por foco de teclado."""
    def __init__(self, widget, texto):
        self.widget, self.texto, self.job, self.janela = widget, texto, None, None
        for evento in ('<Enter>', '<FocusIn>'):
            widget.bind(evento, self.agendar, add='+')
        for evento in ('<Leave>', '<FocusOut>', '<Destroy>', '<ButtonPress>'):
            widget.bind(evento, self.fechar, add='+')

    def agendar(self, _=None):
        if RolagemEstavel.rolando():
            return  # passar o cursor rolando não dispara tooltip em cada cartão
        self.fechar()
        self.job = self.widget.after(650, self.abrir)

    def abrir(self):
        self.job = None
        if not self.widget.winfo_exists(): return
        self.janela = tk.Toplevel(self.widget)
        self.janela.overrideredirect(True)
        tk.Label(self.janela, text=self.texto, bg=BORDA, fg=TEXTO,
                 padx=10, pady=7, wraplength=340, justify='left').pack()
        self.janela.geometry(f'+{self.widget.winfo_rootx()}+{self.widget.winfo_rooty()+self.widget.winfo_height()+4}')

    def fechar(self, _=None):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.janela:
            self.janela.destroy()
            self.janela = None


def menu_acoes(widget, acoes, acima=False):
    """Entradas: (texto, callback, destrutiva) ou (texto, subações)."""
    def construir(parent, entradas):
        menu = tk.Menu(parent, tearoff=False, bg=PAINEL, fg=TEXTO,
                       activebackground=BORDA, activeforeground=OURO,
                       borderwidth=1, relief='flat', font=('Segoe UI', 11))
        for entrada in entradas:
            if entrada is None:
                menu.add_separator()
            elif len(entrada) == 2 and isinstance(entrada[1], list):
                menu.add_cascade(label=entrada[0], menu=construir(menu, entrada[1]))
            else:
                titulo, comando, *destrutiva = entrada
                menu.add_command(label=titulo, command=comando,
                                 activeforeground=VERMELHO if destrutiva and destrutiva[0] else OURO)
        return menu
    antigo = getattr(widget, '_menu_acoes', None)
    if antigo: antigo.destroy()
    menu = construir(widget, acoes)
    widget._menu_acoes = menu
    try:
        if acima:  # navegação inferior: menu abre para cima, sem sair da tela
            menu.update_idletasks()
            y = max(0, widget.winfo_rooty() - menu.winfo_reqheight())
            menu.tk_popup(widget.winfo_rootx(), y)
        else:
            menu.tk_popup(widget.winfo_rootx(), widget.winfo_rooty()+widget.winfo_height())
    finally:
        menu.grab_release()


_CACHE_PHOTO = {}

def imagem_photo(retrato_base64, tamanho):
    """PhotoImage já no tamanho final, em cache (referência guardada aqui,
    senão o coletor de lixo apaga a imagem da tela)."""
    if not retrato_base64:
        return None
    chave = (hashlib.md5(retrato_base64.encode()).hexdigest(), tamanho)
    if chave in _CACHE_PHOTO:
        return _CACHE_PHOTO[chave]
    foto = None
    try:
        import base64, io
        bruto = base64.b64decode(retrato_base64)
        try:
            from PIL import Image, ImageTk
            pil = Image.open(io.BytesIO(bruto)); pil.load()
            pil = pil.convert("RGB").resize((tamanho, tamanho))
            foto = ImageTk.PhotoImage(pil)
        except ImportError:
            foto = tk.PhotoImage(data=bruto)
            fator = max(1, round(max(foto.width(), foto.height()) / tamanho))
            if fator > 1:
                foto = foto.subsample(fator, fator)
    except Exception:
        foto = None
    if len(_CACHE_PHOTO) > 200:
        _CACHE_PHOTO.clear()
    _CACHE_PHOTO[chave] = foto
    return foto


class Avatar(tk.Canvas):
    """Retrato quadrado de tamanho fixo num canvas nativo; senão, iniciais
    com cor derivada do nome. (CTkFrame+CTkLabel eram 2 canvases por cartão.)"""
    def __init__(self, master, nome, tamanho=40, retrato_base64="", retrato_mime=""):
        self._tamanho = tamanho
        super().__init__(master, width=tamanho, height=tamanho, bd=0,
                         highlightthickness=0,
                         bg=getattr(master, "_bg_logico", FUNDO))
        self.atualizar(nome, retrato_base64)

    def atualizar(self, nome, retrato_base64=""):
        if getattr(self, '_estado', None) == (nome, retrato_base64):
            return
        self._estado = (nome, retrato_base64)
        from .retrato import cor_avatar, iniciais as _iniciais
        self._imagem = imagem_photo(retrato_base64, self._tamanho)
        self.delete("all")
        t = self._tamanho
        if self._imagem:
            self.create_image(0, 0, anchor="nw", image=self._imagem)
        else:
            self.create_rectangle(0, 0, t, t, fill=cor_avatar(nome), outline="")
            self.create_text(t // 2, t // 2, text=_iniciais(nome), fill=TEXTO,
                             font=('Segoe UI', -max(13, t // 3), 'bold'))


class Icone(tk.Canvas):
    """Ícones vetoriais simples, sem fontes de símbolos dependentes do Windows."""
    def __init__(self, master, tipo, tamanho=24, fundo=FUNDO, cor=OURO):
        super().__init__(master, width=tamanho, height=tamanho, bg=fundo,
                         bd=0, highlightthickness=0)
        s = tamanho/24
        def line(*p): self.create_line(*[v*s for v in p], fill=cor, width=max(1.4, 1.5*s))
        def rect(*p): self.create_rectangle(*[v*s for v in p], outline=cor, width=1.5*s)
        def oval(*p): self.create_oval(*[v*s for v in p], outline=cor, width=1.5*s)
        if tipo == 'escudo':
            if tamanho>=40:
                for x in range(2,tamanho,5):
                    for y in range(2,tamanho,5):
                        self.create_line(x,y,x+1,y,fill='#313735')
            self.create_polygon(*[v*s for v in (12,2,21,5,20,14,17,19,12,23,7,19,4,14,3,5)], fill='', outline=cor, width=1.5*s)
            line(12,5,12,18); line(8,10,16,10)
        elif tipo == 'pessoa':
            oval(8,2,16,10); line(3,22,4,16,8,13,16,13,20,16,21,22)
        elif tipo == 'livro':
            line(12,5,8,3,2,3,2,20,8,20,12,22,16,20,22,20,22,3,16,3,12,5,12,22)
        elif tipo == 'espada':
            line(4,21,17,8,20,2,14,5,1,18); line(4,12,12,20)
        elif tipo == 'info':
            oval(3,3,21,21); line(12,11,12,17)
            self.create_oval(11*s,6.5*s,13*s,8.5*s,fill=cor,outline=cor)
        elif tipo == 'mochila':
            rect(4,7,20,22); line(8,7,8,2,16,2,16,7); rect(7,14,17,20)
        else:
            rect(3,3,21,21)
            for x,y in ((7,7),(17,7),(12,12),(7,17),(17,17)):
                self.create_oval((x-1)*s,(y-1)*s,(x+1)*s,(y+1)*s,fill=cor,outline=cor)



class EstadoVazio(Quadro):
    """Estado vazio enxuto: título, explicação curta e uma ação."""
    def __init__(self, master, titulo, detalhe, acao, comando):
        super().__init__(master, fg_color=PAINEL, border_width=1, border_color=BORDA)
        self.grid_columnconfigure(0, weight=1)
        Icone(self, 'escudo', 34, PAINEL).grid(row=0, column=0, pady=(26, 8))
        # Quebra pela largura real: wraplength fixo (520) cortava a frase
        # nas bordas em janela estreita/celular e com escala de 125%.
        titulo_label = Rotulo(self, text=titulo, font=(FONTE, 17, 'bold'),
                              text_color=TEXTO, anchor='center', justify='center',
                              wraplength=280)
        titulo_label.grid(row=1, column=0, sticky='ew', padx=20, pady=2)
        quebra_dinamica(titulo_label)
        detalhe_label = Rotulo(self, text=detalhe, font=(FONTE, 12), text_color=MUTED,
                               anchor='center', justify='center', wraplength=280)
        detalhe_label.grid(row=2, column=0, sticky='ew', padx=20, pady=4)
        quebra_dinamica(detalhe_label)
        from .widgets import botao
        self.acao = botao(self, acao, comando, primary=True)
        self.acao.grid(row=3, column=0, padx=20, pady=(12, 26))


class GradeCards(Quadro):
    """Refluxo só quando muda a largura; rolar não altera a geometria."""
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=getattr(master, "_bg_logico", FUNDO), **kwargs)
        self.cards, self._colunas, self._largura = [], None, 0
        self.bind('<Configure>', self.dispor, add='+')

    def dispor(self, evento=None):
        largura = evento.width if evento is not None else self.winfo_width()
        if largura == self._largura and self._colunas is not None:
            return
        self._largura = largura
        logica = largura_logica(self)
        cols = colunas_cartoes(logica)
        if cols == self._colunas:
            return
        self._colunas = cols
        for col in range(3):
            self.grid_columnconfigure(col, weight=1 if col < cols else 0,
                                      uniform='cards' if col < cols else '')
        for pos, card in enumerate(self.cards):
            card.grid(row=pos // cols, column=pos % cols, sticky='new', padx=6, pady=6)

    def definir(self, cards):
        if cards == self.cards:
            return
        self.cards, self._colunas = cards, None
        self.dispor()


class CartaoLista(Quadro):
    def __init__(self, master, ficha, legenda, acoes, abrir):
        super().__init__(master, fg_color=PAINEL, border_width=1, border_color=BORDA)
        self.grid_columnconfigure(1, weight=1)
        self.avatar = Avatar(self, ficha.nome, retrato_base64=ficha.retrato_base64,
                             retrato_mime=ficha.retrato_mime)
        self.avatar.grid(row=0, column=0, rowspan=2, padx=(14, 8), pady=14)
        self.nome = Rotulo(self, text='', text_color=TEXTO,
                           font=('Segoe UI', 15, 'bold'), anchor='w')
        self.nome.grid(row=0, column=1, sticky='ew', pady=(12, 0))
        self.legenda = Rotulo(self, text='', text_color=MUTED,
                              font=('Segoe UI', 11), anchor='w')
        self.legenda.grid(row=1, column=1, sticky='ew')
        from .widgets import botao
        self.menu = botao(self, '⋯', lambda: menu_acoes(self.menu, self._acoes),
                          tertiary=True, width=32)
        self.menu.grid(row=0, column=2, padx=8, pady=10)
        Dica(self.menu, 'Ações da ficha')
        self.atributos = Rotulo(self, text='', text_color=TEXTO,
                                font=('Segoe UI', 13), anchor='w')
        self.atributos.grid(row=2, column=0, columnspan=3, sticky='ew', padx=14, pady=4)
        self.vitais = Rotulo(self, text='', text_color=MUTED,
                             font=('Segoe UI', 12), anchor='w')
        self.vitais.grid(row=3, column=0, columnspan=3, sticky='ew', padx=14, pady=(2, 14))
        for w in (self, self.avatar, self.nome, self.legenda, self.atributos, self.vitais):
            w.bind('<Button-1>', lambda _: self._abrir())
        self.atualizar(ficha, legenda, acoes, abrir)

    def atualizar(self, ficha, legenda, acoes, abrir):
        self._acoes, self._abrir = acoes, abrir
        assinatura = (ficha.nome, ficha.retrato_base64, legenda, ficha.ST, ficha.DX,
                      ficha.IQ, ficha.HT, ficha.pv_atual, ficha.pf_atual,
                      ficha.pontos_gastos)
        if assinatura == getattr(self, '_assinatura', None):
            return
        self._assinatura = assinatura
        self.avatar.atualizar(ficha.nome, ficha.retrato_base64)
        self.nome.configure(text=ficha.nome)
        self.legenda.configure(text=legenda)
        self.atributos.configure(text=f'ST {ficha.ST}    DX {ficha.DX}    IQ {ficha.IQ}    HT {ficha.HT}')
        self.vitais.configure(text=f'PV {ficha.pv_atual}/{ficha.pv}   PF {ficha.pf_atual}/{ficha.pf}   ·   {ficha.pontos_gastos} pts')


class PilhaDesfazer:
    """Comandos inversos localizados: desfazer nunca reverte a sessão inteira."""
    def __init__(self): self.itens=[]
    def adicionar(self, contexto, descricao, comando):
        self.itens.append((contexto, descricao, comando))
        self.itens=self.itens[-30:]
    def ultimo(self, contexto):
        return next((x for x in reversed(self.itens) if x[0] == contexto), None)
    def desfazer(self, contexto):
        item=self.ultimo(contexto)
        if not item: return False
        item[2]()  # só remove o comando após sucesso, inclusive ao gravar biblioteca
        self.itens.remove(item)
        return True
    def limpar(self, contexto): self.itens=[x for x in self.itens if x[0]!=contexto]
