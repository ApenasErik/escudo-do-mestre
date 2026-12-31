# Escudo do Mestre — interface redesenhada (2026-12-30)

Pedido do Erik: interface **limpa** e navegação **dinâmica**. A captura dele
mostrava o editor com campos sobrepostos/cortados e faixas vazias enormes.

## Causa das anomalias

A rolagem antiga (CTkScrollableFrame) forçava a altura do conteúdo à altura
da janela. Com mais conteúdo do que cabia, a grade **espremia os cartões**
em vez de rolar: atributos cortados, PF/Vontade/Percepção pela metade,
faixas vazias. Somado ao editor como painel deslizante sobre a lista
(com alça de arraste, botão Ampliar e camada de bloqueio), a navegação
ficava confusa.

## Novo desenho

- **Uma janela só.** Barra lateral enxuta (ícone + rótulo, tela ativa em
  dourado, recolhível), cabeçalho com título e caminho, conteúdo, barra de
  testes 3d6 fixa embaixo e status. Trocar de tela é instantâneo.
- **Cada página** tem barra de ferramentas fixa no topo (busca, ação
  primária, menu ⋯) e conteúdo com rolagem abaixo. A barra de rolagem só
  aparece quando precisa; a roda do mouse rola a área sob o cursor.
- **Editor em tela própria** (não é mais painel sobreposto): ← Voltar,
  nome e pontos, faixa fixa de derivados (PV, PF, Vontade, Percepção,
  Velocidade, Deslocamento, Esquiva, GdP, GeB, RD), abas próprias e
  rodapé com Desfazer/Cancelar/Aplicar. A barra de testes some durante a
  edição para dar altura ao conteúdo.
- **Abas em seções empilhadas** com altura natural: Identidade (retrato
  com prévia), Atributos em cartões − valor +, secundárias, ajustes,
  vitais/RD geral; perícias e traços; inventário e carga; armas,
  armaduras, ataques básicos e defesas.
- **Rolagem própria** (canvas + conteúdo): nada é espremido em 1366×768
  nem em tela cheia; conferido em capturas de todas as telas e das
  4 abas do editor, incluindo diálogos de arma/armadura.
- Um botão primário por tela; ações secundárias no menu ⋯ dos cartões;
  cartões clicáveis; busca instantânea com pausa curta; atalhos
  Ctrl+K (buscar), Ctrl+S (salvar), Ctrl+Enter (rolar 3d6), Esc (voltar).

## O que foi preservado

Sessões, escudo/cena, combate e painel de ataque, testes 3d6, elenco,
biblioteca, editor completo, ataques básicos sem arma, RD geral/cobertura/
média, retrato com prévia, exportar/importar fichas e ficha imprimível,
dados atuais abrindo igual — e os ganhos de desempenho anteriores
(cartões reaproveitados, cache de imagens, debounce; cena ~8 ms).

## Como testar (5 minutos)

1. `py escudo_gurps.py` (dependências: `py -m pip install -r requirements.txt`).
2. Navegue pelas 4 telas na lateral; recolha o menu pelo ☰.
3. Abra uma ficha: confira as 4 abas rolando até o fim, sem cortes.
4. Escolha um retrato, aplique e veja no cartão; Esc volta sem aplicar.
5. Ative o combate, abra o painel de ataque e role um 3d6 (Ctrl+Enter).
6. Testes automáticos: `py -m unittest discover -s tests` (103 testes).

## Fluidez da rolagem + mesas (2026-12-30, depois do redesign)

Erik relatou deformações em todo o programa ao rolar e travadas.

### Causa

Cada widget do CustomTkinter é um **canvas próprio** com cantos
arredondados e transparência. A página do Escudo com 30 fichas tinha
**2.046 widgets** (~65 por cartão), Personagens 628, editor 696. Rolar a
janela embutida no canvas obrigava o Windows a redesenhar milhares de
canvases transparentes: fantasmas, esticamento e travadas. Além disso,
cada área de rolagem registrava seu próprio ouvinte global da roda (todos
acordavam a cada clique), a barra de rolagem aparecia/sumia mudando a
largura do conteúdo (refluxo) e tooltips/hover disparavam ao passar o
cursor rolando.

### Correção

- Dentro das áreas de rolagem só widgets **nativos leves** (tk.Frame/
  Label/Button/Entry/Canvas mínimo), mesma paleta e hierarquia. O
  CustomTkinter ficou na casca fixa (janela, menus suspensos, barra de
  rolagem). Widgets: Escudo 2.046 → **830**, Personagens 628 → **226**,
  editor 696 → **308**. Passo de rolagem medido (Linux/Xvfb, 30 fichas):
  5,3 ms → **2,3 ms**; no Windows o ganho tende a ser maior, porque era
  lá que a transparência deformava.
- Um único despachante global da roda do mouse; geometria recalculada só
  quando o tamanho muda de verdade; barra de rolagem sempre com largura
  reservada (sem refluxo); passos da roda coalescidos e animados em
  frações (sem salto); hover/tooltip quietos durante a rolagem.
- Conferido em capturas 1366×768 de todas as páginas roladas e das
  4 abas do editor (`capturas-fluidez/` na cópia de trabalho).

### Mesas: importar, exportar e deletar

- **Exportar mesa** (menu ⋯ do cartão em Sessões, ou "Exportar mesa…" na
  lateral): JSON único `escudo-mesa` com a sessão inteira, retratos
  embutidos e as fichas modelo ligadas ao elenco.
- **Importar mesa…** (menu ⋯ da tela de Sessões): prévia (nome, campanha,
  fichas, em cena, data de exportação); nome repetido pergunta
  substituir (antiga vai para a lixeira) / manter as duas / cancelar;
  aceita também sessão v2/v3 crua. A mesa importada abre em seguida e os
  modelos ligados entram na biblioteca se ainda não existirem.
- **Excluir mesa** (menu ⋯ do cartão): confirmação com nome e nº de
  fichas; mesa aberta é fechada (avisa se há alterações não salvas); vai
  para `dados/lixeira/` e **Desfazer** na tela de Sessões restaura.

### Testes

`py -m unittest discover -s tests` — **108 testes** (5 novos em
`tests/test_mesas.py`: exportar/importar com retrato e modelo ligado,
duplicada manter/substituir/cancelar, excluir/restaurar e o fluxo pela
interface).

## Rolagem sem canvas (2026-12-30, reproduzido no Windows do Erik)

Ambiente dele: Windows 11, 1920x1080, escala de DPI 125%. Capturas no PC
mostraram a barra lateral truncada ("Escudo do Me", "Biblioteca de
inimigo:") e ele relatou deformação ao rolar mesmo após a troca para
widgets nativos. Causas: (1) conteúdo como janela embutida em tk.Canvas
(create_window) rolado em passos animados fracionados a cada 12 ms —
redesenho falho conhecido no Windows com DPI >100%; (2) fontes escaladas
1,25x mas larguras fixas (lateral 212 px) não escaladas.

Correção: RolagemEstavel sem canvas — frame-recorte + conteúdo deslocado
com place(y=-deslocamento), roda com passo direto de 48 px sem animação,
barra CTk ligada por frações; larguras/alturas de Quadro e wraplength de
Rotulo agora escalam junto com a fonte. Backup:
Escudo_do_Mestre_Etapa_A-backup-2026-12-30-rolagem.

## Pontos iniciais + redimensionamento dinâmico (2026-12-30, noite)

### Etapa de pontos iniciais
Criar ficha (elenco ou biblioteca) agora abre primeiro a etapa **Pontos
iniciais**: presets GURPS 25/50/75/100/150/200/250/300/400, valor livre,
limite de desvantagens padrão **−50% do total** (editável) e nível de
poder derivado (Comum → Cósmico). Só então o editor abre. No editor o
orçamento é **somente leitura** (gasto/restante/limite sempre visíveis,
aviso ⚠ ao estourar orçamento ou limite); mudar depois só pelo botão
**Ajustar pontos iniciais…**, com confirmação, motivo opcional e registro
no `historico_pontos` da ficha (de X para Y, quando). `alterar()` recusa
`pontos_iniciais`/`limite_desvantagens`. Fichas antigas sem orçamento
migram com pontos iniciais = total já gasto; exportar/importar ficha e
mesa carregam pontos, limite e histórico.

### Redimensionamento dinâmico / preparo para celular
Pontos de quebra por largura lógica: **largo ≥1180 · médio ≥860 ·
estreito ≥600 · toque <600** (`ponto_quebra` em `widgets.py`). Janela
mínima 420×560. Lateral recolhe para ícones no estreito/toque (manual
continua valendo no largo/médio); grade de cartões 3→2→1 colunas; barra
do hub e barra 3d6 empilham; editor em uma coluna (atributos 2×2,
formulários empilhados, faixa de derivados 5×2, abas curtas); alvos de
toque ≥44 px no modo toque; nenhuma ação só em hover (menu ⋯ sempre
visível). Reflow com debounce de 100 ms e só quando a largura muda —
rolagem sem canvas e caches intactos. Conferido em capturas
1920×1080, 1366×768, 1024×700, 900×600 e 480×800 (celular), todas as
páginas e as 4 abas do editor, sem corte nem rolagem horizontal
(`capturas-responsivo/`).

### Caminho para celular (futuro)
O núcleo de regras/persistência (`modelo.py`, `equipamentos.py`,
`sessoes.py`, `armazenamento.py`, `intercambio.py`, `retrato.py`) já é
Python puro, sem Tk — é a parte reaproveitável. Recomendado: **PWA**
(HTML/CSS/JS) servindo o mesmo formato JSON de ficha/mesa, com as regras
portadas ou expostas por uma API fina em Python; a ficha imprimível HTML
já prova o formato. Alternativas nativas: Kivy ou BeeWare reaproveitando
o núcleo, mas reescrevendo a interface de qualquer forma. Já preparado:
layout por pontos de quebra com modo toque, ações sem hover, dados em
JSON portátil com retrato embutido. Faltaria: camada web/mobile, toque
(arrastar cartões, gestos), armazenamento no aparelho e sincronização.

## Correções do modo estreito/celular (2026-12-30, capturas do Erik)

Três causas, todas de grade/quebra — não de rolagem:
1. **Faixa de derivados truncando '10/10'**: no 5×2, as 5 colunas vazias
   continuavam com `weight=1` e roubavam metade da largura. Colunas fora
   de uso agora têm peso 0 (mesma correção nos cartões de traços
   empilhados). `adaptar()` também atualiza os valores, para a RD não
   manter '(média …)' ao abrir já estreito.
2. **Sobreposição em Vitais e proteção**: botão 'Restaurar PV e PF' e a
   nota tinham linha fixa (2 e 3); empilhando os editores em 1 coluna,
   PF/RD caíam nas mesmas linhas. Grupos responsivos ganharam
   **seguidores** (`_registrar_grupo(..., seguidores=[...])`): botão/nota
   fluem depois da última linha do grupo. Aplicado em Vitais, Ajustes,
   formulários de perícia/traço/item e ajustes de defesa.
3. **Frase cortando nas bordas** (estado vazio 'Abra uma aventura' e
   notas): `wraplength` fixo maior que o cartão (520/620/780…), ampliado
   pela escala de 125%. Novo `quebra_dinamica()` em `widgets.py`: quebra
   acompanha a largura real via `<Configure>`, nascendo com wraplength
   pequeno para não inflar a largura pedida. Aplicado a estado vazio,
   notas, linhas de lista e painel de ataque.

Conferido em capturas 480×800, 650×800, 1366×768 e 1920×1080 (editor
rolado até Vitais, 4 abas, estado vazio) em `capturas-estreito-depois/`,
antes em `capturas-estreito-antes/`. Teste de geometria novo:
`tests/test_estreito.py`. Suíte: **117 testes OK**.

## Navegação inferior no modo recolhido (2026-12-30, pedido do Erik)

Quando a barra lateral está recolhida — estreito/toque ou recolhimento
manual no largo/médio — ela sai da esquerda e vira **menu de navegação
na parte de baixo**, estilo aplicativo de celular: Sessões, Escudo,
Personagens, Biblioteca e **Mais**, ícones com rótulo curto, tela ativa
com indicador e texto em dourado, alvos de toque ≥44 px.

Convivência decidida:
- A **barra de testes 3d6 fica acima** da navegação inferior; a
  navegação é a última linha da janela. Ela ocupa linha própria da
  grade, fora da área de rolagem — conteúdo nunca fica escondido atrás.
- O rodapé de status some no modo recolhido; **Desfazer** e as ações da
  lateral (Buscar, Nova sessão, Salvar, Exportar mesa e, no recolhimento
  manual, Expandir menu lateral) vão para o menu **Mais**, que abre para
  cima para não sair da tela.
- No **editor**, navegação inferior, 3d6 e rodapé somem juntos; a saída
  é o **← Voltar** (e Cancelar/Aplicar). Fechar o editor restaura tudo.
- Largo/médio expandido: lateral normal à esquerda, como antes.
  Cruzar o ponto de quebra redimensionando troca a casca sem deformar
  nem rolagem horizontal.

Conferido em capturas 480×800, 650×800, 1366×768 (incl. recolhimento
manual) e 1920×1080, páginas principais e editor, em
`capturas-nav-inferior/`. Teste novo: `tests/test_nav_inferior.py`;
testes de layout/pontos atualizados para a nova casca. Suíte:
**118 testes OK**.

## Rolador recolhido + Bibliotecas modulares (2026-12-30, pedido do Erik)

**Rolador de dados recolhido:** a barra de testes 3d6 não ocupa mais
altura permanente. Ela vira a aba **🎲 Testes** (com o último resultado
ao lado, quando há); clicar expande o painel empurrando o conteúdo —
linha própria da grade, nunca sobrepõe — e clicar de novo recolhe.
Personagem, alvo, modificador e histórico sobrevivem a recolher.
**Ctrl+Enter** expande e rola. No editor, o rolador some junto da
navegação, como antes, preservando o estado ao voltar.

**Nova aba Bibliotecas** (lateral e navegação inferior; a antiga virou
"Biblioteca de inimigos"/"Inimigos"): pacotes modulares de campanha com
itens, perícias, vantagens, desvantagens e **pacotes prontos**
(arquétipos). Dá para criar biblioteca vazia, adicionar/editar/remover
entradas pela interface (pacote se compõe marcando entradas da própria
biblioteca), importar/exportar arquivo, remover com confirmação e
Desfazer (lixeira), e **ativar/desativar por mesa**: com mesa aberta o
botão vale para aquela mesa; sem mesa, vira o padrão das mesas novas.
Mesa antiga sem o campo usa as bibliotecas marcadas como padrão.

**Uso na ficha:** no editor, "Do catálogo…" nas seções de perícia, traço
(vantagens/desvantagens) e item abre busca nas bibliotecas ativas e
insere já preenchido; "Pacote pronto…" aplica traços/perícias/itens de
uma vez, sem duplicar perícia existente e sem mudar os pontos iniciais
(estouro vira aviso ⚠, como no resto do editor). Digitar manualmente
continua como antes.

**Biblioteca básica DDCA/GURPS** vem semeada na primeira abertura (8
itens de campo, 8 perícias, 5 vantagens, 5 desvantagens, 3 pacotes:
Agente de campo, Investigador, Suporte e contenção), descrições
próprias e curtas. Desativável/removível como qualquer outra; removida,
não volta sozinha.

**Formato do pacote** (`escudo-biblioteca` v1), para criar bibliotecas
à mão ou compartilhar — um JSON por biblioteca, guardado em
`dados/bibliotecas/<id>.json`, separado das mesas:

```json
{"formato": "escudo-biblioteca", "versao": 1,
 "biblioteca": {"id": "minha-campanha", "nome": "Minha campanha",
   "descricao": "...", "autor": "...", "versao": "1.0", "ativa": true,
   "itens": [{"nome": "Lanterna", "peso": 0.3, "custo": 40,
              "quantidade": 1, "descricao": "..."}],
   "pericias": [{"nome": "Investigação", "atributo": "IQ",
                 "dificuldade": "Média", "pontos": 4, "descricao": "..."}],
   "vantagens": [{"nome": "Sorte", "pontos": 15, "descricao": "..."}],
   "desvantagens": [{"nome": "Curiosidade", "pontos": -5, "descricao": "..."}],
   "pacotes": [{"nome": "Agente de campo", "descricao": "...",
     "tracos": [{"nome": "Patrono (DDCA)", "tipo": "Vantagem", "pontos": 15}],
     "pericias": [{"nome": "Observação", "atributo": "Percepção",
                   "dificuldade": "Média", "pontos": 4}],
     "itens": [{"nome": "Lanterna", "peso": 0.3, "custo": 40}]}]}}
```

Regras: `id` é slug/UUID (vira o nome do arquivo); vantagem exige
pontos > 0, desvantagem < 0; custo de perícia 1, 2, 4, 8, 12…; ids de
entrada são opcionais (gerados na importação). **Mesa exportada** leva
inteiras as bibliotecas ativas ligadas a ela; importar a mesa traz o
catálogo junto (as que já existem aqui são mantidas).

Conferido em capturas largo/estreito em `capturas-bibliotecas/`
(Bibliotecas, rolador recolhido/expandido, catálogo de pacotes no
editor, navegação inferior com a nova aba). Testes novos:
`tests/test_bibliotecas.py`. Suíte: **125 testes OK**.

## Armas, RD geral e catálogo (2026-12-30, correções do Erik)

**Dano de arma editável:** a causa era a validação — arma muscular só
aceitava `GdP`/`GeB±`, então corrigir o dano de uma arma registrada para
dados fixos (ex.: `2d+2`) era recusado. Agora o campo **Dano editável**
aceita `GdP`/`GeB±` (acompanha a ST) ou dados fixos (`2d+2`, `1d-1`,
`6dx2`) em qualquer categoria muscular; arma de fogo continua exigindo
dados fixos. O diálogo mostra prévia com a ST da ficha e ganhou
**Alcance** e **Mãos** (1 ou 2), que vão para o cartão, exportação e
ficha imprimível. Ataques básicos continuam automáticos.

**RD geral sem peça:** em Armaduras, escolher **RD geral (corpo todo)**
dispensa selecionar peça/localização — aparece um campo único de RD
(com opção flexível para trauma contundente) e a lista de locais some.
Grava `rd_geral` na armadura, protege qualquer localização atingida,
soma como camada com peças por localização, entra na RD média e no
trauma, e pode ser editado/removido como qualquer armadura. O
`Corpo todo` antigo continua abrindo e é convertido ao salvar.

**Catálogo de armas e armaduras:** o formato modular ganhou as
categorias `armas` e `armaduras`. Arma: nome, categoria, peso/custo,
alcance, mãos, Acc/CdT/Rcl e `perfis[{nome, dano, tipo_dano, nh_manual,
aparar_mod}]` (atalho: `dano`/`tipo_dano` no topo viram um perfil).
Armadura: peso/custo, camada, cobertura e `rd_geral` sem peça ou
`protecoes[{local, rd, rd_secundaria, tipos_secundarios, flexivel}]`
(atalho: `rd` no topo = RD geral). Na aba Armas & Armaduras do editor,
**Arma do catálogo…** e **Armadura do catálogo…** inserem das
bibliotecas ativas já preenchidos e editáveis depois (inclusive o
dano), sem tocar a biblioteca. A biblioteca básica foi semeada com
4 armas (cassetete, faca, pistola, espingarda de contenção) e
3 armaduras (colete, jaqueta reforçada, traje RD geral); bibliotecas
básicas já gravadas no PC ganham as categorias vazias e podem receber
entradas pela tela Bibliotecas ou reimportando o pacote.

Testes novos: `tests/test_armas_rd_catalogo.py` (dano editável,
exportar/importar/HTML, RD geral sem peça em todo local somando com
peça, criar/editar/remover, catálogo inserir e editar, diálogos na
interface). Capturas em `capturas-armas-rd/`.

## Versão 3.2.0 — aba Sobre, logo e ícone (2026-12-30)

**Versão única:** `gurps/__init__.py:__version__ = "3.2.0"`, exposta como
`gurps.marca.VERSAO_APP` e mostrada no título da janela, na lateral e na
aba Sobre. O iniciador e o LEIA_ME acompanham o mesmo número.

**Aba Sobre:** nova página na navegação lateral e inferior (e no menu
Mais), com logo, versão, o que é o app (gerenciador de mesa GURPS com
bibliotecas modulares tipo mini data packs), principais recursos, onde
os dados ficam (pasta `dados` local, sem internet) e créditos.

**Logo e ícone:** a partir da arte do Erik (dados poliédricos em anel),
tratada sem distorção em `assets/`: logo transparente branca e dourada
(`#D9B878`, a cor de destaque do app) em 40–512 px e original recortada,
ícone quadrado fundo escuro com a logo dourada (`icone-*.png`) e
`escudo-do-mestre.ico` multi-tamanho (16–256). A logo aparece na lateral
e no Sobre; o ícone é aplicado na janela (`iconbitmap`/`iconphoto` em
`gurps/marca.py:aplicar_icone`) e no `GERAR_EXE.bat`
(`--icon` + `--add-data "assets;assets"` para o PyInstaller levar os
arquivos no --onefile; `pasta_assets()` resolve via `sys._MEIPASS`).

Testes novos: `tests/test_sobre_logo.py` (versão única, assets, .ico
multi-tamanho, logo transparente, Sobre na navegação com logo).
Capturas em `capturas-sobre-logo/`.

## Crédito e APK Android (2026-12-30)
- Crédito trocado para “Apenas Erik” no Sobre do desktop, no publicador do instalador (instalador.iss), no Sobre do Android e no certificado de assinatura do APK. O nome completo não aparece no app nem no instalador.
- APK v1 3.2.0 gerado: app Android leve em WebView (HTML/JS em android/app/src/main/assets/www), compilado sem Gradle (aapt2/javac/d8/zipalign/apksigner), assinado v2/v3 com chave própria em android/escudo-release.keystore. Importa mesas/fichas JSON do desktop, mostra ficha completa, ajuste rápido de PV/PF, rolador 3d6 e Sobre. Detalhes e recompilação em COMO_GERAR_APK.md.
