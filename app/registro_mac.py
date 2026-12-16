# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Registro de errores de la versión de prueba para Mac.

Queda solo en la Mac de quien la usa (~/Library/Application Support/YoTengo/registro.txt) y no se manda a
ningún lado: sale únicamente si la persona toca "avisar un problema" y lo pega en GitHub o donde quiera.
La carpeta personal se anota como ~, para que no aparezca el nombre de usuario de la Mac."""
import faulthandler
import logging
import os
import platform
import re
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

PRUEBA = "prueba 1"                       # cambia en cada versión de prueba publicada (va con el tag: mac-2.1.0-prueba1)
FROZEN = bool(getattr(sys, "frozen", False))
CARPETA = Path.home() / "Library" / "Application Support" / ("YoTengo" if FROZEN else "YoTengo-dev")
ARCHIVO = CARPETA / "registro.txt"
ANTERIOR = CARPETA / "registro-anterior.txt"
TOPE_ARCHIVO = 512 << 10                  # al abrir la app, si el registro pasa esto, se guarda como registro-anterior.txt
TOPE_SESION = 1 << 20                     # lo más que se escribe mientras la app está abierta

_lock = threading.Lock()
_f = None
_escrito = 0
_lleno = False
_casa = str(Path.home())
_datos = None


def limpiar(texto):
    """/Users/nombre/Música/… queda como ~/Música/…"""
    t = str(texto)
    if len(_casa) > 1:
        t = t.replace(_casa, "~")
    return re.sub(r"/Users/[^/\s'\"]+", "~", t)


def anotar(*partes):
    global _escrito, _lleno
    texto = limpiar(" ".join(str(p) for p in partes)).rstrip().replace("\n", "\n    ")
    linea = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {texto}\n"
    with _lock:
        if _f is None or _lleno:
            return
        try:
            if _escrito + len(linea) > TOPE_SESION:
                _lleno = True
                linea = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  (el registro de esta sesión se llenó: no se anota más)\n"
            _f.write(linea)
            _escrito += len(linea)
        except Exception:
            pass


def excepcion(donde):
    """Dentro de un except: anota el error con el lugar del código donde pasó."""
    anotar(f"error en {donde}:", traceback.format_exc(limit=12))


def _sin_atrapar(tipo, valor, tb, hilo=None):
    if tipo is None or issubclass(tipo, (SystemExit, KeyboardInterrupt)):
        return
    donde = f" (hilo {hilo.name})" if hilo is not None else ""
    anotar(f"error sin atrapar{donde}:", "".join(traceback.format_exception(tipo, valor, tb, limit=12)))


class _DePywebview(logging.Handler):
    """Lo que avisa pywebview (por ejemplo, una función de la app que falló al tocar un botón)."""

    def emit(self, rec):
        try:
            anotar("pywebview:", self.format(rec))
        except Exception:
            pass


def abrir():
    """Al arrancar, antes que nada: así queda anotado hasta un error al cargar la app."""
    global _f
    if _f is not None:
        return
    try:
        CARPETA.mkdir(parents=True, exist_ok=True)
        if ARCHIVO.exists() and ARCHIVO.stat().st_size > TOPE_ARCHIVO:
            os.replace(ARCHIVO, ANTERIOR)
        _f = open(ARCHIVO, "a", encoding="utf-8", buffering=1)
        faulthandler.enable(file=_f, all_threads=True)      # si la app se cierra de golpe, queda dónde
    except Exception:
        _f = None
    sys.excepthook = lambda t, v, tb: (_sin_atrapar(t, v, tb), sys.__excepthook__(t, v, tb))
    threading.excepthook = lambda a: _sin_atrapar(a.exc_type, a.exc_value, a.exc_traceback, a.thread)
    logging.getLogger("pywebview").addHandler(_DePywebview(logging.WARNING))


def datos():
    """La Mac, en una línea: "macOS 15.2 · Apple M2"."""
    global _datos
    if _datos is None:
        try:
            chip = subprocess.run(["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True,
                                  text=True, timeout=5).stdout.strip()
        except Exception:
            chip = ""
        _datos = f"macOS {platform.mac_ver()[0] or '?'} · {chip or platform.machine()}"
    return _datos


def inicio(version):
    anotar(f"── abrió YO-Tengo {version} para Mac ({PRUEBA}) · {datos()}")


def ultimas(n=400):
    """Las últimas n líneas del registro (y del anterior, si el de ahora recién empieza)."""
    lineas = []
    for f in (ANTERIOR, ARCHIVO):
        try:
            lineas += f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            pass
    return "\n".join(lineas[-n:])
