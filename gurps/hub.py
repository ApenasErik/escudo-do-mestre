"""Cards compactos e mesa de testes fixa, independente da área de rolagem."""
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from .modelo import BASES_PERICIA, inteiro, rolar_3d6
from .sessoes import EQUIPES, ESTADOS
from .widgets import (ACENTO, BORDA, FUNDO, MUTED, OURO, PAINEL, TEXTO, VERMELHO,
                      BarraProgresso, Componentes, EditorNumero, Quadro, Rotulo,
                      botao, estilo_botao)
from .ux import Avatar, Dica, CORES_ESTADO, menu_acoes
from .equipamentos import camadas_protecao, rd_media


def resumo_rd(p):
    """RD do tronco já incluindo RD geral e cobertura; média ponderada ao lado."""
    tronco = sum(rd for _, rd, _ in camadas_protecao(p, 'Tronco', 'cr'))
    return f"{tronco} (média {rd_media(p):g})"


class CartaoPersonagem(Quadro, Componentes):
    def __init__(self, master, registro, controlador):
        super().__init__(master, fg_color=PAINEL, border_width=1, border_color=BORDA)
        self.registro, self.controlador = registro, controlador
        self.grid_columnconfigure((0,1),weight=1,uniform='cartao')
        head=Quadro(self,fg_color=PAINEL)
        head.grid(row=0,column=0,columnspan=2,sticky='ew',padx=12,pady=(12,0))
        head.grid_columnconfigure(1,weight=1)
        self.avatar=Avatar(head,registro.ficha.nome,36,registro.ficha.retrato_base64,registro.ficha.retrato_mime)
        self.avatar.grid(row=0,column=0,rowspan=2,padx=(0,9))
        self.nome=Rotulo(head,text='',font=('Segoe UI',14,'bold'),text_color=TEXTO,anchor='w',wraplength=205)
        self.nome.grid(row=0,column=1,sticky='ew')
        self.badge=Rotulo(head,text='',font=('Segoe UI',11),anchor='w')
        self.badge.grid(row=1,column=1,sticky='ew')
        self.menu=botao(head,'⋯',self.acoes,tertiary=True,width=28)
        self.menu.grid(row=0,column=2,rowspan=2,padx=(4,0))
        Dica(self.menu,'Ficha, equipe, status e saída da cena')
        self.atributos=self._label(self,'',1,size=12,columnspan=2)
        self.derivadas=self._label(self,'',2,size=11,color=MUTED,columnspan=2)
        self.editores,self.barras={},{}
        # Variáveis preservam a API de seleção sem ocupar uma linha de menus.
        self.estado,self.equipe=tk.StringVar(),tk.StringVar()
        for col,(campo,titulo,cor) in enumerate((('pv_atual','PV',VERMELHO),('pf_atual','PF','#92B5D6'))):
            e=EditorNumero(self,titulo,lambda v,c=campo:controlador.vital(registro.id,c,v),compacto=True)
            e.grid(row=3,column=col,sticky='ew',padx=12,pady=(0,4))
            self.editores[campo]=e
            barra=BarraProgresso(self,height=4,progress_color=cor,fg_color=BORDA)
            barra.grid(row=4,column=col,sticky='ew',padx=12,pady=(0,12))
            self.barras[campo]=barra
        self.iniciativa=Quadro(self,fg_color=PAINEL)
        self.iniciativa.grid(row=5,column=0,columnspan=2,sticky='ew',padx=8,pady=(0,7))
        self.iniciativa.grid_columnconfigure(0,weight=1)
        self.posicao=self._label(self.iniciativa,'',0,size=11,color=OURO)
        self.subir=botao(self.iniciativa,'↑',lambda:controlador.mover_turno(registro.id,-1),tertiary=True,width=30)
        self.descer=botao(self.iniciativa,'↓',lambda:controlador.mover_turno(registro.id,1),tertiary=True,width=30)
        self.subir.grid(row=0,column=1,padx=3)
        self.descer.grid(row=0,column=2,padx=3)
        Dica(self.subir,'Antecipar na ordem dos turnos');Dica(self.descer,'Adiar na ordem dos turnos')
        self.atualizar(False)

    def acoes(self):
        r,c=self.registro,self.controlador
        menu_acoes(self.menu,[('Editar ficha',lambda:c.editar_ficha(r.id)),('Consultar ficha',lambda:c.consultar(r.id)),None,
            ('Status',[(e,lambda v=e:c.estado(r.id,v)) for e in ESTADOS]),
            ('Equipe',[(e,lambda v=e:c.equipe(r.id,v)) for e in EQUIPES]),None,
            ('Salvar como ficha modelo',lambda:c.para_biblioteca(r.id)),('Exportar ficha…',lambda:c.exportar_ficha(r.id)),('Ficha imprimível (HTML)…',lambda:c.exportar_html(r.id)),('Retirar da cena',lambda:c.sair_cena(r.id))])

    def atualizar(self,ativo):
        p,r=self.registro.ficha,self.registro
        s=self.controlador.sessao
        assinatura=(ativo,p.nome,p.retrato_base64,r.equipe,r.estado,p.ST,p.DX,p.IQ,p.HT,
                    p.pv_atual,p.pf_atual,p.pv,p.pf,p.rd_geral,
                    bool(s and s.escudo.modo_combate),tuple(s.escudo.combate.ordem) if s and s.escudo.modo_combate else ())
        if assinatura==getattr(self,'_assinatura',None):
            return
        self._assinatura=assinatura
        self.configure(border_color=OURO if ativo else BORDA,border_width=2 if ativo else 1,
                       fg_color='#2B2B25' if ativo else PAINEL)
        self.avatar.atualizar(p.nome,p.retrato_base64)
        self.nome.configure(text=p.nome,text_color=OURO if ativo else TEXTO)
        self.badge.configure(text=f'{"AGORA · " if ativo else ""}{r.equipe} · {r.estado}',text_color=CORES_ESTADO[r.estado])
        self.atributos.configure(text=f'ST {p.ST}     DX {p.DX}     IQ {p.IQ}     HT {p.HT}')
        self.derivadas.configure(text=f'Vel. {p.velocidade_basica:g}   Esq. {p.esquiva_efetiva}   Desl. {p.deslocamento_efetivo}   RD {resumo_rd(p)}\nVont. {p.vontade}   Per. {p.percepcao}   GdP/GeB {" / ".join(p.dano)}')
        for campo,maximo,titulo in (('pv_atual',p.pv,'PV'),('pf_atual',p.pf,'PF')):
            atual=getattr(p,campo)
            self.editores[campo].rotulo.configure(text=f'{titulo} / {maximo}',text_color=VERMELHO if atual<maximo/3 else MUTED)
            self.editores[campo].definir(atual)
            self.barras[campo].set(max(0,min(1,atual/maximo)))
        self.estado.set(r.estado);self.equipe.set(r.equipe)
        if s and s.escudo.modo_combate and r.id in s.escudo.combate.ordem:
            self.iniciativa.grid()
            ordem=s.escudo.combate.ordem;pos=ordem.index(r.id)
            self.posicao.configure(text=f'{pos+1:02d} / {len(ordem):02d}  ·  {"sua vez" if ativo else "ordem do turno"}')
            self.subir.configure(state='normal' if pos else 'disabled')
            self.descer.configure(state='normal' if pos<len(ordem)-1 else 'disabled')
        else:self.iniciativa.grid_remove()


class RoladorSessao(Quadro, Componentes):
    """Rolador 3d6 recolhido: aba '🎲 Testes' que expande sob demanda.

    Recolhido ocupa só a altura da aba (com o último resultado ao lado);
    expandido, o painel empurra o conteúdo (linha própria da grade, nunca
    sobrepõe). Personagem, alvo, modificador e histórico sobrevivem a
    recolher/expandir. Ctrl+Enter expande e rola.
    """
    def __init__(self,master,controlador):
        super().__init__(master,fg_color=PAINEL,border_width=1,border_color=BORDA)
        self.controlador,self.escudo,self.sessao_id=controlador,None,None
        self.fichas_jogador,self.historico_jogador={},[]  # edição Jogador
        self.mapa_pessoas,self.mapa_alvos={},{}
        self._animacao=None
        self.expandido=False
        self.grid_columnconfigure(0,weight=1)
        cabecalho=Quadro(self,fg_color=PAINEL)
        cabecalho.grid(row=0,column=0,sticky='ew')
        cabecalho.grid_columnconfigure(1,weight=1)
        self.botao_alternar=botao(cabecalho,'🎲 Testes  ▸',self.alternar,tertiary=True,width=130)
        self.botao_alternar.configure(height=36,font=('Segoe UI',12,'bold'),anchor='w')
        self.botao_alternar.grid(row=0,column=0,sticky='w',padx=6,pady=2)
        Dica(self.botao_alternar,'Abrir/fechar o rolador de testes 3d6 (Ctrl+Enter rola)')
        self.resumo_recolhido=Rotulo(cabecalho,text='',font=('Segoe UI',11),
                                     text_color=MUTED,anchor='w')
        self.resumo_recolhido.grid(row=0,column=1,sticky='ew',padx=4)
        painel=self.painel=Quadro(self,fg_color=PAINEL)
        painel.grid(row=1,column=0,sticky='ew')
        painel.grid_remove()
        painel.grid_columnconfigure((0,1),weight=1,uniform='rolador')
        self.pessoa=self._menu(painel,'PERSONAGEM',["—"],0,0,lambda _:self.alvos(),165)
        self.alvo=self._menu(painel,'ATRIBUTO / PERÍCIA',["—"],0,1,lambda _:self.prever(),165)
        self.mod=self._entrada(painel,'MOD.',0,2,'0',55)
        self.mod_var=tk.StringVar(value='0');self.mod.configure(textvariable=self.mod_var)
        self.mod_var.trace_add('write',lambda *_:self.prever())
        self.botao_rolar=self._botao(painel,'Rolar 3d6',self.rolar,0,3,primary=True)
        Dica(self.botao_rolar,'Ctrl+Enter · teste de 3 dados de seis faces')
        linha=self.linha_resultado=Quadro(painel,fg_color=PAINEL)
        linha.grid(row=1,column=0,columnspan=4,sticky='ew',padx=8,pady=(0,6))
        linha.grid_columnconfigure(0,weight=2)
        linha.grid_columnconfigure(1,weight=1)
        linha.grid_columnconfigure(2,weight=2)
        self.previa=self._label(linha,'',0,size=11,color=MUTED)
        self.dados=self._label(linha,'— + — + —',0,1,size=16,color=OURO)
        self.resultado=self._label(linha,'Pronto para testar',0,2,size=13)
        self.margem=self._label(linha,'',0,3,size=11,color=MUTED)
        self.margem.configure(wraplength=220)
        self.historico=Rotulo(linha,text='')  # texto guardado; exibição pelo botão
        self.ver_historico=botao(linha,'Histórico…',self.abrir_historico,tertiary=True,width=100)
        self.ver_historico.configure(height=28)
        self.ver_historico.grid(row=0,column=4,sticky='e',padx=6)

    def alternar(self):
        self.definir_expandido(not self.expandido)

    def definir_expandido(self,expandido):
        self.expandido=bool(expandido)
        if self.expandido:
            self.painel.grid(row=1,column=0,sticky='ew')
        else:
            self.painel.grid_remove()
        self.botao_alternar.configure(
            text='🎲 Testes  ▾' if self.expandido else '🎲 Testes  ▸')
        self._resumir()

    def _resumir(self):
        if self.expandido or not hasattr(self,'resumo_recolhido'):
            if hasattr(self,'resumo_recolhido'):
                self.resumo_recolhido.configure(text='')
            return
        dados=self.dados.cget('text') if hasattr(self,'dados') else ''
        resultado=self.resultado.cget('text') if hasattr(self,'resultado') else ''
        texto=f'{dados} · {resultado}' if '=' in dados else resultado
        self.resumo_recolhido.configure(text=texto if texto!='Pronto para testar' else '')

    def adaptar(self,modo):
        """Largo/médio: uma linha. Estreito/toque: menus empilhados, alvo grande."""
        estreito=modo in ('estreito','toque')
        caixas=[self.pessoa.master,self.alvo.master,self.mod.master]
        if estreito:
            self.painel.grid_columnconfigure((0,1),weight=1,uniform='rolador')
            caixas[0].grid(row=0,column=0,columnspan=2,sticky='ew',padx=8,pady=4)
            caixas[1].grid(row=1,column=0,columnspan=2,sticky='ew',padx=8,pady=4)
            caixas[2].grid(row=2,column=0,sticky='ew',padx=8,pady=4)
            self.botao_rolar.grid(row=2,column=1,sticky='ew',padx=8,pady=4)
            self.linha_resultado.grid(row=3,column=0,columnspan=2,sticky='ew',padx=8,pady=(0,6))
            self.botao_rolar.configure(height=48 if modo=='toque' else 40)
        else:
            caixas[0].grid(row=0,column=0,columnspan=1,sticky='new',padx=8,pady=4)
            caixas[1].grid(row=0,column=1,columnspan=1,sticky='new',padx=8,pady=4)
            caixas[2].grid(row=0,column=2,columnspan=1,sticky='new',padx=8,pady=4)
            self.botao_rolar.grid(row=0,column=3,sticky='ew',padx=6,pady=5)
            self.linha_resultado.grid(row=1,column=0,columnspan=4,sticky='ew',padx=8,pady=(0,6))
            self.botao_rolar.configure(height=34)
        self.margem.configure(wraplength=150 if estreito else 220)
        if estreito:
            self.previa.grid(row=0,column=0,columnspan=2,sticky='ew',padx=12,pady=3)
            self.dados.grid(row=0,column=2,columnspan=2,sticky='ew',padx=12,pady=3)
            self.resultado.grid(row=1,column=0,columnspan=2,sticky='ew',padx=12,pady=3)
            self.margem.grid(row=1,column=2,columnspan=1,sticky='ew',padx=12,pady=3)
            self.ver_historico.grid(row=1,column=3,sticky='e',padx=6,pady=3)
        else:
            self.previa.grid(row=0,column=0,columnspan=1,sticky='ew',padx=12,pady=3)
            self.dados.grid(row=0,column=1,columnspan=1,sticky='ew',padx=12,pady=3)
            self.resultado.grid(row=0,column=2,columnspan=1,sticky='ew',padx=12,pady=3)
            self.margem.grid(row=0,column=3,columnspan=1,sticky='ew',padx=12,pady=3)
            self.ver_historico.grid(row=0,column=4,sticky='e',padx=6,pady=3)

    def atualizar(self,sessao):
        mudou=self.sessao_id!=(sessao.id if sessao else None)
        self.sessao_id=sessao.id if sessao else None
        self.escudo=sessao.escudo if sessao else None
        anterior=self.mapa_pessoas.get(self.pessoa.get())
        novo=({f'{n+1}. {self.escudo.obter(i).ficha.nome}':i for n,i in enumerate(self.escudo.em_cena)} if self.escudo else {})
        if novo!=self.mapa_pessoas or mudou:
            self.mapa_pessoas=novo
            valores=list(self.mapa_pessoas) or ['—']
            self.pessoa.configure(values=valores)
            self.pessoa.set(next((k for k,v in self.mapa_pessoas.items() if v==anterior),valores[0]))
            self.alvos()
        if mudou:
            self.cancelar_animacao()
            self.mod_var.set('0');self.dados.configure(text='— + — + —')
            self.resultado.configure(text='Pronto para testar' if self.mapa_pessoas else 'Cena vazia',text_color=TEXTO)
            self.margem.configure(text='')
        if self.mapa_pessoas and self.resultado.cget('text')=='Cena vazia':self.resultado.configure(text='Pronto para testar')
        registros=self.escudo.historico if self.escudo else []
        self.historico.configure(text='  •  '.join(r[:72]+('…' if len(r)>72 else '') for r in registros[:2])[:149] or 'Os últimos testes aparecerão aqui.')
        self.botao_rolar.configure(state='normal' if self.mapa_pessoas else 'disabled')
        self.prioridade();self._resumir()

    def atualizar_jogador(self,fichas,historico):
        """Edição Jogador: testes das fichas próprias, sem cena/sessão."""
        self.escudo,self.sessao_id=None,None
        self.fichas_jogador={f.id:f for f in fichas}
        self.historico_jogador=historico
        anterior=self.mapa_pessoas.get(self.pessoa.get())
        novo={f'{n+1}. {f.nome}':f.id for n,f in enumerate(fichas)}
        if novo!=self.mapa_pessoas:
            self.mapa_pessoas=novo
            valores=list(novo) or ['—']
            self.pessoa.configure(values=valores)
            self.pessoa.set(next((k for k,v in novo.items() if v==anterior),valores[0]))
            self.alvos()
        if self.mapa_pessoas and self.resultado.cget('text') in ('Cena vazia','Sem fichas'):
            self.resultado.configure(text='Pronto para testar')
        if not self.mapa_pessoas:
            self.resultado.configure(text='Sem fichas')
        registros=historico or []
        self.historico.configure(text='  •  '.join(r[:72]+('…' if len(r)>72 else '') for r in registros[:2])[:149] or 'Os últimos testes aparecerão aqui.')
        self.botao_rolar.configure(state='normal' if self.mapa_pessoas else 'disabled')
        self.prioridade();self._resumir()

    def prioridade(self):
        editor=getattr(self.controlador,'editor',None)
        editando=bool(editor and editor.winfo_exists())
        self.botao_rolar.configure(state='normal' if self.mapa_pessoas and not editando else 'disabled')
        primario=bool(not editando and self.mapa_pessoas and self.controlador.pagina in ('Escudo da Sessão','Testes','Minhas fichas')
                      and not (getattr(self.controlador,'ataque',None) and self.controlador.ataque.aberto and self.escudo and self.escudo.modo_combate))
        estilo_botao(self.botao_rolar,primary=primario)

    def personagem(self):
        ident=self.mapa_pessoas.get(self.pessoa.get())
        if not ident:
            return None
        if self.escudo:
            return self.escudo.obter(ident).ficha
        return self.fichas_jogador.get(ident)

    def alvos(self):
        p,anterior=self.personagem(),self.alvo.get()
        self.mapa_alvos={f'Atributo · {a}':('atributo',a) for a in BASES_PERICIA} if p else {}
        if p:self.mapa_alvos.update({f'Perícia · {s.nome}':('pericia',s.id) for s in p.pericias})
        valores=list(self.mapa_alvos) or ['—'];self.alvo.configure(values=valores)
        self.alvo.set(anterior if anterior in valores else valores[0]);self.prever()

    def parametros(self):
        p=self.personagem()
        if p is None:raise ValueError('Crie ou importe uma ficha e selecione-a.' if getattr(self.controlador,'jogador',False) else 'Adicione um personagem à cena e selecione-o.')
        tipo,chave=self.mapa_alvos[self.alvo.get()]
        nh=p.atributo(chave) if tipo=='atributo' else next(s for s in p.pericias if s.id==chave).nh(p)
        return p,nh,inteiro(self.mod_var.get(),'Modificador')

    def prever(self):
        if not hasattr(self,'previa'):return
        try:
            _,nh,mod=self.parametros()
            self.previa.configure(text=f'nível final {nh+mod} ({nh} {mod:+})')
            self.mod.configure(border_color=BORDA)
        except (ValueError,KeyError):
            self.previa.configure(text='Selecione o alvo do teste e um modificador inteiro.')
            if self.personagem():self.mod.configure(border_color=VERMELHO)

    def cancelar_animacao(self):
        if self._animacao:
            self.after_cancel(self._animacao);self._animacao=None

    def animar(self,dados,passo=0):
        # Sequência apenas visual; não há novas rolagens ou novos registros.
        if passo<6:
            self.dados.configure(text='  '.join('⚀⚁⚂⚃⚄⚅'[(passo+i*2)%6] for i in range(3)))
            self._animacao=self.after(55,lambda:self.animar(dados,passo+1))
        else:
            self._animacao=None
            self.dados.configure(text=' + '.join(map(str,dados))+f' = {sum(dados)}')

    def rolar(self):
        if self._animacao:return
        editor=getattr(self.controlador,'editor',None)
        if editor and editor.winfo_exists():return
        if not self.controlador.validar_cena():return
        try:
            p,nh,mod=self.parametros();r=rolar_3d6(nh,mod)
        except (ValueError,KeyError) as exc:
            messagebox.showerror('Não foi possível rolar',str(exc),parent=self);return
        sucesso=r.classificacao in ('Sucesso','Sucesso Decisivo')
        self.resultado.configure(text=r.classificacao,text_color=OURO if sucesso else VERMELHO)
        automatico=(sucesso and r.margem<0) or (not sucesso and r.margem>=0)
        self.margem.configure(text=f'Nível {r.nh_efetivo} · '+(f'Resultado automático (Δ {r.margem:+})' if automatico else f'Margem de {"sucesso" if sucesso else "fracasso"}: {abs(r.margem)}'))
        registro=f'{datetime.now():%d/%m %H:%M:%S} · {p.nome} · {self.alvo.get()} · {list(r.dados)} = {r.total} / NH {r.nh_efetivo} · {r.classificacao} · Δ {r.margem:+}'
        if getattr(self.controlador,'jogador',False):
            self.controlador.registrar_teste_jogador(registro)
            self.controlador.marcar()
            self.atualizar_jogador(self.controlador.fichas,self.controlador.historico_testes)
        else:
            self.escudo.registrar_rolagem(registro)
            self.controlador.marcar();self.atualizar(self.controlador.sessao)
        self.animar(r.dados);self._resumir()

    def abrir_historico(self):
        from .dialogos import DialogoDescricao
        if getattr(self.controlador,'jogador',False):
            return DialogoDescricao(self,'Histórico de testes','\n\n'.join(self.historico_jogador) if self.historico_jogador else 'Nenhum teste ainda.')
        return DialogoDescricao(self,'Histórico de testes','\n\n'.join(self.escudo.historico) if self.escudo else 'Nenhum teste nesta sessão.')

    def destroy(self):
        self.cancelar_animacao();super().destroy()
