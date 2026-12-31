import io
import json
import unittest

from gurps import intercambio
from gurps.equipamentos import (Armadura, Protecao, aplicar_cobertura, ataques_basicos,
                                ataques_todos, camadas_protecao, rd_media, sugestao_rd_uniforme)
from gurps.modelo import PersonagemGURPS
from gurps.resolucao import calcular_dano, defesas_disponiveis
from gurps.retrato import cor_avatar, iniciais, processar_imagem, validar_retrato


class RetratoTest(unittest.TestCase):
    def test_processa_e_valida(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (400, 200), (120, 40, 40)).save(buf, "PNG")
        base64_texto, mime = processar_imagem(buf.getvalue())
        self.assertEqual(mime, "image/jpeg")
        self.assertEqual(validar_retrato(base64_texto, mime), (base64_texto, mime))
        ficha = PersonagemGURPS(nome="Ana", retrato_base64=base64_texto, retrato_mime=mime)
        self.assertEqual(PersonagemGURPS.from_dict(ficha.to_dict()).retrato_base64, base64_texto)

    def test_invalido_e_avatar(self):
        with self.assertRaises(ValueError):
            validar_retrato("aGVsbG8=", "image/png")
        self.assertEqual(iniciais("Elizabeth Miller"), "EM")
        self.assertTrue(cor_avatar("Ana").startswith("#"))


class AtaquesBasicosTest(unittest.TestCase):
    def test_sempre_presentes_sem_arma(self):
        p = PersonagemGURPS(ST=12, DX=11)
        nomes = [a.nome for a in ataques_basicos(p)]
        self.assertEqual(len(nomes), 4)
        soco = ataques_basicos(p)[0]
        self.assertEqual(soco.expressao(soco.perfis[0], p.ST), "1d+1")  # GeB 1d+2 -1
        self.assertEqual(soco.perfis[0].nh(p), 11)
        self.assertEqual(soco.perfis[0].aparar_mod, -3)
        chute = ataques_basicos(p)[1]
        self.assertIsNone(chute.perfis[0].aparar_mod)
        self.assertEqual(chute.perfis[0].nh(p), 9)
        self.assertIn("Aparar · Soco (básico) / Soco · alcance C [basico]", " ".join(defesas_disponiveis(p)))

    def test_karate_bonus_e_nh(self):
        p = PersonagemGURPS(ST=10, DX=12)
        p.adicionar_pericia("Karatê", "DX", "Difícil", 14)
        soco = ataques_basicos(p)[0]
        self.assertEqual(soco.perfis[0].nh(p), 14)
        self.assertEqual(soco.expressao(soco.perfis[0], p.ST), "1d+1")  # GeB 1d, -1 +2/dado

    def test_todos_inclui_basicos(self):
        self.assertEqual(len(ataques_todos(PersonagemGURPS())), 4)


class RdGeralTest(unittest.TestCase):
    def test_tabela_e_formula(self):
        self.assertEqual(sugestao_rd_uniforme(4), (13.0, 550.0))
        self.assertEqual(sugestao_rd_uniforme(6), (22.0, 1400.0))
        peso, custo = sugestao_rd_uniforme(3)
        self.assertEqual((peso, custo), (9.0, 300.0))

    def test_cobertura_multiplica(self):
        self.assertEqual(aplicar_cobertura(10, 100, "Corpo todo"), (25.0, 250.0))
        self.assertEqual(aplicar_cobertura(10, 100, "Torso e virilha"), (12.0, 120.0))

    def test_rd_geral_e_cobertura_no_dano(self):
        p = PersonagemGURPS(rd_geral=2)
        p.armaduras.append(Armadura(nome="Malha", cobertura="Corpo todo",
                                    protecoes=[Protecao("Tronco", 4, 2, ["cr"], True)]))
        # Perna: malha 4 (cobertura) + RD geral 2 = 6 contra corte
        self.assertEqual(sum(rd for _, rd, _ in camadas_protecao(p, "Perna direita", "cut")), 6)
        resultado = calcular_dano(p, 5, "cr", "Tronco")  # RD 2 (secundária) + 2 geral = 4, penetra 1
        self.assertEqual(resultado.rd, 4)
        self.assertGreater(rd_media(p), 0)

    def test_trauma_flexivel(self):
        p = PersonagemGURPS()
        p.armaduras.append(Armadura(nome="Colete", protecoes=[Protecao("Tronco", 12, None, ["cr"], True)]))
        self.assertEqual(calcular_dano(p, 11, "cr", "Tronco").ferimento, 2)


class IntercambioTest(unittest.TestCase):
    def test_roundtrip_ficha_e_pacote(self):
        ficha = PersonagemGURPS(nome="Olive", rd_geral=1)
        lidas = intercambio.ler_documento(json.dumps(intercambio.exportar_ficha(ficha)))
        self.assertEqual(lidas[0].nome, "Olive")
        self.assertEqual(lidas[0].rd_geral, 1)
        pacote = intercambio.exportar_pacote([ficha, PersonagemGURPS(nome="Ashley")])
        self.assertEqual(len(intercambio.ler_documento(pacote)), 2)

    def test_sessao_e_lista_antiga(self):
        sessao = {"versao": 3, "escudo": {"personagens": [{"ficha": PersonagemGURPS(nome="Ana").to_dict()}]}}
        self.assertEqual(intercambio.ler_documento(sessao)[0].nome, "Ana")
        self.assertEqual(intercambio.ler_documento([{"nome": "Velho", "atributos": {"ST": 12}}])[0].ST, 12)

    def test_corrompido_e_duplicados(self):
        with self.assertRaises(intercambio.ErroIntercambio):
            intercambio.ler_documento("{não é json")
        with self.assertRaises(intercambio.ErroIntercambio):
            intercambio.ler_documento({"outra": "coisa"})
        existentes = [PersonagemGURPS(nome="Ana")]
        aceitas, _ = intercambio.resolver_duplicados([PersonagemGURPS(nome="Ana")], existentes, "manter")
        self.assertEqual(aceitas[0].nome, "Ana (2)")
        aceitas, substituidas = intercambio.resolver_duplicados([PersonagemGURPS(nome="Ana")], existentes, "substituir")
        self.assertEqual(len(substituidas), 1)

    def test_html_imprimivel(self):
        html = intercambio.ficha_html(PersonagemGURPS(nome="<b>Ana</b>"))
        self.assertIn("Soco (básico)", html)
        self.assertIn("&lt;b&gt;Ana", html)
        self.assertEqual(intercambio.nome_arquivo("Elizabeth Miller"), "elizabeth-miller.json")


if __name__ == "__main__":
    unittest.main()
