; Instalador de YO-Tengo — Ni_cO
;
; Del mismo archivo salen los cuatro instaladores (tools\instaladores.py los arma todos):
;   iscc installer.iss                  -> YoTengo-Setup.exe         el completo
;   iscc /DMODULO=link installer.iss    -> YoTengo-Link.exe
;   iscc /DMODULO=sonidos installer.iss -> YoTengo-Sonidos.exe
;   iscc /DMODULO=musica installer.iss  -> YoTengo-Musica-libre.exe
; Cada uno instala la base si falta (o la pone al día) y suma su módulo, sin sacar los que ya estaban.
; Los módulos instalados se marcan con un archivo en {app}\modulos (los lee app\main.py).
; /DPRUEBA arma uno para probar: otra identidad, sin accesos directos y sin tocar la configuración de nadie.

#ifndef MODULO
  #define MODULO "todo"
#endif
#if MODULO == "link"
  #define SALIDA "YoTengo-Link"
  #define TITULO "YO-Tengo Link"
#elif MODULO == "sonidos"
  #define SALIDA "YoTengo-Sonidos"
  #define TITULO "YO-Tengo Sonidos"
#elif MODULO == "musica"
  #define SALIDA "YoTengo-Musica-libre"
  #define TITULO "YO-Tengo Música libre"
#elif MODULO == "todo"
  #define SALIDA "YoTengo-Setup"
  #define TITULO "YO-Tengo"
#else
  #error MODULO tiene que ser link, sonidos, musica o todo
#endif
; solo el completo y el de link llevan yt-dlp y deno
#define CONLINK (MODULO == "todo" || MODULO == "link")

[Setup]
#ifdef PRUEBA
AppId=YoTengoPrueba
AppName=YO-Tengo prueba
#else
AppId={{704505D8-0B00-4A79-A140-A0F744DD54B1}
AppName=YO-Tengo
#endif
AppVersion=2.2.0
AppVerName=YO-Tengo 2.2.0
AppPublisher=Ni_cO
AppCopyright=2026 Ni_cO, GPL v3
#ifdef PRUEBA
DefaultDirName={localappdata}\Programs\YoTengoPrueba
#else
DefaultDirName={localappdata}\Programs\YoTengo
#endif
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
LicenseFile=LICENCIA.txt
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#ifdef PRUEBA
OutputDir=work\prueba
#else
OutputDir=out
#endif
OutputBaseFilename={#SALIDA}
SetupIconFile=app\yotengo.ico
UninstallDisplayIcon={app}\YoTengo.exe
UninstallDisplayName=YO-Tengo
#ifdef PRUEBA
Compression=lzma2/fast
SolidCompression=yes
#else
Compression=lzma2/ultra64
SolidCompression=yes
LZMADictionarySize=262144
LZMAUseSeparateProcess=yes
LZMANumFastBytes=273
#endif
WizardStyle=modern
ShowLanguageDialog=no
CloseApplications=yes
RestartApplications=no
; avisa a Windows que refresque los íconos (escritorio, menú Inicio, barra de tareas)
ChangesAssociations=yes
VersionInfoVersion=2.2.0.0
VersionInfoCompany=Ni_cO
VersionInfoDescription=Instalador de {#TITULO}
VersionInfoProductName=YO-Tengo
VersionInfoProductVersion=2.2.0.0
VersionInfoCopyright=2026 Ni_cO, GPL v3

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

#if MODULO != "todo"
[Messages]
SetupWindowTitle=Instalar {#TITULO}
WelcomeLabel1=Instalar {#TITULO}
WelcomeLabel2=Si es la primera vez, instala YO-Tengo con este módulo.%n%nSi ya tenés YO-Tengo, lo suma a la misma app: los otros módulos, tu configuración y tus archivos quedan como están.%n%nPara seguir, tocá Siguiente.
#endif

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"

[Files]
Source: "dist\YoTengo\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
#if CONLINK
Source: "bin\yt-dlp\*"; DestDir: "{app}\bin\yt-dlp"; Flags: recursesubdirs createallsubdirs ignoreversion; Check: Queda('link')
Source: "bin\deno.exe"; DestDir: "{app}\bin"; Flags: ignoreversion; Check: Queda('link')
#endif
Source: "bin\ffmpeg\*"; DestDir: "{app}\bin\ffmpeg"; Flags: ignoreversion
; las marcas de los módulos que quedan instalados
Source: "modulo.txt"; DestDir: "{app}\modulos"; DestName: "link"; Flags: ignoreversion; Check: Queda('link')
Source: "modulo.txt"; DestDir: "{app}\modulos"; DestName: "sonidos"; Flags: ignoreversion; Check: Queda('sonidos')
Source: "modulo.txt"; DestDir: "{app}\modulos"; DestName: "musica"; Flags: ignoreversion; Check: Queda('musica')
Source: "LEEME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENCIA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "licencias\*"; DestDir: "{app}\licencias"; Flags: ignoreversion

#ifndef PRUEBA
[Icons]
Name: "{autoprograms}\YO-Tengo"; Filename: "{app}\YoTengo.exe"
Name: "{autodesktop}\YO-Tengo"; Filename: "{app}\YoTengo.exe"; Tasks: desktopicon
#endif

#ifndef PRUEBA
[Run]
Filename: "{app}\YoTengo.exe"; Description: "Abrir YO-Tengo"; Flags: nowait postinstall skipifsilent
Filename: "{app}\LEEME.txt"; Description: "Leer el LEEME"; Flags: postinstall shellexec skipifsilent unchecked
; actualización desde la app (/reabrir=1): corre sin preguntas y vuelve a abrir YO-Tengo
Filename: "{app}\YoTengo.exe"; Flags: nowait; Check: Reabrir
#endif

[InstallDelete]
Type: files; Name: "{app}\bin\ffmpeg.exe"
Type: files; Name: "{app}\bin\ffprobe.exe"
Type: files; Name: "{app}\licencias\FFmpeg-GPLv3.txt"
Type: files; Name: "{app}\bin\yt-dlp.exe"
#if CONLINK
; solo si este instalador vuelve a poner link: si no, se lo borraría a quien ya lo tiene
Type: filesandordirs; Name: "{app}\bin\yt-dlp"; Check: Queda('link')
Type: filesandordirs; Name: "{app}\bin\yt-dlp.new"; Check: Queda('link')
Type: filesandordirs; Name: "{app}\bin\yt-dlp.old"; Check: Queda('link')
#endif
#ifndef PRUEBA
; accesos directos con el nombre viejo (hasta la 1.5)
Type: files; Name: "{autoprograms}\yo tengo.lnk"
Type: files; Name: "{autodesktop}\yo tengo.lnk"
#endif

[UninstallDelete]
Type: filesandordirs; Name: "{app}\bin"
Type: filesandordirs; Name: "{app}\modulos"
#ifndef PRUEBA
Type: filesandordirs; Name: "{userappdata}\YoTengo"
Type: filesandordirs; Name: "{localappdata}\YoTengo\actualizacion"
Type: dirifempty; Name: "{localappdata}\YoTengo"
#endif

[Code]
var
  Antes, Marcas: Boolean;          { ya había una YO-Tengo; y era 2.2 o más nueva (con marcas de módulos) }
  Tenia: String;                   { los módulos que ya estaban: ' link sonidos ' }

function Marca(M: String): Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\modulos\') + M);
end;

{ qué módulos quedan: los que estaban más el de este instalador.
  - Instalación anterior a la 2.2 (sin marcas): tenía todo, conserva los tres.
  - El completo suma los tres, salvo que sea la actualización automática: ahí respeta los que haya. }
function Queda(M: String): Boolean;
begin
  if Antes and not Marcas then
    Result := True
  else if Pos(' ' + M + ' ', Tenia) > 0 then
    Result := True
  else if '{#MODULO}' = 'todo' then
    Result := not (Marcas and (ExpandConstant('{param:reabrir|0}') = '1'))
  else
    Result := M = '{#MODULO}';
end;

{ antes de copiar nada: mira qué había. El instalador de un módulo no baja de versión una app más nueva. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Hay, Esta: Int64;
begin
  Result := '';
  Antes := FileExists(ExpandConstant('{app}\YoTengo.exe'));
  Tenia := ' ';
  if Marca('link') then Tenia := Tenia + 'link ';
  if Marca('sonidos') then Tenia := Tenia + 'sonidos ';
  if Marca('musica') then Tenia := Tenia + 'musica ';
  Marcas := Tenia <> ' ';
  if ('{#MODULO}' <> 'todo') and Antes and GetPackedVersion(ExpandConstant('{app}\YoTengo.exe'), Hay)
     and StrToVersion('{#SetupSetting("VersionInfoVersion")}', Esta) and (ComparePackedVersion(Hay, Esta) > 0) then
    Result := 'Ya tenés una YO-Tengo más nueva que este instalador. Abrila y sumá el módulo con el botón "+", al lado de las pestañas.';
end;

function Reabrir: Boolean;
begin
  Result := ExpandConstant('{param:reabrir|0}') = '1';
end;
