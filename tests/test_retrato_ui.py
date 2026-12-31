"""Retrato de ponta a ponta e reuso de cards (correções v3.2)."""
import base64
import io
import unittest

from gurps.modelo import PersonagemGURPS
from gurps.retrato import processar_imagem, validar_retrato

def png_teste():
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (120, 90), (200, 40, 40)).save(buf, "PNG")
    return buf.getvalue()


class RetratoAtomicoTest(unittest.TestCase):
    def test_trocar_retrato_nao_apaga_nem_quebra(self):
        # Regressão: alterar mime e base64 em separado apagava o mime e
        # depois levantava "use PNG, JPG ou WebP" sem salvar nada.
        ficha = PersonagemGURPS(nome="Ana")
        b64, mime = processar_imagem(png_teste())
        ficha.alterar_retrato(b64, mime)
        self.assertEqual(ficha.retrato_mime, mime)
        self.assertTrue(ficha.retrato_base64)
        restaurada = PersonagemGURPS.from_dict(ficha.to_dict())
        self.assertEqual(restaurada.retrato_base64, ficha.retrato_base64)
        ficha.alterar_retrato("", "")
        self.assertEqual((ficha.retrato_base64, ficha.retrato_mime), ("", ""))

    def test_gif_aceito_e_exporta_junto(self):
        from gurps import intercambio
        gif = base64.b64encode(b"GIF89a" + b"\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;").decode()
        self.assertEqual(validar_retrato(gif, "image/gif"), (gif, "image/gif"))
        ficha = PersonagemGURPS(nome="Beto", retrato_base64=gif, retrato_mime="image/gif")
        doc = intercambio.exportar_ficha(ficha, "sessao")
        volta = intercambio.ler_documento(__import__("json").dumps(doc))
        self.assertEqual(volta[0].retrato_base64, gif)


if __name__ == "__main__":
    unittest.main()
