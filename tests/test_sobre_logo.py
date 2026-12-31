"""Aba Sobre, versão única e logo/ícone (final da versão, 2026-12-30)."""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


class MarcaTest(unittest.TestCase):
    def test_versao_unica_e_assets(self):
        from gurps import __version__
        from gurps.marca import VERSAO_APP, caminho_asset, pasta_assets
        self.assertEqual(VERSAO_APP, __version__)
        self.assertRegex(VERSAO_APP, r'^\d+\.\d+\.\d+$')
        for nome in ('logo-dourada.png', 'logo-branca.png',
                     'logo-dourada-256.png', 'icone-256.png',
                     'escudo-do-mestre.ico'):
            self.assertIsNotNone(caminho_asset(nome), nome)
        # .ico multi-tamanho: cabeçalho ICONDIR com vários tamanhos.
        dados = (pasta_assets() / 'escudo-do-mestre.ico').read_bytes()
        self.assertEqual(dados[:4], b'\x00\x00\x01\x00')
        self.assertGreaterEqual(int.from_bytes(dados[4:6], 'little'), 5)
        # Logo transparente (alfa), sem fundo preto da arte original.
        from PIL import Image
        logo = Image.open(pasta_assets() / 'logo-dourada.png')
        self.assertEqual(logo.mode, 'RGBA')
        self.assertEqual(logo.getpixel((0, 0))[3], 0)


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e sessão gráfica.')
class SobreGuiTest(unittest.TestCase):
    def test_sobre_na_navegacao_com_logo_e_versao(self):
        import tempfile
        from gurps.app import EscudoMestreApp
        from gurps.marca import VERSAO_APP
        with tempfile.TemporaryDirectory() as tmp:
            app = EscudoMestreApp(Path(tmp) / 'dados')
            self.addCleanup(app.destroy)

            def settle(ms=300):
                app.after(ms, app.quit); app.mainloop(); app.update()

            self.assertIn(VERSAO_APP, app.title())
            self.assertIn('Sobre', app.paginas)
            self.assertIn('Sobre', app.nav)
            self.assertIn('Sobre', app.nav_inferior_itens)
            self.assertIsNotNone(getattr(app, '_logo_lateral', None))
            self.assertIsNotNone(getattr(app, '_logo_sobre', None))
            app.mostrar('Sobre'); settle()
            self.assertEqual(app.pagina, 'Sobre')
            self.assertTrue(app.paginas['Sobre'].winfo_ismapped())
            app.geometry('480x800'); settle(400)
            self.assertTrue(app.nav_inferior.winfo_ismapped())
            app.nav_inferior_itens['Sobre'][3].event_generate('<Button-1>')
            settle()
            self.assertEqual(app.pagina, 'Sobre')
