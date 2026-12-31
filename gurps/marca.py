"""Marca do Escudo do Mestre: versão, logo e ícone.

Arte original do Erik (dados poliédricos em anel). Os arquivos tratados
ficam em ``assets/`` na raiz do projeto: logo transparente branca/dourada
em vários tamanhos e ``escudo-do-mestre.ico`` multi-tamanho. No executável
PyInstaller (--onefile), os assets são extraídos para ``sys._MEIPASS``.
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import __version__, __version_jogador__

VERSAO_APP = __version__
NOME_APP = "Escudo do Mestre"
VERSAO_JOGADOR = __version_jogador__
NOME_JOGADOR = "Escudo do Mestre — Jogador"


def pasta_assets() -> Path:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "assets"
    return Path(__file__).resolve().parents[1] / "assets"


def caminho_asset(nome: str) -> Path | None:
    caminho = pasta_assets() / nome
    return caminho if caminho.is_file() else None


def carregar_logo(largura: int = 128, dourada: bool = True):
    """PhotoImage da logo na largura pedida (ou None sem o arquivo).

    Usa o PNG já gerado no tamanho mais próximo; o chamador deve guardar
    a referência, senão o Tk coleta a imagem e ela some da tela.
    """
    import tkinter as tk

    cor = "dourada" if dourada else "branca"
    for tamanho in (40, 48, 64, 128, 256, 512):
        if largura <= tamanho:
            caminho = caminho_asset(f"logo-{cor}-{tamanho}.png")
            if caminho is not None:
                try:
                    return tk.PhotoImage(file=str(caminho))
                except Exception:
                    return None
    caminho = caminho_asset(f"logo-{cor}.png")
    if caminho is None:
        return None
    try:
        return tk.PhotoImage(file=str(caminho))
    except Exception:
        return None


def aplicar_icone(janela) -> bool:
    """Ícone da janela/barra de tarefas (.ico no Windows, PNG nos demais)."""
    ico = caminho_asset("escudo-do-mestre.ico")
    if ico is not None:
        try:
            janela.iconbitmap(str(ico))
            return True
        except Exception:
            pass
    png = caminho_asset("icone-256.png")
    if png is not None:
        try:
            import tkinter as tk

            imagem = tk.PhotoImage(file=str(png))
            janela.iconphoto(True, imagem)
            janela._icone_app = imagem  # referência viva
            return True
        except Exception:
            return False
    return False
