"""Diretório persistente do usuário, separado dos recursos do PyInstaller."""
import os
from pathlib import Path
import shutil
import sys


def _migrar_dados_antigos(origem: Path, destino: Path) -> None:
    """Copia (sem apagar) dados ao lado do .exe para a pasta do usuário.

    Só migra se o destino ainda não tiver conteúdo, para nunca sobrescrever
    mesas já salvas na pasta nova.
    """
    try:
        if origem == destino or not origem.is_dir():
            return
        if destino.exists() and any(destino.iterdir()):
            return
        if not any(origem.iterdir()):
            return
        destino.mkdir(parents=True, exist_ok=True)
        shutil.copytree(origem, destino, dirs_exist_ok=True)
    except OSError:
        # Migração é conveniência; se falhar, o app abre com a pasta nova.
        pass


def pasta_dados_padrao() -> Path:
    """Fonte: ao lado do iniciador. Executável instalado: pasta do usuário.

    Instalado (ex.: em Arquivos de Programas ou AppData\\Local\\Programs),
    gravar ao lado do .exe pode falhar por permissão. Por isso o executável
    usa %APPDATA%\\Escudo do Mestre\\dados, migrando por cópia uma eventual
    pasta ``dados`` antiga ao lado do .exe. Sem %APPDATA% (outros sistemas),
    volta para ao lado do executável. ``--dados`` continua permitindo
    escolher outra pasta. Nunca usa a extração temporária do --onefile.
    """
    if getattr(sys, "frozen", False):
        appdata = os.environ.get("APPDATA")
        if appdata:
            destino = Path(appdata) / "Escudo do Mestre" / "dados"
            _migrar_dados_antigos(Path(sys.executable).resolve().parent / "dados", destino)
            return destino
        return Path(sys.executable).resolve().parent / "dados"
    return Path(__file__).resolve().parents[1] / "dados"


def pasta_dados_jogador_padrao() -> Path:
    """Dados da edição Jogador, sempre separados dos da versão completa.

    Executável instalado: ``%APPDATA%\\Escudo do Mestre — Jogador\\
    dados-jogador`` (pasta própria, ao lado — nunca dentro — da pasta da
    versão completa). Sem %APPDATA%, ``dados-jogador`` ao lado do
    executável. Código-fonte: ``dados-jogador`` na raiz do projeto.
    Não migra nem lê a pasta ``dados`` das mesas do mestre.
    """
    if getattr(sys, "frozen", False):
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "Escudo do Mestre — Jogador" / "dados-jogador"
        return Path(sys.executable).resolve().parent / "dados-jogador"
    return Path(__file__).resolve().parents[1] / "dados-jogador"
