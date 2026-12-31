"""Exportar/importar fichas individuais e em pacote, com prévia e HTML imprimível.

Formato próprio versionado (escudo-ficha v1 / escudo-pacote-fichas v1).
Importação aceita também sessões v2/v3 e listas v1, extraindo as fichas.
Nada aqui escreve em disco nem altera sessões: só monta/lê estruturas.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from copy import deepcopy
from datetime import datetime

from .equipamentos import ataques_basicos, rd_media
from .modelo import PersonagemGURPS
from .retrato import data_uri, iniciais

FORMATO_FICHA = "escudo-ficha"
FORMATO_PACOTE = "escudo-pacote-fichas"
FORMATO_MESA = "escudo-mesa"
VERSAO = 1


class ErroIntercambio(ValueError):
    pass


def nome_arquivo(nome: str, extensao: str = "json") -> str:
    limpo = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    limpo = re.sub(r"[^A-Za-z0-9]+", "-", limpo).strip("-").lower() or "ficha"
    return f"{limpo}.{extensao}"


def exportar_ficha(ficha: PersonagemGURPS, origem: str = "") -> dict:
    return {"formato": FORMATO_FICHA, "versao": VERSAO,
            "exportado_em": datetime.now().isoformat(timespec="seconds"),
            "origem": origem, "ficha": ficha.to_dict()}


def exportar_pacote(fichas, origem: str = "") -> dict:
    return {"formato": FORMATO_PACOTE, "versao": VERSAO,
            "exportado_em": datetime.now().isoformat(timespec="seconds"),
            "origem": origem, "fichas": [f.to_dict() for f in fichas]}


def _ficha_de(dados) -> PersonagemGURPS:
    if not isinstance(dados, dict):
        raise ErroIntercambio("Ficha inválida: esperado um objeto JSON.")
    dados = _normalizar_v1(dados)
    try:
        return PersonagemGURPS.from_dict(deepcopy(dados))
    except (ValueError, TypeError, KeyError) as exc:
        raise ErroIntercambio(f"Ficha inválida: {exc}") from None


def ler_documento(texto_ou_dict) -> list[PersonagemGURPS]:
    """Aceita ficha, pacote, sessão v2/v3, biblioteca e lista v1. Erro claro se não for."""
    if isinstance(texto_ou_dict, (str, bytes)):
        try:
            dados = json.loads(texto_ou_dict)
        except (ValueError, UnicodeDecodeError):
            raise ErroIntercambio("Arquivo corrompido: não é um JSON válido.") from None
    else:
        dados = texto_ou_dict
    if isinstance(dados, list):  # v1: lista de fichas/personagens
        if not dados:
            raise ErroIntercambio("Arquivo sem nenhuma ficha.")
        return [_ficha_de(_normalizar_v1(d.get("ficha", d)) if isinstance(d, dict) else d) for d in dados]
    if not isinstance(dados, dict):
        raise ErroIntercambio("Arquivo não reconhecido como ficha do Escudo do Mestre.")
    formato = dados.get("formato")
    if formato == FORMATO_FICHA:
        return [_ficha_de(dados.get("ficha"))]
    if formato == FORMATO_PACOTE:
        lista = dados.get("fichas")
        if not isinstance(lista, list) or not lista:
            raise ErroIntercambio("Pacote sem fichas.")
        return [_ficha_de(d) for d in lista]
    # Mesa completa (envelope escudo-mesa): extrair as fichas do elenco,
    # sem cena/combate/NPCs-modelo. Elenco vazio: valem as fichas modelo
    # ligadas, para o arquivo nunca importar "nada" em silêncio.
    if formato == FORMATO_MESA:
        sessao, modelos, _previa, _bibliotecas = ler_mesa_completa(dados)
        fichas = [r.ficha for r in sessao.escudo.personagens]
        return fichas or [m.ficha for m in modelos]
    # Sessão v2/v3 ou biblioteca: extrair fichas sem tocar no restante.
    fichas = []
    escudo = dados.get("escudo") or {}
    for registro in escudo.get("personagens", []) if isinstance(escudo, dict) else []:
        if isinstance(registro, dict) and isinstance(registro.get("ficha"), dict):
            fichas.append(_ficha_de(registro["ficha"]))
    if not fichas:
        for modelo in dados.get("modelos", []) if isinstance(dados.get("modelos"), list) else []:
            if isinstance(modelo, dict) and isinstance(modelo.get("ficha"), dict):
                fichas.append(_ficha_de(modelo["ficha"]))
    if isinstance(dados.get("ficha"), dict):
        fichas.append(_ficha_de(dados["ficha"]))
    if fichas:
        return fichas
    if "nome" in dados and any(k in dados for k in ("ST", "DX", "pericias", "atributos")):
        return [_ficha_de(_normalizar_v1(dados))]
    raise ErroIntercambio("Arquivo não reconhecido: não é ficha, pacote nem sessão do Escudo do Mestre.")


def _normalizar_v1(dados: dict) -> dict:
    """Ficha solta de versão antiga: preenche padrões dos campos novos."""
    d = dict(dados)
    atributos = d.pop("atributos", None)
    if isinstance(atributos, dict):
        for chave in ("ST", "DX", "IQ", "HT"):
            d.setdefault(chave, atributos.get(chave, 10))
    d.setdefault("rd_geral", 0)
    d.setdefault("retrato_base64", "")
    d.setdefault("retrato_mime", "")
    return d


def previa(ficha: PersonagemGURPS, origem: str = "") -> dict:
    return {"nome": ficha.nome, "tipo": ficha.tipo, "pontos": ficha.pontos_gastos,
            "pontos_iniciais": ficha.pontos_iniciais,
            "limite_desvantagens": ficha.limite_desvantagens,
            "historico_pontos": list(ficha.historico_pontos),
            "tem_retrato": bool(ficha.retrato_base64),
            "iniciais": iniciais(ficha.nome), "origem": origem,
            "resumo": f"{ficha.nome} · {ficha.tipo} · {ficha.pontos_gastos}/{ficha.pontos_iniciais} pts"
                      + (" · com retrato" if ficha.retrato_base64 else "")}


def resolver_duplicados(novas, existentes, estrategia: str = "manter"):
    """estrategia: 'manter' (sufixo), 'substituir' ou 'cancelar'. Devolve (aceitas, substituidas)."""
    if estrategia not in ("manter", "substituir", "cancelar"):
        raise ErroIntercambio("Estratégia de duplicado inválida.")
    nomes = {f.nome.casefold(): f for f in existentes}
    aceitas, substituidas = [], []
    for ficha in novas:
        if ficha.nome.casefold() not in nomes:
            aceitas.append(ficha)
            nomes[ficha.nome.casefold()] = ficha
        elif estrategia == "cancelar":
            continue
        elif estrategia == "substituir":
            substituidas.append(nomes[ficha.nome.casefold()])
            aceitas.append(ficha)
            nomes[ficha.nome.casefold()] = ficha
        else:
            base, n = ficha.nome, 2
            while f"{base} ({n})".casefold() in nomes:
                n += 1
            copia = PersonagemGURPS.from_dict(ficha.to_dict())
            copia.nome = f"{base} ({n})"
            aceitas.append(copia)
            nomes[copia.nome.casefold()] = copia
    return aceitas, substituidas


def ficha_html(ficha: PersonagemGURPS) -> str:
    e = html.escape
    retrato = (f'<img src="{data_uri(ficha.retrato_base64, ficha.retrato_mime)}" alt="Retrato">'
               if ficha.retrato_base64 else f'<div class="avatar">{e(iniciais(ficha.nome))}</div>')
    pericias = "".join(f"<tr><td>{e(p.nome)}</td><td>{p.nh(ficha)}</td><td>{p.pontos}</td></tr>"
                       for p in ficha.pericias) or '<tr><td colspan="3">—</td></tr>'
    tracos = "".join(f"<li>{e(t.nome)} [{t.pontos:+}]</li>" for t in ficha.tracos) or "<li>—</li>"
    ataques = []
    for arma in [*ataques_basicos(ficha), *ficha.armas]:
        for perfil in arma.perfis:
            ataques.append(f"<tr><td>{e(arma.nome)} / {e(perfil.nome)}</td><td>{perfil.nh(ficha)}</td>"
                           f"<td>{e(arma.expressao(perfil, ficha.ST))} {e(perfil.tipo_dano)}</td></tr>")
    inventario = "".join(f"<li>{e(i.nome)} ×{i.quantidade} · {i.peso:g} kg · ${i.custo:g}</li>"
                         for i in ficha.inventario) or "<li>—</li>"
    gdp, geb = ficha.dano
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{e(ficha.nome)} — Escudo do Mestre</title>
<style>body{{font-family:Georgia,serif;margin:2cm;color:#222}}h1{{margin:0}}
.topo{{display:flex;gap:1.2em;align-items:center}}img,.avatar{{width:120px;height:120px;object-fit:cover;
border-radius:12px;background:#4E6B7A;color:#fff;display:flex;align-items:center;justify-content:center;font-size:44px}}
table{{border-collapse:collapse;margin:.6em 0}}td,th{{border:1px solid #bbb;padding:.3em .7em;text-align:left}}
@media print{{body{{margin:1.2cm}}}}</style></head><body>
<div class="topo">{retrato}<div><h1>{e(ficha.nome)}</h1>
<p>{e(ficha.tipo)} · {ficha.pontos_gastos}/{ficha.pontos_iniciais} pts · {e(ficha.nivel_de_poder)} ·
limite de desvantagens {ficha.limite_desvantagens} pts</p>
<p>ST {ficha.ST} · DX {ficha.DX} · IQ {ficha.IQ} · HT {ficha.HT}<br>
PV {ficha.pv_atual}/{ficha.pv} · PF {ficha.pf_atual}/{ficha.pf} · Vontade {ficha.vontade} ·
Percepção {ficha.percepcao}<br>Velocidade {ficha.velocidade_basica:g} · Deslocamento {ficha.deslocamento_efetivo} ·
Esquiva {ficha.esquiva_efetiva} · GdP/GeB {gdp}/{geb}<br>
RD geral {ficha.rd_geral} · RD média {rd_media(ficha):g}</p></div></div>
<h2>Perícias</h2><table><tr><th>Perícia</th><th>NH</th><th>Pontos</th></tr>{pericias}</table>
<h2>Traços</h2><ul>{tracos}</ul>
<h2>Ataques</h2><table><tr><th>Ataque</th><th>NH</th><th>Dano</th></tr>{''.join(ataques)}</table>
<h2>Inventário</h2><ul>{inventario}</ul>
</body></html>"""


# ── Mesas (sessões completas) ────────────────────────────────────────────
def exportar_mesa(sessao, biblioteca=None, bibliotecas_campanha=None) -> dict:
    """Mesa inteira num JSON só: sessão + fichas modelo ligadas ao elenco.

    A biblioteca é compartilhada entre mesas; vão junto só os modelos que
    algum personagem referencia (origem_modelo), para o vínculo sobreviver
    à importação em outro computador sem arrastar a biblioteca inteira.
    Retratos já vão embutidos nas fichas.
    """
    referenciados = {r.origem_modelo for r in sessao.escudo.personagens
                     if r.origem_modelo}
    modelos = []
    if biblioteca is not None and referenciados:
        modelos = [m for m in biblioteca.modelos if m.id in referenciados]
    from dataclasses import asdict
    # Bibliotecas modulares ativas na mesa vão inteiras: importar a mesa em
    # outro lugar traz o catálogo da campanha junto.
    ativas = sessao.bibliotecas_ativas
    ligadas = [b for b in (bibliotecas_campanha or [])
               if ativas is None and b.ativa or ativas is not None and b.id in ativas]
    return {"formato": FORMATO_MESA, "versao": VERSAO,
            "exportado_em": datetime.now().isoformat(timespec="seconds"),
            "sessao": sessao.to_dict(),
            "modelos": [asdict(m) for m in modelos],
            "bibliotecas": [b.to_dict()["biblioteca"] for b in ligadas]}


def previa_mesa(sessao, exportado_em="") -> dict:
    escudo = sessao.escudo
    return {"nome": sessao.nome, "campanha": sessao.campanha,
            "personagens": len(escudo.personagens), "cena": len(escudo.em_cena),
            "exportado_em": exportado_em,
            "resumo": f"{sessao.nome}"
                      + (f" · {sessao.campanha}" if sessao.campanha else "")
                      + f" · {len(escudo.personagens)} fichas · {len(escudo.em_cena)} em cena"
                      + (f" · exportada em {exportado_em}" if exportado_em else "")}


def ler_mesa(texto_ou_dict):
    """Aceita envelope escudo-mesa e sessão v2/v3 crua.

    Devolve (Sessao, [ModeloInimigo], previa). Erro claro se não for mesa.
    """
    sessao, modelos, previa, _bibliotecas = ler_mesa_completa(texto_ou_dict)
    return sessao, modelos, previa


def ler_mesa_completa(texto_ou_dict):
    """Como ler_mesa, e também as bibliotecas modulares ligadas à mesa."""
    from .sessoes import ModeloInimigo, Sessao
    if isinstance(texto_ou_dict, (str, bytes)):
        try:
            dados = json.loads(texto_ou_dict)
        except (ValueError, UnicodeDecodeError):
            raise ErroIntercambio("Arquivo corrompido: não é um JSON válido.") from None
    else:
        dados = texto_ou_dict
    if not isinstance(dados, dict):
        raise ErroIntercambio("Arquivo não reconhecido como mesa do Escudo do Mestre.")
    exportado_em, modelos_brutos, bibliotecas_brutas = "", [], []
    if dados.get("formato") == FORMATO_MESA:
        exportado_em = str(dados.get("exportado_em") or "")
        modelos_brutos = dados.get("modelos") or []
        bibliotecas_brutas = dados.get("bibliotecas") or []
        dados = dados.get("sessao")
        if not isinstance(dados, dict):
            raise ErroIntercambio("Mesa inválida: falta a sessão no arquivo.")
    try:
        sessao = Sessao.from_dict(deepcopy(dados))
        modelos = [ModeloInimigo.from_dict(deepcopy(m)) for m in modelos_brutos]
        from .bibliotecas import BibliotecaCampanha
        bibliotecas = [BibliotecaCampanha.from_dict(deepcopy(b))
                       for b in bibliotecas_brutas]
    except (ValueError, TypeError, KeyError) as exc:
        raise ErroIntercambio(
            f"Arquivo não reconhecido como mesa do Escudo do Mestre: {exc}") from None
    return sessao, modelos, previa_mesa(sessao, exportado_em), bibliotecas


def ler_fichas_e_bibliotecas(texto_ou_dict):
    """Importação da edição Jogador: fichas + bibliotecas ligadas à mesa.

    Aceita ficha, pacote, sessão e mesa completa da versão completa.
    Devolve ``(fichas, bibliotecas, descricao_origem)``: numa mesa, as
    fichas são as do elenco (cena, combate e fichas modelo ficam de fora;
    elenco vazio usa as fichas modelo) e as bibliotecas modulares ligadas
    acompanham, para o catálogo continuar disponível no editor. Nos demais
    formatos, bibliotecas vem vazia. Erro claro se não reconhecer.
    """
    if isinstance(texto_ou_dict, (str, bytes)):
        try:
            dados = json.loads(texto_ou_dict)
        except (ValueError, UnicodeDecodeError):
            raise ErroIntercambio("Arquivo corrompido: não é um JSON válido.") from None
    else:
        dados = texto_ou_dict
    if isinstance(dados, dict) and dados.get("formato") == FORMATO_MESA:
        sessao, modelos, previa, bibliotecas = ler_mesa_completa(dados)
        fichas = [r.ficha for r in sessao.escudo.personagens] \
            or [m.ficha for m in modelos]
        if not fichas:
            raise ErroIntercambio("A mesa não tem fichas para importar.")
        return fichas, bibliotecas, f"mesa “{sessao.nome}”"
    return ler_documento(dados), [], "arquivo de fichas"
