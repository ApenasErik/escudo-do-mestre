"""Navegação inferior no modo recolhido (pedido do Erik, 2026-12-30).

Recolhida (estreito/toque ou manual) a lateral sai e vira menu embaixo,
estilo celular: 3d6 acima dela, editor sem ela (voltar claro), largo com
lateral normal à esquerda.
"""
import importlib.util
import os
import sys
import unittest

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e sessão gráfica.')
class NavInferiorGuiTest(unittest.TestCase):
    def test_recolhida_vira_menu_inferior(self):
        import tempfile
        from pathlib import Path
        from gurps.app import EscudoMestreApp
        from gurps.modelo import PersonagemGURPS
        with tempfile.TemporaryDirectory() as tmp:
            app = EscudoMestreApp(Path(tmp) / 'dados')
            self.addCleanup(app.destroy)

            def settle(ms=300):
                app.after(ms, app.quit); app.mainloop(); app.update()

            app.criar_sessao('Westerville', 'DDCA')
            registro = app.sessao.escudo.adicionar(
                PersonagemGURPS(nome='Agente 1'), 'Jogador', cena=True)
            app._render_tudo()

            for largura in (480, 650):
                app.geometry(f'{largura}x800'); settle(400)
                self.assertTrue(app.sidebar_recolhida)
                self.assertFalse(app.sidebar.winfo_ismapped())
                self.assertTrue(app.nav_inferior.winfo_ismapped())
                # Bem embaixo, largura toda, sem rolagem horizontal.
                self.assertLessEqual(
                    abs((app.nav_inferior.winfo_y() + app.nav_inferior.winfo_height())
                        - app.winfo_height()), 2)
                self.assertLessEqual(app.nav_inferior.winfo_width(),
                                     app.winfo_width() + 2)
                # 3d6 acima da navegação, sem sobrepor.
                self.assertLessEqual(
                    app.rolador.winfo_rooty() + app.rolador.winfo_height(),
                    app.nav_inferior.winfo_rooty() + 2)
                self.assertFalse(app.footer.winfo_ismapped())
                # Alvos de toque e tela ativa destacada.
                for nome, (item, indicador, _icon, rotulo) in \
                        app.nav_inferior_itens.items():
                    self.assertGreaterEqual(item.winfo_height(), 44, nome)
                app.mostrar('Personagens'); settle()
                _item, indicador, _icon, rotulo = \
                    app.nav_inferior_itens['Personagens']
                self.assertEqual(indicador.cget('bg'), '#D9B878')
                self.assertEqual(rotulo.cget('fg'), '#D9B878')
                # Toque no item troca de página.
                app.nav_inferior_itens['Biblioteca de Inimigos'][3] \
                    .event_generate('<Button-1>'); settle()
                self.assertEqual(app.pagina, 'Biblioteca de Inimigos')

            # Editor: navegação inferior e 3d6 somem; fechar restaura.
            app.geometry('480x800'); settle(400)
            editor = app.editar_ficha(registro.id); settle()
            self.assertFalse(app.nav_inferior.winfo_ismapped())
            self.assertFalse(app.rolador.winfo_ismapped())
            editor.sujo = False; editor.destroy(); settle()
            self.assertTrue(app.nav_inferior.winfo_ismapped())
            self.assertTrue(app.rolador.winfo_ismapped())

            # Largo: lateral normal à esquerda, sem barra inferior.
            app.geometry('1366x768'); settle(400)
            self.assertFalse(app.sidebar_recolhida)
            self.assertTrue(app.sidebar.winfo_ismapped())
            self.assertFalse(app.nav_inferior.winfo_ismapped())
            self.assertTrue(app.footer.winfo_ismapped())

            # Recolhimento manual no largo também vira menu inferior.
            app.sidebar_toggle.invoke(); settle()
            self.assertTrue(app.sidebar_recolhida)
            self.assertFalse(app.sidebar.winfo_ismapped())
            self.assertTrue(app.nav_inferior.winfo_ismapped())
            app.alternar_sidebar(); settle()
            self.assertTrue(app.sidebar.winfo_ismapped())
            self.assertFalse(app.nav_inferior.winfo_ismapped())


if __name__ == '__main__':
    unittest.main()
