"""Leitor do formato v1. Usado exclusivamente para importar campanhas antigas."""
from __future__ import annotations
import json
import os
import tempfile
from pathlib import Path
from dataclasses import asdict
from .modelo import PersonagemGURPS, Combate

class ErroArquivo(Exception):
    pass


class RepositorioJSON:
    def __init__(self, caminho: Path | str):
        self.caminho = Path(caminho).expanduser().resolve()
        self._original: bytes | None = None
        self.bloqueado = False

    def carregar(self) -> tuple[list[PersonagemGURPS], Combate]:
        try:
            if not self.caminho.exists():
                self._original, self.bloqueado = None, False
                return [], Combate()
            bruto = self.caminho.read_bytes()
            def constante_invalida(valor):
                raise ValueError(f"Constante JSON não permitida: {valor}.")
            dados = json.loads(bruto.decode("utf-8-sig"), parse_constant=constante_invalida)
            if not isinstance(dados, dict) or type(dados.get("versao")) is not int or dados["versao"] != 1:
                raise ValueError("Formato incompatível: esperado objeto com versao = 1.")
            if not isinstance(dados.get("personagens"), list):
                raise ValueError("Lista de personagens ausente ou inválida.")
            personagens = [PersonagemGURPS.from_dict(d) for d in dados["personagens"]]
            if len({p.id for p in personagens}) != len(personagens):
                raise ValueError("IDs de personagens duplicados.")
            combate = Combate(**dados.get("combate", {}))
            ids = {p.id for p in personagens}
            if any(i not in ids for i in combate.ordem):
                raise ValueError("Combate aponta para um personagem inexistente.")
            self._original, self.bloqueado = bruto, False
            return personagens, combate
        except (OSError, UnicodeError, ValueError, TypeError, OverflowError, RecursionError) as exc:
            self.bloqueado = True
            raise ErroArquivo(f"Não foi possível abrir {self.caminho.name}: {exc}\nO arquivo foi preservado.") from exc

    @staticmethod
    def _gravar_atomico(caminho: Path, dados: bytes):
        temporario = None
        try:
            with tempfile.NamedTemporaryFile(dir=caminho.parent, prefix=f".{caminho.name}.",
                                             suffix=".tmp", delete=False) as f:
                temporario = Path(f.name)
                f.write(dados)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporario, caminho)
        finally:
            if temporario is not None and temporario.exists(): temporario.unlink()

    def salvar(self, personagens: list[PersonagemGURPS], combate: Combate):
        if self.bloqueado:
            raise ErroArquivo("Arquivo protegido após erro de leitura. Salve em outro arquivo.")
        try:
            # Valida novamente inclusive listas modificadas pelo controlador.
            copias = [PersonagemGURPS.from_dict(p.to_dict()) for p in personagens]
            validado = Combate(**asdict(combate))
            ids = {p.id for p in copias}
            if len(ids) != len(copias) or any(i not in ids for i in validado.ordem):
                raise ValueError("IDs do elenco ou do combate inconsistentes.")
            atual = self.caminho.read_bytes() if self.caminho.exists() else None
            if atual != self._original:
                raise ErroArquivo("O JSON foi alterado fora do aplicativo. Use Salvar como ou Carregar JSON.")
            bruto = json.dumps({"versao": 1, "personagens": [p.to_dict() for p in copias],
                                "combate": asdict(validado)}, ensure_ascii=False, indent=2,
                               allow_nan=False).encode("utf-8")
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            if atual is not None:
                self._gravar_atomico(self.caminho.with_suffix(self.caminho.suffix + ".bak"), atual)
            self._gravar_atomico(self.caminho, bruto)
            self._original = bruto
        except (OSError, ValueError, TypeError) as exc:
            raise ErroArquivo(f"Não foi possível salvar: {exc}") from exc


