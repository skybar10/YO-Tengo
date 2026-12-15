# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Arma yotengo.icns (el ícono de Mac) con el mismo dibujo que tools/make_icon.py.

    python mac/icono.py build/yotengo.icns          (necesita Pillow y iconutil, de macOS)

Los íconos de Mac dejan un margen alrededor del dibujo (824 de 1024 px): así queda del mismo
tamaño que los demás en el Dock."""
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

out = Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp(prefix="yotengo-icono-"))
sys.argv = ["make_icon.py", str(tmp / "yotengo.ico")]
draw = runpy.run_path(str(Path(__file__).resolve().parent.parent / "tools" / "make_icon.py"))["draw"]

big = draw(1024)
canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
canvas.alpha_composite(big.resize((824, 824), Image.LANCZOS), (100, 100))
iconset = tmp / "yotengo.iconset"
iconset.mkdir()
for s in (16, 32, 128, 256, 512):
    canvas.resize((s, s), Image.LANCZOS).save(iconset / f"icon_{s}x{s}.png")
    canvas.resize((s * 2, s * 2), Image.LANCZOS).save(iconset / f"icon_{s}x{s}@2x.png")
out.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(out)], check=True)
print("ok", out)
