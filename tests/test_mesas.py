"""Mesas: exportar/importar/deletar com lixeira e desfazer."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gurps import intercambio
from gurps.armazenamento import ErroArquivo, RepositorioSessoes
from gurps.modelo import PersonagemGURPS
from gurps.sessoes import BibliotecaInimigos, Sessao

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


def mesa_com_retrato(nome="Mesa do Erik"):
    sessao = Sessao(nome, "DDCA")
    ficha = PersonagemGURPS(nome="Ana")
    ficha.retrato_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAFElEQVR4nGM8ISfHAANMDEgANwcANHYBDK9qubUAAAAASUVORK5CYII="  # PNG 4x4 válido
    ficha.retrato_mime = "image/png"
    sessao.escudo.adicionar(ficha, cena=True)
    return sessao


class MesasRepoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = RepositorioSessoes(Path(self.temp.name) / "dados")

    def test_exportar_importar_mesa_completa(self):
        biblioteca = BibliotecaInimigos()
        modelo = biblioteca.adicionar(PersonagemGURPS(nome="Sombra", tipo="NPC"))
        sessao = mesa_com_retrato()
        sessao.escudo.personagens[0].origem_modelo = modelo.id
        self.repo.criar(sessao)

        documento = intercambio.exportar_mesa(sessao, biblioteca)
        lida, modelos, previa = intercambio.ler_mesa(json.dumps(documento))
        self.assertEqual(previa["nome"], "Mesa do Erik")
        self.assertEqual(previa["personagens"], 1)
        self.assertEqual(lida.escudo.personagens[0].ficha.retrato_base64, "iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAFElEQVR4nGM8ISfHAANMDEgANwcANHYBDK9qubUAAAAASUVORK5CYII=")
        self.assertEqual([m.id for m in modelos], [modelo.id])

        importada = self.repo.importar_mesa(lida, "manter")
        self.assertNotEqual(importada.id, sessao.id)
        self.assertEqual(importada.nome, "Mesa do Erik (2)")
        catalogo, problemas = self.repo.listar()
        self.assertEqual(len(catalogo), 2)
        self.assertFalse(problemas)

    def test_importar_aceita_sessao_crua_e_recusa_lixo(self):
        sessao = mesa_com_retrato("Crua")
        lida, modelos, _ = intercambio.ler_mesa(json.dumps(sessao.to_dict()))
        self.assertEqual(lida.nome, "Crua")
        self.assertEqual(modelos, [])
        with self.assertRaises(intercambio.ErroIntercambio):
            intercambio.ler_mesa("{não é json")
        with self.assertRaises(intercambio.ErroIntercambio):
            intercambio.ler_mesa('{"formato": "outra-coisa"}')

    def test_substituir_manda_antiga_para_lixeira_e_cancelar_nao_grava(self):
        antiga = self.repo.criar(mesa_com_retrato("Repetida"))
        nova = mesa_com_retrato("Repetida")
        with self.assertRaises(ErroArquivo):
            self.repo.importar_mesa(nova, "cancelar")
        importada = self.repo.importar_mesa(nova, "substituir")
        catalogo, _ = self.repo.listar()
        self.assertEqual([s["id"] for s in catalogo], [importada.id])
        lixeira = list((self.repo.raiz / "lixeira").glob(f"{antiga.id}__*"))
        self.assertEqual(len(lixeira), 1)
        # desfazer a substituição é possível restaurando da lixeira
        self.repo.excluir(importada.id)
        self.assertEqual(self.repo.restaurar(lixeira[0]), antiga.id)
        self.assertEqual(self.repo.carregar(antiga.id).nome, "Repetida")

    def test_excluir_e_restaurar(self):
        sessao = self.repo.criar(mesa_com_retrato("Apagar"))
        lixeira = self.repo.excluir(sessao.id)
        self.assertFalse(self.repo.caminho(sessao.id).exists())
        self.assertTrue((lixeira / "sessao.json").is_file())
        self.assertEqual(self.repo.listar()[0], [])
        self.assertEqual(self.repo.restaurar(lixeira), sessao.id)
        self.assertEqual(self.repo.carregar(sessao.id).nome, "Apagar")
        with self.assertRaises(ErroArquivo):
            self.repo.excluir("00000000-0000-0000-0000-000000000000")


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e uma sessão gráfica.')
class MesasInterfaceTest(unittest.TestCase):
    def test_exportar_importar_e_excluir_mesa_pela_interface(self):
        from gurps.app import EscudoMestreApp
        with tempfile.TemporaryDirectory() as temp:
            app = EscudoMestreApp(Path(temp) / 'dados')
            self.addCleanup(app.destroy)
            app.criar_sessao('Mesa interface', 'DDCA')
            app.sessao.escudo.adicionar(PersonagemGURPS(nome='Bia'), cena=True)
            app._render_tudo()
            arquivo = Path(temp) / 'mesa.json'
            with patch('tkinter.filedialog.asksaveasfilename',
                       return_value=str(arquivo)):
                app.exportar()
            documento = json.loads(arquivo.read_text(encoding='utf-8'))
            self.assertEqual(documento['formato'], 'escudo-mesa')
            self.assertEqual(documento['sessao']['nome'], 'Mesa interface')

            sessao, modelos, _ = intercambio.ler_mesa(arquivo.read_text(encoding='utf-8'))
            importada = app._importar_mesa(sessao, modelos, 'manter')
            self.assertEqual(importada.nome, 'Mesa interface (2)')
            self.assertEqual(app.sessao.id, importada.id)

            # excluir a mesa aberta fecha e permite desfazer na tela de Sessões
            with patch('tkinter.messagebox.askyesno', return_value=True):
                self.assertTrue(app.excluir_mesa(importada.id))
            self.assertIsNone(app.sessao)
            self.assertEqual(app.pagina, 'Sessões')
            self.assertTrue(app.desfazer())
            self.assertIn(importada.id, [s['id'] for s in app.catalogo])


if __name__ == '__main__':
    unittest.main()
