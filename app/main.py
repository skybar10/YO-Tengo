# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""YO-Tengo: música libre y tu propio material, en tu compu (mp3 u original)."""
import base64
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from ctypes import wintypes
from pathlib import Path

import webview

import ed25519
import firma_publica
import library as L
import pgpverify

VERSION = "2.2.0"
AUTHOR = "Ni_cO"
TIP_AFTER = 10                   # descargas antes del único aviso de "apoyar"
APP_NAME = "YO-Tengo"
TERMS = "1.9"                     # versión del aviso que el usuario aceptó (1.9: privacidad y seguridad al día)
FROZEN = getattr(sys, "frozen", False)
BASE = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
UI = Path(getattr(sys, "_MEIPASS", BASE)) / "ui"
# instalada: solo su propia carpeta bin (nunca una carpeta compartida); en desarrollo: la del proyecto
BIN = BASE / "bin" if FROZEN else BASE.parent / "bin"
YTDLP = BIN / "yt-dlp" / "yt-dlp.exe"   # versión carpeta: arranca ~3 veces más rápido
FFMPEG_DIR = BIN / "ffmpeg"
DENO = BIN / "deno.exe"
FFMPEG = FFMPEG_DIR / "ffmpeg.exe"
FFPROBE = FFMPEG_DIR / "ffprobe.exe"
LICENSE_FILE = (BASE if FROZEN else BASE.parent) / "LICENCIA.txt"
CFG_FILE = Path(os.environ.get("APPDATA") or Path.home()) / ("YoTengo" if FROZEN else "YoTengo-dev") / "config.json"
CREATE_NO_WINDOW = 0x08000000
DEBUG = not FROZEN and os.environ.get("YT_DEBUG") == "1"


def log(*a):
    if DEBUG:
        print("[YO-Tengo]", *a, file=sys.stderr, flush=True)

WIN_W, WIN_H = 380, 540          # tamaño inicial (px lógicos); se agranda con la esquina de abajo
WIN_MIN, WIN_MAX = (340, 456), (560, 820)
B_MARGIN, B_CIRCLE, B_PILL = 24, 56, 340
B_SMALL = B_MARGIN * 2 + B_CIRCLE  # burbuja cerrada: 104
B_EDGE = B_MARGIN - 20             # pegada al borde: el círculo queda a 20 px
B_WIDE = B_MARGIN * 2 + B_PILL     # burbuja desplegada: 388 (la ventana siempre mide esto)

YT_RE = re.compile(r"(?:youtube\.com/(?:watch\?(?:[^#\s]*?&)?v=|shorts/|live/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])", re.I)
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def yt_id(text):
    m = YT_RE.search(text or "")
    return m.group(1) if m else None


def yt_url(vid):
    return f"https://www.youtube.com/watch?v={vid}"


# ---------------------------------------------------------------- Win32
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
gdi32 = ctypes.WinDLL("gdi32")
HWND = wintypes.HWND
user32.SetWindowPos.argtypes = [HWND, HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.GetWindowRect.argtypes = [HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetDpiForWindow.argtypes = [HWND]
user32.GetDpiForWindow.restype = wintypes.UINT
user32.ShowWindow.argtypes = [HWND, ctypes.c_int]
user32.GetWindowLongPtrW.argtypes = [HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetForegroundWindow.restype = HWND
user32.SetForegroundWindow.argtypes = [HWND]
user32.GetClassNameW.argtypes = [HWND, ctypes.c_wchar_p, ctypes.c_int]
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.FindWindowW.restype = HWND
user32.OpenClipboard.argtypes = [HWND]
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = ctypes.c_void_p
user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
user32.RegisterClipboardFormatW.argtypes = [ctypes.c_wchar_p]
user32.RegisterClipboardFormatW.restype = wintypes.UINT
user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
user32.MonitorFromWindow.argtypes = [HWND, wintypes.DWORD]
user32.MonitorFromWindow.restype = ctypes.c_void_p
user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
user32.MonitorFromPoint.restype = ctypes.c_void_p
user32.MessageBoxW.argtypes = [HWND, ctypes.c_wchar_p, ctypes.c_wchar_p, wintypes.UINT]
user32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.IsIconic.argtypes = [HWND]
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, ctypes.c_wchar_p]
kernel32.CreateMutexW.restype = wintypes.HANDLE
dwmapi.DwmSetWindowAttribute.argtypes = [HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
dwmapi.DwmExtendFrameIntoClientArea.argtypes = [HWND, ctypes.c_void_p]
gdi32.CreateRectRgn.argtypes = [ctypes.c_int] * 4
gdi32.CreateRectRgn.restype = ctypes.c_void_p
user32.SetWindowRgn.argtypes = [HWND, ctypes.c_void_p, wintypes.BOOL]
user32.AdjustWindowRectExForDpi.argtypes = [ctypes.POINTER(wintypes.RECT), wintypes.DWORD, wintypes.BOOL, wintypes.DWORD, wintypes.UINT]
user32.GetDpiForSystem.restype = wintypes.UINT

HWND_BOTTOM, HWND_TOPMOST, HWND_NOTOPMOST = HWND(1), HWND(-1), HWND(-2)
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE = 0x1, 0x2, 0x4, 0x10


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


class MARGINS(ctypes.Structure):
    _fields_ = [("l", ctypes.c_int), ("r", ctypes.c_int), ("t", ctypes.c_int), ("b", ctypes.c_int)]


def hwnd_of(win):
    try:
        return HWND(win.native.Handle.ToInt64())
    except Exception:
        return None


def form_size(w, h):
    """pywebview fija el tamaño con borde y después lo quita, y la ventana queda más chica.
    Se suma ese borde para que el área útil mida exactamente w x h (px lógicos)."""
    try:
        user32.SetProcessDPIAware()   # lo mismo que hace pywebview al arrancar
        dpi = user32.GetDpiForSystem() or 96
        r = wintypes.RECT(0, 0, 100, 100)
        user32.AdjustWindowRectExForDpi(ctypes.byref(r), 0x00C00000 | 0x00080000 | 0x00020000, False, 0, dpi)
        s = dpi / 96
        return ((round(w * s) + r.right - r.left - 100 + 0.5) / s,
                (round(h * s) + r.bottom - r.top - 100 + 0.5) / s)
    except Exception:
        return w, h


def on_ui(win, fn):
    """Corre fn en el hilo de la ventana."""
    try:
        from System import Action
        win.native.Invoke(Action(fn))
    except Exception:
        fn()


def win_rect(h):
    r = wintypes.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    return r


def dpi_scale(h):
    return (user32.GetDpiForWindow(h) or 96) / 96


def work_area(monitor):
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    user32.GetMonitorInfoW(ctypes.c_void_p(monitor), ctypes.byref(mi))
    return mi.rcWork


def class_name(h):
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(h, buf, 64)
    return buf.value


def glass_tone(h, dark=True):
    """Tono del vidrio de Windows: oscuro o claro."""
    try:
        v = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(h, 20, ctypes.byref(v), 4)
    except Exception:
        pass


def apply_glass(h, dark=True):
    """Fondo de vidrio nativo de Windows 11. Devuelve False si no está disponible."""
    try:
        on = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(h, 20, ctypes.byref(on), 4)          # modo oscuro
        rnd = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(h, 33, ctypes.byref(rnd), 4)         # esquinas redondeadas
        dwmapi.DwmExtendFrameIntoClientArea(h, ctypes.byref(MARGINS(-1, -1, -1, -1)))
        kind = ctypes.c_int(3)                                            # acrílico
        if dwmapi.DwmSetWindowAttribute(h, 38, ctypes.byref(kind), 4) == 0:
            return True
        dwmapi.DwmExtendFrameIntoClientArea(h, ctypes.byref(MARGINS(0, 0, 0, 0)))
    except Exception:
        pass
    return False


# Formatos con los que los gestores de contraseñas piden que nadie lea lo que copian.
CF_PRIVATE = [user32.RegisterClipboardFormatW(n) for n in
              ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore")]
CF_HISTORY = user32.RegisterClipboardFormatW("CanIncludeInClipboardHistory")


def clip_text():
    """Texto del portapapeles (hasta 300 caracteres), salvo que quien lo copió pidió privacidad."""
    if any(f and user32.IsClipboardFormatAvailable(f) for f in CF_PRIVATE):
        return ""
    for _ in range(5):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.03)
    else:
        return ""
    try:
        if CF_HISTORY and user32.IsClipboardFormatAvailable(CF_HISTORY):
            hh = user32.GetClipboardData(CF_HISTORY)
            ph = kernel32.GlobalLock(hh) if hh else None
            if ph:
                try:
                    if ctypes.c_uint32.from_address(ph).value == 0:
                        return ""
                finally:
                    kernel32.GlobalUnlock(hh)
        h = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not h:
            return ""
        p = kernel32.GlobalLock(h)
        if not p:
            return ""
        try:
            return ctypes.wstring_at(p)[:300]
        finally:
            kernel32.GlobalUnlock(h)
    finally:
        user32.CloseClipboard()


def known_folder(a, b, c, d):
    """Carpeta de Windows (Descargas, Música) tal como la tiene configurada esa persona."""
    class GUID(ctypes.Structure):
        _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]
    try:
        g = GUID(a, b, c, (ctypes.c_ubyte * 8)(*d))
        p = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
            path = p.value
            ctypes.windll.ole32.CoTaskMemFree(p)
            return Path(path)
    except Exception:
        pass
    return None


def downloads_dir():
    return known_folder(0x374DE290, 0x123F, 0x4565, (0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B)) or Path.home() / "Downloads"


def music_dir():
    # en desarrollo, las pruebas pueden usar otra carpeta (nunca la Música real)
    if not FROZEN and os.environ.get("YT_TEST_MUSIC"):
        return Path(os.environ["YT_TEST_MUSIC"])
    return known_folder(0x4BD8D571, 0x6D19, 0x48D3, (0xBE, 0x97, 0x42, 0x22, 0x20, 0x08, 0x0E, 0x43)) or Path.home() / "Music"


def onedrive(path):
    """¿La carpeta está dentro de OneDrive? (ahí lo que se guarda se sube a la nube)"""
    for k in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        v = os.environ.get(k)
        if v and L.inside(path, v):
            return True
    return False


def default_base():
    """Carpeta YO-Tengo de fábrica: en Música; si Música se sube a OneDrive, en la carpeta del usuario."""
    m = music_dir()
    return (m if not onedrive(m) else Path.home()) / "YO-Tengo"


def base_ok(p):
    """Carpetas que no sirven como carpeta YO-Tengo: la raíz de un disco, Windows, AppData o la carpeta de la app."""
    try:
        p = Path(os.path.abspath(p))
    except Exception:
        return False
    if p.parent == p or len(p.parts) < 2:
        return False
    bad = [os.environ.get(k) for k in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "APPDATA", "LOCALAPPDATA")]
    if any(b and L.inside(p, b) for b in bad) or L.inside(p, BASE) or L.inside(BASE, p) and len(p.parts) < 3:
        return False
    return True


def nice(path):
    path = Path(path)
    for root, label in ((downloads_dir(), "Descargas"), (Path.home(), "~")):
        try:
            rel = path.relative_to(root)
            return label if str(rel) == "." else f"{label}\\{rel}"
        except ValueError:
            pass
    return str(path)


# ---------------------------------------------------------------- config
def load_cfg():
    try:
        return json.loads(CFG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_cfg(cfg):
    try:
        CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CFG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg), encoding="utf-8")
        os.replace(tmp, CFG_FILE)
    except Exception:
        pass


# ---------------------------------------------------------------- yt-dlp
def child_env():
    """PATH limpio: solo los binarios propios y Windows, para que no use otros programas de la PC."""
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("_PYI", "_MEI", "PYTHON", "TCL_", "TK_", "DENO_", "NODE_", "NPM_"))}
    root = env.get("SystemRoot") or env.get("SYSTEMROOT") or r"C:\Windows"
    env["PATH"] = os.pathsep.join([str(FFMPEG_DIR), str(BIN), os.path.join(root, "System32"), root])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def base_args():
    """Opciones que van siempre: sin archivos de configuración ni plugins de la PC,
    sin bajar componentes de internet y solo el deno propio como motor de JavaScript."""
    args = ["--ignore-config", "--no-plugin-dirs", "--no-remote-components", "--no-js-runtimes"]
    if DENO.exists():
        args += ["--js-runtimes", f"deno:{DENO}"]
    return args


def popen(args, exe=None, **kw):
    return subprocess.Popen([str(exe or YTDLP), *base_args(), *args], stdin=subprocess.DEVNULL, env=child_env(),
                            cwd=str(BIN), creationflags=CREATE_NO_WINDOW, **kw)


def iter_lines(stream):
    buf = b""
    while True:
        chunk = stream.read1(4096)
        if not chunk:
            break
        buf += chunk
        parts = re.split(rb"[\r\n]", buf)
        buf = parts.pop()
        for part in parts:
            if part.strip():
                yield part.decode("utf-8", "replace")
    if buf.strip():
        yield buf.decode("utf-8", "replace")


def explain(text, fallback):
    t = (text or "").lower()
    if "not a bot" in t or "confirm you" in t and "bot" in t:
        return "youtube pidió verificar que no sos un robot. probá más tarde."
    if "private video" in t:
        return "es un video privado."
    if "confirm your age" in t or "age-restricted" in t or "inappropriate for some users" in t:
        return "tiene restricción de edad: no se puede sin iniciar sesión."
    if "members-only" in t or "join this channel" in t:
        return "es solo para miembros del canal."
    if "is live" in t or "live event" in t or "premieres in" in t:
        return "no se puede bajar un directo o un estreno."
    if "unavailable" in t or "not available" in t or "does not exist" in t:
        return "el video no está disponible."
    if "getaddrinfo" in t or "timed out" in t or "connection" in t or "network" in t:
        return "no hay conexión con youtube."
    if "permission denied" in t or "access is denied" in t:
        return "no se puede escribir en la carpeta elegida."
    return fallback


def fetch_info(url):
    vid = yt_id(url)
    if not vid:
        return {"ok": False, "error": "eso no parece un link de youtube."}
    if not YTDLP.exists():
        return {"ok": False, "error": "falta yt-dlp: reinstalá YO-Tengo."}
    try:
        p = popen(["--no-playlist", "--no-warnings", "--skip-download", "--print",
                   "%(id)s\t%(duration)s\t%(channel,uploader)s\t%(title)s", "--", yt_url(vid)],
                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = p.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        p.kill()
        return {"ok": False, "error": "youtube tardó demasiado en responder."}
    except OSError:
        return {"ok": False, "error": "no pude abrir yt-dlp: reinstalá YO-Tengo."}
    out = out.decode("utf-8", "replace")
    for line in reversed(out.splitlines()):
        parts = line.split("\t")
        if len(parts) == 4 and parts[0] == vid:
            try:
                dur = round(float(parts[1]))
            except ValueError:
                return {"ok": False, "error": "no se puede bajar un directo o un estreno."}
            return {"ok": True, "id": vid, "url": yt_url(vid), "title": parts[3],
                    "channel": "" if parts[2] == "NA" else parts[2], "duration": dur}
    return {"ok": False, "error": explain(err.decode("utf-8", "replace"), "no pude leer ese video.")}


# ---------------------------------------------------------------- música libre (Internet Archive)
IA_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
IA_AUDIO = {"mp3", "flac", "ogg", "wav", "m4a", "aiff", "aif", "opus"}
IA_MAX = 600 << 20               # tope por archivo: 600 MB
IA_QUERY = ("({q}) AND mediatype:(audio) AND collection:(netlabels OR audio_music OR opensource_audio)"
            " AND -collection:(librivoxaudio OR oldtimeradio OR podcasts)"
            " AND licenseurl:(*creativecommons.org* OR *publicdomain*)")


def read_capped(r, limit):
    data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("respuesta demasiado grande")
    return data


def ia_json(url):
    with http(url, 30) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname not in ("archive.org", "www.archive.org"):
            raise ValueError("redirección inesperada")
        return json.loads(read_capped(r, 8 << 20).decode("utf-8", "replace"))


def free_license(url):
    """'CC BY-NC 4.0', 'CC0', 'dominio público'… o None si no es una licencia libre."""
    u = (url or "").lower()
    if "creativecommons.org" not in u:
        return None
    if "/publicdomain/zero" in u:
        return "CC0"
    if "publicdomain" in u:
        return "dominio público"
    m = re.search(r"/licenses/([a-z-]+)/([\d.]+)", u)
    return f"CC {m.group(1).upper()} {m.group(2)}" if m else "Creative Commons"


def first(v):
    return (v[0] if v else "") if isinstance(v, list) else (v or "")


# Géneros de la portada: lo que se ve (en castellano) y las etiquetas que se buscan en Internet Archive.
GENRES = {"jazz": ["jazz"], "electrónica": ["electronic", "electronica", "techno", "house"], "rock": ["rock"],
          "hip hop": ["hip hop", "hiphop", "rap"], "ambient": ["ambient"], "lo-fi": ["lofi", "lo-fi", "chillhop"],
          "clásica": ["classical"], "folk": ["folk"], "cine": ["soundtrack", "cinematic", "score"]}


def ia_cover(files):
    """Nombre de la tapa del disco: la imagen original que diga cover/front/folder; si no, la primera original
    que no sea contratapa; si no, la miniatura que arma Internet Archive."""
    imgs = [f["name"] for f in files if f.get("source") == "original" and f.get("format") in ("JPEG", "PNG")
            and f["name"].lower().endswith((".jpg", ".jpeg", ".png")) and int(seconds(f.get("size"))) <= COVER_MAX]
    for pat in (r"cover|front|folder|portada|tapa", r""):
        for n in imgs:
            low = n.lower()
            if re.search(pat, low) and not re.search(r"back|contra|tracklist|inlay|cd\d*\.|disc", low):
                return n
    return next((f["name"] for f in files if f["name"] == "__ia_thumb.jpg"), None)


COVER_MAX = 3 << 20              # tapa: hasta 3 MB


def ia_search(text, genre=None):
    q = re.sub(r"[^\w\s'-]", " ", text or "")
    q = " ".join(q.split())[:80]
    tags = GENRES.get(str(genre or ""))
    if tags:
        q = " AND ".join(x for x in (f"({q})" if q else "", "subject:(" + " OR ".join(f'"{t}"' for t in tags) + ")") if x)
    if not q:
        return {"ok": False, "error": "escribí qué música buscás."}
    return ia_query(q)


def ia_query(q, sort="downloads desc", rows=40):
    params = [("q", IA_QUERY.format(q=q)), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "creator"),
              ("fl[]", "licenseurl"), ("fl[]", "collection"), ("rows", str(rows)), ("output", "json"),
              ("sort[]", sort)]
    try:
        d = ia_json("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params))
    except Exception:
        return {"ok": False, "error": "no hay conexión con internet archive."}
    out = []
    for doc in (d.get("response") or {}).get("docs") or []:
        iid, lic = str(doc.get("identifier") or ""), free_license(first(doc.get("licenseurl")))
        if IA_ID.fullmatch(iid) and lic:
            out.append({"id": iid, "title": str(first(doc.get("title")) or iid)[:200],
                        "creator": str(first(doc.get("creator")))[:120], "lic": lic,
                        "community": community(doc.get("collection"))})
    return {"ok": True, "items": out}


def community(col):
    """La colección opensource_audio la sube cualquiera: la licencia la declara quien sube, no el artista."""
    cols = col if isinstance(col, list) else [col]
    return any(str(c).lower() == "opensource_audio" for c in cols)


IA_SERVER = re.compile(r"[a-z0-9-]+(\.[a-z0-9-]+)*\.archive\.org")
IA_DIR = re.compile(r"/[A-Za-z0-9._/-]{1,300}")


def ia_fast(meta):
    """Servidor donde está guardada la publicación: se escucha directo de ahí, sin pasar por la redirección."""
    server, d = str(meta.get("d1") or meta.get("server") or ""), str(meta.get("dir") or "")
    if IA_SERVER.fullmatch(server) and IA_DIR.fullmatch(d) and ".." not in d:
        return f"https://{server}{d}/"
    return None


def seconds(v):
    try:
        if isinstance(v, str) and ":" in v:
            return sum(float(x) * 60 ** i for i, x in enumerate(reversed(v.split(":"))))
        return float(v or 0)
    except ValueError:
        return 0.0


def ia_tracks(iid):
    """Temas de una publicación: solo archivos de audio originales y su versión mp3 si existe."""
    meta = ia_json(f"https://archive.org/metadata/{iid}")
    md = meta.get("metadata") or {}
    lic = free_license(first(md.get("licenseurl")))
    if not lic:
        return None
    files = [f for f in meta.get("files") or [] if isinstance(f, dict) and isinstance(f.get("name"), str)]
    mp3_of = {}
    for f in files:
        if f["name"].lower().endswith(".mp3") and f.get("original") and ".." not in f["name"].split("/"):
            mp3_of.setdefault(f["original"], f)
    creator = str(first(md.get("creator")))[:120]
    # Un mismo tema puede estar subido en varios formatos (p. ej. flac y mp3): se agrupan por nombre.
    rank = {"flac": 0, "wav": 0, "aiff": 0, "aif": 0, "m4a": 1, "ogg": 1, "opus": 1, "mp3": 2}
    groups = {}
    for f in files:
        ext = f["name"].rsplit(".", 1)[-1].lower() if "." in f["name"] else ""
        if f.get("source") != "original" or ext not in IA_AUDIO or ".." in f["name"].split("/") or f["name"].startswith("/"):
            continue
        groups.setdefault(f["name"].rsplit(".", 1)[0], []).append((rank[ext], ext, f))
    tracks = []
    for stem in sorted(groups):
        opts = sorted(groups[stem], key=lambda x: x[0])
        _, ext, best = opts[0]
        mp3 = next((f for _, e, f in opts if e == "mp3"), None) or mp3_of.get(best["name"])
        named = next((f for _, _, f in opts if f.get("title")), best)
        title = str(named.get("title") or stem.rsplit("/", 1)[-1])[:200]
        tracks.append({"name": best["name"], "ext": ext, "mp3": mp3["name"] if mp3 else None,
                       "mp3_size": int(seconds(mp3.get("size"))) if mp3 else 0,
                       "size": int(seconds(best.get("size"))), "title": title,
                       "creator": str(named.get("creator") or creator)[:120],
                       "dur": round(seconds(best.get("length") or (mp3 or {}).get("length")))})
        if len(tracks) >= 300:
            break
    return {"lic": lic, "title": str(first(md.get("title")) or iid)[:200], "creator": creator, "tracks": tracks,
            "community": community(md.get("collection")), "fast": ia_fast(meta), "cover": ia_cover(files),
            "genre": genre_of(md.get("subject"))}


def ia_file_url(iid, name):
    return f"https://archive.org/download/{iid}/{urllib.parse.quote(name)}"


# ---------------------------------------------------------------- sonidos (Internet Archive y Freesound)
IA_SND_QUERY = ("{q} AND mediatype:(audio) AND subject:(\"sound effects\" OR \"sound effect\" OR sfx OR foley"
                " OR \"field recording\" OR \"field recordings\" OR ambience OR soundscape)"
                " AND -collection:(netlabels OR audio_music OR librivoxaudio OR podcasts OR oldtimeradio)"
                " AND licenseurl:(*creativecommons.org* OR *publicdomain*)")
# Tipos de sonido: palabras con las que se busca en las dos fuentes.
SND_TYPES = {"impactos": ["impact", "hit", "punch"], "ambientes": ["ambience", "ambient", "atmosphere"],
             "whoosh": ["whoosh", "swoosh", "swish"], "foley": ["foley"], "interfaz": ["ui", "interface", "click", "button"],
             "naturaleza": ["nature", "birds", "wind", "water"], "voces": ["voice", "vocal", "speech"],
             "notas sueltas": ["one-shot", "oneshot", "note"], "loops": ["loop"]}
# Nombres de estudios y marcas: si aparecen, el paquete probablemente se subió sin derecho (aviso, no garantía).
BRANDS = re.compile(r"warner|disney|pixar|hanna[ -]?barbera|looney|mgm|paramount|universal studios|20th century|"
                    r"lucasfilm|star wars|marvel|nintendo|sega|sony|playstation|xbox|microsoft|apple|bbc|"
                    r"hollywood edge|sound ideas|cinesound|valentino|cartoon network|nickelodeon|dreamworks|"
                    r"blizzard|valve|capcom|konami|pokemon|pok\u00e9mon|mario|zelda|tamagotchi|tiktok|youtube", re.I)
FS_API = "https://freesound.org/apiv2/"
FS_HOSTS = ("freesound.org", "cdn.freesound.org")
FS_LIC = {"creative commons 0": "CC0", "attribution": "CC BY", "attribution noncommercial": "CC BY-NC",
          "sampling+": "Sampling+"}


def lic_ok_commercial(lic):
    """Se puede usar en un video que se monetiza y editarlo: CC0, dominio público, BY y BY-SA (sin NC ni ND)."""
    u = (lic or "").upper()
    return bool(lic) and "NC" not in u and "ND" not in u and "SAMPLING" not in u


def snd_words(text, kind):
    q = " ".join(re.sub(r"[^\w\s'-]", " ", text or "").split())[:80]
    return q, SND_TYPES.get(kind) or []


def ia_snd_search(text, kind, commercial):
    q, words = snd_words(text, kind)
    if not q and not words:
        return {"ok": False, "error": "escribí qué sonido buscás o elegí un tipo."}
    parts = ([f"({q})"] if q else []) + ([f"({' OR '.join(words)})"] if words else [])
    return ia_snd_query(" AND ".join(parts), commercial)


def ia_snd_query(q, commercial, sort="downloads desc", rows=40):
    params = [("q", IA_SND_QUERY.format(q=q)), ("fl[]", "identifier"), ("fl[]", "title"),
              ("fl[]", "creator"), ("fl[]", "licenseurl"), ("fl[]", "collection"), ("rows", str(rows)),
              ("output", "json"), ("sort[]", sort)]
    try:
        d = ia_json("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params))
    except Exception:
        return {"ok": False, "error": "no hay conexión con internet archive."}
    out = []
    for doc in (d.get("response") or {}).get("docs") or []:
        iid, lic = str(doc.get("identifier") or ""), free_license(first(doc.get("licenseurl")))
        if not (IA_ID.fullmatch(iid) and lic) or (commercial and not lic_ok_commercial(lic)):
            continue
        title, creator = str(first(doc.get("title")) or iid)[:200], str(first(doc.get("creator")))[:120]
        out.append({"kind": "pack", "id": iid, "title": title, "creator": creator, "lic": lic,
                    "community": community(doc.get("collection")), "brand": bool(BRANDS.search(f"{title} {creator}"))})
    return {"ok": True, "items": out}


def fs_license(v):
    """La licencia de Freesound viene como dirección o como nombre: se lleva a 'CC0', 'CC BY 4.0', 'CC BY-NC 3.0'."""
    v = str(v or "")
    return free_license(v) if "creativecommons.org" in v.lower() else FS_LIC.get(v.strip().lower())


def fs_url_ok(u):
    try:
        p = urllib.parse.urlsplit(str(u or ""))
    except ValueError:
        return False
    return p.scheme == "https" and (p.hostname or "") in FS_HOSTS


def fs_get(path, key, params):
    """Pedido a la API de Freesound con la clave de quien usa la app (en el encabezado, no en la dirección)."""
    url = FS_API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Authorization": f"Token {key}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        if (urllib.parse.urlsplit(r.geturl()).hostname or "") not in FS_HOSTS + (urllib.parse.urlsplit(FS_API).hostname,):
            raise ValueError("redirección inesperada")
        return json.loads(read_capped(r, 8 << 20).decode("utf-8", "replace"))


def fs_sound(x):
    """De la respuesta de Freesound a lo que muestra la app; se descarta lo que no tenga licencia o vista previa válida."""
    try:
        sid = int(x.get("id"))
    except (TypeError, ValueError):
        return None
    lic, prev = fs_license(x.get("license")), (x.get("previews") or {}).get("preview-hq-mp3")
    if not lic or not fs_url_ok(prev):
        return None
    page = x.get("url") if fs_url_ok(x.get("url")) else f"https://freesound.org/s/{sid}/"
    tags = [str(t)[:40] for t in (x.get("tags") or [])[:30] if isinstance(t, str)]
    return {"kind": "fs", "id": sid, "title": str(x.get("name") or sid)[:200], "creator": str(x.get("username") or "")[:80],
            "lic": lic, "dur": round(float(x.get("duration") or 0), 1), "preview": prev, "url": page, "tags": tags}


# Clave de Freesound: se guarda cifrada con el usuario de Windows (DPAPI); solo esta cuenta, en esta compu, la puede leer.
class _BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data, protect):
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(data, len(data))
    inp, out = _BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), _BLOB()
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    ent = b"YO-Tengo freesound"
    ebuf = ctypes.create_string_buffer(ent, len(ent))
    eb = _BLOB(len(ent), ctypes.cast(ebuf, ctypes.POINTER(ctypes.c_char)))
    if not fn(ctypes.byref(inp), None, ctypes.byref(eb), None, None, 0x1, ctypes.byref(out)):   # 0x1: sin ventanas
        raise OSError("dpapi")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(out.pbData)


def key_seal(key):
    return base64.b64encode(_dpapi(key.encode("utf-8"), True)).decode("ascii")


def key_open(sealed):
    try:
        return _dpapi(base64.b64decode(sealed), False).decode("utf-8")
    except Exception:
        return None


FS_KEY = re.compile(r"[A-Za-z0-9]{20,64}")
# Lo que se pega en el formulario de Freesound para pedir la clave (campo por campo).
FS_FORM = {
    "name": "YO-Tengo (personal use)",
    "desc": ("Personal, non-commercial use. I use a free Windows desktop app (YO-Tengo) to search Freesound, listen to "
             "previews and download the HQ mp3 previews to use as sound effects in my own videos. It only uses token "
             "authentication (no OAuth2). The key is stored encrypted on my computer and is not shared. The app shows "
             "each sound's license and copies the attribution for credits."),
    # 2.1: para pegarle a tu asistente de IA (ChatGPT, Claude…) y que te guíe sin pedirte la clave
    "prompt": ("Ayudame a conseguir una clave gratuita de Freesound para la app YO-Tengo.\n"
               "Guiame de a un paso y esperá que te confirme antes de seguir:\n"
               "1. Crear una cuenta gratis en freesound.org, si no tengo.\n"
               "2. Abrir https://freesound.org/apiv2/apply y completar el formulario.\n"
               "   En YO-Tengo hay botones para copiar el nombre y la descripción.\n"
               "   La URL y la Callback URL quedan vacías. Aceptar los términos y enviar.\n"
               "3. Copiar el \"Client secret / Api key\" (el largo, no el Client id)\n"
               "   y pegarlo en YO-Tengo, en opciones → freesound.\n"
               "No me pidas que te pase la clave: es privada y va solo en la app."),
}


def recycle(path):
    """Manda un archivo a la Papelera de reciclaje (se puede recuperar)."""
    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_wchar_p),
                    ("pTo", ctypes.c_wchar_p), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_wchar_p)]
    # FO_DELETE, FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    op = SHFILEOPSTRUCTW(None, 3, os.path.abspath(path) + "\0", None, 0x40 | 0x10 | 0x04 | 0x400, False, None, None)
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0 and not op.fAnyOperationsAborted \
        and not os.path.exists(path)


WIN_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def safe_name(s, limit=150):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f‪-‮⁦-⁩]', " ", s or "")
    s = " ".join(s.split()).strip(" .")[:limit].strip(" .") or "audio"
    return "_" + s if s.split(".")[0].lower() in WIN_RESERVED else s


def unique_path(folder, stem, ext):
    p = folder / f"{stem}.{ext}"
    k = 2
    while p.exists():
        p = folder / f"{stem} ({k}).{ext}"
        k += 1
    return p


def ia_stem(t):
    return safe_name(f"{t['creator']} - {t['title']}" if t["creator"] else t["title"])


LOSSLESS = {"flac", "wav", "aiff", "aif"}
DRAG_EXT = {"mp3", "wav", "flac", "ogg", "opus", "m4a", "aac", "aif", "aiff", "webm", "mp4"}
FORMATS = ("mp3", "wav", "original")


def ia_target(t, fmt, norm=False):
    """Qué archivo se baja de un tema y cómo queda: (nombre, tamaño, extensión final, convertir).
    wav solo si el original no tiene pérdida; si no, mp3. "original" se baja tal cual, sin normalizar."""
    if fmt == "original":
        return t["name"], t["size"], t["ext"], False
    if fmt == "wav" and t["ext"] in LOSSLESS:
        return t["name"], t["size"], "wav", norm or t["ext"] != "wav"
    if norm and t["ext"] in LOSSLESS:
        return t["name"], t["size"], "mp3", True      # se normaliza desde el original sin pérdida
    if t["ext"] == "mp3":
        return t["name"], t["size"], "mp3", norm
    if t["mp3"]:
        return t["mp3"], t["mp3_size"], "mp3", norm
    return t["name"], t["size"], "mp3", True


def ia_have(folder, t, fmt, norm=False):
    """¿Ya está ese tema en la carpeta?"""
    return (Path(folder) / f"{ia_stem(t)}.{ia_target(t, fmt, norm)[2]}").exists()


# ---------------------------------------------------------------- ffmpeg: convertir y normalizar
LOUD = "loudnorm=I=-14:TP=-1.5:LRA=11"
LOUD_KEYS = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")


def ff_run(exe, args, owner, timeout=900):
    """Corre ffmpeg o ffprobe con rutas absolutas, solo archivos locales y sin leer del teclado."""
    p = subprocess.Popen([str(exe), "-hide_banner", *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, env=child_env(), cwd=str(FFMPEG_DIR), creationflags=CREATE_NO_WINDOW)
    if owner is not None:
        owner.proc = p
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        raise
    finally:
        if owner is not None:
            owner.proc = None
    return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def audio_props(src, owner=None):
    """(frecuencia, bits) del primer audio del archivo."""
    rc, out, _ = ff_run(FFPROBE, ["-v", "error", "-protocol_whitelist", "file", "-select_streams", "a:0",
                                  "-show_entries", "stream=sample_rate,bits_per_raw_sample,bits_per_sample",
                                  "-of", "json", str(src)], owner, 60)
    try:
        st = (json.loads(out).get("streams") or [{}])[0]
    except Exception:
        st = {}
    rate = int(seconds(st.get("sample_rate"))) or 44100
    bits = int(seconds(st.get("bits_per_raw_sample"))) or int(seconds(st.get("bits_per_sample"))) or 16
    return min(max(rate, 8000), 192000), bits


def convert(src, dest, ext, norm, owner, stop=lambda: False):
    """Pasa src a mp3 320 o wav. Con norm, deja el volumen en -14 LUFS (dos pasadas, modo lineal).
    Mantiene la frecuencia del original (loudnorm sube a 192 kHz si no se le dice)."""
    rate, bits = audio_props(src, owner)
    if ext == "mp3":
        rate = rate if rate in (32000, 44100, 48000) else 44100
        codec = ["-c:a", "libmp3lame", "-b:a", "320k", "-f", "mp3"]
    else:
        codec = ["-c:a", "pcm_s24le" if bits > 16 else "pcm_s16le", "-f", "wav"]
    inp = ["-nostdin", "-protocol_whitelist", "file", "-i", str(src)]
    af = []
    if norm:
        rc, _, err = ff_run(FFMPEG, [*inp, "-map", "0:a:0", "-af", LOUD + ":print_format=json", "-f", "null", "-"], owner)
        if stop():
            return False
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err)
        meas = json.loads(m.group(0)) if (rc == 0 and m) else None
        if meas and all(re.fullmatch(r"-?\d+(\.\d+)?", str(meas.get(k, ""))) for k in LOUD_KEYS):
            af = ["-af", f"{LOUD}:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
                         f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
                         f":offset={meas['target_offset']}:linear=true"]
        else:
            af = ["-af", LOUD]
    rc, _, err = ff_run(FFMPEG, ["-y", *inp, "-map", "0:a:0", "-map_metadata", "0", "-vn", *af, "-ar", str(rate),
                                 *codec, str(dest)], owner)
    if rc != 0 and not stop():
        log("ffmpeg:", err[-600:])
        raise RuntimeError("conversión")
    return rc == 0


def probe(path, owner=None):
    """Datos de un archivo de audio (etiquetas y duración), con el ffprobe propio. Nunca falla: {} si no puede."""
    try:
        rc, out, _ = ff_run(FFPROBE, ["-v", "error", "-protocol_whitelist", "file", "-show_entries",
                                      "format=duration:format_tags:stream_tags", "-of", "json", str(path)], owner, 30)
        d = json.loads(out or "{}")
    except Exception:
        return {}
    tags = {}
    for st in (d.get("streams") or []):
        tags.update({str(k).lower(): v for k, v in (st.get("tags") or {}).items()})
    tags.update({str(k).lower(): v for k, v in ((d.get("format") or {}).get("tags") or {}).items()})
    pick = lambda *ks: L.clean(next((tags[k] for k in ks if tags.get(k)), ""), 200)
    return {"title": pick("title"), "artist": pick("artist", "album_artist"), "album": pick("album"),
            "genre": pick("genre"), "dur": seconds((d.get("format") or {}).get("duration"))}


def tag_file(dest, tags=None, cover=None, owner=None):
    """Escribe los datos (artista, disco, género…) y, en los mp3 de música, la tapa del disco adentro del archivo.
    Se copia el audio tal cual a un archivo aparte y se reemplaza solo si salió bien. wav y aiff no se tocan.
    cover: (publicación, archivo de la tapa) de Internet Archive."""
    dest = Path(dest)
    ext = dest.suffix.lstrip(".").lower()
    fmt = L.TAG_FMT.get(ext)
    if not fmt:
        return False
    img, tmp = dest.with_name(dest.name + ".cover"), dest.with_name(dest.name + ".tag")
    try:
        args = ["-y", "-nostdin", "-protocol_whitelist", "file", "-i", str(dest)]
        kind = None
        if cover and ext == "mp3":
            try:
                with http(ia_file_url(*cover), 30) as r:
                    host = urllib.parse.urlsplit(r.geturl()).hostname or ""
                    data = read_capped(r, COVER_MAX) if host == "archive.org" or host.endswith(".archive.org") else b""
                kind = "jpeg_pipe" if data[:3] == b"\xff\xd8\xff" else "png_pipe" if data[:8] == b"\x89PNG\r\n\x1a\n" else None
                if kind:
                    img.write_bytes(data)
                    args += ["-f", kind, "-i", str(img)]
            except Exception as e:
                log("tapa:", e)
                kind = None
        args += ["-map", "0:a", "-map", "1:0"] if kind else ["-map", "0"]
        args += ["-c", "copy", "-map_metadata", "0"]
        for k, v in (tags or {}).items():
            if v is not None and k in ("title", "artist", "album", "genre"):
                args += ["-metadata", f"{k}={L.clean(v, 200)}"]
        if ext == "mp3":
            args += ["-id3v2_version", "3"]
        if kind:
            args += ["-metadata:s:v", "title=Album cover", "-metadata:s:v", "comment=Cover (front)",
                     "-disposition:v:0", "attached_pic"]
        rc, _, err = ff_run(FFMPEG, [*args, "-f", fmt, str(tmp)], owner, 120)
        if rc == 0 and tmp.is_file() and tmp.stat().st_size > dest.stat().st_size // 2:
            os.replace(tmp, dest)
            return True
        log("etiquetas:", err[-300:])
        return False
    except Exception as e:
        log("etiquetas:", e)
        return False
    finally:
        img.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)


def genre_of(subjects):
    """Género de la portada (en castellano) según las etiquetas de Internet Archive; "" si no coincide ninguno."""
    subs = subjects if isinstance(subjects, list) else re.split(r"[;,]", str(subjects or ""))
    low = {str(x).strip().lower() for x in subs}
    for g, tags in GENRES.items():
        if any(t in low for t in tags):
            return g
    return ""


def tag(s):
    h, m, x = s // 3600, s % 3600 // 60, s % 60
    return f"{h}h{m:02d}m{x:02d}" if h else f"{m}m{x:02d}"


PCT_RE = re.compile(r"\[download\]\s+(\d+(?:\.\d+)?)%")
TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")


class Downloader:
    def __init__(self):
        self.proc = None
        self.busy = False
        self.stop = False
        self.link_files = []     # lo que dejó la última descarga de link (para arrastrarlo)
        self.lib = None          # biblioteca: dónde va cada archivo y qué ya tenés
        self._lock = threading.Lock()

    def start(self, job, emit):
        with self._lock:
            if self.busy:
                return False
            self.busy = True
        threading.Thread(target=self._run, args=(job, emit), daemon=True).start()
        return True

    def kill(self):
        self.stop = True
        p = self.proc
        if p and p.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], creationflags=CREATE_NO_WINDOW,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _run(self, job, emit):
        try:
            self._work(job, emit)
        except Exception:
            emit("error", {"msg": "falló la descarga."})
        finally:
            self.proc = None
            self.busy = False

    def _work(self, job, emit):
        folder = Path(job["folder"])
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            emit("error", {"msg": "no se puede usar la carpeta elegida."})
            return
        if job["source"] == "ia":
            self._work_ia(job["items"], emit)
            return
        frags = job.get("frags") or [None]
        n = len(frags)
        self.link_files = []
        before = {f.name for f in folder.iterdir()} if folder.is_dir() else set()
        norm = bool(job.get("norm")) and job["fmt"] == "mp3"
        # Normalizando, se baja el audio original a una carpeta temporal y se convierte una sola vez.
        audio = ["-x"] if norm or job["fmt"] != "mp3" else ["-x", "--audio-format", "mp3", "--audio-quality", "320K"]
        tmp = Path(tempfile.mkdtemp(prefix="yotengo-")) if norm else None
        try:
            self._work_yt(job, emit, frags, n, audio, folder, tmp, before)
        finally:
            if tmp:
                shutil.rmtree(tmp, ignore_errors=True)

    def _work_yt(self, job, emit, frags, n, audio, folder, tmp, before):
        for k, fr in enumerate(frags):
            if fr:
                a, b = int(fr["a"]), int(fr["b"])
                length, tmpl = max(1, b - a), f"%(title)s [{tag(a)}-{tag(b)}].%(ext)s"
            else:
                length, tmpl = max(1, int(job.get("duration") or 1)), "%(title)s.%(ext)s"
            args = ["--no-playlist", "--newline", "--color", "never", "--no-mtime",
                    "--trim-filenames", "150", "--windows-filenames", "--ffmpeg-location", str(FFMPEG_DIR),
                    *audio, "-P", str(tmp or folder), "-o", tmpl]
            if fr:
                args += ["--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts"]  # corte exacto
            args += ["--", yt_url(job["id"])]
            emit("progress", {"k": k, "n": n, "p": 0, "phase": "dl"})
            self.proc = popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            tail, last, p, phase = [], 0.0, 0.0, "dl"
            for line in iter_lines(self.proc.stdout):
                tail = (tail + [line])[-25:]
                m = PCT_RE.search(line)
                if m:
                    p = max(p, float(m.group(1)) * 0.9)
                elif fr and (m := TIME_RE.search(line)):
                    secs = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                    p = max(p, min(90.0, secs / length * 90))
                elif "[ExtractAudio]" in line:
                    p, phase = 95.0, "conv"
                now = time.monotonic()
                if now - last > 0.1:
                    emit("progress", {"k": k, "n": n, "p": round(p, 1), "phase": phase})
                    last = now
            rc = self.proc.wait()
            if self.stop:
                return
            if rc != 0:
                emit("error", {"k": k, "msg": explain("\n".join(tail), "falló la descarga.")})
                return
            if tmp:
                emit("progress", {"k": k, "n": n, "p": 96, "phase": "conv"})
                for f in sorted(tmp.iterdir()):
                    if f.is_file() and not f.name.endswith((".part", ".ytdl")):
                        try:
                            convert(f, unique_path(folder, safe_name(f.stem), "mp3"), "mp3", True, self, lambda: self.stop)
                        except Exception:
                            if not self.stop:
                                emit("error", {"k": k, "msg": "no se pudo normalizar el audio."})
                            return
                        f.unlink(missing_ok=True)
                if self.stop:
                    return
            emit("item", {"k": k, "n": n})
        self.link_files = sorted((f for f in folder.iterdir() if f.is_file() and f.name not in before
                                  and f.suffix.lower().lstrip(".") in DRAG_EXT), key=lambda f: f.stat().st_mtime)[-50:]
        if self.lib:                          # lo bajado por link entra a la biblioteca (carpeta Link)
            for f in self.link_files:
                if f.suffix.lower().lstrip(".") in L.LIB_EXT:
                    self.lib.add(f, "music", {"title": f.stem, "link": True, "dur": probe(f, self).get("dur") or 0})
            self.lib.save()
        emit("done", {"n": n, "drag": bool(self.link_files)})

    def _work_ia(self, items, emit):
        """Baja temas de Internet Archive de a uno, tal cual (ya son mp3 u originales, no hace falta convertir)."""
        n, ok, failed = len(items), 0, 0
        for k, it in enumerate(items):
            if self.stop:
                return
            emit("progress", {"k": k, "n": n, "p": 0, "phase": "dl"})
            try:
                self._ia_file(it, lambda p, k=k: emit("progress", {"k": k, "n": n, "p": p, "phase": "dl"}))
            except PermissionError:
                emit("error", {"msg": "no se puede escribir en la carpeta elegida."})
                return
            except Exception as e:
                if self.stop:
                    return
                if n == 1:
                    emit("error", {"msg": "el archivo es demasiado grande." if str(e) == "grande" else
                                   "no se pudo convertir el audio." if str(e) == "conversión" else
                                   "no se pudo bajar de freesound." if it.get("url") else
                                   "no se pudo bajar de internet archive."})
                    return
                failed += 1
                continue
            if self.stop:
                return
            ok += 1
            emit("item", {"k": k, "n": n})
        if self.lib:
            self.lib.save()
        emit("done", {"n": ok, "failed": failed})

    def _ia_file(self, it, progress):
        folder = Path(it["folder"])
        folder.mkdir(parents=True, exist_ok=True)
        t, name, conv = it["track"], it["file"], it.get("convert")
        url = it.get("url") or ia_file_url(it["id"], name)
        fs = bool(it.get("url"))
        ext = it.get("out") or name.rsplit(".", 1)[-1].lower()
        place = it.get("place") if self.lib and self.lib.base else None
        # con biblioteca: a su lugar (Música\artista\disco o Sonidos\tipo); si no, a la carpeta del trabajo
        dest = self.lib.plan(place["kind"], ext, place["title"], place.get("artist"), place.get("album"), place.get("type"))             if place else unique_path(folder, ia_stem(t), ext)
        done = False
        part = dest.with_name(dest.name + ".part")
        src = dest.with_name(dest.name + ".src")
        scale = 0.85 if conv else 1.0
        try:
            with http(url, 60) as r:
                host = urllib.parse.urlsplit(r.geturl()).hostname or ""
                if not (fs_url_ok(r.geturl()) if fs else host == "archive.org" or host.endswith(".archive.org")):
                    raise ValueError("redirección inesperada")
                total = int(r.headers.get("Content-Length") or it.get("size") or 0)
                if total > IA_MAX:
                    raise ValueError("grande")
                got, last = 0, 0.0
                with open(part, "wb") as out:
                    while chunk := r.read(1 << 16):
                        if self.stop:
                            return
                        got += len(chunk)
                        if got > IA_MAX:
                            raise ValueError("grande")
                        out.write(chunk)
                        now = time.monotonic()
                        if total and now - last > 0.1:
                            progress(round(min(99.0, got * 100 / total * scale), 1))
                            last = now
            if not conv:
                os.replace(part, dest)
            else:
                os.replace(part, src)
                progress(90.0)
                if not convert(src, part, it["out"], it.get("norm"), self, lambda: self.stop):
                    return
                os.replace(part, dest)
            done = True
            if place and not self.stop:
                snd = place["kind"] == "snd"
                tags = {"title": place["title"], "genre": place.get("type") if snd else place.get("genre")}
                if not snd:
                    tags.update(artist=place.get("artist"), album=place.get("album"))
                tag_file(dest, tags, (it["id"], it["cover"]) if it.get("cover") else None, self)
                self.lib.add(dest, place["kind"], {**place, "dur": t.get("dur") or 0})
            elif it.get("cover") and dest.suffix.lower() == ".mp3" and not self.stop:
                tag_file(dest, None, (it["id"], it["cover"]), self)
        finally:
            part.unlink(missing_ok=True)
            src.unlink(missing_ok=True)
            if not done and place:                # no se bajó: no quedan carpetas vacías
                self.lib._tidy(dest.parent)


UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"


def http(url, timeout=30):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout)


def ytdlp_version(exe=None):
    try:
        p = popen(["--version"], exe=exe, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return p.communicate(timeout=60)[0].decode("utf-8", "replace").strip()
    except Exception:
        return ""


def version_key(v):
    m = re.fullmatch(r"(\d{4})\.(\d{2})\.(\d{2})(?:\.(\d+))?", v or "")
    return tuple(int(x or 0) for x in m.groups()) if m else None


def update_ytdlp():
    """Actualiza yt-dlp a su última versión oficial, solo si es más nueva y está firmada por yt-dlp.

    1. La lista de hashes (SHA2-256SUMS) tiene que tener una firma válida de la clave de yt-dlp,
       que va fija dentro de la app (pgpverify.TRUSTED).
    2. El zip tiene que coincidir con el hash firmado, y medir menos de 150 MB.
    3. El yt-dlp nuevo tiene que arrancar y responder su versión antes de reemplazar al actual.
    4. La versión anterior queda en yt-dlp.old hasta el próximo arranque, por si algo falla."""
    releases = "https://github.com/yt-dlp/yt-dlp/releases"
    fail = {"ok": False, "msg": "no se pudo actualizar. probá más tarde."}
    cur, new, old, part = BIN / "yt-dlp", BIN / "yt-dlp.new", BIN / "yt-dlp.old", BIN / "yt-dlp.zip.part"
    deadline = time.monotonic() + 300
    try:
        with http(f"{releases}/latest") as r:
            final = urllib.parse.urlsplit(r.geturl())
            tag = final.path.rstrip("/").rsplit("/", 1)[-1]
        if final.hostname != "github.com" or not version_key(tag):
            return fail
        now_v = version_key(ytdlp_version())
        if now_v and version_key(tag) <= now_v:
            return {"ok": True, "msg": "ya tenés la última versión de yt-dlp."}
        with http(f"{releases}/download/{tag}/SHA2-256SUMS") as r:
            sums = read_capped(r, 64 << 10)
        with http(f"{releases}/download/{tag}/SHA2-256SUMS.sig") as r:
            sig = read_capped(r, 64 << 10)
        if not pgpverify.verify(sums, sig):
            return {"ok": False, "msg": "la firma de yt-dlp no es válida: no se actualizó."}
        want = next(ln.split()[0].lower() for ln in sums.decode("utf-8", "replace").splitlines()
                    if ln.strip().endswith(" yt-dlp_win.zip"))
        h, size = hashlib.sha256(), 0
        with http(f"{releases}/download/{tag}/yt-dlp_win.zip", 60) as r, open(part, "wb") as f:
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
            z.extractall(new)
        if ytdlp_version(new / "yt-dlp.exe") != tag:      # tiene que arrancar (y Windows no bloquearlo)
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


def check_ytdlp():
    """Al arrancar: si una actualización quedó a medias, vuelve a la versión anterior;
    si la actual funciona, borra la copia de respaldo."""
    cur, old = BIN / "yt-dlp", BIN / "yt-dlp.old"
    if "link" not in mods_read():             # sin link no hay nada que cuidar: se termina de limpiar lo que haya quedado
        if FROZEN:
            link_clean()
        return
    try:
        if not cur.exists() and old.exists():
            old.rename(cur)
        elif old.exists() and ytdlp_version():
            shutil.rmtree(old, ignore_errors=True)
    except OSError:
        pass


# ---------------------------------------------------------------- actualizaciones de la app
# La app le pregunta a GitHub cuál es la última versión publicada en Releases (no manda ningún dato).
# Solo instala un instalador cuya huella esté firmada con la clave de Ni_cO (firma_publica.py):
# aunque alguien entrara a la cuenta de GitHub, no podría hacer pasar una actualización falsa.
# YT_APP_RELEASES (solo en desarrollo) sirve para probar con un servidor local; la firma se exige igual.
APP_PAGE = "https://github.com/skybar10/YO-Tengo/releases"
APP_RELEASES = (not FROZEN and os.environ.get("YT_APP_RELEASES")) or APP_PAGE
UPD_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / ("YoTengo" if FROZEN else "YoTengo-dev") / "actualizacion"
UPD_MAX = 200 << 20
SETUP_NAME = "YoTengo-Setup.exe"


class UpdCancel(Exception):
    pass


def app_version_key(v):
    m = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", v or "")
    return tuple(int(x) for x in m.groups()) if m else None


def app_newer(v):
    k = app_version_key(v)
    return bool(k) and k > app_version_key(VERSION)


def app_latest():
    """Número de la última versión publicada ("2.0.3"), o None si todavía no hay ninguna."""
    with http(f"{APP_RELEASES}/latest", 15) as r:
        final = urllib.parse.urlsplit(r.geturl())
    if APP_RELEASES == APP_PAGE and final.hostname != "github.com":
        return None
    tag = final.path.rstrip("/").rsplit("/", 1)[-1]
    return tag[1:] if tag.startswith("v") and app_version_key(tag) else None


def app_signed_sha(text, sig, v):
    """La huella del instalador, solo si el texto está firmado por Ni_cO y dice esta misma versión."""
    if not ed25519.verify(bytes.fromhex(firma_publica.PUBLICA), text, sig):
        return None
    lines = text.decode("utf-8", "replace").split("\n")
    if len(lines) != 3 or lines[0] != f"YO-Tengo {v}" or lines[2] != "":
        return None
    m = re.fullmatch(r"([0-9a-f]{64})  " + re.escape(SETUP_NAME), lines[1])
    return m.group(1) if m else None


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def app_fetch(v, progress, stop, name=SETUP_NAME):
    """Baja un instalador de la versión v (el completo o el de un módulo) y lo comprueba.
    Devuelve (ruta, huella); si algo no cierra, lanza un error."""
    base = f"{APP_RELEASES}/download/v{v}"
    sums = "SHA256.txt" if name == SETUP_NAME else MOD_SUMS
    with http(f"{base}/{sums}") as r:
        text = read_capped(r, 4096)
    with http(f"{base}/{sums}.firma") as r:
        sig = bytes.fromhex(read_capped(r, 1024).decode("ascii").strip())
    want = app_signed_sha(text, sig, v) if name == SETUP_NAME else mod_signed_sha(text, sig, v, name)
    if not want:
        raise ValueError("firma")
    UPD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPD_DIR / f"{name[:-4]}-{v}.exe"
    part = UPD_DIR / f"{name[:-4]}-{v}.part"
    try:
        h, size = hashlib.sha256(), 0
        with http(f"{base}/{name}", 60) as r, open(part, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            if total > UPD_MAX:
                raise ValueError("grande")
            while chunk := r.read(1 << 16):
                if stop():
                    raise UpdCancel()
                size += len(chunk)
                if size > UPD_MAX:
                    raise ValueError("grande")
                h.update(chunk)
                f.write(chunk)
                progress(size, total)
        if h.hexdigest() != want:
            raise ValueError("huella")
        os.replace(part, dest)
        return dest, want
    finally:
        part.unlink(missing_ok=True)


def run_setup(f, sha):
    """Corre un instalador ya comprobado: solo la barra de progreso, y al terminar reabre la app."""
    if file_sha(f) != sha:
        raise ValueError("huella")
    subprocess.Popen([str(f), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/reabrir=1"],
                     cwd=str(UPD_DIR), close_fds=True,
                     # la app que reabre el instalador no hereda el entorno de esta (PyInstaller)
                     env={**{k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEIPASS"))},
                          "PYINSTALLER_RESET_ENVIRONMENT": "1"},
                     creationflags=0x00000008 | 0x00000200)   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP


# ---------------------------------------------------------------- módulos (2.2)
# Una sola app con tres módulos que se prenden y apagan: música libre, sonidos y link. Cada módulo instalado
# tiene una marca (un archivo) en la carpeta "modulos" de la app; las pone el instalador o la app.
# Sin ninguna marca (una instalación anterior a la 2.2) están los tres.
# Música y sonidos son código que ya está en la app. Link trae programas aparte (yt-dlp y deno): si faltan,
# se baja su instalador, de la misma versión que esta app y con la misma firma que las actualizaciones.
MODS = {"free": "musica", "snd": "sonidos", "link": "link"}      # módulo -> nombre de su marca
MOD_DIR = (BASE if FROZEN else CFG_FILE.parent) / "modulos"
MOD_SUMS = "MODULOS.txt"
LINK_SETUP = "YoTengo-Link.exe"


def mods_read():
    return {k for k, f in MODS.items() if (MOD_DIR / f).is_file()} or set(MODS)


def mods_write(mods):
    MOD_DIR.mkdir(parents=True, exist_ok=True)
    for k in mods:                            # primero se suman y después se sacan: nunca queda sin ninguna
        (MOD_DIR / MODS[k]).touch()
    for k in MODS.keys() - mods:
        (MOD_DIR / MODS[k]).unlink(missing_ok=True)


def mod_signed_sha(text, sig, v, name):
    """La huella del instalador de un módulo, solo si la lista está firmada por Ni_cO y es de esta versión."""
    if not ed25519.verify(bytes.fromhex(firma_publica.PUBLICA), text, sig):
        return None
    lines = text.decode("utf-8", "replace").split("\n")
    if lines[0] != f"YO-Tengo {v} modulos" or lines[-1] != "":
        return None
    for ln in lines[1:-1]:
        m = re.fullmatch(r"([0-9a-f]{64})  " + re.escape(name), ln)
        if m:
            return m.group(1)
    return None


def link_files():
    return YTDLP.is_file() and DENO.is_file()


def link_clean():
    """Borra los programas de link (unos 134 MB). False si yt-dlp está en uso: en ese caso no toca nada."""
    out = BIN / "yt-dlp.fuera"
    shutil.rmtree(out, ignore_errors=True)
    try:
        if YTDLP.parent.exists():
            YTDLP.parent.rename(out)          # mudarla primero: o sale entera o no sale
    except OSError:
        return False
    for d in (out, BIN / "yt-dlp.old", BIN / "yt-dlp.new"):
        shutil.rmtree(d, ignore_errors=True)
    try:
        DENO.unlink(missing_ok=True)
    except OSError:
        pass                                  # se termina de borrar al abrir de nuevo
    return True


# ---------------------------------------------------------------- app
# La interfaz de cada ventana solo puede llamar estas funciones (ver harden_webview).
MAIN_CALLS = {"info", "download", "open_folder", "choose_folder", "update", "close",
              "to_bubble", "free_search", "free_tracks", "accept_terms", "open_license", "license_text",
              "link_audio", "open_source", "favs", "fav_track", "fav_album", "now_playing", "set_option",
              "open_donate", "seen_ia_note", "win_resize", "credits", "drag_out",
              "snd_search", "snd_pack", "snd_favs", "snd_fav", "fs_connect", "fs_disconnect", "fs_apply", "fs_open",
              "free_home", "snd_home", "seen_news", "open_support", "tip_take",
              "lib_list", "lib_edit", "lib_show", "lib_add_pick", "lib_add_drop", "lib_add", "lib_trash",
              "base_pick", "base_set", "base_change", "fs_clip", "fs_clip_connect", "fs_copy", "fs_register",
              "tour_start", "tour_end", "upd_check", "upd_get", "upd_cancel", "upd_install", "upd_skip", "upd_page",
              "lib_link_pick", "lib_unlink", "lib_linked", "mod_add", "mod_remove", "mod_cancel", "mod_order"}
BUB_CALLS = {"info", "paste", "bub_download", "open_folder", "bub_open", "bub_inside", "bub_press", "bub_music"}
FAV_MAX_TRACKS, FAV_MAX_ALBUMS, BATCH_MAX = 2000, 500, 1000
SFAV_MAX = 2000
PREFETCH = 4                     # publicaciones que se consultan de antemano al buscar


class Api:
    """API de la ventana principal. Solo los nombres de MAIN_CALLS se pueden llamar desde la página."""

    def __init__(self):
        self._cfg = load_cfg()
        self._dl = Downloader()
        self._main = None
        self._bub = None
        self._mode = "window"
        self._glass = False
        self._dir = "r"          # hacia dónde se despliega la burbuja
        self._bub_ready = threading.Event()
        self._watching = False
        self._quitting = False
        self._last_clip = None
        self._ia = {}            # publicaciones de Internet Archive ya consultadas: id -> temas
        self._fs = {}            # sonidos de Freesound ya vistos: id -> datos (para bajar y guardar sin volver a preguntar)
        self._shome = {}         # portada de sonidos (se guarda una hora)
        self._from_bub = False   # la ventana se abrió desde la burbuja (se ubica pegada a ella)
        self._before = None      # 2.1: lugar y tamaño de la ventana antes de achicarse hasta la burbuja
        self._music = None       # lo que está sonando, para mostrarlo en la burbuja
        self._ring = None        # avance de la descarga, para el anillo de la burbuja
        self._core = None        # WebView2 de la ventana (para escuchar los archivos de la biblioteca)
        self._hosts = 0          # carpetas que la ventana puede leer ahora (lib0, lib1…)
        self._mapped = None      # cuáles
        self._page = False       # la página ya cargó (desde ahí, cambiar carpetas pide recargarla)
        self._dropped = []       # archivos soltados sobre la ventana (rutas que da Windows, nunca la página)
        self._pending = None     # archivos por sumar: {"token", "paths"}
        self._originals = []     # lo último que se sumó copiando: (original, copia, tamaño) para "borrar originales"
        self._base_pick = None   # carpeta elegida en el aviso inicial, antes de "listo"
        self._moving = False     # mudando carpetas (ordenar lo viejo o cambiar la carpeta YO-Tengo)
        self._move_done = None   # aviso de la última mudanza, por si la ventana no lo vio
        self._upd = {"phase": None, "p": 0}   # actualización de la app: None, "get" (bajando), "ready", "fail"
        self._upd_stop = False
        self._mods = mods_read()              # módulos prendidos
        if self._cfg.get("mod_order") != self._mod_list():
            self._mod_order_save()            # así, lo que se sume después (también con un instalador) queda al final
        self._mod = {"phase": None, "p": 0}   # sumar link: None, "get" (bajando), "wait" (espera otra descarga), "install", "fail"
        self._mod_stop = False
        # viene de una versión anterior (ya había aceptado una licencia): sus carpetas viejas se ofrecen.
        # Se decide al abrir: alguien nuevo acepta la licencia antes de elegir carpeta y no tiene nada viejo.
        self._upgrader = "terms" in self._cfg
        self._lib = L.Library(CFG_FILE.parent / "biblioteca.json", probe, lambda path, ext, tags: tag_file(path, tags))
        self._lib.on_change = lambda: self._js(self._main, "libChanged")
        self._dl.lib = self._lib
        self._apply_roots(scan=bool(self._cfg.get("base")))

    # -- utilidades internas
    def _base(self):
        """Carpeta YO-Tengo (None hasta que se elige en el aviso inicial)."""
        f = self._cfg.get("base")
        return Path(f) if f else None

    def _old_dirs(self):
        """Carpetas de la 1.8 (música y sonidos), aunque no existan."""
        f, sf = self._cfg.get("folder"), self._cfg.get("sfolder")
        return (Path(f) if f else downloads_dir() / "Audio"), (Path(sf) if sf else downloads_dir() / "Sonidos")

    def _legacy(self, kind):
        """Carpetas viejas que siguen en la biblioteca (se eligió "dejarlo donde está")."""
        return [Path(p) for p, k in self._lib.extra if k == kind]

    def _folder(self):
        b = self._base()
        return b / L.MUSIC if b else self._old_dirs()[0]

    def _sfolder(self):
        b = self._base()
        return b / L.SOUNDS if b else self._old_dirs()[1]

    def _apply_roots(self, scan=True):
        """Pone al día las carpetas de la biblioteca y las que la ventana puede leer."""
        b = self._base()
        self._lib.base = b
        ex = self._cfg.get("extra")
        self._lib.extra = [(str(x[0]), x[1]) for x in ex if isinstance(x, list) and len(x) == 2 and x[1] in ("music", "snd")
                           and isinstance(x[0], str)] if isinstance(ex, list) else []
        self._map_hosts()
        if scan and b:
            self._lib.scan()

    def _map_hosts(self, direct=False):
        """La ventana lee cada carpeta de la biblioteca como https://libN.yotengo.example/ (solo adentro de la
        ventana; no abre nada en la red ni en otro programa, y otras páginas no lo pueden pedir).
        WebView2 aplica los cambios en la próxima carga de la página: si cambian con la ventana abierta, se recarga."""
        core = self._core
        if core is None or self._main is None:
            return
        roots = [str(r) for r in self._lib.roots()]

        def go():
            from Microsoft.Web.WebView2.Core import CoreWebView2HostResourceAccessKind
            if tuple(roots) == self._mapped:
                return
            for i in range(max(self._hosts, len(roots))):
                try:
                    core.ClearVirtualHostNameToFolderMapping(f"lib{i}.{L.HOSTS}")
                except Exception:
                    pass
            for i, r in enumerate(roots):
                try:
                    if os.path.isdir(r):
                        core.SetVirtualHostNameToFolderMapping(f"lib{i}.{L.HOSTS}", r,
                                                               CoreWebView2HostResourceAccessKind.DenyCors)
                except Exception as e:
                    log("biblioteca:", e)
            self._hosts, self._mapped = len(roots), tuple(roots)
            if self._page:
                core.Reload()
        try:
            go() if direct else on_ui(self._main, go)
        except Exception as e:
            log("biblioteca:", e)

    def _on_core(self, core):
        """Se llama antes de cargar la página (en el hilo de la ventana): las carpetas quedan listas desde el arranque."""
        self._core = core
        self._map_hosts(direct=True)

    def _have_ia(self, iid, t, fmt=None, norm=False, item=None, snd=False):
        """¿Ya tenés ese tema o sonido? Por su origen (aunque lo hayas movido), donde lo dejaría la app,
        o en las carpetas de la 1.8 con el nombre de entonces."""
        if self._lib.by_src(f"ia:{iid}/{t['name']}"):
            return True
        exts = list(dict.fromkeys([ia_target(t, fmt or self._fmt(), norm)[2], "mp3", "wav", t["ext"]]))
        if not snd and item and self._lib.planned_exists(t["title"], t["creator"] or item.get("creator"), item.get("title"), exts):
            return True
        dirs = self._legacy("snd") if snd else self._legacy("music")
        if not self._base():
            dirs = [self._old_dirs()[1 if snd else 0]]
        for d in dirs:
            for sub in ([d, d / safe_name(item["title"])] if item and not snd else [d]):
                if any((sub / f"{ia_stem(t)}.{e}").is_file() for e in exts):
                    return True
        return False

    def _have_fs(self, sid, creator, title):
        if self._lib.by_src(f"fs:{sid}"):
            return True
        dirs = self._legacy("snd") if self._base() else [self._old_dirs()[1]]
        return any((d / f"{ia_stem({'creator': creator, 'title': title})}.mp3").is_file() for d in dirs)

    def _stype(self, job, *texts):
        """Tipo de un sonido que se baja: el que estaba elegido en "tipo" o el que se adivina por el nombre."""
        k = str(job.get("stype") or "")
        return k if k in L.S_TYPES else L.guess_type(*texts)

    def _fs_key(self):
        sealed = self._cfg.get("fs_key")
        return key_open(sealed) if sealed else None

    def _fmt(self):
        f = self._cfg.get("fmt")
        return f if f in FORMATS else "mp3"

    def _lfmt(self):
        f = self._cfg.get("lfmt", self._cfg.get("fmt"))
        return f if f in ("mp3", "original") else "mp3"

    def _norm(self):
        """Normalizar se aplica a mp3 y wav; el original se baja sin tocar."""
        return bool(self._cfg.get("norm")) and self._fmt() != "original"

    def _dl_choice(self, job, link=False):
        """Formato y normalización pedidos: se validan acá (no se confía en la página) y se recuerdan.
        La pestaña link guarda su propio formato (ahí no hay wav)."""
        key, allowed = ("lfmt", ("mp3", "original")) if link else ("fmt", FORMATS)
        fmt = job.get("fmt") if job.get("fmt") in allowed else (self._lfmt() if link else self._fmt())
        want = bool(job.get("norm", self._cfg.get("norm")))
        self._cfg[key], self._cfg["norm"] = fmt, want
        save_cfg(self._cfg)
        return fmt, want and fmt != "original"

    def _accepted(self):
        return self._cfg.get("terms") == TERMS

    def _dark(self):
        return self._cfg.get("theme") != "light"

    def _favs(self):
        f = self._cfg.get("favs")
        if not isinstance(f, dict) or not isinstance(f.get("tracks"), list) or not isinstance(f.get("albums"), list):
            f = self._cfg["favs"] = {"tracks": [], "albums": []}
        return f

    def _item(self, iid):
        """Temas de una publicación (de la memoria o de Internet Archive)."""
        iid = str(iid or "")
        if not IA_ID.fullmatch(iid):
            return None
        if iid not in self._ia:
            try:
                item = ia_tracks(iid)
            except Exception:
                return None
            if not item:
                return None
            self._ia[iid] = item
        return self._ia[iid]

    def _ia_items(self, pairs, fmt, norm):
        """De (publicación, temas) a la lista de archivos que faltan bajar."""
        out = []
        for iid, tracks in pairs:
            item = self._ia.get(iid) or {}
            for t in tracks:
                if self._have_ia(iid, t, fmt, norm, item):
                    continue
                out.append(self._ia_one(iid, self._folder(), t, fmt, norm, item.get("cover"), self._place_of(iid, t, item)))
                if len(out) >= BATCH_MAX:
                    return out
        return out

    def _place_of(self, iid, t, item, stype=None):
        """Datos con los que se guarda (y se ordena) lo que se baja de Internet Archive."""
        if stype is not None:
            return {"kind": "snd", "title": t["title"], "type": stype, "src": f"ia:{iid}/{t['name']}", "lic": item.get("lic")}
        return {"kind": "music", "title": t["title"], "artist": t["creator"] or item.get("creator") or "",
                "album": item.get("title") or "", "genre": item.get("genre") or "",
                "src": f"ia:{iid}/{t['name']}", "lic": item.get("lic")}

    @staticmethod
    def _ia_one(iid, folder, t, fmt, norm, cover=None, place=None):
        name, size, out, conv = ia_target(t, fmt, norm)
        return {"id": iid, "track": t, "file": name, "size": size, "folder": str(folder), "out": out,
                "convert": conv, "norm": norm and conv, "cover": cover if out == "mp3" else None, "place": place}

    def _emit(self, win):
        """Avisa los eventos de la descarga a la ventana y al anillo de la burbuja."""
        def emit(ev, d):
            self._js(win, "ev", [ev, d])
            if ev == "progress":
                n = max(1, int(d.get("n") or 1))
                self._ring = round((int(d.get("k") or 0) + float(d.get("p") or 0) / 100) / n * 100, 1)
            elif ev in ("done", "error"):
                self._ring = None
            elif ev == "item":
                self._tip_count()
            self._js(self._bub, "ring", self._ring)
        return emit

    def _js(self, win, fn, data=None):
        if win is None or self._quitting:
            return
        try:
            win.evaluate_js(f"window.app && app.{fn}({json.dumps(data)})")
        except Exception:
            pass

    def _job(self, job):
        """Arma el trabajo de descarga solo con datos validados acá: de la página llegan IDs, nunca links."""
        if not isinstance(job, dict) or not self._accepted() or not self._base() or self._moving:
            return None
        src, folder = job.get("source"), self._folder()
        if job.get("snd") or src == "fs":
            folder = self._sfolder()
        if src == "fs":                       # un sonido de Freesound: su vista previa mp3 (la mejor sin iniciar sesión)
            try:
                sid = int(job.get("id"))
            except (TypeError, ValueError):
                return None
            x = self._fs.get(sid) or self._fs_fetch(sid)
            if not x:
                return None
            norm = bool(job.get("norm"))
            t = {"creator": x["creator"], "title": x["title"], "dur": x.get("dur")}
            place = {"kind": "snd", "title": x["title"], "type": self._stype(job, " ".join(x.get("tags") or []), x["title"]),
                     "src": f"fs:{sid}", "lic": x["lic"]}
            return {"fmt": "mp3", "norm": norm, "folder": str(folder), "source": "ia",
                    "items": [{"id": str(sid), "track": t, "file": "preview.mp3", "size": 0, "folder": str(folder),
                               "out": "mp3", "convert": norm, "norm": norm, "url": x["preview"], "place": place}]}
        fmt, norm = self._dl_choice(job, link=src not in ("ia", "album", "favs"))
        base = {"fmt": fmt, "norm": norm, "folder": str(folder)}
        if src == "ia":                       # un tema
            item, key = self._item(job.get("id")), str(job.get("key") or "")
            t = next((t for t in item["tracks"] if t["name"] == key), None) if item else None
            if not t:
                return None
            cover = None if job.get("snd") else item.get("cover")     # la tapa va en la música, no en los sonidos
            place = self._place_of(str(job["id"]), t, item, self._stype(job, t["title"], item["title"]) if job.get("snd") else None)
            return {**base, "source": "ia", "items": [self._ia_one(str(job["id"]), folder, t, fmt, norm, cover, place)]}
        if src == "album":                    # un disco entero: va a Música\artista\disco
            item = self._item(job.get("id"))
            if not item:
                return None
            items = self._ia_items([(str(job["id"]), item["tracks"])], fmt, norm)
            return {**base, "source": "ia", "items": items} if items else "nada"
        if src == "favs":                     # bajar todo lo de favoritos que falta
            favs, pairs = self._favs(), []
            if job.get("kind") == "albums":
                for a in favs["albums"]:
                    item = self._item(a.get("id"))
                    if item:
                        pairs.append((a["id"], item["tracks"]))
            else:
                for f in favs["tracks"]:
                    item = self._item(f.get("id"))
                    t = next((t for t in item["tracks"] if t["name"] == f.get("key")), None) if item else None
                    if t:
                        pairs.append((f["id"], [t]))
            items = self._ia_items(pairs, fmt, norm)
            return {**base, "source": "ia", "items": items} if items else "nada"
        vid = str(job.get("id") or "")
        if not YT_ID.fullmatch(vid) or "link" not in self._mods:
            return None
        frags = None
        if job.get("frags"):
            frags = [{"a": int(f["a"]), "b": int(f["b"])} for f in job["frags"] if int(f["b"]) > int(f["a"]) >= 0]
            if not frags:
                return None
        base["folder"] = str(self._base() / L.LINK)        # lo de link va a su carpeta
        return {**base, "source": "yt", "id": vid, "duration": int(job.get("duration") or 0), "frags": frags}

    # -- sonidos
    def _fs_fetch(self, sid):
        key = self._fs_key()
        if not key:
            return None
        try:
            x = fs_sound(fs_get(f"sounds/{int(sid)}/", key, {"fields": "id,name,username,license,duration,previews,url,tags"}))
        except Exception:
            return None
        if x:
            self._fs[x["id"]] = x
        return x


    def _ssrc(self):
        """Fuentes de sonidos marcadas: freesound y/o internet archive (al menos una)."""
        v = self._cfg.get("ssrc")
        v = [x for x in v if x in ("fs", "ia")] if isinstance(v, list) else []
        return v or ["fs", "ia"]

    def _fs_list(self, key, params, commercial, n=30):
        """Pedido a Freesound → (sonidos, error para mostrar)."""
        params = dict(params, fields="id,name,username,license,duration,previews,url,tags")
        if commercial:
            params["filter"] = " ".join(x for x in (params.get("filter"), 'license:("Creative Commons 0" OR "Attribution")') if x)
        out = []
        try:
            d = fs_get("search/text/", key, params)
            for x in (d.get("results") or [])[:n]:
                y = fs_sound(x)
                if y and not (commercial and not lic_ok_commercial(y["lic"])):
                    self._fs[y["id"]] = y
                    out.append(dict({k: v for k, v in y.items() if k != "tags"}, have=self._have_fs(y["id"], y["creator"], y["title"])))
        except urllib.error.HTTPError as e:
            return out, "tu clave de freesound no anda: revisala en opciones." if e.code in (401, 403) else \
                "freesound pide esperar un rato (muchas búsquedas seguidas)." if e.code == 429 else "freesound no respondió."
        except Exception:
            return out, "no hay conexión con freesound."
        return out, None

    def snd_search(self, text, kind=None, commercial=True):
        """Busca en las fuentes marcadas. Primero Freesound: sus datos son más confiables."""
        kind, commercial = str(kind or ""), bool(commercial)
        q, words = snd_words(str(text or ""), kind)
        if not q and not words:
            return {"ok": False, "error": "escribí qué sonido buscás o elegí un tipo."}
        src, key = self._ssrc(), self._fs_key()
        out, fs_err, r = [], None, {"ok": True}
        if key and "fs" in src:
            params = {"query": q, "page_size": 30}
            if words:
                params["filter"] = "tag:(" + " OR ".join(words) + ")"
            out, fs_err = self._fs_list(key, params, commercial)
        if "ia" in src:
            r = ia_snd_search(q, kind, commercial)
            out += r.get("items") or [] if r.get("ok") else []
        if not out and not r.get("ok"):
            return {"ok": False, "error": fs_err or r.get("error")}
        return {"ok": True, "items": out, "fs": bool(key), "fs_error": fs_err, "src": src}

    def snd_home(self, commercial=True):
        """Portada de sonidos: lo nuevo y lo más bajado de Freesound (con clave) y los paquetes más bajados de
        Internet Archive. Se guarda un rato para no gastar pedidos de la clave."""
        commercial, src, key = bool(commercial), self._ssrc(), self._fs_key()
        ck = (time.strftime("%Y-%m-%d %H"), commercial, tuple(src), bool(key))
        if self._shome.get("k") == ck:
            return self._shome["v"]
        res = {"ok": True, "fs": bool(key), "src": src, "fs_new": [], "fs_top": [], "ia": [], "fs_error": None}
        if key and "fs" in src:
            res["fs_new"], err1 = self._fs_list(key, {"query": "", "sort": "created_desc", "page_size": 12}, commercial, 6)
            res["fs_top"], err2 = self._fs_list(key, {"query": "", "sort": "downloads_desc", "page_size": 12}, commercial, 6)
            res["fs_error"] = err1 or err2
        if "ia" in src:
            r = ia_snd_query("mediatype:(audio)", commercial, "downloads desc", 40)
            res["ia"] = [x for x in r.get("items") or [] if not x["community"] and not x["brand"]][:8]
        if not res["fs_error"]:
            self._shome = {"k": ck, "v": res}
        return res

    def snd_pack(self, iid):
        """Sonidos de un paquete de Internet Archive (como un disco, pero se bajan a la carpeta de sonidos)."""
        r = self.free_tracks(iid)
        if r.get("ok"):
            item = self._ia.get(str(iid))
            for t, src in zip(r["tracks"], item["tracks"] if item else []):
                t["have"] = self._have_ia(str(iid), src, item=item, snd=True)
            sf = {(f.get("id"), f.get("key")) for f in self._sfavs() if f.get("src") == "ia"}
            for t in r["tracks"]:
                t["fav"] = (str(iid), t["key"]) in sf
            r["brand"] = bool(BRANDS.search(f"{r.get('title')} {r.get('creator')}"))
        return r

    def _sfavs(self):
        f = self._cfg.get("sfavs")
        if not isinstance(f, list):
            f = self._cfg["sfavs"] = []
        return f

    def snd_favs(self):
        out = []
        for x in self._sfavs():
            t = {"creator": x.get("creator") or "", "title": x.get("title") or ""}
            if x.get("src") == "fs":
                if not fs_url_ok(x.get("preview")):
                    continue
                out.append(dict(x, kind="fs", have=self._have_fs(x.get("id"), t["creator"], t["title"])))
            else:
                ext = x["key"].rsplit(".", 1)[-1].lower() if "." in x.get("key", "") else ""
                tt = {"name": x["key"], "ext": ext, "mp3": x.get("mp3"), "size": 0, "mp3_size": 0,
                      "creator": t["creator"], "title": t["title"]}
                out.append(dict(x, kind="ia", ext=ext, lossless=ext in LOSSLESS, mp3=bool(x.get("mp3")),
                                have=self._have_ia(x["id"], tt, snd=True),
                                preview=ia_file_url(x["id"], x.get("mp3") or x["key"])))
        return out

    def snd_fav(self, src, iid, key=None, on=True):
        f, src, iid, key = self._sfavs(), str(src or ""), str(iid or ""), str(key or "")
        self._cfg["sfavs"] = f = [x for x in f if not (x.get("src") == src and x.get("id") == iid and x.get("key", "") == key)]
        if on:
            if len(f) >= SFAV_MAX:
                return False
            if src == "fs":
                x = self._fs.get(int(iid)) if iid.isdigit() else None
                if not x:
                    return False
                f.insert(0, {"src": "fs", "id": iid, "key": "", "title": x["title"], "creator": x["creator"],
                             "lic": x["lic"], "dur": x["dur"], "preview": x["preview"], "url": x["url"]})
            elif src == "ia":
                item = self._item(iid)
                t = next((t for t in item["tracks"] if t["name"] == key), None) if item else None
                if not t:
                    return False
                f.insert(0, {"src": "ia", "id": iid, "key": key, "mp3": t["mp3"], "title": t["title"],
                             "creator": t["creator"] or item["creator"], "lic": item["lic"], "dur": t["dur"],
                             "pack": item["title"]})
            else:
                return False
        save_cfg(self._cfg)
        return True

    def fs_connect(self, key):
        """Prueba la clave con una búsqueda mínima y, si anda, la guarda cifrada. Nunca se devuelve a la página."""
        key = str(key or "").strip()
        if not FS_KEY.fullmatch(key):
            return {"ok": False, "msg": "eso no parece una clave de freesound."}
        try:
            fs_get("search/text/", key, {"query": "test", "page_size": 1, "fields": "id"})
        except urllib.error.HTTPError as e:
            return {"ok": False, "msg": "freesound no aceptó la clave." if e.code in (401, 403) else "freesound no respondió."}
        except Exception:
            return {"ok": False, "msg": "no hay conexión con freesound."}
        try:
            self._cfg["fs_key"] = key_seal(key)
        except Exception:
            return {"ok": False, "msg": "no se pudo guardar la clave en esta compu."}
        save_cfg(self._cfg)
        return {"ok": True}

    def fs_disconnect(self):
        self._cfg.pop("fs_key", None)
        self._fs.clear()
        save_cfg(self._cfg)
        return True

    def fs_apply(self):
        webbrowser.open("https://freesound.org/apiv2/apply")

    def fs_open(self, sid):
        """Abre la página del sonido en Freesound (crédito al autor). Solo se arma con el número."""
        sid = str(sid or "")
        if sid.isdigit() and len(sid) <= 12:
            webbrowser.open(f"https://freesound.org/s/{sid}/")

    # -- ventana
    def _on_main_loaded(self):
        if self._page:                        # recargada (cambiaron las carpetas): solo se vuelve a armar la página
            self._js(self._main, "init", self.state())
            return
        self._page = True
        self._glass = apply_glass(hwnd_of(self._main), self._dark())
        if self._glass:
            # Windows Forms pinta su fondo gris debajo de la página y tapa el vidrio:
            # en negro, Windows lo trata como transparente y se ve el vidrio real.
            def black():
                from System.Drawing import Color
                self._main.native.BackColor = Color.Black
                self._main.native.Invalidate()
            on_ui(self._main, black)
        try:
            self._main.events.minimized += lambda: threading.Thread(target=self._on_minimized, daemon=True).start()
        except Exception as e:
            log("sin aviso de minimizar:", e)
        self._apply_pin()
        self._js(self._main, "init", self.state())
        threading.Thread(target=self._upd_boot, daemon=True).start()

    def _on_minimized(self):
        """Minimizar (desde la barra de tareas, por ejemplo) siempre la vuelve burbuja, como el botón y Esc.
        2.1: ya no vuelve sola a la burbuja al usar otra ventana (la opción "volver a la burbuja" no está más)."""
        time.sleep(0.15)
        log("minimizada; modo", self._mode)
        hm = hwnd_of(self._main)
        # solo si sigue minimizada: al volver de la burbuja, mostrarla también avisa "minimizada" un instante
        if self._mode == "window" and not self._quitting and hm and user32.IsIconic(hm):
            self.to_bubble()

    def state(self):
        new = self._cfg.pop("mod_open", None)  # recién se reabrió por sumar un módulo: se muestra (o se avisa que no quedó)
        if new:
            save_cfg(self._cfg)
        return {"mods": self._mod_list(), "mod": dict(self._mod),
                "mod_new": new if new in self._mods else None, "mod_miss": bool(new) and new not in self._mods,
                "version": VERSION, "author": AUTHOR, "folder": nice(self._folder()), "glass": self._glass,
                "fmt": self._fmt(), "lfmt": self._lfmt(), "norm": bool(self._cfg.get("norm")), "terms": self._accepted(),
                "theme": "dark" if self._dark() else "light",
                "bub_top": bool(self._cfg.get("bub_top")), "bub_return": bool(self._cfg.get("bub_return", False)), "pin": bool(self._cfg.get("pin", True)),
                "ia_note": bool(self._cfg.get("ia_note")), "auto": bool(self._cfg.get("auto", True)),
                "sfolder": nice(self._sfolder()), "fs": bool(self._cfg.get("fs_key")),
                "commercial": bool(self._cfg.get("commercial", True)), "ssrc": self._ssrc(),
                "linked": self._linked(),
                "news": self._cfg.get("seen_ver") != VERSION, "tour_offer": self._tour_offer(), "tour_done": self._cfg.get("tour") == "done",
                **self._base_state()}

    def _base_state(self):
        b = self._base()
        old = [nice(d) for d in self._old_dirs() if d.is_dir()]
        return {"base": nice(b) if b else "", "need_base": not b, "base_suggest": nice(default_base()),
                "base_cloud": onedrive(b or default_base()),
                # quien viene de la 1.8 (ya había aceptado una licencia) y tiene sus carpetas: ¿ordenar o dejar?
                "legacy": old if not b and self._upgrader else [],
                "moving": self._moving, "move_done": self._move_done}

    def info(self, url):
        if "link" not in self._mods:
            return {"ok": False, "error": "el módulo link no está instalado."}
        return fetch_info(str(url or "")[:300])

    def download(self, job):
        job = self._job(job)
        if job == "nada":
            return "nada"
        return bool(job) and self._dl.start(job, self._emit(self._main))

    def free_home(self):
        """Portada de música: lo más escuchado de la semana y lo recién subido. Se actualiza una vez por día."""
        day, old = time.strftime("%Y-%m-%d"), self._cfg.get("home")
        if isinstance(old, dict) and old.get("day") == day and old.get("week"):
            return {"ok": True, "week": old["week"], "recent": old.get("recent") or [], "genres": list(GENRES)}
        # Solo sellos que publican con licencia libre (netlabels): en la portada no van subidas de particulares
        # ni lo que nombra estudios o marcas (eso sigue apareciendo al buscar, con su aviso).
        w = ia_query("collection:(netlabels)", "week desc", 30)
        n = ia_query("collection:(netlabels)", "publicdate desc", 30)
        for r in (w, n):
            r["items"] = [x for x in r.get("items") or [] if not x["community"] and not BRANDS.search(f"{x['title']} {x['creator']}")]
        if not w.get("ok"):
            if isinstance(old, dict) and old.get("week"):      # sin conexión: lo último que se vio
                return {"ok": True, "week": old["week"], "recent": old.get("recent") or [], "genres": list(GENRES)}
            return {"ok": False, "error": w.get("error"), "genres": list(GENRES)}
        home = {"day": day, "week": w["items"][:12], "recent": (n.get("items") or [])[:12]}
        self._cfg["home"] = home
        save_cfg(self._cfg)
        return {"ok": True, "week": home["week"], "recent": home["recent"], "genres": list(GENRES)}

    def free_search(self, text, genre=None):
        r = ia_search(str(text or ""), str(genre or ""))
        if r.get("ok"):
            # Los primeros discos se consultan de antemano: al abrirlos ya están en memoria.
            ids = [it["id"] for it in r["items"][:PREFETCH] if it["id"] not in self._ia]
            for iid in ids:
                threading.Thread(target=self._prefetch, args=(iid,), daemon=True).start()
        return r

    def _prefetch(self, iid):
        try:
            item = ia_tracks(iid)
            if item and item["tracks"]:
                self._ia[iid] = item
        except Exception:
            pass

    def free_tracks(self, iid):
        iid = str(iid or "")
        if not IA_ID.fullmatch(iid):
            return {"ok": False, "error": "publicación inválida."}
        item = self._ia.get(iid)
        if item is None:
            try:
                item = ia_tracks(iid)
            except Exception:
                return {"ok": False, "error": "no hay conexión con internet archive."}
        if item is None:
            return {"ok": False, "error": "esta publicación no tiene una licencia libre."}
        if not item["tracks"]:
            return {"ok": False, "error": "no encontré audios en esta publicación."}
        self._ia[iid] = item
        favs, fmt, norm = self._favs(), self._fmt(), self._norm()
        fk = {f.get("key") for f in favs["tracks"] if f.get("id") == iid}
        fast = item.get("fast")

        def src(t):
            name = t["mp3"] or t["name"]
            return (fast + urllib.parse.quote(name)) if fast else ia_file_url(iid, name)
        return {"ok": True, "lic": item["lic"], "title": item["title"], "creator": item["creator"],
                "fav": any(a.get("id") == iid for a in favs["albums"]), "community": item.get("community", False),
                "tracks": [{"n": i, "key": t["name"], "title": t["title"], "artist": t["creator"], "dur": t["dur"],
                            "ext": t["ext"], "mp3": bool(t["mp3"]), "fav": t["name"] in fk,
                            "lossless": t["ext"] in LOSSLESS, "have": self._have_ia(iid, t, fmt, norm, item),
                            "preview": src(t), "preview2": ia_file_url(iid, t["mp3"] or t["name"])}
                           for i, t in enumerate(item["tracks"])]}

    # -- favoritos (se guardan en config.json, en la compu)
    def favs(self):
        f, fmt, norm = self._favs(), self._fmt(), self._norm()
        tracks = []
        for x in f["tracks"]:
            ext = x["key"].rsplit(".", 1)[-1].lower() if "." in x["key"] else ""
            t = {"name": x["key"], "ext": ext, "mp3": x.get("mp3"), "mp3_size": 0, "size": 0, "title": x["title"],
                 "creator": x["artist"]}
            tracks.append({"id": x["id"], "key": x["key"], "title": x["title"], "artist": x["artist"],
                           "dur": x.get("dur") or 0, "album": x.get("album") or "", "lic": x.get("lic") or "",
                           "ext": ext, "lossless": ext in LOSSLESS, "mp3": bool(x.get("mp3")),
                           "fav": True, "have": self._have_ia(x["id"], t, fmt, norm, {"title": x.get("album") or "", "creator": x["artist"]}),
                           "preview": ia_file_url(x["id"], x.get("mp3") or x["key"])})
        return {"tracks": tracks, "albums": [dict(a, fav=True) for a in f["albums"]]}

    def fav_track(self, iid, key, on):
        f, iid, key = self._favs(), str(iid or ""), str(key or "")
        f["tracks"] = [x for x in f["tracks"] if not (x.get("id") == iid and x.get("key") == key)]
        if on:
            item = self._item(iid)
            t = next((t for t in item["tracks"] if t["name"] == key), None) if item else None
            if not t or len(f["tracks"]) >= FAV_MAX_TRACKS:
                return False
            f["tracks"].insert(0, {"id": iid, "key": key, "mp3": t["mp3"], "title": t["title"], "artist": t["creator"],
                                   "dur": t["dur"], "album": item["title"], "lic": item["lic"]})
        save_cfg(self._cfg)
        return True

    def fav_album(self, iid, on):
        f, iid = self._favs(), str(iid or "")
        f["albums"] = [a for a in f["albums"] if a.get("id") != iid]
        if on:
            item = self._item(iid)
            if not item or len(f["albums"]) >= FAV_MAX_ALBUMS:
                return False
            f["albums"].insert(0, {"id": iid, "title": item["title"], "creator": item["creator"], "lic": item["lic"]})
        save_cfg(self._cfg)
        return True

    # -- lo que suena, para la burbuja
    def now_playing(self, d):
        if isinstance(d, dict) and d.get("title"):
            self._music = {"title": str(d["title"])[:200], "artist": str(d.get("artist") or "")[:120],
                           "playing": bool(d.get("playing")), "fav": bool(d.get("fav")),
                           "next": bool(d.get("next")), "prev": bool(d.get("prev"))}
        else:
            self._music = None
        self._js(self._bub, "music", self._music)

    # -- opciones
    def set_option(self, key, value):
        if key == "theme":
            self._cfg["theme"] = "light" if value == "light" else "dark"
            dark = self._dark()
            if self._glass:
                glass_tone(hwnd_of(self._main), dark)
            self._js(self._bub, "theme", self._cfg["theme"])
        elif key in ("bub_top", "bub_return", "auto", "commercial", "upd_auto"):
            self._cfg[key] = bool(value)
        elif key == "pin":
            self._cfg["pin"] = bool(value)
            save_cfg(self._cfg)
            self._apply_pin()
            return True
        elif key == "ssrc":
            v = [x for x in ("fs", "ia") if isinstance(value, list) and x in value]
            if not v:
                return False
            self._cfg["ssrc"] = v
        else:
            return False
        save_cfg(self._cfg)
        return True

    def _apply_pin(self):
        """Pin prendido: la ventana queda encima de la que estés usando."""
        hm = hwnd_of(self._main)
        if hm:
            z = HWND_TOPMOST if self._cfg.get("pin", True) else HWND_NOTOPMOST
            user32.SetWindowPos(hm, z, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def open_donate(self):
        webbrowser.open("https://archive.org/donate")

    # apoyar: solo estos destinos fijos (la página elige uno por su nombre, nunca manda una dirección)
    SUPPORT = {"ia": "https://archive.org", "ia_donate": "https://archive.org/donate",
               "fs": "https://freesound.org", "fs_donate": "https://freesound.org/donations/donate/",
               "cafecito": "https://cafecito.app/ni_codi", "kofi": "https://ko-fi.com/ni_codi"}

    def open_support(self, which):
        url = self.SUPPORT.get(str(which or ""))
        if url:
            webbrowser.open(url)

    # aviso de apoyar: una sola vez, después de TIP_AFTER descargas. La cuenta queda en la compu y se borra al mostrarlo.
    def _tip_n(self):
        n = self._cfg.get("dl_n")
        return n if isinstance(n, int) and n > 0 else 0

    def _tip_count(self):
        if not self._cfg.get("tip_seen"):
            self._cfg["dl_n"] = min(self._tip_n() + 1, 9999)
            save_cfg(self._cfg)

    def tip_take(self):
        """Cuántas descargas van, si toca mostrar el aviso (y queda visto para siempre); si no, 0."""
        n = self._tip_n()
        if self._cfg.get("tip_seen") or n < TIP_AFTER or self._mode != "window":
            return 0
        self._cfg["tip_seen"] = True
        self._cfg.pop("dl_n", None)
        save_cfg(self._cfg)
        return n

    def seen_ia_note(self):
        self._cfg["ia_note"] = True
        if self._cfg.get("tour") != "done":   # quien recién instala: después de la carpeta se le ofrece el recorrido
            self._cfg["tour"] = "offer"
        save_cfg(self._cfg)
        return True

    def seen_news(self):
        self._cfg["seen_ver"] = VERSION
        save_cfg(self._cfg)
        return True

    # -- recorrido (2.0): queda visto al terminarlo o saltarlo; si se cerró la app a mitad, se ofrece una vez más
    def _tour_offer(self):
        n = self._cfg.get("tour_n")
        return self._cfg.get("tour") == "offer" and (n if isinstance(n, int) else 0) < 2

    def tour_start(self):
        n = self._cfg.get("tour_n")
        self._cfg["tour_n"] = min((n if isinstance(n, int) else 0) + 1, 9)
        if self._cfg.get("tour") != "done":
            self._cfg["tour"] = "offer"
        save_cfg(self._cfg)
        return True

    def tour_end(self):
        self._cfg["tour"] = "done"
        save_cfg(self._cfg)
        return True

    def link_audio(self, vid):
        """Dirección del audio de un video, para escucharlo en la app antes de bajarlo."""
        vid = str(vid or "")
        if not YT_ID.fullmatch(vid) or "link" not in self._mods or not YTDLP.exists():
            return {"ok": False}
        try:
            p = popen(["--no-playlist", "--no-warnings", "-f", "bestaudio[ext=m4a]/bestaudio", "--get-url",
                       "--", yt_url(vid)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                out = p.communicate(timeout=90)[0]
            except subprocess.TimeoutExpired:
                p.kill()
                return {"ok": False}
            out = out.decode("utf-8", "replace").strip().splitlines()
        except Exception:
            return {"ok": False}
        src = out[-1] if out else ""
        u = urllib.parse.urlsplit(src)
        if u.scheme != "https" or not (u.hostname or "").endswith(".googlevideo.com"):
            return {"ok": False}
        return {"ok": True, "src": src}

    # -- arrastrar un archivo bajado a otro programa (editor, escritorio, carpeta)
    def _ia_files(self, iid, key):
        """Dónde puede estar un tema ya bajado: carpeta principal o la del disco, en cualquier formato."""
        iid, key = str(iid or ""), str(key or "")
        item = self._item(iid) if IA_ID.fullmatch(iid) else None
        t = next((t for t in item["tracks"] if t["name"] == key), None) if item else None
        if not t:
            return []
        x = self._lib.by_src(f"ia:{iid}/{key}")
        if x:
            return [Path(x["path"])]
        stem = ia_stem(t)
        exts = [ia_target(t, self._fmt(), self._norm())[2], "mp3", "wav", t["ext"]]
        out = []
        dirs = []
        for d in self._legacy("music") or ([] if self._base() else [self._old_dirs()[0]]):
            dirs += [d, d / safe_name(item["title"])]
        dirs += self._legacy("snd") or ([] if self._base() else [self._old_dirs()[1]])
        if self._base():                      # lo ordenado desde la 1.8 (sin origen): donde lo dejaría la app
            b = self._base() / L.MUSIC
            dirs.append(b / L.seg(t["creator"] or item["creator"], L.NO_ARTIST) / L.seg(item["title"], L.NO_ALBUM))
        for d in dirs:
            for e in dict.fromkeys(exts):
                for f in (d / f"{stem}.{e}", d / f"{L.seg(t['title'], 'audio')}.{e}"):
                    if f.is_file():
                        out.append(f)
        return out[:1]

    def drag_out(self, kind, iid=None, key=None):
        """Le pasa a Windows el archivo real para soltarlo en otro programa. Solo archivos de la carpeta de descargas."""
        if kind == "fs":
            y = self._lib.by_src(f"fs:{iid}")
            x = self._fs.get(int(iid)) if str(iid or "").isdigit() else None
            x = x or next((y for y in self._sfavs() if y.get("src") == "fs" and y.get("id") == str(iid)), None)
            stem = ia_stem({'creator': x['creator'], 'title': x['title']}) if x else ""
            files = [Path(y["path"])] if y else [d / f"{stem}.mp3" for d in self._legacy("snd")] if x else []
        elif kind == "lib":                   # un archivo de la biblioteca, por su número (nunca por su ruta)
            y = self._lib.get(iid)
            files = [Path(y["path"])] if y else []
        else:
            files = self._ia_files(iid, key) if kind == "ia" else list(self._dl.link_files) if kind == "link" else []
        try:
            roots = [r.resolve() for r in self._lib.roots()] or [self._folder().resolve(), self._sfolder().resolve()]
            files = [f.resolve() for f in files]
            files = [str(f) for f in files if f.is_file() and any(f.is_relative_to(r) for r in roots)
                     and f.suffix.lower().lstrip(".") in DRAG_EXT]
        except OSError:
            files = []
        if not files or self._main is None:
            return "nada"
        if not user32.GetAsyncKeyState(0x02 if user32.GetSystemMetrics(23) else 0x01) & 0x8000:   # ya soltó el botón: no se arrastra (si no, Windows lo soltaría donde esté el mouse)
            return False
        res = {}

        def go():
            from System import Array, String
            from System.Windows.Forms import DataObject, DataFormats, DragDropEffects
            data = DataObject()
            data.SetData(DataFormats.FileDrop, Array[String](files))
            res["eff"] = str(self._main.native.DoDragDrop(data, DragDropEffects.Copy))
        try:
            on_ui(self._main, go)
        except Exception as e:
            log("arrastre:", e)
            return False
        return res.get("eff") == "Copy"

    def open_source(self, iid):
        """Abre en el navegador la publicación original en Internet Archive (crédito al artista)."""
        iid = str(iid or "")
        if IA_ID.fullmatch(iid):
            webbrowser.open(f"https://archive.org/details/{iid}")

    def credits(self, iid, key=None):
        """Copia el crédito de un tema o de un disco (se arma acá, con los datos de Internet Archive)."""
        text = self.credit_text(iid, key)
        if not text:
            return False

        def put():
            from System.Windows.Forms import Clipboard
            Clipboard.SetText(text)
        try:
            on_ui(self._main, put)
        except Exception:
            return False
        return True

    def credit_text(self, iid, key=None):
        if str(iid).startswith("fs:"):
            sid = str(iid)[3:]
            x = (self._fs.get(int(sid)) if sid.isdigit() else None) or \
                next((y for y in self._sfavs() if y.get("src") == "fs" and y.get("id") == sid), None)
            if not x:
                return None
            text = f'"{x["title"]}"' + (f" de {x['creator']}" if x["creator"] else "") + f" · {x['lic']} · {x['url']}"
            return re.sub(r"[\x00-\x1f\x7f]", " ", text)
        item = self._item(iid)
        if not item:
            return None
        url = f"https://archive.org/details/{iid}"
        t = next((t for t in item["tracks"] if t["name"] == key), None) if key else None
        if t:
            who = t["creator"] or item["creator"]
            text = f'"{t["title"]}"' + (f" de {who}" if who else "") + f' · del disco "{item["title"]}"'
        else:
            text = f'"{item["title"]}"' + (f" de {item['creator']}" if item["creator"] else "")
        text += f" · {item['lic']} · {url}"
        return re.sub(r"[\x00-\x1f\x7f]", " ", text)

    def win_resize(self, edge):
        """Se apretó un borde de la ventana: la agranda o achica mientras el botón siga apretado."""
        edge = str(edge or "")
        hm = hwnd_of(self._main)
        if edge not in ("r", "b", "rb", "l", "lb") or not hm:
            return None
        vk = 0x02 if user32.GetSystemMetrics(23) else 0x01
        r0, s, start, pt = win_rect(hm), dpi_scale(hm), wintypes.POINT(), wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(start))
        wa = work_area(user32.MonitorFromWindow(hm, 2))
        w0, h0 = r0.right - r0.left, r0.bottom - r0.top
        min_w, min_h = round(WIN_MIN[0] * s), round(WIN_MIN[1] * s)
        max_w = max(min_w, min(round(WIN_MAX[0] * s), wa.right - wa.left))
        max_h = max(min_h, min(round(WIN_MAX[1] * s), wa.bottom - wa.top))
        last, t0 = (w0, h0), time.monotonic()
        while user32.GetAsyncKeyState(vk) & 0x8000 and time.monotonic() - t0 < 120:
            user32.GetCursorPos(ctypes.byref(pt))
            dx, dy = pt.x - start.x, pt.y - start.y
            w = w0 + dx if "r" in edge else w0 - dx if "l" in edge else w0
            h = h0 + dy if "b" in edge else h0
            w, h = min(max(w, min_w), max_w), min(max(h, min_h), max_h)
            if (w, h) != last:
                x = r0.right - w if "l" in edge else r0.left
                user32.SetWindowPos(hm, None, x, r0.top, w, h, SWP_NOZORDER | SWP_NOACTIVATE)
                last = (w, h)
            time.sleep(0.016)
        size = [round(last[0] / s), round(last[1] / s)]
        self._cfg["size"] = size
        save_cfg(self._cfg)
        return size

    def accept_terms(self):
        self._cfg["terms"] = TERMS
        save_cfg(self._cfg)
        return True

    def license_text(self):
        """La licencia para leerla en la pantalla del inicio. El archivo está cortado a ~75 columnas:
        acá se juntan los renglones de cada párrafo (la columna de la app es angosta), y quedan
        en su renglón los títulos, los ítems con guion y cada oración que empieza un renglón."""
        try:
            raw = LICENSE_FILE.read_text("utf-8-sig")
        except OSError:
            return ""
        out = []
        for line in raw.splitlines():
            t = line.strip()
            prev = out[-1] if out else ""
            if (t and prev and line.startswith(" ") and not t.startswith("- ")
                    and not re.match(r"\d+\. ", prev) and not re.fullmatch(r"=+", prev)
                    and not (prev[-1] in ".:" and t[0].isupper())):
                out[-1] = prev + " " + t
            else:
                out.append(t)
        return "\n".join(out).strip()

    def open_license(self):
        try:
            os.startfile(LICENSE_FILE)
        except OSError:
            pass

    def open_folder(self, kind=None):
        b = self._base()
        f = self._sfolder() if kind == "snd" else (b / L.LINK if b else self._folder()) if kind == "link" else \
            self._folder() if kind == "music" else (b or self._folder())
        try:
            f.mkdir(parents=True, exist_ok=True)
            os.startfile(f)
        except OSError:
            pass

    def choose_folder(self, kind=None):
        """Elegir otra carpeta YO-Tengo (opciones). No cambia nada hasta base_change."""
        return self.base_pick()

    # -- carpeta YO-Tengo: elegir, ordenar lo viejo, cambiar
    def base_pick(self):
        """Abre el selector de carpetas; la elección queda pendiente hasta "listo" (base_set) o base_change."""
        cur = self._base_pick or self._base() or default_base()
        start = cur if Path(cur).is_dir() else Path(cur).parent if Path(cur).parent.is_dir() else Path.home()
        try:
            r = self._main.create_file_dialog(webview.FileDialog.FOLDER, directory=str(start))
        except Exception:
            r = None
        if not r:
            return None
        p = Path(str(r[0] if isinstance(r, (list, tuple)) else r))
        if not base_ok(p):
            return {"ok": False, "msg": "esa carpeta no sirve: elegí una tuya (por ejemplo en Música o Documentos)."}
        if p.name.lower() != "yo-tengo" and not (p / L.MUSIC).is_dir():
            p = p / "YO-Tengo"                     # adentro de la elegida, su propia carpeta
        self._base_pick = p
        return {"ok": True, "path": nice(p), "cloud": onedrive(p)}

    def base_set(self, legacy="keep"):
        """Aviso inicial: "listo". legacy: "keep" (dejarlo donde está) o "move" (ordenar lo que ya tenés)."""
        if self._base():
            return {"ok": True, "base": nice(self._base())}
        p = self._base_pick or default_base()
        try:
            for sub in (L.MUSIC, L.SOUNDS, L.LINK):
                (p / sub).mkdir(parents=True, exist_ok=True)
        except OSError:
            return {"ok": False, "msg": "no se puede usar esa carpeta. elegí otra."}
        old = [(d, k) for d, k in zip(self._old_dirs(), ("music", "snd"))
               if self._upgrader and d.is_dir() and not L.inside(d, p)]
        self._cfg["base"] = str(p)
        self._cfg["extra"] = [[str(d), k] for d, k in old] if legacy != "move" else []
        save_cfg(self._cfg)
        self._base_pick = None
        self._apply_roots(scan=legacy != "move" or not old)
        if legacy == "move" and old:
            self._start_move([(d, k) for d, k in old], "ordenando lo que ya tenías")
        return {"ok": True, "base": nice(p)}

    def base_change(self, mode="keep"):
        """Opciones › cambiar carpeta: mode "move" (llevar lo que hay) o "keep" (dejarlo: se sigue viendo)."""
        new, old = self._base_pick, self._base()
        if not new or not old or self._moving or self._dl.busy:
            return {"ok": False, "msg": "esperá a que termine lo que se está bajando." if self._dl.busy else "elegí una carpeta."}
        if L.inside(new, old) or L.inside(old, new):
            return {"ok": False, "msg": "la carpeta nueva no puede estar adentro de la actual (ni al revés)."}
        try:
            for sub in (L.MUSIC, L.SOUNDS, L.LINK):
                (new / sub).mkdir(parents=True, exist_ok=True)
        except OSError:
            return {"ok": False, "msg": "no se puede usar esa carpeta. elegí otra."}
        self._base_pick = None
        self._cfg["base"] = str(new)
        ex = [x for x in (self._cfg.get("extra") or []) if isinstance(x, list)]
        if mode != "move":
            ex += [[str(old / L.MUSIC), "music"], [str(old / L.SOUNDS), "snd"], [str(old / L.LINK), "music"]]
        self._cfg["extra"] = ex
        save_cfg(self._cfg)
        self._apply_roots(scan=mode != "move")
        if mode == "move":
            self._start_move([(old / L.MUSIC, "music"), (old / L.SOUNDS, "snd"), (old / L.LINK, "link")],
                             "llevando tus archivos a la carpeta nueva", keep_place=old)
        return {"ok": True, "base": nice(new)}

    def _start_move(self, dirs, label, keep_place=None):
        """Muda (en segundo plano) los audios de esas carpetas a la carpeta YO-Tengo, ordenados.
        keep_place: carpeta YO-Tengo anterior: cada archivo conserva su lugar (artista, disco, tipo) y su origen."""
        self._moving = True

        def run():
            files = []
            for d, kind in dirs:
                if Path(d).is_dir():
                    files += [(f, kind) for f in self._lib._walk(d, skip=self._base())]
            n, ok, fail = len(files), 0, 0
            with self._lib.lock:
                by_path = {os.path.normcase(x["path"]): x for x in self._lib.items.values()}
            for k, (f, kind) in enumerate(files):
                self._js(self._main, "libMove", {"label": label, "k": k, "n": n})
                try:
                    old = by_path.get(os.path.normcase(os.path.abspath(f)))
                    if keep_place:
                        rel = Path(f).relative_to(keep_place)
                        dest = self._base() / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest = L.unique_path(dest.parent, dest.stem, dest.suffix.lstrip("."))
                        shutil.move(f, dest)
                        meta = {x: old[x] for x in ("title", "artist", "album", "genre", "type", "src", "lic", "own", "link", "dur")
                                if old and x in old}
                        self._lib.remove_path(f)
                        self._lib.add(dest, "snd" if kind == "snd" else "music", meta, keep_id=old["id"] if old else None)
                    else:
                        self._lib.remove_path(f)
                        self._lib.bring(f, "snd" if kind == "snd" else "music", "move", own=False)
                    ok += 1
                except Exception as e:
                    log("mudanza:", e)
                    fail += 1
            for d, _ in dirs:                  # carpetas que quedaron vacías
                for dp, _, _ in sorted(os.walk(d), key=lambda x: -len(x[0])) if Path(d).is_dir() else []:
                    try:
                        os.rmdir(dp)
                    except OSError:
                        pass
            self._moving = False
            self._lib.save()
            self._apply_roots()
            # si la ventana se estaba recargando, el aviso se muestra cuando vuelve (state)
            self._move_done = {"label": label, "done": True, "n": ok, "failed": fail, "id": time.time()}
            self._js(self._main, "libMove", self._move_done)
        threading.Thread(target=run, daemon=True).start()

    # -- biblioteca
    def lib_list(self, kind="music"):
        kind = "snd" if kind == "snd" else "music"
        genres = list(GENRES)
        items = self._lib.listing(kind)
        for x in items:
            if x["genre"] and x["genre"] not in genres and kind == "music":
                genres.append(x["genre"])
        return {"items": items, "types": L.S_TYPES, "genres": genres, "scanning": self._lib.scanning,
                "base": nice(self._base()) if self._base() else "", "moving": self._moving}

    def lib_edit(self, ids, data):
        """Cambia artista, disco, género o tipo de uno o varios archivos (de la página llegan sus números)."""
        if not isinstance(ids, list) or not isinstance(data, dict) or self._moving:
            return {"ok": False, "n": 0}
        link = data.get("link") is True
        data = {k: str(v) for k, v in data.items() if k in ("artist", "album", "genre", "type") and isinstance(v, str)}
        if link:
            data["link"] = True
        res = [self._lib.edit(str(i), data) for i in ids[:2000]]
        return {"ok": all(r == "ok" for r in res), "n": res.count("ok"), "busy": res.count("en uso"),
                "fail": res.count("error")}

    def lib_show(self, iid):
        """Abre el explorador con el archivo marcado (solo archivos de la biblioteca)."""
        x = self._lib.get(iid)
        if x and os.path.isfile(x["path"]) and any(L.inside(x["path"], r) for r in self._lib.roots()):
            subprocess.Popen(["explorer.exe", "/select,", os.path.abspath(x["path"])], creationflags=CREATE_NO_WINDOW)

    def _hold(self, paths):
        """Guarda la lista de archivos por sumar (las rutas no pasan por la página) y devuelve un resumen."""
        files = []
        for p in paths:
            try:
                p = Path(p)
                if p.is_dir():
                    files += [Path(f) for f in self._lib._walk(p)]
                elif p.is_file():
                    files.append(p)
            except OSError:
                continue
            if len(files) >= 2000:
                break
        files = [f for f in files if f.suffix.lower().lstrip(".") in L.ADD_EXT][:2000]
        if not files:
            self._pending = None
            return {"n": 0}
        self._pending = {"token": os.urandom(8).hex(), "paths": [str(f) for f in files]}
        snd = sum(1 for f in files if L.guess_type(f.stem, f.parent.name)) * 2 > len(files)
        return {"n": len(files), "token": self._pending["token"], "names": [f.name for f in files[:3]],
                "guess": "snd" if snd else "music"}

    def lib_add_pick(self):
        if not self._base():
            return {"n": 0}
        try:
            r = self._main.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True,
                                              file_types=("Audio (*.mp3;*.wav;*.flac;*.ogg;*.m4a;*.aiff;*.aif)",))
        except Exception:
            r = None
        return self._hold(list(r or []))

    def lib_add_drop(self):
        """Lo que se soltó sobre la ventana: las rutas las da Windows (ver harden_webview), no la página."""
        if not self._base():
            return {"n": 0}
        t0 = time.monotonic()
        while not self._dropped and time.monotonic() - t0 < 1.5:
            time.sleep(0.05)
        paths, self._dropped = self._dropped[:], []
        return self._hold(paths)

    def lib_add(self, token, kind, mode):
        """Suma los archivos pendientes: copiar o mover a la carpeta YO-Tengo, ordenados."""
        pend = self._pending
        if not pend or token != pend["token"] or self._moving or not self._base():
            return False
        self._pending = None
        kind, mode = ("snd" if kind == "snd" else "music"), ("move" if mode == "move" else "copy")
        self._originals = []
        self._moving = True

        def run():
            n, ok, same, fail, uncl = len(pend["paths"]), 0, 0, 0, 0
            for k, f in enumerate(pend["paths"]):
                self._js(self._main, "libMove", {"label": "sumando", "k": k, "n": n})
                if any(L.inside(f, r) for r in self._lib.roots()):
                    same += 1                  # ya está en tu biblioteca
                    continue
                try:
                    size = os.path.getsize(f)
                    iid, dest = self._lib.bring(f, kind, mode)
                    ok += 1
                    x = self._lib.get(iid)
                    if kind == "snd" and x and not x.get("type"):
                        uncl += 1
                    if mode == "copy":
                        self._originals.append((f, iid, size))   # por su número: si después se muda, se lo sigue
                except Exception as e:
                    log("sumar:", e)
                    fail += 1
            self._moving = False
            self._lib.save()
            self._js(self._main, "libMove", {"label": "sumando", "done": True, "n": ok, "failed": fail, "same": same,
                                              "kind": kind, "uncl": uncl, "copied": bool(self._originals)})
        threading.Thread(target=run, daemon=True).start()
        return True

    # -- carpetas vinculadas (2.1): se ven en la biblioteca donde están; la app no escribe, mueve ni renombra nada ahí.
    # Son las mismas "extra" que las carpetas viejas que se dejaron donde estaban.
    LINK_MAX = 20

    def _linked(self):
        with self._lib.lock:
            paths = [x["path"] for x in self._lib.items.values()]
        out = []
        for i, (p, k) in enumerate(self._lib.extra):
            out.append({"i": i, "path": nice(p), "kind": k, "n": sum(1 for q in paths if L.inside(q, p)),
                        "ok": os.path.isdir(p)})
        return out

    def lib_linked(self):
        return self._linked()

    def lib_link_pick(self, kind):
        """Elegir una carpeta tuya para ver en la biblioteca sin copiarla. kind: la pestaña (música o sonidos)."""
        b = self._base()
        if not b or self._moving:
            return {"ok": False, "msg": "esperá a que termine lo que se está haciendo."}
        if len(self._lib.extra) >= self.LINK_MAX:
            return {"ok": False, "msg": f"podés vincular hasta {self.LINK_MAX} carpetas."}
        try:
            r = self._main.create_file_dialog(webview.FileDialog.FOLDER, directory=str(music_dir()))
        except Exception:
            r = None
        if not r:
            return None
        p = Path(os.path.abspath(str(r[0] if isinstance(r, (list, tuple)) else r)))
        if not base_ok(p):
            return {"ok": False, "msg": "esa carpeta no se puede vincular: elegí una tuya."}
        if L.inside(p, b):
            return {"ok": False, "msg": "esa carpeta ya es parte de tu carpeta YO-Tengo."}
        if any(L.inside(p, q) or L.inside(q, p) for q, _ in self._lib.extra):
            return {"ok": False, "msg": "esa carpeta ya está vinculada (o está adentro de una vinculada)."}
        ex = [list(x) for x in self._lib.extra] + [[str(p), "snd" if kind == "snd" else "music"]]
        self._cfg["extra"] = ex
        save_cfg(self._cfg)
        self._apply_roots()                   # escanea y le da acceso a la ventana (la página se recarga)
        return {"ok": True, "path": nice(p), "linked": self._linked()}

    def lib_unlink(self, i):
        """Quitar una carpeta vinculada: deja de verse en la biblioteca. No se borra nada."""
        if self._moving or not isinstance(i, int) or not 0 <= i < len(self._lib.extra):
            return {"ok": False}
        ex = [list(x) for j, x in enumerate(self._lib.extra) if j != i]
        self._cfg["extra"] = ex
        save_cfg(self._cfg)
        self._apply_roots()
        return {"ok": True, "linked": self._linked()}

    def lib_trash(self):
        """"Borrar originales": manda a la Papelera solo lo que se acaba de sumar copiando, y solo si la copia
        está entera en la carpeta YO-Tengo."""
        todo, self._originals = self._originals, []
        ok = 0
        for src, iid, size in todo:
            x = self._lib.get(iid)
            if not x:
                continue
            dest = x["path"]
            try:
                if os.path.getsize(dest) == size == os.path.getsize(src) and L.inside(dest, self._base()) \
                        and not any(L.inside(src, r) for r in self._lib.roots()):
                    if recycle(src):
                        ok += 1
            except OSError:
                continue
        return {"n": ok, "of": len(todo)}

    # -- freesound: pasos guiados
    def fs_register(self):
        webbrowser.open("https://freesound.org/home/register/")

    def fs_copy(self, which):
        """Copia el texto fijo de un campo del formulario de Freesound."""
        text = FS_FORM.get(str(which))
        if not text:
            return False

        def put():
            from System.Windows.Forms import Clipboard
            Clipboard.SetText(text)
        try:
            on_ui(self._main, put)
        except Exception:
            return False
        return True

    @staticmethod
    def _clip_key():
        v = clip_text().strip()
        return v if FS_KEY.fullmatch(v) else None

    def fs_clip(self):
        """¿Hay una clave de Freesound en el portapapeles? Solo se lee con la tarjeta de conectar abierta;
        a la página van los últimos 4 caracteres, nunca la clave."""
        if self._cfg.get("fs_key"):
            return {}
        v = self._clip_key()
        if not v:
            return {}
        return {"kind": "key", "tail": v[-4:]} if len(v) >= 30 else {"kind": "id"}

    def fs_clip_connect(self):
        v = self._clip_key()
        if not v or len(v) < 30:
            return {"ok": False, "msg": "no encontré la clave en el portapapeles. copiala de nuevo."}
        return self.fs_connect(v)

    # -- actualizaciones de la app
    def _upd_state(self, banner=None):
        new = self._cfg.get("upd_new") if app_newer(self._cfg.get("upd_new")) else None
        ph = self._upd["phase"]
        if banner is None:                    # la franja: versión nueva no callada con "ahora no", o una descarga en curso o lista
            banner = bool(ph) or bool(new and new != self._cfg.get("upd_skip"))
        return {"cur": VERSION, "v": new, "phase": ph, "p": self._upd["p"],
                "auto": self._cfg.get("upd_auto", True), "banner": banner}

    def _upd_push(self, banner=None):
        self._js(self._main, "upd", self._upd_state(banner))

    def _upd_ready_file(self):
        """El instalador ya bajado y comprobado, si sigue ahí y es de una versión más nueva."""
        r = self._cfg.get("upd_file")
        if isinstance(r, dict) and app_newer(r.get("v")):
            f = UPD_DIR / f"YoTengo-Setup-{r['v']}.exe"
            if f.is_file():
                return f, r
        return None, None

    def _upd_boot(self):
        """Al abrir: limpia lo de una actualización ya instalada, ofrece la que quedó bajada
        y, una vez por día (si "avisarme" está prendido), busca una versión nueva."""
        f, r = self._upd_ready_file()
        if f:
            self._upd["phase"] = "ready"
            self._cfg["upd_new"] = r["v"]
            self._upd_push()
            return
        if self._cfg.pop("upd_file", None) is not None or not app_newer(self._cfg.get("upd_new")):
            self._cfg.pop("upd_new", None)
            save_cfg(self._cfg)
        def clean():                          # el instalador que reabrió la app ya terminó; no se toca una descarga en curso
            time.sleep(30)
            if self._upd["phase"] is None and self._mod["phase"] is None and not self._quitting:
                shutil.rmtree(UPD_DIR, ignore_errors=True)
        threading.Thread(target=clean, daemon=True).start()
        today = time.strftime("%Y-%m-%d")
        if self._cfg.get("upd_auto", True) and self._cfg.get("upd_day") != today:
            try:
                v = app_latest()
            except Exception:
                v = None                      # sin internet: se intenta al abrir de nuevo
            else:
                self._cfg["upd_day"] = today
                self._cfg["upd_new"] = v if app_newer(v) else None
                save_cfg(self._cfg)
        self._upd_push()

    def upd_check(self):
        """Botón "buscar" de opciones: busca ahora, aunque ya se haya buscado hoy."""
        if self._upd["phase"] in ("get", "ready"):
            return {**self._upd_state(True), "msg": ""}
        try:
            v = app_latest()
        except Exception:
            return {**self._upd_state(), "msg": "no se pudo buscar. probá más tarde."}
        self._cfg["upd_day"] = time.strftime("%Y-%m-%d")
        self._cfg["upd_new"] = v if app_newer(v) else None
        self._cfg.pop("upd_skip", None)       # quien busca a propósito quiere verla, aunque antes dijo "ahora no"
        save_cfg(self._cfg)
        new = self._cfg["upd_new"]
        return {**self._upd_state(bool(new)), "msg": f"versión nueva: {new}" if new else f"ya tenés la última versión ({VERSION})."}

    def upd_get(self):
        v = self._cfg.get("upd_new")
        if self._upd["phase"] == "get" or not app_newer(v):
            return self._upd_state()
        self._upd.update(phase="get", p=0)
        self._upd_stop = False

        def progress(size, total):
            p = int(size * 100 / total) if total else 0
            if p != self._upd["p"]:
                self._upd["p"] = p
                self._upd_push(True)

        def work():
            try:
                f, sha = app_fetch(v, progress, lambda: self._upd_stop or self._quitting)
            except UpdCancel:
                self._upd.update(phase=None, p=0)
                self._upd_push(True)
                return
            except Exception as e:
                log("no se pudo bajar la actualización:", e)
                self._upd.update(phase="fail", p=0)
                self._upd_push(True)
                return
            self._cfg["upd_file"] = {"v": v, "sha": sha}
            save_cfg(self._cfg)
            self._upd.update(phase="ready", p=100)
            self._upd_push(True)

        threading.Thread(target=work, daemon=True).start()
        return self._upd_state(True)

    def upd_cancel(self):
        self._upd_stop = True
        if self._upd["phase"] == "fail":
            self._upd.update(phase=None, p=0)
        return self._upd_state(False)

    def upd_skip(self):
        """"ahora no": la franja no vuelve hasta la versión siguiente (en opciones sigue disponible)."""
        if self._cfg.get("upd_new"):
            self._cfg["upd_skip"] = self._cfg["upd_new"]
            save_cfg(self._cfg)
        return self._upd_state(False)

    def upd_page(self):
        v = self._cfg.get("upd_new")
        webbrowser.open(f"{APP_PAGE}/tag/v{v}" if app_newer(v) else APP_PAGE)

    def upd_install(self):
        """Cierra la app y corre el instalador ya comprobado: solo la barra de progreso, y reabre la app."""
        if self._dl.busy or self._moving or self._mod["phase"] in ("get", "wait", "install"):
            return {"ok": False, "msg": "esperá a que termine lo que se está haciendo."}
        f, r = self._upd_ready_file()
        try:
            if not f:
                raise ValueError("falta")
            run_setup(f, r.get("sha"))
        except Exception as e:
            log("no se pudo instalar la actualización:", e)
            self._cfg.pop("upd_file", None)
            save_cfg(self._cfg)
            self._upd.update(phase="fail", p=0)
            return {"ok": False, "msg": "no se pudo actualizar."}
        threading.Timer(0.3, self._quit).start()
        return {"ok": True}

    # -- módulos (2.2)
    def _mod_list(self):
        """Los módulos prendidos, en el orden de las pestañas; los que no estaban en la lista van al final."""
        o = self._cfg.get("mod_order")
        o = [k for k in o if isinstance(k, str) and k in MODS] if isinstance(o, list) else []
        return [k for k in dict.fromkeys([*o, *MODS]) if k in self._mods]

    def _mod_order_save(self):
        self._cfg["mod_order"] = self._mod_list()
        save_cfg(self._cfg)

    def _mod_state(self, msg=None):
        return {"ok": msg is None, "msg": msg or "", "mods": self._mod_list(), "mod": dict(self._mod)}

    def _mod_push(self, **kw):
        self._mod.update(kw)
        self._js(self._main, "mod", dict(self._mod))

    def _mod_set(self, mods):
        try:
            mods_write(mods)
        except OSError:
            return self._mod_state("no se pudo guardar el cambio.")
        self._mods = set(mods)
        self._mod_order_save()
        self._js(self._bub, "link", "link" in self._mods)
        return self._mod_state()

    def mod_add(self, k):
        """Botón "+": música y sonidos aparecen al instante; link, si faltan sus programas, se baja y se instala."""
        k = str(k or "")
        if k not in MODS or k in self._mods:
            return self._mod_state()
        if k != "link" or link_files():
            return self._mod_set(self._mods | {k})
        if self._mod["phase"] in ("get", "wait", "install"):
            return self._mod_state()
        if self._upd["phase"] == "get":
            return self._mod_state("esperá a que termine de bajar la actualización.")
        self._mod_stop = False
        self._mod.update(phase="get", p=0)
        threading.Thread(target=self._mod_get, daemon=True).start()
        return self._mod_state()

    def _mod_get(self):
        def stop():
            return self._mod_stop or self._quitting

        def progress(size, total):
            p = int(size * 100 / total) if total else 0
            if p != self._mod["p"]:
                self._mod_push(p=p)
        try:
            f, sha = app_fetch(VERSION, progress, stop, LINK_SETUP)
            while self._dl.busy or self._moving:      # no se corta una descarga ni una mudanza en curso
                if self._mod["phase"] != "wait":
                    self._mod_push(phase="wait", p=100)
                time.sleep(0.3)
                if stop():
                    raise UpdCancel()
            if stop():
                raise UpdCancel()
            self._mod_push(phase="install", p=100)
            self._cfg["mod_open"] = "link"
            save_cfg(self._cfg)
            run_setup(f, sha)
        except UpdCancel:
            self._mod_push(phase=None, p=0)
            return
        except Exception as e:
            log("no se pudo sumar link:", e)
            if self._cfg.pop("mod_open", None):
                save_cfg(self._cfg)
            self._mod_push(phase="fail", p=0)
            return
        threading.Timer(0.3, self._quit).start()

    def mod_order(self, order):
        """El orden de las pestañas, al arrastrarlas. La app abre en la primera."""
        if isinstance(order, list) and all(isinstance(k, str) for k in order) and set(order) == self._mods \
                and len(order) == len(self._mods):
            self._cfg["mod_order"] = list(order)
            save_cfg(self._cfg)
        return self._mod_state()

    def mod_cancel(self):
        self._mod_stop = True
        if self._mod["phase"] == "fail":
            self._mod.update(phase=None, p=0)
        return self._mod_state()

    def mod_remove(self, k):
        """Saca un módulo (la × al editar las pestañas). Los archivos y la biblioteca no se tocan; siempre queda uno."""
        k = str(k or "")
        if k not in self._mods:
            return self._mod_state()
        if len(self._mods) < 2:
            return self._mod_state("tiene que quedar al menos un módulo.")
        if self._dl.busy or self._moving:
            return self._mod_state("esperá a que termine lo que se está haciendo.")
        if k == "link" and FROZEN and not link_clean():      # en desarrollo no se borra bin\ del proyecto
            return self._mod_state("link se está usando. probá de nuevo en un momento.")
        return self._mod_set(self._mods - {k})

    def update(self):
        if "link" not in self._mods:
            return {"ok": False, "msg": "el módulo link no está instalado."}
        if self._dl.busy:
            return {"ok": False, "msg": "esperá a que termine la descarga."}
        return update_ytdlp()

    def close(self):
        self._quit()

    def _quit(self):
        if self._quitting:
            return
        self._on_closing()
        try:
            self._main.destroy()
        except Exception:
            pass

    def _on_closing(self):
        self._quitting = True
        self._dl.kill()
        try:
            if self._bub:
                self._bub.destroy()
        except Exception:
            pass

    # -- burbuja
    # La ventana de la burbuja tiene siempre el tamaño desplegado: lo que crece es solo el dibujo.
    # Una región de Windows limita la parte que recibe clics (cerrada: el círculo; abierta: todo).
    def _bub_target(self, hm):
        """Centro y diámetro (px de pantalla) del círculo donde va a aparecer la burbuja (como en _show_bubble)."""
        s = dpi_scale(hm)
        size = round(B_SMALL * s)
        if self._bub_ready.is_set():
            r = win_rect(hwnd_of(self._bub))
            size = r.bottom - r.top or size
        pos = self._cfg.get("bubble")
        if pos:
            x, y = self._snap(int(pos["x"]), int(pos["y"]), size, s, edge=False)
        else:
            wa = work_area(user32.MonitorFromPoint(wintypes.POINT(0, 0), 1))
            x, y = wa.right - size + round(B_EDGE * s), wa.bottom - size + round(B_EDGE * s)
        return x + size // 2, y + size // 2, round(B_CIRCLE * s)

    def _set_min(self, w, h):
        """Tamaño mínimo de Windows Forms (para poder achicarla hasta el círculo y después devolverlo)."""
        def f():
            from System.Drawing import Size
            self._main.native.MinimumSize = Size(w, h)
        try:
            on_ui(self._main, f)
        except Exception as e:
            log("tamaño mínimo:", e)

    def _shrink(self):
        """2.1: la ventana se achica y viaja hasta donde aparece la burbuja. El contenido se apaga antes:
        lo que viaja es solo el vidrio. Minimizada (barra de tareas) no se anima."""
        hm = hwnd_of(self._main)
        if not hm or user32.IsIconic(hm) or not user32.IsWindowVisible(hm):
            return
        anim = wintypes.BOOL(True)                                   # Windows con las animaciones apagadas: sin viaje
        user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(anim), 0)
        if not anim.value:
            return
        r = win_rect(hm)
        x0, y0, w0, h0 = r.left, r.top, r.right - r.left, r.bottom - r.top
        try:
            m = self._main.native.MinimumSize
            self._before = (x0, y0, w0, h0, m.Width, m.Height)
        except Exception:
            self._before = (x0, y0, w0, h0, 0, 0)
        cx, cy, d = self._bub_target(hm)
        self._js(self._main, "shrink", True)
        self._set_min(1, 1)
        time.sleep(0.13)
        dur, t0, flags = 0.32, time.monotonic(), SWP_NOZORDER | SWP_NOACTIVATE
        while True:
            p = min(1.0, (time.monotonic() - t0) / dur)
            e = 1 - (1 - p) ** 3
            w, h = round(w0 + (d - w0) * e), round(h0 + (d - h0) * e)
            x, y = round(x0 + (cx - d / 2 - x0) * e), round(y0 + (cy - d / 2 - y0) * e)
            user32.SetWindowPos(hm, None, x, y, w, h, flags)
            if p >= 1:
                break
            time.sleep(0.012)

    def _unshrink(self):
        """Devuelve la ventana a su tamaño (antes de ubicarla junto a la burbuja) y prende el contenido."""
        b, self._before = getattr(self, "_before", None), None
        if b:
            hm = hwnd_of(self._main)
            if hm:
                user32.SetWindowPos(hm, None, b[0], b[1], b[2], b[3], SWP_NOZORDER | SWP_NOACTIVATE)
            if b[4] or b[5]:
                self._set_min(b[4], b[5])
        self._js(self._main, "shrink", False)

    def to_bubble(self):
        if not self._accepted() or not self._base():
            return False
        self._mode = "bubble"
        self._shrink()
        if self._bub is None:
            bw, bh = form_size(B_WIDE, B_SMALL)
            self._bub = webview.create_window(
                "YO-Tengo · burbuja", url=str(UI / "bubble.html"), js_api=BubbleApi(self),
                width=bw, height=bh, min_size=(B_SMALL // 2, B_SMALL // 2),
                frameless=True, transparent=True, easy_drag=False,
                focus=False, resizable=False, on_top=False, shadow=False)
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
        return True

    def _on_bub_loaded(self):
        hw = hwnd_of(self._bub)
        user32.ShowWindow(hw, 0)
        ex = user32.GetWindowLongPtrW(hw, -20)
        user32.SetWindowLongPtrW(hw, -20, (ex | 0x80 | 0x08000000) & ~0x40000)  # tool window, sin foco, fuera de la barra
        self._bub_ready.set()
        self._sync_bubble()
        if self._mode == "bubble":
            self._show_bubble()
            self._js(self._bub, "hello")

    def _sync_bubble(self):
        self._js(self._bub, "theme", "dark" if self._dark() else "light")
        self._js(self._bub, "link", "link" in self._mods)
        self._js(self._bub, "music", self._music)
        self._js(self._bub, "ring", self._ring)

    def _show_bubble(self):
        hw = hwnd_of(self._bub)
        r, s = win_rect(hw), dpi_scale(hw)
        size = r.bottom - r.top
        pos = self._cfg.get("bubble")
        if pos:
            x, y = self._snap(int(pos["x"]), int(pos["y"]), size, s, edge=False)
        else:
            wa = work_area(user32.MonitorFromPoint(wintypes.POINT(0, 0), 1))
            x, y = wa.right - size + round(B_EDGE * s), wa.bottom - size + round(B_EDGE * s)
        self._place(x, y)
        user32.ShowWindow(hw, 4)  # SW_SHOWNOACTIVATE
        z = HWND_TOPMOST if self._cfg.get("pin", True) else HWND_BOTTOM      # 2.1: el pin fija también la burbuja
        user32.SetWindowPos(hw, z, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    @staticmethod
    def _snap(x, y, size, s, edge=True):
        """Mantiene la burbuja dentro de la pantalla; con edge, la pega al borde más cercano.
        El cuadrado de la burbuja tiene margen transparente: puede salirse un poco del área."""
        pt = wintypes.POINT(x + size // 2, y + size // 2)
        wa = work_area(user32.MonitorFromPoint(pt, 2))
        out = round(B_EDGE * s)
        lo_x, hi_x, lo_y, hi_y = wa.left - out, wa.right - size + out, wa.top - out, wa.bottom - size + out
        x, y = min(max(x, lo_x), hi_x), min(max(y, lo_y), hi_y)
        if edge:
            d = {"l": x - lo_x, "r": hi_x - x, "t": y - lo_y, "b": hi_y - y}
            side = min(d, key=d.get)
            if side == "l":
                x = lo_x
            elif side == "r":
                x = hi_x
            elif side == "t":
                y = lo_y
            else:
                y = hi_y
        return x, y

    def _place(self, x, y):
        """Ubica la burbuja con el círculo en (x, y) y elige el lado hacia donde se despliega."""
        hw = hwnd_of(self._bub)
        r = win_rect(hw)
        wide, size = r.right - r.left, r.bottom - r.top
        wa = work_area(user32.MonitorFromPoint(wintypes.POINT(x + size // 2, y + size // 2), 2))
        self._dir = "l" if x + wide > wa.right else "r"
        wx = x if self._dir == "r" else x + size - wide
        user32.SetWindowPos(hw, None, wx, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
        self.bub_open(False)
        self._js(self._bub, "side", self._dir)

    def bub_open(self, on):
        """Región de clics: todo el ancho si está desplegada, solo el círculo si está cerrada."""
        hw = hwnd_of(self._bub)
        if not hw:
            return
        r = win_rect(hw)
        w, h = r.right - r.left, r.bottom - r.top
        x0, x1 = (0, w) if on else ((w - h, w) if self._dir == "l" else (0, h))
        rgn = gdi32.CreateRectRgn(x0, 0, x1, h)
        on_ui(self._bub, lambda: user32.SetWindowRgn(hw, rgn, True))

    def bub_inside(self):
        """¿El puntero está sobre la burbuja? (al cambiar la región, el navegador puede creer que salió)"""
        hw = hwnd_of(self._bub)
        if not hw:
            return False
        pt, r = wintypes.POINT(), win_rect(hw)
        user32.GetCursorPos(ctypes.byref(pt))
        return r.left <= pt.x < r.right and r.top <= pt.y < r.bottom

    def to_window(self, url=None):
        self._mode = "window"
        self._unshrink()
        if self._bub_ready.is_set():
            hb = hwnd_of(self._bub)
            self._anchor(hb)
            user32.ShowWindow(hb, 0)
            self._from_bub = True
        self._main.show()
        self._apply_pin()
        hm = hwnd_of(self._main)
        if hm:
            if user32.IsIconic(hm):
                user32.ShowWindow(hm, 9)      # SW_RESTORE: no queda minimizada en la barra de tareas
            user32.SetForegroundWindow(hm)
        if url and yt_id(url):
            self._js(self._main, "load", yt_url(yt_id(url)))

    def _anchor(self, hb):
        """Ubica la ventana pegada a la burbuja, hacia el lado donde hay lugar."""
        hm = hwnd_of(self._main)
        if not hm or not hb:
            return
        b, m, s = win_rect(hb), win_rect(hm), dpi_scale(hb)
        size = b.bottom - b.top
        cx0 = b.right - size if self._dir == "l" else b.left          # cuadrado del círculo
        c = round(B_MARGIN * s)
        left, top, right, bottom = cx0 + c, b.top + c, cx0 + size - c, b.bottom - c
        w, h = m.right - m.left, m.bottom - m.top
        wa = work_area(user32.MonitorFromPoint(wintypes.POINT((left + right) // 2, (top + bottom) // 2), 2))
        cx, cy = (left + right) / 2, (top + bottom) / 2
        third = (wa.right - wa.left) / 3
        x = left if cx < wa.left + third else right - w                  # a la izquierda → se abre a la derecha
        y = top if cy < wa.top + (wa.bottom - wa.top) / 3 else bottom - h  # arriba → se abre hacia abajo
        x = min(max(x, wa.left), wa.right - w)
        y = min(max(y, wa.top), wa.bottom - h)
        user32.SetWindowPos(hm, None, int(x), int(y), 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)

    def bub_press(self, url=None):
        """Se apretó el círculo: si el mouse se mueve, la burbuja lo sigue y al soltar se pega al borde;
        si se suelta sin mover, es un clic y abre la ventana."""
        hw = hwnd_of(self._bub)
        if not hw or self._mode != "bubble":
            return None
        vk = 0x02 if user32.GetSystemMetrics(23) else 0x01      # botones invertidos
        start, r = wintypes.POINT(), win_rect(hw)
        user32.GetCursorPos(ctypes.byref(start))
        s = dpi_scale(hw)
        size = r.bottom - r.top
        off_x, off_y = start.x - r.left, start.y - r.top
        thr, moved, pt = 5 * s, False, wintypes.POINT()
        t0 = time.monotonic()
        while user32.GetAsyncKeyState(vk) & 0x8000 and time.monotonic() - t0 < 120:
            user32.GetCursorPos(ctypes.byref(pt))
            if not moved and abs(pt.x - start.x) + abs(pt.y - start.y) > thr:
                moved = True
                self.bub_open(False)
                self._js(self._bub, "drag", True)
            if moved:
                user32.SetWindowPos(hw, None, pt.x - off_x, pt.y - off_y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
            time.sleep(0.012)
        if not moved:
            self.to_window(url)
            return "click"
        r = win_rect(hw)
        x = r.right - size if self._dir == "l" else r.left
        x, y = self._snap(x, r.top, size, s)
        self._cfg["bubble"] = {"x": x, "y": y}
        save_cfg(self._cfg)
        self._place(x, y)
        self._js(self._bub, "drag", False)
        return "drag"

    def bub_music(self, cmd):
        if cmd in ("toggle", "next", "prev", "fav"):
            self._js(self._main, "music", cmd)

    def paste(self):
        vid = yt_id(clip_text())
        if vid:
            self._last_clip = vid
            return yt_url(vid)
        return None

    def bub_download(self, job):
        if isinstance(job, dict):
            job = {k: v for k, v in job.items() if k in ("id", "duration")}
        job = self._job(job)
        if not job or job == "nada" or job.get("source") != "yt":
            return False
        return self._dl.start(job, self._emit(self._bub))

    def _watch(self):
        """Mantiene la burbuja debajo de las ventanas (arriba solo si estás en el escritorio)
        y mira si copiaste un link de YouTube."""
        topmost, seq = False, None
        while not self._quitting:
            time.sleep(0.4)
            if self._mode != "bubble" or not self._bub_ready.is_set():
                continue
            hw = hwnd_of(self._bub)
            if not hw:
                continue
            fg = user32.GetForegroundWindow()
            on_desktop = bool(fg) and class_name(fg) in ("WorkerW", "Progman")
            flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
            if self._cfg.get("pin", True):            # pin: la burbuja también queda encima de las ventanas
                user32.SetWindowPos(hw, HWND_TOPMOST, 0, 0, 0, 0, flags)
                topmost = True
            elif on_desktop:
                if not topmost:
                    user32.SetWindowPos(hw, HWND_TOPMOST, 0, 0, 0, 0, flags)
                    topmost = True
            else:
                if topmost:
                    user32.SetWindowPos(hw, HWND_NOTOPMOST, 0, 0, 0, 0, flags)
                    topmost = False
                user32.SetWindowPos(hw, HWND_BOTTOM, 0, 0, 0, 0, flags)
            now = user32.GetClipboardSequenceNumber()
            if "link" not in self._mods:              # sin link, el portapapeles no se mira
                seq = now
            elif now != seq:
                seq = now
                vid = yt_id(clip_text())
                if vid and vid != self._last_clip and not self._dl.busy:
                    self._last_clip = vid
                    self._js(self._bub, "clip", yt_url(vid))


class BubbleApi:
    """API de la burbuja: solo lo que la burbuja usa."""

    def __init__(self, api):
        self._api = api

    def info(self, url):
        return self._api.info(url)

    def paste(self):
        return self._api.paste()

    def bub_download(self, job):
        return self._api.bub_download(job)

    def open_folder(self):
        return self._api.open_folder("link")

    def bub_open(self, on):
        return self._api.bub_open(bool(on))

    def bub_inside(self):
        return self._api.bub_inside()

    def bub_press(self, url=None):
        return self._api.bub_press(url)

    def bub_music(self, cmd):
        return self._api.bub_music(cmd)


PYWEBVIEW_CALLS = {"pywebviewMoveWindow", "pywebviewEventHandler", "pywebviewAsyncCallback",
                   "pywebviewStateUpdate", "pywebviewStateDelete"}


def keep_on_screen(win, x, y):
    """Arrastrar la ventana: queda adentro del área visible del monitor donde está el mouse
    (se puede pasar a otro monitor, pero no salirse por ningún borde). x, y en píxeles lógicos, como los da pywebview."""
    try:
        h = hwnd_of(win)
        sc = dpi_scale(h)
        r = win_rect(h)
        w, ht = r.right - r.left, r.bottom - r.top
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        wa = work_area(user32.MonitorFromPoint(pt, 2))      # MONITOR_DEFAULTTONEAREST
        px = min(max(int(x * sc), wa.left), wa.right - w)
        py = min(max(int(y * sc), wa.top), wa.bottom - ht)
        return px / sc, py / sc
    except Exception:
        return x, y


def harden_webview(allowed, on_core=None, on_files=None, on_move=None):
    """Cierra el puente entre las páginas y Python (pywebview 6.2 no lo hace solo):
    - solo se aceptan mensajes de las páginas propias de la app (servidor local);
    - solo se pueden llamar los nombres exactos de la lista de cada ventana;
    - las ventanas no pueden navegar a otra página ni abrir ventanas nuevas."""
    import webview.http as wvhttp
    from webview.platforms import edgechromium as edge

    def own(uri):
        srv = wvhttp.global_server
        return bool(srv and srv.address) and str(uri).startswith(srv.address)

    call = edge.js_bridge_call

    def guarded_call(window, func_name, param, value_id):
        if func_name == "pywebviewMoveWindow" and on_move:
            try:
                param = list(on_move(window, *param))
            except Exception:
                pass
        if func_name in PYWEBVIEW_CALLS or func_name in allowed(window):
            return call(window, func_name, param, value_id)
        log("llamada rechazada:", func_name)

    notify = edge.EdgeChrome.on_script_notify

    def guarded_notify(self, sender, args):
        try:
            src = str(args.Source)
        except Exception:
            return
        if not own(src):
            log("mensaje rechazado de", src)
            return
        try:
            if on_files and args.get_WebMessageAsJson() == '"YTSumar"':
                # archivos soltados sobre la ventana: la ruta la da Windows (la página solo pasa los objetos)
                extra = args.get_AdditionalObjects()
                paths = [str(f.Path) for f in list(extra or []) if "CoreWebView2File" in str(type(f))]
                on_files(self.pywebview_window, paths)
                return
        except Exception as e:
            log("soltar:", e)
            return
        return notify(self, sender, args)

    nav = edge.EdgeChrome.on_navigation_start

    def guarded_nav(self, sender, args):
        uri = str(args.Uri)
        log("navegación:", uri)
        if not own(uri) and uri != "about:blank":
            args.Cancel = True
            log("navegación cancelada:", uri)
            return
        return nav(self, sender, args)

    def no_new_window(self, sender, args):
        args.set_Handled(True)
        log("ventana nueva bloqueada:", str(args.get_Uri()))

    ready = edge.EdgeChrome.on_webview_ready

    def guarded_ready(self, sender, args):
        ready(self, sender, args)
        if on_core:
            try:
                on_core(self.pywebview_window, sender.CoreWebView2)
            except Exception as e:
                log("biblioteca:", e)
        try:
            def frame_nav(s, a):
                if not own(a.Uri):
                    a.Cancel = True
            sender.CoreWebView2.FrameNavigationStarting += frame_nav
        except Exception:
            pass

    edge.js_bridge_call = guarded_call
    edge.EdgeChrome.on_script_notify = guarded_notify
    edge.EdgeChrome.on_navigation_start = guarded_nav
    edge.EdgeChrome.on_new_window_request = no_new_window
    edge.EdgeChrome.on_webview_ready = guarded_ready


def already_running():
    kernel32.CreateMutexW(None, False, "Local\\YoTengo.SingleInstance" + ("" if FROZEN else ".dev"))
    if ctypes.get_last_error() != 183:  # ERROR_ALREADY_EXISTS
        return False
    h = user32.FindWindowW(None, APP_NAME)
    if h:
        user32.ShowWindow(h, 9)  # SW_RESTORE
        user32.SetForegroundWindow(h)
    return True


def main():
    if already_running():
        return
    threading.Thread(target=check_ytdlp, daemon=True).start()
    api = Api()
    webview.settings["ALLOW_FILE_URLS"] = False
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    harden_webview(lambda w: MAIN_CALLS if w is api._main else BUB_CALLS if w is api._bub else set(),
                   on_core=lambda w, core: api._on_core(core) if w is api._main else None,
                   on_files=lambda w, paths: api._dropped.extend(paths[:2000]) if w is api._main else None,
                   on_move=lambda w, x, y: keep_on_screen(w, x, y) if w is api._main else (x, y))
    sc = (user32.GetDpiForSystem() or 96) / 96
    wa = work_area(user32.MonitorFromPoint(wintypes.POINT(0, 0), 1))
    size = api._cfg.get("size")
    try:
        sw, sh = int(size[0]), int(size[1])
    except Exception:
        sw, sh = WIN_W, WIN_H
    sw = min(max(sw, WIN_MIN[0]), WIN_MAX[0], int((wa.right - wa.left) / sc))
    sh = min(max(sh, WIN_MIN[1]), WIN_MAX[1], int((wa.bottom - wa.top) / sc))
    ww, wh = form_size(sw, sh)
    wx = (wa.left + (wa.right - wa.left - sw * sc) / 2) / sc
    wy = (wa.top + (wa.bottom - wa.top - sh * sc) / 2) / sc
    win = webview.create_window(APP_NAME, url=str(UI / "window.html"), js_api=api, width=ww, height=wh, x=wx, y=wy,
                                frameless=True, transparent=True, easy_drag=False, resizable=False,
                                background_color="#0e0e10")
    api._main = win
    win.events.loaded += api._on_main_loaded
    win.events.closing += api._on_closing
    try:
        webview.start(gui="edgechromium", private_mode=True)
    except Exception:
        user32.MessageBoxW(None, "YO-Tengo necesita Microsoft Edge WebView2, que viene con Windows 10 y 11.\n"
                                 "Si falta, instalalo desde microsoft.com (WebView2 Runtime) y volvé a abrir la app.",
                           APP_NAME, 0x10)


if __name__ == "__main__":
    main()
