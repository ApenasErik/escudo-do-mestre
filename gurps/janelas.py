"""Janelas com tamanho ajustável, inclusive com escala de tela maior que 100%."""
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from .widgets import FUNDO, MUTED, TEXTO, EntradaLeve, Quadro, Rotulo, botao


def tamanho_disponivel(janela):
    escala = janela._get_window_scaling()
    return (max(320, int(janela.winfo_screenwidth()/escala)-80),
            max(240, int(janela.winfo_screenheight()/escala)-100))


def preparar_janela(janela, tamanho=(920, 780), minimo=(760, 440)):
    largura, altura = tamanho_disponivel(janela)
    janela.resizable(True, True)
    janela.minsize(min(minimo[0], largura), min(minimo[1], altura))
    w,h=min(tamanho[0],largura),min(tamanho[1],altura)
    janela.update_idletasks()
    escala=janela._get_window_scaling()
    x=max(0,int((janela.winfo_screenwidth()/escala-w)/2))
    y=max(0,int((janela.winfo_screenheight()/escala-h)/2)-20)
    janela.geometry(f'{w}x{h}+{x}+{y}')


def controles_janela(janela, row):
    """O botão também funciona em janelas modais sem maximizar nativo."""
    faixa = Quadro(janela, fg_color=FUNDO, height=26)
    faixa.grid(row=row, column=0, sticky='ew', padx=10, pady=(0,5))
    faixa.grid_columnconfigure(0, weight=1)
    Rotulo(faixa, text='Arraste as bordas ou o canto para redimensionar',
                 font=('Segoe UI',10), text_color=MUTED, anchor='w').grid(row=0,column=0,sticky='ew')
    restaurar = None
    def alternar():
        nonlocal restaurar
        if restaurar is None:
            restaurar = janela.geometry()
            largura, altura = tamanho_disponivel(janela)
            janela.geometry(f'{largura}x{altura}+20+20')
            ampliar.configure(text='Restaurar')
        else:
            janela.geometry(restaurar)
            restaurar = None
            ampliar.configure(text='Ampliar')
    ampliar = botao(faixa,'Ampliar',alternar,tertiary=True,width=80)
    ampliar.configure(height=24)
    ampliar.grid(row=0,column=1,padx=6)
    grip = ttk.Sizegrip(faixa)
    grip.grid(row=0,column=2,sticky='se')
    janela.ampliar_btn = ampliar
    janela.alca_redimensionar = grip
    return faixa


class DialogoTexto(ctk.CTkToplevel):
    """Substitui o InputDialog fixo, mantendo a mesma operação get_input()."""
    def __init__(self, master, text, title):
        super().__init__(master)
        self.resultado = None
        self.title(title)
        self.transient(master.winfo_toplevel())
        self.configure(fg_color=FUNDO)
        preparar_janela(self,(560,250),(400,210))
        self.grid_columnconfigure(0,weight=1)
        self.grid_rowconfigure(0,weight=1)
        Rotulo(self,text=text,wraplength=460,text_color=TEXTO).grid(row=0,column=0,sticky='ew',padx=16,pady=12)
        self.entrada = EntradaLeve(self, width=420)
        self.entrada.grid(row=1,column=0,sticky='ew',padx=16,pady=8)
        botoes=Quadro(self,fg_color=FUNDO)
        botoes.grid(row=2,column=0,sticky='e',padx=12,pady=8)
        botao(botoes,'Cancelar',self.destroy,tertiary=True).grid(row=0,column=0,padx=5)
        botao(botoes,'Confirmar',self.confirmar,primary=True).grid(row=0,column=1,padx=5)
        controles_janela(self,3)
        self.bind('<Return>',lambda _:self.confirmar())
        self.bind('<Escape>',lambda _:self.destroy())
        self.after(60,self._focar)

    def _focar(self):
        self.grab_set()
        self.entrada.focus_set()

    def confirmar(self):
        self.resultado=self.entrada.get()
        self.destroy()

    def get_input(self):
        self.wait_window(self)
        return self.resultado
