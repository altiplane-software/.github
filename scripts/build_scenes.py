#!/usr/bin/env python3
"""Generate the tiled pixel-art banner used in profile/README.md.

Each scene is drawn on a small logical grid (W x H "pixels"), then emitted as
an SVG whose viewBox is that grid, so every tile is an integer-aligned <rect>.
Animation is pure CSS inside the SVG: GitHub serves README images through
<img>, which plays CSS animations but runs no scripts and receives no clicks.

Run:  python3 scripts/build_scenes.py   (writes profile/assets/scene-altiplane.svg)
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from pathlib import Path

# ---- content you will probably want to edit --------------------------------
CAPTION = "ALTIPLANE"
# -----------------------------------------------------------------------------

W, H, SCALE = 160, 60, 5
OUT = Path(__file__).resolve().parent.parent / "profile" / "assets"

# 3x5 bitmap font, one string per glyph, rows separated by spaces. Text is
# drawn as tiles because an SVG loaded via <img> cannot fetch web fonts.
FONT = {k: v.replace(" ", "") for k, v in {
    'A': '.#. #.# ### #.# #.#', 'B': '##. #.# ##. #.# ##.', 'C': '.## #.. #.. #.. .##',
    'D': '##. #.# #.# #.# ##.', 'E': '### #.. ##. #.. ###', 'F': '### #.. ##. #.. #..',
    'G': '.## #.. #.# #.# .##', 'H': '#.# #.# ### #.# #.#', 'I': '### .#. .#. .#. ###',
    'J': '..# ..# ..# #.# .#.', 'K': '#.# #.# ##. #.# #.#', 'L': '#.. #.. #.. #.. ###',
    'M': '#.# ### ### #.# #.#', 'N': '##. #.# #.# #.# #.#', 'O': '.#. #.# #.# #.# .#.',
    'P': '##. #.# ##. #.. #..', 'Q': '.#. #.# #.# ##. .##', 'R': '##. #.# ##. #.# #.#',
    'S': '.## #.. .#. ..# ##.', 'T': '### .#. .#. .#. .#.', 'U': '#.# #.# #.# #.# ###',
    'V': '#.# #.# #.# .#. .#.', 'W': '#.# #.# ### ### #.#', 'X': '#.# #.# .#. #.# #.#',
    'Y': '#.# #.# .#. .#. .#.', 'Z': '### ..# .#. #.. ###', '0': '### #.# #.# #.# ###',
    '1': '.#. ##. .#. .#. ###', '2': '##. ..# .#. #.. ###', '3': '##. ..# .#. ..# ##.',
    '4': '#.# #.# ### ..# ..#', '5': '### #.. ##. ..# ##.', '6': '.## #.. ### #.# ###',
    '7': '### ..# .#. .#. .#.', '8': '### #.# ### #.# ###', '9': '### #.# ### ..# ##.',
    ' ': '... ... ... ... ...', ',': '... ... ... .#. #..', '.': '... ... ... ... .#.',
    "'": '.#. .#. ... ... ...', ':': '... .#. ... .#. ...', '!': '.#. .#. .#. ... .#.',
    '/': '..# ..# .#. #.. #..', '-': '... ... ### ... ...', '@': '### #.# #.# #.. .##',
    '>': '#.. .#. ..# .#. #..', '<': '..# .#. #.. .#. ..#', '_': '... ... ... ... ###',
}.items()}
assert all(len(g) == 15 for g in FONT.values()), "glyphs must be 3x5"


class Canvas:
    """Ordered layers of tiles. A layer may carry a CSS class and inline style
    so it can be animated as one <g>."""

    def __init__(self) -> None:
        self.layers: list[tuple[str, str, dict[tuple[int, int], str]]] = []
        self.css: list[str] = []

    def layer(self, cls: str = "", style: str = "") -> dict[tuple[int, int], str]:
        px: dict[tuple[int, int], str] = {}
        self.layers.append((cls, style, px))
        return px

    # -- drawing helpers ------------------------------------------------------
    @staticmethod
    def rect(px, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                px[(xx, yy)] = color

    @staticmethod
    def sprite(px, x, y, rows, palette):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in palette:
                    px[(x + dx, y + dy)] = palette[ch]

    def text(self, s, x, y, color, scale=1, px=None, per_glyph_cls="", delay0=0.0, step=0.0):
        """Draw text into `px` (or a new layer). With per_glyph_cls each glyph
        gets its own layer with a staggered animation-delay (typewriter)."""
        if px is None and not per_glyph_cls:
            px = self.layer()
        for i, ch in enumerate(s.upper()):
            target = px
            if per_glyph_cls:
                target = self.layer(per_glyph_cls, f"animation-delay:{delay0 + i * step:.2f}s")
            gx = x + i * 4 * scale
            for cell, on in enumerate(FONT.get(ch, FONT[" "])):
                if on == "#":
                    cx, cy = cell % 3, cell // 3
                    self.rect(target, gx + cx * scale, y + cy * scale, scale, scale, color)

    @staticmethod
    def text_width(s, scale=1):
        return (len(s) * 4 - 1) * scale

    # -- output ---------------------------------------------------------------
    @staticmethod
    def _rects(px):
        """Merge tiles into horizontal runs per colour, then stack identical
        runs vertically. Keeps files small without changing the picture."""
        runs = defaultdict(list)  # (x, w, color) -> [y...]
        for y in sorted({p[1] for p in px}):
            row = sorted((x, c) for (x, yy), c in px.items() if yy == y)
            i = 0
            while i < len(row):
                x0, c = row[i]
                j = i
                while j + 1 < len(row) and row[j + 1] == (row[j][0] + 1, c):
                    j += 1
                runs[(x0, j - i + 1, c)].append(y)
                i = j + 1
        out = []
        for (x, w, c), ys in runs.items():
            ys.sort()
            start = prev = ys[0]
            for y in ys[1:] + [None]:
                if y is not None and y == prev + 1:
                    prev = y
                    continue
                out.append(f'<rect x="{x}" y="{start}" width="{w}" height="{prev - start + 1}" fill="{c}"/>')
                if y is not None:
                    start = prev = y
        return "".join(out)

    def svg(self, title):
        body = []
        for cls, style, px in self.layers:
            if not px:
                continue
            attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
            body.append(f"<g{attrs}>{self._rects(px)}</g>")
        css = "".join(self.css) + (
            # Respect reduced-motion users: stop everything.
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
            f'width="{W * SCALE}" height="{H * SCALE}" shape-rendering="crispEdges" '
            f'role="img" aria-label="{title}"><title>{title}</title>'
            f"<style>{css}</style>{''.join(body)}</svg>\n"
        )


def dither_bands(c: Canvas, px, y0, y1, colors):
    """Vertical gradient using hard bands with a checkerboard row between
    them, the usual way pixel art fakes a gradient."""
    n = len(colors)
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0) * (n - 1)
        i, f = int(t), t - int(t)
        for x in range(W):
            if i + 1 < n and 0.4 < f < 0.6 and (x + y) % 2 == 0:
                px[(x, y)] = colors[i + 1]
            else:
                px[(x, y)] = colors[min(i + (1 if f >= 0.6 else 0), n - 1)]


def caption(c: Canvas, s, fg="#e6edf3", bg="#0d1117", y0=53):
    strip = c.layer()
    c.rect(strip, 0, y0, W, H - y0, bg)
    c.text(s, (W - c.text_width(s)) // 2, y0 + 1, fg, px=strip)


# ----------------------------------------------------------------------------
def scene_altiplane() -> str:
    rnd = random.Random(7)  # fixed seed: regenerating gives the same sky
    c = Canvas()
    sky = c.layer()
    dither_bands(c, sky, 0, 46, ["#070b1f", "#0e1534", "#18234f", "#2a2f63"])

    c.css.append(
        "@keyframes tw{0%,100%{opacity:1}50%{opacity:.15}}"
        "@keyframes flick{0%,100%{opacity:1}48%{opacity:1}50%{opacity:.35}52%{opacity:1}}"
        "@keyframes bob{to{transform:translateY(-12px)}}"
        "@keyframes shoot{0%,88%{transform:translate(0,0);opacity:0}89%{opacity:1}"
        "100%{transform:translate(-60px,30px);opacity:0}}"
        "@keyframes blink{50%{opacity:0}}"
    )
    # Stars split into a few groups with different phases so twinkling looks random.
    groups = [c.layer("s%d" % g) for g in range(4)]
    for g in range(4):
        c.css.append(".s%d{animation:tw %.1fs steps(3) infinite;animation-delay:-%.1fs}" % (g, 2.4 + g * 0.7, g * 0.9))
    for _ in range(70):
        x, y = rnd.randrange(W), rnd.randrange(0, 30)
        groups[rnd.randrange(4)][(x, y)] = rnd.choice(["#ffffff", "#c9d1ff", "#ffeab0"])

    shoot = c.layer("sh")
    c.css.append(".sh{animation:shoot 9s linear infinite;animation-delay:2s;opacity:0}")
    for i in range(6):
        shoot[(110 + i, 4 - i // 2)] = "#ffffff" if i == 0 else "#8fa0ff"

    moon = c.layer()
    for y in range(-5, 6):
        for x in range(-5, 6):
            if x * x + y * y <= 25 and (x + 2) ** 2 + (y - 1) ** 2 > 16:
                moon[(24 + x, 9 + y)] = "#f2efd8"

    # Two mountain ridges: far (lighter, snow caps) and near (darker).
    far, near = c.layer(), c.layer()
    for x in range(W):
        ridge = 26 + 7 * math.sin(x / 17 + 1) + 3 * math.sin(x / 6.1)
        top = int(ridge)
        for y in range(top, 46):
            far[(x, y)] = "#e6ebff" if y < 25 and y - top < 2 else "#2c3570"
        ridge2 = 36 + 4 * math.sin(x / 11 + 3) + 2 * math.sin(x / 4.3)
        for y in range(int(ridge2), 46):
            near[(x, y)] = "#1b2150"

    ground = c.layer()
    c.rect(ground, 0, 46, W, 7, "#2a2036")
    for x in range(0, W, 5):
        ground[(x + (x // 5) % 3, 48 + (x // 5) % 3)] = "#3a2d4a"

    # The building: two finished floors with windows, an unfinished top floor.
    bld = c.layer()
    bx, by, bw = 92, 30, 26
    c.rect(bld, bx, by + 6, bw, 46 - by - 6, "#3a2f52")
    c.rect(bld, bx - 1, by + 6, bw + 2, 1, "#4b3f69")
    for col in range(bx, bx + bw + 1, 6):           # scaffold on the top floor
        c.rect(bld, col, by, 1, 6, "#6e6a86")
    c.rect(bld, bx, by, bw + 1, 1, "#6e6a86")
    c.rect(bld, bx, by + 3, bw + 1, 1, "#6e6a86")
    c.rect(bld, bx + 11, 42, 4, 4, "#1a1428")      # door
    lit = c.layer()
    dark = c.layer()
    flick = c.layer("fl")
    c.css.append(".fl{animation:flick 5s steps(1) infinite}")
    windows = [(bx + 3 + i * 6, row) for row in (33 + 6 - 1, 33 + 6 + 3) for i in range(4)]
    for n, (wx, wy) in enumerate(windows):
        target = flick if n == 5 else (lit if n in (1, 2, 6) else dark)
        c.rect(target, wx, wy, 3, 2, "#ffd27a" if target is not dark else "#241d36")

    # Tower crane lifting a block to the top floor.
    crane = c.layer()
    mx = 126
    for y in range(12, 46):
        crane[(mx, y)] = crane[(mx + 2, y)] = "#d29922"
        if y % 3 == 0:
            crane[(mx + 1, y)] = "#d29922"
    c.rect(crane, 98, 11, 42, 1, "#d29922")
    for x in range(98, 140, 3):
        crane[(x, 10)] = "#d29922"
    c.rect(crane, 134, 12, 5, 3, "#6e6a86")          # counterweight
    c.rect(crane, mx - 1, 8, 5, 3, "#d29922")         # cab
    beacon = c.layer("bc")
    c.css.append(".bc{animation:blink 1.4s steps(1) infinite}")
    beacon[(mx + 1, 7)] = "#ff4d4d"
    # The block rises 12 tiles while the cable shortens by the same amount.
    # Both use the same duration and steps(12) so they stay in lock-step;
    # the cable scales from its top edge (transform-box:fill-box).
    hook_x, rise = 104, 12
    c.css.append(
        "@keyframes reel{from{transform:scaleY(1)}to{transform:scaleY(%.4f)}}"
        ".cable{transform-box:fill-box;transform-origin:top;animation:reel 4s steps(%d) infinite alternate}"
        ".lift{animation:bob 4s steps(%d) infinite alternate}" % (1 / (rise + 1), rise, rise)
    )
    cable = c.layer("cable")
    c.rect(cable, hook_x, 12, 1, rise + 1, "#9aa4ae")
    lift = c.layer("lift")
    c.rect(lift, hook_x - 3, 25, 7, 4, "#7a5c9e")     # the block being lifted
    c.rect(lift, hook_x - 3, 25, 7, 1, "#9b7bc4")

    caption(c, CAPTION, fg="#ffd27a", bg="#070b1f")
    return c.svg("Night on the altiplano: a building going up under the stars. " + CAPTION.title())


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, fn in [("scene-altiplane", scene_altiplane)]:
        path = OUT / f"{name}.svg"
        path.write_text(fn())
        print(f"{path.relative_to(OUT.parent)}  {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
