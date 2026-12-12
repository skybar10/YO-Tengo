"""Genera yotengo.ico (isotipo 1.6.1: la mano girada 60° a la izquierda, tres ondas quietas y el punto rojo)."""
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(sys.argv[1])
SS = 1024  # supermuestreo
RED = (255, 59, 48, 255)


def stroke_arc(im, cx, cy, R, W, a0, a1, col, op):
    layer = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    Ro = R + W / 2  # PIL pinta el trazo hacia adentro del borde; en SVG va centrado en el radio
    ld.arc((cx - Ro, cy - Ro, cx + Ro, cy + Ro), a0, a1, fill=col, width=round(W))
    for ang in (a0, a1):  # puntas redondeadas
        a = math.radians(ang)
        rm = R
        px, py = cx + rm * math.cos(a), cy + rm * math.sin(a)
        ld.ellipse((px - W / 2, py - W / 2, px + W / 2, py + W / 2), fill=col)
    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * op)))
    return Image.alpha_composite(im, layer)


def draw(size):
    im = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = SS * 0.04
    d.rounded_rectangle((pad, pad, SS - pad, SS - pad), radius=SS * 0.23, fill=(16, 16, 19, 255),
                        outline=(255, 255, 255, 34), width=max(4, SS // 128))
    small = size <= 32
    unit = SS * (0.82 if small else 0.68) / 32          # unidades del viewBox de 32
    cx, cy = SS / 2 - (15.55 - 11.5) * unit, SS / 2      # el dibujo centrado en x=15.55 del viewBox
    col = (242, 242, 242, 255)
    # (radio, trazo, opacidad, desde, hasta): el primero es la mano (dedo, pulgar y palma), girada 60° a la izquierda
    arcs = [(5.28, 3.2, 1.0, -110, 155), (9.68, 2.5, 0.6, -50, 55), (14.08, 1.8, 0.32, -50, 55)]
    if small:  # en tamaños chicos, trazos más gruesos y más contraste
        arcs = [(5.28, 3.8, 1.0, -110, 155), (9.68, 3.2, 0.75, -50, 55), (14.08, 2.6, 0.5, -50, 55)]
    for r, w, op, a0, a1 in arcs:
        im = stroke_arc(im, cx, cy, r * unit, w * unit, a0, a1, col, op)
    dot = (2.4 if small else 2.1) * unit
    ImageDraw.Draw(im).ellipse((cx - dot, cy - dot, cx + dot, cy + dot), fill=RED)
    return im.resize((size, size), Image.LANCZOS)


sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
imgs = [draw(s) for s in sizes]
imgs[-1].save(OUT, format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[:-1])
imgs[-1].save(OUT.with_suffix(".png"))
print("ok", OUT)
