<p align="center">
  <img src="assets/logo-dourada-256.png" alt="Escudo do Mestre" width="160">
</p>

<h1 align="center">Escudo do Mestre</h1>

<p align="center">
  Gerenciador de mesa de RPG para <strong>GURPS 4ª edição</strong>, para computador e celular.<br>
  Fichas, cena, combate, testes e bibliotecas de campanha em um só lugar, tudo offline.
</p>

<p align="center">
  <strong>Completo 3.2.0 · Jogador 1.0.0</strong> · Windows e Android · Feito por <strong>Apenas Erik</strong>
</p>

---

## O que é

O Escudo do Mestre é a tela do mestre durante a sessão: você monta as fichas,
coloca os personagens em cena, conduz o combate e rola os testes sem sair do
programa. Os dados ficam no seu aparelho, em arquivos seus, e mesas e fichas
viajam entre computador e celular por arquivo JSON.

Projeto de fã, sem afiliação com a editora do sistema e sem texto dos livros:
as descrições são próprias e curtas.

## Duas edições

- **Escudo do Mestre (completo)** — para quem mestra: mesas, cena, combate,
  biblioteca de inimigos e tudo o que está nos recursos abaixo.
- **Escudo do Mestre — Jogador** — versão simplificada para players, focada
  só em criação e gestão da própria ficha: Minhas fichas, Bibliotecas,
  Testes e Sobre, sem mesas, cena ou combate do mestre. Instala ao lado da
  completa, com dados próprios, e a ficha exportada de uma edição abre na
  outra.

## Recursos

- **Mesas** — criar, abrir, importar, exportar e excluir, com lixeira e desfazer.
- **Fichas completas** — etapa de pontos iniciais fixos na criação (mudar depois
  só com ajuste explícito e registrado), atributos e secundárias, perícias,
  vantagens e desvantagens, inventário e carga, retrato embutido na ficha.
- **Armas e armaduras** — dano editável, alcance e mãos, ataques básicos sem
  arma (soco, chute, agarrar, empurrar), RD por localização, **RD geral**
  protegendo o corpo todo sem peça, RD média e trauma de armadura flexível.
- **Cena e combate** — participantes, iniciativa e turnos, painel de ataque e
  defesas, dano já com RD e trauma, PV/PF acompanhados na tela.
- **Testes 3d6** — rolador recolhido que expande sob demanda, com personagem,
  perícia, modificador, classificação do resultado e histórico curto.
- **Bibliotecas modulares** — mini data packs de campanha com itens, perícias,
  vantagens, desvantagens, armas, armaduras e pacotes prontos de arquétipo.
  Ative por mesa e insira do catálogo direto no editor. Veja
  [docs/bibliotecas.md](docs/bibliotecas.md).
- **Importar e exportar** — mesas, fichas e bibliotecas em JSON; ficha
  imprimível em HTML no computador.
- **Interface limpa e responsiva** — navegação lateral em tela larga, menu
  inferior estilo celular em tela estreita, sem rolagem horizontal.

## Baixar e instalar

### Windows

Baixe o instalador na página de releases:

**[Escudo-do-Mestre-3.2.0-Setup.exe](https://github.com/ApenasErik/escudo-do-mestre/releases/download/v3.2.0/Escudo-do-Mestre-3.2.0-Setup.exe)**

Ele instala por usuário, sem exigir administrador, cria atalhos no menu Iniciar
e na área de trabalho e registra desinstalador. Os dados ficam em
`%APPDATA%\Escudo do Mestre\dados`; desinstalar não apaga suas mesas.

> O instalador não tem assinatura digital paga, então o Windows SmartScreen
> pode mostrar “O Windows protegeu o seu PC”. Para abrir mesmo assim, clique
> em **Mais informações → Executar assim mesmo**.

### Edição Jogador (Windows e Android)

Instalador e APK da edição Jogador ficam na release
**[jogador-v1.0.0](https://github.com/ApenasErik/escudo-do-mestre/releases/tag/jogador-v1.0.0)**,
com os hashes SHA-256 para conferência.

### Android

A versão Android completa, com paridade com o computador, está na release
**[v3.2.0](https://github.com/ApenasErik/escudo-do-mestre/releases/tag/v3.2.0)**.
Como não vem da Play Store, o Android vai pedir para permitir “instalar apps
desconhecidos” para o app que abrir o arquivo.

## Como usar

1. Abra o programa e crie uma **mesa** em Sessões, ou importe uma mesa
   exportada de outro aparelho.
2. Em **Personagens**, crie a ficha: primeiro a etapa de **pontos iniciais**
   define o orçamento; depois o editor abre com gasto e restante sempre
   visíveis e aviso ao estourar o orçamento ou o limite de desvantagens.
3. Adicione personagens e inimigos à **cena** no Escudo da Sessão, ative o
   modo de combate quando a luta começar e use o painel de ataque e defesas.
4. Role testes pelo botão **🎲 Testes**, recolhido até você precisar dele.
5. Para levar a mesa para outro aparelho, exporte a mesa em JSON e importe
   do outro lado. Fichas e bibliotecas também exportam sozinhas.

## Bibliotecas modulares

Uma biblioteca é um pacote JSON de conteúdo de campanha: itens, perícias,
vantagens, desvantagens, armas, armaduras e pacotes prontos. Você ativa as
bibliotecas de cada mesa e, no editor, insere entradas do catálogo já
preenchidas. A biblioteca básica que acompanha o programa pode ser desativada
ou removida como qualquer outra. Formato e exemplos em
[docs/bibliotecas.md](docs/bibliotecas.md).

## Rodar do código-fonte

Requer Python 3.10 ou superior.

```powershell
py -m pip install -r requirements.txt
py escudo_gurps.py
```

Testes:

```powershell
py -m unittest discover -s tests
```

## Compilar

Instruções enxutas para gerar o executável e o instalador do Windows e o APK
do Android estão em [docs/compilar.md](docs/compilar.md).

## Estrutura do projeto

```
escudo_gurps.py     iniciador do programa de computador
gurps/              regras, modelo de dados e interface (Python)
android/            app Android (WebView, HTML/JS) e script de compilação
assets/             logo e ícone
tests/              testes automatizados
instalador.iss      script do instalador (Inno Setup)
docs/               bibliotecas modulares e como compilar
```

## Créditos

Escudo do Mestre é um projeto de **Apenas Erik**.

GURPS é marca de seus respectivos detentores. Este é um projeto de fã, sem
afiliação, endosso ou texto dos livros.


## Licença

Copyright 2026 Apenas Erik

Este projeto é licenciado sob a [Apache License 2.0](LICENSE). Você pode usar, copiar, modificar e distribuir o programa, inclusive comercialmente, mantendo os avisos de copyright e de licença e documentando as alterações feitas.
