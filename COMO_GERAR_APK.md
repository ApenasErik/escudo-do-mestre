# Como gerar o APK (Android)

O app de computador é Python/Tkinter e não roda no Android. A versão de
celular é um app Android leve (WebView) com a interface em HTML/JS em
`android/app/src/main/assets/www/index.html`, reaproveitando os mesmos
arquivos JSON de mesas, fichas e pacotes exportados do computador e a
identidade visual (logo, dourado, navegação inferior).

## O que o APK v1 (3.2.0) faz

- Importa mesa (`escudo-mesa`), ficha (`escudo-ficha`), pacote de fichas,
  sessão v2/v3 crua e lista antiga, pelo seletor de arquivos do Android.
- Lista mesas e fichas, mostra a ficha completa: atributos, derivados
  (PV/PF, Vontade, Percepção, Velocidade, Deslocamento, Esquiva, GdP/GeB,
  RD geral e média, carga), perícias com NH, vantagens/desvantagens,
  ataques (incluindo soco e chute), armaduras e inventário.
- Ajuste rápido de PV/PF atual durante a sessão, guardado no aparelho.
- Rolador 3d6 com personagem, perícia, NH, modificador e classificação
  (sucesso decisivo, falha crítica etc., mesma regra do computador).
- Aba Sobre com a versão e o crédito “Apenas Erik”.
- Tudo offline, dados no armazenamento local do app.

## O que falta para paridade com o computador

Editar/criar fichas e mesas, cena e combate por turnos, bibliotecas
modulares e catálogo, exportar de volta para o computador e sincronização.
O caminho é evoluir o mesmo HTML/JS (que também pode virar PWA).

## Compilar

Requer JDK 17 e Android SDK com `platforms;android-34` e
`build-tools;34.0.0`. Sem Gradle: o script usa aapt2, javac, d8,
zipalign e apksigner direto.

```bash
cd android
JAVA_HOME=/caminho/do/jdk17 ANDROID_HOME=/caminho/do/android-sdk ./compilar-apk.sh
```

Saída: `android/Escudo-do-Mestre-3.2.0.apk`, assinado (v2/v3) com a chave
própria `android/escudo-release.keystore` (alias `escudo`, senha definida
na variável de ambiente `ESCUDO_KEYSTORE_PASS`, gerada na primeira
compilação se não existir). A keystore e a senha nunca vão para o git. Guarde essa
chave: atualizações do app precisam da mesma assinatura para instalar por
cima sem desinstalar.

## Instalar no celular

1. Copie `Escudo-do-Mestre-3.2.0.apk` para o celular (cabo, Drive, etc.).
2. Toque no arquivo. Como não vem da Play Store, o Android pede para
   permitir “instalar apps desconhecidos” para o app que abriu o arquivo
   (Arquivos/Drive): permita e confirme a instalação.
3. Abra o Escudo do Mestre, toque em **Importar JSON do computador** e
   escolha a mesa ou ficha exportada do programa de computador.
