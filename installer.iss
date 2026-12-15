; Instalador de YO-Tengo — Ni_cO

[Setup]
AppId={{704505D8-0B00-4A79-A140-A0F744DD54B1}
AppName=YO-Tengo
AppVersion=2.1.0
AppVerName=YO-Tengo 2.1.0
AppPublisher=Ni_cO
AppCopyright=2026 Ni_cO, GPL v3
DefaultDirName={localappdata}\Programs\YoTengo
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
LicenseFile=LICENCIA.txt
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=out
OutputBaseFilename=YoTengo-Setup
SetupIconFile=app\yotengo.ico
UninstallDisplayIcon={app}\YoTengo.exe
UninstallDisplayName=YO-Tengo
Compression=lzma2/ultra64
SolidCompression=yes
LZMADictionarySize=262144
LZMAUseSeparateProcess=yes
LZMANumFastBytes=273
WizardStyle=modern
ShowLanguageDialog=no
CloseApplications=yes
RestartApplications=no
; avisa a Windows que refresque los íconos (escritorio, menú Inicio, barra de tareas)
ChangesAssociations=yes
VersionInfoVersion=2.1.0.0
VersionInfoCompany=Ni_cO
VersionInfoDescription=Instalador de YO-Tengo
VersionInfoProductName=YO-Tengo
VersionInfoProductVersion=2.1.0.0
VersionInfoCopyright=2026 Ni_cO, GPL v3

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"

[Files]
Source: "dist\YoTengo\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "bin\yt-dlp\*"; DestDir: "{app}\bin\yt-dlp"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "bin\ffmpeg\*"; DestDir: "{app}\bin\ffmpeg"; Flags: ignoreversion
Source: "bin\deno.exe"; DestDir: "{app}\bin"; Flags: ignoreversion
Source: "LEEME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENCIA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "licencias\*"; DestDir: "{app}\licencias"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\YO-Tengo"; Filename: "{app}\YoTengo.exe"
Name: "{autodesktop}\YO-Tengo"; Filename: "{app}\YoTengo.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\YoTengo.exe"; Description: "Abrir YO-Tengo"; Flags: nowait postinstall skipifsilent
Filename: "{app}\LEEME.txt"; Description: "Leer el LEEME"; Flags: postinstall shellexec skipifsilent unchecked
; actualización desde la app (/reabrir=1): corre sin preguntas y vuelve a abrir YO-Tengo
Filename: "{app}\YoTengo.exe"; Flags: nowait; Check: Reabrir

[InstallDelete]
Type: files; Name: "{app}\bin\ffmpeg.exe"
Type: files; Name: "{app}\bin\ffprobe.exe"
Type: files; Name: "{app}\licencias\FFmpeg-GPLv3.txt"
Type: files; Name: "{app}\bin\yt-dlp.exe"
Type: filesandordirs; Name: "{app}\bin\yt-dlp"
Type: filesandordirs; Name: "{app}\bin\yt-dlp.new"
Type: filesandordirs; Name: "{app}\bin\yt-dlp.old"
; accesos directos con el nombre viejo (hasta la 1.5)
Type: files; Name: "{autoprograms}\yo tengo.lnk"
Type: files; Name: "{autodesktop}\yo tengo.lnk"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\bin"
Type: filesandordirs; Name: "{userappdata}\YoTengo"
Type: filesandordirs; Name: "{localappdata}\YoTengo\actualizacion"
Type: dirifempty; Name: "{localappdata}\YoTengo"

[Code]
function Reabrir: Boolean;
begin
  Result := ExpandConstant('{param:reabrir|0}') = '1';
end;
