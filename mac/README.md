# YO-Tengo para Mac

Versión para Mac con chip Apple (M1 o posterior). Se arma en GitHub Actions: no hace falta tener una Mac.

## Qué es distinto de Windows

- `app/main.py` es el mismo de Windows, sin cambios. `app/plataforma_mac.py` lo carga y reemplaza solo lo que en Mac funciona distinto: ventana, portapapeles, papelera, llavero (clave de Freesound), carpetas y los programas de ayuda.
- `app/main_mac.py` arranca la app. `app/prueba_mac.py` tiene las pruebas que corren en GitHub.
- `app/registro_mac.py`: registro de errores de la versión de prueba (`~/Library/Application Support/YoTengo/registro.txt`). Queda en la Mac; sale solo con "avisar un problema" en opciones, que lo copia y abre un issue en GitHub. Al publicar otra prueba, cambiá `PRUEBA` ahí.
- Lo único tocado de la interfaz (una línea de `app/ui/window.html` y las reglas `SRC_OK`, `S_SRC` y `LB_SRC` de `window.js`, `sounds.js` y `library.js`) deja ver y escuchar los archivos de tu biblioteca desde un servidor local de la app (`http://127.0.0.1`), porque en Mac no existe la carpeta virtual de WebView2.
- Módulos (desde la 2.2.0): una sola descarga con los tres; se sacan, suman y ordenan adentro. Las marcas van en `~/Library/Application Support/YoTengo/modulos`. Los programas de link vienen en la app: sumarlo no baja nada y sacarlo no los borra (`link_files` y `link_clean`).
- Burbuja (desde la 2.1.0): la misma `bubble.html`; `plataforma_mac.py` reemplaza todo lo que en Windows usa `user32` (ventana, lugar, arrastre, región de clics, portapapeles, volver a la ventana). La ventana es un `NSPanel` sin bordes que no se lleva el foco; la región de clics se hace con `setIgnoresMouseEvents` según dónde esté el mouse. El ícono del Dock vuelve a la ventana. El pin viene puesto, como en Windows (`pin` en `True` si no hay nada guardado). Sin arrastrar archivos afuera y sin el actualizador de la app (el de Windows ofrecería el instalador de Windows). El botón para actualizar yt-dlp sí anda.
- yt-dlp, ffmpeg y deno van adentro de la app en `bin.tar`. La primera vez se copian a `~/Library/Application Support/YoTengo/bin`: así actualizar yt-dlp no toca la app (cambiar algo adentro de `YO-Tengo.app` rompería su firma).

## Cómo se arma

Cada vez que se sube algo a la rama `mac`, [`.github/workflows/mac.yml`](../.github/workflows/mac.yml):

1. compila ffmpeg 9.1 con LAME, en versión LGPL ([`ffmpeg.sh`](ffmpeg.sh)), y lo guarda para la próxima vez;
2. baja yt-dlp 2026.11.23 y deno 2.9.8 comprobando firma y huellas ([`binarios.py`](binarios.py));
3. prueba el código, arma `YO-Tengo.app` ([`YoTengo-mac.spec`](YoTengo-mac.spec)), la firma "ad hoc" y la vuelve a probar, con ventana;
4. arma el disco para instalar, `YO-Tengo-mac.dmg` ([`dmg.sh`](dmg.sh)), con las instrucciones de [`LEEME-Mac.txt`](LEEME-Mac.txt).

El `.dmg`, el código fuente de ffmpeg y las fotos de las pruebas quedan en la página de cada corrida, en *Artifacts*.

## Firma

La app no está firmada con una cuenta de desarrollador de Apple (99 USD por año). Por eso, la primera vez, macOS pide confirmar en Configuración del Sistema › Privacidad y seguridad › Abrir igualmente. Los pasos están en `LEEME-Mac.txt`.

## En una Mac

```sh
python3.12 -m venv .venv && .venv/bin/pip install -r mac/requirements-mac.txt
python mac/binarios.py bin && bash mac/ffmpeg.sh build/ffmpeg && mkdir -p bin/ffmpeg && cp build/ffmpeg/ff* bin/ffmpeg/
cd app && ../.venv/bin/python main_mac.py
```
