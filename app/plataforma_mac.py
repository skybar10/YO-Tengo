# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""YO-Tengo en Mac (Apple Silicon).

main.py está escrito para Windows. Este archivo lo carga tal cual, sin cambiarle nada,
y reemplaza solo lo que en Mac funciona distinto: la ventana, el portapapeles, la papelera,
el llavero (la clave de Freesound), las carpetas y los programas de ayuda (yt-dlp, ffmpeg, deno).
Así main.py se puede seguir cambiando para Windows y la versión de Mac lo sigue.

Versión para Mac: con burbuja (la misma página que en Windows; acá se maneja su ventana), sin arrastrar
archivos afuera de la ventana y sin actualizador de la app (el de Windows ofrecería el instalador de Windows).
Es una versión de prueba: anota los errores en un archivo de la Mac (registro_mac.py), que sale
solo si la persona toca "avisar un problema" en opciones.
Se arranca con main_mac.py; la compila mac/YoTengo-mac.spec.
"""
import ctypes
import http.server
import mimetypes
import os
import secrets
import shutil
import signal
import socketserver
import subprocess
import sys
import tarfile
import threading
import time
import types
import urllib.parse
import zipfile
from pathlib import Path


# ---------------------------------------------------------------- 1. antes de cargar main.py
# main.py prepara funciones de Windows (user32, kernel32…) apenas se carga. En Mac no existen:
# se ponen en su lugar objetos que aceptan esa preparación y no hacen nada. Después de cargar
# main.py se apagan: si algo de Windows se escapara y los usara, falla en voz alta.
class _Win32:
    activo = True

    def __init__(self, nombre="windll"):
        object.__setattr__(self, "_nombre", nombre)

    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        f = _Win32Fn(f"{self._nombre}.{n}")
        object.__setattr__(self, n, f)
        return f


class _Win32Fn:
    def __init__(self, nombre):
        self.nombre = nombre

    def __call__(self, *a, **k):
        if _Win32.activo:
            return 0
        raise OSError(f"{self.nombre} es de Windows: no existe en Mac")


def _sin_windows():
    ctypes.WinDLL = lambda nombre, *a, **k: _Win32(str(nombre))
    ctypes.windll = _Win32()
    try:
        from ctypes import wintypes  # noqa: F401  (en Python 3.12 se puede cargar en Mac)
    except (ImportError, ValueError):
        w = types.ModuleType("ctypes.wintypes")
        for n, t in {"HWND": ctypes.c_void_p, "HANDLE": ctypes.c_void_p, "DWORD": ctypes.c_uint32,
                     "UINT": ctypes.c_uint, "BOOL": ctypes.c_int, "LONG": ctypes.c_long}.items():
            setattr(w, n, t)

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        w.RECT, w.POINT = RECT, POINT
        sys.modules["ctypes.wintypes"] = ctypes.wintypes = w


_sin_windows()
import main as M          # noqa: E402
import library as L       # noqa: E402
_Win32.activo = False

import webview            # noqa: E402
import registro_mac as R  # noqa: E402

FROZEN = M.FROZEN
# compilada: Contents/Frameworks (ahí PyInstaller deja ui, LICENCIA.txt y bin.tar, o un enlace a ellos)
RECURSOS = Path(getattr(sys, "_MEIPASS", M.BASE)) if FROZEN else M.BASE.parent
APOYO = Path.home() / "Library" / "Application Support" / ("YoTengo" if FROZEN else "YoTengo-dev")
# Los programas de ayuda van fuera de la app: si yt-dlp se actualiza, la app no se toca
# (cambiar algo adentro de YO-Tengo.app rompe su firma y macOS la daría por dañada).
BIN = APOYO / "bin" if FROZEN else M.BASE.parent / "bin"
YTDLP_ZIP, YTDLP_EXE = "yt-dlp_macos.zip", "yt-dlp_macos"
AUDIO = L.LIB_EXT | M.DRAG_EXT
LLAVERO = ("YO-Tengo-freesound", "freesound")     # servicio y cuenta en el llavero de macOS
SECURITY = "/usr/bin/security"
# Mac: lo que la ventana puede llamar. Sin las del actualizador de la app (en Mac está apagado).
# Más las de la versión de prueba: el aviso del registro, verlo, "avisar un problema" y los errores de la página.
MAC_CALLS = (M.MAIN_CALLS - {"upd_check", "upd_get", "upd_cancel", "upd_install", "upd_skip", "upd_page"}) \
    | {"mac_aviso_ok", "mac_registro", "mac_reportar", "mac_js_error"}


# ---------------------------------------------------------------- carpetas
def downloads_dir():
    return Path.home() / "Downloads"


def music_dir():
    if not FROZEN and os.environ.get("YT_TEST_MUSIC"):
        return Path(os.environ["YT_TEST_MUSIC"])
    return Path.home() / "Music"


def nice(path):
    """Cómo se muestra una carpeta: Música/YO-Tengo, Descargas/…, ~/…"""
    path = Path(path)
    for root, label in ((music_dir(), "Música"), (downloads_dir(), "Descargas"), (Path.home(), "~")):
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        return label if str(rel) == "." else f"{label}/{rel.as_posix()}"
    return str(path)


def base_ok(p):
    """Carpetas que no sirven como carpeta YO-Tengo: la raíz de un disco, las del sistema,
    la Biblioteca (~/Library) o la app misma."""
    try:
        p = Path(os.path.abspath(p))
    except Exception:
        return False
    if len(p.parts) < 3 or (p.parts[1] == "Volumes" and len(p.parts) < 4):
        return False
    bad = ["/System", "/Library", "/Applications", "/usr", "/bin", "/sbin", "/private", "/opt", "/cores",
           str(Path.home() / "Library"), str(M.BASE)]
    if FROZEN:
        bad.append(str(Path(sys.executable).resolve().parents[2]))       # YO-Tengo.app
    return not any(L.inside(p, b) for b in bad)


# ---------------------------------------------------------------- programas de ayuda
def child_env():
    """PATH limpio: solo los programas propios y los del sistema."""
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("_PYI", "_MEI", "PYTHON", "TCL_", "TK_", "DENO_", "NODE_", "NPM_", "DYLD_"))}
    env["PATH"] = os.pathsep.join([str(M.FFMPEG_DIR), str(BIN), "/usr/bin", "/bin"])
    env["PYTHONIOENCODING"] = "utf-8"
    if "UTF-8" not in (env.get("LC_ALL") or env.get("LC_CTYPE") or env.get("LANG") or "").upper():
        env["LANG"] = "en_US.UTF-8"    # abierta desde el Finder no hay idioma: sin esto, los acentos se rompen
    return env


def popen(args, exe=None, **kw):
    # en su propio grupo: al cancelar se corta yt-dlp junto con el ffmpeg que haya abierto
    return subprocess.Popen([str(exe or M.YTDLP), *M.base_args(), *args], stdin=subprocess.DEVNULL, env=child_env(),
                            cwd=str(BIN), start_new_session=True, **kw)


def kill(self):
    self.stop = True
    p = self.proc
    if p and p.poll() is None:
        try:
            if os.getpgid(p.pid) == p.pid:
                os.killpg(p.pid, signal.SIGKILL)
            else:
                p.kill()
        except OSError:
            pass


def preparar_bin():
    """La app trae yt-dlp, ffmpeg y deno en bin.tar. La primera vez (y en cada versión nueva)
    se copian a ~/Library/Application Support/YoTengo/bin."""
    tar = RECURSOS / "bin.tar"
    if not FROZEN or not tar.is_file():
        BIN.mkdir(parents=True, exist_ok=True)
        return
    marca = f"{M.VERSION} {tar.stat().st_size}"
    try:
        if (BIN / ".instalado").read_text(encoding="utf-8") == marca and M.YTDLP.exists():
            return
    except OSError:
        pass
    nuevo, viejo = BIN.with_name("bin.nuevo"), BIN.with_name("bin.viejo")
    try:
        APOYO.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(nuevo, ignore_errors=True)
        with tarfile.open(tar) as t:
            t.extractall(nuevo, filter="data")      # "data": nada afuera de la carpeta ni enlaces raros
        (nuevo / ".instalado").write_text(marca, encoding="utf-8")
        shutil.rmtree(viejo, ignore_errors=True)
        if BIN.exists():
            BIN.rename(viejo)
        nuevo.rename(BIN)
    except OSError as e:
        M.log("bin:", e)
    finally:
        shutil.rmtree(nuevo, ignore_errors=True)
        shutil.rmtree(viejo, ignore_errors=True)
    BIN.mkdir(parents=True, exist_ok=True)


def update_ytdlp():
    """Igual que en Windows (ver main.update_ytdlp), con la versión de Mac de yt-dlp:
    firma de yt-dlp, huella del zip, que el nuevo arranque, y el anterior queda de respaldo."""
    releases = "https://github.com/yt-dlp/yt-dlp/releases"
    fail = {"ok": False, "msg": "no se pudo actualizar. probá más tarde."}
    cur, new, old, part = BIN / "yt-dlp", BIN / "yt-dlp.new", BIN / "yt-dlp.old", BIN / "yt-dlp.zip.part"
    deadline = time.monotonic() + 300
    try:
        with M.http(f"{releases}/latest") as r:
            final = urllib.parse.urlsplit(r.geturl())
            tag = final.path.rstrip("/").rsplit("/", 1)[-1]
        if final.hostname != "github.com" or not M.version_key(tag):
            return fail
        now_v = M.version_key(M.ytdlp_version())
        if now_v and M.version_key(tag) <= now_v:
            return {"ok": True, "msg": "ya tenés la última versión de yt-dlp."}
        with M.http(f"{releases}/download/{tag}/SHA2-256SUMS") as r:
            sums = M.read_capped(r, 64 << 10)
        with M.http(f"{releases}/download/{tag}/SHA2-256SUMS.sig") as r:
            sig = M.read_capped(r, 64 << 10)
        if not M.pgpverify.verify(sums, sig):
            return {"ok": False, "msg": "la firma de yt-dlp no es válida: no se actualizó."}
        want = next(ln.split()[0].lower() for ln in sums.decode("utf-8", "replace").splitlines()
                    if ln.strip().endswith(" " + YTDLP_ZIP))
        h, size = M.hashlib.sha256(), 0
        with M.http(f"{releases}/download/{tag}/{YTDLP_ZIP}", 60) as r, open(part, "wb") as f:
            while chunk := r.read(1 << 16):
                size += len(chunk)
                if size > 150 << 20 or time.monotonic() > deadline:
                    return fail
                h.update(chunk)
                f.write(chunk)
        if h.hexdigest() != want:
            return fail
        shutil.rmtree(new, ignore_errors=True)
        with zipfile.ZipFile(part) as z:
            if any(n.startswith(("/", "\\")) or ".." in Path(n).parts for n in z.namelist()):
                return fail
            for info in z.infolist():
                dest = z.extract(info, new)
                mode = (info.external_attr >> 16) & 0o755        # zipfile no guarda "ejecutable": se repone
                if mode and not info.is_dir():
                    os.chmod(dest, mode)
        if M.ytdlp_version(new / YTDLP_EXE) != tag:
            return fail
        shutil.rmtree(old, ignore_errors=True)
        cur.rename(old)
        try:
            new.rename(cur)
        except OSError:
            old.rename(cur)
            return fail
        return {"ok": True, "msg": f"yt-dlp actualizado a {tag}."}
    except Exception:
        return fail
    finally:
        part.unlink(missing_ok=True)
        shutil.rmtree(new, ignore_errors=True)


# ---------------------------------------------------------------- portapapeles, papelera y llavero
# Tipos con los que los gestores de contraseñas piden que nadie lea lo que copian (nspasteboard.org).
PRIVADO = {"org.nspasteboard.ConcealedType", "org.nspasteboard.TransientType", "org.nspasteboard.AutoGeneratedType"}


def clip_text():
    """Texto del portapapeles (hasta 300 caracteres), salvo que quien lo copió pidió privacidad."""
    try:
        from AppKit import NSPasteboard, NSPasteboardTypeString
        pb = NSPasteboard.generalPasteboard()
        if PRIVADO & {str(t) for t in (pb.types() or [])}:
            return ""
        s = pb.stringForType_(NSPasteboardTypeString)
        return str(s)[:300] if s else ""
    except Exception:
        return ""


def clip_set(text):
    try:
        from AppKit import NSPasteboard, NSPasteboardTypeString
        pb = NSPasteboard.generalPasteboard()
        pb.clearContents()
        return bool(pb.setString_forType_(text, NSPasteboardTypeString))
    except Exception as e:
        M.log("portapapeles:", e)
        return False


def recycle(path):
    """Manda un archivo a la Papelera (se puede recuperar)."""
    try:
        from Foundation import NSURL, NSFileManager
        ok, _, _ = NSFileManager.defaultManager().trashItemAtURL_resultingItemURL_error_(
            NSURL.fileURLWithPath_(os.path.abspath(path)), None, None)
        return bool(ok) and not os.path.exists(path)
    except Exception:
        return False


# Clave de Freesound: se guarda en el llavero de macOS (como la clave de una red wifi), no en config.json.
# Se usa el programa security de Apple: la clave le llega por su entrada, nunca en la línea de comandos.
def key_seal(key):
    if not M.FS_KEY.fullmatch(key or ""):
        raise ValueError("clave")
    svc, acct = LLAVERO
    p = subprocess.run([SECURITY, "-i"], input=f"add-generic-password -U -s {svc} -a {acct} -w {key}\n".encode(),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    _clave.clear()
    if p.returncode != 0 or key_open("llavero") != key:
        raise OSError("llavero")
    return "llavero"


_clave = {}


def key_open(sealed):
    if sealed != "llavero":
        return None
    if "v" in _clave:
        return _clave["v"]
    try:
        p = subprocess.run([SECURITY, "find-generic-password", "-s", LLAVERO[0], "-a", LLAVERO[1], "-w"],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    except Exception:
        return None
    v = p.stdout.decode("utf-8", "replace").strip()
    if p.returncode != 0 or not M.FS_KEY.fullmatch(v):
        return None
    _clave["v"] = v
    return v


def key_forget():
    _clave.clear()
    try:
        subprocess.run([SECURITY, "delete-generic-password", "-s", LLAVERO[0], "-a", LLAVERO[1]],
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    except Exception:
        pass


def abrir(path):
    """Lo que en Windows es os.startfile: abre un archivo o una carpeta con su programa (Finder, TextEdit)."""
    subprocess.Popen(["/usr/bin/open", os.path.abspath(path)], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- escuchar los archivos de la biblioteca
# En Windows, la ventana lee cada carpeta como https://libN.yotengo.example/. En Mac no hay algo igual:
# un servidor propio, solo en esta compu (127.0.0.1), con una dirección secreta que cambia en cada arranque,
# sirve solo archivos de audio de las carpetas de la biblioteca (soporta saltar a un punto del tema).
for _ext, _tipo in {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".mp4": "audio/mp4",
                    ".wav": "audio/wav", ".flac": "audio/flac", ".ogg": "audio/ogg", ".opus": "audio/ogg",
                    ".aif": "audio/aiff", ".aiff": "audio/aiff", ".webm": "audio/webm"}.items():
    mimetypes.add_type(_tipo, _ext)


class ServidorBiblioteca:
    def __init__(self):
        self.base = None

    def iniciar(self, lib):
        import bottle
        from socketserver import ThreadingMixIn
        from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server
        token = secrets.token_urlsafe(24)
        app = bottle.Bottle()

        @app.get(f"/{token}/<i:int>/<ruta:path>")
        def archivo(i, ruta):
            roots = lib.roots()
            if i >= len(roots) or Path(ruta).suffix.lower().lstrip(".") not in AUDIO:
                return bottle.HTTPError(404)
            r = bottle.static_file(ruta, root=str(roots[i]))      # no deja salir de la carpeta
            r.set_header("Cache-Control", "no-store")
            return r

        class Callado(WSGIRequestHandler):
            def log_request(self, *a, **k):
                pass

            def log_message(self, *a, **k):
                pass

        class Hilos(ThreadingMixIn, WSGIServer):
            daemon_threads = True

        srv = make_server("127.0.0.1", 0, app, server_class=Hilos, handler_class=Callado)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{srv.server_port}/{token}/"
        return self.base


servidor = ServidorBiblioteca()


def _server_bind(self):
    """Como http.server.HTTPServer.server_bind, sin averiguar el nombre de la compu (socket.getfqdn).
    En Mac esa consulta sale a la red local: macOS pregunta si YO-Tengo puede "buscar dispositivos en
    la red local" y la ventana tarda en abrir. Lo usan el servidor de pywebview y el de la biblioteca."""
    socketserver.TCPServer.server_bind(self)
    host, port = self.server_address[:2]
    self.server_name, self.server_port = str(host), port


def host_of(self, path):
    """Dirección para escucharlo dentro de la ventana (ver ServidorBiblioteca)."""
    if not servidor.base:
        return None
    for i, r in enumerate(self.roots()):
        if L.inside(path, r):
            rel = Path(os.path.abspath(path)).relative_to(Path(os.path.abspath(r)))
            return f"{servidor.base}{i}/" + "/".join(urllib.parse.quote(p) for p in rel.parts)
    return None


# ---------------------------------------------------------------- registro de errores (versión de prueba)
ISSUES = "https://github.com/skybar10/YO-Tengo/issues/new"
_explain = M.explain
_work = M.Downloader._work


def log(*a):
    """Lo que main.py anota con log(): en Mac va al registro de errores."""
    R.anotar(*a)
    if M.DEBUG:
        print("[YO-Tengo]", *a, file=sys.stderr, flush=True)


def explain(text, fallback):
    """Antes de pasar el error de yt-dlp a algo entendible, se anota lo que dijo tal cual."""
    R.anotar("yt-dlp dijo:", str(text)[-1500:])
    return _explain(text, fallback)


def work(self, job, emit):
    try:
        return _work(self, job, emit)
    except Exception:
        R.excepcion("descarga")
        raise


def informe():
    """Lo que copia "avisar un problema": la versión, la Mac y el final del registro."""
    return f"YO-Tengo {M.VERSION} para Mac ({R.PRUEBA}) · {R.datos()}\n\n{R.ultimas(400) or '(el registro está vacío)'}\n"


def url_problema(registro):
    """La página de GitHub para contar un problema, ya con los datos de la Mac y el final del registro
    (lo que entre en la dirección: el registro entero queda copiado)."""
    arriba = ("Contá qué pasó:\n- Qué estabas haciendo:\n- Qué pasó:\n\n"
              f"Mac: YO-Tengo {M.VERSION} para Mac ({R.PRUEBA}) · {R.datos()}\n\n"
              "Final del registro de errores (podés borrar lo que no quieras mostrar):\n")
    lineas = registro.splitlines()
    while True:
        cuerpo = arriba + "```text\n" + "\n".join(lineas) + "\n```\n"
        url = ISSUES + "?" + urllib.parse.urlencode({"title": "[Mac] ", "body": cuerpo})
        if len(url) <= 7000 or not lineas:
            return url
        lineas = lineas[max(1, len(lineas) // 5):]


def abrir_url(url):
    subprocess.Popen(["/usr/bin/open", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def mac_aviso_ok(self):
    """Ya vio el aviso de que la app anota los errores: no se muestra más."""
    self._cfg["mac_aviso"] = True
    M.save_cfg(self._cfg)
    return True


def mac_registro(self):
    """Abre el registro en TextEdit, para leerlo."""
    if not R.ARCHIVO.exists():
        return False
    subprocess.Popen(["/usr/bin/open", "-e", str(R.ARCHIVO)], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def mac_reportar(self):
    """"Avisar un problema": copia el registro y abre GitHub con el problema ya empezado."""
    copiado = clip_set(informe())
    abrir_url(url_problema(R.ultimas(60)))
    return {"ok": True, "copiado": copiado}


def mac_js_error(self, texto):
    """Un error de la página (la interfaz): se anota, hasta 30 por vez que se abre la app."""
    n = getattr(self, "_errores_js", 0)
    if n < 30 and isinstance(texto, str):
        self._errores_js = n + 1
        R.anotar("ventana:", texto[:800])


# ---------------------------------------------------------------- la ventana
# Se agrega a la página al cargarla: esconde lo que en Mac no está (arrastrar afuera, actualizador
# de la app, bordes de Windows para cambiar el tamaño: en Mac se usan los del sistema)
# y cambia los textos que hablan de eso (recorrido, novedades).
UI_MAC = r"""(function(){
if(window.__ytMac)return;window.__ytMac=true;
document.documentElement.classList.add("mac");
var st=document.createElement("style");
st.textContent=".dg,#cDrag,#updBar,.grip,.acc[data-k=upd]{display:none!important}body.solid .win{border-radius:0!important}"+
  ".mrow{height:auto;min-height:42px;padding:8px 12px}.mrow span{flex:1;min-width:0}.mrow b{display:block}"+
  ".mrow small{display:block;font-size:10.5px;color:var(--mut);margin-top:2px}.mrow .acts{flex:none;display:flex;gap:10px}";
document.head.appendChild(st);
/* soltar archivos: la ruta la da macOS a Python (ver soltar_archivos); acá no hay nada que pasar */
window.chrome=window.chrome||{};if(!window.chrome.webview)window.chrome.webview={postMessageWithAdditionalObjects:function(){}};
/* recorrido: en Mac no se arrastra afuera de la ventana; el paso de sonidos termina al bajar el whoosh */
try{tDrag=function(d,n,ok){return tWait(1200).then(function(){return ok();});};}catch(e){}
try{TOURS.find(function(s){return s.tab==="snd";}).t="busca, escucha, guarda, descarga";}catch(e){}
/* módulos: en Mac los programas de link vienen adentro de la app, así que se suma y se saca al instante, sin bajar nada */
try{
  modAsk=function(k){
    if(mods.length<2)return;
    if(k!=="link"){modDel(k);return;}
    menu($(MOD[k].b),[[null,"sacar link",function(){modDel(k);},{sub:"tus archivos no se tocan. con el + vuelve al instante"}]]);
  };
  $("modAdd").onclick=function(){menu($("modAdd"),Object.keys(MOD).filter(function(k){return !hasMod(k);}).map(function(k){
    return [MOD[k].ic,MOD[k].n,function(){modPut(k);},{sub:MOD[k].d}];}));};
  /* la tecla de borrar de las Mac es Backspace: editando las pestañas, saca igual que Suprimir */
  document.addEventListener("keydown",function(e){
    if(!editing||touring||held||e.key!=="Backspace")return;
    var b=e.target.closest&&e.target.closest("[role=tab]");if(b){e.preventDefault();modAsk(b.dataset.m);}
  },true);
}catch(e){}
/* versión de prueba: los errores de la página van al registro (queda en esta Mac) */
var nE=0;function rep(m){if(nE++<30)try{pywebview.api.mac_js_error(String(m).slice(0,800))}catch(e){}}
window.addEventListener("error",function(e){rep((e.message||"error")+" ("+String(e.filename||"").split("/").pop()+":"+(e.lineno||0)+")"+(e.error&&e.error.stack?"\n"+e.error.stack:""));});
window.addEventListener("unhandledrejection",function(e){var r=e.reason;rep("promesa: "+(r&&(r.stack||r.message)||r));});
/* opciones: "avisar un problema" */
var op=document.getElementById("optPanel");
if(op&&!document.getElementById("macRep")){
  var o=document.createElement("div");o.className="orow mrow";
  o.innerHTML='<span><b>avisar un problema</b><small id="macRepSt">versión de prueba: copia el registro de errores y abre github para contarlo</small></span>'+
    '<span class="acts"><button class="lnk" id="macLog" title="abrir el registro de errores">ver</button><button class="lnk" id="macRep">avisar</button></span>';
  op.appendChild(o);
  document.getElementById("macLog").onclick=function(){pywebview.api.mac_registro().then(function(ok){if(!ok)toast("todavía no hay nada anotado.");});};
  document.getElementById("macRep").onclick=function(){pywebview.api.mac_reportar().then(function(r){
    var c=r&&r.copiado,s=document.getElementById("macRepSt");
    if(s)s.textContent=c?"copiado. contalo en github, o pegáselo (⌘V) a quien te pasó la app.":"se abrió github para contarlo.";
    toast(c?"registro copiado":"se abrió github");});};
}
/* aviso, una sola vez, cuando no haya otra pantalla abierta (bienvenida, recorrido) */
var sup=document.getElementById("sup"),av=document.getElementById("macAviso");
if(!av&&sup){
  av=document.createElement("div");av.className="terms";av.id="macAviso";av.hidden=true;
  av.innerHTML='<h1>versión de prueba para Mac</h1><div class="rws">'+
    '<div class="rw"><span class="ic" data-ic="check"></span><div><b>anota los errores</b><span>si algo falla, la app lo anota en un archivo de esta Mac, para poder arreglarlo.</span></div></div>'+
    '<div class="rw"><span class="ic" data-ic="home"></span><div><b>no se manda nada solo</b><span>el archivo queda en tu compu. sale solo si vos lo mandás, y antes lo podés leer.</span></div></div>'+
    '<div class="rw"><span class="ic red" data-ic="heart"></span><div><b>si algo anda mal</b><span>en opciones (el engranaje de arriba), "avisar un problema": copia el registro y abre github para contarlo.</span></div></div>'+
    '</div><div style="flex:1"></div><button class="main" id="macAvisoOk">entendido</button>';
  sup.parentNode.insertBefore(av,sup);
  av.querySelectorAll("[data-ic]").forEach(function(e){try{e.innerHTML=IC[e.dataset.ic]||""}catch(_){}});
  document.getElementById("macAvisoOk").onclick=function(){av.hidden=true;try{pywebview.api.mac_aviso_ok()}catch(e){}};
}
if(__AVISO__&&av){var libre=0,iv=setInterval(function(){
  var t=document.getElementById("tour"),ocupado=[].some.call(document.querySelectorAll(".terms"),function(x){return !x.hidden&&x!==av})||(t&&!t.hidden);
  libre=ocupado?0:libre+1;if(libre>=2){clearInterval(iv);av.hidden=false;}},700);}
})();"""


def soltar_archivos(api):
    """Archivos soltados sobre la ventana: macOS le da las rutas a pywebview (nunca las arma la página)."""
    from webview.dom import DOMEventHandler

    def soltado(e):
        files = ((e or {}).get("dataTransfer") or {}).get("files") or []
        paths = [f["pywebviewFullPath"] for f in files if isinstance(f, dict) and isinstance(f.get("pywebviewFullPath"), str)]
        api._dropped.extend(paths[:2000])
    try:
        api._main.dom.document.events.drop += DOMEventHandler(soltado)
    except Exception as e:
        M.log("soltar:", e)


def _on_main_loaded(self):
    first = not self._page
    self._page = True
    self._glass = False
    try:
        self._main.evaluate_js(UI_MAC.replace("__AVISO__", "false" if self._cfg.get("mac_aviso") else "true"))
    except Exception as e:
        M.log("ui mac:", e)
    if first:
        self._apply_pin()
        tope(self._main)
        try:
            self._main.events.minimized += lambda: threading.Thread(target=self._on_minimized, daemon=True).start()
        except Exception as e:
            M.log("sin aviso de minimizar:", e)
    soltar_archivos(self)
    self._js(self._main, "init", self.state())


def tope(win):
    """Tamaño máximo, como en Windows (el mínimo lo pone pywebview)."""
    try:
        from AppKit import NSSize
        from PyObjCTools import AppHelper
        AppHelper.callAfter(lambda: win.native.setMaxSize_(NSSize(*M.WIN_MAX)))
    except Exception as e:
        M.log("tamaño:", e)


def _apply_pin(self):
    """Pin prendido: la ventana y la burbuja quedan encima de las otras. Desde la 2.1.0 viene puesto
    (como en Windows): quien nunca lo tocó lo tiene prendido; quien lo sacó lo sigue teniendo sacado."""
    pin = bool(self._cfg.get("pin", True))
    if self._main is not None:
        self._main.on_top = pin
    if self._bub is not None and self._bub_ready.is_set():
        p = self._bub.native
        a_ui(lambda: p.setLevel_(NIVEL_PIN if pin else 0))


def dialogo(api, abrir):
    """Elegir carpeta o archivos con la ventana fijada: macOS abre ese cuadro más abajo que una ventana
    fijada encima, y quedaría tapado por YO-Tengo. Mientras está abierto, la ventana se suelta; al cerrarlo,
    vuelve a quedar fijada (si el pin está puesto). Las dos cosas pasan en orden en el hilo de la ventana."""
    fijada = api._main is not None and bool(api._cfg.get("pin", True))
    if fijada:
        api._main.on_top = False
    try:
        return abrir()
    finally:
        if fijada:
            api._apply_pin()


def dialogos_delante(api, win):
    original = win.create_file_dialog
    win.create_file_dialog = lambda *a, **k: dialogo(api, lambda: original(*a, **k))


# ---------------------------------------------------------------- la burbuja
# La misma página que en Windows (bubble.html). Lo que cambia es cómo se maneja su ventana:
# - es un panel que no se lleva el foco (tocarla no saca a la persona del programa que está usando),
#   está en todos los escritorios y no tiene bordes;
# - la ventana mide siempre lo desplegado; lo que no está dibujado deja pasar los clics: un hilo mira
#   dónde está el mouse (cerrada: solo el círculo recibe clics; abierta: todo) y le avisa a la página
#   cuando entra o sale (hace lo que en Windows hace la región de clics);
# - medidas en puntos y desde abajo a la izquierda de la pantalla, como las da macOS.
TAM, ANCHO, FUERA, MARGEN, CIRCULO = M.B_SMALL, M.B_WIDE, M.B_EDGE, M.B_MARGIN, M.B_CIRCLE
NIVEL_PIN = 25                       # NSStatusWindowLevel: el mismo que la ventana con pin
FORZAR_MOVIMIENTO = False            # las pruebas lo prenden (la Mac de GitHub tiene "reducir movimiento")
_clases = {}
_API = {}

BUB_JS = r"""(function(){if(!window.app||app.macHover)return;
app.macHover=function(on){var c=document.getElementById("circ");
  c.dispatchEvent(new MouseEvent(on?"mouseenter":"mouseleave"));
  if(!on)document.documentElement.dispatchEvent(new MouseEvent("mouseleave"));};})();"""


def en_ui(fn, espera=5):
    """Corre fn en el hilo de las ventanas y devuelve lo que dé."""
    from Foundation import NSThread
    from PyObjCTools import AppHelper
    if NSThread.isMainThread():
        return fn()
    listo, res = threading.Event(), {}

    def go():
        try:
            res["v"] = fn()
        except Exception as e:
            res["e"] = e
        finally:
            listo.set()
    AppHelper.callAfter(go)
    if not listo.wait(espera):
        raise TimeoutError("la ventana no respondió")
    if "e" in res:
        raise res["e"]
    return res.get("v")


def a_ui(fn):
    """Corre fn en el hilo de las ventanas, sin esperar (en orden con lo anterior)."""
    from PyObjCTools import AppHelper
    AppHelper.callAfter(fn)


def area(x=None, y=None):
    """Lugar útil (sin la barra de arriba ni el Dock) de la pantalla donde está (x, y);
    sin punto, el de la pantalla principal. Devuelve (izquierda, abajo, derecha, arriba)."""
    def go():
        from AppKit import NSScreen
        pant = list(NSScreen.screens() or [])
        s = pant[0] if pant else NSScreen.mainScreen()
        if x is not None:
            for p in pant:
                f = p.frame()
                if f.origin.x <= x < f.origin.x + f.size.width and f.origin.y <= y < f.origin.y + f.size.height:
                    s = p
                    break
        v = s.visibleFrame()
        return v.origin.x, v.origin.y, v.origin.x + v.size.width, v.origin.y + v.size.height
    return en_ui(go)


def ajustar(x, y, borde=True):
    """Como _snap en Windows: la burbuja queda adentro de la pantalla; con borde, pegada al más cercano."""
    x0, y0, x1, y1 = area(x + TAM / 2, y + TAM / 2)
    lo_x, hi_x, lo_y, hi_y = x0 - FUERA, x1 - TAM + FUERA, y0 - FUERA, y1 - TAM + FUERA
    x, y = min(max(x, lo_x), hi_x), min(max(y, lo_y), hi_y)
    if borde:
        d = {"l": x - lo_x, "r": hi_x - x, "b": y - lo_y, "t": hi_y - y}
        lado = min(d, key=d.get)
        x = lo_x if lado == "l" else hi_x if lado == "r" else x
        y = lo_y if lado == "b" else hi_y if lado == "t" else y
    return x, y


def poco_movimiento():
    """La Mac tiene prendido "reducir movimiento": la ventana no viaja hasta la burbuja."""
    if FORZAR_MOVIMIENTO:
        return False
    try:
        from AppKit import NSWorkspace
        return bool(NSWorkspace.sharedWorkspace().accessibilityDisplayShouldReduceMotion())
    except Exception:
        return False


def panel_burbuja():
    """La clase de la ventana de la burbuja: un panel sin bordes que no se lleva el foco."""
    if "panel" not in _clases:
        import AppKit
        import objc
        sin_foco = getattr(AppKit, "NSWindowStyleMaskNonactivatingPanel", 1 << 7)

        class YTBurbuja(AppKit.NSPanel):
            def initWithContentRect_styleMask_backing_defer_(self, r, m, b, d):
                self = objc.super(YTBurbuja, self).initWithContentRect_styleMask_backing_defer_(
                    r, AppKit.NSWindowStyleMaskBorderless | sin_foco, b, d)
                if self is not None:
                    self.setHidesOnDeactivate_(False)
                    self.setBecomesKeyOnlyIfNeeded_(True)
                return self

            def canBecomeKeyWindow(self):
                return False

            def canBecomeMainWindow(self):
                return False

            def standardWindowButton_(self, b):
                # pywebview esconde los botones de la ventana; sin bordes no hay: se le da uno que no está en ningún lado
                return objc.super(YTBurbuja, self).standardWindowButton_(b) or AppKit.NSButton.alloc().init()
        _clases["panel"] = YTBurbuja
    return _clases["panel"]


def mac_ventanas():
    """Antes de abrir la app: el primer clic en la burbuja llega a la página aunque YO-Tengo no esté
    al frente, y tocar el ícono del Dock con la burbuja a la vista vuelve a la ventana."""
    import objc
    from webview.platforms import cocoa

    def primer_clic(self, event):
        w = self.window()
        return bool(w is not None and isinstance(w, panel_burbuja()))
    try:
        objc.classAddMethods(cocoa.BrowserView.WebKitHost,
                             [objc.selector(primer_clic, selector=b"acceptsFirstMouse:", signature=b"Z@:@")])
    except Exception as e:
        M.log("primer clic:", e)

    class YTApp(cocoa.BrowserView.AppDelegate):
        def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visibles):
            api = _API.get("api")
            if api is not None and api._mode == "bubble" and not api._quitting:
                threading.Thread(target=api.to_window, daemon=True).start()
            return True
    cocoa.BrowserView.AppDelegate = YTApp


def _bub_xy(self):
    """Dónde va el círculo (esquina de abajo a la izquierda de su cuadrado): donde la dejaron,
    o abajo a la derecha de la pantalla principal, arriba del Dock."""
    pos = self._cfg.get("bubble")
    try:
        return ajustar(float(pos["x"]), float(pos["y"]), borde=False)
    except Exception:
        x0, y0, x1, y1 = area()
        return x1 - TAM + FUERA, y0 - FUERA


def _circulo_x(self):
    wx = self._bf[0]
    return wx + (ANCHO - TAM if self._dir == "l" else 0)


def to_bubble(self):
    """Botón de achicar, Esc o minimizar: la ventana se achica hasta la burbuja y se esconde."""
    if self._mode == "bubble":              # Esc dos veces seguidas: ya está yendo
        return True
    if not self._accepted() or not self._base() or self._main is None or self._quitting:
        return False
    self._mode = "bubble"
    self._shrink()
    if self._bub is None:
        from webview.platforms import cocoa
        _clases.setdefault("ventana", cocoa.BrowserView.WindowHost)
        cocoa.BrowserView.WindowHost = panel_burbuja()     # solo para esta ventana (ver _on_bub_loaded)
        self._bub = webview.create_window(
            "YO-Tengo · burbuja", url=str(M.UI / "bubble.html"), js_api=M.BubbleApi(self),
            width=ANCHO, height=TAM, frameless=True, transparent=True, easy_drag=False, focus=False,
            resizable=False, on_top=False, shadow=False, hidden=True, background_color="#000000")
        self._bub.events.loaded += self._on_bub_loaded
    else:
        self._js(self._bub, "reset")
        self._sync_bubble()
        self._show_bubble()
        self._js(self._bub, "hello")
    self._main.hide()
    if not self._watching:
        self._watching = True
        threading.Thread(target=self._watch, daemon=True).start()
        threading.Thread(target=self._raton, daemon=True).start()
    return True


def _on_bub_loaded(self):
    from AppKit import NSColor
    from webview.platforms import cocoa
    if "ventana" in _clases:
        cocoa.BrowserView.WindowHost = _clases["ventana"]
    p = self._bub.native

    def preparar():
        # en todos los escritorios, quieta al cambiar de escritorio, fuera de ⌘` y junto a apps en pantalla completa
        p.setCollectionBehavior_((1 << 0) | (1 << 4) | (1 << 6) | (1 << 8))
        p.setHidesOnDeactivate_(False)
        p.setOpaque_(False)
        p.setHasShadow_(False)
        p.setBackgroundColor_(NSColor.clearColor())
        p.setIgnoresMouseEvents_(True)
    try:
        en_ui(preparar)
        self._bub.evaluate_js(BUB_JS)
    except Exception as e:
        M.log("burbuja:", e)
    self._bub_ready.set()
    self._sync_bubble()
    if self._mode == "bubble":
        self._show_bubble()
        self._js(self._bub, "hello")


def _show_bubble(self):
    x, y = self._bub_xy()
    self._place(x, y)
    p, nivel = self._bub.native, NIVEL_PIN if self._cfg.get("pin", True) else 0
    a_ui(lambda: (p.setLevel_(nivel), p.orderFrontRegardless()))


def _place(self, x, y):
    """Ubica la burbuja con el círculo en (x, y) y elige hacia dónde se despliega."""
    from AppKit import NSMakeRect
    x0, y0, x1, y1 = area(x + TAM / 2, y + TAM / 2)
    self._dir = "l" if x + ANCHO > x1 else "r"
    wx = x if self._dir == "r" else x + TAM - ANCHO
    self._bf = (wx, y)
    p = self._bub.native
    a_ui(lambda: p.setFrame_display_(NSMakeRect(wx, y, ANCHO, TAM), True))
    self.bub_open(False)
    self._js(self._bub, "side", self._dir)


def bub_open(self, on):
    """Desplegada recibe clics en todo el ancho; cerrada, solo en el círculo (lo aplica _raton)."""
    self._abierta = bool(on)


def bub_inside(self):
    """¿El mouse está sobre la burbuja?"""
    from AppKit import NSEvent
    bf = getattr(self, "_bf", None)
    if not bf:
        return False
    p = NSEvent.mouseLocation()
    return bf[0] <= p.x < bf[0] + ANCHO and bf[1] <= p.y < bf[1] + TAM


def _raton(self):
    """Mira dónde está el mouse: deja pasar los clics fuera de lo dibujado y avisa a la página
    cuando el mouse entra o sale (para desplegarla y plegarla)."""
    from AppKit import NSEvent
    dentro = None
    while not self._quitting:
        time.sleep(0.04)
        bf = getattr(self, "_bf", None)
        if self._mode != "bubble" or not self._bub_ready.is_set() or not bf:
            dentro = None
            continue
        if getattr(self, "_apretando", False):
            continue
        p = NSEvent.mouseLocation()
        x0 = bf[0] if getattr(self, "_abierta", False) else _circulo_x(self)
        x1 = bf[0] + ANCHO if getattr(self, "_abierta", False) else x0 + TAM
        d = x0 <= p.x < x1 and bf[1] <= p.y < bf[1] + TAM
        if d != dentro:
            dentro = d
            panel = self._bub.native
            a_ui(lambda v=not d: panel.setIgnoresMouseEvents_(v))
            self._js(self._bub, "macHover", d)


def bub_press(self, url=None):
    """Se apretó el círculo: si el mouse se mueve, la burbuja lo sigue y al soltar se pega al borde;
    si se suelta sin mover, es un clic y abre la ventana."""
    from AppKit import NSEvent, NSPoint
    if self._bub is None or self._mode != "bubble" or not getattr(self, "_bf", None):
        return None
    p = self._bub.native
    start = NSEvent.mouseLocation()
    off_x, off_y = start.x - self._bf[0], start.y - self._bf[1]
    moved, t0 = False, time.monotonic()
    self._apretando = True
    try:
        while NSEvent.pressedMouseButtons() & 1 and time.monotonic() - t0 < 120:
            pt = NSEvent.mouseLocation()
            if not moved and abs(pt.x - start.x) + abs(pt.y - start.y) > 5:
                moved = True
                self.bub_open(False)
                self._js(self._bub, "drag", True)
            if moved:
                nx, ny = pt.x - off_x, pt.y - off_y
                self._bf = (nx, ny)
                a_ui(lambda o=NSPoint(nx, ny): p.setFrameOrigin_(o))
            time.sleep(0.012)
    finally:
        self._apretando = False
    if not moved:
        self.to_window(url)
        return "click"
    x, y = ajustar(_circulo_x(self), self._bf[1])
    self._cfg["bubble"] = {"x": x, "y": y}
    M.save_cfg(self._cfg)
    self._place(x, y)
    self._js(self._bub, "drag", False)
    return "drag"


def to_window(self, url=None):
    self._mode = "window"
    self._unshrink()
    if self._bub is not None and self._bub_ready.is_set():
        self._anchor()
        p = self._bub.native
        a_ui(lambda: p.orderOut_(None))
        self._from_bub = True
    m = self._main.native
    a_ui(lambda: m.isMiniaturized() and m.deminiaturize_(None))
    self._main.show()
    self._apply_pin()
    if url and M.yt_id(url):
        self._js(self._main, "load", M.yt_url(M.yt_id(url)))


def _anchor(self):
    """Ubica la ventana pegada a la burbuja, hacia el lado donde hay lugar."""
    from AppKit import NSPoint
    m = self._main.native
    fr = en_ui(lambda: m.frame())
    w, h = fr.size.width, fr.size.height
    cx0, by = _circulo_x(self), self._bf[1]
    left, bottom, right, top = cx0 + MARGEN, by + MARGEN, cx0 + TAM - MARGEN, by + TAM - MARGEN
    cx, cy = (left + right) / 2, (top + bottom) / 2
    x0, y0, x1, y1 = area(cx, cy)
    x = left if cx < x0 + (x1 - x0) / 3 else right - w              # a la izquierda → se abre a la derecha
    y = top - h if cy > y1 - (y1 - y0) / 3 else bottom              # arriba → se abre hacia abajo
    x, y = min(max(x, x0), x1 - w), min(max(y, y0), y1 - h)
    a_ui(lambda: m.setFrameOrigin_(NSPoint(x, y)))


def _shrink(self):
    """La ventana se achica y viaja hasta donde aparece la burbuja (lo de adentro se apaga antes).
    Minimizada, o con "reducir movimiento", no viaja."""
    from AppKit import NSMakeRect, NSSize
    self._before = None
    m = self._main.native
    try:
        mini, vis, fr, ms = en_ui(lambda: (bool(m.isMiniaturized()), bool(m.isVisible()), m.frame(), m.minSize()))
    except Exception:
        return
    if mini or not vis or poco_movimiento():
        return
    x0, y0, w0, h0 = fr.origin.x, fr.origin.y, fr.size.width, fr.size.height
    self._before = (x0, y0, w0, h0, ms.width, ms.height)
    bx, by = self._bub_xy()
    cx, cy, d = bx + TAM / 2, by + TAM / 2, CIRCULO
    self._js(self._main, "shrink", True)
    a_ui(lambda: m.setMinSize_(NSSize(1, 1)))
    time.sleep(0.13)
    dur, t0 = 0.32, time.monotonic()
    while True:
        p = min(1.0, (time.monotonic() - t0) / dur)
        e = 1 - (1 - p) ** 3
        r = NSMakeRect(x0 + (cx - d / 2 - x0) * e, y0 + (cy - d / 2 - y0) * e, w0 + (d - w0) * e, h0 + (d - h0) * e)
        a_ui(lambda r=r: m.setFrame_display_(r, True))
        if p >= 1:
            break
        time.sleep(0.012)


def _unshrink(self):
    """Devuelve la ventana a su tamaño (antes de ubicarla junto a la burbuja) y prende lo de adentro."""
    from AppKit import NSMakeRect, NSSize
    b, self._before = getattr(self, "_before", None), None
    if b:
        m = self._main.native
        a_ui(lambda: (m.setFrame_display_(NSMakeRect(*b[:4]), True), m.setMinSize_(NSSize(b[4], b[5]))))
    self._js(self._main, "shrink", False)


def _on_minimized(self):
    """Minimizar (⌘M o desde el menú) la vuelve burbuja, como el botón y Esc."""
    time.sleep(0.15)
    if self._mode == "window" and not self._quitting:
        self.to_bubble()


def leer_solo(pb):
    """¿Se puede mirar lo copiado sin que la persona toque nada? Las Mac nuevas pueden avisar
    "YO-Tengo quiere pegar…": si la persona dijo que no (o macOS pregunta cada vez), no se mira solo;
    el link se puede soltar sobre la burbuja o pegar con ⌘V en la ventana. Como mucho, el aviso sale una vez."""
    try:
        modo = int(pb.accessBehavior())
    except Exception:
        return True                     # macOS sin ese aviso
    return modo in (0, 2)               # por defecto o "siempre permitir" (1: preguntar, 3: nunca)


def _watch(self):
    """Mira si copiaste un link de YouTube (solo con la burbuja a la vista)."""
    from AppKit import NSPasteboard
    seq, avisado = None, False
    while not self._quitting:
        time.sleep(0.4)
        if self._mode != "bubble" or not self._bub_ready.is_set():
            continue
        try:
            pb = NSPasteboard.generalPasteboard()
            now = pb.changeCount()
            if now == seq:
                continue
            seq = now
            if "link" not in self._mods:        # sin el módulo link, el portapapeles no se lee
                continue
            if not leer_solo(pb):
                if not avisado:
                    avisado = True
                    M.log("portapapeles: macOS no deja mirarlo solo")
                continue
            vid = M.yt_id(clip_text())
            if vid and vid != self._last_clip and not self._dl.busy:
                self._last_clip = vid
                self._js(self._bub, "clip", M.yt_url(vid))
        except Exception as e:
            M.log("portapapeles:", e)
            time.sleep(2)


def lib_show(self, iid):
    """Abre el Finder con el archivo marcado (solo archivos de la biblioteca)."""
    x = self._lib.get(iid)
    if x and os.path.isfile(x["path"]) and any(L.inside(x["path"], r) for r in self._lib.roots()):
        subprocess.Popen(["/usr/bin/open", "-R", os.path.abspath(x["path"])], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def credits(self, iid, key=None):
    text = self.credit_text(iid, key)
    return bool(text) and clip_set(text)


def fs_copy(self, which):
    text = M.FS_FORM.get(str(which))
    return bool(text) and clip_set(text)


_fs_disconnect = M.Api.fs_disconnect


def fs_disconnect(self):
    key_forget()
    return _fs_disconnect(self)


def guardar_tamano(api):
    """Al cambiar el tamaño con los bordes de la ventana, se recuerda (medio segundo después de soltar)."""
    hora = {"t": 0.0}

    def resized(width, height):
        if api._mode != "window":            # el viaje hasta la burbuja la achica: ese tamaño no se guarda
            return
        api._cfg["size"] = [round(width), round(height)]
        hora["t"] = t = time.monotonic()

        def guardar():
            time.sleep(0.5)
            if hora["t"] == t and not api._quitting:
                M.save_cfg(api._cfg)
        threading.Thread(target=guardar, daemon=True).start()
    return resized


# ---------------------------------------------------------------- blindaje (como harden_webview en Windows)
_blindado = []


def blindar(permitidas):
    """Cierra el puente entre la página y Python:
    - solo se aceptan mensajes de la página propia de la app (servidor local de pywebview);
    - solo se pueden llamar los nombres exactos de la lista;
    - la ventana no puede navegar a otra página ni abrir ventanas nuevas."""
    if _blindado:
        return
    _blindado.append(True)
    import objc
    import WebKit
    import webview.http as wvhttp
    from webview.platforms import cocoa
    from webview.util import js_bridge_call

    def propia(uri):
        srv = wvhttp.global_server
        return bool(srv and srv.address) and str(uri).startswith(srv.address)

    def llamada(window, func_name, param, value_id):
        if func_name in M.PYWEBVIEW_CALLS or func_name in permitidas(window):
            return js_bridge_call(window, func_name, param, value_id)
        M.log("llamada rechazada:", func_name)

    cocoa.js_bridge_call = llamada

    class YTPuente(cocoa.BrowserView.JSBridge):
        def userContentController_didReceiveScriptMessage_(self, controller, message):
            try:
                fr = message.frameInfo()
                ok = bool(fr.isMainFrame()) and propia(fr.request().URL().absoluteString())
            except Exception:
                ok = False
            if not ok:
                M.log("mensaje rechazado")
                return
            return objc.super(YTPuente, self).userContentController_didReceiveScriptMessage_(controller, message)

    class YTDelegado(cocoa.BrowserView.BrowserDelegate):
        def webView_decidePolicyForNavigationAction_decisionHandler_(self, wv, action, handler):
            try:
                uri = str(action.request().URL().absoluteString())
            except Exception:
                uri = ""
            if uri != "about:blank" and not propia(uri):
                M.log("navegación cancelada:", uri)
                handler(WebKit.WKNavigationActionPolicyCancel)
                return
            return objc.super(YTDelegado, self).webView_decidePolicyForNavigationAction_decisionHandler_(wv, action, handler)

        def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(self, wv, config, action, features):
            M.log("ventana nueva bloqueada")
            return None

    cocoa.BrowserView.JSBridge = YTPuente
    cocoa.BrowserView.BrowserDelegate = YTDelegado


# ---------------------------------------------------------------- cerrar
# El botón de cerrar es una llamada de la página: pywebview la atiende en un hilo aparte y, al terminar,
# le devuelve la respuesta a la página. Si la ventana ya no está, ese hilo espera para siempre y Python no
# termina: la ventana se va, pero la app queda trabada en el Dock. Por eso se cierra un momento después
# de contestar y, cerrada la ventana, el programa termina aunque haya quedado algún hilo esperando.
ESPERA_CIERRE = 6                    # segundos: si la ventana no terminó de cerrarse, se termina igual
_cierre = {"forzar": False}          # lo prende salir_al_cerrar() (en las pruebas, la app sigue después de cerrar)
_on_closing_main = M.Api._on_closing


def close(self):
    threading.Timer(0.3, self._quit).start()


def _on_closing(self):
    if _cierre["forzar"] and not self._quitting:
        def tope_cierre():
            time.sleep(ESPERA_CIERRE)
            R.anotar("cerrar: la ventana no terminó de cerrarse; se termina igual")
            os._exit(0)
        threading.Thread(target=tope_cierre, daemon=True).start()
    _on_closing_main(self)


def salir_al_cerrar(despues=None):
    """La app de verdad: abre, y al cerrar la ventana termina el programa."""
    _cierre["forzar"] = True
    arrancar(despues)
    fin = time.monotonic() + 1.5         # lo que esté guardando algo tiene un momento para terminar
    for h in threading.enumerate():
        if h is not threading.current_thread() and not h.daemon:
            h.join(max(0, fin - time.monotonic()))
    os._exit(0)


# ---------------------------------------------------------------- adaptar main.py
def _adaptar():
    os.startfile = abrir                                   # open_folder y open_license (main.py) lo usan
    http.server.HTTPServer.server_bind = _server_bind
    M.CREATE_NO_WINDOW = 0                                 # en Mac, subprocess no acepta otro valor
    M.CFG_FILE = APOYO / "config.json"
    M.UPD_DIR = APOYO / "actualizacion"
    M.BIN, M.FFMPEG_DIR = BIN, BIN / "ffmpeg"
    M.YTDLP, M.DENO = BIN / "yt-dlp" / YTDLP_EXE, BIN / "deno"
    M.FFMPEG, M.FFPROBE = M.FFMPEG_DIR / "ffmpeg", M.FFMPEG_DIR / "ffprobe"
    M.LICENSE_FILE = RECURSOS / "LICENCIA.txt"
    # módulos (2.2): una sola descarga con los tres. Las marcas van en la carpeta de configuración (adentro de la app
    # no se puede escribir) y los programas de link vienen incluidos: no se bajan (sería el instalador de Windows) ni se borran.
    M.MOD_DIR = APOYO / "modulos"
    M.link_files = lambda: True
    M.link_clean = lambda: True
    M.log, M.explain = log, explain                        # versión de prueba: los errores van al registro
    M.Downloader._work = work
    M.FS_FORM["desc"] = M.FS_FORM["desc"].replace("a free Windows desktop app", "a free desktop app for Windows and Mac")
    for name in ("downloads_dir", "music_dir", "nice", "base_ok", "child_env", "popen", "update_ytdlp",
                 "clip_text", "recycle", "key_seal", "key_open"):
        setattr(M, name, globals()[name])
    M.hwnd_of = lambda win: None                           # lo que quede de Windows no encuentra ventana y no hace nada
    M.apply_glass = lambda h, dark=True: False
    M.glass_tone = lambda h, dark=True: None
    M.already_running = lambda: False                      # macOS ya abre una sola vez cada app
    M.Downloader.kill = kill
    L.Library.host_of = host_of
    A = M.Api
    A._on_main_loaded = _on_main_loaded
    A._apply_pin = _apply_pin
    A._upd_boot = lambda self: None                        # actualizador de la app: apagado en Mac
    # quien instala en Mac no tiene carpetas de la 1.8 (y mirar Descargas al abrir pediría permiso)
    A._old_dirs = lambda self: (APOYO / "sin-1.8" / "Audio", APOYO / "sin-1.8" / "Sonidos")
    for name in ("to_bubble", "_on_bub_loaded", "_show_bubble", "_place", "bub_open", "bub_inside", "bub_press",
                 "to_window", "_anchor", "_shrink", "_unshrink", "_on_minimized", "_watch", "_bub_xy", "_raton"):
        setattr(A, name, globals()[name])                  # la burbuja (ver "la burbuja", arriba)
    A.close, A._on_closing = close, _on_closing            # ver "cerrar", arriba
    A.drag_out = lambda self, kind, iid=None, key=None: False
    A.win_resize = lambda self, edge: None
    A.lib_show = lib_show
    A.credits = credits
    A.fs_copy = fs_copy
    A.fs_disconnect = fs_disconnect
    A.mac_aviso_ok = mac_aviso_ok
    A.mac_registro = mac_registro
    A.mac_reportar = mac_reportar
    A.mac_js_error = mac_js_error


_adaptar()


def tamano_inicial(cfg):
    try:
        from AppKit import NSScreen
        vf = NSScreen.mainScreen().visibleFrame().size
        aw, ah = int(vf.width), int(vf.height)
    except Exception:
        aw, ah = 1280, 800
    try:
        sw, sh = int(cfg["size"][0]), int(cfg["size"][1])
    except Exception:
        sw, sh = M.WIN_W, M.WIN_H
    return (min(max(sw, M.WIN_MIN[0]), M.WIN_MAX[0], aw), min(max(sh, M.WIN_MIN[1]), M.WIN_MAX[1], ah))


def arrancar(despues=None):
    """Lo que en Windows es main.main(). despues(api): para las pruebas (corre en otro hilo)."""
    R.inicio(M.VERSION)
    preparar_bin()
    threading.Thread(target=M.check_ytdlp, daemon=True).start()
    api = M.Api()
    webview.settings["ALLOW_FILE_URLS"] = False
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    _API["api"] = api
    blindar(lambda w: MAC_CALLS if w is api._main else M.BUB_CALLS if w is api._bub else set())
    mac_ventanas()
    servidor.iniciar(api._lib)
    w, h = tamano_inicial(api._cfg)
    win = webview.create_window(M.APP_NAME, url=str(M.UI / "window.html"), js_api=api, width=w, height=h,
                                frameless=True, easy_drag=False, resizable=True, min_size=M.WIN_MIN,
                                background_color="#0e0e10", on_top=bool(api._cfg.get("pin", True)))
    api._main = win
    dialogos_delante(api, win)
    win.events.loaded += api._on_main_loaded
    win.events.closing += api._on_closing
    win.events.resized += guardar_tamano(api)
    if despues:
        threading.Thread(target=despues, args=(api,), daemon=True).start()
    webview.start(gui="cocoa", private_mode=True, localization=MENU)
    R.anotar("── cerró")
    return api


# menú de arriba de la pantalla (el de macOS), en castellano
MENU = {"global.quitConfirmation": "¿Querés salir?", "global.ok": "OK", "global.quit": "Salir", "global.cancel": "Cancelar",
        "global.saveFile": "Guardar archivo", "cocoa.menu.about": "Acerca de", "cocoa.menu.services": "Servicios",
        "cocoa.menu.view": "Ver", "cocoa.menu.edit": "Edición", "cocoa.menu.hide": "Ocultar",
        "cocoa.menu.hideOthers": "Ocultar otros", "cocoa.menu.showAll": "Mostrar todo", "cocoa.menu.quit": "Salir de",
        "cocoa.menu.fullscreen": "Pantalla completa", "cocoa.menu.cut": "Cortar", "cocoa.menu.copy": "Copiar",
        "cocoa.menu.paste": "Pegar", "cocoa.menu.selectAll": "Seleccionar todo"}
