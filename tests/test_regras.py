"""Regressões do domínio e do JSON. Execute: python -m unittest -v."""
import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gurps.legado import ErroArquivo, RepositorioJSON
from gurps.modelo import (Combate, DANO_ST, DIFICULDADES, Item,
    Pericia, PersonagemGURPS, Traco, avaliar_teste, custo_pericia,
    dano_basico, decimal_finito, inteiro, rolar_3d6)


class RegrasTest(unittest.TestCase):
    def test_personagem_base(self):
        p = PersonagemGURPS()
        self.assertEqual((p.pv, p.pf, p.vontade, p.percepcao), (10, 10, 10, 10))
        self.assertEqual((p.velocidade_basica, p.deslocamento_basico, p.esquiva_base), (5, 5, 8))
        self.assertEqual(p.base_carga, 10)
        self.assertEqual((p.pontos_gastos, p.pontos_restantes), (0, 150))

    def test_custos_e_derivadas(self):
        p = PersonagemGURPS(ST=12, DX=13, IQ=11, HT=12, pv_mod=3, pf_mod=-1,
            vontade_mod=2, percepcao_mod=-1, velocidade_mod=.5, deslocamento_mod=1)
        self.assertEqual((p.pv, p.pf, p.vontade, p.percepcao), (15, 11, 13, 10))
        self.assertEqual((p.velocidade_basica, p.deslocamento_basico, p.esquiva_base), (6.75, 7, 9))
        self.assertEqual(p.custos['Atributos'], 120)
        self.assertEqual(p.custos['Secundárias'], 23)
        self.assertEqual(p.base_carga, 14.4)

    def test_reducoes_dao_pontos(self):
        p = PersonagemGURPS(ST=9, DX=9, IQ=9, HT=9, velocidade_mod=-.25)
        self.assertEqual(p.pontos_gastos, -65)
        self.assertEqual(p.pontos_restantes, 215)

    def test_preserva_ferimentos_quando_maximos_mudam(self):
        p = PersonagemGURPS(pv_atual=6, pf_atual=8)
        p.alterar('ST', 12)
        p.alterar('HT', 11)
        self.assertEqual((p.pv_atual, p.pf_atual), (8, 9))
        p.alterar('pv_mod', -2)
        self.assertEqual((p.pv, p.pv_atual), (10, 6))
        p.alterar('pv_atual', -15)
        p.alterar('pf_atual', -1)
        self.assertEqual((p.pv_atual, p.pf_atual), (-15, -1))
        self.assertEqual(p.pontos_gastos, 26)

    def test_alteracao_invalida_nao_muta_personagem(self):
        p = PersonagemGURPS()
        antes = p.to_dict()
        for campo, valor in [('ST', 0), ('DX', 1.5), ('velocidade_mod', .1),
                             ('pv_atual', 11), ('pf_mod', -10), ('deslocamento_mod', -6)]:
            with self.subTest(campo=campo):
                with self.assertRaises(ValueError): p.alterar(campo, valor)
                self.assertEqual(p.to_dict(), antes)

    def test_tabela_dano_1_a_20_exata(self):
        esperado = [('1d-6','1d-5')]*2 + [('1d-5','1d-4')]*2 + [('1d-4','1d-3')]*2 + [('1d-3','1d-2')]*2
        esperado += [('1d-2','1d-1'), ('1d-2','1d'), ('1d-1','1d+1'), ('1d-1','1d+2'),
                     ('1d','2d-1'), ('1d','2d'), ('1d+1','2d+1'), ('1d+1','2d+2'),
                     ('1d+2','3d-1'), ('1d+2','3d'), ('2d-1','3d+1'), ('2d-1','3d+2')]
        self.assertEqual([dano_basico(st) for st in range(1,21)], esperado)

    def test_dano_acima_de_20_e_patamares(self):
        esperado = {21:('2d','4d-1'), 28:('3d-1','5d+1'), 30:('3d','5d+2'),
                    40:('4d+1','7d-1'), 44:('4d+1','7d-1'), 45:('5d','7d+1'),
                    99:('10d+2','12d+2'), 100:('11d','13d'), 109:('11d','13d'),
                    110:('12d','14d'), 120:('13d','15d'), 200:('21d','23d')}
        for st, dano in esperado.items():
            with self.subTest(st=st): self.assertEqual(dano_basico(st), dano)

    def test_pericias_quatro_dificuldades(self):
        for dif, deslocamento in DIFICULDADES.items():
            for degrau, pontos in enumerate([1, 2, 4, 8, 12, 16, 20, 24]):
                with self.subTest(dificuldade=dif, pontos=pontos):
                    nh = 12 - deslocamento + degrau
                    self.assertEqual(custo_pericia(12, dif, nh), pontos)
                    s = Pericia('Teste', 'DX', dif, pontos)
                    self.assertEqual(s.nh(PersonagemGURPS(DX=12)), nh)
            with self.assertRaises(ValueError): custo_pericia(12, dif, 11-deslocamento)

    def test_pericia_mantem_investimento(self):
        p = PersonagemGURPS(DX=12, IQ=11, vontade_mod=1, percepcao_mod=2)
        s = p.adicionar_pericia('Espada', 'DX', 'Média', 13)
        self.assertEqual(s.pontos, 4)
        p.alterar('DX', 14)
        self.assertEqual((s.nh(p), s.pontos), (15, 4))
        self.assertEqual(p.adicionar_pericia('Meditação', 'Vontade', 'Difícil', 12).pontos, 4)
        self.assertEqual(p.adicionar_pericia('Observação', 'Percepção', 'Média', 13).pontos, 2)
        with self.assertRaises(ValueError): p.adicionar_pericia('ESPADA', 'DX', 'Média', 14)

    def test_tracos_sinais_e_balanco(self):
        p = PersonagemGURPS()
        p.tracos = [Traco('V', 'Vantagem', 15), Traco('Q', 'Qualidade', 1),
                    Traco('D', 'Desvantagem', -10), Traco('P', 'Peculiaridade', -1)]
        self.assertEqual(p.pontos_gastos, 5)
        self.assertEqual(p.pontos_restantes, 145)
        for tipo, custo in [('Vantagem', -1), ('Qualidade', 0), ('Desvantagem', 1), ('Peculiaridade', 0)]:
            with self.assertRaises(ValueError): Traco('Errado', tipo, custo)

    def test_limites_de_carga_e_arredondamento(self):
        p = PersonagemGURPS(deslocamento_mod=2)  # Deslocamento 7
        for peso, nivel, deslocamento, esquiva in [(0,0,7,8),(10,0,7,8),(10.001,1,5,7),
                (20,1,5,7),(20.001,2,4,6),(30,2,4,6),(30.001,3,2,5),
                (60,3,2,5),(60.001,4,1,4),(100,4,1,4),(100.001,4,0,4)]:
            p.inventario = [Item('Carga',peso,0)]
            with self.subTest(peso=peso):
                self.assertEqual((p.nivel_carga,p.deslocamento_efetivo,p.esquiva_efetiva), (nivel,deslocamento,esquiva))
                self.assertEqual(p.sobrecarregado, peso > 100)

    def test_quantidade_item_guardado_e_custo(self):
        p = PersonagemGURPS()
        p.inventario = [Item('Moedas', .1, .1, 3), Item('Arca', 1000, 100, carregado=False)]
        self.assertEqual(p.peso_total, .3)
        self.assertEqual(p.custo_inventario, 100.3)
        self.assertEqual(p.pontos_gastos, 0)

    def test_carga_nunca_reduz_valores_positivos_abaixo_de_um(self):
        p = PersonagemGURPS(velocidade_mod=-4)
        p.inventario = [Item('Peso',100,0)]
        self.assertEqual((p.esquiva_efetiva,p.deslocamento_efetivo), (1,1))
        p.alterar('deslocamento_mod',-1)
        self.assertEqual(p.deslocamento_efetivo,0)

    def test_numeros_invalidos(self):
        for valor in ('', '-', 'abc', 'nan', 'inf', True, None, '1e10000'):
            for func in (inteiro, decimal_finito):
                with self.subTest(valor=valor, func=func):
                    with self.assertRaises(ValueError): func(valor)
        self.assertEqual(decimal_finito('1,25'), 1.25)
        self.assertEqual(inteiro('-2'), -2)
        with self.assertRaises(ValueError): inteiro('2.2')
        with self.assertRaises(ValueError): Item('Pedra',-1,0)
        with self.assertRaises(ValueError): Item('Pedra',1,-1)


class DadosTest(unittest.TestCase):
    def test_casos_limite(self):
        casos = [((1,1,1),-10,'Sucesso Decisivo'), ((1,1,2),0,'Sucesso Decisivo'),
                 ((1,2,2),15,'Sucesso Decisivo'), ((1,2,2),14,'Sucesso'),
                 ((2,2,2),16,'Sucesso Decisivo'), ((2,2,2),15,'Sucesso'),
                 ((5,6,6),15,'Falha Crítica'), ((5,6,6),16,'Fracasso'),
                 ((5,6,6),30,'Fracasso'), ((6,6,6),30,'Falha Crítica'),
                 ((5,5,5),5,'Falha Crítica'), ((5,5,5),6,'Fracasso'),
                 ((5,5,6),16,'Sucesso'), ((3,3,4),10,'Sucesso')]
        for dados, nh, classe in casos:
            with self.subTest(dados=dados,nh=nh):
                r = avaliar_teste(dados,nh)
                self.assertEqual(r.classificacao,classe)
                self.assertEqual(r.margem,nh-sum(dados))

    def test_modificador_altera_limite_de_critico(self):
        self.assertEqual(avaliar_teste((2,2,2),18,-2).classificacao, 'Sucesso Decisivo')
        self.assertEqual(avaliar_teste((2,2,2),18,-3).classificacao, 'Sucesso')
        self.assertEqual(avaliar_teste((5,6,6),16,-1).classificacao, 'Falha Crítica')

    def test_todas_216_combinacoes_nh_10(self):
        contagem = {}
        for dados in itertools.product(range(1,7),repeat=3):
            classe = avaliar_teste(dados,10).classificacao
            contagem[classe] = contagem.get(classe,0)+1
        self.assertEqual(contagem, {'Sucesso Decisivo':4,'Sucesso':104,'Fracasso':104,'Falha Crítica':4})

    def test_rolagem_e_validacao(self):
        r = rolar_3d6(12, -2, random.Random(42))
        self.assertEqual(r.nh_efetivo,10)
        self.assertTrue(all(1<=d<=6 for d in r.dados))
        for dados in [(1,2), (1,2,7), (True,1,2), (1.0,2,3)]:
            with self.assertRaises(ValueError): avaliar_teste(dados,10)


class CombateTest(unittest.TestCase):
    def setUp(self):
        self.a = PersonagemGURPS(nome='A', DX=10, HT=10)
        self.b = PersonagemGURPS(nome='B', DX=12, HT=8)
        self.c = PersonagemGURPS(nome='C', DX=11, HT=13)
        self.d = PersonagemGURPS(nome='D', DX=12, HT=8)
        self.combate = Combate()
        self.combate.importar([self.a,self.b,self.c,self.d])

    def test_ordem_desempate_e_rodadas(self):
        self.assertEqual(self.combate.ordem,[self.c.id,self.b.id,self.d.id,self.a.id])
        for _ in range(4): self.combate.avancar()
        self.assertEqual((self.combate.atual,self.combate.rodada),(self.c.id,2))

    def test_remocao_preserva_vez_e_trata_ultimo(self):
        self.combate.avancar()  # B
        self.combate.remover(self.c.id)
        self.assertEqual(self.combate.atual,self.b.id)
        self.combate.remover(self.b.id)
        self.assertEqual(self.combate.atual,self.d.id)
        self.combate.avancar()  # A, último
        self.combate.remover(self.a.id)
        self.assertEqual((self.combate.atual,self.combate.rodada),(self.d.id,2))
        self.combate.remover(self.d.id)
        self.combate.avancar()
        self.assertEqual((self.combate.atual,self.combate.indice,self.combate.rodada),(None,0,1))


class PersistenciaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'personagens.json'
        self.repo = RepositorioJSON(self.path)
        self.p = PersonagemGURPS(nome='Éowyn — Guardiã', pv_atual=-1)
        self.p.adicionar_pericia('Espada','DX','Média',12)
        self.p.tracos = [Traco('Honestidade','Desvantagem',-10)]
        self.p.inventario = [Item('Poção',.25,10,2,False)]
        self.combate = Combate()
        self.combate.importar([self.p])
        self.combate.avancar()

    def test_arquivo_inexistente(self):
        ps, combate = self.repo.carregar()
        self.assertEqual(ps,[])
        self.assertEqual(combate.ordem,[])

    def test_roundtrip_preserva_modelo_combate_e_unicode(self):
        self.repo.salvar([self.p],self.combate)
        ps, c = RepositorioJSON(self.path).carregar()
        self.assertEqual(ps[0].to_dict(),self.p.to_dict())
        self.assertEqual(c,self.combate)
        self.assertIn('Éowyn',self.path.read_text('utf-8'))

    def test_backup_contem_ultima_versao(self):
        self.repo.salvar([self.p],self.combate)
        antes = self.path.read_bytes()
        self.p.alterar('ST',11)
        self.repo.salvar([self.p],self.combate)
        self.assertEqual(self.path.with_suffix('.json.bak').read_bytes(),antes)
        self.assertNotEqual(self.path.read_bytes(),antes)

    def test_json_corrompido_preservado(self):
        for invalido in ('{quebrado', '[]', '{"versao":2}', '{"versao":1,"personagens":[{"ST":0}]}',
                        '{"versao":1,"personagens":[{"velocidade_mod":NaN}]}'):
            self.path.write_text(invalido)
            repo = RepositorioJSON(self.path)
            with self.assertRaises(ErroArquivo): repo.carregar()
            with self.assertRaises(ErroArquivo): repo.salvar([],Combate())
            self.assertEqual(self.path.read_text(),invalido)

    def test_ids_duplicados_referencias_e_tipos_invalidos(self):
        valid = self.p.to_dict()
        for dados in [
            {'versao':1,'personagens':[valid,valid]},
            {'versao':1,'personagens':[valid],'combate':{'ordem':['ausente']}},
            {'versao':1,'personagens':[dict(valid, pericias=[{'nome':'Inválida','atributo':'DX','dificuldade':'Fácil','pontos':3}])]},
            {'versao':True,'personagens':[]},
            {'versao':1,'personagens':[dict(valid, inventario=None)]},
            {'versao':1,'personagens':[],'combate':{'ordem':[],'indice':1}},
        ]:
            self.path.write_text(json.dumps(dados))
            with self.assertRaises(ErroArquivo): RepositorioJSON(self.path).carregar()

    def test_detecta_modificacao_externa(self):
        self.repo.salvar([self.p],self.combate)
        outro = RepositorioJSON(self.path)
        ps, c = outro.carregar()
        ps[0].alterar('nome','Alterado em outro processo')
        outro.salvar(ps,c)
        bruto = self.path.read_bytes()
        with self.assertRaises(ErroArquivo): self.repo.salvar([],Combate())
        self.assertEqual(self.path.read_bytes(),bruto)

    def test_falha_no_replace_preserva_original_e_limpa_temporario(self):
        self.repo.salvar([self.p],self.combate)
        antes = self.path.read_bytes()
        with patch('gurps.legado.os.replace',side_effect=OSError('Disco indisponível')):
            with self.assertRaises(ErroArquivo): self.repo.salvar([],Combate())
        self.assertEqual(self.path.read_bytes(),antes)
        self.assertFalse(list(self.path.parent.glob('*.tmp')))


if __name__ == '__main__':
    unittest.main()
