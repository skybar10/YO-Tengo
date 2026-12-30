# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Arma los cuatro instaladores en out\\ con Inno Setup: el completo y uno por módulo.

Antes: compilá la app (pyinstaller). Uso, desde la carpeta del proyecto:
  python tools\\instaladores.py            los cuatro, para publicar
  python tools\\instaladores.py --prueba   rápidos y con otra identidad, en work\\prueba: no tocan la app instalada

Cada uno usa unos 3 GB de memoria al comprimir: van de a dos si sobra lugar; si no, de a uno, y si la compu
está muy cargada espera a que se libere. Corren con prioridad baja."""
import argparse
import ctypes
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULOS = {"todo": "YoTengo-Setup.exe", "link": "YoTengo-Link.exe",
           "sonidos": "YoTengo-Sonidos.exe", "musica": "YoTengo-Musica-libre.exe"}


def iscc():
    for base in (os.environ.get("LOCALAPPDATA", "") + "\\Programs", os.environ.get("ProgramFiles(x86)", "")):
        p = Path(base) / "Inno Setup 6" / "ISCC.exe"
        if p.is_file():
            return p
    sys.exit("no encuentro Inno Setup 6.")


def free_gb():
    class MEM(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                    ("free", ctypes.c_ulonglong), ("rest", ctypes.c_ulonglong * 5)]
    m = MEM()
    m.n = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free / (1 << 30)


def main():
    ap = argparse.ArgumentParser(description="arma los instaladores de YO-Tengo")
    ap.add_argument("--prueba", action="store_true")
    a = ap.parse_args()
    exe, out = iscc(), ROOT / ("work/prueba" if a.prueba else "out")
    out.mkdir(parents=True, exist_ok=True)       # antes de empezar: si la crean los dos a la vez, uno falla

    def build(m):
        while not a.prueba and free_gb() < 5:
            time.sleep(5)
        r = subprocess.run([str(exe), "/Q", f"/DMODULO={m}", *(["/DPRUEBA"] if a.prueba else []), "installer.iss"],
                           cwd=ROOT, capture_output=True, text=True, errors="replace",
                           creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        return m, r

    ok = True
    with ThreadPoolExecutor(2 if a.prueba or free_gb() > 10 else 1) as ex:
        for m, r in ex.map(build, MODULOS):
            f = out / MODULOS[m]
            if r.returncode or not f.is_file():
                ok = False
                print(f"{MODULOS[m]}: falló\n{(r.stderr or r.stdout).strip()}")
            else:
                print(f"{MODULOS[m]}: {f.stat().st_size / (1 << 20):.0f} MB", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
