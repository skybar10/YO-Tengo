# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Junta las licencias de lo que solo va en la versión de Mac (además de las de licencias/).

    python mac/licencias.py build/licencias-mac build/ffmpeg/fuentes

- PyObjC (MIT) y typing_extensions (PSF): se copian del paquete instalado, tal como vienen.
- LAME (LGPL), que va adentro de ffmpeg: de su código fuente.
- Dónde está el código fuente de ffmpeg y LAME, que la licencia LGPL pide ofrecer."""
import hashlib
import importlib.metadata as md
import io
import json
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

out, fuentes = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
LIC = ("LICENSE", "LICENCE", "COPYING")


def de_las_fuentes(dist, version):
    """Algunos paquetes (pyobjc-core) no traen la licencia instalada: se saca de su código fuente
    oficial en PyPI, de esa misma versión, comprobando la huella que publica PyPI."""
    with urllib.request.urlopen(f"https://pypi.org/pypi/{dist}/{version}/json", timeout=60) as r:
        sdist = next(u for u in json.load(r)["urls"] if u["packagetype"] == "sdist")
    with urllib.request.urlopen(sdist["url"], timeout=120) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != sdist["digests"]["sha256"]:
        sys.exit(f"ERROR: la huella del código fuente de {dist} no coincide")
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        m = [m for m in t.getmembers() if m.isfile() and m.name.count("/") == 1
             and m.name.rsplit("/", 1)[1].upper().startswith(LIC)]
        return [t.extractfile(x).read().decode("utf-8") for x in m]


for dist, nombre in (("pyobjc-core", "PyObjC-MIT.txt"), ("typing_extensions", "typing_extensions-PSF.txt")):
    d = md.distribution(dist)
    textos = [Path(f.locate()).read_text(encoding="utf-8") for f in (d.files or []) if f.name.upper().startswith(LIC)]
    textos = textos or de_las_fuentes(dist, d.version)
    if not textos:
        sys.exit(f"ERROR: no encontré la licencia de {dist}")
    texto = "\n\n".join(textos)
    (out / nombre).write_text(f"{dist} {d.version}\n\n{texto}", encoding="utf-8")
    print("licencia:", dist, d.version)

shutil.copy(fuentes / "LAME-COPYING.txt", out / "LAME-LGPL.txt")
(out / "FFmpeg-Mac-fuentes.txt").write_text(
    "La versión de Mac de YO-Tengo trae ffmpeg y ffprobe (FFmpeg 9.1, LGPL v3) compilados con LAME 3.100 (LGPL)\n"
    "para hacer mp3. Se compilaron sin partes GPL ni \"nonfree\".\n\n"
    "El código fuente exacto que se usó va en el archivo fuentes-ffmpeg-mac.tar, que se entrega junto con\n"
    "cada instalador de Mac (YO-Tengo-mac.dmg). Si no lo recibiste, pedíselo a quien te pasó la app o a Ni_cO\n"
    "en https://github.com/skybar10/YO-Tengo/issues. El script que los compila está en el mismo repositorio,\n"
    "en la rama mac: mac/ffmpeg.sh. Las versiones originales: https://ffmpeg.org y https://lame.sourceforge.io.\n",
    encoding="utf-8")
print("ok", out)
