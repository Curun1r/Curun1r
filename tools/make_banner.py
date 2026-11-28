"""Generate the profile banners (light "quiet morning" and dark "quiet night").

The illustration is real pixel art: every pixel is a 5x5 square on a fixed grid,
drawn with crisp edges, so the SVG stays sharp at any size. Text is converted to
outlines so it looks the same for every viewer.

Requires: fonttools (pip install fonttools). Fonts are read from macOS system paths.
Usage: python tools/make_banner.py
"""

from __future__ import annotations

import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection, TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

W, H = 1200, 400
CELL = 5
GW, GH = W // CELL, H // CELL

GEORGIA = "/System/Library/Fonts/Supplemental/Georgia.ttf"
HELVETICA_NEUE = "/System/Library/Fonts/HelveticaNeue.ttc"

# --------------------------------------------------------------------------- palettes

LIGHT = dict(
    bg="#f6f3eb", dust="#c9cfbf", eyebrow="#58694f", title="#a45940", name="#5f6a5b",
    slash="#afb4a6", rule="#58694f",
    wall="#f3e4d1", wall_edge="#ead6be",
    cap="#efe4cf", cap_hl="#faf3e4", cap_dk="#cdb898",
    frame="#e8d8bb", frame_dk="#c9b08a", blind="#dccdb4", mullion="#b9a27f",
    sky=["#e3e0eb", "#ebdde1", "#f3d9cc", "#f8d3b3", "#f9cb9c"],
    sun="#f8c46c", sun_hl="#fbd894", moon_dk=None, star=None,
    cloud="#f5b896", cloud2="#aaa6d2",
    bld_far="#b3b4dc", bld="#9196c8", win_on="#f6d6a4", win_off="#7e84ba",
    tree="#617c56", tree_hl="#768f5f", tree_dk="#4e6747",
    desk="#c99070", desk_hl="#d9a47f", desk_front="#b57d5b", desk_dk="#996449",
    leg="#a87756", leg_dk="#916246",
    shelf="#b8714c", shelf_hl="#cf8a5d", shelf_dk="#8e5137",
    orb="#3d4352", orb_dk="#272b33", orb_tint="#525c74", orb_hl="#a7b0c2",
    tower="#40434a", tower_hl="#5c6068",
    pic_frame="#5a463a", pic_sky="#c3cfdc", pic_fog="#eef0f1", pic_mtn="#8e9aaa",
    pic_rock="#3b3d42", pic_man="#26282d",
    lamp="#e6a548", lamp_hl="#f5c46d", lamp_dk="#b87a2f", glow=None, glow2=None,
    laptop="#c8cbd2", laptop_dk="#9da1aa", bezel="#5f636c", screen="#9a9fd6",
    screen_hl="#b6b9e6", code=["#f3e3cf", "#e6a548", "#c9d6b0", "#f5b896"],
    book1="#7d9462", book1_dk="#5f7549", book2="#b8654a", book2_dk="#924a35", pages="#f6ead5",
    tt="#9a5a3a", tt_hl="#b06d45", tt_dk="#77432b", record="#2e3034", label="#c96a47",
    arm="#d6b16a",
    snake="#7a9862", snake_dk="#3d5230", snake_spot="#e3b45f", snake_belly="#f1dfb8",
    eye="#2a2a2a",
    mug="#f4ece0", mug_dk="#d7cbb8", mug_band="#b8654a",
)

DARK = dict(
    bg="#171c19", dust="#323b35", eyebrow="#9fb293", title="#e08f6d", name="#c3c8b8",
    slash="#5d6658", rule="#9fb293",
    wall="#2f2b2d", wall_edge="#262325",
    cap="#4a403a", cap_hl="#5b4f46", cap_dk="#342d29",
    frame="#433a35", frame_dk="#2f2926", blind="#3b3430", mullion="#2b2522",
    sky=["#1c1f38", "#22243f", "#2a2846", "#342d4e", "#3f3354"],
    sun="#f1e3bd", sun_hl="#fbf2d9", moon_dk="#cdbf9c", star="#f1e3bd",
    cloud="#4a3f5e", cloud2="#3b3659",
    bld_far="#34375c", bld="#282b4b", win_on="#f2c46d", win_off="#30335a",
    tree="#1f2e27", tree_hl="#2a3b31", tree_dk="#18241e",
    desk="#6e4634", desk_hl="#86573f", desk_front="#5e3b2b", desk_dk="#482d21",
    leg="#523324", leg_dk="#43291d",
    shelf="#6e412d", shelf_hl="#8a5338", shelf_dk="#4e2d1f",
    orb="#23262f", orb_dk="#121418", orb_tint="#6b3527", orb_hl="#e58a55",
    tower="#17181b", tower_hl="#2b2d33",
    pic_frame="#221a16", pic_sky="#4d5668", pic_fog="#7d8590", pic_mtn="#3e4757",
    pic_rock="#1d1e22", pic_man="#141518",
    lamp="#e6a548", lamp_hl="#f5c46d", lamp_dk="#a86c27", glow="#4a3d33", glow2="#5e4b38",
    laptop="#6c6f77", laptop_dk="#4c4f57", bezel="#232429", screen="#3c4170",
    screen_hl="#4b5185", code=["#f3e3cf", "#f2c46d", "#a9c08e", "#f0a585"],
    book1="#4f6340", book1_dk="#3c4c31", book2="#86452f", book2_dk="#683424", pages="#bfae92",
    tt="#5e3724", tt_hl="#734430", tt_dk="#45281a", record="#141518", label="#b35b3c",
    arm="#b8955a",
    snake="#5d7a4b", snake_dk="#435b36", snake_spot="#e0ae58", snake_belly="#d9c7a0",
    eye="#101010",
    mug="#c9bfb0", mug_dk="#a59a89", mug_band="#a2533a",
)

# --------------------------------------------------------------------------- pixel canvas


class Grid:
    def __init__(self) -> None:
        self.px: dict[tuple[int, int], str] = {}

    def set(self, x: int, y: int, c: str | None) -> None:
        if c and 0 <= x < GW and 0 <= y < GH:
            self.px[(x, y)] = c

    def rect(self, x: int, y: int, w: int, h: int, c: str | None) -> None:
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.set(i, j, c)

    def disc(self, cx: float, cy: float, r: float, c: str | None) -> None:
        for j in range(int(cy - r - 1), int(cy + r + 2)):
            for i in range(int(cx - r - 1), int(cx + r + 2)):
                if (i + 0.5 - cx) ** 2 + (j + 0.5 - cy) ** 2 <= r * r:
                    self.set(i, j, c)

    def line(self, x0: int, y0: int, x1: int, y1: int, c: str, w: int = 1) -> None:
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(n + 1):
            x = round(x0 + (x1 - x0) * s / n)
            y = round(y0 + (y1 - y0) * s / n)
            self.rect(x, y, w, w, c)

    def sprite(self, x: int, y: int, art: str, colors: dict[str, str | None]) -> None:
        for j, row in enumerate(art.strip("\n").split("\n")):
            for i, ch in enumerate(row):
                if ch in colors:
                    self.set(x + i, y + j, colors[ch])

    def to_svg(self) -> str:
        """Merge pixels into horizontal runs, then stack identical runs vertically."""
        runs: dict[tuple[int, int, int, str], int] = {}
        open_runs: dict[tuple[int, int, str], tuple[int, int, int, str]] = {}
        for y in range(GH):
            x = 0
            row_runs = []
            while x < GW:
                c = self.px.get((x, y))
                if c is None:
                    x += 1
                    continue
                x0 = x
                while x < GW and self.px.get((x, y)) == c:
                    x += 1
                row_runs.append((x0, x - x0, c))
            next_open = {}
            for x0, w, c in row_runs:
                key = (x0, w, c)
                if key in open_runs:
                    start = open_runs[key]
                    runs[start] += 1
                    next_open[key] = start
                else:
                    start = (x0, y, w, c)
                    runs[start] = 1
                    next_open[key] = start
            open_runs = next_open
        by_color: dict[str, list[str]] = {}
        for (x, y, w, c), h in runs.items():
            by_color.setdefault(c, []).append(f"M{x * CELL} {y * CELL}h{w * CELL}v{h * CELL}h-{w * CELL}z")
        return "\n".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in by_color.items())


# --------------------------------------------------------------------------- scene

TOWER = """
a.a.a
a.a.a
aaaaa
.aaa.
.aha.
.aaa.
.aaa.
.aha.
.aaa.
aaaaa
aaaaa
"""

SNAKE = """
..........dddd....
.........dsssed...
.........dssssd...
..........ddssd...
............dsd...
....ddddddddsd....
...dsgssgsssgsd...
..dsssdddddsssd...
..dsgsssgsssgssd..
...dbbbbbbbbbbd...
....dddddddddd....
"""

PALANTIR = """
..ddddd..
.dssssgd.
dshhssggd
dshsssggd
dssssgggd
dsssgggsd
.dsssssd.
..ddddd..
.bbbbbbb.
"""

WANDERER = """
.p.
ppp
ppp
.p.
p.p
"""


def scene(g: Grid, p: dict, night: bool) -> None:
    rnd = random.Random(7)

    # wall backdrop with stepped, slightly irregular edges
    g.rect(115, 9, 121, 58, p["wall"])
    for i, cut in enumerate([6, 4, 3, 2, 1, 1]):
        g.rect(115, 9 + i, cut, 1, None)
        for x in range(115, 115 + cut):
            g.px.pop((x, 9 + i), None)
    for x in range(115, 236):
        if rnd.random() < 0.35:
            g.px.pop((x, 66), None)
    g.rect(115, 64, 121, 1, p["wall_edge"])

    # lamp glow on the wall at night
    if night:
        for j in range(30, 66):
            for i in range(116, 160):
                d = ((i + 0.5 - 134) ** 2 + (j + 0.5 - 50) ** 2) ** 0.5
                if d < 5 or (d < 8 and (i + j) % 2 == 0):
                    g.set(i, j, p["glow2"])
                elif d < 11 or (d < 15 and (i + j) % 2 == 0):
                    g.set(i, j, p["glow"])

    # ---- window
    g.rect(149, 12, 83, 39, p["frame"])
    g.rect(147, 10, 87, 3, p["cap"])
    g.rect(147, 10, 87, 1, p["cap_hl"])
    g.rect(147, 12, 87, 1, p["cap_dk"])
    g.rect(152, 13, 77, 2, p["blind"])
    g.rect(152, 15, 77, 1, p["frame_dk"])

    gx0, gy0, gx1, gy1 = 153, 16, 228, 48  # glass, exclusive end
    band_h = (gy1 - gy0) / len(p["sky"])
    for y in range(gy0, gy1):
        b = min(int((y - gy0) / band_h), len(p["sky"]) - 1)
        for x in range(gx0, gx1):
            c = p["sky"][b]
            # dither the first row of each band into the previous one
            if b > 0 and int((y - gy0 - 1) / band_h) < b and (x + y) % 2 == 0:
                c = p["sky"][b - 1]
            g.set(x, y, c)

    if night:
        for _ in range(26):
            g.set(rnd.randrange(gx0, gx1), rnd.randrange(gy0, gy0 + 16), p["star"])
        g.disc(165, 25, 4.2, p["sun"])
        g.disc(166.6, 24, 3.4, None)  # carve crescent
        g.disc(165, 25, 4.2, None)
        g.disc(165, 25, 4.2, p["sun"])
        g.disc(167.2, 23.6, 3.6, p["sky"][1])
        g.rect(163, 24, 1, 1, p["moon_dk"])
        g.rect(162, 27, 1, 1, p["moon_dk"])
    else:
        g.disc(165, 27, 4.6, p["sun"])
        g.disc(164, 26, 2.2, p["sun_hl"])

    # clouds
    g.rect(170, 20, 9, 1, p["cloud"])
    g.rect(168, 21, 14, 1, p["cloud"])
    g.rect(184, 21, 2, 1, p["cloud"])
    g.rect(157, 21, 3, 1, p["cloud"])
    g.rect(207, 22, 7, 1, p["cloud2"])
    g.rect(203, 23, 14, 1, p["cloud2"])
    g.rect(200, 23, 2, 1, p["cloud2"])

    # skyline: far layer, then near layer with windows
    far = [(154, 6, 31), (162, 5, 35), (171, 7, 29), (180, 6, 33), (193, 6, 31),
           (201, 8, 27), (213, 6, 32), (221, 6, 28)]
    near = [(153, 5, 37), (159, 7, 33), (169, 5, 38), (175, 8, 31), (184, 5, 36),
            (191, 7, 34), (199, 5, 38), (205, 9, 29), (216, 7, 34), (224, 4, 37)]
    for x, w, top in far:
        g.rect(x, top, w, gy1 - top, p["bld_far"])
    for x, w, top in near:
        g.rect(x, top, w, gy1 - top, p["bld"])
        for wy in range(top + 2, gy1 - 4, 2):
            for wx in range(x + 1, x + w - 1, 2):
                on = rnd.random() < (0.45 if night else 0.3)
                g.set(wx, wy, p["win_on"] if on else p["win_off"])
    g.rect(209, 25, 1, 4, p["bld"])  # antenna
    g.rect(180, 27, 1, 4, p["bld"])

    # treeline
    for x in range(gx0, gx1):
        h = 3 + int(2.2 * (1 + __import__("math").sin(x * 0.55) * __import__("math").cos(x * 0.23))) + rnd.randint(0, 1)
        g.rect(x, gy1 - h, 1, h, p["tree"])
        g.set(x, gy1 - h, p["tree_hl"])
        if x % 3 == 0:
            g.set(x, gy1 - 1, p["tree_dk"])

    # mullion and sill
    g.rect(189, 15, 2, 34, p["mullion"])
    g.rect(147, 48, 87, 2, p["cap"])
    g.rect(147, 48, 87, 1, p["cap_hl"])
    g.rect(149, 50, 83, 1, p["cap_dk"])

    # ---- shelf, palantir, books, tower
    g.rect(117, 22, 31, 1, p["shelf_hl"])
    g.rect(117, 23, 31, 2, p["shelf"])
    g.rect(118, 25, 29, 1, p["shelf_dk"])

    # palantir on a small stand, then a few books standing on the shelf
    g.sprite(119, 13, PALANTIR, {"d": p["orb_dk"], "s": p["orb"], "g": p["orb_tint"],
                                 "h": p["orb_hl"], "b": p["tower"]})
    for x, w, top, c in [(131, 2, 15, p["book2"]), (133, 2, 16, p["book1"]), (135, 2, 14, p["lamp_dk"])]:
        g.rect(x, top, w, 22 - top, c)
        g.rect(x, top + 1, w, 1, p["pages"])

    g.sprite(139, 11, TOWER, {"a": p["tower"], "h": p["tower_hl"]})

    # ---- painting (wanderer above a sea of fog)
    px0, py0, pw, ph = 127, 27, 15, 12
    g.rect(px0, py0, pw, ph, p["pic_frame"])
    g.rect(px0 + 1, py0 + 1, pw - 2, ph - 2, p["pic_sky"])
    g.rect(px0 + 2, py0 + 4, 3, 1, p["pic_mtn"])
    g.rect(px0 + 9, py0 + 3, 4, 2, p["pic_mtn"])
    g.rect(px0 + 1, py0 + 5, pw - 2, 2, p["pic_fog"])
    g.rect(px0 + 1, py0 + 7, pw - 2, 1, p["pic_mtn"])
    g.rect(px0 + 1, py0 + 8, pw - 2, 1, p["pic_fog"])
    g.rect(px0 + 4, py0 + 8, 8, 3, p["pic_rock"])
    g.rect(px0 + 1, py0 + 9, 4, 2, p["pic_rock"])
    g.sprite(px0 + 6, py0 + 3, WANDERER, {"p": p["pic_man"]})

    # ---- desk
    g.rect(117, 55, 117, 1, p["desk_hl"])
    g.rect(117, 56, 117, 2, p["desk_front"])
    g.rect(117, 58, 117, 1, p["desk_dk"])
    for lx in (121, 228):
        g.rect(lx, 59, 3, 8, p["leg"])
        g.rect(lx + 2, 59, 1, 8, p["leg_dk"])

    # ---- lamp
    g.rect(121, 53, 9, 2, p["lamp_dk"])
    g.rect(122, 52, 7, 1, p["lamp"])
    g.rect(125, 47, 1, 5, p["lamp"])
    g.rect(126, 47, 1, 5, p["lamp_dk"])
    g.rect(124, 45, 3, 2, p["lamp_dk"])
    g.line(126, 45, 131, 40, p["lamp"])
    g.rect(131, 39, 2, 2, p["lamp_dk"])
    shade = """
...aab...
..aaaabb.
.aaaaaabb
aaaaaaabb
hhhhhhhh.
"""
    g.sprite(130, 40, shade, {"a": p["lamp"], "b": p["lamp_dk"], "h": p["lamp_hl"]})
    if night:
        g.rect(131, 45, 6, 1, "#fff1c9")

    # ---- mug
    g.rect(143, 50, 5, 5, p["mug"])
    g.rect(143, 52, 5, 1, p["mug_band"])
    g.rect(147, 50, 1, 5, p["mug_dk"])
    g.rect(148, 51, 1, 1, p["mug_dk"])
    g.rect(149, 52, 1, 1, p["mug_dk"])
    g.rect(148, 53, 1, 1, p["mug_dk"])

    # ---- laptop
    g.rect(155, 38, 22, 15, p["bezel"])
    g.rect(156, 39, 20, 13, p["screen"])
    for i in range(6):  # glare stripe
        g.set(170 + i // 2 - 3 + i, 39 + 12 - i * 2, p["screen_hl"])
        g.set(171 + i // 2 - 3 + i, 39 + 12 - i * 2, p["screen_hl"])
    code = [(158, 41, 6, 1), (165, 41, 4, 0), (160, 43, 8, 2), (160, 45, 5, 3),
            (166, 45, 3, 1), (160, 47, 7, 2), (158, 49, 4, 0)]
    for x, y, w, ci in code:
        g.rect(x, y, w, 1, p["code"][ci])
    g.rect(152, 53, 28, 1, p["laptop"])
    g.rect(151, 54, 30, 1, p["laptop_dk"])
    g.rect(163, 53, 6, 1, p["laptop_dk"])

    # ---- python, curled up next to the laptop
    g.sprite(180, 44, SNAKE, {"s": p["snake"], "d": p["snake_dk"], "g": p["snake_spot"],
                              "b": p["snake_belly"], "e": p["eye"]})

    # ---- books
    g.rect(197, 52, 15, 3, p["book1"])
    g.rect(197, 54, 15, 1, p["book1_dk"])
    g.rect(211, 52, 1, 3, p["pages"])
    g.rect(199, 49, 12, 3, p["book2"])
    g.rect(199, 51, 12, 1, p["book2_dk"])
    g.rect(210, 49, 1, 3, p["pages"])

    # ---- turntable
    g.rect(215, 51, 18, 4, p["tt"])
    g.rect(215, 51, 18, 1, p["tt_hl"])
    g.rect(215, 54, 18, 1, p["tt_dk"])
    g.rect(217, 50, 11, 2, p["record"])
    g.rect(216, 51, 13, 1, p["record"])
    g.rect(221, 50, 3, 1, p["label"])
    g.rect(230, 48, 2, 2, p["arm"])
    g.line(230, 49, 226, 51, p["arm"])
    g.rect(231, 53, 1, 1, p["label"])


def dust(g: Grid, p: dict) -> None:
    for x, y in [(14, 20), (98, 14), (60, 66), (104, 58), (10, 72), (92, 40), (44, 10)]:
        g.set(x, y, p["dust"])


# --------------------------------------------------------------------------- text


def text_path(font: TTFont, text: str, x: float, y: float, size: float, tracking: float = 0.0) -> str:
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    s = size / upm
    out = []
    cx = x
    for ch in text:
        name = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[name].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
        out.append(pen.getCommands())
        cx += gs[name].width * s + tracking * size
    return "".join(out), cx


def build(p: dict, night: bool) -> str:
    georgia = TTFont(GEORGIA)
    coll = TTCollection(HELVETICA_NEUE)
    neue_medium = next(f for f in coll.fonts if f["name"].getDebugName(4) == "Helvetica Neue Medium")

    g = Grid()
    scene(g, p, night)
    dust(g, p)

    x0 = 76
    eyebrow, _ = text_path(neue_medium, "PYTHON BACKEND DEVELOPER", x0 + 42, 159, 17, tracking=0.12)
    title, _ = text_path(georgia, "Curunir", x0 - 5, 253, 104, tracking=-0.03)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Curunir — Python backend developer. A pixel-art desk by the window{' at night' if night else ' in the morning'}.">
<rect width="{W}" height="{H}" rx="14" fill="{p['bg']}"/>
<g shape-rendering="crispEdges">
<g transform="translate(0 {CELL * 2})">
{g.to_svg()}
</g>
<rect x="{x0}" y="151" width="30" height="2" fill="{p['rule']}"/>
</g>
<path fill="{p['eyebrow']}" d="{eyebrow}"/>
<path fill="{p['title']}" d="{title}"/>
</svg>
"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "curunir-banner-light.svg").write_text(build(LIGHT, night=False))
    (OUT / "curunir-banner-dark.svg").write_text(build(DARK, night=True))
    print("written", *(f.name for f in OUT.glob("*.svg")))


if __name__ == "__main__":
    main()
