"""Assistente de ataque dentro do hub; widgets não contêm fórmulas de dano."""
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from .equipamentos import ataques_todos, LOCAIS, NOMES_DANO, camadas_protecao
from .modelo import inteiro
from .resolucao import ResolucaoAtaque, defesas_disponiveis
from .widgets import (CaixaSelecao, Componentes, FUNDO, PAINEL, MUTED, ACENTO, OURO,
                      BORDA, Quadro, estilo_botao, quebra_dinamica)


class PainelAtaque(Quadro, Componentes):
    def __init__(self, master, controlador):
        super().__init__(master, fg_color=PAINEL, border_width=1, border_color=BORDA)
        self.controlador, self.sessao_id, self.acao = controlador, None, None
        self.pessoas, self.perfis, self.defesas = {}, {}, {}
        self._assinatura_previa = None
        self.aberto = False
        self.grid_columnconfigure(0, weight=1)
        head=Quadro(self,fg_color=PAINEL)
        head.grid(row=0,column=0,sticky="ew")
        head.grid_columnconfigure(0,weight=1)
        self._label(head,"Resolução rápida de ataque",0,size=19,color=OURO)
        self.expandir=self._botao(head,"Abrir painel ▾",self.alternar,0,1)
        self.body=Quadro(self,fg_color=PAINEL)
        self.body.grid_columnconfigure(0,weight=1)
        f=self._card(self.body,0)
        f.grid_columnconfigure((0,1),weight=1,uniform="selecao")
        self.atacante=self._menu(f,"Atacante",["—"],0,0,lambda _:self.selecionar_atacante(),190)
        self.defensor=self._menu(f,"Defensor",["—"],0,1,lambda _:self.prever(),190)
        self.perfil=self._menu(f,"Arma / perfil",["—"],1,0,lambda _:self.prever(),190)
        self.local=self._menu(f,"Local visado",LOCAIS,1,1,lambda _:self.prever(),190)
        self.local.set("Tronco")
        self.detalhe=quebra_dinamica(self._label(f,"",2,size=12,color=MUTED,columnspan=2))
        self.detalhe
        self._label(f,"Uma ação resolve um golpe/projétil. Local visado aplica penalidade antes do teste.",3,size=11,color=MUTED,columnspan=2)
        self.etapa_label=self._label(self.body,"1 · Ataque → 2 · Defesa → 3 · Dano",1,color=OURO,size=16)
        self.resultado=quebra_dinamica(self._label(self.body,"",2,size=13))
        self.resultado
        self.box_ataque=self._card(self.body,3)
        f=self.box_ataque
        f.grid_columnconfigure((0,1),weight=1)
        self.mod_ataque=self._entrada(f,"Mod. situacional (inclua alcance / Mirar)",0,0,"0",120)
        self.dados_ataque=self._entrada(f,"Dados físicos: 3 4 5 (vazio = rolar)",0,1,"",160)
        self.atacar_btn=self._botao(f,"1 · Rolar / registrar ataque",self.testar_ataque,1,0,primary=True,columnspan=2)
        self.box_defesa=self._card(self.body,4)
        f=self.box_defesa
        f.grid_columnconfigure((0,1),weight=1)
        self.defesa_menu=self._menu(f,"Defesa ativa",["Esquiva"],0,0,largura=180)
        self.mod_defesa=self._entrada(f,"Mod. situacional da defesa",0,1,"0")
        self.dados_defesa=self._entrada(f,"Dados físicos (vazio = rolar)",1,0,"",180)
        self.defender_btn=self._botao(f,"2 · Testar defesa",self.testar_defesa,1,1,primary=True)
        self._botao(f,"Alvo sem defesa / abriu mão",self.sem_defesa,2,0,columnspan=2)
        self.box_dano=self._card(self.body,5)
        f=self.box_dano
        f.grid_columnconfigure((0,1),weight=1)
        self.critico=tk.BooleanVar(value=False)
        self.critico_check=CaixaSelecao(f,text="Resolvi os efeitos da tabela de críticos",variable=self.critico)
        self.critico_check.grid(row=0,column=0,columnspan=2,sticky="w",padx=12,pady=10)
        self.bruto=self._entrada(f,"Dano bruto registrado",1,0,"",160)
        self.protecao=quebra_dinamica(self._label(f,"",1,1,size=12,color=MUTED))
        self.protecao
        self.rolar_dano_btn=self._botao(f,"3 · Rolar dano da arma",lambda:self.calcular(True),2,0,primary=True)
        self.calcular_dano_btn=self._botao(f,"3 · Calcular dano informado",self.calcular,2,1)
        self.rd_manual=self._entrada(f,"RD total excepcional (vazio = automática)",3,0,"",140)
        self.mult_manual=self._entrada(f,"Multiplicador excepcional (vazio = regra)",3,1,"",140)
        self.flex_manual=tk.BooleanVar(value=False)
        CaixaSelecao(f,text="RD excepcional flexível",variable=self.flex_manual).grid(row=4,column=0,columnspan=2,sticky="w",padx=12,pady=8)
        self.previa=quebra_dinamica(self._label(f,"",5,size=14,color=OURO,columnspan=2))
        self.previa
        self.aplicar_btn=self._botao(f,"Descontar dos PV do alvo",self.aplicar,6,0,primary=True,columnspan=2)
        self.novo=self._botao(self.body,"Nova ação / limpar rascunho",self.nova_acao,6)
        self.mostrar_etapa()

    def alternar(self):
        self.aberto=not self.aberto
        if self.aberto:self.body.grid(row=1,column=0,sticky="ew",padx=4,pady=4)
        else:self.body.grid_remove()
        self.expandir.configure(text="Recolher painel ▴" if self.aberto else "Abrir painel ▾")
        self.controlador.rolador.prioridade()

    @staticmethod
    def dados(entry):
        valor=entry.get().strip()
        if not valor:return None
        dados=[inteiro(x,"Dado",1) for x in valor.replace(","," ").replace("+"," ").split()]
        if len(dados)!=3 or any(d>6 for d in dados):
            raise ValueError("Registre os três dados de 1 a 6, separados por espaço (ex.: 3 4 5).")
        return dados

    @staticmethod
    def preencher(entry,valor=""):
        entry.delete(0,"end")
        entry.insert(0,str(valor))

    def atualizar(self,sessao):
        ident=sessao.id if sessao else None
        mudou=ident!=self.sessao_id
        self.sessao_id=ident
        if mudou:
            self.acao=None
            self.resultado.configure(text="")
            self.previa.configure(text="")
            self._assinatura_previa=None
            for entry in (self.dados_ataque,self.dados_defesa,self.bruto,self.rd_manual,self.mult_manual):
                self.preencher(entry)
            for entry in (self.mod_ataque,self.mod_defesa):
                entry.configure(state="normal")
                self.preencher(entry,"0")
            self.critico.set(False)
            self.flex_manual.set(False)
        if self.acao is None:
            e=sessao.escudo if sessao else None
            assinatura=(ident,tuple(e.em_cena) if e else (),
                        tuple(e.obter(i).ficha.nome for i in e.em_cena) if e else ())
            if assinatura==getattr(self,'_assinatura_pessoas',None) and not mudou:
                self.mostrar_etapa();return
            self._assinatura_pessoas=assinatura
            antigos=(self.pessoas.get(self.atacante.get()),self.pessoas.get(self.defensor.get()))
            ordem=e.combate.ordem if e and e.modo_combate else (e.em_cena if e else [])
            self.pessoas={f"{n+1}. {e.obter(i).ficha.nome}":i for n,i in enumerate(ordem)}
            valores=list(self.pessoas) or ["—"]
            for menu,anterior in zip((self.atacante,self.defensor),antigos):
                menu.configure(values=valores)
                menu.set(next((k for k,v in self.pessoas.items() if v==anterior),valores[0]))
            if mudou or self.atacante.get()==self.defensor.get():
                if len(valores)>1:self.defensor.set(valores[1])
            self.selecionar_atacante()
        self.mostrar_etapa()

    def selecionar_atacante(self):
        anterior=self.perfis.get(self.perfil.get())
        self.perfis={}
        s=self.controlador.sessao
        ident=self.pessoas.get(self.atacante.get())
        if s and ident:
            p=s.escudo.obter(ident).ficha
            self.perfis={f"{n+1}. {a.nome} / {perfil.nome}":(a.id,perfil.id)
                         for n,(a,perfil) in enumerate((a,p) for a in ataques_todos(p) for p in a.perfis)}
        valores=list(self.perfis) or ["Sem ataques"]
        self.perfil.configure(values=valores)
        self.perfil.set(next((k for k,v in self.perfis.items() if v==anterior),valores[0]))
        self.prever()

    def prever(self):
        s=self.controlador.sessao
        par=self.perfis.get(self.perfil.get())
        if not s or not par:
            self.detalhe.configure(text="Edite a ficha → Armas & Armaduras para cadastrar um ataque.")
            return
        p=s.escudo.obter(self.pessoas[self.atacante.get()]).ficha
        a=next(a for a in ataques_todos(p) if a.id==par[0])
        perfil=next(x for x in a.perfis if x.id==par[1])
        info=f"NH {perfil.nh(p)} · Local {LOCAIS[self.local.get()]:+} · Dano {a.expressao(perfil,p.ST)} · {NOMES_DANO[perfil.tipo_dano]}"
        if a.categoria=="Arma de fogo":info+=f"\nAcc {a.acc} (somente após Mirar) · CdT {a.cdt} · Rcl {a.rcl}; rajadas são resolvidas projétil a projétil."
        self.detalhe.configure(text=info)

    def executar(self,acao):
        if not self.controlador.validar_cena():return False
        try:
            acao()
            self.mostrar_etapa()
            return True
        except (ValueError,KeyError,StopIteration) as exc:
            messagebox.showerror("Confira a ação",str(exc),parent=self)
            return False

    @staticmethod
    def texto_teste(r):
        return f"{' + '.join(map(str,r.dados))} = {r.total} / NH {r.nh_efetivo} · {r.classificacao} · margem NH−dados {r.margem:+}"

    def testar_ataque(self):
        def agir():
            if self.acao is not None:
                raise ValueError("Inicie uma nova ação antes de atacar novamente.")
            if self.perfil.get() not in self.perfis:
                raise ValueError("Cadastre e equipe uma arma na ficha do atacante.")
            arma,perfil=self.perfis[self.perfil.get()]
            candidato=ResolucaoAtaque(self.controlador.sessao,self.pessoas[self.atacante.get()],
                self.pessoas[self.defensor.get()],arma,perfil,self.local.get(),inteiro(self.mod_ataque.get(),"Modificador"))
            r=candidato.testar_ataque(self.dados(self.dados_ataque))
            self.acao=candidato
            self.resultado.configure(text="Ataque: "+self.texto_teste(r)+("\n"+"\n".join(candidato.observacoes) if candidato.observacoes else ""))
            self.defesas=defesas_disponiveis(candidato.defensor,candidato.estado_defensor,candidato.arma.categoria)
            valores=[f"{k} · {v}" for k,v in self.defesas.items()] or ["Sem defesa disponível"]
            self.mapa_defesas=dict(zip(valores,self.defesas))
            self.defesa_menu.configure(values=valores)
            self.defesa_menu.set(valores[0])
            self.defender_btn.configure(state="normal" if self.defesas else "disabled")
            if candidato.etapa=="encerrado":self.registrar_encerrada()
        return self.executar(agir)

    def testar_defesa(self):
        def agir():
            r=self.acao.testar_defesa(self.mapa_defesas[self.defesa_menu.get()],self.mod_defesa.get(),self.dados(self.dados_defesa))
            self.resultado.configure(text=self.resultado.cget("text")+"\nDefesa: "+self.texto_teste(r)+("\n"+self.acao.observacoes[-1] if "Crítica" in r.classificacao or "Decisivo" in r.classificacao else ""))
            if self.acao.etapa=="encerrado":self.registrar_encerrada()
        return self.executar(agir)

    def sem_defesa(self):
        def agir():
            self.acao.sem_defesa()
            self.resultado.configure(text=self.resultado.cget("text")+"\nDefensor sem defesa ativa, por decisão do mestre.")
        return self.executar(agir)

    def assinatura_previa(self):
        return (self.bruto.get(),self.rd_manual.get(),self.mult_manual.get(),self.flex_manual.get(),self.critico.get())

    def calcular(self,rolar=False):
        def agir():
            kwargs=dict(critico_confirmado=self.critico.get(),
                        rd_manual=self.rd_manual.get() if self.rd_manual.get().strip() else None,
                        multiplicador_manual=self.mult_manual.get() if self.mult_manual.get().strip() else None,
                        flexivel_manual=self.flex_manual.get())
            d=self.acao.calcular(None if rolar else inteiro(self.bruto.get(),"Dano bruto",0),**kwargs)
            self.preencher(self.bruto,d.bruto)
            self._assinatura_previa=self.assinatura_previa()
            dados=f"Dados de dano: {list(self.acao.dados_dano)}\n" if self.acao.dados_dano else ""
            limite=f" · limite do membro {d.limite}" if d.limite else ""
            self.previa.configure(text=f"{dados}{d.local} · {d.bruto} − RD {d.rd} = {d.penetrante} penetrantes\nMultiplicador ×{d.multiplicador:g} · trauma {d.trauma}{limite}\nFerimento final: {d.ferimento} PV · alvo {self.acao.defensor.pv_atual} → {self.acao.defensor.pv_atual-d.ferimento} PV\n"+"\n".join(d.detalhes))
        return self.executar(agir)

    def aplicar(self):
        def agir():
            if self.assinatura_previa()!=self._assinatura_previa:
                raise ValueError("Os campos mudaram. Calcule a prévia novamente antes de aplicar.")
            self.acao.aplicar(self.controlador.sessao)
            card = self.controlador.cartoes.get(self.acao.defensor_id)
            if card:
                card.editores["pv_atual"].definir(card.registro.ficha.pv_atual, True)
            self.controlador.marcar()
            self.controlador._atualizar_hub()
            self.previa.configure(text=self.previa.cget("text")+"\n✓ Aplicado uma vez aos PV do alvo.")
        return self.executar(agir)

    def registrar_encerrada(self):
        self.controlador.sessao.escudo.registrar_rolagem(self.acao.resumo()+" · encerrado sem dano")
        self.controlador.marcar()
        self.controlador.rolador.atualizar(self.controlador.sessao)

    def nova_acao(self):
        self.acao=None
        self._assinatura_previa=None
        self.resultado.configure(text="")
        self.previa.configure(text="")
        self.mod_ataque.configure(state="normal")
        for entry in (self.dados_ataque,self.dados_defesa,self.bruto,self.rd_manual,self.mult_manual):self.preencher(entry)
        self.critico.set(False)
        self.flex_manual.set(False)
        self.atualizar(self.controlador.sessao)

    def mostrar_etapa(self):
        etapa=self.acao.etapa if self.acao else "ataque"
        for box,visivel in ((self.box_ataque,etapa=="ataque"),(self.box_defesa,etapa=="defesa"),
                            (self.box_dano,etapa in ("dano","previa","aplicado"))):
            box.grid() if visivel else box.grid_remove()
        for menu in (self.atacante,self.defensor,self.perfil,self.local):
            menu.configure(state="normal" if self.acao is None else "disabled")
        self.mod_ataque.configure(state="normal" if self.acao is None else "disabled")
        self.etapa_label.configure(text={"ataque":"1 · Teste de ataque","defesa":"2 · Defesa ativa",
            "dano":"3 · Dano e resistência","previa":"4 · Confira e aplique aos PV",
            "encerrado":"Ação encerrada · sem dano","aplicado":"Ação concluída · PV atualizados"}[etapa])
        self.aplicar_btn.configure(state="normal" if etapa=="previa" else "disabled")
        for botao in (self.rolar_dano_btn,self.calcular_dano_btn):
            botao.configure(state="normal" if etapa in ("dano","previa") else "disabled")
        for b,ativo in ((self.atacar_btn,etapa=='ataque'),(self.defender_btn,etapa=='defesa'),(self.rolar_dano_btn,etapa=='dano'),(self.aplicar_btn,etapa=='previa')):
            estilo_botao(b,primary=ativo)
        if self.acao:
            a=self.acao
            critico=a.ataque and a.ataque.classificacao=="Sucesso Decisivo"
            self.critico_check.grid() if critico else self.critico_check.grid_remove()
            camadas=camadas_protecao(a.defensor,a.local,a.perfil.tipo_dano)
            self.protecao.configure(text=f"{a.local} · RD automática {sum(rd for _,rd,_ in camadas)}\n"+"; ".join(f"{n}: {rd}{'*' if f else ''}" for n,rd,f in camadas))
