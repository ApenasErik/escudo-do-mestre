# Escudo do Mestre — Jogador (Android)

Edição do jogador do Escudo do Mestre, versão **1.0.0**, pacote
`br.apenaserik.escudo.jogador` — instala **ao lado** do app completo
(`br.apenaserik.escudo`), com dados próprios no aparelho, tudo offline.

## O que tem

- **Minhas fichas**: criar (com a etapa de pontos iniciais fixos: presets
  25–400, valor livre, limite de desvantagens −50% editável, nível de
  poder), importar/exportar JSON, duplicar e excluir (com Desfazer e
  lixeira). Ajuste rápido de **PV/PF** direto no cartão, com restaurar.
- **Editor completo**: retrato (foto da galeria, recorte quadrado central,
  JPEG 256 px embutido no JSON, prévia grande, trocar/remover, avatar de
  iniciais sem imagem), atributos e secundárias com custo, perícias (NH
  calculado), vantagens/desvantagens, inventário e carga, armas com dano
  editável (GdP/GeB± ou dados fixos, alcance, mãos, Acc/CdT/Rcl, perfis),
  armaduras com RD geral sem peça ou por localização, ataques básicos
  soco/chute/agarrar/empurrar, defesas (Bloqueio/Esquiva/BD) e orçamento
  gasto/restante sempre visível, com avisos.
- **Bibliotecas modulares**: importar/exportar `escudo-biblioteca`,
  criar/editar/remover entradas de todas as categorias (itens, perícias,
  vantagens, desvantagens, armas, armaduras, pacotes prontos), ativar/
  desativar e catálogo no editor (“Do catálogo…”, “Pacote pronto…”).
  Biblioteca básica DDCA/GURPS semeada (removida, não volta sozinha).
- **Testes 3d6**: rolador com a própria ficha e a perícia preenchendo o
  NH, modificador, resultado com margem e histórico da sessão.
- **Sobre**: crédito “Apenas Erik”, licença Apache-2.0.

Navegação inferior: **Minhas fichas · Bibliotecas · Testes · Sobre**.

## O que não tem

Mesas, escudo/cena, combate por turnos, biblioteca de inimigos/modelos,
painel de ataque contra alvos e NPCs — isso é do app completo e do
programa de computador.

## Compatibilidade de JSON

Mesmos formatos do desktop e do app completo (`escudo-ficha`,
`escudo-pacote-fichas`, `escudo-biblioteca`), retrato embutido incluído
(`retrato_base64`/`retrato_mime`). Importar uma **mesa completa**
(`escudo-mesa` ou sessão v2/v3) não guarda a mesa: abre a escolha das
fichas dela (elenco marcado, modelos e bibliotecas opcionais) para
trazer só as suas.

As regras são as mesmas do app completo: `regras.js`,
`biblioteca-basica.js` e `logo.png` são sincronizados de
`../android/app/src/main/assets/www/` pelo script de compilação, para
nunca divergirem.

## Testes

```bash
node android-jogador/tests/test_jogador.js          # edição (DOM mínimo)
python3 android-jogador/tests/test_roundtrip_jogador.py  # desktop lê a ficha
node android/tests/test_regras.js                   # regras compartilhadas
```

Capturas das telas (412×915) em `android-jogador/capturas/`.

## Compilar

Requer JDK 17 e Android SDK com `platforms;android-34` e
`build-tools;34.0.0`. Sem Gradle: aapt2, javac, d8, zipalign e apksigner
direto. Assina com a **mesma chave** do app completo
(`../android/escudo-release.keystore`, alias `escudo`); a senha vem da
variável de ambiente `ESCUDO_KEYSTORE_PASS` (nunca fica no código):

```bash
cd android-jogador
JAVA_HOME=/caminho/do/jdk17 ANDROID_HOME=/caminho/do/android-sdk \
  ESCUDO_KEYSTORE_PASS='...' ./compilar-apk-jogador.sh
```

Saída: `android-jogador/Escudo-do-Mestre-Jogador-1.0.0.apk`.

## Instalar no celular

Copie o APK para o celular e toque no arquivo (o Android pede para
permitir “instalar apps desconhecidos” para o app que abriu o arquivo).
Ele convive com o Escudo do Mestre completo, sem tocar nos dados dele.
