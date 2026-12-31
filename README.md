# Escudo do Mestre

Gerenciador de mesa de RPG para GURPS 4ª edição, feito por **Apenas Erik**.
Projeto de fã, sem texto dos livros: as descrições são próprias e curtas.

Versão atual: **3.2.0**

## O que faz

- Mesas/sessões com importar, exportar e excluir (lixeira com desfazer)
- Fichas completas: etapa de pontos iniciais fixos, atributos, secundárias,
  perícias, vantagens e desvantagens, inventário e carga, armas e armaduras,
  ataques básicos sem arma, RD geral e RD média, retrato embutido
- Escudo da sessão com cena, modo de combate e rolador de testes 3d6 recolhido
- Bibliotecas modulares (mini data packs): itens, perícias, vantagens,
  desvantagens, armas, armaduras e pacotes prontos, ativáveis por mesa,
  com catálogo dentro do editor
- Exportar/importar fichas e mesas em JSON, ficha imprimível em HTML
- Interface limpa e responsiva: navegação lateral no largo, menu inferior
  no estreito/celular

## Instalar (Windows)

Baixe `Escudo-do-Mestre-3.2.0-Setup.exe` na release e instale. Sem
assinatura digital, o Windows pode mostrar o SmartScreen: **Mais
informações → Executar assim mesmo**. Os dados ficam em
`%APPDATA%\Escudo do Mestre\dados`.

## Android

A versão Android completa está em desenvolvimento e ainda não faz parte
desta release. Por enquanto, use a versão para Windows acima.

## Rodar do código-fonte

Requer Python 3.10+.

```powershell
py -m pip install -r requirements.txt
py escudo_gurps.py
```

Testes: `py -m unittest discover -s tests`

## Compilar

- Windows (.exe + instalador): veja [COMO_GERAR_EXE.md](COMO_GERAR_EXE.md)
- Android (.apk): veja [COMO_GERAR_APK.md](COMO_GERAR_APK.md)

A chave de assinatura do APK (`android/escudo-release.keystore`) e a senha
(`ESCUDO_KEYSTORE_PASS`) ficam fora do repositório.

## Créditos

Escudo do Mestre, projeto de Apenas Erik.
