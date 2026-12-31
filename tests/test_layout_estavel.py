"""Regressões de rolagem, escala de tela e redimensionamento."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e uma sessão gráfica.')
class LayoutEstavelTest(unittest.TestCase):
    def test_escala_painel_e_cards_nao_transbordam(self):
        import customtkinter as ctk
        from gurps.app import EscudoMestreApp
        from gurps.modelo import PersonagemGURPS
        with tempfile.TemporaryDirectory() as temp:
            app = EscudoMestreApp(Path(temp)/'dados')
            erros = []
            app.report_callback_exception = lambda *e: erros.append(e)
            def settle(ms=220):
                app.after(ms, app.quit)
                app.mainloop()
                app.update()
            try:
                app.criar_sessao('Escala de tela')
                for n in range(24):
                    app.sessao.escudo.adicionar(PersonagemGURPS(nome=f'Sentinela {n+1}'), 'Inimigo', cena=True)
                app._render_tudo()
                app.geometry('1520x920')
                for escala in (1, 1.25, 1.5, 1):
                    ctk.set_widget_scaling(escala)
                    settle(1100)
                    canvas = app.paginas['Escudo da Sessão']._parent_canvas
                    for pos in (0,.3,.9,1,0):
                        antes = [(c.winfo_width(),c.winfo_height(),c.winfo_x(),c.winfo_y()) for c in app.cartoes.values()]
                        canvas.yview_moveto(pos)
                        settle()
                        self.assertEqual(antes, [(c.winfo_width(),c.winfo_height(),c.winfo_x(),c.winfo_y()) for c in app.cartoes.values()])
                    for card in app.cartoes.values():
                        self.assertGreaterEqual(card.winfo_x(),0)
                        self.assertLessEqual(card.winfo_x()+card.winfo_width(),app.cards_area.winfo_width()+2, f'Card transborda com escala {escala}')
                    ed = app.editar_ficha(app.sessao.escudo.em_cena[0])
                    settle()
                    self.assertGreaterEqual(ed.winfo_x(),0,f'Painel transborda com escala {escala}')
                    self.assertLessEqual(ed.winfo_x()+ed.winfo_width(),app.container.winfo_width()+2)
                    ed.cancelar()
                    settle()
                self.assertFalse(erros,erros)
            finally:
                ctk.set_widget_scaling(1)
                app.destroy()

    def test_sidebar_arraste_janelas_e_limpeza_de_menus(self):
        import customtkinter as ctk
        from customtkinter.windows.widgets.scaling import ScalingTracker
        from gurps.app import EscudoMestreApp
        from gurps.modelo import PersonagemGURPS
        from gurps.janelas import DialogoTexto
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as temp:
            app=EscudoMestreApp(Path(temp)/'dados')
            erros=[]
            app.report_callback_exception=lambda *e:(erros.append(e),__import__('traceback').print_exception(*e))
            def settle(ms=160):
                app.after(ms,app.quit);app.mainloop();app.update()
            try:
                app.criar_sessao('Mesa limpa')
                p=app.sessao.escudo.adicionar(PersonagemGURPS(nome='Valéria'),'Jogador',cena=True)
                app._render_tudo();app.geometry('1400x900');settle()
                maior=app.sidebar.winfo_width()
                area=app.container.winfo_width()
                app.sidebar_toggle.invoke();settle()
                self.assertTrue(app.sidebar_recolhida)
                # Recolhida vira navegação inferior; lateral some.
                self.assertFalse(app.sidebar.winfo_ismapped())
                self.assertTrue(app.nav_inferior.winfo_ismapped())
                self.assertGreater(app.container.winfo_width(),area)
                app.alternar_sidebar();settle()
                self.assertFalse(app.sidebar_recolhida)
                self.assertEqual(app.sidebar.winfo_width(),maior)
                self.assertFalse(app.adicao_area.winfo_ismapped())
                app.geometry('1060x700');settle()
                app.adicionar_btn.invoke();settle()
                self.assertTrue(app.adicao_area.winfo_ismapped())
                page=app.paginas['Escudo da Sessão']
                for child in page.winfo_children():
                    if child.winfo_ismapped():
                        self.assertLessEqual(child.winfo_x()+child.winfo_width(),page.winfo_width()+2)
                app.adicionar_btn.invoke();settle()
                self.assertFalse(app.adicao_area.winfo_ismapped())
                app.geometry('1400x900');settle()
                callbacks=len(ScalingTracker.window_widgets_dict[app])
                for _ in range(3):
                    ed=app.editar_ficha(p.id);settle()
                    self.assertIsNone(app.grab_current())
                    # Editor em tela própria: ocupa a área de conteúdo inteira,
                    # sem transbordar nem com a lateral recolhida.
                    self.assertEqual(ed.winfo_width(),app.container.winfo_width())
                    for aba in ed.paginas:
                        ed.tabs.set(aba);settle()
                        self.assertTrue(ed.barra_resumo.winfo_ismapped())
                    app.sidebar_toggle.invoke();settle()
                    self.assertLessEqual(ed.winfo_width(),app.container.winfo_width())
                    app.sidebar_toggle.invoke();settle()
                    for dialogo in (ed.descricao_nova('pericia'),ed.equipamentos.abrir_arma()):
                        settle()
                        self.assertEqual(tuple(map(int,dialogo.resizable())),(1,1))
                        antes=dialogo.geometry().split('+')[0]
                        dialogo.ampliar_btn.invoke();settle()
                        self.assertNotEqual(dialogo.geometry().split('+')[0],antes)
                        dialogo.ampliar_btn.invoke();settle()
                        self.assertEqual(dialogo.geometry().split('+')[0],antes)
                        self.assertTrue(dialogo.alca_redimensionar.winfo_ismapped())
                        dialogo.fechar()
                    ed.cancelar();settle()
                    self.assertEqual(len(ScalingTracker.window_widgets_dict[app]),callbacks)
                texto=DialogoTexto(app,'Quantos inimigos?','Quantidade')
                settle()
                self.assertEqual(tuple(map(int,texto.resizable())),(1,1))
                texto.destroy();settle()
                self.assertEqual(len(ScalingTracker.window_widgets_dict[app]),callbacks)
                # Rolar rapidamente move só a área de conteúdo, sem recriar cards.
                for n in range(23):app.sessao.escudo.adicionar(PersonagemGURPS(nome=f'Guarda {n}'),'Inimigo',cena=True)
                app._render_tudo();settle()
                page=app.paginas['Escudo da Sessão'];canvas=page._parent_canvas
                altura=app.rolador.winfo_rooty()
                with patch.object(app,'_dispor_cartoes',wraps=app._dispor_cartoes) as dispor:
                    for _ in range(15):app.cartoes[p.id].nome.event_generate('<MouseWheel>',delta=-120)
                    settle()
                    self.assertEqual(dispor.call_count,0)
                    self.assertGreater(canvas.yview()[0],0)
                    self.assertEqual(app.rolador.winfo_rooty(),altura)
                self.assertFalse(erros,erros)
            finally:
                app.destroy()
