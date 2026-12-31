#!/usr/bin/env python3
"""Iniciador do Escudo do Mestre — Jogador 1.0.0.

Mesmo código/regras da versão completa (3.2.0), em modo de edição Jogador:
fichas próprias, bibliotecas/catálogo, testes 3d6 e ajuste de PV/PF.
Sem mesas/sessões, cena, combate de turnos, biblioteca de inimigos,
painel de ataque contra alvos ou NPCs.

Dados próprios, separados dos da versão completa: ``dados-jogador`` ao
lado do código; no executável instalado do Windows,
``%APPDATA%\\Escudo do Mestre — Jogador\\dados-jogador``.
"""
from pathlib import Path
import argparse

from gurps.caminhos import pasta_dados_jogador_padrao
from gurps.marca import NOME_JOGADOR, VERSAO_JOGADOR


def main():
    try:  # Windows: sem isto, escala >100% deixa a interface borrada/cortada
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    parser = argparse.ArgumentParser(
        description=f"{NOME_JOGADOR} v{VERSAO_JOGADOR} — GURPS 4ª Edição · "
                    "fichas próprias, bibliotecas e testes")
    parser.add_argument(
        "--dados", type=Path, default=pasta_dados_jogador_padrao(),
        help="Pasta de dados do jogador (padrão: dados-jogador própria, "
             "separada dos dados da versão completa).")
    parser.add_argument(
        "--arquivo", type=Path,
        help="Importar ficha/pacote/mesa JSON, oferecendo as fichas "
             "para escolher (o arquivo de origem é preservado).")
    args = parser.parse_args()
    try:
        from gurps.app import EscudoMestreApp
        app = EscudoMestreApp(args.dados, edicao="jogador")
        if args.arquivo:
            app.after(150, lambda: app.importar_fichas_jogador(args.arquivo))
        app.mainloop()
    except ImportError as exc:
        parser.exit(1, f"Dependência ausente: {exc}\n"
                       "Instale: python -m pip install -r requirements.txt\n"
                       "No Linux, instale também python3-tk.\n")
    except Exception as exc:
        import tkinter
        if isinstance(exc, tkinter.TclError):
            parser.exit(1, f"Não foi possível abrir a interface: {exc}\n"
                           "Execute em uma sessão desktop com suporte a Tk.\n")
        raise


if __name__ == "__main__":
    main()
