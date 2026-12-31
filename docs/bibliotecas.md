# Bibliotecas modulares

Uma biblioteca é um mini data pack de campanha: um pacote com itens,
perícias, vantagens, desvantagens, armas, armaduras e pacotes prontos de
arquétipo. Você ativa as bibliotecas de cada mesa e, no editor de ficha,
insere entradas do catálogo já preenchidas, em vez de digitar tudo de novo.

Na aba **Bibliotecas** dá para criar uma biblioteca vazia, adicionar, editar
e remover entradas pela interface, importar e exportar o arquivo, e remover
com confirmação e Desfazer. Com uma mesa aberta, ativar ou desativar vale
para aquela mesa; sem mesa aberta, vira o padrão das mesas novas.

No editor, **“Do catálogo…”** nas seções de perícia, traço, item, arma e
armadura busca nas bibliotecas ativas e insere preenchido, editável depois,
inclusive o dano da arma. **“Pacote pronto…”** aplica traços, perícias e
itens de uma vez, sem duplicar perícia existente e sem mudar os pontos
iniciais da ficha; se estourar o orçamento, o editor avisa.

A biblioteca básica que acompanha o programa traz itens de campo, perícias,
vantagens, desvantagens, armas, armaduras e pacotes prontos de exemplo, com
descrições próprias e curtas. Ela pode ser desativada ou removida como
qualquer outra; removida, não volta sozinha.

## Formato do pacote

Um JSON por biblioteca, no formato `escudo-biblioteca` versão 1, para criar
à mão ou compartilhar:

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
   "armas": [{"nome": "Cassetete", "peso": 0.5, "custo": 20,
              "alcance": "C,1", "maos": 1, "dano": "GeB+1",
              "tipo_dano": "contusão", "descricao": "..."}],
   "armaduras": [{"nome": "Colete", "peso": 4, "custo": 400,
                  "rd_geral": 4, "descricao": "..."}],
   "pacotes": [{"nome": "Agente de campo", "descricao": "...",
     "tracos": [{"nome": "Patrono", "tipo": "Vantagem", "pontos": 15}],
     "pericias": [{"nome": "Observação", "atributo": "Percepção",
                   "dificuldade": "Média", "pontos": 4}],
     "itens": [{"nome": "Lanterna", "peso": 0.3, "custo": 40}]}]}}
```

Regras do formato:

- `id` é um slug ou UUID e vira o nome do arquivo da biblioteca.
- Vantagem exige pontos maiores que zero; desvantagem, menores que zero.
- Custo de perícia segue a tabela usual: 1, 2, 4, 8, 12…
- Arma aceita atalho `dano` e `tipo_dano` no topo, que vira um perfil de
  dano; o dano pode acompanhar a ST, como `GeB+1`, ou ser fixo, como `2d+2`.
- Armadura aceita `rd_geral`, que protege o corpo todo sem peça, ou
  proteções por localização.
- Ids de entrada são opcionais e gerados na importação.

Uma mesa exportada leva inteiras as bibliotecas ativas ligadas a ela, então
importar a mesa em outro aparelho traz o catálogo junto. Bibliotecas que já
existem no destino são mantidas.
