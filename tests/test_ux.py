"""Regressões do fluxo de mesa: painel, atalhos, desfazer e barra fixa."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

TEM_GUI=bool(importlib.util.find_spec('customtkinter')) and (sys.platform!='linux' or bool(os.environ.get('DISPLAY')))


@unittest.skipUnless(TEM_GUI,'Requer uma sessão gráfica e CustomTkinter.')
class FluxoUXTest(unittest.TestCase):
    def test_painel_fixo_atalhos_grade_e_desfazer_sem_reverter_outros_atores(self):
        import customtkinter as ctk
        from gurps.app import EscudoMestreApp
        from gurps.modelo import PersonagemGURPS, Item, avaliar_teste
        from gurps.armazenamento import RepositorioSessoes
        with tempfile.TemporaryDirectory() as temp:
            app=EscudoMestreApp(Path(temp)/'dados')
            self.addCleanup(app.destroy)
            erros=[]
            app.report_callback_exception=lambda *a:(erros.append(a),__import__('traceback').print_exception(*a))
            def settle():app.after(230,app.quit);app.mainloop();app.update()
            def teclado(evento):app.focus_force();app.event_generate(evento);settle()
            with patch('tkinter.messagebox.askyesno',return_value=True),patch('tkinter.messagebox.showerror',side_effect=lambda *a,**k:erros.append(a)):
                app.criar_sessao('Teste UX','Etapa A')
                sid=app.sessao.id
                for n in range(10):app.sessao.escudo.adicionar(PersonagemGURPS(nome=f'Guardião {n+1}'),'Jogador',cena=True)
                app._render_tudo();app.alternar_combate();app.geometry('1500x980');settle()
                self.assertEqual(max(int(c.grid_info()['column']) for c in app.cartoes.values()),2)
                bar=(app.rolador.winfo_rooty(),app.rolador.winfo_height())
                canvas=app.paginas['Escudo da Sessão']._parent_canvas
                regiao=canvas.cget('scrollregion')
                for pos in (0,.5,1,0):
                    canvas.yview_moveto(pos);settle()
                    self.assertEqual(bar,(app.rolador.winfo_rooty(),app.rolador.winfo_height()))
                    self.assertEqual(regiao,canvas.cget('scrollregion'))
                ids=list(app.sessao.escudo.em_cena)
                app.mover_turno(ids[2],-1)
                app.excluir_ficha(ids[1])
                app.vital(ids[0],'pv_atual',3)
                app.proximo_turno();atual=app.sessao.escudo.combate.atual
                self.assertTrue(app.desfazer())
                self.assertEqual(app.sessao.escudo.obter(ids[0]).ficha.pv_atual,3)
                self.assertIn(ids[1],app.sessao.escudo.em_cena)
                self.assertEqual(app.sessao.escudo.combate.atual,atual)
                app.estado(ids[0],'Concentrando');app.estado(ids[1],'Caído')
                app.mostrar('Personagens');settle()
                painel=app.editar_ficha(ids[0]);settle()
                import tkinter as tk
                self.assertIsInstance(painel,tk.Frame)  # editor leve nativo, tela própria
                self.assertNotIsInstance(painel,ctk.CTkToplevel)
                self.assertIs(painel.winfo_toplevel(),app)
                self.assertGreaterEqual(painel.winfo_width(),1000)
                origem=(painel.barra_resumo.winfo_rooty(),painel.barra_resumo.winfo_height())
                for tab in painel.paginas:
                    painel.tabs.set(tab);settle()
                    self.assertTrue(painel.barra_resumo.winfo_ismapped())
                    self.assertEqual(origem,(painel.barra_resumo.winfo_rooty(),painel.barra_resumo.winfo_height()))
                item=Item('Mochila',1,10);painel.personagem.inventario.append(item)
                painel._renderizar_itens();painel.remover('inventario',item.id)
                painel.editores['ST'].var.set('14')
                painel.desfazer()
                self.assertEqual(painel.personagem.ST,14)
                self.assertEqual(painel.personagem.inventario[0].id,item.id)
                # Escape fecha só o rascunho. A ficha original continua ST 10.
                teclado('<Escape>')
                self.assertFalse(painel.winfo_exists())
                self.assertEqual(app.sessao.escudo.obter(ids[0]).ficha.ST,10)
                painel=app.editar_ficha(ids[0]);settle()
                painel.editores['ST'].var.set('12')
                teclado('<Control-s>')
                self.assertFalse(painel.winfo_exists())
                self.assertFalse(app.sujo)
                self.assertEqual(RepositorioSessoes(Path(temp)/'dados').abrir(sid).escudo.obter(ids[0]).ficha.ST,12)
                app.mostrar('Escudo da Sessão');settle()
                with patch('gurps.hub.rolar_3d6',return_value=avaliar_teste((2,3,3),10)):
                    teclado('<Control-Return>')
                app.after(170,app.quit);app.mainloop()
                self.assertEqual(len(app.sessao.escudo.historico),1)
                self.assertIn('= 8',app.rolador.dados.cget('text'))
                teclado('<Control-k>')
                self.assertTrue(app.busca_global.winfo_exists())
                app.busca_global.event_generate('<Escape>');settle()
                self.assertFalse(app.busca_global.winfo_exists())
                teclado('<Control-s>')
                self.assertFalse(app.sujo)
                salvo=RepositorioSessoes(Path(temp)/'dados').abrir(sid)
                self.assertEqual(salvo.to_dict(),app.sessao.to_dict())
                # Exclusão de ficha modelo desfeita sem perder outra criada depois.
                app.mostrar('Biblioteca de Inimigos')
                app.para_biblioteca(ids[0]);mid=app.biblioteca.modelos[0].id
                app.excluir_modelo(mid);app.para_biblioteca(ids[1]);app.desfazer()
                self.assertEqual(len(app.biblioteca.modelos),2)
                self.assertEqual(app.biblioteca.modelos[0].id,mid)
                # Reabrir/fechar o painel não acumula callbacks de resize.
                for _ in range(3):
                    ed=app.editar_ficha(ids[0]);settle();ed.cancelar();settle()
                app.geometry('1060x700');settle();app.geometry('1500x980');settle()
                self.assertFalse(erros,erros)


if __name__=='__main__':unittest.main()
