# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
"""Dibuja los QR de "apoyar" y los guarda en app/ui/qr.js (hace falta segno: pip install segno).

Las direcciones tienen que ser las mismas que SUPPORT en app/main.py."""
import json
from pathlib import Path

import segno

LINKS = {"cafecito": "https://cafecito.app/ni_codi", "kofi": "https://ko-fi.com/ni_codi"}
out = {}
for name, url in LINKS.items():
    rows = [list(r) for r in segno.make(url, error="m", micro=False).matrix]
    d = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            w = 0
            while x + w < len(row) and row[x + w]:
                w += 1
            if w:
                d.append(f"M{x} {y}h{w}v1h-{w}z")
            x += w or 1
    out[name] = {"n": len(rows), "d": "".join(d)}
js = "/* QR de apoyar a Ni_cO: lo genera tools/make_qr.py, no editar a mano */\nconst QR=" + json.dumps(out, separators=(",", ":")) + ";\n"
(Path(__file__).resolve().parent.parent / "app" / "ui" / "qr.js").write_text(js, encoding="utf-8", newline="\n")
print({k: v["n"] for k, v in out.items()}, len(js))
