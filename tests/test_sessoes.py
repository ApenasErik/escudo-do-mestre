"""Isolamento, modelos, combate dinâmico e compatibilidade de arquivos."""
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gurps.modelo import Combate, Item, Pericia, PersonagemGURPS, Traco
from gurps.sessoes import (BibliotecaInimigos, EscudoSessao, PersonagemSessao, Sessao,
                           copiar_ficha, id_seguro)
from gurps.armazenamento import DocumentoJSON, ErroArquivo, RepositorioSessoes
from gurps.legado import RepositorioJSON


class DescricoesTest(unittest.TestCase):
    def test_roundtrip_descricoes_multilinha(self):
        p = PersonagemGURPS()
        p.adicionar_pericia('Espada', 'DX', 'Média', 12, 'Ataques precisos.\nCondição: arma pronta.')
        p.tracos = [Traco('Código de honra', 'Desvantagem', -10, descricao='Não abandona aliados.\nNão ataca rendidos.')]
        copia = PersonagemGURPS.from_dict(p.to_dict())
        self.assertEqual(copia.to_dict(), p.to_dict())
        self.assertIn('\n', copia.pericias[0].descricao)

    def test_ficha_v1_sem_descricao_continua_valida(self):
        p = PersonagemGURPS()
        p.adicionar_pericia('Furtividade', 'DX', 'Média', 10)
        p.tracos = [Traco('Curioso', 'Desvantagem', -5)]
        dados = p.to_dict()
        dados['pericias'][0].pop('descricao')
        dados['tracos'][0].pop('descricao')
        copia = PersonagemGURPS.from_dict(dados)
        self.assertEqual(copia.pericias[0].descricao, '')
        self.assertEqual(copia.tracos[0].descricao, '')

    def test_descricao_invalida_rejeitada(self):
        for valor in (None, 123, 'a'*20001):
            with self.subTest(valor=type(valor)):
                with self.assertRaises(ValueError):
                    Pericia('P', 'IQ', 'Difícil', 4, descricao=valor)
                with self.assertRaises(ValueError):
                    Traco('D', 'Desvantagem', -5, descricao=valor)


class SessaoTest(unittest.TestCase):
    def setUp(self):
        self.s = Sessao('A cripta', 'Campanha da Serra')
        self.p = self.s.escudo.adicionar(PersonagemGURPS(nome='Ari', DX=12, HT=12), cena=True)
        self.q = self.s.escudo.adicionar(PersonagemGURPS(nome='Bia', DX=13, HT=11), cena=True)

    def test_hierarquia_roundtrip(self):
        dados = self.s.to_dict()
        self.assertIn('personagens', dados['escudo'])
        self.assertNotIn('personagens', {k:v for k,v in dados.items() if k!='escudo'})
        self.assertEqual(Sessao.from_dict(dados).to_dict(), dados)

    def test_recusa_versoes_e_caminhos_invalidos(self):
        for versao in (1, 4, True, '2'):
            with self.assertRaises(ValueError): Sessao.from_dict(dict(self.s.to_dict(), versao=versao))
        for ident in ('../../fora', '../sessoes', '', 'qualquer'):
            with self.assertRaises(ValueError): id_seguro(ident)

    def test_copia_de_ficha_nao_compartilha_estado(self):
        original = PersonagemGURPS()
        original.inventario = [Item('Corda', 2, 10)]
        registro = self.s.escudo.adicionar(original)
        registro.ficha.inventario[0].quantidade = 3
        registro.ficha.alterar('pv_atual', 2)
        self.assertEqual(original.inventario[0].quantidade, 1)
        self.assertEqual(original.pv_atual, 10)

    def test_cena_e_elenco_sao_distintos(self):
        self.s.escudo.sair(self.p.id)
        self.assertNotIn(self.p.id, self.s.escudo.em_cena)
        self.assertIs(self.s.escudo.obter(self.p.id), self.p)
        self.s.escudo.entrar(self.p.id)
        self.s.escudo.entrar(self.p.id)
        self.assertEqual(self.s.escudo.em_cena.count(self.p.id), 1)

    def test_combate_ordem_e_pausa_preserva_tudo(self):
        e = self.s.escudo
        e.alternar_combate()
        self.assertEqual(e.combate.ordem, [self.q.id, self.p.id])  # mesma velocidade, DX maior primeiro
        e.proximo_turno()
        self.p.ficha.alterar('pv_atual', 3)
        self.p.estado = 'Atordoado'
        turno = asdict(e.combate)
        e.alternar_combate()
        with self.assertRaises(ValueError): e.proximo_turno()
        e.alternar_combate()
        self.assertEqual(asdict(e.combate), turno)
        self.assertEqual((self.p.ficha.pv_atual,self.p.estado), (3,'Atordoado'))

    def test_combate_sem_cena_e_ultimo_removido(self):
        e = EscudoSessao()
        with self.assertRaises(ValueError): e.alternar_combate()
        r = e.adicionar(PersonagemGURPS(), cena=True)
        e.alternar_combate()
        e.sair(r.id)
        e.validar()
        e.proximo_turno()
        self.assertIsNone(e.combate.atual)
        self.assertEqual(e.combate.rodada, 1)

    def test_entrada_mais_rapida_nao_rouba_turno(self):
        e = self.s.escudo
        e.alternar_combate()
        e.proximo_turno()
        atual, rodada = e.combate.atual, e.combate.rodada
        novo = e.adicionar(PersonagemGURPS(nome='Rápido', DX=18, HT=18), 'Inimigo', cena=True)
        self.assertEqual(e.combate.ordem[0], novo.id)
        self.assertEqual((e.combate.atual,e.combate.rodada), (atual,rodada))
        e.validar()

    def test_reordenar_preserva_ator_apos_edicao(self):
        e = self.s.escudo
        e.alternar_combate()
        atual = e.combate.atual
        p = copiar_ficha(self.p.ficha)
        p.alterar('DX', 20)
        e.atualizar_ficha(p)
        e.reordenar()
        self.assertEqual(e.combate.atual, atual)
        self.assertEqual(e.combate.ordem[0], p.id)

    def test_duplicar_sessao_isola_e_remapeia_ids(self):
        self.s.escudo.alternar_combate()
        self.s.escudo.proximo_turno()
        self.p.ficha.adicionar_pericia('Espada','DX','Média',13, 'Texto original')
        copia = self.s.duplicar('A cripta — sessão seguinte')
        self.assertNotEqual(copia.id, self.s.id)
        self.assertTrue(set(copia.escudo.em_cena).isdisjoint(self.s.escudo.em_cena))
        self.assertEqual(copia.escudo.combate.indice, self.s.escudo.combate.indice)
        copia.escudo.personagens[0].ficha.pericias[0].descricao = 'Outro texto'
        self.assertEqual(self.p.ficha.pericias[0].descricao, 'Texto original')
        copia.escudo.validar()

    def test_referencias_invalidas_sao_rejeitadas(self):
        for adulterar in ('cena','combate','duplicado','status','historico'):
            dados = self.s.to_dict()
            if adulterar=='cena': dados['escudo']['em_cena'].append('inexistente')
            if adulterar=='combate': dados['escudo']['modo_combate']=True
            if adulterar=='duplicado': dados['escudo']['personagens'].append(dados['escudo']['personagens'][0])
            if adulterar=='status': dados['escudo']['personagens'][0]['estado']='errado'
            if adulterar=='historico': dados['escudo']['historico']=[123]
            with self.subTest(caso=adulterar):
                with self.assertRaises(ValueError): Sessao.from_dict(dados)

    def test_historico_limitado_e_isolado(self):
        for n in range(110): self.s.escudo.registrar_rolagem(f'Teste {n}')
        self.assertEqual(len(self.s.escudo.historico),100)
        self.assertEqual(self.s.escudo.historico[0],'Teste 109')
        outra = Sessao()
        self.assertEqual(outra.escudo.historico,[])


class ModelosTest(unittest.TestCase):
    def setUp(self):
        self.b = BibliotecaInimigos()
        p = PersonagemGURPS(nome='Goblin', tipo='NPC', pv_atual=3)
        p.adicionar_pericia('Lança','DX','Média',12, 'Guarda o corredor.')
        p.tracos=[Traco('Covardia','Desvantagem',-10,descricao='Evita enfrentar grupos.')]
        p.inventario=[Item('Lança',2,40)]
        self.modelo = self.b.adicionar(p, 'Sentinela comum.')
        self.s = Sessao()

    def test_instancias_sao_copias_profundas_com_ids_novos(self):
        a,b = self.b.instanciar(self.modelo.id,self.s,2)
        self.assertEqual((a.ficha.nome,b.ficha.nome),('Goblin #1','Goblin #2'))
        self.assertEqual(a.ficha.pv_atual,a.ficha.pv)
        self.assertEqual(a.equipe,'Inimigo')
        self.assertNotEqual(a.id,b.id)
        self.assertNotEqual(a.ficha.pericias[0].id,b.ficha.pericias[0].id)
        a.ficha.pericias[0].descricao='Alterada'
        a.ficha.inventario[0].peso=100
        a.ficha.alterar('pv_atual',-2)
        self.assertNotEqual(b.ficha.pericias[0].descricao,a.ficha.pericias[0].descricao)
        self.assertEqual(self.modelo.ficha.inventario[0].peso,2)
        self.assertEqual(self.modelo.ficha.pv_atual,10)
        self.assertEqual(set(self.s.escudo.em_cena),{a.id,b.id})

    def test_mesmo_modelo_em_duas_sessoes(self):
        a = self.b.instanciar(self.modelo.id,self.s)[0]
        outra = Sessao()
        b = self.b.instanciar(self.modelo.id,outra)[0]
        a.estado='Morto'
        a.ficha.alterar('pv_atual',-40)
        self.assertEqual((b.estado,b.ficha.pv_atual),('Pronto',10))
        self.assertEqual(outra.escudo.em_cena,[b.id])

    def test_editar_excluir_modelo_nao_altera_instancias(self):
        a = self.b.instanciar(self.modelo.id,self.s)[0]
        self.modelo.ficha.alterar('ST',20)
        self.assertEqual(a.ficha.ST,10)
        self.b.modelos=[]
        self.s.escudo.validar()
        self.assertEqual(self.s.escudo.obter(a.id).ficha.nome,'Goblin #1')

    def test_quantidade_invalida_nao_modifica_sessao(self):
        antes=self.s.to_dict()
        for n in (0,-1,101,1.5,'abc',True):
            with self.assertRaises(ValueError): self.b.instanciar(self.modelo.id,self.s,n)
            self.assertEqual(self.s.to_dict(),antes)

    def test_numeracao_continua_apos_sair_da_cena(self):
        a,b = self.b.instanciar(self.modelo.id,self.s,2)
        self.s.escudo.sair(a.id)
        c = self.b.instanciar(self.modelo.id,self.s)[0]
        self.assertEqual(c.ficha.nome,'Goblin #3')

    def test_injecao_em_combate_preserva_turno_e_mistura_equipes(self):
        p=self.s.escudo.adicionar(PersonagemGURPS(nome='Herói'),cena=True)
        self.s.escudo.alternar_combate()
        self.modelo.ficha.alterar('DX',20)
        inimigos=self.b.instanciar(self.modelo.id,self.s,3)
        self.assertEqual(self.s.escudo.combate.atual,p.id)
        self.assertEqual(len(self.s.escudo.combate.ordem),4)
        self.assertEqual(self.s.escudo.combate.ordem[:3],[i.id for i in inimigos])


class ArquivosSessoesTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.repo=RepositorioSessoes(self.root/'dados')
        self.a=self.repo.criar(Sessao('A','Campanha 1'))
        self.b=self.repo.criar(Sessao('B','Campanha 2'))

    def test_salvar_uma_sessao_nao_toca_na_outra(self):
        path_b=self.repo.caminho(self.b.id)
        bruto,mtime=path_b.read_bytes(),path_b.stat().st_mtime_ns
        self.a.escudo.adicionar(PersonagemGURPS(nome='Ari'),cena=True)
        self.repo.salvar(self.a)
        self.assertEqual((path_b.read_bytes(),path_b.stat().st_mtime_ns),(bruto,mtime))
        self.assertEqual(self.repo.abrir(self.b.id).escudo.personagens,[])

    def test_biblioteca_separada_das_sessoes(self):
        biblioteca=self.repo.carregar_biblioteca()
        biblioteca.adicionar(PersonagemGURPS(nome='Ogro',ST=20))
        self.repo.salvar_biblioteca(biblioteca)
        nova=RepositorioSessoes(self.root/'dados')
        self.assertEqual(nova.carregar_biblioteca().modelos[0].ficha.ST,20)
        self.assertEqual(nova.abrir(self.a.id).escudo.personagens,[])

    def test_roundtrip_cena_combate_descricoes_status(self):
        p=PersonagemGURPS(nome='Ari')
        p.adicionar_pericia('Espada','DX','Média',12,'Descrição detalhada')
        r=self.a.escudo.adicionar(p,cena=True)
        r.estado='Ferido'
        self.a.escudo.alternar_combate()
        self.a.escudo.proximo_turno()
        self.a.escudo.registrar_rolagem('Registro 3d6')
        self.repo.salvar(self.a)
        self.assertEqual(RepositorioSessoes(self.root/'dados').abrir(self.a.id).to_dict(),self.a.to_dict())

    def test_catalogo_tolera_sessao_corrompida(self):
        self.repo.caminho(self.a.id).write_text('{quebrado')
        lista,problemas=self.repo.listar()
        self.assertEqual([s['id'] for s in lista],[self.b.id])
        self.assertEqual(len(problemas),1)
        self.assertEqual(self.repo.caminho(self.a.id).read_text(),'{quebrado')

    def test_backup_e_falha_atomica(self):
        path=self.repo.caminho(self.a.id)
        antes=path.read_bytes()
        self.a.nome='Renomeada'
        self.repo.salvar(self.a)
        self.assertEqual(path.with_suffix('.json.bak').read_bytes(),antes)
        depois=path.read_bytes()
        with patch('gurps.legado.os.replace',side_effect=OSError('Disco indisponível')):
            with self.assertRaises(ErroArquivo): self.repo.salvar(self.a)
        self.assertEqual(path.read_bytes(),depois)

    def test_conflito_externo_e_reabrir(self):
        outra=RepositorioSessoes(self.root/'dados')
        externo=outra.abrir(self.a.id)
        externo.nome='Editada fora'
        outra.salvar(externo)
        with self.assertRaises(ErroArquivo): self.repo.salvar(self.a)
        atual=self.repo.abrir(self.a.id)
        self.assertEqual(atual.nome,'Editada fora')
        self.repo.salvar(atual)

    def test_importar_v1_preserva_origem_e_estado(self):
        path=self.root/'personagens_antigos.json'
        p=PersonagemGURPS(nome='Veterana',pv_atual=-2)
        p.adicionar_pericia('Espada','DX','Média',12)
        combate=Combate();combate.importar([p]);combate.avancar()
        RepositorioJSON(path).salvar([p],combate)
        bruto=path.read_bytes()
        nova=self.repo.importar_v1(path,'Migração','Antiga')
        self.assertEqual(path.read_bytes(),bruto)
        self.assertEqual(nova.escudo.personagens[0].ficha.pv_atual,-2)
        self.assertEqual(nova.escudo.combate.rodada,2)
        self.assertTrue(nova.escudo.modo_combate)
        self.assertEqual(self.repo.abrir(nova.id).to_dict(),nova.to_dict())

    def test_importar_exportar_v2_nao_sobrescreve(self):
        self.a.escudo.adicionar(PersonagemGURPS(),cena=True)
        path=self.root/'exportada.json'
        self.repo.exportar(self.a,path)
        nova=self.repo.importar_v2(path)
        self.assertNotEqual(nova.id,self.a.id)
        self.assertNotEqual(nova.escudo.em_cena,self.a.escudo.em_cena)
        self.assertEqual(len(self.repo.listar()[0]),3)

    def test_biblioteca_corrompida_nao_bloqueia_sessoes(self):
        path=self.repo.biblioteca_documento.caminho
        path.parent.mkdir(parents=True)
        path.write_text('{ruim')
        with self.assertRaises(ErroArquivo): self.repo.carregar_biblioteca()
        self.assertEqual(self.repo.abrir(self.a.id).nome,'A')
        with self.assertRaises(ErroArquivo): self.repo.salvar_biblioteca(BibliotecaInimigos())
        self.assertEqual(path.read_text(),'{ruim')

    def test_identidade_da_pasta_deve_bater(self):
        self.repo.caminho(self.a.id).write_text(json.dumps(self.b.to_dict()))
        with self.assertRaises(ErroArquivo): self.repo.abrir(self.a.id)
        self.assertEqual(len(self.repo.listar()[1]),1)


if __name__=='__main__':
    unittest.main()
