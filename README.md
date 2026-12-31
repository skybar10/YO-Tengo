# YO-Tengo

Música y sonidos libres para tus videos, y tu propio material, ordenado en tu compu.

### [⬇ Descargar para Windows](https://github.com/skybar10/YO-Tengo/releases/latest/download/YoTengo-Setup.exe)

La app completa. Siempre baja la última versión. Windows 10 y 11.

¿Querés una sola parte? Bajá solo ese módulo:

- [⬇ YO-Tengo Link](https://github.com/skybar10/YO-Tengo/releases/latest/download/YoTengo-Link.exe)
- [⬇ YO-Tengo Sonidos](https://github.com/skybar10/YO-Tengo/releases/latest/download/YoTengo-Sonidos.exe)
- [⬇ YO-Tengo Música libre](https://github.com/skybar10/YO-Tengo/releases/latest/download/YoTengo-Musica-libre.exe)

Los módulos se suman a la misma app: podés instalar otro después, o agregarlo desde adentro con el botón **+**.

### [⬇ Descargar para Mac (versión de prueba)](https://github.com/skybar10/YO-Tengo/releases/download/mac-2.2.0-prueba1/YO-Tengo-mac.dmg)

Versión 2.2.0 para Mac con chip Apple (M1, M2, M3, M4…) y macOS 12 o más nuevo. Todavía es una prueba: [cómo instalarla y qué tiene](https://github.com/skybar10/YO-Tengo/releases/tag/mac-2.2.0-prueba1).

App de escritorio para Windows 10 y 11. Gratis, sin cuentas, sin publicidad y sin estadísticas. Creada por **Ni_cO**.

*Free Windows desktop app (Spanish UI) to find, preview and organize Creative Commons and public domain music and sounds, plus your own material. GPL v3.*

## Qué hace

- **Música:** busca en Internet Archive temas con licencia Creative Commons o de dominio público. Los escuchás antes de bajarlos.
- **Sonidos:** efectos y ambientes de Internet Archive y, si ponés tu clave gratuita, de Freesound. El filtro "comercial" deja solo lo que podés usar en videos que monetizás.
- **Link:** guarda tu propio material, o el que tengas permiso de usar, entero o en fragmentos.
- **Biblioteca:** ordena todo en una carpeta y te deja arrastrar los archivos a tu editor.

## Instalar

1. Bajá `YoTengo-Setup.exe` (o el módulo que quieras) desde [Releases](https://github.com/skybar10/YO-Tengo/releases). Ese es el único lugar oficial.
2. Windows va a mostrar "Editor desconocido", porque la app no tiene una firma digital paga. Para seguir: **Más información → Ejecutar de todas formas**.
3. Si querés comprobar que el archivo es el original, compará su SHA-256 con el que figura en la versión:
   ```powershell
   Get-FileHash .\YoTengo-Setup.exe
   ```

El uso completo está en [LEEME.txt](LEEME.txt).

## Apoyar

Si te sirve, aportá para que esto siga creciendo:

- [Cafecito](https://cafecito.app/ni_codi), desde Argentina
- [Ko-fi](https://ko-fi.com/ni_codi), desde el resto del mundo

La música y los sonidos salen de [Internet Archive](https://archive.org/donate) y [Freesound](https://freesound.org/donations/donate/), que también viven de donaciones.

## Colaborar

Contá errores e ideas en [Issues](https://github.com/skybar10/YO-Tengo/issues). Para proponer un cambio en el código, mandá un *pull request*; si es grande, abrí antes un issue para conversarlo. Lo que aportes se publica con la misma licencia, GPL v3.

No pegues en un issue tu clave de Freesound ni tu `config.json`.

### Compilar en Windows

Hace falta Python 3.12 y, para el instalador, [Inno Setup 6](https://jrsoftware.org/isinfo.php).

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app\main.py                    # correrla sin compilar
.venv\Scripts\pyinstaller --noconfirm YoTengo.spec  # deja la app en dist\YoTengo
```

Los programas de terceros no están en el repositorio. Van en `bin\`:

| Carpeta | Qué va | Versión usada |
|---|---|---|
| `bin\yt-dlp\` | [yt-dlp](https://github.com/yt-dlp/yt-dlp/releases), la descarga `yt-dlp_win.zip` | 2026.11.23 |
| `bin\ffmpeg\` | `ffmpeg.exe`, `ffprobe.exe` y las DLL de [FFmpeg-Builds](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases), variante `win64-lgpl-shared` | 9.1 |
| `bin\deno.exe` | [deno](https://github.com/denoland/deno/releases) | 2.9.8 |

Con eso listo, `python tools\instaladores.py` arma en `out\` los cuatro instaladores: el completo y uno por módulo. Los cuatro salen de `installer.iss`.

### Versiones nuevas

La app busca sola, una vez por día, la última versión publicada en Releases y la ofrece desde adentro. Solo instala un instalador firmado con la clave de Ni_cO, que no está en el repositorio. Las versiones se publican con `tools\publicar.py`. Una versión tuya, compilada con otra clave, no recibe estas actualizaciones.

| Dónde | Qué hay |
|---|---|
| `app/main.py` | la app: ventana, burbuja, búsquedas y descargas |
| `app/library.py` | la biblioteca y el orden de las carpetas |
| `app/pgpverify.py` | verificación de la firma al actualizar yt-dlp |
| `app/ui/` | la interfaz (HTML y JavaScript) |
| `app/ed25519.py`, `app/firma_publica.py` | comprobación de la firma de cada versión nueva |
| `tools/` | íconos, códigos QR, escaneo de datos personales, clave de firma, instaladores y publicación de versiones |

## Licencia

[GPL v3](LICENSE). Podés usarla, estudiarla, modificarla y compartirla. Si repartís una versión tuya, tiene que seguir siendo GPL v3, con su código fuente y la autoría de Ni_cO, decir que fue modificada y no presentarse como la oficial. El nombre y el logo no están incluidos. Los términos adicionales y los avisos están en [LICENCIA.txt](LICENCIA.txt).

Cada persona es responsable de tener los derechos o permisos sobre lo que baja y de respetar la licencia de cada obra. YO-Tengo no tiene relación con YouTube, Google, Internet Archive ni Freesound.

Incluye componentes de terceros con sus propias licencias: ver [licencias/](licencias).
