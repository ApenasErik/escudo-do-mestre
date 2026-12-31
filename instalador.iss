; Instalador do Escudo do Mestre (Inno Setup 6)
; Compilar:  ISCC.exe instalador.iss
; Espera a pasta dist\Escudo do Mestre\ gerada pelo PyInstaller (onedir).

#define MyAppName "Escudo do Mestre"
#define MyAppVersion "3.2.0"
#define MyAppPublisher "Apenas Erik"
#define MyAppExeName "Escudo do Mestre.exe"

[Setup]
AppId={{8E4A2C41-6B7D-4F3A-9C1E-2D5B8A7F3E60}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=instalador
OutputBaseFilename=Escudo-do-Mestre-3.2.0-Setup
SetupIconFile=assets\escudo-do-mestre.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos adicionais:"

[Files]
Source: "dist\Escudo do Mestre\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir o {#MyAppName} agora"; Flags: nowait postinstall skipifsilent
