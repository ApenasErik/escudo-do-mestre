"""Modo estreito/celular: faixa de derivados, Vitais e estado vazio sem corte.

Regressões das capturas do Erik (2026-12-30): '10/10' truncado na faixa,
PF atual escondido atrás de 'Restaurar PV e PF' e frase do estado vazio
cortando nas bordas em largura estreita.
"""
import importlib.util
import os
import sys
import unittest

TEM_GUI = bool(importlib.util.find_spec('customtkinter')) and (
    sys.platform != 'linux' or bool(os.environ.get('DISPLAY')))


def _caixa(widget):
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    return x, y, x + widget.winfo_width(), y + widget.winfo_height()


def _sobrepoe(a, b):
    ax1, ay1, ax2, ay2 = _caixa(a)
    bx1, by1, bx2, by2 = _caixa(b)
    return ax1 < bx2 and bx1 < ax2 and ay1 < by2 and by1 < ay2


@unittest.skipUnless(TEM_GUI, 'Requer CustomTkinter e sessão gráfica.')
class EstreitoGuiTest(unittest.TestCase):
    def test_editor_480_e_650_sem_corte_nem_sobreposicao(self):
        import tempfile
        from pathlib import Path
        from gurps.app import EscudoMestreApp
        from gurps.modelo import PersonagemGURPS
        with tempfile.TemporaryDirectory() as tmp:
            app = EscudoMestreApp(Path(tmp) / 'dados')
            self.addCleanup(app.destroy)

            def settle(ms=300):
                app.after(ms, app.quit); app.mainloop(); app.update()

            # Estado vazio: quebra acompanha a largura real do cartão.
            app.geometry('480x800'); settle(400)
            app.mostrar('Escudo da Sessão'); settle()
            vazios = []

            def coletar(widget):
                from gurps.ux import EstadoVazio
                if isinstance(widget, EstadoVazio):
                    vazios.append(widget)
                for filho in widget.winfo_children():
                    coletar(filho)
            coletar(app)
            self.assertTrue(vazios)
            for vazio in vazios:
                for rotulo in vazio.winfo_children():
                    if rotulo.winfo_class() == 'Label':
                        self.assertLessEqual(
                            int(rotulo.cget('wraplength') or 0),
                            rotulo.winfo_width(),
                            f'{rotulo.cget("text")!r} quebra maior que o cartão')

            app.criar_sessao('Westerville', 'DDCA')
            app.sessao.escudo.adicionar(
                PersonagemGURPS(nome='Agente 1', ST=11, DX=12), 'Jogador', cena=True)
            app._render_tudo()
            for largura in (480, 650, 1366):
                app.geometry(f'{largura}x800'); settle(400)
                editor = app.editar_ficha(app.sessao.escudo.em_cena[0]); settle()
                # Faixa de derivados usa a largura toda e o valor cabe.
                barra = editor.barra_resumo
                direita = max(_caixa(c)[2] for c in editor._caixas_resumo)
                self.assertGreaterEqual(direita, _caixa(barra)[2] - 12)
                for titulo in ('PV', 'PF', 'RD torso'):
                    valor = editor.resumo_fixo[titulo]
                    self.assertLessEqual(valor.winfo_reqwidth(),
                                         valor.master.winfo_width(),
                                         f'{titulo} truncado em {largura}px')
                if largura < 860:
                    self.assertNotIn('média', editor.resumo_fixo['RD torso'].cget('text'))
                # Vitais: editores, botão e nota sem sobreposição.
                pagina = editor.paginas['Ficha & Atributos']
                pagina.yview_moveto(1.0); settle()
                vitais = [editor.editores[c] for c in ('pv_atual', 'pf_atual', 'rd_geral')]
                grupo = next(g for g in editor._grupos_responsivos
                             if vitais[0] in g[0])
                seguidores = [s[0] for s in grupo[5]]
                pecas = vitais + seguidores
                for i, a in enumerate(pecas):
                    for b in pecas[i + 1:]:
                        self.assertFalse(
                            _sobrepoe(a, b),
                            f'sobreposição em Vitais a {largura}px: '
                            f'{a.winfo_class()} x {b.winfo_class()}')
                editor.sujo = False; editor.destroy(); settle()


if __name__ == '__main__':
    unittest.main()
