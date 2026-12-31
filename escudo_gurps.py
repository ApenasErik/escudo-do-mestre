#!/usr/bin/env python3
"""Iniciador do Escudo do Mestre 3.2.0 — execute dentro da pasta extraída."""
from pathlib import Path
import argparse

# API pública para ferramentas que utilizavam a classe na primeira versão.
from gurps.modelo import PersonagemGURPS
from gurps.caminhos import pasta_dados_padrao


def main():
    try:  # Windows: sem isto, escala >100% deixa a interface borrada/cortada
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Escudo do Mestre — GURPS 4ª Edição · Sessões")
    parser.add_argument("--dados", type=Path, default=pasta_dados_padrao(), help="Pasta de dados das sessões e biblioteca (padrão: ao lado do programa).")
    parser.add_argument("--arquivo", type=Path, help="Importar um personagens.json da versão 1 como nova sessão (origem preservada).")
    args = parser.parse_args()
    try:
        from gurps.app import EscudoMestreApp
        app = EscudoMestreApp(args.dados)
        if args.arquivo:
            from gurps.armazenamento import ErroArquivo
            from tkinter import messagebox
            try:
                sessao = app.repo.importar_v1(args.arquivo, "Sessão importada")
                app.abrir_sessao(sessao.id)
                app._catalogo()
            except (ErroArquivo, ValueError) as exc:
                app.after(100, lambda mensagem=str(exc): messagebox.showerror("Importação não concluída", mensagem, parent=app))
        app.mainloop()
    except ImportError as exc:
        parser.exit(1, f"Dependência ausente: {exc}\nInstale: python -m pip install -r requirements.txt\nNo Linux, instale também python3-tk.\n")
    except Exception as exc:
        import tkinter
        if isinstance(exc, tkinter.TclError):
            parser.exit(1, f"Não foi possível abrir a interface: {exc}\nExecute em uma sessão desktop com suporte a Tk.\n")
        raise


if __name__ == "__main__":
    main()
