"""Edição Jogador 1.0.0: fichas próprias, sem páginas/dados do mestre.

Cobre armazenamento separado, compatibilidade de fichas nos dois sentidos,
importação de mesa completa extraindo/oferecendo fichas e o fluxo GUI
(criar pela etapa de pontos, editor, PV/PF, rolador 3d6, excluir/desfazer,
navegação larga/estreita e Sobre).
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


def _destruir(app):
    try:
        app.destroy()
    except Exception:
        pass


def _ficha(nome='Lia', **kw):
    from gurps.modelo import PersonagemGURPS
    return PersonagemGURPS(nome=nome, **kw)


class JogadorDadosTest(unittest.TestCase):
    def test_versao_e_nome_da_edicao(self):
        from gurps import __version__, __version_jogador__
        from gurps.marca import NOME_JOGADOR, VERSAO_JOGADOR
        self.assertEqual(__version__, '3.2.0')  # completa intacta
        self.assertEqual(__version_jogador__, '1.0.0')
        self.assertEqual(VERSAO_JOGADOR, '1.0.0')
        self.assertEqual(NOME_JOGADOR, 'Escudo do Mestre — Jogador')

    def test_pasta_propria_separada_da_completa(self):
        from gurps import caminhos
        fonte = caminhos.pasta_dados_jogador_padrao()
        self.assertEqual(fonte.name, 'dados-jogador')
        self.assertNotEqual(fonte, caminhos.pasta_dados_padrao())
        with patch.object(caminhos.sys, 'frozen', True, create=True), \
                patch.dict(os.environ, {'APPDATA': '/tmp/appdata-teste'}):
            instalado = caminhos.pasta_dados_jogador_padrao()
        self.assertEqual(
            instalado,
            Path('/tmp/appdata-teste') / 'Escudo do Mestre — Jogador'
            / 'dados-jogador')

    def test_repositorio_roundtrip_sem_mesas_nem_inimigos(self):
        from gurps.jogador import RepositorioJogador
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / 'dados-jogador'
            repo = RepositorioJogador(raiz)
            colecao = repo.carregar()
            colecao.fichas.append(_ficha(pontos_iniciais=200))
            colecao.registrar_teste('registro de teste')
            repo.salvar(colecao)
            relida = RepositorioJogador(raiz).carregar()
            self.assertEqual([f.nome for f in relida.fichas], ['Lia'])
            self.assertEqual(relida.fichas[0].pontos_iniciais, 200)
            self.assertEqual(relida.historico_testes, ['registro de teste'])
            arquivos = {str(p.relative_to(raiz))
                        for p in raiz.rglob('*') if p.is_file()}
            self.assertEqual(arquivos, {'fichas.json'})  # nada do mestre
            bibliotecas, problemas = repo.listar_bibliotecas()
            self.assertEqual(problemas, [])
            self.assertTrue(bibliotecas)  # básica semeada na pasta própria
            self.assertFalse((raiz / 'sessoes').exists())
            self.assertFalse((raiz / 'biblioteca').exists())

    def test_arquivo_corrompido_preservado_e_bloqueado(self):
        from gurps.armazenamento import ErroArquivo
        from gurps.jogador import ColecaoJogador, RepositorioJogador
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / 'dados-jogador'
            raiz.mkdir(parents=True)
            (raiz / 'fichas.json').write_text('{quebrado', encoding='utf-8')
            repo = RepositorioJogador(raiz)
            with self.assertRaises(ErroArquivo):
                repo.carregar()
            with self.assertRaises(ErroArquivo):
                repo.salvar(ColecaoJogador([_ficha()]))
            self.assertEqual((raiz / 'fichas.json').read_text(encoding='utf-8'),
                             '{quebrado')

    def test_colecao_recusa_ids_duplicados(self):
        from gurps.jogador import ColecaoJogador
        ficha = _ficha()
        with self.assertRaises(ValueError):
            ColecaoJogador([ficha, _ficha('Outra', id=ficha.id)])


class JogadorCompatibilidadeTest(unittest.TestCase):
    def _mesa(self):
        from gurps.bibliotecas import BibliotecaCampanha
        from gurps.sessoes import Sessao
        sessao = Sessao('Mesa do mestre', 'Campanha X')
        sessao.escudo.adicionar(_ficha('Heroína'), 'Jogador')
        sessao.escudo.adicionar(_ficha('Vilão', tipo='NPC'), 'Inimigo')
        biblioteca = BibliotecaCampanha(nome='Catálogo da campanha')
        sessao.bibliotecas_ativas = [biblioteca.id]
        return sessao, biblioteca

    def test_ficha_exportada_nos_dois_sentidos(self):
        from gurps import intercambio
        original = _ficha(pontos_iniciais=175, ST=12)
        for origem in ('jogador', 'sessao', 'biblioteca'):
            (lida,) = intercambio.ler_documento(json.dumps(
                intercambio.exportar_ficha(original, origem)))
            self.assertEqual(lida.to_dict(), original.to_dict(), origem)
        fichas, bibliotecas, _ = intercambio.ler_fichas_e_bibliotecas(
            json.dumps(intercambio.exportar_pacote([original], 'jogador')))
        self.assertEqual([f.nome for f in fichas], ['Lia'])
        self.assertEqual(bibliotecas, [])

    def test_importar_mesa_completa_extrai_elenco_e_bibliotecas(self):
        from gurps import intercambio
        sessao, biblioteca = self._mesa()
        documento = json.dumps(
            intercambio.exportar_mesa(sessao, None, [biblioteca]))
        fichas, bibliotecas, origem = \
            intercambio.ler_fichas_e_bibliotecas(documento)
        self.assertEqual([f.nome for f in fichas], ['Heroína', 'Vilão'])
        self.assertEqual([b.nome for b in bibliotecas],
                         ['Catálogo da campanha'])
        self.assertIn('Mesa do mestre', origem)
        # A completa também extrai fichas do envelope da mesa.
        self.assertEqual(
            [f.nome for f in intercambio.ler_documento(documento)],
            ['Heroína', 'Vilão'])

    def test_mesa_sem_elenco_oferece_fichas_modelo(self):
        from gurps import intercambio
        from gurps.sessoes import BibliotecaInimigos, Sessao
        modelos = BibliotecaInimigos()
        modelos.adicionar(_ficha('Modelo', tipo='NPC'))
        documento = intercambio.exportar_mesa(Sessao('Vazia'), modelos)
        # Sem referência do elenco, nenhum modelo vai no envelope; com
        # elenco vazio e modelos presentes, eles são a oferta.
        documento['modelos'] = [m.to_dict() if hasattr(m, 'to_dict') else
                                {'id': m.id, 'descricao': m.descricao,
                                 'ficha': m.ficha.to_dict()}
                                for m in modelos.modelos]
        fichas, _, _ = intercambio.ler_fichas_e_bibliotecas(
            json.dumps(documento))
        self.assertEqual([f.nome for f in fichas], ['Modelo'])


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e sessão gráfica.')
class JogadorGuiTest(unittest.TestCase):
    def _settle(self, app, ms=250):
        app.after(ms, app.quit)
        app.mainloop()
        app.update()

    def _textos(self, widget):
        textos = []
        try:
            texto = widget.cget('text')
        except Exception:
            texto = ''
        if texto:
            textos.append(str(texto))
        for filho in widget.winfo_children():
            textos += self._textos(filho)
        return textos

    def test_fluxo_completo_do_jogador(self):
        from gurps import intercambio
        from gurps.app import EscudoMestreApp
        from gurps.bibliotecas import BibliotecaCampanha
        from gurps.modelo import avaliar_teste
        from gurps.sessoes import Sessao
        with tempfile.TemporaryDirectory() as tmp:
            # Mesa da versão completa ao lado: o Jogador não pode tocá-la.
            completa = EscudoMestreApp(Path(tmp) / 'dados')
            self.addCleanup(lambda: _destruir(completa))
            with patch('tkinter.messagebox.askyesno', return_value=True):
                self.assertTrue(completa.criar_sessao('Mesa intocada'))
            mesa_arquivo = next((Path(tmp) / 'dados').rglob('sessao.json'))
            mesa_bytes = mesa_arquivo.read_bytes()
            completa.destroy()

            dados = Path(tmp) / 'dados-jogador'
            with patch('tkinter.messagebox.askyesno', return_value=True), \
                    patch('tkinter.messagebox.askyesnocancel',
                          return_value=False), \
                    patch('tkinter.messagebox.showerror',
                          side_effect=AssertionError):
                app = EscudoMestreApp(dados, edicao='jogador')
                self.addCleanup(lambda: _destruir(app))
                self._settle(app)
                # Navegação: só as quatro páginas do jogador.
                self.assertEqual(list(app.paginas),
                                 ['Minhas fichas', 'Bibliotecas', 'Testes',
                                  'Sobre'])
                self.assertEqual(list(app.nav), list(app.paginas))
                self.assertEqual(list(app.nav_inferior_itens),
                                 [*app.paginas, 'Mais'])
                for pagina_mestre in ('Sessões', 'Escudo da Sessão',
                                      'Personagens', 'Biblioteca de Inimigos'):
                    self.assertNotIn(pagina_mestre, app.paginas)
                    app.mostrar(pagina_mestre)
                    self.assertEqual(app.pagina, 'Minhas fichas')
                self.assertIn('Jogador', app.title())
                self.assertIn('1.0.0', app.title())
                self.assertIsNone(app.biblioteca)  # sem inimigos
                self.assertIsNone(app.criar_sessao('Não pode'))
                self.assertIsNone(app.exportar())

                # Criar pela etapa de pontos + editor completo.
                etapa = app.nova_ficha()
                self._settle(app)
                etapa.confirmar()
                self._settle(app)
                editor = app.editor
                self.assertTrue(editor.jogador)
                self.assertEqual(list(editor.tipo_menu.cget('values')),
                                 ['Personagem'])  # sem NPC
                editor.nome_var.set('Lia, a Exploradora')
                editor.editores['DX'].var.set('13')
                self.assertTrue(editor.salvar())
                self._settle(app)
                self.assertEqual([f.nome for f in app.fichas],
                                 ['Lia, a Exploradora'])
                self.assertEqual(app.fichas[0].tipo, 'Personagem')
                self.assertEqual(app.fichas[0].pontos_iniciais, 150)
                ficha_id = app.fichas[0].id

                # Catálogo das bibliotecas dentro do editor.
                app.editar_ficha(ficha_id)
                self._settle(app)
                catalogo = app.editor.abrir_catalogo('itens')
                self._settle(app)
                self.assertTrue(catalogo.winfo_exists())
                catalogo.destroy()
                with patch('tkinter.messagebox.askyesno', return_value=True):
                    app.editor.cancelar()
                self._settle(app)

                # PV/PF e rolador 3d6 na página Testes.
                app.mostrar('Testes')
                self._settle(app)
                app.editores_vitais[ficha_id]['pv_atual'].var.set('7')
                app.editores_vitais[ficha_id]['pf_atual'].var.set('8')
                self.assertEqual((app.fichas[0].pv_atual,
                                  app.fichas[0].pf_atual), (7, 8))
                app.testar_ficha(ficha_id)
                self._settle(app)
                rolador = app.rolador
                self.assertTrue(rolador.expandido)
                self.assertIn('Lia', rolador.pessoa.get())
                with patch('gurps.hub.rolar_3d6',
                           side_effect=lambda nh, mod:
                           avaliar_teste((2, 3, 4), nh, mod)):
                    rolador.rolar()
                self._settle(app, 500)
                self.assertEqual(len(app.historico_testes), 1)
                self.assertIn('Lia', app.historico_testes[0])

                # Duplicar, excluir e desfazer.
                copia = app.duplicar_ficha(ficha_id)
                self.assertEqual(len(app.fichas), 2)
                self.assertTrue(app.excluir_ficha(copia.id))
                self.assertEqual(len(app.fichas), 1)
                app.mostrar('Minhas fichas')
                self.assertTrue(app.desfazer())
                self.assertEqual(len(app.fichas), 2)
                self.assertTrue(app.excluir_ficha(copia.id))

                # Exportar pacote: abre na completa (ler_documento).
                pacote = Path(tmp) / 'minhas-fichas.json'
                app.exportar_pacote_jogador(pacote)
                exportadas = intercambio.ler_documento(
                    pacote.read_text(encoding='utf-8'))
                self.assertEqual([f.nome for f in exportadas],
                                 ['Lia, a Exploradora'])

                # Importar mesa completa: oferece fichas, NPC desmarcado,
                # biblioteca ligada acompanha, mesa não entra.
                sessao = Sessao('Mesa importada')
                sessao.escudo.adicionar(_ficha('Heroína'), 'Jogador')
                sessao.escudo.adicionar(_ficha('Vilão', tipo='NPC'), 'Inimigo')
                biblioteca = BibliotecaCampanha(nome='Catálogo importado')
                sessao.bibliotecas_ativas = [biblioteca.id]
                arquivo_mesa = Path(tmp) / 'mesa.json'
                arquivo_mesa.write_text(json.dumps(intercambio.exportar_mesa(
                    sessao, None, [biblioteca])), encoding='utf-8')
                dialogo = app.importar_fichas_jogador(arquivo_mesa)
                self._settle(app)
                marcadas = {ficha.nome: var.get()
                            for var, ficha in dialogo.selecoes.values()}
                self.assertEqual(marcadas, {'Heroína': True, 'Vilão': False})
                dialogo.confirmar()
                self._settle(app)
                self.assertEqual([f.nome for f in app.fichas],
                                 ['Lia, a Exploradora', 'Heroína'])
                self.assertIn('Catálogo importado',
                              [b.nome for b in app.bibliotecas])
                self.assertIsNone(app.sessao)

                # Sobre: crédito, licença e versão da edição.
                app.mostrar('Sobre')
                self._settle(app)
                textos = ' '.join(self._textos(app.paginas['Sobre']))
                for trecho in ('Escudo do Mestre — Jogador', '1.0.0',
                               'Apenas Erik', 'Apache-2.0', 'dados-jogador'):
                    self.assertIn(trecho, textos)
                for proibido in ('Biblioteca de inimigos e bibliotecas',
                                 'ordem de turnos'):
                    self.assertNotIn(proibido, textos)

                # Estreito: navegação inferior com as 4 páginas + Mais.
                app.geometry('480x800')
                self._settle(app, 450)
                self.assertTrue(app.nav_inferior.winfo_ismapped())
                app.nav_inferior_itens['Testes'][3].event_generate('<Button-1>')
                self._settle(app)
                self.assertEqual(app.pagina, 'Testes')

                self.assertTrue(app.salvar())
                app.destroy()

            # Persistiu só na pasta do jogador; mesa completa intacta.
            self.assertEqual(mesa_arquivo.read_bytes(), mesa_bytes)
            arquivos = {str(p.relative_to(dados))
                        for p in dados.rglob('*') if p.is_file()}
            self.assertIn('fichas.json', arquivos)
            self.assertFalse(any('sessao' in a or 'inimigos' in a
                                 for a in arquivos))
            app2 = EscudoMestreApp(dados, edicao='jogador')
            self.addCleanup(lambda: _destruir(app2))
            self._settle(app2)
            self.assertEqual([f.nome for f in app2.fichas],
                             ['Lia, a Exploradora', 'Heroína'])
            self.assertEqual(app2.fichas[0].pv_atual, 7)
            self.assertEqual(len(app2.historico_testes), 1)
            app2.destroy()


if __name__ == '__main__':
    unittest.main()
