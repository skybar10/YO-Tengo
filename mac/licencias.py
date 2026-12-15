# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Junta las licencias de lo que solo va en la versión de Mac (además de las de licencias/).

    python mac/licencias.py build/licencias-mac build/ffmpeg/fuentes

- PyObjC (MIT) y typing_extensions (PSF): se copian del paquete instalado, tal como vienen.
- LAME (LGPL), que va adentro de ffmpeg: de su código fuente.
- Dónde está el código fuente de ffmpeg y LAME, que la licencia LGPL pide ofrecer."""
import importlib.metadata as md
import shutil
import sys
from pathlib import Path

out, fuentes = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

for dist, nombre in (("pyobjc-core", "PyObjC-MIT.txt"), ("typing_extensions", "typing_extensions-PSF.txt")):
    d = md.distribution(dist)
    lic = [f for f in (d.files or []) if f.name.upper().startswith(("LICENSE", "COPYING"))]
    if not lic:
        sys.exit(f"ERROR: no encontré la licencia de {dist}")
    texto = "\n\n".join(Path(f.locate()).read_text(encoding="utf-8") for f in lic)
    (out / nombre).write_text(f"{dist} {d.version}\n\n{texto}", encoding="utf-8")
    print("licencia:", dist, d.version)

shutil.copy(fuentes / "LAME-COPYING.txt", out / "LAME-LGPL.txt")
(out / "FFmpeg-Mac-fuentes.txt").write_text(
    "La versión de Mac de YO-Tengo trae ffmpeg y ffprobe (FFmpeg 9.1, LGPL v3) compilados con LAME 3.100 (LGPL)\n"
    "para hacer mp3. Se compilaron sin partes GPL ni \"nonfree\".\n\n"
    "El código fuente exacto que se usó y el script que los compila (mac/ffmpeg.sh) están en cada versión\n"
    "publicada en https://github.com/skybar10/YO-Tengo/releases, en el archivo fuentes-ffmpeg-mac.tar.\n"
    "También en https://ffmpeg.org y https://lame.sourceforge.io.\n", encoding="utf-8")
print("ok", out)
