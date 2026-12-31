"""Retrato da ficha: compressão, validação e avatar de iniciais.

A imagem fica embutida na ficha como base64 (JPEG quadrado de até 256 px),
para exportar junto sem arquivo externo. Sem Pillow, aceita apenas imagens
já pequenas e valida a assinatura do formato.
"""
from __future__ import annotations

import base64
import hashlib
import io

LIMITE_BASE64 = 400_000  # ~300 KB de imagem; acima disso, avisar/comprimir
MIMES = {"image/jpeg": b"\xff\xd8", "image/png": b"\x89PNG", "image/webp": b"RIFF", "image/gif": b"GIF8"}


def pillow_disponivel() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False
CORES_AVATAR = ("#7A4E2D", "#4E6B7A", "#5B7A4E", "#7A4E63", "#63507A", "#7A6A3A", "#3A6B63", "#7A3A3A")


def iniciais(nome: str) -> str:
    partes = [p for p in str(nome).split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def cor_avatar(nome: str) -> str:
    return CORES_AVATAR[int(hashlib.md5(str(nome).encode()).hexdigest(), 16) % len(CORES_AVATAR)]


def validar_retrato(base64_texto: str, mime: str) -> tuple[str, str]:
    if not base64_texto:
        return "", ""
    if mime not in MIMES:
        raise ValueError("Retrato: use imagem PNG, JPG, WebP ou GIF.")
    if len(base64_texto) > LIMITE_BASE64:
        raise ValueError("Retrato grande demais; use uma imagem menor.")
    try:
        bruto = base64.b64decode(base64_texto, validate=True)
    except Exception:
        raise ValueError("Retrato corrompido (base64 inválido).") from None
    if not bruto.startswith(MIMES[mime]):
        raise ValueError("Retrato não corresponde ao formato declarado.")
    return base64_texto, mime


def processar_imagem(bruto: bytes) -> tuple[str, str]:
    """Recorta quadrado, reduz para 256 px e devolve (base64, mime)."""
    if not bruto:
        raise ValueError("Arquivo de imagem vazio.")
    try:
        from PIL import Image
    except ImportError:
        for mime, assinatura in MIMES.items():
            if bruto.startswith(assinatura):
                return validar_retrato(base64.b64encode(bruto).decode(), mime)
        raise ValueError("Sem o Pillow instalado, use PNG ou GIF pequeno (ou rode: py -m pip install -r requirements.txt).") from None
    try:
        imagem = Image.open(io.BytesIO(bruto))
        imagem.load()
    except Exception:
        raise ValueError("Não consegui ler essa imagem; use PNG, JPG ou WebP.") from None
    imagem = imagem.convert("RGB")
    lado = min(imagem.size)
    esquerda, topo = (imagem.width - lado) // 2, (imagem.height - lado) // 2
    imagem = imagem.crop((esquerda, topo, esquerda + lado, topo + lado)).resize((256, 256))
    saida = io.BytesIO()
    imagem.save(saida, "JPEG", quality=82)
    return base64.b64encode(saida.getvalue()).decode(), "image/jpeg"


def data_uri(base64_texto: str, mime: str) -> str:
    return f"data:{mime};base64,{base64_texto}" if base64_texto else ""
