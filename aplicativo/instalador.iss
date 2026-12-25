; Instalador do Vulto. Os dados da pessoa ficam em .vulto, na pasta de usuário, e nunca entram nem saem por aqui.
[Setup]
AppId={{6B0E5B53-0F1C-4B53-9A0B-2C7E5D1A8F42}
AppName=Vulto for Dark Channels
AppVersion=2.0.0
VersionInfoVersion=2.0.0.0
DefaultDirName={localappdata}\Programs\Vulto
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern dark
SetupIconFile=vulto.ico
UninstallDisplayIcon={app}\Vulto.exe
UninstallDisplayName=Vulto for Dark Channels
OutputDir=pronto
OutputBaseFilename=Instalar Vulto for Dark Channels
Compression=lzma2/normal
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4
SolidCompression=yes
CloseApplications=no

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}\programa"
Type: filesandordirs; Name: "{app}\python"
; atalhos com o nome antigo
Type: files; Name: "{userdesktop}\Vulto.lnk"
Type: files; Name: "{userprograms}\Vulto.lnk"

[Files]
Source: "montado\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
Source: "{#FER}\python\*"; DestDir: "{app}\python"; Excludes: "__pycache__"; Flags: ignoreversion recursesubdirs
Source: "{#FER}\ferramentas\*"; DestDir: "{app}\ferramentas"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{userdesktop}\Vulto for Dark Channels"; Filename: "{app}\Vulto.exe"
Name: "{userprograms}\Vulto for Dark Channels"; Filename: "{app}\Vulto.exe"

[Run]
Filename: "{app}\Vulto.exe"; Description: "Abrir o Vulto for Dark Channels agora"; Flags: nowait postinstall

[UninstallRun]
Filename: "{app}\Vulto.exe"; Parameters: "--sair"; RunOnceId: "sair"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\ferramentas"
Type: filesandordirs; Name: "{app}\programa"

[Messages]
pt.ConfirmUninstall=Remover o %1 deste computador?%n%nSeus vídeos, canais e ajustes continuam guardados na pasta .vulto.

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  C: Integer;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\Vulto.exe')) then
    if (not Exec(ExpandConstant('{app}\Vulto.exe'), '--sair', '', SW_HIDE, ewWaitUntilTerminated, C)) or (C <> 0) then
      Result := 'Não consegui fechar o Vulto que está aberto. Feche pelo ícone perto do relógio, em Sair, e tente de novo.';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  C: Integer;
begin
  // desliga também a versão antiga, que não tinha janela
  if CurStep = ssPostInstall then
    Exec(ExpandConstant('{app}\Vulto.exe'), '--sair', '', SW_HIDE, ewWaitUntilTerminated, C);
end;
