"""Arma com dano editável, RD geral sem peça e catálogo de armas/armaduras."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gurps.bibliotecas import biblioteca_basica, inserir_na_ficha, ler_biblioteca
from gurps.equipamentos import (Arma, Armadura, PerfilAtaque, Protecao,
                                camadas_protecao, rd_media, rd_no_local)
from gurps.intercambio import exportar_ficha, ficha_html, ler_documento
from gurps.modelo import PersonagemGURPS

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


class DanoEditavelTest(unittest.TestCase):
    def test_dano_fixo_em_arma_muscular_e_edicao(self):
        arma = Arma(nome='Espada', alcance='C,1', maos=1,
                    perfis=[PerfilAtaque(dano='GeB+1', tipo_dano='cut')])
        self.assertEqual(arma.expressao(arma.perfis[0], 10), '1d+1')
        # Editar o dano registrado para dados fixos, sem trocar categoria.
        arma.perfis[0].dano = '2d+2'
        arma = Arma.from_dict(__import__('dataclasses').asdict(arma))
        self.assertEqual(arma.expressao(arma.perfis[0], 10), '2d+2')
        self.assertEqual(arma.expressao(arma.perfis[0], 20), '2d+2')
        arma.perfis[0].dano = 'GdP-1'
        self.assertEqual(arma.expressao(arma.perfis[0], 13), '1d-1')
        with self.assertRaises(ValueError):
            Arma(perfis=[PerfilAtaque(dano='banana')])
        with self.assertRaises(ValueError):
            Arma(maos=3)

    def test_exportar_importar_e_html_com_dano_editado(self):
        ficha = PersonagemGURPS(nome='Valéria', armas=[
            Arma(nome='Lâmina', alcance='C,1', maos=2,
                 perfis=[PerfilAtaque(dano='2d+2', tipo_dano='cut')])])
        pacote = exportar_ficha(ficha)
        (importada,) = ler_documento(pacote)
        self.assertEqual(importada.armas[0].perfis[0].dano, '2d+2')
        self.assertEqual(importada.armas[0].alcance, 'C,1')
        self.assertEqual(importada.armas[0].maos, 2)
        self.assertIn('2d+2', ficha_html(ficha))


class RdGeralSemPecaTest(unittest.TestCase):
    def ficha(self):
        return PersonagemGURPS(armaduras=[
            Armadura(nome='Traje', protecoes=[], cobertura='RD geral (corpo todo)',
                     rd_geral=4, rd_geral_flexivel=True),
            Armadura(nome='Colete', camada=1,
                     protecoes=[Protecao('Tronco', 3)])])

    def test_protege_todo_local_e_soma_com_peca(self):
        ficha = self.ficha()
        for local in ('Tronco', 'Braço direito', 'Mão esquerda',
                      'Pé direito', 'Virilha', 'Órgãos vitais'):
            esperado = 7 if local in ('Tronco', 'Órgãos vitais') else 4
            self.assertEqual(rd_no_local(ficha, local), esperado, local)
        self.assertEqual(rd_no_local(ficha, 'Crânio'), 6)  # 4 + osso 2
        camadas = camadas_protecao(ficha, 'Mão direita', 'cr')
        self.assertIn(('Traje (RD geral)', 4, True), camadas)
        self.assertGreater(rd_media(ficha), 4)

    def test_criar_editar_remover_e_exportar(self):
        ficha = self.ficha()
        ficha.armaduras[0].rd_geral = 6
        (importada,) = ler_documento(exportar_ficha(ficha))
        traje = importada.armaduras[0]
        self.assertEqual((traje.rd_geral, traje.protecoes), (6, []))
        self.assertEqual(rd_no_local(importada, 'Perna esquerda'), 6)
        importada.armaduras = [a for a in importada.armaduras
                               if a.rd_geral is None]
        self.assertEqual(rd_no_local(importada, 'Perna esquerda'), 0)
        with self.assertRaises(ValueError):
            Armadura(protecoes=[], cobertura='Por localização')


class CatalogoArmasArmadurasTest(unittest.TestCase):
    def test_basica_e_inserir_editavel(self):
        biblioteca = biblioteca_basica()
        self.assertTrue(biblioteca.armas and biblioteca.armaduras)
        ficha = PersonagemGURPS()
        arma = inserir_na_ficha(ficha, 'armas', biblioteca.armas[2])
        self.assertEqual(arma.perfis[0].dano, '2d+2')
        arma.perfis[0].dano = '3d'  # editável depois, sem tocar o catálogo
        self.assertEqual(biblioteca.armas[2]['perfis'][0]['dano'], '2d+2')
        armadura = inserir_na_ficha(
            ficha, 'armaduras',
            next(a for a in biblioteca.armaduras if a.get('rd_geral')))
        self.assertEqual(armadura.protecoes, [])
        self.assertEqual(rd_no_local(ficha, 'Mão direita'), 4)

    def test_formato_importa_atalhos(self):
        biblioteca = ler_biblioteca({
            'formato': 'escudo-biblioteca', 'versao': 1,
            'biblioteca': {'nome': 'Teste',
                           'armas': [{'nome': 'Machado', 'dano': 'GeB+2',
                                      'tipo_dano': 'cut', 'alcance': 'C,1',
                                      'maos': 2, 'peso': 2, 'custo': 100}],
                           'armaduras': [{'nome': 'Campo', 'rd': 5,
                                          'peso': 17, 'custo': 900}]}})
        self.assertEqual(biblioteca.armas[0]['perfis'][0]['dano'], 'GeB+2')
        self.assertEqual(biblioteca.armaduras[0]['rd_geral'], 5)
        self.assertEqual(biblioteca.armaduras[0]['protecoes'], [])


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e sessão gráfica.')
class DialogosTest(unittest.TestCase):
    def test_editar_dano_rd_geral_e_catalogo_na_interface(self):
        from gurps.app import EscudoMestreApp
        erros = []
        with tempfile.TemporaryDirectory() as tmp, \
                patch('tkinter.messagebox.showerror',
                      side_effect=lambda *a, **k: erros.append(a)), \
                patch('tkinter.messagebox.askyesno', return_value=True):
            app = EscudoMestreApp(Path(tmp) / 'dados')
            self.addCleanup(app.destroy)

            def settle():
                app.after(120, app.quit)
                app.mainloop()
                app.update()

            def preencher(campo, valor):
                campo.delete(0, 'end')
                campo.insert(0, str(valor))

            settle()
            app.criar_sessao('Teste', '')
            etapa = app.nova_ficha()
            settle()
            etapa.confirmar()
            settle()
            editor = app.editor
            editor.tabs.set('Armas & Armaduras')
            editor.personagem.armas = [Arma(
                nome='Espada', perfis=[PerfilAtaque(dano='GeB+1')])]
            editor.equipamentos.renderizar()
            dialogo = editor.equipamentos.abrir_arma(editor.personagem.armas[0])
            settle()
            preencher(dialogo.dano, '2d+2')
            preencher(dialogo.alcance, 'C,1')
            dialogo.maos.set('2 mãos')
            self.assertTrue(dialogo.salvar(), erros)
            settle()
            arma = editor.personagem.armas[0]
            self.assertEqual((arma.perfis[0].dano, arma.alcance, arma.maos),
                             ('2d+2', 'C,1', 2))
            # RD geral sem marcar peça nenhuma.
            dialogo = editor.equipamentos.abrir_armadura()
            settle()
            dialogo.cobertura.set('RD geral (corpo todo)')
            dialogo._alternar_rd_geral()
            preencher(dialogo.rd_geral_campo, '5')
            for ativo, *_ in dialogo.linhas.values():
                ativo.set(False)
            self.assertTrue(dialogo.salvar(), erros)
            settle()
            armadura = editor.personagem.armaduras[-1]
            self.assertEqual((armadura.rd_geral, armadura.protecoes), (5, []))
            self.assertEqual(rd_no_local(editor.personagem, 'Mão direita'), 5)
            # Catálogo nas duas seções.
            for categoria in ('armas', 'armaduras'):
                catalogo = editor.abrir_catalogo(categoria)
                settle()
                self.assertTrue(catalogo.resultados, categoria)
                catalogo.inserir()
                self.assertEqual(erros, [])
                settle()
            self.assertGreaterEqual(len(editor.personagem.armas), 2)
            self.assertGreaterEqual(len(editor.personagem.armaduras), 2)


if __name__ == '__main__':
    unittest.main()
