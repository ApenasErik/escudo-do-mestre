# Como compilar

## Windows: executável e instalador

Requer Python 3.10 ou superior no Windows. Na pasta do projeto, no PowerShell:

```powershell
  py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller --noconfirm --clean --onedir --windowed --collect-data customtkinter --icon assets\escudo-do-mestre.ico --add-data "assets;assets" --name "Escudo do Mestre" escudo_gurps.py
  ```

  Isso gera `dist\Escudo do Mestre\Escudo do Mestre.exe`, com as bibliotecas ao
lado; não separe o `.exe` da pasta. Para um arquivo único portátil, troque
  `--onedir` por `--onefile`.

  Para o instalador, instale o [Inno Setup 6](https://jrsoftware.org/isinfo.php)
e rode:

```powershell
  & "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" instalador.iss
  ```

  O instalador sai em `instalador\Escudo-do-Mestre-3.2.0-Setup.exe`, instala por
usuário sem exigir administrador, cria atalhos e registra desinstalador.

  Na versão instalada, os dados ficam em `%APPDATA%\Escudo do Mestre\dados`.
  Se existir uma pasta `dados` antiga ao lado do executável e a nova estiver
vazia, o programa copia os dados antigos na primeira abertura, sem apagar a
origem. Para usar outra pasta:

```powershell
  "Escudo do Mestre.exe" --dados "C:\Minhas Mesas\dados"
  ```

  O executável e o instalador não têm assinatura digital paga, então o Windows
SmartScreen pode avisar na primeira abertura: **Mais informações → Executar
assim mesmo**.

## Android: APK

O app de computador é Python/Tkinter e não roda no Android. A versão de
celular é um app Android leve em WebView, com a interface em HTML/JS em
  `android/app/src/main/assets/www/`, reaproveitando os mesmos arquivos JSON de
mesas, fichas e bibliotecas e a mesma identidade visual.

  Requer JDK 17 e Android SDK com `platforms;android-34` e
  `build-tools;34.0.0`. Sem Gradle: o script usa as ferramentas do SDK direto.

  ```bash
  cd android
JAVA_HOME=/caminho/do/jdk17 ANDROID_HOME=/caminho/do/android-sdk ./compilar-apk.sh
  ```

  A saída é `android/Escudo-do-Mestre-3.2.0.apk`, assinado com a chave própria
`android/escudo-release.keystore`, cuja senha vem da variável de ambiente
`ESCUDO_KEYSTORE_PASS`. A chave e a senha nunca vão para o repositório.
  Guarde a chave: atualizações precisam da mesma assinatura para instalar por
cima sem desinstalar.
  
