"""Etapa de pontos iniciais: criação, trava, ajuste registrado, migração."""
import unittest

from gurps import intercambio
from gurps.modelo import (PRESETS_PONTOS, PersonagemGURPS, Traco,
                          limite_desvantagens_padrao, nivel_poder)


class PontosIniciaisTest(unittest.TestCase):
    def test_presets_e_limite_padrao(self):
        self.assertEqual(PRESETS_PONTOS, (25, 50, 75, 100, 150, 200, 250, 300, 400))
        self.assertEqual(limite_desvantagens_padrao(150), -75)
        self.assertEqual(limite_desvantagens_padrao(75), -37)
        self.assertEqual(nivel_poder(150), "Herói")

    def test_criacao_define_orcamento_e_limite(self):
        ficha = PersonagemGURPS(pontos_iniciais=100, limite_desvantagens=-40)
        self.assertEqual((ficha.pontos_iniciais, ficha.limite_desvantagens), (100, -40))
        padrao = PersonagemGURPS(pontos_iniciais=200)
        self.assertEqual(padrao.limite_desvantagens, -100)

    def test_editor_nao_altera_pontos_base(self):
        ficha = PersonagemGURPS(pontos_iniciais=100)
        for campo in ("pontos_iniciais", "limite_desvantagens"):
            with self.assertRaises(ValueError):
                ficha.alterar(campo, 999)
        self.assertEqual(ficha.pontos_iniciais, 100)

    def test_ajuste_explicito_registra_historico(self):
        ficha = PersonagemGURPS(pontos_iniciais=100)
        self.assertTrue(ficha.ajustar_pontos_iniciais(125, -60, "recompensa da aventura"))
        self.assertEqual(ficha.historico_pontos[-1]["de"], 100)
        self.assertEqual(ficha.historico_pontos[-1]["para"], 125)
        self.assertEqual(ficha.historico_pontos[-1]["motivo"], "recompensa da aventura")
        self.assertFalse(ficha.ajustar_pontos_iniciais(125, -60))  # sem mudança, sem registro
        self.assertEqual(len(ficha.historico_pontos), 1)

    def test_avisos_orcamento_e_desvantagens(self):
        ficha = PersonagemGURPS(pontos_iniciais=25, limite_desvantagens=-10, ST=15)
        ficha.tracos.append(Traco("Azarado", "Desvantagem", -15))
        self.assertTrue(ficha.estourou_orcamento)
        self.assertTrue(ficha.estourou_desvantagens)
        self.assertEqual(len(ficha.avisos_pontos), 2)

    def test_migracao_sem_pontos_usa_total_gasto(self):
        antiga = PersonagemGURPS.from_dict(
            {"nome": "Antiga", "ST": 12,
             "tracos": [{"nome": "Teimoso", "tipo": "Desvantagem", "pontos": -5}]})
        self.assertEqual(antiga.pontos_iniciais, antiga.pontos_gastos)
        self.assertEqual(antiga.limite_desvantagens,
                         limite_desvantagens_padrao(antiga.pontos_iniciais))
        com_pontos = PersonagemGURPS.from_dict({"nome": "Nova", "pontos_iniciais": 75})
        self.assertEqual((com_pontos.pontos_iniciais, com_pontos.limite_desvantagens), (75, -37))

    def test_intercambio_carrega_pontos_e_historico(self):
        ficha = PersonagemGURPS(nome="Valéria", pontos_iniciais=100, limite_desvantagens=-40)
        ficha.ajustar_pontos_iniciais(110, -45, "bônus")
        documento = intercambio.exportar_ficha(ficha)
        [lida] = intercambio.ler_documento(documento)
        self.assertEqual((lida.pontos_iniciais, lida.limite_desvantagens), (110, -45))
        self.assertEqual(lida.historico_pontos[-1]["motivo"], "bônus")
        previa = intercambio.previa(ficha)
        self.assertEqual(previa["limite_desvantagens"], -45)


if __name__ == "__main__":
    unittest.main()


import importlib.util
import os
import sys
TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e sessão gráfica.')
class EtapaPontosGuiTest(unittest.TestCase):
    def test_etapa_antes_do_editor_e_trava(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from gurps.app import EscudoMestreApp
        with tempfile.TemporaryDirectory() as tmp:
            app = EscudoMestreApp(Path(tmp) / 'dados')
            self.addCleanup(app.destroy)
            def settle(ms=220):
                app.after(ms, app.quit); app.mainloop(); app.update()
            with patch('tkinter.messagebox.askyesno', return_value=True):
                app.criar_sessao('Pontos')
                etapa = app.nova_ficha(); settle()
                self.assertIsNone(app.editor)  # editor só depois da etapa
                etapa._preset(100); settle()
                self.assertEqual(etapa.limite_entry.get(), '-50')
                etapa.confirmar(); settle()
                editor = app.editor
                self.assertIsNotNone(editor)
                self.assertEqual(editor.personagem.pontos_iniciais, 100)
                self.assertNotIn('pontos_iniciais', editor.editores)  # sem campo solto
                ajuste = editor.ajustar_pontos(); settle()
                ajuste.pontos_entry.delete(0, 'end'); ajuste.pontos_entry.insert(0, '125')
                ajuste.limite_entry.delete(0, 'end'); ajuste.limite_entry.insert(0, '-60')
                ajuste.confirmar(); settle()
                self.assertEqual(editor.personagem.pontos_iniciais, 125)
                self.assertEqual(editor.personagem.historico_pontos[-1]['de'], 100)
                editor.sujo = False; editor.destroy(); settle()
                # Responsivo: celular recolhe a lateral e não transborda
                app.geometry('480x800'); settle(400)
                self.assertEqual(app.modo_layout, 'toque')
                self.assertTrue(app.sidebar_recolhida)
                self.assertFalse(app.sidebar.winfo_ismapped())
                self.assertTrue(app.nav_inferior.winfo_ismapped())
                app.geometry('1400x900'); settle(400)
                self.assertEqual(app.modo_layout, 'largo')
                self.assertFalse(app.sidebar_recolhida)
