"""Regressão: JSON nunca deve ficar na extração temporária de --onefile."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from gurps.caminhos import pasta_dados_padrao
from gurps.armazenamento import RepositorioSessoes
from gurps.sessoes import Sessao


class CaminhosTest(unittest.TestCase):
    def test_codigo_fonte_preserva_pasta_original(self):
        with patch.object(sys, "frozen", False, create=True):
            self.assertEqual(pasta_dados_padrao(), Path(__file__).resolve().parents[1] / "dados")

    def test_executavel_usa_appdata_e_nao_meipass(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Program Files" / "Escudo do Mestre.exe"
            appdata = Path(tmp) / "AppData" / "Roaming"
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)), \
                 patch.object(sys, "_MEIPASS", str(Path(tmp) / "_MEI_temporario"), create=True), \
                 patch.dict("os.environ", {"APPDATA": str(appdata)}):
                self.assertEqual(pasta_dados_padrao(), appdata / "Escudo do Mestre" / "dados")

    def test_executavel_migra_dados_ao_lado_sem_apagar(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "app" / "Escudo do Mestre.exe"
            antigos = exe.parent / "dados"
            antigos.mkdir(parents=True)
            (antigos / "mesa.json").write_text("{}", encoding="utf-8")
            appdata = Path(tmp) / "Roaming"
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)), \
                 patch.dict("os.environ", {"APPDATA": str(appdata)}):
                destino = pasta_dados_padrao()
            self.assertTrue((destino / "mesa.json").is_file())
            self.assertTrue((antigos / "mesa.json").is_file())

    def test_sessao_sobrevive_ao_fim_da_extracao_temporaria(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Escudo_do_Mestre.exe"
            with tempfile.TemporaryDirectory() as extracao:
                with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)), \
                     patch.object(sys, "_MEIPASS", extracao, create=True):
                    with patch.dict("os.environ", {"APPDATA": str(Path(tmp) / "Roaming")}):
                        repo = RepositorioSessoes(pasta_dados_padrao())
                        sessao = repo.criar(Sessao(nome="Mesa persistente"))
                        caminho = repo.caminho(sessao.id)
            self.assertTrue(caminho.is_file())
            self.assertEqual(RepositorioSessoes(caminho.parents[2]).abrir(sessao.id).nome, "Mesa persistente")


if __name__ == "__main__":
    unittest.main()
