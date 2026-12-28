#!/usr/bin/env python3
"""Convierte una foto en la cuadrícula de píxeles rojos de la tarjeta hero.
Uso (en tu computadora, requiere Pillow):  python3 scripts/pixelar_foto.py mi_foto.jpg
Genera assets/avatar.json; luego ejecuta scripts/build_profile.py."""
import sys, json, os
from PIL import Image, ImageOps
N = 24
im = ImageOps.fit(Image.open(sys.argv[1]).convert("L"), (N, N), Image.LANCZOS, centering=(.5, .4))
im = ImageOps.autocontrast(im, cutoff=2)
px = [[im.getpixel((c, r)) / 255 for c in range(N)] for r in range(N)]
# fondo claro conectado a los bordes -> transparente
seen, stack = set(), [(r, c) for r in range(N) for c in range(N) if r in (0, N-1) or c in (0, N-1)]
while stack:
    r, c = stack.pop()
    if (r, c) in seen or not (0 <= r < N and 0 <= c < N) or px[r][c] < .8: continue
    seen.add((r, c)); stack += [(r+1, c), (r-1, c), (r, c+1), (r, c-1)]
rows = [[0 if (r, c) in seen else round(.10 + .90 * px[r][c], 2) for c in range(N)] for r in range(N)]
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "avatar.json")
json.dump({"n": N, "rows": rows}, open(out, "w")); print("escrito", out)
