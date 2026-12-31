"""Fluxo completo com widgets reais. Ignorado sem CustomTkinter/display no Linux."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e uma sessão gráfica.')
class InterfaceTest(unittest.TestCase):
    def test_fluxo_sessoes_editor_biblioteca_cena_e_combate(self):
        from gurps.app import EscudoMestreApp
        from gurps.modelo import avaliar_teste
        from gurps.armazenamento import RepositorioSessoes
        with tempfile.TemporaryDirectory() as tmp:
            app=EscudoMestreApp(Path(tmp)/'dados')
            self.addCleanup(app.destroy)
            callbacks,erros=[],[]
            app.report_callback_exception=lambda *a: (callbacks.append(a), __import__("traceback").print_exception(*a))
            def settle():
                app.after(190,app.quit)
                app.mainloop()
                app.update()
            def preencher(entry,valor):
                entry.delete(0,'end')
                entry.insert(0,str(valor))
            def captura(nome):
                if os.environ.get('ESCUDO_SCREENSHOTS'):
                    from PIL import ImageGrab
                    settle()
                    ImageGrab.grab(xdisplay=os.environ['DISPLAY'],bbox=(app.winfo_rootx(),app.winfo_rooty(),
                        app.winfo_rootx()+app.winfo_width(),app.winfo_rooty()+app.winfo_height())).save(str(Path(os.environ['ESCUDO_SCREENSHOTS'])/(nome+'.png')))
            with patch('tkinter.messagebox.showerror',side_effect=lambda *a,**kw: erros.append(a)), \
                 patch('tkinter.messagebox.askyesno',return_value=True), \
                 patch('tkinter.messagebox.askyesnocancel',return_value=True):
                settle()
                self.assertIsNone(app.sessao)
                self.assertEqual(app.pagina,'Sessões')
                self.assertTrue(app.criar_sessao('A cripta','Campanha da Serra'))
                sessao_a=app.sessao.id
                etapa=app.nova_ficha();settle();etapa.confirmar();settle();editor=app.editor
                editor.nome_var.set('Valéria, a Guardiã')
                for campo,valor in [('ST',13),('DX',12),('HT',12),('pv_mod',2)]:
                    editor.editores[campo].var.set(str(valor))
                preencher(editor.pericia_nome,'Espada Longa')
                editor.pericia_base.set('DX')
                editor.pericia_dif.set('Média')
                preencher(editor.pericia_nh,14)
                dialogo=editor.descricao_nova('pericia')
                settle()
                dialogo.texto.insert('1.0','Usada em ataques corpo a corpo.\nRequer uma espada pronta.')
                dialogo.salvar()
                editor.adicionar_pericia()
                preencher(editor.traco_nome,'Código de Honra')
                editor.traco_tipo.set('Desvantagem')
                preencher(editor.traco_custo,-10)
                editor.novo_traco_descricao='Não abandona aliados.\nNunca ataca um oponente rendido.'
                editor.adicionar_traco()
                self.assertEqual(len(app.sessao.escudo.personagens),0)  # rascunho
                self.assertTrue(editor.salvar())
                settle()
                p=app.sessao.escudo.personagens[0]
                jogador=p.id
                self.assertIn('Requer',p.ficha.pericias[0].descricao)
                app.alternar_cena(jogador)
                self.assertIn(jogador,app.cartoes)
                self.assertEqual(app.cartoes[jogador].editores['pv_atual'].var.get(),'15')

                etapa=app.novo_modelo();settle();etapa.confirmar();settle();editor=app.editor
                editor.nome_var.set('Sentinela Goblin')
                editor.editores['DX'].var.set('16')
                editor.editores['HT'].var.set('12')
                preencher(editor.pericia_nome,'Lança')
                editor.pericia_base.set('DX')
                editor.pericia_dif.set('Média')
                preencher(editor.pericia_nh,16)
                editor.nova_pericia_descricao='Mantém a passagem sob vigilância.'
                editor.adicionar_pericia()
                self.assertTrue(editor.salvar())
                settle()
                modelo=app.biblioteca.modelos[0]
                mid=modelo.id
                self.assertTrue(app.repo.biblioteca_documento.caminho.exists())
                app.alternar_combate()
                self.assertEqual(app.sessao.escudo.combate.atual,jogador)
                inimigos=app.instanciar(mid,2)
                self.assertEqual(len(app.cartoes),3)
                self.assertEqual(app.sessao.escudo.combate.atual,jogador)
                a,b=[r.id for r in inimigos]
                app.cartoes[a].editores['pv_atual'].var.set('4')
                app.cartoes[a].editores['pf_atual'].var.set('5')
                app.estado(a,'Atordoado')
                self.assertEqual(app.sessao.escudo.obter(b).ficha.pv_atual,10)
                self.assertEqual(app.biblioteca.obter(mid).ficha.pv_atual,10)
                app.cartoes[a].editores['pv_atual'].var.set('abc')
                self.assertFalse(app.salvar())
                self.assertEqual(len(erros),1)
                erros.clear()
                app.cartoes[a].editores['pv_atual'].var.set('4')
                app.proximo_turno()
                rodada=app.sessao.escudo.combate.rodada
                ativo=app.sessao.escudo.combate.atual
                app.alternar_combate()
                self.assertFalse(app.sessao.escudo.modo_combate)
                app.alternar_combate()
                self.assertEqual((app.sessao.escudo.combate.atual,app.sessao.escudo.combate.rodada),(ativo,rodada))
                r=app.rolador
                r.pessoa.set(next(k for k,v in r.mapa_pessoas.items() if v==jogador))
                r.alvos()
                r.alvo.set('Perícia · Espada Longa')
                r.mod_var.set('-2')
                self.assertIn('nível final 12',r.previa.cget('text'))
                with patch('gurps.hub.rolar_3d6',side_effect=lambda nh,mod: avaliar_teste((3,3,4),nh,mod)):
                    r.rolar()
                self.assertEqual(r.resultado.cget('text'),'Sucesso')
                self.assertEqual(len(app.sessao.escudo.historico),1)

                captura('v2_hub_combate')
                app.mostrar('Biblioteca de Inimigos')
                captura('v2_biblioteca')
                app.mostrar('Personagens')
                captura('v2_elenco')
                editor=app.editar_ficha(jogador)
                settle()
                editor.tabs.set('Perícias & Traços')
                settle()
                if os.environ.get('ESCUDO_SCREENSHOTS'):
                    from PIL import ImageGrab
                    ImageGrab.grab(xdisplay=os.environ['DISPLAY'],bbox=(editor.winfo_rootx(),editor.winfo_rooty(),
                        editor.winfo_rootx()+editor.winfo_width(),editor.winfo_rooty()+editor.winfo_height())).save(str(Path(os.environ['ESCUDO_SCREENSHOTS'])/'v2_editor.png'))
                editor.editores['ST'].var.set('18')
                self.assertEqual(app.sessao.escudo.obter(jogador).ficha.ST,13)
                editor.cancelar()
                settle()
                self.assertEqual(app.sessao.escudo.obter(jogador).ficha.ST,13)
                self.assertTrue(app.salvar())
                bruto_a=app.repo.caminho(sessao_a).read_bytes()

                self.assertTrue(app.criar_sessao('A torre','Outra campanha'))
                sessao_b=app.sessao.id
                self.assertEqual(app.sessao.escudo.em_cena,[])
                self.assertEqual(app.sessao.escudo.historico,[])
                copia_b=app.instanciar(mid,1)[0]
                self.assertEqual(copia_b.ficha.pv_atual,10)
                app.vital(copia_b.id,'pv_atual',2)
                self.assertTrue(app.salvar())
                self.assertEqual(app.repo.caminho(sessao_a).read_bytes(),bruto_a)
                self.assertTrue(app.abrir_sessao(sessao_a))
                self.assertEqual(app.sessao.escudo.obter(a).ficha.pv_atual,4)
                self.assertEqual(app.sessao.escudo.obter(a).estado,'Atordoado')
                self.assertEqual(len(app.sessao.escudo.historico),1)
                self.assertEqual(len(app.cartoes),3)
                self.assertTrue(app.sessao.escudo.modo_combate)
                # Troca direta entre duas cenas com perícias de IDs diferentes.
                app.rolador.pessoa.set(next(k for k,v in app.rolador.mapa_pessoas.items() if v==jogador))
                app.rolador.alvos()
                app.rolador.alvo.set('Perícia · Espada Longa')
                self.assertTrue(app.abrir_sessao(sessao_b))
                self.assertTrue(app.abrir_sessao(sessao_a))
                app.mostrar('Sessões')
                captura('v2_sessoes')

                editor=app.editar_modelo(mid)
                settle()
                editor.editores['ST'].var.set('20')
                self.assertTrue(editor.salvar())
                settle()
                self.assertEqual(app.sessao.escudo.obter(a).ficha.ST,10)
                self.assertEqual(app.biblioteca.obter(mid).ficha.ST,20)
                app.excluir_modelo(mid)
                self.assertEqual(len(app.biblioteca.modelos),0)
                self.assertEqual(len(app.sessao.escudo.personagens),3)

                app.mostrar('Escudo da Sessão')
                app.geometry('1060x700')
                settle()
                self.assertLessEqual(max(int(card.grid_info()['column']) for card in app.cartoes.values()),1)
                for pagina in app.paginas:
                    app.mostrar(pagina)
                    settle()
                    page=app.paginas[pagina]
                    for child in page.winfo_children():
                        # A área Adicionar recolhida mantém seu último tamanho;
                        # só widgets visíveis participam da geometria atual.
                        if not child.winfo_ismapped():continue
                        self.assertLessEqual(child.winfo_x()+child.winfo_width(),page.winfo_width()+6,pagina)
                self.assertTrue(app.salvar())
                outra_repo=RepositorioSessoes(Path(tmp)/'dados')
                salvo=outra_repo.abrir(sessao_a)
                self.assertEqual(salvo.to_dict(),app.sessao.to_dict())
                self.assertEqual(outra_repo.abrir(sessao_b).escudo.personagens[0].ficha.pv_atual,2)
                with patch('tkinter.filedialog.asksaveasfilename',return_value=str(Path(tmp)/'exportada.json')):
                    app.exportar()
                self.assertTrue((Path(tmp)/'exportada.json').exists())
                self.assertTrue(app.duplicar_sessao(sessao_a,'Sessão seguinte'))
                self.assertNotEqual(app.sessao.id,sessao_a)
                self.assertEqual(len(app.sessao.escudo.personagens),3)
                self.assertFalse(erros,erros)
                self.assertFalse(callbacks,callbacks)


if __name__=='__main__':
    unittest.main()
