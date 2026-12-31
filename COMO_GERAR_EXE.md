# Gerar o executável no Windows

A mensagem **“pyinstaller não é reconhecido”** significa que o PowerShell não
localizou o comando. Ele pode não estar instalado no Python selecionado ou sua
pasta Scripts pode estar fora do PATH. Executar `py -m PyInstaller` evita depender
desse atalho. A instalação e a compilação devem usar o mesmo Python.

## Opção com dois cliques

1. Tenha Python **3.10 ou superior** instalado no Windows (3.12 foi a versão usada
   nos testes do aplicativo). A compilação precisa ser feita no Windows para gerar
   um `.exe` de Windows.
2. Extraia **todo o ZIP** em uma pasta sua, por exemplo em Documentos. Mantenha
   `gurps`, o iniciador e os arquivos de requisitos juntos.
3. Dê dois cliques em **GERAR_EXE.bat**. Ele cria `.venv_build`, instala as dependências
   nesse ambiente separado e chama o PyInstaller pelo módulo Python.
4. Aguarde a mensagem **CONCLUIDO**. O programa ficará em:
   **dist\Escudo_do_Mestre.exe**.

É preciso internet para instalar as dependências. Depois, o `.exe` funciona sem
Python instalado no computador de destino e sem internet para usar as mesas.
Se a compilação falhar, a janela permanece aberta para você copiar o erro.
O script não altera configurações globais do PATH nem exige ativar scripts PowerShell.

## Opção pelo PowerShell

Abra o terminal na pasta extraída que contém `escudo_gurps.py` e execute:

```powershell
py -m pip install -r requirements-build.txt
py -m PyInstaller --noconfirm --clean --onefile --windowed --collect-data customtkinter --icon assets\escudo-do-mestre.ico --add-data "assets;assets" --name Escudo_do_Mestre escudo_gurps.py
```

Se `py` não for reconhecido, substitua **py por python nos dois comandos**.
O nome do módulo é **PyInstaller**, com P e I maiúsculos.

`--collect-data customtkinter` inclui temas e fontes do CustomTkinter;
`--windowed` abre o aplicativo sem uma janela de console;
`--onefile` gera um executável único.

Para diagnosticar um erro de abertura, gere novamente **sem `--windowed`** e abra
`dist\Escudo_do_Mestre.exe` pelo terminal para ver a mensagem completa.

## Suas sessões e personagens

Esta revisão **3.0.1** corrige o destino dos arquivos no aplicativo empacotado.
No `.exe`, os JSON ficam na pasta **dados ao lado do executável**, não na extração
 temporária do PyInstaller. No código Python, continuam ao lado do iniciador.

- Para continuar suas mesas, copie sua pasta **dados** anterior para **dist\dados**,
  antes da primeira abertura do executável. Preserve a cópia original.
- Se já houver dados diferentes em `dist\dados`, mantenha as duas pastas e escolha
  a desejada com `--dados`; não substitua uma coleção de mesas por outra.
- Ao mover o `.exe`, leve também sua pasta `dados`.
- Use uma pasta em que seu usuário possa gravar, como Documentos.
- Você também pode escolher explicitamente outra pasta:

```powershell
.\dist\Escudo_do_Mestre.exe --dados "C:\Minhas Mesas\dados"
```

A compilação não incorpora suas fichas dentro do executável, não apaga os dados
existentes e não exige acesso à internet durante o uso normal do aplicativo.

## Verificação

85 testes do aplicativo aprovados em Python 3.12/Tk/Linux, incluindo persistência
fora da extração temporária simulada. A compilação e a execução do `.exe` no Windows
precisam ser realizadas nesse sistema; não foram executadas neste ambiente Linux.

Referências oficiais:

- https://pyinstaller.org/en/stable/installation.html
- https://pyinstaller.org/en/stable/runtime-information.html
- https://customtkinter.tomschimansky.com/documentation/packaging/
- https://customtkinter.tomschimansky.com/tutorial/pyinstaller/

---

## v3.2.0 — executável + instalador (comandos exatos)

Na pasta do projeto, no PowerShell do Windows:

```powershell
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller --noconfirm --clean --onedir --windowed --collect-data customtkinter --icon assets\escudo-do-mestre.ico --add-data "assets;assets" --name "Escudo do Mestre" escudo_gurps.py
```

Isso gera `dist\Escudo do Mestre\Escudo do Mestre.exe` (com as DLLs ao lado;
não separe o .exe da pasta). Para um arquivo único portátil, troque
`--onedir` por `--onefile` — o resultado fica em `dist\Escudo do Mestre.exe`.

### Instalador (Inno Setup 6)

Instale o Inno Setup 6 (https://jrsoftware.org/isinfo.php) e rode:

```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" instalador.iss
```

O instalador sai em `instalador\Escudo-do-Mestre-3.2.0-Setup.exe`, instala por
usuário (sem exigir administrador), cria atalhos no menu Iniciar e, se marcado,
na área de trabalho, e registra desinstalador.

### Onde ficam os dados na versão instalada

Em `%APPDATA%\Escudo do Mestre\dados` (pasta do usuário, gravável mesmo com o
programa instalado em Arquivos de Programas). Se existir uma pasta `dados`
antiga ao lado do executável e a pasta nova estiver vazia, o app copia os
dados antigos para lá na primeira abertura, sem apagar a origem. Para usar
outra pasta: `"Escudo do Mestre.exe" --dados "C:\Minhas Mesas\dados"`.
Desinstalar o programa não apaga essa pasta de dados.

### Aviso do SmartScreen

O executável e o instalador não têm assinatura digital paga, então o Windows
SmartScreen pode mostrar "O Windows protegeu o seu PC". Para abrir mesmo assim:
clique em **Mais informações** e depois em **Executar assim mesmo**. Isso é
esperado para programas independentes sem certificado de assinatura.
