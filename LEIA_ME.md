# Escudo do Mestre — GURPS 4ª Edição · Versão 3.2.0

Aplicativo desktop em português com CustomTkinter e tema escuro. Esta versão
separa **sessões**, **hub da cena**, **editor de fichas** e **biblioteca de inimigos**.
Inclui equipamentos, ordem manual de turnos e resolução de ataques por etapas.

## Instalar e abrir

Requer Python **3.10 ou superior**, Tk e uma sessão gráfica desktop.
Extraia **todo o ZIP**, mantendo a pasta `gurps` junto de `escudo_gurps.py`.
Na pasta extraída, execute:

```bash
python -m pip install -r requirements.txt
python escudo_gurps.py
```

No Windows, pode usar `py` em vez de `python`; no macOS/Linux, `python3`.
No Linux, caso Tk não esteja instalado, instale o pacote `python3-tk` da sua distribuição.
Após instalar as dependências, o aplicativo funciona sem internet.

Para conhecer duas sessões e modelos de demonstração:

```bash
python escudo_gurps.py --dados dados_exemplo
```

Sem esse argumento, seus dados ficam na pasta `dados`, ao lado do iniciador.
Você também pode escolher outra pasta:

```bash
python escudo_gurps.py --dados "D:/Minhas campanhas/GURPS"
```

## Gerar um .exe no Windows

Extraia o ZIP completo e dê dois cliques em **GERAR_EXE.bat**. É necessário Python
3.10+ e internet para instalar as dependências de compilação. O script usa um
ambiente separado e gera **dist/Escudo_do_Mestre.exe**. Instruções e comandos
alternativos estão em **COMO_GERAR_EXE.md**.

No executável, a pasta `dados` fica ao lado do `.exe`; no código fonte, permanece
ao lado de `escudo_gurps.py`. Essa separação mantém seus JSON fora da extração
 temporária de `--onefile`. Para continuar mesas existentes, copie a pasta `dados`
antiga para junto do `.exe`, mantendo uma cópia de segurança. `--dados` continua
permitindo escolher outra pasta. A geração do `.exe` deve ocorrer no Windows.

## Etapa A — visual e UX

Leia **ETAPA_A.md** para as correções da revisão 3.1.1 e o teste manual de cinco minutos.
O menu lateral pode ser recolhido, o painel de ficha tem largura ajustável e as
janelas auxiliares permitem redimensionar e ampliar.
Esta entrega inclui apenas a etapa visual. Imagens, ataques básicos/RD uniforme e
intercâmbio individual de fichas são as etapas B, C e D, ainda não incluídas.
Os cálculos existentes de combate, armas, RD por localização e carga foram mantidos.

O formato JSON continua na versão 3. Arquivos das versões 1 e 2 continuam aceitos
pelos importadores existentes e recebem os padrões da versão 3 automaticamente.
Os estados novos `Caído` e `Concentrando` são preservados ao salvar nesta edição.
O aplicativo antigo não reconhece esses dois estados; mantenha uma cópia dos dados
originais se pretender voltar à versão antiga. Os novos estados são marcadores de
cena, sem aplicar modificadores de postura automaticamente.

Para continuar uma mesa, abra a pasta de dados existente com `--dados` ou copie
sua pasta `dados` para junto do novo iniciador. Não substitua a pasta pelos exemplos.

## O novo fluxo

1. **Sessões:** crie uma sessão com nome e campanha opcional. Abra seu escudo.
   Cada sessão tem seu próprio elenco, cena, PV/PF, status, turnos e histórico.
2. **Personagens:** clique em **Criar ficha**. A ficha abre em um painel lateral sobre a lista,
   com atributos, perícias/traços, inventário e a aba **Armas & Armaduras**. **Aplicar ficha** confirma o
   rascunho; cancelar não altera o personagem original.
3. **Escudo da Sessão:** abra **+ Adicionar** e use **+ Do elenco** para escolher quem está em cena.
   Jogadores, aliados, inimigos e neutros aparecem na mesma área, identificados
   por equipe. Os cartões mostram atributos, PV/PF atuais, barras de recursos,
   status, Velocidade, defesas, movimento e dano. O menu **⋯ → Consultar** abre uma ficha de
   referência, e **Editar ficha** abre o editor completo.
4. **Modo de Combate:** ative o botão no topo do escudo. Os cartões são ordenados
   por Velocidade e depois DX; o ator ativo recebe destaque. Avance turnos,
   use **↑ / ↓** nos cartões ou inicie um novo encontro.
   **Abrir painel** mostra a resolução rápida de ataques.
5. **Biblioteca de Inimigos:** crie e edite modelos, ou use **Salvar como ficha modelo**
   em uma ficha do elenco. No escudo, escolha o modelo, informe a quantidade e
   clique em **Adicionar à cena**. Também é possível adicionar pela biblioteca, no menu ⋯.
6. **Salvar sessão** (Ctrl+S) grava a sessão ativa. Trocar ou criar uma sessão
   salva automaticamente as alterações válidas da anterior. Um erro de gravação
   impede a troca, preservando o estado em memória.

**A biblioteca é compartilhada; as fichas adicionadas à cena são independentes.**
Cada cópia recebe IDs próprios, nome numerado, PV/PF cheios e status Pronto.
Ferir uma cópia não altera suas irmãs, o modelo ou outras sessões. Editar ou
excluir a ficha modelo também não altera cópias existentes.

## Descrições sem poluir a ficha

Na calculadora de perícias, **Descrição da perícia…** abre um campo multilinha
antes da inclusão. Na área de traços, **Descrição do traço…** faz o mesmo para
vantagens, qualidades, desvantagens e peculiaridades. Depois de adicionar, clique
em **Detalhes…** ou no nome para visualizar e editar o texto.

No escudo, **Consultar** lista perícias e traços; clicar abre a descrição em modo
de leitura. As descrições são salvas no JSON e acompanham cópias, modelos e
importações/exportações. O limite é 20.000 caracteres por descrição.

## Cenas e encontros

- **Sair da cena** remove somente a participação atual. A ficha continua no elenco.
- **Excluir ficha** remove o personagem daquela sessão, inclusive da cena/combate.
- **Desativar combate** pausa a sequência, mantendo participantes, rodada, turno,
  recursos e status. Ao reativar, o ator corrente é preservado, se continuar em cena.
- Inimigos podem ser preparados antes do combate ou adicionados durante o encontro.
  Em ordem automática, novos participantes são ordenados por Velocidade/DX.
  Em ordem manual, entram no **final da fila**, preservando o turno ativo e as posições existentes.
- **Ordenar por Velocidade/DX** mantém o ator atual e a rodada. Mudanças de atributos no
  editor não deslocam automaticamente uma rodada já em andamento. Esse botão volta
  ao modo automático. **↑ / ↓** ativa ordem manual sem mudar o ator
  atual nem a rodada; os botões das extremidades ficam desabilitados.
- **Novo encontro** retorna à rodada 1 e ao primeiro ator, mantendo a ordem manual, PV/PF e status.
- Remover o ator ativo transfere a vez ao próximo participante. Cena vazia não gera erro.
- Empate total em Velocidade/DX mantém a ordem da cena. O mestre pode decidir quais
  personagens entram e saem; não há remoção automática por PV baixos ou status.
- O rolador usa apenas personagens em cena. As últimas 100 rolagens são salvas
  **na própria sessão**, sem misturar históricos de campanhas diferentes.
- Os cartões usam até três colunas em janelas maiores, duas em larguras intermediárias
  e uma coluna em áreas estreitas. As listas e páginas têm rolagem vertical.

## Sessões independentes e continuidade de campanha

Use **Duplicar sessão** para preparar uma próxima sessão com os mesmos personagens
e estado inicial. A cópia recebe nova identidade; os IDs dos personagens e suas
referências de cena/combate são remapeados. Alterações futuras ficam isoladas.
A duplicação mantém PV/PF, status, cena, rodada e histórico de origem como ponto
de partida. O nome da campanha agrupa a busca; não cria vínculos mutáveis entre fichas.

**Renomear ativa…** altera o nome/campanha da sessão aberta. **Recarregar ativa…**
permite descartar alterações locais e reabrir o arquivo, inclusive após uma edição
externa. **Exportar sessão…** cria um JSON portátil; importar esse JSON cria uma
nova sessão, sem sobrescrever a original.

## Importar a versão anterior

Na tela **Sessões**, clique em **Importar JSON antigo (v1)** e escolha o
`personagens.json` usado anteriormente. A importação cria uma nova sessão e
mantém o arquivo original intacto. Preserva fichas, pontos, PV/PF e ordem/rodada
de combate. Perícias e traços antigos recebem descrição vazia.

Se havia um combate salvo, seus participantes entram em cena e o combate fica
ativo. Caso contrário, todas as fichas importadas entram em cena em modo livre.
NPCs antigos são inicialmente classificados como Inimigo; ajuste a equipe no cartão.

Também é possível importar pela linha de comando:

```bash
python escudo_gurps.py --arquivo caminho/personagens.json
```

Cada execução com `--arquivo` cria **outra** sessão importada. Depois da primeira
importação, abra normalmente sem esse argumento. Um exemplo v1 está em
`exemplos/personagens_v1.json`.

## Atualizar da versão 2

Extraia esta versão em outra pasta e abra com `--dados` apontando para a pasta
`dados` que você já usava. O leitor aceita sessões e biblioteca v2 e v3; não é
preciso recriar o elenco. Campos novos começam vazios. Ao salvar, grava v3 e
mantém o arquivo anterior no `.json.bak`. A versão 2 do aplicativo não deve ser
usada para editar os arquivos já gravados pela versão 3.

Itens antigos continuam como inventário comum: o programa não tenta adivinhar
arma, RD ou perícia a partir do nome. Para convertê-los, cadastre a arma/armadura
na aba nova e remova o item comum correspondente para não contar peso duas vezes.
Essa conversão já foi feita nos dados fictícios de demonstração.

## Armas, armaduras e defesas

1. Cadastre as perícias na ficha. Na aba **Armas & Armaduras**, use **+ Arma**.
2. Informe nome, peso total e preço. **Carregada** inclui o peso; **Equipada**
   disponibiliza a arma para atacar/aparar. Uma arma guardada ainda pode pesar
   se continuar carregada. Não é permitido equipar uma peça deixada fora da carga.
3. Um perfil guarda nome, perícia vinculada, dano e tipo. Uma espada pode ter
   Balanço `GeB+1 cut` e Ponta `GdP imp`; ambos pertencem à mesma peça e peso.
   **Guardar este perfil** confirma o formulário; **+ Novo perfil** prepara outro.
   **Aplicar equipamento** também guarda o perfil em edição antes de confirmar.
4. Se não houver uma perícia comprada, escolha **NH informado / predefinido** e
   registre o valor decidido pelo mestre. O aplicativo não calcula predefinidos.
   NH vinculado acompanha alterações no atributo; NH informado é um valor fixo.
5. Corpo a corpo e distância muscular usam `GdP`, `GeB`, `GdP-1`, `GeB+2` etc.
   Armas de fogo usam dano fixo como `2d+2`, `3d6-1`, `6dx2`; ST não o altera.
   Acc, CdT e Rcl são campos próprios de armas de fogo. Acc **não** é somada
   automaticamente: inclua o bônus apropriado após Mirar no modificador do teste.
6. Para **Aparar**, informe o modificador do perfil (0 é válido); vazio significa
   que não permite aparar. O valor é `NH/2`, arredondado para baixo, `+3+mod.`.
   Na área de escudo, escolha sua perícia de Escudo equipada: Bloqueio usa a mesma
   base `NH/2+3`, com ajuste próprio. Cadastre o peso do escudo no inventário comum.
   BD e ajustes de Esquiva/Bloqueio são explícitos, sem interpretar vantagens por nome.
7. Em **+ Armadura**, marque os locais cobertos e informe RD, como `4`, `4/2` ou
   `4/2*`. A segunda RD é usada apenas para os códigos listados naquela linha:
   por exemplo, malha `4/2*` com `cr`; colete balístico pode usar `cr, imp`, conforme
   as notas da peça. O `*` ou a caixa **Flexível** ativa a flexibilidade.
8. O peso é total por peça, não por local. **Equipada / vestida** ativa a proteção.
   Camadas de número maior ficam externas: uma placa externa pode absorver parte
   do golpe antes de atingir um colete flexível. Órgãos vitais usam RD do tronco;
   o crânio recebe seus 2 pontos naturais adicionais, sem adicioná-los ao capacete.

Os exemplos são editáveis e não substituem as tabelas de equipamento do livro.
O aplicativo impede remover uma perícia ainda vinculada a arma/Bloqueio; altere
primeiro o vínculo. Cópias de sessões e inimigos remapeiam também esses vínculos.

## Resolver um ataque

No Escudo, ative o combate e clique em **Abrir painel**. Ele fica recolhido quando
não é necessário. A ordem manual dos turnos não limita o atacante selecionável,
permitindo ações de Esperar e outras decisões do mestre.

1. Escolha atacante, defensor, perfil e **local visado antes do teste**. O redutor
   do local já é aplicado; não o inclua novamente no modificador situacional.
   Informe dados físicos como `3 4 5`, ou deixe vazio para rolar 3d6.
2. Um acerto normal abre a defesa ativa. Escolha Esquiva, Aparar ou Bloqueio,
   conforme disponíveis, e role/registre três dados. **Alvo sem defesa / abriu mão**
   cobre ataques inesperados e outras decisões do mestre. Defesa bem-sucedida
   encerra a ação. Balas comuns só permitem Esquiva; exceções sobrenaturais ou
   técnicas especiais precisam de adjudicação fora desse fluxo básico.
3. Um acerto decisivo pula a defesa. Resolva os efeitos na tabela apropriada do
   livro e marque a confirmação; use dano bruto e ajustes excepcionais quando
   a tabela modificar o dano/RD. As tabelas completas não são reproduzidas.
4. Role o dano da arma ou informe seu total. O painel mostra a RD por local/tipo,
   penetração, multiplicador, trauma e ferimento final antes de tocar nos PV.
5. **Descontar dos PV do alvo** aplica uma única vez. O botão fica desativado,
   o cartão é atualizado e o histórico registra o cálculo e PV antes/depois.
   Use **Nova ação** para o próximo golpe. Mudar campos da prévia exige recalcular;
   mudar a ficha/status ou tirar alguém da cena exige reiniciar a ação.

Cada ação resolve **um golpe ou projétil**, não uma rajada inteira. CdT/Rcl ficam
registrados para consulta; quantidade de acertos de fogo rápido, munição, distância,
penetração de armadura por divisor e manobras não são calculados automaticamente.
Para uma rajada, determine ataques, defesa e acertos conforme B373/B408; aplique
os ferimentos de cada projétil conforme o resultado, sem repetir testes independentes
como se cada projétil fosse um novo ataque. O painel básico não substitui essa regra.

Ataques encerrados sem dano e ferimentos aplicados entram no histórico da sessão.
Prévia/rolagem em andamento é um rascunho de tela e **não é persistida**; conclua-a
antes de trocar sessão, pausar combate ou fechar. Aplicar um ataque não avança o
turno: **Próximo turno** continua sob controle do mestre.

### Cálculo e exceções automatizadas

| Regra | Comportamento |
| --- | --- |
| Penetração | `máx(0, dano bruto − RD)`; RD varia por local e tipo, somando peças vestidas. |
| Ferimento | Multiplicador do tipo/local, arredondado para baixo; mínimo 1 se algum dano penetra. |
| Tipos | cr e pi ×1; pi− ×0,5; cut e pi+ ×1,5; imp e pi++ ×2. |
| Crânio | +2 RD óssea; multiplicador final ×4 para os tipos disponíveis. |
| Pescoço | cr ×1,5 e cut ×2; demais tipos mantêm seu multiplicador. |
| Órgãos vitais | imp e variantes pi ×3; tipos incompatíveis são recusados no painel. |
| Membros | imp, pi+ e pi++ passam a ×1; limite por golpe de `PV/2` arredondado para baixo +1. |
| Mãos/pés | Mesmos ajustes de tipo; limite `PV/3` arredondado para baixo +1. |
| Flexível | Somente se todo o dano for detido: 1 PV a cada 5 cr ou 10 cut/imp/pi completos; não soma à penetração nem recebe multiplicador. |
| Camadas | Para trauma, só o dano que passou pelas camadas externas pode alcançar a camada flexível. |
| Rolagem de dano | Mínimo de zero para cr; um para os outros tipos suportados, antes da RD. |
| Local errado por 1 | Crânio, rosto, pescoço, virilha ou vitais: acerta o tronco; falhas automáticas permanecem falhas. |
| Defesas | Incluem carga, BD e ajustes registrados; Esquiva também cai com PV/PF abaixo de 1/3. Atordoado dá −4; Inconsciente/Morto não oferecem defesa. |

As regras de local pressupõem um **humanoide comum**. Avisos indicam ferimento
grave/incapacitante, mas não alteram automaticamente estado, consciência, morte,
choque, sangramento, mutilação ou membros já lesionados. Ajustes excepcionais
substituem a RD **total** (inclusive a óssea) e/ou multiplicador, com indicação na
prévia. Anatomia especial, Tolerância a Ferimentos e regras de suplementos exigem
adaptação pelo mestre. Não se aplicam regras de olhos, localização aleatória,
armadura parcial, armaduras com divisores ou ataques de área automaticamente.

## Organização dos arquivos

| Local | Conteúdo e isolamento |
| --- | --- |
| `dados/sessoes/<UUID>/sessao.json` | Uma sessão; seu objeto `escudo` contém `personagens`, `em_cena`, `modo_combate`, `combate` e `historico`. |
| `dados/sessoes/<UUID>/sessao.json.bak` | Última versão anterior à gravação dessa sessão. |
| `dados/biblioteca/inimigos.json` | Modelos compartilhados, sem vínculos de estado com instâncias. |
| `dados/biblioteca/inimigos.json.bak` | Backup anterior da biblioteca. |
| `dados_exemplo/` | Campanhas e modelos fictícios para demonstração, usados somente com `--dados dados_exemplo`. |

Não há um índice global que precise ser gravado junto de uma sessão. A tela
Sessões lê o catálogo das pastas e mantém apenas seus metadados; só a sessão
aberta é mantida como estado de trabalho. Salvar uma sessão não grava nas demais.
O formato v3 tem versão explícita e IDs de sessão validados antes de compor caminhos.

Gravações usam arquivo temporário na mesma pasta e substituição atômica. Arquivos
corrompidos são preservados; uma sessão danificada não impede abrir outras sessões.
Biblioteca corrompida bloqueia sua gravação, mas não bloqueia as sessões existentes.
Alterações externas são detectadas antes de salvar para evitar sobrescritas silenciosas.

Para recuperar uma sessão, use **Importar sessão (v2/v3)** selecionando seu `.json.bak`;
será criada uma nova sessão recuperada. Para recuperar a biblioteca, feche o app,
preserve o arquivo danificado com outro nome e copie seu `.bak` para `inimigos.json`.
Use uma instância do aplicativo por pasta de dados: a detecção de conflito não é
um bloqueio contra duas gravações rigorosamente simultâneas.

## Persistência e rascunhos

- Edições de fichas só entram na sessão ao usar **Aplicar ficha**. Isso marca a
  sessão como alterada; use **Salvar sessão** para gravar imediatamente.
- PV/PF e status alterados no hub atualizam o estado da sessão em memória.
- Mudanças da biblioteca são gravadas ao confirmar o modelo ou sua descrição.
- Trocar de sessão salva a anterior automaticamente; fechar oferece salvar,
  descartar ou cancelar se houver alterações.
- Campos numéricos inválidos ficam destacados e bloqueiam operações que
  descartariam seu conteúdo. PV/PF podem ser negativos, mas não excedem os máximos.
- Peso, preço e Velocidade aceitam vírgula ou ponto decimal, sem separador de milhares.

## Regras mantidas e limites da automação

| Tema | Comportamento |
| --- | --- |
| Atributos | Base 10; ST/HT: 10 pts por nível; DX/IQ: 20. Reduções devolvem pontos; mínimo operacional: 1. |
| Secundárias | PV = ST + mod.; PF = HT + mod.; Vontade/Percepção = IQ + mod.; custos 2/3/5/5 pts por nível. |
| Velocidade/Deslocamento | (HT+DX)/4 + mod. comprado em passos de 0,25; Deslocamento é a parte inteira + mod. próprio. |
| Carga | BC = ST²/10 kg; cinco faixas até 1/2/3/6/10 × BC; penalidades de Esquiva e movimento automáticas. |
| Perícias | Fácil/Média/Difícil/Muito Difícil; custos 1, 2, 4, 8, 12… Pontos investidos são mantidos quando muda o atributo. |
| Pontos | Atributos, ajustes, perícias e traços compõem o balanço contra os pontos iniciais de cada ficha. |
| Testes | NH efetivo inclui modificador; 3d6, margem e classificação; 17 sempre falha, 18 sempre é crítico. |
| Dano | Tabela ST 1–40; patamares 45, 50…100. Entre patamares adota a linha inferior. Acima de 100: +1d por cada 10 ST completos. |

Lesões e fadiga abaixo de 1/3 recebem destaque visual. Os valores mostrados nos
cartões e no inventário incluem somente **carga**; o painel de ataque aplica os
ajustes adicionais de defesa descritos acima. Acima de 10×BC, o deslocamento normal
é zero e o aplicativo avisa; a Esquiva mantém o redutor de carga −4. Os marcadores
de estado são definidos pelo mestre e nunca removem alguém automaticamente da cena.
No painel, Atordoado aplica −4 à defesa e Inconsciente/Morto não oferecem defesa.
Mudar máximos de PV/PF preserva a quantidade de pontos perdidos.

Não interpreta efeitos pelo nome da vantagem/desvantagem, não impõe limites de
campanha e não calcula técnicas, predefinidos, curingas, Talentos, choque, morte ou consciência. O modificador situacional serve para os ajustes de cada
teste. Os modelos de demonstração são exemplos editáveis, não um bestiário oficial.

## Arquitetura do código

| Módulo | Responsabilidade |
| --- | --- |
| `escudo_gurps.py` | Inicialização e argumentos de linha de comando. |
| `gurps/caminhos.py` | Local persistente dos JSON no código fonte e no executável. |
| `gurps/modelo.py` | PersonagemGURPS, perícias/traços, cálculos, 3d6 e sequência básica de combate. |
| `gurps/sessoes.py` | Sessão, escudo, elenco/cena, equipes/status, duplicação e modelos/instâncias independentes. |
| `gurps/armazenamento.py` | Persistência v3 (leitura v2/v3), catálogo, arquivos isolados e importação/exportação. |
| `gurps/legado.py` | Compatibilidade com JSON v1. |
| `gurps/app.py` | Navegação e coordenação das ações do usuário. |
| `gurps/janelas.py` | Dimensionamento, controles de ampliação e entrada de texto redimensionável. |
| `gurps/apresentacao.py` | Navegação, layouts das páginas, busca global e estados vazios. |
| `gurps/ux.py` | Avatares, ícones, menus, tooltips e comandos de desfazer. |
| `gurps/hub.py` | Cartões da cena, controles manuais de turnos e rolador. |
| `gurps/equipamentos.py` | Armas, perfis, armaduras, RD, peso e expressões de dano. |
| `gurps/resolucao.py` | Estados do ataque, defesas, ferimentos e aplicação única. |
| `gurps/editor_equipamentos.py` | Formulários e listas de equipamento. |
| `gurps/painel_ataque.py` | Assistente de ataque dentro do hub. |
| `gurps/editor.py` | Rascunho transacional e confirmação/cancelamento de fichas. |
| `gurps/layout_ficha.py` | Formulários e listas do editor. |
| `gurps/dialogos.py`, `gurps/widgets.py` | Consulta, descrições e componentes visuais reutilizáveis. |

O domínio e os repositórios não dependem de Tk. A interface não contém fórmulas
duplicadas de GURPS; consulta os modelos para obter características e custos.

## Verificação

```bash
python -m unittest discover -v
```

**88 testes aprovados** em Python 3.12, CustomTkinter 5.2.2 e Tk/Linux: 83 de regras,
persistência e isolamento, mais cinco fluxos de integração com widgets reais. O teste
gráfico é ignorado no Linux sem `DISPLAY` ou quando falta CustomTkinter.

Cobertura: cálculos e 216 combinações de 3d6 em NH 10; descrições; migração v1;
serialização v2/v3; sessões isoladas; cópias profundas; exclusão/edição de modelos;
inserção em combate preservando o turno; pausa; JSON corrompido; backups; conflitos;
falhas de gravação; editor sem mutação antes de confirmar; troca entre sessões;
cartões e layout reduzido; dano por tipo/local, RD dupla, trauma flexível e camadas;
aplicação única de dano, referências de perícias em cópias, ordem manual persistida;
formulários de equipamentos e resolução de ataque pelos controles reais; rolagem em
12 participantes, alternância de largura, limpeza dos eventos de roda, barra fixa,
painel lateral, atalhos, persistência dos novos status e desfazer sem reverter outros atores. Os testes
usam diretórios temporários. Validação gráfica feita no Linux; Windows/macOS não
foram executados neste ambiente.

Ferramenta independente e não oficial. GURPS é uma marca da Steve Jackson Games.
Referências: GURPS Basic Set 4e, B16–17, B170, B269–287, B345–348, B369–381,
B398–400 e B419–426. [Página oficial do Basic Set](https://www.sjgames.com/gurps/books/basic/).
[Documentação do CustomTkinter](https://customtkinter.tomschimansky.com/documentation/widgets/scrollableframe/).
