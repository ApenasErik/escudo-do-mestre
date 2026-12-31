"""Casos de regra e regressões: equipamentos, dano, estado e isolamento."""
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

from gurps.modelo import PersonagemGURPS, Item
from gurps.equipamentos import (Arma, Armadura, PerfilAtaque, Protecao, ler_dados,
    expressao_st, rolar_dano, camadas_protecao)
from gurps.resolucao import ResolucaoAtaque, calcular_dano, defesas_disponiveis, avaliar_defesa
from gurps.sessoes import Sessao, BibliotecaInimigos, copiar_ficha
from gurps.armazenamento import RepositorioSessoes


class EquipamentosTest(unittest.TestCase):
    def test_dano_depende_st_e_modificador(self):
        self.assertEqual(expressao_st('GeB+1',10),'1d+1')
        self.assertEqual(expressao_st('GdP-1',13),'1d-1')
        self.assertEqual(expressao_st('GeB+2',20),'3d+4')
        self.assertEqual(expressao_st('GeB',25),'5d-1')
        for invalido in ('GeB*2','GdP+', '__import__("os")','4','1d'):
            with self.assertRaises(ValueError):expressao_st(invalido,10)

    def test_arma_fogo_independe_st(self):
        a=Arma(categoria='Arma de fogo',perfis=[PerfilAtaque(dano='3d6-1',tipo_dano='pi')],acc=3,cdt=3,rcl=2)
        self.assertEqual(a.expressao(a.perfis[0],1),a.expressao(a.perfis[0],100))
        self.assertEqual(a.expressao(a.perfis[0],50),'3d-1')
        self.assertIsNone(a.perfis[0].aparar_mod)
        with self.assertRaises(ValueError):Arma(categoria='Arma de fogo')

    def test_gramatica_e_minimo_dano(self):
        self.assertEqual(ler_dados('2d6+1x3'),(2,1,3))
        class Um:
            def randint(self,*_):return 1
        self.assertEqual(rolar_dano('1d-6','cr',Um())[1],0)
        self.assertEqual(rolar_dano('1d-6','pi-',Um())[1],1)
        self.assertEqual(rolar_dano('2d+1x3','cr',Um())[1],9)
        for valor in ('0d','1d8','nan','-1d','100000000d','2d+1;print(1)'):
            with self.assertRaises(ValueError):ler_dados(valor)

    def test_peso_unico_por_peca_e_nao_por_local_perfil(self):
        p=PersonagemGURPS()
        p.armas=[Arma(peso=1.5,perfis=[PerfilAtaque(),PerfilAtaque(nome='Ponta',dano='GdP',tipo_dano='imp')])]
        p.armaduras=[Armadura(peso=8.5,protecoes=[Protecao('Tronco',4),Protecao('Braço direito',4)])]
        self.assertEqual(p.peso_total,10)
        self.assertEqual(p.nivel_carga,0)
        p.inventario=[Item('Mochila',.1,0)]
        self.assertEqual(p.nivel_carga,1)
        self.assertEqual(p.esquiva_efetiva,7)
        p.armaduras[0].equipada=False
        self.assertEqual(p.peso_total,10.1)
        p.armaduras[0].carregada=False
        self.assertEqual(p.peso_total,1.6)

    def test_rd_dupla_configuravel_e_flexivel(self):
        p=Protecao.ler('Tronco','4/2*',['cr'])
        self.assertEqual((p.valor('cr'),p.valor('imp'),p.valor('cut')),(2,4,4))
        self.assertTrue(p.flexivel)
        colete=Protecao.ler('Tronco','12/5*',['cr','imp'])
        self.assertEqual(colete.valor('imp'),5)
        self.assertEqual(colete.valor('pi'),12)
        self.assertEqual(colete.notacao,'12/5*')
        for rd in ('-1','4/2/1','3.5','nan',''):
            with self.assertRaises(ValueError):Protecao.ler('Tronco',rd)
        with self.assertRaises(ValueError):Protecao.ler('Tronco','4/2',[])

    def test_vinculos_pericia_remapeados_em_copias(self):
        p=PersonagemGURPS()
        pericia=p.adicionar_pericia('Espada','DX','Média',14)
        p.pericia_bloqueio_id=pericia.id
        p.armas=[Arma(perfis=[PerfilAtaque(pericia_id=pericia.id)])]
        copia=copiar_ficha(p,novos_ids=True)
        self.assertNotEqual(copia.pericias[0].id,p.pericias[0].id)
        self.assertEqual(copia.armas[0].perfis[0].pericia_id,copia.pericias[0].id)
        self.assertEqual(copia.pericia_bloqueio_id,copia.pericias[0].id)
        self.assertEqual(copia.armas[0].perfis[0].nh(copia),14)
        copia.alterar('DX',12)
        self.assertEqual(copia.armas[0].perfis[0].nh(copia),16)
        self.assertEqual(p.DX,10)
        d=p.to_dict()
        d['pericias']=[]
        with self.assertRaises(ValueError):PersonagemGURPS.from_dict(d)

    def test_roundtrip_antigos_e_novos(self):
        p=PersonagemGURPS(armas=[Arma()],armaduras=[Armadura()])
        self.assertEqual(PersonagemGURPS.from_dict(p.to_dict()).to_dict(),p.to_dict())
        dados=p.to_dict()
        for campo in ('armas','armaduras','pericia_bloqueio_id','bloqueio_mod','bonus_defesa','esquiva_mod'):dados.pop(campo)
        antigo=PersonagemGURPS.from_dict(dados)
        self.assertFalse(antigo.armas)
        self.assertFalse(antigo.armaduras)


class DanoTest(unittest.TestCase):
    def setUp(self):
        self.alvo=PersonagemGURPS(armaduras=[Armadura(protecoes=[Protecao('Tronco',4)])])

    def test_tipos_de_dano_e_arredondamento(self):
        for tipo,esperado in {'cr':5,'pi-':2,'pi':5,'pi+':7,'pi++':10,'cut':7,'imp':10}.items():
            with self.subTest(tipo=tipo):
                d=calcular_dano(self.alvo,9,tipo)
                self.assertEqual(d.penetrante,5)
                self.assertEqual(d.ferimento,esperado)
        self.assertEqual(calcular_dano(self.alvo,5,'pi-').ferimento,1)
        self.assertEqual(calcular_dano(self.alvo,3,'imp').ferimento,0)
        self.assertEqual(calcular_dano(self.alvo,4,'cut').ferimento,0)

    def test_flexivel_so_quando_bloqueia_tudo(self):
        self.alvo.armaduras[0].protecoes=[Protecao('Tronco',15,flexivel=True)]
        for bruto,esperado in ((4,0),(5,1),(9,1),(10,2),(15,3),(16,1)):
            d=calcular_dano(self.alvo,bruto,'cr')
            self.assertEqual(d.ferimento,esperado)
            if bruto==16:self.assertEqual(d.trauma,0)
        for tipo in ('cut','imp','pi-','pi','pi+','pi++'):
            self.assertEqual(calcular_dano(self.alvo,10,tipo).ferimento,1)
            self.assertEqual(calcular_dano(self.alvo,9,tipo).ferimento,0)

    def test_camadas_externas_protegem_trauma(self):
        self.alvo.armaduras=[Armadura(nome='Tecido',protecoes=[Protecao('Tronco',20,flexivel=True)]),
                              Armadura(nome='Placa',camada=1,protecoes=[Protecao('Tronco',8)])]
        self.assertEqual(calcular_dano(self.alvo,8,'cr').ferimento,0)
        self.assertEqual(calcular_dano(self.alvo,13,'cr').ferimento,1)
        self.assertEqual(calcular_dano(self.alvo,29,'cr').ferimento,1)
        self.alvo.armaduras[1].equipada=False
        self.assertEqual(calcular_dano(self.alvo,13,'cr').ferimento,2)

    def test_cranio_rd_natural_multiplicador_e_local_sem_protecao(self):
        self.assertEqual(calcular_dano(self.alvo,3,'pi-','Crânio').ferimento,4)
        self.alvo.armaduras.append(Armadura(protecoes=[Protecao('Crânio',4)]))
        d=calcular_dano(self.alvo,7,'cut','Crânio')
        self.assertEqual((d.rd,d.penetrante,d.multiplicador,d.ferimento),(6,1,4,4))
        self.assertEqual(calcular_dano(self.alvo,4,'cr','Rosto').ferimento,4)

    def test_limites_membros_e_modificadores(self):
        self.assertEqual(calcular_dano(self.alvo,3,'imp','Braço direito').ferimento,3)
        self.assertEqual(calcular_dano(self.alvo,5,'cut','Perna esquerda').ferimento,6)
        self.assertEqual(calcular_dano(self.alvo,30,'cr','Mão direita').ferimento,4)
        self.assertEqual(calcular_dano(self.alvo,1,'pi-','Braço direito').ferimento,1)
        self.assertEqual(calcular_dano(self.alvo,5,'cr','Pescoço').ferimento,7)
        self.assertEqual(calcular_dano(self.alvo,5,'cut','Pescoço').ferimento,10)
        self.assertEqual(calcular_dano(self.alvo,5,'imp','Órgãos vitais').ferimento,3)
        with self.assertRaises(ValueError):calcular_dano(self.alvo,5,'cut','Órgãos vitais')

    def test_override_rd_e_multiplicador_explicitamente(self):
        d=calcular_dano(self.alvo,10,'cr',rd_manual=10,flexivel_manual=True)
        self.assertEqual(d.ferimento,2)
        d=calcular_dano(self.alvo,5,'cut','Crânio',rd_manual=2,multiplicador_manual=2)
        self.assertEqual(d.ferimento,6)
        with self.assertRaises(ValueError):calcular_dano(self.alvo,-1,'cr')
        with self.assertRaises(ValueError):calcular_dano(self.alvo,10,'cr',multiplicador_manual='nan')


class OrdemManualTest(unittest.TestCase):
    def setUp(self):
        self.s=Sessao()
        e=self.s.escudo
        self.ps=[e.adicionar(PersonagemGURPS(nome=n,DX=dx),cena=True) for n,dx in [('A',12),('B',11),('C',10)]]
        e.alternar_combate()

    def test_mover_preserva_ator_rodada_e_limites(self):
        e=self.s.escudo
        e.proximo_turno()
        e.combate.rodada=4
        e.mover_turno(self.ps[2].id,-1)
        self.assertEqual(e.combate.ordem,[self.ps[0].id,self.ps[2].id,self.ps[1].id])
        self.assertEqual(e.combate.atual,self.ps[1].id)
        self.assertEqual(e.combate.rodada,4)
        e.mover_turno(self.ps[1].id,1)
        self.assertEqual(e.combate.atual,self.ps[1].id)
        e.proximo_turno()
        self.assertEqual(e.combate.rodada,5)

    def test_pausar_adicionar_biblioteca_e_retornar(self):
        e=self.s.escudo
        e.mover_turno(self.ps[2].id,-1)
        ordem=list(e.combate.ordem)
        b=BibliotecaInimigos()
        modelo=b.adicionar(PersonagemGURPS(nome='Rápido',DX=20))
        novos=b.instanciar(modelo.id,self.s,2)
        self.assertEqual(e.combate.ordem,ordem+[p.id for p in novos])
        e.alternar_combate()
        novo=e.adicionar(PersonagemGURPS(nome='Aliado',DX=30),cena=True)
        e.alternar_combate()
        self.assertEqual(e.combate.ordem[-1],novo.id)
        e.reiniciar_encontro()
        self.assertEqual(e.combate.ordem[:3],ordem)
        e.reordenar()
        self.assertFalse(e.ordem_manual)
        self.assertEqual(e.combate.ordem[0],novo.id)

    def test_persistir_migrar_e_duplicar(self):
        self.s.escudo.mover_turno(self.ps[2].id,-1)
        with tempfile.TemporaryDirectory() as tmp:
            r=RepositorioSessoes(tmp)
            r.criar(self.s)
            aberta=r.abrir(self.s.id)
            self.assertTrue(aberta.escudo.ordem_manual)
            self.assertEqual(aberta.to_dict(),self.s.to_dict())
        copia=self.s.duplicar('Outra')
        self.assertTrue(copia.escudo.ordem_manual)
        self.assertNotEqual(copia.escudo.combate.ordem,self.s.escudo.combate.ordem)
        velho=self.s.to_dict()
        velho['versao']=2
        velho['escudo'].pop('ordem_manual')
        self.assertFalse(Sessao.from_dict(velho).escudo.ordem_manual)
        self.assertEqual(Sessao.from_dict(velho).to_dict()['versao'],3)


class ResolucaoTest(unittest.TestCase):
    def setUp(self):
        self.s=Sessao()
        self.a=self.s.escudo.adicionar(PersonagemGURPS(nome='Atacante',armas=[Arma(perfis=[PerfilAtaque(nh_manual=16)])]),cena=True)
        self.d=self.s.escudo.adicionar(PersonagemGURPS(nome='Alvo',armaduras=[Armadura(protecoes=[Protecao('Tronco',4)])]),cena=True)
        self.s.escudo.alternar_combate()

    def acao(self,**kwargs):
        a=self.a.ficha.armas[0]
        return ResolucaoAtaque(self.s,self.a.id,self.d.id,a.id,a.perfis[0].id,**kwargs)

    def test_fluxo_falha_defesa_calculo_aplicacao_unica(self):
        r=self.acao()
        with self.assertRaises(ValueError):r.calcular(9)
        r.testar_ataque([3,3,4])
        self.assertEqual(r.etapa,'defesa')
        r.testar_defesa('Esquiva',dados=[5,5,5])
        self.assertEqual(r.etapa,'dano')
        self.assertEqual(r.calcular(9).ferimento,7)
        self.assertEqual(self.d.ficha.pv_atual,10)
        r.aplicar(self.s)
        self.assertEqual(self.d.ficha.pv_atual,3)
        with self.assertRaises(ValueError):r.aplicar(self.s)
        with self.assertRaises(ValueError):r.calcular(20)
        self.assertEqual(len(self.s.escudo.historico),1)

    def test_defesa_bem_sucedida_impede_dano(self):
        r=self.acao()
        r.testar_ataque([3,3,4])
        r.testar_defesa('Esquiva',dados=[2,2,3])
        self.assertEqual(r.etapa,'encerrado')
        with self.assertRaises(ValueError):r.calcular(9)

    def test_critico_pula_defesa_e_exige_resolver_tabela(self):
        r=self.acao()
        r.testar_ataque([1,2,3])
        self.assertEqual(r.etapa,'dano')
        with self.assertRaises(ValueError):r.testar_defesa('Esquiva',dados=[1,1,1])
        with self.assertRaises(ValueError):r.calcular(10)
        r.calcular(10,critico_confirmado=True)
        self.assertEqual(r.etapa,'previa')

    def test_falha_automatica_17_e_falha_critica(self):
        for dados in ([6,6,5],[6,6,6]):
            r=self.acao()
            r.testar_ataque(dados)
            self.assertEqual(r.etapa,'encerrado')
        self.a.ficha.armas[0].perfis[0].nh_manual=2
        with self.assertRaises(ValueError):self.acao()

    def test_local_visado_e_erro_por_um(self):
        r=self.acao(local='Crânio')
        self.assertEqual(r.nh,9)
        r.testar_ataque([3,3,4])
        self.assertEqual(r.local,'Tronco')
        self.assertEqual(r.etapa,'defesa')
        r=self.acao(local='Braço direito')
        r.testar_ataque([5,5,5])
        self.assertEqual(r.etapa,'encerrado')

    def test_rascunho_obsoleto_e_outra_sessao(self):
        r=self.acao()
        r.testar_ataque([3,3,4]);r.sem_defesa();r.calcular(9)
        self.d.ficha.alterar('pv_atual',9)
        with self.assertRaises(ValueError):r.aplicar(self.s)
        self.assertEqual(self.d.ficha.pv_atual,9)
        with self.assertRaises(ValueError):r.aplicar(self.s.duplicar('Outra'))

    def test_defesas_vinculadas_e_restricoes(self):
        p=self.d.ficha
        skill=p.adicionar_pericia('Espada','DX','Média',14)
        p.armas=[Arma(perfis=[PerfilAtaque(pericia_id=skill.id,aparar_mod=1)])]
        p.pericia_bloqueio_id=skill.id
        p.bonus_defesa=2
        defs=defesas_disponiveis(p)
        self.assertEqual(defs['Bloqueio'],12)
        self.assertEqual(next(v for k,v in defs.items() if k.startswith('Aparar')),13)
        self.assertEqual(set(defesas_disponiveis(p,categoria_ataque='Arma de fogo')),{'Esquiva'})
        self.assertEqual(defesas_disponiveis(p,'Inconsciente'),{})
        p.pv_atual=2
        self.assertEqual(defesas_disponiveis(p)['Esquiva'],6)
        p.pf_atual=2
        self.assertEqual(defesas_disponiveis(p,'Atordoado')['Esquiva'],0)
        self.assertEqual(avaliar_defesa([1,1,1],0).classificacao,'Sucesso Decisivo')
        self.assertEqual(avaliar_defesa([1,2,2],16).classificacao,'Sucesso Decisivo')


if __name__=='__main__':unittest.main()
