"""Bibliotecas modulares de campanha + rolador recolhido."""
import json
import tempfile
import unittest
from pathlib import Path

from gurps import intercambio
from gurps.armazenamento import RepositorioSessoes
from gurps.bibliotecas import (BibliotecaCampanha, aplicar_pacote,
                               biblioteca_basica, catalogo, inserir_na_ficha,
                               ler_biblioteca)
from gurps.modelo import PersonagemGURPS
from gurps.sessoes import Sessao


class TestBibliotecas(unittest.TestCase):
    def test_basica_e_formato_versionado(self):
        basica = biblioteca_basica()
        self.assertTrue(basica.ativa)
        self.assertGreaterEqual(len(basica.pacotes), 2)
        doc = basica.to_dict()
        self.assertEqual(doc["formato"], "escudo-biblioteca")
        self.assertEqual(doc["versao"], 1)
        lida = ler_biblioteca(json.dumps(doc))
        self.assertEqual(lida.nome, basica.nome)
        self.assertEqual(lida.total_entradas, basica.total_entradas)
        with self.assertRaises(ValueError):
            ler_biblioteca("{quebrado")
        with self.assertRaises(ValueError):
            BibliotecaCampanha(nome="X", vantagens=[{"nome": "A", "pontos": -5}])

    def test_entradas_crud_e_catalogo(self):
        bib = BibliotecaCampanha(nome="Teste")
        item = bib.adicionar("itens", {"nome": "Corda", "peso": 2, "custo": 30})
        bib.atualizar("itens", item["id"], {"nome": "Corda longa", "peso": 3,
                                            "custo": 40, "quantidade": 2})
        self.assertEqual(bib.obter("itens", item["id"])["nome"], "Corda longa")
        self.assertEqual(len(catalogo([bib], "itens", "corda")), 1)
        self.assertEqual(catalogo([bib], "itens", "nada"), [])
        bib.remover("itens", item["id"])
        self.assertEqual(bib.itens, [])

    def test_inserir_na_ficha(self):
        ficha = PersonagemGURPS(pontos_iniciais=150)
        basica = biblioteca_basica()
        inserir_na_ficha(ficha, "pericias", basica.pericias[0])
        inserir_na_ficha(ficha, "vantagens", basica.vantagens[0])
        inserir_na_ficha(ficha, "desvantagens", basica.desvantagens[0])
        inserir_na_ficha(ficha, "itens", basica.itens[0])
        self.assertEqual(len(ficha.pericias), 1)
        self.assertEqual(len(ficha.tracos), 2)
        self.assertEqual(len(ficha.inventario), 1)
        with self.assertRaises(ValueError):  # perícia duplicada
            inserir_na_ficha(ficha, "pericias", basica.pericias[0])

    def test_aplicar_pacote_pronto(self):
        ficha = PersonagemGURPS(pontos_iniciais=50)  # orçamento apertado
        pacote = biblioteca_basica().pacotes[0]
        resumo = aplicar_pacote(ficha, pacote)
        self.assertEqual(resumo["pericias"], 3)
        self.assertEqual(resumo["tracos"], 2)
        self.assertEqual(resumo["itens"], 3)
        self.assertEqual(ficha.pontos_iniciais, 50)  # orçamento não muda
        de_novo = aplicar_pacote(ficha, pacote)  # perícias não duplicam
        self.assertEqual(de_novo["pericias"], 0)
        self.assertEqual(len(de_novo["ignoradas"]), 3)

    def test_persistencia_e_basica_nao_volta(self):
        with tempfile.TemporaryDirectory() as pasta:
            repo = RepositorioSessoes(pasta)
            bibliotecas, problemas = repo.listar_bibliotecas()
            self.assertEqual(problemas, [])
            self.assertEqual([b.id for b in bibliotecas], ["biblioteca-basica-ddca"])
            nova = BibliotecaCampanha(nome="Minha campanha")
            repo.salvar_biblioteca_campanha(nova)
            self.assertEqual(len(repo.listar_bibliotecas()[0]), 2)
            lixeira = repo.excluir_biblioteca_campanha("biblioteca-basica-ddca")
            nomes = [b.nome for b in repo.listar_bibliotecas()[0]]
            self.assertNotIn("Biblioteca básica DDCA/GURPS", nomes)  # não volta
            repo.restaurar_biblioteca_campanha(lixeira)
            self.assertEqual(len(repo.listar_bibliotecas()[0]), 2)

    def test_mesa_leva_bibliotecas_ativas(self):
        sessao = Sessao("Mesa DDCA")
        self.assertIsNone(sessao.bibliotecas_ativas)  # mesa antiga: padrão
        doc = intercambio.exportar_mesa(sessao, None, [biblioteca_basica()])
        self.assertEqual([b["id"] for b in doc["bibliotecas"]],
                         ["biblioteca-basica-ddca"])
        lida, _modelos, _previa, bibliotecas = intercambio.ler_mesa_completa(doc)
        self.assertEqual([b.nome for b in bibliotecas],
                         ["Biblioteca básica DDCA/GURPS"])
        sessao.bibliotecas_ativas = []  # desativada nesta mesa: não vai junto
        doc = intercambio.exportar_mesa(sessao, None, [biblioteca_basica()])
        self.assertEqual(doc["bibliotecas"], [])
        # compat: ler_mesa continua devolvendo 3 valores
        self.assertEqual(len(intercambio.ler_mesa(doc)), 3)


class TestRoladorRecolhido(unittest.TestCase):
    def test_recolhido_expande_e_preserva(self):
        import importlib.util
        import os
        import sys
        if not (importlib.util.find_spec("customtkinter") and
                (sys.platform != "linux" or os.environ.get("DISPLAY"))):
            self.skipTest("Requer CustomTkinter e sessão gráfica.")
        from gurps.app import EscudoMestreApp
        with tempfile.TemporaryDirectory() as pasta:
            app = EscudoMestreApp(Path(pasta) / "dados")
            self.addCleanup(app.destroy)

            def settle(ms=300):
                app.after(ms, app.quit); app.mainloop(); app.update()

            settle()
            rolador = app.rolador
            self.assertFalse(rolador.expandido)
            altura_recolhido = rolador.winfo_reqheight()
            rolador.definir_expandido(True)
            settle()
            self.assertTrue(rolador.expandido)
            self.assertGreater(rolador.winfo_reqheight(), altura_recolhido)
            rolador.mod_var.set("2")
            rolador.definir_expandido(False)
            self.assertEqual(rolador.mod_var.get(), "2")  # preserva
            app.mostrar("Bibliotecas")
            settle()
            self.assertEqual(app.pagina, "Bibliotecas")
            self.assertEqual([b.nome for b in app.bibliotecas_ativas()],
                             ["Biblioteca básica DDCA/GURPS"])
            # catálogo no editor insere e pacote aplica
            app.criar_sessao("Westerville", "DDCA")
            from gurps.modelo import PersonagemGURPS
            registro = app.sessao.escudo.adicionar(
                PersonagemGURPS(nome="Agente"), "Jogador", cena=True)
            app._render_tudo()
            rolador.definir_expandido(False)
            app._atalho_rolar()  # Ctrl+Enter expande e rola
            settle(700)  # animação dos dados
            self.assertTrue(rolador.expandido)
            self.assertIn("=", rolador.dados.cget("text"))
            app.editar_ficha(registro.id)
            settle()
            catalogo = app.editor.abrir_catalogo("pericias")
            settle()
            catalogo.inserir()
            settle()
            self.assertEqual(len(app.editor.personagem.pericias), 1)
            pacote = app.editor.abrir_catalogo("pacotes")
            settle()
            pacote.inserir()
            settle()
            self.assertGreaterEqual(len(app.editor.personagem.tracos), 2)
            app.editor.destroy()  # cancelar pediria confirmação modal
            app.editor = None


if __name__ == "__main__":
    unittest.main()
