# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la versión de Mac, para correr en GitHub Actions (nadie del proyecto tiene una Mac a mano).

    YOTENGO_PRUEBA=codigo   sin ventana: programas de ayuda, conversión, portapapeles, llavero, papelera,
                            carpetas y el servidor de la biblioteca.
    YOTENGO_PRUEBA=ventana  abre la app de verdad, saca fotos de la ventana, toca un botón, prueba que
                            se escuche un archivo de la biblioteca (y de una carpeta vinculada), el pin
                            puesto al abrir, la burbuja (Esc, el mouse encima, un link copiado, volver),
                            el recorrido y que la página no pueda irse a otro sitio.
    YOTENGO_PRUEBA=cerrar   abre la app en otro proceso, la cierra con el botón (y con ⌘Q) y mira que el
                            programa termine de verdad.
    YOTENGO_PRUEBA=primera  como la primera vez: la bienvenida entera, con clics de mouse de verdad.

YOTENGO_PRUEBA_SALIDA: carpeta donde quedan resultados.json y las fotos. Devuelve 0 si todo lo esencial anduvo."""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import types
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import plataforma_mac as P

M, L = P.M, P.L


class Resultados:
    def __init__(self, salida):
        self.salida = salida
        self.items = []

    def check(self, nombre, fn, esencial=True):
        t0 = time.monotonic()
        try:
            r = fn()
            ok, det = (r if isinstance(r, tuple) else (bool(r), ""))
        except Exception:
            ok, det = False, traceback.format_exc(limit=4)
        self.items.append({"prueba": nombre, "ok": ok, "esencial": esencial, "detalle": str(det)[:2000],
                           "seg": round(time.monotonic() - t0, 2)})
        print(f"[{'ok' if ok else 'FALLA' if esencial else 'aviso'}] {nombre} {str(det)[:300]}", flush=True)
        return ok

    def cerrar(self):
        (self.salida / "resultados.json").write_text(json.dumps(self.items, ensure_ascii=False, indent=1), encoding="utf-8")
        malas = [x["prueba"] for x in self.items if x["esencial"] and not x["ok"]]
        print("RESULTADO:", "todo bien" if not malas else "fallaron: " + ", ".join(malas), flush=True)
        return 1 if malas else 0


def correr(modo):
    salida = Path(os.environ.get("YOTENGO_PRUEBA_SALIDA") or tempfile.mkdtemp(prefix="yotengo-prueba-"))
    salida.mkdir(parents=True, exist_ok=True)
    r = Resultados(salida)
    if modo.startswith("cerrar-"):
        return cerrar_hijo(modo[7:], salida)
    if modo not in ("codigo", "ventana", "cerrar", "primera"):
        print("modo desconocido:", modo)
        return 2
    pantalla(salida / "pantalla-antes.png")
    {"codigo": prueba_codigo, "ventana": prueba_ventana, "cerrar": prueba_cerrar, "primera": prueba_primera}[modo](r)
    time.sleep(2)
    pantalla(salida / "pantalla-despues.png")       # si macOS pidió algún permiso, el aviso queda a la vista
    return r.cerrar()


def pantalla(ruta):
    try:
        subprocess.run(["/usr/sbin/screencapture", "-x", str(ruta)], timeout=20)
    except Exception:
        pass


# ---------------------------------------------------------------- sin ventana
def _ff(args, timeout=120):
    rc, out, err = M.ff_run(M.FFMPEG, args, None, timeout)
    return rc, out + err


def sine(dest, seg=3):
    rc, out = _ff(["-nostdin", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={seg}", "-c:a", "pcm_s16le", str(dest)])
    if rc != 0:
        raise RuntimeError(out[-800:])
    return dest


def prueba_codigo(r):
    tmp = Path(tempfile.mkdtemp(prefix="yotengo-"))

    def win32_apagado():
        try:
            M.user32.GetForegroundWindow()
        except OSError as e:
            return True, str(e)
        return False, "las funciones de Windows siguen respondiendo"
    r.check("lo de Windows queda apagado", win32_apagado)
    r.check("rutas", lambda: (True, json.dumps({k: str(getattr(M, k)) for k in
                                                ("BIN", "YTDLP", "FFMPEG", "DENO", "CFG_FILE", "UI", "LICENSE_FILE")})))
    r.check("ui y licencia", lambda: (M.UI / "window.html").is_file() and M.LICENSE_FILE.is_file())
    P.preparar_bin()

    def ytdlp():
        v = M.ytdlp_version()
        return bool(re.fullmatch(r"\d{4}\.\d{2}\.\d{2}(\.\d+)?", v)), v
    r.check("yt-dlp arranca", ytdlp)

    def ffmpeg():
        rc, out = _ff(["-version"])
        conf = next((ln for ln in out.splitlines() if ln.startswith("configuration:")), "")
        return rc == 0 and "--enable-gpl" not in conf and "--enable-nonfree" not in conf, out.splitlines()[0] + " | " + conf
    r.check("ffmpeg arranca y es LGPL", ffmpeg)
    r.check("ffmpeg tiene mp3 (lame)", lambda: "libmp3lame" in _ff(["-encoders"])[1])
    r.check("ffmpeg tiene https", lambda: re.search(r"^\s*https\s*$", _ff(["-protocols"])[1], re.M) is not None)
    r.check("ffprobe arranca", lambda: M.ff_run(M.FFPROBE, ["-version"], None, 30)[0] == 0)

    def deno():
        p = subprocess.run([str(M.DENO), "--version"], capture_output=True, timeout=60, env=P.child_env())
        return p.returncode == 0, p.stdout.decode("utf-8", "replace").splitlines()[:1]
    r.check("deno arranca", deno)

    def convertir():
        wav = sine(tmp / "sine.wav")
        dest = tmp / "Prueba ñandú.mp3"
        owner = types.SimpleNamespace(proc=None)
        if not M.convert(wav, dest, "mp3", True, owner):
            return False, "convert devolvió False"
        M.tag_file(dest, {"title": "Canción ñandú", "artist": "Ni_cO"}, None, owner)
        info = M.probe(dest)
        return abs(info.get("dur", 0) - 3) < 0.3 and info.get("title") == "Canción ñandú", info
    r.check("convertir a mp3 normalizado y etiquetar", convertir)

    def carpetas():
        h = Path.home()
        casos = {"nice": M.nice(h / "Music" / "YO-Tengo"), "raiz": M.base_ok("/"), "biblioteca": M.base_ok(h / "Library" / "x"),
                 "sistema": M.base_ok("/System/x"), "volumen": M.base_ok("/Volumes/Disco"), "musica": M.base_ok(h / "Music" / "YO-Tengo"),
                 "descargas": M.nice(h / "Downloads" / "a")}
        ok = (casos["nice"] == "Música/YO-Tengo" and casos["descargas"] == "Descargas/a" and casos["musica"]
              and not any(casos[k] for k in ("raiz", "biblioteca", "sistema", "volumen")))
        return ok, casos
    r.check("carpetas", carpetas)

    def portapapeles():
        txt = "hola ñandú · créditos"
        return P.clip_set(txt) and M.clip_text() == txt
    r.check("portapapeles", portapapeles)

    def portapapeles_privado():
        from AppKit import NSPasteboard, NSPasteboardTypeString
        pb = NSPasteboard.generalPasteboard()
        pb.declareTypes_owner_([NSPasteboardTypeString, "org.nspasteboard.ConcealedType"], None)
        pb.setString_forType_("clave secreta", NSPasteboardTypeString)
        return M.clip_text() == ""
    r.check("portapapeles respeta lo privado", portapapeles_privado)

    def llavero():
        k = "a1B2" * 8
        try:
            ok = M.key_seal(k) == "llavero" and M.key_open("llavero") == k
        finally:
            P.key_forget()
        return ok and M.key_open("llavero") is None
    r.check("llavero (clave de freesound)", llavero, esencial=False)

    def papelera():
        f = Path.home() / f"yotengo-prueba-{os.getpid()}.txt"
        f.write_text("x")
        return M.recycle(f)
    r.check("papelera", papelera)

    def cancelar():
        d = M.Downloader()
        d.proc = subprocess.Popen(["/bin/sh", "-c", "sleep 30 & wait"], start_new_session=True)
        d.kill()
        return d.proc.wait(5) != 0
    r.check("cancelar corta el proceso y sus hijos", cancelar)

    def sin_nombre():
        import http.server
        srv = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
        srv.server_close()
        return srv.server_name == "127.0.0.1", srv.server_name
    r.check("los servidores no consultan el nombre de la compu (aviso de red local)", sin_nombre)

    def biblioteca():
        base = tmp / "YO-Tengo"
        f = base / L.MUSIC / "Artista" / "Tema ñandú.mp3"
        f.parent.mkdir(parents=True)
        f.write_bytes(b"ID3" + bytes(range(256)) * 40)
        lib = types.SimpleNamespace(base=base, extra=[], roots=lambda: [base])
        P.servidor.iniciar(lib)
        url = P.host_of(lib, f)
        req = urllib.request.Request(url, headers={"Range": "bytes=0-3"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            parte = (resp.status, resp.read(), resp.headers.get("Content-Type"))
        (base / "secreto.txt").write_text("no")
        puerto = urllib.parse.urlsplit(url).port
        malas = []
        for u in (url.replace("/0/", "/0/../../"), f"http://127.0.0.1:{puerto}/otro/0/Artista/a.mp3",
                  P.servidor.base + "0/secreto.txt", P.servidor.base + "5/a.mp3"):
            try:
                urllib.request.urlopen(u, timeout=10)
                malas.append(u)
            except urllib.error.HTTPError:
                pass
        return parte[0] == 206 and parte[1] == b"ID3\x00" and not malas, {"url": url, "parte": str(parte), "abiertas": malas}
    r.check("biblioteca: servidor local con rangos y sin salir de la carpeta", biblioteca)

    def api():
        cfg = M.CFG_FILE
        M.CFG_FILE = tmp / "cfg" / "config.json"
        try:
            a = M.Api()
            s = a.state()
            json.dumps(s)
            ok = s["need_base"] and s["base_suggest"] == "Música/YO-Tengo" and not s["glass"] and s["legacy"] == [] \
                and s["pin"] is True and "license_text" in P.MAC_CALLS
            # todo lo de la burbuja que en Windows usa user32 está reemplazado
            nombres = ("to_bubble", "_on_bub_loaded", "_show_bubble", "_place", "bub_open", "bub_inside", "bub_press",
                       "to_window", "_anchor", "_shrink", "_unshrink", "_on_minimized", "_watch", "_apply_pin")
            faltan = [n for n in nombres if getattr(M.Api, n) is not getattr(P, n)]
            return ok and not faltan, {"estado": s, "sin reemplazar": faltan}
        finally:
            M.CFG_FILE = cfg
    r.check("api de la ventana (pin puesto si no hay nada guardado; burbuja de Mac)", api)

    def modulos():
        cfg, mod = M.CFG_FILE, M.MOD_DIR
        dentro = P.APOYO in mod.parents
        M.CFG_FILE, M.MOD_DIR = tmp / "cfg3" / "config.json", tmp / "cfg3" / "modulos"
        try:
            a = M.Api()
            pasos = {"de entrada": a._mod_list(), "marcas en la carpeta de la app": dentro}
            pasos["orden"] = a.mod_order(["snd", "link", "free"])["mods"]
            pasos["sin link"] = a.mod_remove("link")
            pasos["programas"] = M.YTDLP.is_file() and M.DENO.is_file()
            M.check_ytdlp()                                   # al abrir sin link tampoco se borran
            pasos["programas al abrir"] = M.YTDLP.is_file() and M.DENO.is_file()
            pasos["info sin link"] = a.info("https://www.youtube.com/watch?v=dQw4w9WgXcQ").get("ok")
            pasos["al reabrir"] = M.Api()._mod_list()
            pasos["con link"] = a.mod_add("link")
            a.mod_remove("link")
            a.mod_remove("free")
            pasos["el último no se saca"] = a.mod_remove("snd")
            ok = dentro and pasos["de entrada"] == ["free", "snd", "link"] and pasos["orden"] == ["snd", "link", "free"] \
                and pasos["sin link"]["ok"] and pasos["programas"] and pasos["programas al abrir"] \
                and pasos["info sin link"] is False and pasos["al reabrir"] == ["snd", "free"] \
                and pasos["con link"]["mods"] == ["snd", "free", "link"] and pasos["con link"]["mod"]["phase"] is None \
                and pasos["el último no se saca"]["ok"] is False and a._mod_list() == ["snd"]
            return ok, pasos
        finally:
            M.CFG_FILE, M.MOD_DIR = cfg, mod
    r.check("módulos: sacar, sumar y ordenar; link vuelve al instante y sus programas no se borran", modulos)

    def licencia():
        cfg = M.CFG_FILE
        M.CFG_FILE = tmp / "cfg2" / "config.json"
        try:
            t = M.Api().license_text()
            return len(t) > 2000 and "GPL" in t, t[:200]
        finally:
            M.CFG_FILE = cfg
    r.check("licencia para la pantalla del inicio", licencia)

    def registro():
        R = P.R
        M.log("prueba-log", Path.home() / "Music" / "x.mp3")
        texto = R.ultimas(50)
        sin_usuario = "~/Music/x.mp3" in texto and str(Path.home()) not in texto
        url = P.url_problema(R.ultimas(60))
        largo = P.url_problema("\n".join(f"línea {i} " + "x" * 80 for i in range(3000)))
        cuerpo = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["body"][0]
        ok = sin_usuario and "prueba-log" in texto and url.startswith(P.ISSUES) and len(largo) <= 7000 \
            and "Mac: YO-Tengo" in cuerpo and R.PRUEBA in P.informe() \
            and {"mac_aviso_ok", "mac_registro", "mac_reportar", "mac_js_error"} <= P.MAC_CALLS \
            and not {"upd_get", "upd_install"} & P.MAC_CALLS
        return ok, {"archivo": str(R.ARCHIVO), "url": len(url), "largo": len(largo), "datos": R.datos(), "final": texto[-400:]}
    r.check("registro de errores: anota sin el nombre de usuario y arma el aviso para github", registro)
    r.check("internet archive responde", lambda: M.ia_search("jazz").get("ok"), esencial=False)

    def actualizar():
        antes = M.ytdlp_version()
        res = M.update_ytdlp()
        despues = M.ytdlp_version()
        return res.get("ok") and bool(re.fullmatch(r"\d{4}\.\d{2}\.\d{2}(\.\d+)?", despues)), {"antes": antes, "despues": despues, **res}
    if P.FROZEN:        # solo en la app armada: en el código cambiaría el yt-dlp que se mete en la app
        r.check("botón actualizar yt-dlp (firma, zip y permisos)", actualizar, esencial=False)


# ---------------------------------------------------------------- con ventana
def foto(win, ruta):
    """Foto de lo que muestra la página (no hace falta permiso de grabar la pantalla)."""
    import AppKit
    from PyObjCTools import AppHelper
    from webview.platforms.cocoa import BrowserView
    listo, res = threading.Event(), {}

    def go():
        wv = BrowserView.instances[win.uid].webview

        def fin(img, err):
            try:
                if img is not None:
                    rep = AppKit.NSBitmapImageRep.imageRepWithData_(img.TIFFRepresentation())
                    png = rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, {})
                    res["ok"] = bool(png.writeToFile_atomically_(str(ruta), True))
                else:
                    res["err"] = str(err)
            finally:
                listo.set()
        wv.takeSnapshotWithConfiguration_completionHandler_(None, fin)
    AppHelper.callAfter(go)
    listo.wait(15)
    return res.get("ok", False), res


def clic(win, x, y):
    """Un clic de mouse de verdad (pasa por macOS, no por la página) en x, y de la página."""
    import AppKit
    from PyObjCTools import AppHelper
    listo = threading.Event()

    def go():
        nw = win.native
        try:
            AppKit.NSApp.activateIgnoringOtherApps_(True)
            nw.makeKeyAndOrderFront_(None)
            p = AppKit.NSMakePoint(x, nw.frame().size.height - y)
            for t in (getattr(AppKit, "NSEventTypeLeftMouseDown", 1), getattr(AppKit, "NSEventTypeLeftMouseUp", 2)):
                ev = AppKit.NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
                    t, p, 0, AppKit.NSProcessInfo.processInfo().systemUptime(), nw.windowNumber(), None, 0, 1, 1.0)
                nw.sendEvent_(ev)
        finally:
            listo.set()
    AppHelper.callAfter(go)
    listo.wait(10)


def _cg():
    import ctypes

    class CGPoint(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]
    cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    cg.CGWarpMouseCursorPosition.argtypes = [CGPoint]
    cg.CGWarpMouseCursorPosition.restype = ctypes.c_int32
    cg.CGEventCreateMouseEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint32, CGPoint, ctypes.c_uint32]
    cg.CGEventCreateMouseEvent.restype = ctypes.c_void_p
    cg.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    return cg, cf, CGPoint


def raton(x, y):
    """Lleva el puntero a (x, y) de la pantalla (desde arriba a la izquierda). No hace falta permiso."""
    cg, _, CGPoint = _cg()
    cg.CGWarpMouseCursorPosition(CGPoint(x, y))


def ratones(eventos):
    """Eventos de mouse de mentira para todo macOS: (tipo, x, y); 1 apretar, 6 arrastrar, 2 soltar.
    Puede que la Mac de GitHub no los deje pasar (hace falta permiso de accesibilidad)."""
    cg, cf, CGPoint = _cg()
    for tipo, x, y in eventos:
        ev = cg.CGEventCreateMouseEvent(None, tipo, CGPoint(x, y), 0)
        if ev:
            cg.CGEventPost(0, ev)
            cf.CFRelease(ev)
        time.sleep(0.05)


def prueba_ventana(r):
    P.preparar_bin()
    base = Path.home() / "Music" / "YO-Tengo-prueba"
    tema = base / L.MUSIC / "Ni_cO" / "Prueba" / "Tema ñandú.mp3"
    tema.parent.mkdir(parents=True, exist_ok=True)
    for sub in (L.SOUNDS, L.LINK):
        (base / sub).mkdir(parents=True, exist_ok=True)
    wav = sine(Path(tempfile.mkdtemp()) / "s.wav", 20)
    M.convert(wav, tema, "mp3", False, types.SimpleNamespace(proc=None))
    sonido = base / L.SOUNDS / "whoosh" / "Sonido ñandú.mp3"
    sonido.parent.mkdir(parents=True, exist_ok=True)
    M.convert(wav, sonido, "mp3", False, types.SimpleNamespace(proc=None))
    # 2.1: una carpeta vinculada (queda donde está; la biblioteca la sirve como su segunda carpeta)
    vinc = Path.home() / "Music" / "Mis temas prueba"
    vtema = vinc / "Vinculado ñandú.mp3"
    vinc.mkdir(parents=True, exist_ok=True)
    M.convert(wav, vtema, "mp3", False, types.SimpleNamespace(proc=None))
    M.CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
    # sin "pin" guardado: tiene que arrancar fijada encima (como en Windows desde la 2.1.0)
    M.CFG_FILE.write_text(json.dumps({"terms": M.TERMS, "base": str(base), "ia_note": True, "tour": "done",
                                      "seen_ver": M.VERSION, "tip_seen": True, "mac_aviso": True,
                                      "extra": [[str(vinc), "music"]]}), encoding="utf-8")
    salida = r.salida
    reloj = threading.Timer(390, lambda: os._exit(3))       # si algo se cuelga, la prueba no queda abierta
    reloj.daemon = True
    reloj.start()

    def despues(api):
        try:
            t0 = time.monotonic()
            while not api._page and time.monotonic() - t0 < 60:
                time.sleep(0.2)
            seg = round(time.monotonic() - t0, 1)
            r.check("la ventana carga en menos de 10 s", lambda: (api._page and seg < 10, f"{seg} s"))
            time.sleep(3)
            js = api._main.evaluate_js
            r.check("foto: inicio", lambda: foto(api._main, salida / "1-inicio.png"))
            pantalla(salida / "pantalla-ventana.png")

            def escondido():
                d = js("(()=>{const s=id=>getComputedStyle(document.getElementById(id)).display;"
                       "const news=[...document.querySelectorAll('#news .rw')].filter(x=>getComputedStyle(x).display!=='none');"
                       "return {mac:document.documentElement.classList.contains('mac'),toBub:s('toBub'),"
                       "toBubTit:document.getElementById('toBub').title,"
                       "grips:[...document.querySelectorAll('.grip')].every(g=>getComputedStyle(g).display==='none'),"
                       "actualizar:getComputedStyle(document.querySelector('.acc[data-k=upd]')).display,"
                       "recorrido:tourSteps().length,paso3:tourSteps().find(s=>s.tab==='snd'&&!s.tabs).t,"
                       "arrastre:/tWait\\(1200\\)/.test(String(tDrag)),boot:document.body.classList.contains('boot'),pin:document.getElementById('pin').title,"
                       "novedades:news.map(x=>x.textContent).join(' | '),iconos:news.every(x=>x.querySelector('.ic svg')),"
                       "solid:document.body.classList.contains('solid')}})()")
                ok = d["mac"] and d["toBub"] != "none" and d["iconos"] and "burbuja" in d["toBubTit"] and d["grips"] \
                    and d["actualizar"] == "none" and d["recorrido"] == 5 and "arrastra" not in d["paso3"] \
                    and d["arrastre"] and not d["boot"] \
                    and "burbuja" in d["pin"] and "se actualiza sola" not in d["novedades"] and d["solid"]
                return ok, d
            r.check("se esconde lo que en Mac no está (actualizador, arrastrar afuera); la burbuja está", escondido)

            def nivel():
                from PyObjCTools import AppHelper
                res, listo = {}, threading.Event()

                def go():
                    try:
                        nw = api._main.native
                        res.update(level=int(nw.level()), mini=bool(nw.isMiniaturized()),
                                   size=(round(nw.frame().size.width), round(nw.frame().size.height)),
                                   pos=(round(nw.frame().origin.x), round(nw.frame().origin.y)))
                    finally:
                        listo.set()
                AppHelper.callAfter(go)
                listo.wait(10)
                return res

            def pin():
                import AppKit
                arriba = AppKit.NSStatusWindowLevel
                a = nivel()
                js("document.getElementById('pin').click()")
                time.sleep(1.2)
                b, guardado = nivel(), json.loads(M.CFG_FILE.read_text(encoding="utf-8")).get("pin")
                js("document.getElementById('pin').click()")
                time.sleep(1.2)
                c = nivel()
                ok = a.get("level") == arriba and b.get("level") == AppKit.NSNormalWindowLevel and guardado is False \
                    and c.get("level") == arriba and api._cfg.get("pin") is True
                return ok, {"al abrir": a, "pin sacado": b, "guardado": guardado, "pin de nuevo": c}
            r.check("pin puesto al abrir (encima de las demás); se saca y se vuelve a poner", pin)

            def boton_arriba():
                x, y = js("(()=>{const r=document.getElementById('opt').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
                clic(api._main, x, y)
                time.sleep(1.2)
                return js("!document.getElementById('optPanel').hidden") is True, {"x": x, "y": y}
            r.check("un clic de mouse en el botón de opciones (arriba de todo) lo abre", boton_arriba)
            r.check("foto: opciones", lambda: foto(api._main, salida / "2-opciones.png"))
            js("document.getElementById('optPanel').scrollTop=1e5")
            time.sleep(0.5)
            r.check("foto: opciones, abajo (avisar un problema)", lambda: foto(api._main, salida / "2b-opciones-abajo.png"))
            js("showOpts(false)")

            def aviso_y_errores():
                abiertas = []
                P.abrir_url = abiertas.append                  # en la prueba no se abre el navegador
                js("setTimeout(function(){throw new Error('prueba-js-123')},0)")
                js("document.getElementById('macRep').click()")
                t = time.monotonic()
                while not abiertas and time.monotonic() - t < 10:
                    time.sleep(0.3)
                time.sleep(1)
                copiado = P.clip_text()
                visto = js("document.getElementById('macAviso').hidden")
                ok = bool(abiertas) and abiertas[0].startswith(P.ISSUES) and "para Mac" in copiado \
                    and "prueba-js-123" in P.R.ultimas(80) and visto is True
                return ok, {"url": abiertas[:1], "copiado": copiado[:300], "aviso escondido": visto}
            r.check("avisar un problema: copia el registro y abre github; los errores de la página se anotan", aviso_y_errores)

            def suena(url):
                js("(()=>{window.__ok=null;const a=window.__a=new Audio(%s);a.oncanplaythrough=()=>{window.__ok='si:'+a.duration};"
                   "a.onerror=()=>{window.__ok='error '+(a.error&&a.error.code)};a.load();})()" % json.dumps(url))
                t = time.monotonic()
                while time.monotonic() - t < 15:
                    v = js("window.__ok")
                    if v:
                        return v
                    time.sleep(0.3)
                return "no cargó en 15 s"

            def escuchar():
                x = api._lib.listing("music")
                url = next((y.get("url") or y.get("src") for y in x if "Tema ñandú" in json.dumps(y, ensure_ascii=False)), None) \
                    or api._lib.host_of(tema)
                v = suena(url)
                return v.startswith("si"), {"url": url, "resultado": v, "lista": len(x)}
            r.check("se escucha un archivo de la biblioteca", escuchar)

            def vinculada():
                t = time.monotonic()
                while time.monotonic() - t < 15 and not any(L.inside(y["path"], vinc) for y in list(api._lib.items.values())):
                    time.sleep(0.5)
                url = api._lib.host_of(vtema)
                v = suena(url) if url else "sin dirección"
                quedo = vtema.is_file() and vinc.is_dir()
                lk = api.lib_linked()
                return bool(url) and "/1/" in url and v.startswith("si") and quedo and len(lk) == 1 and lk[0]["n"] == 1, \
                    {"url": url, "resultado": v, "vinculadas": lk}
            r.check("carpeta vinculada: se ve en la biblioteca y se escucha donde está", vinculada)

            def bub():
                """Cómo está la burbuja y la ventana, según macOS."""
                p, m = api._bub.native if api._bub else None, api._main.native

                def go():
                    d = {"ventana_visible": bool(m.isVisible()), "ventana": [round(v) for v in (
                        m.frame().origin.x, m.frame().origin.y, m.frame().size.width, m.frame().size.height)]}
                    if p is not None:
                        f = p.frame()
                        d.update(visible=bool(p.isVisible()), nivel=int(p.level()), deja_pasar=bool(p.ignoresMouseEvents()),
                                 cuadro=[round(f.origin.x), round(f.origin.y), round(f.size.width), round(f.size.height)],
                                 clase=str(p.className()), foco=bool(p.isKeyWindow()))
                    return d
                return P.en_ui(go)

            def bjs(code):
                return api._bub.evaluate_js(code)

            def esperar(cond, seg=8):
                t = time.monotonic()
                while time.monotonic() - t < seg:
                    try:
                        if cond():
                            return True
                    except Exception:
                        pass
                    time.sleep(0.2)
                return False

            def circulo():
                """Centro del círculo, en coordenadas de la pantalla de CoreGraphics (desde arriba a la izquierda)."""
                alto = P.en_ui(lambda: __import__("AppKit").NSScreen.screens()[0].frame().size.height)
                cx = P._circulo_x(api) + P.TAM / 2
                cy = api._bf[1] + P.TAM / 2
                return cx, alto - cy

            antes = nivel()
            raton(30, 30)                                       # el mouse lejos de donde aparece la burbuja

            def a_burbuja():
                P.FORZAR_MOVIMIENTO = True                      # que viaje aunque la Mac de GitHub tenga "reducir movimiento"
                js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))")
                esperar(lambda: api._bub_ready.is_set() and bub().get("visible"), 20)
                time.sleep(1.5)
                d = bub()
                x0, y0, x1, y1 = P.area()
                lugar = [round(x1 - P.TAM + P.FUERA - (P.ANCHO - P.TAM)), round(y0 - P.FUERA)]
                guardado = json.loads(M.CFG_FILE.read_text(encoding="utf-8")).get("size")
                ok = api._mode == "bubble" and d.get("visible") and not d["ventana_visible"] \
                    and guardado in (None, list(antes.get("size") or ())) \
                    and d.get("nivel") == P.NIVEL_PIN and d.get("cuadro") == lugar + [P.ANCHO, P.TAM] \
                    and d.get("deja_pasar") is True and d.get("clase") == "YTBurbuja" and not d.get("foco") \
                    and api._dir == "l" and api._before is not None
                return ok, {"burbuja": d, "esperado": lugar, "lado": api._dir, "viajó": api._before is not None,
                            "tamaño guardado": guardado}
            r.check("Esc: la ventana viaja hasta la burbuja; aparece abajo a la derecha, encima (pin) y sin foco", a_burbuja)
            pantalla(salida / "pantalla-burbuja.png")
            r.check("foto: burbuja", lambda: foto(api._bub, salida / "4-burbuja.png"))

            def encima():
                raton(*circulo())
                abierta = esperar(lambda: api._abierta and bjs("document.getElementById('bub').classList.contains('open')"), 6)
                time.sleep(0.6)
                d1 = bub()
                foto(api._bub, salida / "4b-burbuja-abierta.png")
                pantalla(salida / "pantalla-burbuja-abierta.png")
                raton(30, 30)
                cerrada = esperar(lambda: not api._abierta and not bjs("document.getElementById('bub').classList.contains('open')"), 6)
                time.sleep(0.3)
                d2 = bub()
                ok = abierta and cerrada and d1.get("deja_pasar") is False and d2.get("deja_pasar") is True
                return ok, {"abierta": abierta, "con el mouse encima": d1, "cerrada": cerrada, "mouse afuera": d2}
            r.check("mouse encima: se despliega y recibe clics; mouse afuera: se pliega y deja pasar los clics", encima)

            def link():
                pb = __import__("AppKit").NSPasteboard.generalPasteboard()
                try:
                    modo = int(pb.accessBehavior())
                except Exception:
                    modo = "no existe"
                P.clip_set("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
                hot = esperar(lambda: bjs("document.getElementById('circ').classList.contains('hot')"), 6)
                time.sleep(0.5)
                foto(api._bub, salida / "4c-burbuja-link.png")
                return hot, {"se encendió": hot, "permiso del portapapeles (accessBehavior)": modo}
            r.check("copiar un link de YouTube enciende la burbuja", link)
            bjs("app.reset()")

            def pin_burbuja():
                api.set_option("pin", False)
                time.sleep(0.6)
                a = bub().get("nivel")
                api.set_option("pin", True)
                time.sleep(0.6)
                b = bub().get("nivel")
                return a == 0 and b == P.NIVEL_PIN, {"sin pin": a, "con pin": b}
            r.check("el pin también fija la burbuja", pin_burbuja)

            def arrastrar():
                x, y = circulo()
                raton(x, y)
                time.sleep(0.6)
                ratones([(1, x, y)] + [(6, x - (x - 120) * k / 12, y - 300 * k / 12) for k in range(1, 13)] + [(2, 120, y - 300)])
                movida = esperar(lambda: isinstance(api._cfg.get("bubble"), dict), 5)
                time.sleep(0.8)
                d = bub()
                x0, y0, x1, y1 = P.area()
                ok = movida and api._dir == "r" and d.get("cuadro", [None])[0] == round(x0 - P.FUERA)
                return ok, {"guardada": api._cfg.get("bubble"), "burbuja": d, "lado": api._dir}
            if not r.check("arrastrar con el mouse: la burbuja se mueve y se pega al borde izquierdo (solo informa:"
                           " la Mac de GitHub puede no dejar mover el mouse de mentira)", arrastrar, esencial=False):
                api._cfg.pop("bubble", None)
            pantalla(salida / "pantalla-burbuja-movida.png")

            def clic_vuelve():
                raton(*circulo())
                time.sleep(0.6)
                ratones([(1, *circulo()), (2, *circulo())])
                return esperar(lambda: api._mode == "window", 5), {"modo": api._mode}
            por_clic = r.check("un clic en la burbuja abre la ventana (solo informa: mouse de mentira)", clic_vuelve, esencial=False)

            def a_ventana():
                if not por_clic:
                    api.to_window()
                esperar(lambda: bub()["ventana_visible"] and not bub().get("visible"), 8)
                time.sleep(1)
                d, despues = bub(), nivel()
                cx, cy = P._circulo_x(api) + P.TAM / 2, api._bf[1] + P.TAM / 2
                vx, vy, vw, vh = d["ventana"]
                cerca = vx - 60 <= cx <= vx + vw + 60 and vy - 60 <= cy <= vy + vh + 60
                ok = api._mode == "window" and d["ventana_visible"] and not d.get("visible") and cerca \
                    and despues.get("size") == antes.get("size") and despues.get("level") == P.NIVEL_PIN \
                    and not js("document.body.classList.contains('shrink')")
                return ok, {"antes": antes, "después": despues, "burbuja": d, "círculo": [round(cx), round(cy)]}
            r.check("volver a la ventana: mismo tamaño, al lado de la burbuja, fijada", a_ventana)
            pantalla(salida / "pantalla-de-vuelta.png")
            r.check("foto: de vuelta de la burbuja", lambda: foto(api._main, salida / "1b-de-vuelta.png"))

            def dock():
                # Esc dos veces seguidas (mientras viaja): tiene que volver igual
                esc = "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))"
                js(esc)
                time.sleep(0.1)
                js(esc)
                esperar(lambda: bub().get("visible"), 8)
                time.sleep(1)
                d = P.en_ui(lambda: __import__("AppKit").NSApp.delegate().applicationShouldHandleReopen_hasVisibleWindows_(
                    __import__("AppKit").NSApp, False))
                vuelve = esperar(lambda: api._mode == "window" and bub()["ventana_visible"], 8)
                time.sleep(1)
                m = api._main.native
                minimo = P.en_ui(lambda: [round(m.minSize().width), round(m.minSize().height)])
                tam = nivel().get("size")
                ok = bool(d) and vuelve and tam == antes.get("size") and minimo == list(M.WIN_MIN)
                return ok, {"modo": api._mode, "tamaño": tam, "mínimo": minimo}
            r.check("Esc dos veces seguidas y el ícono del Dock: vuelve a la ventana con su tamaño", dock)

            def en_pantalla(sel):
                """Centro de algo de la ventana, en coordenadas de la pantalla (desde arriba a la izquierda)."""
                x, y = js("(()=>{const q=document.querySelector(%s).getBoundingClientRect();"
                          "return [q.left+q.width/2,q.top+q.height/2]})()" % json.dumps(sel))
                alto = P.en_ui(lambda: __import__("AppKit").NSScreen.screens()[0].frame().size.height)
                vx, vy, vw, vh = bub()["ventana"]
                return vx + x, alto - (vy + vh) + y

            def pestanas():
                """Editar las pestañas y arrastrar la primera hasta el final, con el mouse (eventos de macOS)."""
                js("document.getElementById('modEdit').click()")
                time.sleep(0.6)
                foto(api._main, salida / "5-editar-pestanas.png")
                lugar = nivel().get("pos")
                (x0, y0), (x1, _) = en_pantalla("#tabFree"), en_pantalla("#tabLink")
                raton(x0, y0)
                time.sleep(0.4)
                ratones([(1, x0, y0)] + [(6, x0 + (x1 - x0) * k / 12, y0) for k in range(1, 13)] + [(2, x1, y0)])
                orden = ["snd", "link", "free"]
                cambio = esperar(lambda: api._mod_list() == orden, 5)
                time.sleep(0.5)
                guardado = json.loads(M.CFG_FILE.read_text(encoding="utf-8")).get("mod_order")
                foto(api._main, salida / "5b-pestanas-movidas.png")
                despues = nivel().get("pos")
                raton(30, 30)
                return cambio and guardado == orden and js("mods.join()") == ",".join(orden) and despues == lugar, \
                    {"orden": api._mod_list(), "guardado": guardado, "ventana antes": lugar, "ventana después": despues}
            r.check("arrastrar una pestaña la cambia de lugar y no mueve la ventana", pestanas)

            def sacar_link():
                js("setEdit(true)")
                js("document.querySelector('#tabLink .rm').click()")
                time.sleep(0.5)
                txt = js("document.getElementById('pop').textContent")
                foto(api._main, salida / "5c-sacar-link.png")
                js("document.querySelector('#pop .mi').click()")
                fuera = esperar(lambda: "link" not in api._mods and js("document.getElementById('tabLink').hidden") is True, 5)
                js("setEdit(false)")
                time.sleep(0.5)
                foto(api._main, salida / "5d-sin-link.png")
                mas = js("!document.getElementById('modAdd').hidden")
                programas = M.YTDLP.is_file() and M.DENO.is_file()
                api.to_bubble()
                esperar(lambda: bub().get("visible"), 10)
                bjs("app.reset()")
                P.clip_set("https://www.youtube.com/watch?v=jNQXAC9IVRw")
                time.sleep(2.5)
                hot = bjs("document.getElementById('circ').classList.contains('hot')")
                api.to_window()
                esperar(lambda: api._mode == "window" and bub()["ventana_visible"], 8)
                time.sleep(1)
                ok = fuera and mas is True and programas and hot is False and api._last_clip != "jNQXAC9IVRw" \
                    and "MB" not in txt and "sacar link" in txt
                return ok, {"menú": txt, "se fue": fuera, "botón +": mas, "programas": programas, "burbuja encendida": hot}
            r.check("sacar link: quedan sus programas y la burbuja ya no mira lo que se copia", sacar_link)

            def sumar_link():
                js("document.getElementById('modAdd').click()")
                time.sleep(0.5)
                txt = js("document.getElementById('pop').textContent")
                foto(api._main, salida / "5e-sumar-link.png")
                js("document.querySelector('#pop .mi').click()")
                volvio = esperar(lambda: "link" in api._mods and js("tab") == "link", 5)
                orden, fase, bajado = api._mod_list(), api._mod["phase"], M.UPD_DIR.exists()
                js("modOrder(['free','snd','link']);showTab('free')")      # como al principio, para lo que sigue
                esperar(lambda: api._mod_list() == ["free", "snd", "link"], 5)
                ok = volvio and orden == ["snd", "free", "link"] and fase is None and not bajado and "MB" not in txt \
                    and "vuelve a abrir" not in txt and js("mods.join()") == "free,snd,link"
                return ok, {"menú": txt, "orden": orden, "fase": fase, "bajó algo": bajado}
            r.check("sumar link desde el +: vuelve al instante, al final y sin bajar nada", sumar_link)

            def sin_rechazos():
                malas = [ln for ln in P.R.ultimas(300).splitlines() if "rechazad" in ln or "cancelada" in ln or "burbuja:" in ln]
                return not malas, malas[-10:]
            r.check("la burbuja no tuvo llamadas rechazadas ni errores", sin_rechazos)

            def recorrido():
                js("tourStart()")
                time.sleep(1.5)
                foto(api._main, salida / "4-recorrido-1.png")
                for _ in range(2):
                    js("document.getElementById('tNext').click()")
                    time.sleep(0.6)
                paso = js("tStep")
                fotos = []
                for i, s in enumerate((7, 6, 6, 6)):       # el paso de sonidos: busca, escucha, guarda y baja
                    time.sleep(s)
                    p = salida / f"4-recorrido-3-{i + 1}.png"
                    foto(api._main, p)
                    fotos.append(p.name)
                txt = js("document.getElementById('tTxt')?document.getElementById('tTxt').textContent:''")
                for n, esperas in ((4, (6,)), (5, (5, 6))):      # link y biblioteca: solo fotos
                    js("document.getElementById('tNext').click()")
                    for i, s in enumerate(esperas):
                        time.sleep(s)
                        p = salida / f"4-recorrido-{n}-{i + 1}.png"
                        foto(api._main, p)
                        fotos.append(p.name)
                js("document.getElementById('tSkip').click()")
                time.sleep(1)
                fuera = js("document.getElementById('tour').hidden")
                return paso == 2 and fuera is True, {"paso": paso, "cartel": txt, "fotos": fotos}
            r.check("recorrido: el paso de sonidos anda sin arrastrar afuera", recorrido)
            js("document.getElementById('libBtn').click()")
            time.sleep(2)
            r.check("foto: biblioteca", lambda: foto(api._main, salida / "3-biblioteca.png"))

            def en_pantalla(pestana, vista, titulo, audios):
                """Como lo hace una persona: la fila se ve en la biblioteca y, con un clic en ▶, suena."""
                js("document.getElementById('%s').click()" % pestana)
                fila = ("[...document.querySelectorAll('#llist .it')].find(r=>r.title.normalize()===%s.normalize())" % json.dumps(titulo))
                q, t = None, time.monotonic()
                while not q and time.monotonic() - t < 10:
                    time.sleep(0.5)
                    js("[...document.querySelectorAll('#lbViews button')].find(b=>b.textContent===%s).click()" % json.dumps(vista))
                    q = js("(()=>{const r=%s;if(!r)return null;const q=r.querySelector('.pl').getBoundingClientRect();"
                           "return [q.left+q.width/2,q.top+q.height/2]})()" % fila)
                if not q:
                    return False, {"no está la fila": titulo, "se ve": js("document.getElementById('llist').textContent.slice(0,300)")}
                foto(api._main, salida / f"3-biblioteca-{pestana}.png")
                clic(api._main, *q)
                estado, t = None, time.monotonic()
                while time.monotonic() - t < 12:
                    estado = js("%s.map(i=>document.getElementById(i)).filter(a=>!a.paused).map(a=>[a.id,a.currentTime,a.src.slice(0,22)])"
                                % json.dumps(audios))
                    if estado and estado[0][1] > 0.3:
                        break
                    time.sleep(0.3)
                js("%s.forEach(i=>document.getElementById(i).pause())" % json.dumps(audios))
                return bool(estado) and estado[0][1] > 0.3, estado
            r.check("biblioteca: la música se ve en la lista y suena con un clic",
                    lambda: en_pantalla("lbMus", "todo", "Tema ñandú", ["player", "player2"]))
            r.check("biblioteca: la música de una carpeta vinculada se ve y suena con un clic",
                    lambda: en_pantalla("lbMus", "todo", "Vinculado ñandú", ["player", "player2"]))
            r.check("biblioteca: los sonidos se ven en la lista y suenan con un clic",
                    lambda: en_pantalla("lbSnd", "todo", "Sonido ñandú", ["splayer"]))

            def no_navega():
                js("location.href='https://example.com/'")
                time.sleep(2.5)
                u = api._main.get_current_url() or ""
                return u.startswith("http://127.0.0.1:") and "window.html" in u, u
            r.check("la página no puede irse a otro sitio", no_navega)

            def puente():
                from webview.platforms import cocoa
                antes = dict(api._upd)
                cocoa.js_bridge_call(api._main, "upd_get", None, "prueba")
                cocoa.js_bridge_call(api._main, "_quit", None, "prueba")
                return api._upd == antes and not api._quitting
            r.check("la página solo llama lo permitido", puente)

            def sin_errores():
                malas = [ln for ln in P.R.ultimas(300).splitlines() if "ventana:" in ln and "prueba-js-123" not in ln]
                return not malas, malas[-10:]
            r.check("la página no anotó errores (bienvenida, recorrido, opciones)", sin_errores)

            def dialogo():
                """Con el pin puesto, el cuadro para elegir una carpeta tiene que quedar delante de YO-Tengo."""
                import AppKit
                from PyObjCTools import AppHelper
                info = {}

                def mirar():
                    t = time.monotonic()
                    while time.monotonic() - t < 12 and not info:
                        ev = threading.Event()

                        def go():
                            try:
                                m = AppKit.NSApp.modalWindow()
                                if m is not None:
                                    orden = [w.windowNumber() for w in AppKit.NSApp.orderedWindows()]
                                    nw = api._main.native
                                    # el orden de la lista no sirve: el cuadro lo dibuja otro proceso de macOS.
                                    # Manda el nivel: un nivel más alto siempre queda delante.
                                    info.update(panel=int(m.level()), ventana=int(nw.level()), visible=bool(m.isVisible()),
                                                orden_local=(m.windowNumber() in orden and nw.windowNumber() in orden
                                                             and orden.index(m.windowNumber()) < orden.index(nw.windowNumber())))
                            finally:
                                ev.set()
                        AppHelper.callAfter(go)
                        ev.wait(5)
                        time.sleep(0.5)
                    time.sleep(0.5)
                    pantalla(salida / "pantalla-dialogo.png")

                    def cerrar():
                        m = AppKit.NSApp.modalWindow()
                        try:
                            if m is not None:
                                m.cancel_(None)
                            else:
                                AppKit.NSApp.abortModal()
                        except Exception as e:
                            info["cerrar"] = str(e)
                    AppHelper.callAfter(cerrar)
                th = threading.Thread(target=mirar, daemon=True)
                th.start()
                res = api.lib_link_pick("music")             # queda esperando hasta que se cierre el cuadro
                th.join(20)
                time.sleep(1)
                despues = nivel()
                ok = info.get("panel", -1) > info.get("ventana", 99) and info.get("visible") is True \
                    and info.get("ventana") == AppKit.NSNormalWindowLevel and res is None \
                    and despues.get("level") == AppKit.NSStatusWindowLevel
                return ok, {"con el cuadro abierto": info, "resultado": res, "después": despues}
            r.check("con el pin puesto, el cuadro de elegir carpeta queda delante y después vuelve a quedar fijada", dialogo)
            # se cierra con la burbuja a la vista (como salir desde el Dock)
            api.to_bubble()
            time.sleep(2)
        except Exception:
            r.check("prueba de ventana", lambda: (False, traceback.format_exc()))
        finally:
            api.close()

    P.arrancar(despues)
    reloj.cancel()
    r.check("la app se cierra", lambda: True)

    def tam_guardado():
        t = json.loads(M.CFG_FILE.read_text(encoding="utf-8")).get("size")
        return t is None or (t[0] >= M.WIN_MIN[0] and t[1] >= M.WIN_MIN[1]), t
    r.check("cerrada desde la burbuja, el tamaño guardado de la ventana sigue bien", tam_guardado)


CIERRES = {                                # nombre -> (qué prueba, esencial)
    "boton": ("cerrar con el botón: el programa termina", True),
    "burbuja": ("cerrar con el botón después de usar la burbuja: el programa termina", True),
    "ocupada": ("cerrar con el botón con otras llamadas en curso: el programa termina", True),
    "menu": ("salir desde el menú (⌘Q): el programa termina", True),
    "viejo": ("cómo cerraba la 2.1.0 prueba 1 (solo informa: ¿se trababa?)", False),
}


def prueba_cerrar(r):
    """Cada caso abre la app en otro proceso, por el mismo camino que la app de verdad, y mide cuánto tarda en terminar."""
    P.preparar_bin()
    base = Path.home() / "Music" / "YO-Tengo-prueba"
    base.mkdir(parents=True, exist_ok=True)
    M.CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
    cfg = json.dumps({"terms": M.TERMS, "base": str(base), "ia_note": True, "tour": "done", "seen_ver": M.VERSION,
                      "tip_seen": True, "mac_aviso": True})
    prog = [sys.executable] if P.FROZEN else [sys.executable, str(Path(__file__).with_name("main_mac.py"))]

    def caso(k):
        M.CFG_FILE.write_text(cfg, encoding="utf-8")
        marca = r.salida / f"cerrar-{k}.txt"
        marca.unlink(missing_ok=True)
        env = dict(os.environ, YOTENGO_PRUEBA=f"cerrar-{k}", YOTENGO_PRUEBA_SALIDA=str(r.salida), PYINSTALLER_RESET_ENVIRONMENT="1")
        p = subprocess.Popen(prog, env=env, stdin=subprocess.DEVNULL)
        try:
            t0 = time.monotonic()
            while not marca.exists() and p.poll() is None and time.monotonic() - t0 < 60:
                time.sleep(0.1)
            if not marca.exists():
                return False, f"no llegó a tocar cerrar (código {p.poll()})"
            t0 = time.monotonic()
            try:
                rc = p.wait(20)
            except subprocess.TimeoutExpired:
                return False, "TRABADA: 20 s después de cerrar, el programa seguía abierto"
            seg = round(time.monotonic() - t0, 1)
            forzada = "no terminó de cerrarse" in "\n".join(P.R.ultimas(400).split("── abrió")[-1:])
            return rc == 0 and seg < P.ESPERA_CIERRE and not forzada, {"segundos": seg, "código": rc, "hubo que forzarla": forzada}
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(10)
    for k, (nombre, esencial) in CIERRES.items():
        r.check(nombre, lambda k=k: caso(k), esencial=esencial)


def cerrar_hijo(k, salida):
    """El proceso que se abre y se cierra (ver prueba_cerrar)."""
    def despues(api):
        t0 = time.monotonic()
        while not api._page and time.monotonic() - t0 < 50:
            time.sleep(0.2)
        time.sleep(2)
        js = api._main.evaluate_js
        if k == "burbuja":
            api.to_bubble()
            api._bub_ready.wait(15)
            time.sleep(1.5)
            api.to_window()
            time.sleep(1.5)
        (salida / f"cerrar-{k}.txt").write_text("se tocó cerrar", encoding="utf-8")
        if k == "menu":
            import AppKit
            from PyObjCTools import AppHelper
            AppHelper.callAfter(lambda: AppKit.NSApp.terminate_(None))
            return
        antes = "for(let i=0;i<30;i++)pywebview.api.state();" if k == "ocupada" else ""
        js(antes + "document.getElementById('wClose').click()")
    if k == "viejo":
        P.M.Api.close = lambda self: self._quit()
        P.arrancar(despues)
        return 0
    P.salir_al_cerrar(despues)


def prueba_primera(r):
    """Como la abre alguien por primera vez: sin configuración. Foto de cada pantalla de bienvenida,
    avanzando con un clic de mouse de verdad en el botón principal."""
    P.preparar_bin()
    M.CFG_FILE.unlink(missing_ok=True)
    reloj = threading.Timer(150, lambda: os._exit(3))
    reloj.daemon = True
    reloj.start()
    salida = r.salida

    def despues(api):
        try:
            t0 = time.monotonic()
            while not api._page and time.monotonic() - t0 < 60:
                time.sleep(0.2)
            seg = round(time.monotonic() - t0, 1)
            r.check("la ventana carga en menos de 10 s", lambda: (api._page and seg < 10, f"{seg} s"))
            time.sleep(3)
            js = api._main.evaluate_js
            # La Mac de GitHub puede tener "reducir movimiento" prendido: ahí la bienvenida se ve directo al final.
            # Para ver la animación igual, la página cree que está apagado y la licencia arranca de nuevo.
            rm = js("matchMedia('(prefers-reduced-motion: reduce)').matches")
            js("(()=>{const o=window.matchMedia.bind(window);window.matchMedia=q=>/reduced-motion/.test(q)?"
               "{matches:false,media:q,onchange:null,addListener(){},removeListener(){},addEventListener(){},removeEventListener(){}}:o(q);"
               "if(!document.getElementById('terms').hidden){licStop();licStart();}})()")
            r.check("reducir movimiento en la Mac de prueba (solo informa)", lambda: (True, rm), esencial=False)
            time.sleep(4)
            for k in range(1, 7):
                # 2.1: la licencia arranca con una animación; se salta con "saltar" (un clic de verdad)
                s = js("(()=>{const b=document.getElementById('lcSkip');if(document.getElementById('terms').hidden||!b||!b.offsetParent)"
                       "return null;const q=b.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
                if s:
                    r.check(f"foto: bienvenida {k}, animación de la licencia", lambda: foto(api._main, salida / f"primera-{k}-animacion.png"))
                    clic(api._main, *s)
                    time.sleep(1.5)
                    r.check("la animación de la licencia se salta con un clic",
                            lambda: (js("!!document.getElementById('lcSkip').hidden") is True, s))
                if js("!document.getElementById('whatIs').hidden"):
                    time.sleep(5)                        # el logo animado (~4.7 s): la foto, ya armado
                d = js("(()=>{const t=[...document.querySelectorAll('.terms')].find(x=>!x.hidden);if(!t)return null;"
                       "const b=[...t.querySelectorAll('button.main')].find(x=>x.offsetParent);if(!b)return {id:t.id};"
                       "const q=b.getBoundingClientRect();return {id:t.id,boton:b.textContent.trim(),x:q.left+q.width/2,y:q.top+q.height/2}})()")
                r.check(f"foto: bienvenida {k} ({(d or {}).get('id', 'ventana')})", lambda: foto(api._main, salida / f"primera-{k}.png"))
                if not d or "x" not in d:
                    break
                print("pantalla", k, d, flush=True)
                c = js("(()=>{const t=[...document.querySelectorAll('.terms')].find(x=>!x.hidden);"
                       "const c=t&&[...t.querySelectorAll('input[type=checkbox]')].find(x=>x.offsetParent&&!x.checked);"
                       "if(!c)return null;const q=c.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
                if c:                                    # "leí y acepto": se tilda antes, como lo haría cualquiera
                    clic(api._main, *c)
                    time.sleep(0.6)
                clic(api._main, d["x"], d["y"])
                time.sleep(1.5)

            def aviso():
                js("(()=>{const t=document.getElementById('tour');if(t&&!t.hidden)document.getElementById('tSkip').click()})()")
                t = time.monotonic()
                while time.monotonic() - t < 10 and js("document.getElementById('macAviso').hidden") is not False:
                    time.sleep(0.3)
                foto(api._main, salida / "primera-aviso.png")
                q = js("(()=>{const q=document.getElementById('macAvisoOk').getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
                clic(api._main, *q)
                time.sleep(1)
                return js("document.getElementById('macAviso').hidden") is True and api._cfg.get("mac_aviso") is True, q
            r.check("aviso del registro: aparece después de la bienvenida y se cierra con entendido", aviso)

            def sin_errores():
                malas = [ln for ln in P.R.ultimas(300).splitlines() if "ventana:" in ln and "prueba-js-123" not in ln]
                return not malas, malas[-10:]
            r.check("la página no anotó errores (bienvenida animada)", sin_errores)
        except Exception:
            r.check("prueba de primera vez", lambda: (False, traceback.format_exc()))
        finally:
            api.close()

    P.arrancar(despues)
    reloj.cancel()
    r.check("la app se cierra", lambda: True)
