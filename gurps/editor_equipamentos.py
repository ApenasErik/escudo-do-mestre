"""Formulários de armas/armaduras: rascunhos, perfis e proteção por local."""
from dataclasses import asdict
import tkinter as tk
from copy import deepcopy
from .ux import PilhaDesfazer
from .janelas import preparar_janela, controles_janela
from tkinter import messagebox
import customtkinter as ctk

from .equipamentos import COBERTURAS, ataques_basicos, rd_media, sugestao_rd_uniforme, Arma, Armadura, PerfilAtaque, Protecao, LOCAIS, NOMES_DANO, CATEGORIAS_ARMA
from .modelo import inteiro
from .widgets import (CaixaSelecao, Componentes, EntradaLeve, Quadro,
                      RolagemEstavel, FUNDO, PAINEL, MUTED, OURO, BORDA)


class DialogoEquipamento(ctk.CTkToplevel, Componentes):
    def iniciar(self, master, titulo, salvar):
        self.dono, self.ao_salvar = master, salvar
        self.acoes_desfazer=PilhaDesfazer()
        self.title(titulo)
        preparar_janela(self,(920,780),(800,470))
        self.configure(fg_color=FUNDO)
        self.transient(master.winfo_toplevel())
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._label(self, titulo, 0, size=21, color=OURO)
        rolagem = RolagemEstavel(self, fg_color=FUNDO)
        rolagem.grid(row=1, column=0, sticky="nsew")
        self.page = rolagem.conteudo
        rodape = Quadro(self, fg_color=FUNDO)
        rodape.grid(row=2, column=0, sticky="ew", padx=12, pady=8)
        rodape.grid_columnconfigure((0, 1), weight=1)
        self._botao(rodape, "Cancelar", self.fechar, 0, 0)
        self._botao(rodape, "Aplicar equipamento", self.salvar, 0, 1, primary=True)
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        controles_janela(self,3)
        self.after(60, self.grab_set)

    def identidade(self, equipamento):
        f = self._secao(self.page)
        f.grid_columnconfigure((0, 1, 2), weight=1)
        self.nome = self._entrada(f, "Nome", 0, 0, equipamento.nome, 200)
        self.peso = self._entrada(f, "Peso total (kg)", 0, 1, str(equipamento.peso))
        self.custo = self._entrada(f, "Custo ($)", 0, 2, str(equipamento.custo))
        self.carregada = tk.BooleanVar(value=equipamento.carregada)
        self.equipada = tk.BooleanVar(value=equipamento.equipada)
        CaixaSelecao(f, text="Carregada (conta na carga)", variable=self.carregada).grid(row=1, column=0, padx=12, pady=10, sticky="w")
        CaixaSelecao(f, text="Equipada / vestida", variable=self.equipada).grid(row=1, column=1, padx=12, pady=10, sticky="w")
        return f

    def comuns(self):
        return dict(nome=self.nome.get(), peso=self.peso.get(), custo=self.custo.get(),
                    carregada=self.carregada.get(), equipada=self.equipada.get(), id=self.obj.id)

    def fechar(self):
        self.grab_release()
        self.destroy()
        if isinstance(self.dono,ctk.CTkToplevel) and self.dono.winfo_exists():
            self.dono.grab_set()


class DialogoArma(DialogoEquipamento):
    def __init__(self, master, personagem, ao_salvar, arma=None):
        super().__init__(master)
        self.personagem = personagem
        self.obj = Arma.from_dict(asdict(arma)) if arma else Arma(perfis=[PerfilAtaque()])
        self.iniciar(master, "Arma e perfis de ataque", ao_salvar)
        self.identidade(self.obj)
        f = self._secao(self.page)
        f.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.categoria = self._menu(f, "Categoria", CATEGORIAS_ARMA, 0, 0, lambda _: self.atualizar_tipo(), 170)
        self.categoria.set(self.obj.categoria)
        self.acc = self._entrada(f, "Acc", 0, 1, str(self.obj.acc), 70)
        self.cdt = self._entrada(f, "CdT", 0, 2, str(self.obj.cdt), 70)
        self.rcl = self._entrada(f, "Rcl", 0, 3, str(self.obj.rcl), 70)
        self.alcance = self._entrada(f, "Alcance (C,1 · 25/50…)", 2, 0, self.obj.alcance, 120)
        self.maos = self._menu(f, "Mãos", ["1 mão", "2 mãos"], 2, 1, largura=110)
        self.maos.set("2 mãos" if self.obj.maos == 2 else "1 mão")
        self.aviso = self._label(f, "", 1, size=12, color=MUTED, columnspan=4)
        self.aviso.configure(wraplength=740)
        self.lista = self._secao(self.page)
        self.form = f = self._secao(self.page)
        f.grid_columnconfigure((0, 1, 2), weight=1)
        self._label(f, "Perfil de ataque", 0, size=17, columnspan=3)
        self.perfil_nome = self._entrada(f, "Nome do perfil", 1, 0, "Ataque")
        self.dano = self._entrada(f, "Dano editável (GeB+1 · GdP · 2d+2)", 1, 1, "GeB+1")
        self.tipo = self._menu(f, "Tipo de dano", NOMES_DANO.values(), 1, 2, largura=175)
        self.mapa_pericias = {"NH informado / predefinido": None, **{p.nome: p.id for p in personagem.pericias}}
        self.pericia = self._menu(f, "Perícia vinculada", self.mapa_pericias, 2, 0, lambda _: self.pericia_mudou(), 180)
        self.nh = self._entrada(f, "NH informado", 2, 1, "10")
        self.aparar = self._entrada(f, "Mod. Aparar (vazio = não)", 2, 2, "0")
        self._botao(f, "Guardar este perfil", self.guardar_perfil, 3, 0)
        self._botao(f, "+ Novo perfil", lambda: self.carregar_perfil(None), 3, 1)
        self._label(f, "Perfis compartilham o peso da arma. NH vinculado acompanha o atributo da perícia.", 4, size=12, color=MUTED, columnspan=3).configure(wraplength=720)
        self.previa_dano = self._label(f, "", 5, size=12, color=OURO, columnspan=3)
        self.dano.bind("<KeyRelease>", lambda _: self._previa_dano())
        self.undo_perfil=self._botao(f,"Desfazer exclusão",self.desfazer_perfil,3,2,tertiary=True)
        self.undo_perfil.configure(state="disabled")
        self.perfil_id = None
        self.renderizar()
        self.carregar_perfil(self.obj.perfis[0])
        self.atualizar_tipo()

    @staticmethod
    def preencher(entry, valor):
        entry.configure(state="normal")
        entry.delete(0, "end")
        entry.insert(0, str(valor))

    def atualizar_tipo(self):
        fogo = self.categoria.get() == "Arma de fogo"
        for e in (self.acc, self.cdt, self.rcl):
            e.configure(state="normal" if fogo else "disabled")
        self.aviso.configure(text="Arma de fogo: dano fixo, independente de ST. Acc exige Mirar; CdT/Rcl ficam disponíveis para consulta." if fogo else
                             "Dano editável: GdP/GeB± acompanha a ST; dados fixos como 2d+2 valem como escritos. Aparar só em corpo a corpo.")
        self.aparar.configure(state="normal" if self.categoria.get() == "Corpo a corpo" else "disabled")

    def _previa_dano(self):
        try:
            perfil = PerfilAtaque(dano=self.dano.get() or "GeB")
            texto = Arma(categoria=self.categoria.get(),
                         perfis=[perfil]).expressao(perfil, self.personagem.ST)
            self.previa_dano.configure(
                text=f"Com ST {self.personagem.ST}: {texto} "
                     f"({self.tipo.get()}) — edite o dano e guarde o perfil.")
        except ValueError as exc:
            self.previa_dano.configure(text=str(exc))

    def pericia_mudou(self):
        self.nh.configure(state="normal" if self.mapa_pericias.get(self.pericia.get()) is None else "disabled")

    def carregar_perfil(self, perfil):
        self.perfil_id = perfil.id if perfil else None
        self.preencher(self.perfil_nome, perfil.nome if perfil else "")
        self.preencher(self.dano, perfil.dano if perfil else ("2d" if self.categoria.get() == "Arma de fogo" else "GeB"))
        self.tipo.set(NOMES_DANO[perfil.tipo_dano] if perfil else NOMES_DANO["cr"])
        self.pericia.set(next((n for n, i in self.mapa_pericias.items() if i == (perfil.pericia_id if perfil else None)), "NH informado / predefinido"))
        self.preencher(self.nh, perfil.nh_manual if perfil and perfil.nh_manual is not None else 10)
        self.preencher(self.aparar, perfil.aparar_mod if perfil and perfil.aparar_mod is not None else "")
        self.pericia_mudou()
        self.atualizar_tipo()
        self._previa_dano()

    def guardar_perfil(self):
        try:
            ident = self.mapa_pericias[self.pericia.get()]
            p = PerfilAtaque(nome=self.perfil_nome.get(), dano=self.dano.get(),
                tipo_dano=next(k for k,v in NOMES_DANO.items() if v == self.tipo.get()),
                pericia_id=ident, nh_manual=None if ident else self.nh.get(),
                aparar_mod=self.aparar.get() if self.aparar.get().strip() and self.categoria.get() == "Corpo a corpo" else None)
            if self.perfil_id:
                p.id = self.perfil_id
            Arma(categoria=self.categoria.get(), perfis=[p])  # valida expressão antes de alterar o rascunho
            self.obj.perfis = [p if x.id == p.id else x for x in self.obj.perfis] if self.perfil_id else [*self.obj.perfis, p]
            self.perfil_id = p.id
            self.renderizar()
            return True
        except (ValueError, KeyError, StopIteration) as exc:
            messagebox.showerror("Confira o perfil", str(exc), parent=self)
            return False

    def remover_perfil(self, ident):
        item=next(p for p in self.obj.perfis if p.id==ident)
        if not messagebox.askyesno('Excluir perfil',f'Remover {item.nome}? Você poderá desfazer.',parent=self):return
        indice=self.obj.perfis.index(item);copia=deepcopy(item)
        def restaurar():
            self.obj.perfis.insert(min(indice,len(self.obj.perfis)),deepcopy(copia))
            self.renderizar();self.carregar_perfil(self.obj.perfis[indice])
        self.acoes_desfazer.adicionar('perfis',item.nome,restaurar)
        self.obj.perfis=[p for p in self.obj.perfis if p.id!=ident]
        self.renderizar();self.carregar_perfil(self.obj.perfis[0] if self.obj.perfis else None)
        self.undo_perfil.configure(state='normal')

    def desfazer_perfil(self):
        self.acoes_desfazer.desfazer('perfis')
        self.undo_perfil.configure(state='normal' if self.acoes_desfazer.ultimo('perfis') else 'disabled')

    def renderizar(self):
        self._limpar(self.lista)
        for row,p in enumerate(self.obj.perfis):
            self._label(self.lista, f"{p.nome} · {p.dano} {p.tipo_dano} · NH {p.nh(self.personagem)}", row).configure(wraplength=420)
            self._botao(self.lista, "Editar", lambda obj=p: self.carregar_perfil(obj), row, 1)
            b=self._botao(self.lista, "Remover", lambda ident=p.id: self.remover_perfil(ident), row, 2)
            b.configure(width=85)

    def salvar(self):
        if self.perfil_nome.get().strip() and not self.guardar_perfil():
            return False
        try:
            arma = Arma(**self.comuns(), categoria=self.categoria.get(), perfis=self.obj.perfis,
                        acc=self.acc.get(), cdt=self.cdt.get(), rcl=self.rcl.get(),
                        alcance=self.alcance.get(),
                        maos=2 if self.maos.get() == "2 mãos" else 1)
            self.ao_salvar(arma)
            self.fechar()
            return True
        except ValueError as exc:
            messagebox.showerror("Confira a arma", str(exc), parent=self)
            return False


class DialogoArmadura(DialogoEquipamento):
    def __init__(self, master, ao_salvar, armadura=None):
        super().__init__(master)
        self.obj = Armadura.from_dict(asdict(armadura)) if armadura else Armadura()
        self.iniciar(master, "Armadura e proteção por localização", ao_salvar)
        f=self.identidade(self.obj)
        self.camada=self._entrada(f, "Camada (maior = externa)", 2, 0, str(self.obj.camada))
        self.cobertura=self._menu(f, "Cobertura / RD geral", list(COBERTURAS), 2, 1,
                                  lambda _: self._alternar_rd_geral())
        cobertura_atual = ("RD geral (corpo todo)"
                           if self.obj.rd_geral is not None
                           or self.obj.cobertura == "Corpo todo"
                           else self.obj.cobertura)
        self.cobertura.set(cobertura_atual)
        self._label(f, "Com cobertura, a RD do tronco vale para toda a área. Peso/custo de torso: ×1,2 virilha · ×2 membros · ×2,5 corpo todo. Tabela rápida: RD 4 = 13 kg/$550 · RD 6 = 22 kg/$1.400 · RD 8 = 35 kg/$3.000.", 4, size=11, color=MUTED, columnspan=3).configure(wraplength=720)
        self._label(f, "RD dupla: defina quais danos usam o segundo valor. Ex.: malha 4/2* → cr.\nColete balístico: normalmente cr, imp; consulte as notas da peça.", 3, size=12, color=MUTED, columnspan=3).configure(wraplength=720)
        # RD geral: um valor só, corpo todo, sem selecionar peça.
        geral = self._secao(self.page)
        geral.grid_columnconfigure((0, 1, 2), weight=1)
        self._label(geral, "RD geral — protege o corpo todo, sem peça", 0,
                    size=15, color=OURO, columnspan=3)
        rd_inicial = self.obj.rd_geral
        if rd_inicial is None and self.obj.cobertura == "Corpo todo" and self.obj.protecoes:
            rd_inicial = self.obj.protecoes[0].rd
        self.rd_geral_campo = self._entrada(
            geral, "RD geral (ex.: 4)", 1, 0,
            str(rd_inicial if rd_inicial is not None else 4), 110)
        self.rd_geral_flex = tk.BooleanVar(value=bool(self.obj.rd_geral_flexivel))
        CaixaSelecao(geral, text="Flexível (*) — trauma contundente",
                     variable=self.rd_geral_flex).grid(row=1, column=1, padx=12,
                                                       pady=10, sticky="w")
        self._label(geral, "Vale para qualquer localização atingida e soma "
                           "com peças por localização de outras armaduras. "
                           "Tabela rápida: RD 4 = 13 kg/$550 · RD 6 = 22 kg/$1.400.",
                    2, size=11, color=MUTED, columnspan=3).configure(wraplength=700)
        self.secao_rd_geral = geral
        lista = self._secao(self.page)
        self.lista_locais = lista
        lista.grid_columnconfigure(2, weight=1)
        self._label(lista, "Local coberto", 0)
        self._label(lista, "RD (ex.: 4/2*)", 0, 1)
        self._label(lista, "2ª RD para (códigos separados por vírgula)", 0, 2, size=11)
        self._label(lista, "Flexível", 0, 3)
        existentes = {p.local:p for p in self.obj.protecoes}
        self.linhas = {}
        # Órgãos vitais usam a proteção do tronco; não são uma peça externa separada.
        for row,local in enumerate((x for x in LOCAIS if x != "Órgãos vitais"), 1):
            p=existentes.get(local)
            ativo=tk.BooleanVar(value=p is not None)
            flex=tk.BooleanVar(value=p.flexivel if p else False)
            CaixaSelecao(lista, text=local, variable=ativo).grid(row=row,column=0,padx=10,pady=8,sticky="w")
            rd=EntradaLeve(lista,width=100)
            rd.grid(row=row,column=1,padx=8,pady=6)
            rd.insert(0,p.notacao.rstrip("*") if p else "0")
            tipos=EntradaLeve(lista,width=150)
            tipos.grid(row=row,column=2,padx=8,pady=6,sticky="ew")
            tipos.insert(0,", ".join(p.tipos_secundarios) if p else "cr")
            CaixaSelecao(lista,text="*",variable=flex).grid(row=row,column=3,padx=8,pady=6)
            self.linhas[local]=(ativo,rd,tipos,flex)
        self._alternar_rd_geral()
        nota = self._secao(self.page)
        self._label(nota, "Peso é o total da peça, independentemente do número de locais. Crânio recebe +2 RD óssea no cálculo.\nDigitar * na RD também ativa a proteção flexível.", 2, size=12, color=MUTED).configure(wraplength=740)

    def _alternar_rd_geral(self):
        geral = self.cobertura.get() in ("RD geral (corpo todo)", "Corpo todo")
        if geral:
            self.secao_rd_geral.pack(fill="x", padx=14, pady=7,
                                     before=self.lista_locais)
            self.lista_locais.pack_forget()
        else:
            self.secao_rd_geral.pack_forget()
            self.lista_locais.pack(fill="x", padx=14, pady=7)

    def salvar(self):
        try:
            if self.cobertura.get() in ("RD geral (corpo todo)", "Corpo todo"):
                # Sem peça: só o valor uniforme, corpo todo.
                a=Armadura(**self.comuns(), camada=self.camada.get(), protecoes=[],
                           cobertura="RD geral (corpo todo)",
                           rd_geral=self.rd_geral_campo.get(),
                           rd_geral_flexivel=self.rd_geral_flex.get())
                self.ao_salvar(a)
                self.fechar()
                return True
            protecoes=[]
            for local,(ativo,rd,tipos,flex) in self.linhas.items():
                if ativo.get():
                    protecoes.append(Protecao.ler(local,rd.get(),[s.strip() for s in tipos.get().split(",") if s.strip()],flex.get()))
            a=Armadura(**self.comuns(), camada=self.camada.get(), protecoes=protecoes, cobertura=self.cobertura.get())
            self.ao_salvar(a)
            self.fechar()
            return True
        except ValueError as exc:
            messagebox.showerror("Confira a armadura", str(exc), parent=self)
            return False


class PainelEquipamentos(Quadro, Componentes):
    def __init__(self, master, editor):
        super().__init__(master, fg_color="transparent")
        self.editor=editor
        f=self._secao(self, "Armas e armaduras")
        f.grid_columnconfigure((0,1),weight=1)
        from .widgets import botao as _b
        _b(f,"+ Arma",self.abrir_arma,primary=True,width=180).grid(row=1,column=0,sticky='w',padx=16,pady=6)
        _b(f,"+ Armadura",self.abrir_armadura,width=180).grid(row=1,column=1,sticky='w',padx=6,pady=6)
        _b(f,"Arma do catálogo…",lambda: editor.abrir_catalogo("armas"),width=200).grid(row=2,column=0,sticky='w',padx=16,pady=6)
        _b(f,"Armadura do catálogo…",lambda: editor.abrir_catalogo("armaduras"),width=220).grid(row=2,column=1,sticky='w',padx=6,pady=6)
        self._label(f,"Armas e armaduras desta aba já entram no peso e custo do inventário. Do catálogo: bibliotecas ativas, editável depois.",3,color=MUTED,size=12,columnspan=2)
        self.lista=Quadro(self,fg_color="transparent")
        self.lista.pack(fill='x')
        self.lista.grid_columnconfigure(0,weight=1)
        f=self._secao(self, "Escudo e ajustes de defesa")
        f.grid_columnconfigure((0,1,2),weight=1)
        self.bloqueio=self._menu(f,"Perícia de Escudo (equipado)",["Sem escudo"],1,0,lambda _:self.defesas())
        self.vars={}
        from .widgets import EditorNumero
        editores_defesa=[]
        for col,(campo,titulo) in enumerate((("bonus_defesa","Bônus de Defesa · BD"),("bloqueio_mod","Mod. de Bloqueio"),("esquiva_mod","Mod. de Esquiva"))):
            e=EditorNumero(f,titulo,lambda v,c=campo:self.defesas(c,v))
            e.grid(row=2,column=col,sticky="ew",padx=10,pady=10)
            e.definir(getattr(editor.personagem,campo),True)
            self.vars[campo]=e
            editor.editores[campo]=e
            editores_defesa.append(e)
        nota_defesa=self._label(f,"Bloqueio = perícia/2 + 3 + mod. Cadastre o peso do escudo em Inventário.\nBD e ajustes são explícitos; vantagens não são interpretadas pelo nome.",3,color=MUTED,size=12,columnspan=3)
        editor._registrar_grupo(editores_defesa,
            {"largo":3,"medio":3,"estreito":2,"toque":1},2,10,10,
            seguidores=[(nota_defesa,99,12,3)])
        self.renderizar()

    def defesas(self,campo=None,valor=None):
        p=self.editor.personagem
        if campo:
            setattr(p,campo,inteiro(valor,campo))
        else:
            p.pericia_bloqueio_id=self.mapa.get(self.bloqueio.get())
        self.editor._marcar()

    def gravar(self,colecao,obj):
        lista=getattr(self.editor.personagem,colecao)
        if any(x.id==obj.id for x in lista):
            setattr(self.editor.personagem,colecao,[obj if x.id==obj.id else x for x in lista])
        else:
            lista.append(obj)
        self.editor._marcar()
        self.renderizar()

    def abrir_arma(self,arma=None):
        return DialogoArma(self.editor,self.editor.personagem,lambda a:self.gravar("armas",a),arma)

    def abrir_armadura(self,armadura=None):
        return DialogoArmadura(self.editor,lambda a:self.gravar("armaduras",a),armadura)

    def remover(self,colecao,ident):
        self.editor.remover_com_desfazer(colecao,ident,self.renderizar)

    def atualizar_pericias(self):
        p=self.editor.personagem
        self.mapa={"Sem escudo":None,**{s.nome:s.id for s in p.pericias}}
        self.bloqueio.configure(values=list(self.mapa))
        self.bloqueio.set(next((n for n,i in self.mapa.items() if i==p.pericia_bloqueio_id),"Sem escudo"))

    def renderizar(self):
        self._limpar(self.lista)
        p=self.editor.personagem
        row=0
        card=self._card(self.lista,row); row+=1
        self._label(card,"Ataques básicos (sempre presentes)",0,size=17,color=OURO)
        detalhe="\n".join(f"{a.nome}: {a.expressao(a.perfis[0],p.ST)} cr · NH {a.perfis[0].nh(p)}" for a in ataques_basicos(p))
        detalhe+=f"\nRD geral {p.rd_geral} · RD média {rd_media(p):g}"
        self._label(card,detalhe,1,size=12,color=MUTED)
        for colecao in ("armas","armaduras"):
            for obj in getattr(p,colecao):
                card=self._card(self.lista,row)
                row+=1
                self._label(card,f"{obj.nome} · {obj.peso:g} kg · {'equipada' if obj.equipada else 'guardada' if not obj.carregada else 'carregada'}",0,size=17,color=OURO)
                if colecao=="armas":
                    detalhe="\n".join(f"{s.nome}: {obj.expressao(s,p.ST)} {s.tipo_dano} · NH {s.nh(p)}" for s in obj.perfis)
                    detalhe+=f"\nAlcance {obj.alcance or '—'} · {obj.maos} mão(s)"
                    if obj.categoria=="Arma de fogo": detalhe+=f" · Acc {obj.acc} · CdT {obj.cdt} · Rcl {obj.rcl}"
                    editar=lambda a=obj:self.abrir_arma(a)
                else:
                    if obj.rd_geral is not None:
                        detalhe=(f"RD geral {obj.rd_geral}"
                                 f"{'*' if obj.rd_geral_flexivel else ''} "
                                 f"(corpo todo, sem peça) · cobertura {obj.cobertura}")
                    else:
                        detalhe=" · ".join(f"{s.local}: {s.notacao}" for s in obj.protecoes)
                        if obj.cobertura != "Por localização":
                            detalhe+=f" · cobertura {obj.cobertura}"
                    editar=lambda a=obj:self.abrir_armadura(a)
                self._label(card,detalhe,1,color=MUTED,size=12)
                self._botao(card,"Editar",editar,0,1)
                self._botao(card,"Remover",lambda c=colecao,i=obj.id:self.remover(c,i),1,1)
        if not row:self._label(self.lista,"Cadastre armas e proteções para vê-las nos ataques da ficha.",0,color=MUTED)
        self.atualizar_pericias()
