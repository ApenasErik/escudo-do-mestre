; Instalador do Escudo do Mestre — Jogador 1.0.0 (Inno Setup 6)
; Compilar:  ISCC.exe instalador-jogador.iss
; Espera a pasta dist\Escudo do Mestre — Jogador\ gerada pelo PyInstaller
; (onedir, entrada escudo_jogador.py). Instalação separada da versão
; completa: outro AppId, outra pasta e outro desinstalador; os dados ficam
; em %APPDATA%\Escudo do Mestre — Jogador\dados-jogador e não são apagados
; ao desinstalar, nem misturados com os dados do mestre.

#define MyAppName "Escudo do Mestre — Jogador"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Apenas Erik"
#define MyAppExeName "Escudo do Mestre — Jogador.exe"

[Setup]
AppId={{563F2882-0753-4035-A500-9C30BBCBCA19}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=instalador-jogador
OutputBaseFilename=Escudo-do-Mestre-Jogador-1.0.0-Setup
SetupIconFile=assets\escudo-do-mestre.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
LicenseFile=LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos adicionais:"

[Files]
Source: "dist\Escudo do Mestre — Jogador\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "LEIA_ME_JOGADOR.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir o {#MyAppName} agora"; Flags: nowait postinstall skipifsilent
