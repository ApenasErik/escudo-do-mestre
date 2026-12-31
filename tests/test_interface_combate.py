"""Integração real: formulários, cliques, estágios de combate e scroll estável."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e uma sessão gráfica.')
class InterfaceCombateTest(unittest.TestCase):
    def test_equipamentos_ordem_ataque_persistencia_e_rolagem(self):
        from gurps.app import EscudoMestreApp
        from gurps.modelo import PersonagemGURPS
        from gurps.equipamentos import Arma, PerfilAtaque, Armadura, Protecao
        from gurps.armazenamento import RepositorioSessoes
        with tempfile.TemporaryDirectory() as tmp:
            app=EscudoMestreApp(Path(tmp)/'dados')
            self.addCleanup(app.destroy)
            erros,callbacks=[],[]
            app.report_callback_exception=lambda *a:callbacks.append(a)
            def settle():
                app.after(140,app.quit)
                app.mainloop()
                app.update()
            def preencher(e,v):
                e.delete(0,'end');e.insert(0,str(v))
            def escolher(menu,mapa,ident):
                menu.set(next(k for k,v in mapa.items() if v==ident))
            def captura(nome,janela=None):
                if os.environ.get('ESCUDO_SCREENSHOTS'):
                    from PIL import ImageGrab
                    j=janela or app
                    settle()
                    ImageGrab.grab(xdisplay=os.environ['DISPLAY'],bbox=(j.winfo_rootx(),j.winfo_rooty(),j.winfo_rootx()+j.winfo_width(),j.winfo_rooty()+j.winfo_height())).save(str(Path(os.environ['ESCUDO_SCREENSHOTS'])/(nome+'.png')))
            def limites(widget):
                for c in widget.winfo_children():
                    if c.winfo_manager()=='grid' and c.winfo_ismapped():
                        self.assertGreaterEqual(c.winfo_x(),-1,str(c))
                        self.assertLessEqual(c.winfo_x()+c.winfo_width(),widget.winfo_width()+3,str(c))
            with patch('tkinter.messagebox.showerror',side_effect=lambda *a,**kw:erros.append(a)), \
                 patch('tkinter.messagebox.askyesno',return_value=True):
                settle()
                app.criar_sessao('Batalha da ponte','Regras de combate')
                etapa=app.nova_ficha();settle();etapa.confirmar();settle();editor=app.editor
                editor.nome_var.set('Valéria')
                editor.personagem.adicionar_pericia('Espada','DX','Média',16)
                editor.personagem.adicionar_pericia('Escudo','DX','Fácil',14)
                editor._marcar()
                editor.tabs.set('Armas & Armaduras')
                dialogo=editor.equipamentos.abrir_arma()
                settle()
                preencher(dialogo.nome,'Espada de Valéria')
                preencher(dialogo.peso,'1,5')
                dialogo.pericia.set('Espada')
                dialogo.pericia_mudou()
                preencher(dialogo.perfil_nome,'Balanço')
                preencher(dialogo.dano,'GeB+1')
                dialogo.tipo.set('Corte · cut')
                self.assertTrue(dialogo.guardar_perfil())
                dialogo.carregar_perfil(None)
                preencher(dialogo.perfil_nome,'Ponta')
                preencher(dialogo.dano,'GdP')
                dialogo.tipo.set('Empalamento · imp')
                dialogo.pericia.set('Espada')
                self.assertTrue(dialogo.salvar(),erros)
                settle()
                self.assertEqual(len(editor.personagem.armas[0].perfis),2)
                self.assertEqual(editor.personagem.peso_total,1.5)
                self.assertEqual(len(app.sessao.escudo.personagens),0)
                arm=editor.equipamentos.abrir_armadura()
                settle()
                preencher(arm.nome,'Cota de malha')
                preencher(arm.peso,8.5)
                ativo,rd,tipos,flex=arm.linhas['Tronco']
                preencher(rd,'4/2*');preencher(tipos,'cr')
                for local in ('Braço direito','Braço esquerdo'):
                    row=arm.linhas[local]
                    row[0].set(True);preencher(row[1],'4/2*')
                captura('v3_armadura',arm)
                self.assertTrue(arm.salvar(),erros)
                settle()
                self.assertEqual(editor.personagem.peso_total,10)
                editor.equipamentos.bloqueio.set('Escudo')
                editor.equipamentos.defesas()
                captura('v3_equipamentos',editor)
                self.assertTrue(editor.salvar(),erros)
                settle()
                aid=app.sessao.escudo.personagens[0].id
                self.assertEqual(app.sessao.escudo.obter(aid).ficha.bloqueio_base,10)
                app.alternar_cena(aid)
                alvo=app.sessao.escudo.adicionar(PersonagemGURPS(nome='Guarda da ponte',armaduras=[Armadura(protecoes=[Protecao('Tronco',4)])]),'Inimigo',cena=True)
                # Cena longa: garante que o scroll atravesse muitos cartões.
                for n in range(10):app.sessao.escudo.adicionar(PersonagemGURPS(nome=f'Sentinela {n+1}'), 'Inimigo',cena=True)
                app._render_tudo()
                app.alternar_combate()
                settle()
                atual=app.sessao.escudo.combate.atual
                app.cartoes[alvo.id].subir.invoke()
                self.assertTrue(app.sessao.escudo.ordem_manual)
                self.assertEqual(app.sessao.escudo.combate.atual,atual)
                self.assertEqual(app.sessao.escudo.combate.ordem[0],alvo.id)
                p=app.ataque
                p.expandir.invoke()
                escolher(p.atacante,p.pessoas,aid);p.selecionar_atacante()
                escolher(p.defensor,p.pessoas,alvo.id)
                preencher(p.dados_ataque,'3 3 4')
                self.assertTrue(p.testar_ataque(),erros)
                self.assertEqual(p.acao.etapa,'defesa')
                preencher(p.dados_defesa,'5 5 5')
                self.assertTrue(p.testar_defesa(),erros)
                preencher(p.bruto,9)
                self.assertTrue(p.calcular(),erros)
                self.assertIn('7 PV',p.previa.cget('text'))
                canvas=app.paginas['Escudo da Sessão']._parent_canvas
                settle()
                canvas.yview_moveto(.04)
                captura('v3_dano')
                self.assertTrue(p.aplicar(),erros)
                self.assertEqual(app.sessao.escudo.obter(alvo.id).ficha.pv_atual,3)
                self.assertEqual(p.aplicar_btn.cget('state'),'disabled')
                canvas.yview_moveto(.15)
                captura('v3_ferimento_aplicado')
                p.aplicar_btn.invoke()
                self.assertEqual(app.sessao.escudo.obter(alvo.id).ficha.pv_atual,3)
                self.assertEqual(app.cartoes[alvo.id].editores['pv_atual'].var.get(),'3')
                # Reutiliza o painel: crítica pula defesa, confirma tabela, aplica.
                p.nova_acao()
                preencher(p.dados_ataque,'1 1 1')
                self.assertTrue(p.testar_ataque(),erros)
                self.assertEqual(p.acao.etapa,'dano')
                preencher(p.bruto,4)
                p.critico.set(True)
                self.assertTrue(p.calcular(),erros)
                self.assertTrue(p.aplicar(),erros)
                self.assertTrue(app.salvar(),erros)
                sessao_id=app.sessao.id
                salvo=RepositorioSessoes(Path(tmp)/'dados').abrir(sessao_id)
                self.assertEqual(salvo.to_dict(),app.sessao.to_dict())
                # Alternar largura reconfigura uma vez; rolar não muda dimensões.
                p.alternar()
                for tamanho in ('1380x900','1060x700','1380x900'):
                    app.geometry(tamanho)
                    settle()
                    page=app.paginas['Escudo da Sessão']
                    canvas=page._parent_canvas
                    snapshot=[(c.winfo_x(),c.winfo_y(),c.winfo_width(),c.winfo_height()) for c in app.cartoes.values()]
                    regiao=canvas.cget('scrollregion')
                    for pos in (0,.25,.5,.9,1,0):
                        canvas.yview_moveto(pos)
                        settle()
                        self.assertEqual(canvas.cget('scrollregion'),regiao)
                        self.assertEqual(snapshot,[(c.winfo_x(),c.winfo_y(),c.winfo_width(),c.winfo_height()) for c in app.cartoes.values()])
                        limites(page)
                        for c in app.cartoes.values():limites(c)
                    # Mouse wheel realmente percorre o viewport Linux/Windows.
                    canvas.yview_moveto(0)
                    app.cartoes[aid].nome.event_generate('<MouseWheel>',delta=-120)
                    settle()
                    self.assertGreater(canvas.yview()[0],0)
                    if tamanho=='1060x700':
                        captura('v3_compacto')
                captura('v3_iniciativa')
                # Abrir/fechar diálogos repetidos não acumula handlers globais.
                antes=app.tk.call('bind','all','<MouseWheel>')
                for _ in range(3):
                    ed=app.editar_ficha(aid);settle();ed.cancelar();settle()
                self.assertEqual(app.tk.call('bind','all','<MouseWheel>').split(),antes.split())
                self.assertFalse(erros,erros)
                self.assertFalse(callbacks,callbacks)


if __name__=='__main__':unittest.main()
