#!/usr/bin/env python3
"""Dessine la feuille de textures des interfaces (textures/gui/ledger.png) en double résolution : 512×512 pour une
mise en page de 256×256 « pixels d'interface » (UiKit dessine chaque pixel d'interface avec 2×2 texels). Cadre en
bois et laiton, parchemin, cartes, onglets de cuir cousus, boutons, emplacements, barres, médaillons, sceau de cire,
icônes, rose des vents, épingles, fleuron de séparation.

Les coordonnées (en pixels d'interface) doivent rester celles de client/screen/UiKit.java.

Usage : python3 tools/gui.py [--preview]   (--preview : maquette de l'interface dans /tmp/ledger_preview.png)
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'chroniclecaravans', 'textures', 'gui', 'ledger.png')

S = 2            # texels per interface pixel
SS = 4           # supersampling for the smooth shapes
rnd = random.Random(1234)

WOOD_OUT = (28, 17, 10)
WOOD_D = (62, 40, 24)
WOOD_M = (96, 64, 38)
WOOD_L = (128, 88, 54)
WOOD_HL = (160, 116, 74)
BRASS_D = (104, 72, 26)
BRASS_M = (180, 138, 60)
BRASS_L = (240, 208, 126)
PAPER = (236, 220, 182)
INK = (59, 42, 26)


def clamp(v):
    return max(0, min(255, int(round(v))))


def mul(c, k, a=255):
    return (clamp(c[0] * k), clamp(c[1] * k), clamp(c[2] * k), a)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def rgba(c, a=255):
    return tuple(c[:3]) + (a,)


img = Image.new('RGBA', (256 * S, 256 * S), (0, 0, 0, 0))
px = img.load()


def put(x, y, c):
    """One texel (texel coordinates)."""
    if len(c) == 3:
        c = c + (255,)
    px[x, y] = c


def periodic_noise(w, h, cells_x, cells_y, seed):
    """Value noise that tiles over w×h, with the given number of lattice cells on each side."""
    r = random.Random(seed)
    grid = [[r.random() for _ in range(cells_x)] for _ in range(cells_y)]

    def smooth(t):
        return t * t * (3 - 2 * t)

    out = [[0.0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            gx, gy = x * cells_x / w, y * cells_y / h
            x0, y0 = int(gx), int(gy)
            tx, ty = smooth(gx - x0), smooth(gy - y0)
            a = grid[y0 % cells_y][x0 % cells_x]
            b = grid[y0 % cells_y][(x0 + 1) % cells_x]
            c = grid[(y0 + 1) % cells_y][x0 % cells_x]
            d = grid[(y0 + 1) % cells_y][(x0 + 1) % cells_x]
            out[y][x] = (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty
    return out


def smooth_shape(w, h, draw):
    """A smooth (anti-aliased) drawing of w×h interface pixels: `draw(d, k)` draws with k texels·SS per pixel."""
    k = S * SS
    big = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0))
    draw(ImageDraw.Draw(big), k)
    return big.resize((w * S, h * S), Image.LANCZOS)


def paste(part, ox, oy):
    """Pastes a texel image at interface position (ox, oy)."""
    img.alpha_composite(part, (ox * S, oy * S))


# ------------------------------------------------------------------ parchment tile (64,0,64,64)
def paper_tile(ox, oy):
    n = 64 * S
    n1 = periodic_noise(n, n, 4, 4, 7)
    n2 = periodic_noise(n, n, 16, 16, 8)
    n3 = periodic_noise(n, n, 48, 48, 9)
    for y in range(n):
        for x in range(n):
            k = 0.952 + 0.05 * n1[y][x] + 0.026 * n2[y][x] + 0.014 * n3[y][x] + rnd.uniform(-0.008, 0.008)
            put(ox * S + x, oy * S + y, mul(PAPER, k))
    # Fibres (thin, mostly along the page) and a few specks of age
    for _ in range(46):
        x, y = rnd.randrange(n), rnd.randrange(n)
        length = rnd.randint(3, 9)
        horizontal = rnd.random() < 0.72
        slope = rnd.uniform(-0.25, 0.25)
        for i in range(length):
            xx = (x + (i if horizontal else round(i * slope))) % n
            yy = (y + (round(i * slope) if horizontal else i)) % n
            r, g, b, a = px[ox * S + xx, oy * S + yy]
            put(ox * S + xx, oy * S + yy, mul((r, g, b), 0.955))
    for _ in range(18):
        x, y = rnd.randrange(n), rnd.randrange(n)
        r, g, b, a = px[ox * S + x, oy * S + y]
        put(ox * S + x, oy * S + y, mul((r, g, b), 0.86))


paper_tile(64, 0)


# ------------------------------------------------------------------ wooden frame (0,0,48,48), border 12
def wood_frame(ox, oy, size=48, border=12):
    n, b = size * S, border * S
    mid = n - 2 * b                     # the part the nine-slice repeats: grain tiles over it
    grain = periodic_noise(mid, b, 3, 3, 11)
    fine = periodic_noise(mid, b, 12, 6, 12)
    for y in range(n):
        for x in range(n):
            d = min(x, y, n - 1 - x, n - 1 - y)
            if d >= b:
                continue
            # Which side this texel belongs to (a mitre joint at 45° in the corners)
            dt, db, dl, dr = y, n - 1 - y, x, n - 1 - x
            side = min((dt, 0), (db, 1), (dl, 2), (dr, 3))[1]
            along = (x - b) % mid if side < 2 else (y - b) % mid
            across = d
            g = grain[across % b][along]
            f = fine[across % b][along]
            # Grain lines run along the plank: they wave a little with the noise
            stripe = 0.5 + 0.5 * math.sin(across * 1.15 + g * 4.2 + 1.3 * math.sin(along * 2 * math.pi / mid + g * 2))
            knot = 0.5 + 0.5 * math.sin(across * 2.7 + f * 6)
            base = lerp(WOOD_M, WOOD_L, 0.5 * stripe + 0.22 * g + 0.1 * knot)
            if across <= 1:
                c = rgba(WOOD_OUT)
            elif across == 2:
                c = mul(base, 1.28 if side in (0, 2) else 0.9)
            elif across == b - 7:
                c = mul(base, 0.62)
            elif across == b - 6:
                c = rgba(BRASS_D)
            elif across == b - 5:
                c = rgba(BRASS_L)
            elif across == b - 4:
                c = rgba(BRASS_M)
            elif across == b - 3:
                c = rgba(BRASS_D)
            elif across >= b - 2:
                c = mul(PAPER, 0.6 if across == b - 2 else 0.74)
            else:
                shade = 1.05 if side in (0, 2) else 0.93
                c = mul(base, shade)
            # The mitre line, in the corners only (never repeated)
            if (x < b or x >= n - b) and (y < b or y >= n - b):
                if abs(dt - dl) == 0 or abs(db - dr) == 0 or abs(dt - dr) == 0 or abs(db - dl) == 0:
                    if 2 < across < b - 7:
                        c = mul(c, 0.7)
            put(ox * S + x, oy * S + y, c)

    # Brass corner plates with two round rivets, engraved border
    def plate(d, k):
        s = 9 * k
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=k * 1.2, fill=rgba(BRASS_D))
        d.rounded_rectangle([k * 0.5, k * 0.5, s - 1 - k * 0.5, s - 1 - k * 0.5], radius=k, fill=rgba(BRASS_M))
        d.polygon([(k * 0.5, k * 0.5), (s - k, k * 0.5), (k * 0.5, s - k)], fill=rgba(lerp(BRASS_M, BRASS_L, 0.55)))
        d.rounded_rectangle([k * 1.5, k * 1.5, s - 1 - k * 1.5, s - 1 - k * 1.5], radius=k * 0.6, outline=rgba(BRASS_D, 170), width=max(1, k // 4))
        for cx, cy in ((3.0, 3.0), (6.0, 6.0)):
            r = 1.05 * k
            d.ellipse([cx * k - r, cy * k - r, cx * k + r, cy * k + r], fill=rgba(BRASS_D))
            r2 = 0.8 * k
            d.ellipse([cx * k - r2, cy * k - r2, cx * k + r2, cy * k + r2], fill=rgba(BRASS_L))
            r3 = 0.35 * k
            d.ellipse([cx * k - r3 - 0.25 * k, cy * k - r3 - 0.25 * k, cx * k + r3 - 0.25 * k, cy * k + r3 - 0.25 * k], fill=(255, 246, 214, 255))

    corner = smooth_shape(9, 9, plate)
    paste(corner, ox, oy)
    paste(corner.transpose(Image.FLIP_LEFT_RIGHT), ox + size - 9, oy)
    paste(corner.transpose(Image.FLIP_TOP_BOTTOM), ox, oy + size - 9)
    paste(corner.transpose(Image.ROTATE_180), ox + size - 9, oy + size - 9)


wood_frame(0, 0)


# ------------------------------------------------------------------ cards (24×24, border 4)
def card(ox, oy, fill, fill_a, border, border_a, glow=None):
    n = 24 * S
    for y in range(n):
        for x in range(n):
            d = min(x, y, n - 1 - x, n - 1 - y)
            if d == 0:
                c = rgba(border, border_a)
            elif d == 1:
                light = x == 1 or y == 1
                c = (255, 250, 230, 90) if light else rgba(border, border_a // 2)
            elif d == 2 and glow is not None:
                c = rgba(glow, 90)
            else:
                c = rgba(fill, fill_a)
            put(ox * S + x, oy * S + y, c)
    # Rounded corners: clear the outside, soften the border
    for cx, cy, sx, sy in ((0, 0, 1, 1), (n - 1, 0, -1, 1), (0, n - 1, 1, -1), (n - 1, n - 1, -1, -1)):
        put(ox * S + cx, oy * S + cy, (0, 0, 0, 0))
        put(ox * S + cx + sx, oy * S + cy, rgba(border, border_a // 2))
        put(ox * S + cx, oy * S + cy + sy, rgba(border, border_a // 2))
        put(ox * S + cx + sx, oy * S + cy + sy, rgba(border, border_a))


card(128, 0, (120, 88, 52), 26, (92, 64, 36), 150)                          # CARD
card(152, 0, (236, 182, 82), 64, (176, 120, 40), 235, glow=(255, 224, 140))  # CARD_HOVER
card(176, 0, (90, 80, 70), 52, (100, 88, 76), 110)                          # CARD_DIM


# ------------------------------------------------------------------ inset (200,0,24,24): a dark recessed window
def inset(ox, oy, w=24, h=24):
    W, H = w * S, h * S
    for y in range(H):
        for x in range(W):
            d = min(x, y, W - 1 - x, H - 1 - y)
            bottom_right = x >= W - 1 - d and d < 4 or y >= H - 1 - d and d < 4
            if d == 0:
                c = (250, 238, 204) if bottom_right else (70, 50, 32)
            elif d == 1:
                c = (214, 190, 146) if bottom_right else (40, 28, 18)
            elif d == 2:
                c = (36, 25, 16) if not bottom_right else (62, 46, 30)
            elif d == 3 and not bottom_right:
                c = (46, 33, 22)
            else:
                c = (54, 40, 27)
            put(ox * S + x, oy * S + y, c)


inset(200, 0)


# ------------------------------------------------------------------ slots (18×18)
def slot(ox, oy, interior, rim=None):
    n = 18 * S
    for y in range(n):
        for x in range(n):
            if x <= 1 or y <= 1:
                c = (92, 68, 44) if (x == 0 or y == 0) else (120, 92, 60)
            elif x >= n - 2 or y >= n - 2:
                c = (252, 240, 212) if (x == n - 1 or y == n - 1) else (226, 208, 170)
            elif x <= 3 or y <= 3:
                c = mul(interior, 0.84)[:3]
            else:
                c = interior
            put(ox * S + x, oy * S + y, c)
    for (x, y) in ((n - 1, 0), (n - 2, 1), (0, n - 1), (1, n - 2)):
        put(ox * S + x, oy * S + y, (170, 150, 120))
    if rim is not None:
        for i in range(2, n - 2):
            for (x, y) in ((i, 2), (2, i), (i, n - 3), (n - 3, i)):
                put(ox * S + x, oy * S + y, rim)


slot(224, 0, (198, 174, 130))                          # SLOT
slot(224, 18, (234, 198, 114), rim=(250, 226, 150))    # SLOT_HL


# ------------------------------------------------------------------ buttons (32×18, border 4)
def button(ox, oy, top, bottom, outline, highlight):
    W, H = 32 * S, 18 * S
    mid = (32 - 8) * S
    grain = periodic_noise(mid, H, 6, 2, 21)

    def shape(d, k):
        d.rounded_rectangle([0, 0, 32 * k - 1, 18 * k - 1], radius=k * 2.2, fill=rgba(outline))

    mask = smooth_shape(32, 18, shape)
    part = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pp = part.load()
    mp = mask.load()
    for y in range(H):
        for x in range(W):
            a = mp[x, y][3]
            if a == 0:
                continue
            d = min(x, y, W - 1 - x, H - 1 - y)
            along = (x - 4 * S) % mid
            if d <= 1:
                c = rgba(outline)
            elif y == 2:
                c = rgba(highlight)
            elif y >= H - 4:
                c = mul(bottom, 0.66 if y >= H - 3 else 0.8)
            else:
                t = (y - 2) / (H - 6)
                c = lerp(top, bottom, t)
                g = grain[y][along]
                c = mul(c, 0.97 + 0.06 * g)
                if x == 2 or x == W - 3:
                    c = mul(c, 1.08 if x == 2 else 0.88)
            pp[x, y] = c[:3] + (a,)
    img.alpha_composite(part, (ox * S, oy * S))


button(128, 24, (152, 106, 63), (102, 68, 39), WOOD_OUT, (204, 160, 108))     # BUTTON
button(160, 24, (190, 140, 78), (134, 94, 50), BRASS_D, (250, 218, 148))      # BUTTON_HOVER
button(192, 24, (130, 120, 108), (98, 90, 82), (60, 54, 48), (156, 148, 138))  # BUTTON_OFF


# ------------------------------------------------------------------ bars (64×8): track, green and gold fillings
def bar_bg(ox, oy):
    def shape(d, k):
        d.rounded_rectangle([0, 0, 64 * k - 1, 8 * k - 1], radius=k * 2.4, fill=(62, 44, 28, 255))
        d.rounded_rectangle([k * 0.5, k * 0.5, 64 * k - 1, 8 * k - 1], radius=k * 2, fill=(206, 184, 140, 255))
        d.rounded_rectangle([k * 0.5, k * 0.5, 64 * k - 1 - k * 0.5, 8 * k - 1 - k * 0.5], radius=k * 2, fill=(44, 32, 22, 255))
        d.rectangle([k * 1.5, k * 1.5, 64 * k - 1 - k * 1.5, k * 2.2], fill=(30, 22, 14, 255))

    paste(smooth_shape(64, 8, shape), ox, oy)


def bar_fill(ox, oy, light, dark):
    W, H = 64 * S, 8 * S
    for y in range(H):
        for x in range(W):
            t = y / (H - 1)
            c = lerp(light, dark, t * 0.9)
            if y <= 1:
                c = mul(light, 1.18)
            elif y == 2 or y == 3:
                c = mul(lerp(light, (255, 255, 255), 0.25), 1.0)
            # Faint diagonal hatching, repeated along the bar
            if (x + y) % 8 == 0 and 3 < y < H - 2:
                c = mul(c, 0.92)
            put(ox * S + x, oy * S + y, c)


bar_bg(0, 48)
bar_fill(0, 56, (122, 212, 98), (36, 112, 48))       # BAR_GREEN (rows 57..62 are used)
bar_fill(160, 64, (250, 218, 124), (170, 114, 36))   # BAR_GOLD (rows 65..70 are used)


# ------------------------------------------------------------------ tabs (48×22 / active 48×24, border 6): stitched leather
def tab(ox, oy, h, fill_top, fill_bottom, outline, stitch, connect=False):
    W, H = 48 * S, h * S
    midx, midy = (48 - 12) * S, (h - 12) * S
    leather = periodic_noise(midx, max(2, midy), 9, 3, 31 + h)

    def shape(d, k):
        r = k * 3.2
        d.rounded_rectangle([0, 0, 48 * k - 1, h * k - 1 + (r if connect else 0)], radius=r, fill=(255, 255, 255, 255))

    mask = smooth_shape(48, h, shape).load()
    part = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pp = part.load()
    for y in range(H):
        for x in range(W):
            a = mask[x, y][3]
            if a == 0:
                continue
            d = min(x, y, W - 1 - x) if connect else min(x, y, W - 1 - x, H - 1 - y)
            lx, ly = (x - 6 * S) % midx, (y - 6 * S) % max(1, midy)
            if d <= 1:
                c = rgba(outline)
            else:
                t = y / (H - 1)
                c = lerp(fill_top, fill_bottom, t)
                c = mul(c, (0.985 + 0.03 * leather[ly][lx]) if connect else (0.95 + 0.09 * leather[ly][lx]))
                if y == 2:
                    c = mul(c, 1.14)
                # Stitches: a dashed seam 5 texels in, along the top and the sides
                seam = (d == 5) and (y < H - 6 or connect)
                if seam and not (connect and y >= H - 8):
                    pos = x if y == 5 or (y < 6) else y
                    if (pos // 2) % 2 == 0:
                        c = rgba(stitch)
                if connect and y >= H - 6:
                    c = rgba(PAPER) if fill_bottom == PAPER else c
            pp[x, y] = c[:3] + (a,)
    img.alpha_composite(part, (ox * S, oy * S))


tab(0, 64, 22, (114, 75, 45), (80, 52, 31), WOOD_OUT, (196, 160, 104))                  # TAB
tab(48, 64, 22, (148, 102, 59), (106, 71, 41), BRASS_D, (246, 214, 140))                # TAB_HOVER
tab(96, 64, 24, (244, 230, 196), PAPER, WOOD_OUT, (190, 150, 80), connect=True)          # TAB_ACTIVE


# ------------------------------------------------------------------ scroll bar: track (144,64,8,32) and thumb (152,64,8,16)
def scroll_parts():
    def track(d, k):
        d.rounded_rectangle([0, 0, 8 * k - 1, 32 * k - 1], radius=k * 3, fill=(40, 28, 18, 255))
        d.rounded_rectangle([k * 0.5, k * 0.5, 8 * k - 1 - k * 0.5, 32 * k - 1 - k * 0.5], radius=k * 2.5, fill=(72, 54, 35, 255))
        d.rectangle([k * 1.5, k * 3, k * 2.2, 32 * k - k * 3], fill=(54, 40, 26, 255))

    def thumb(d, k):
        d.rounded_rectangle([0, 0, 8 * k - 1, 16 * k - 1], radius=k * 3, fill=rgba(BRASS_D))
        d.rounded_rectangle([k * 0.5, k * 0.5, 8 * k - 1 - k * 0.5, 16 * k - 1 - k * 0.5], radius=k * 2.5, fill=rgba(BRASS_M))
        d.rounded_rectangle([k * 0.7, k * 0.7, 4 * k, 16 * k - 1 - k * 0.7], radius=k * 2, fill=rgba(lerp(BRASS_M, BRASS_L, 0.6)))
        for gy in (6.0, 8.0, 10.0):
            d.rectangle([k * 2, gy * k - k * 0.25, 6 * k, gy * k + k * 0.25], fill=rgba(BRASS_D))

    paste(smooth_shape(8, 32, track), 144, 64)
    paste(smooth_shape(8, 16, thumb), 152, 64)


scroll_parts()


# ------------------------------------------------------------------ medallions (26×26)
def medal(ox, oy, ring_out, ring, ring_light, inner_top, inner_bottom, notches=False, inner=True):
    def draw(d, k):
        c = 13 * k

        def circle(r, fill=None, outline=None, width=1):
            d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], fill=fill, outline=outline, width=width)

        circle(12.8, fill=rgba(ring_out))
        circle(12.0, fill=rgba(ring))
        # Light from the top left on the rim
        d.pieslice([c - 12 * k, c - 12 * k, c + 12 * k, c + 12 * k], 150, 330, fill=rgba(ring_light))
        circle(10.9, fill=rgba(ring))
        if notches:
            for i in range(16):
                a = i * math.pi / 8
                x1, y1 = c + math.cos(a) * 10.2 * k, c + math.sin(a) * 10.2 * k
                x2, y2 = c + math.cos(a) * 12.0 * k, c + math.sin(a) * 12.0 * k
                d.line([(x1, y1), (x2, y2)], fill=rgba(ring_out, 200), width=max(1, k // 2))
        circle(9.4, fill=rgba(ring_out))
        if inner:
            # A gentle vertical gradient inside
            for i in range(int(18.6 * k)):
                yy = c - 9.3 * k + i
                t = i / (18.6 * k)
                half = math.sqrt(max(0.0, (9.3 * k) ** 2 - (yy - c) ** 2))
                d.line([(c - half, yy), (c + half, yy)], fill=lerp(inner_top, inner_bottom, t))
            d.arc([c - 8.6 * k, c - 8.6 * k, c + 8.6 * k, c + 8.6 * k], 200, 320, fill=(255, 255, 255, 70), width=max(1, k // 2))
        else:
            circle(9.4, fill=(0, 0, 0, 0))

    part = smooth_shape(26, 26, draw)
    if not inner:
        # The hover ring: keep the rim only
        pp = part.load()
        c = 13 * S
        for y in range(26 * S):
            for x in range(26 * S):
                if math.hypot(x + 0.5 - c, y + 0.5 - c) < 9.3 * S:
                    pp[x, y] = (0, 0, 0, 0)
    paste(part, ox, oy)


medal(0, 90, (40, 34, 30), (96, 88, 80), (128, 120, 112), (72, 64, 58), (44, 38, 34))                 # MEDAL_LOCKED
medal(26, 90, WOOD_OUT, BRASS_M, BRASS_L, (248, 236, 206), (212, 190, 148))                          # MEDAL_OPEN
medal(52, 90, (110, 64, 10), (238, 192, 88), (255, 236, 160), (252, 228, 154), (202, 146, 56), notches=True)  # MEDAL_DONE
medal(78, 90, (255, 246, 210), (255, 232, 150), (255, 250, 220), (0, 0, 0), (0, 0, 0), inner=False)  # MEDAL_HOVER (ring)


# ------------------------------------------------------------------ wax seal (28×28)
def seal(ox, oy):
    def draw(d, k):
        c = 14 * k
        pts = []
        for i in range(180):
            a = i * 2 * math.pi / 180
            r = 12.7 + 0.8 * math.sin(a * 7 + 0.4) + 0.35 * math.sin(a * 13 + 1.1) + 0.2 * math.sin(a * 29)
            pts.append((c + math.cos(a) * r * k, c + math.sin(a) * r * k))
        d.polygon(pts, fill=(92, 14, 12, 255))
        inner = [(c + (x - c) * 0.93, c + (y - c) * 0.93) for x, y in pts]
        d.polygon(inner, fill=(164, 32, 26, 255))
        # Light on the top left of the blob
        d.pieslice([c - 12 * k, c - 12 * k, c + 12 * k, c + 12 * k], 160, 300, fill=(190, 52, 42, 255))
        d.ellipse([c - 10.2 * k, c - 10.2 * k, c + 10.2 * k, c + 10.2 * k], fill=(120, 20, 16, 255))
        d.ellipse([c - 9.4 * k, c - 9.4 * k, c + 9.4 * k, c + 9.4 * k], fill=(176, 40, 32, 255))
        d.ellipse([c - 8.6 * k, c - 8.6 * k, c + 8.6 * k, c + 8.6 * k], fill=(160, 32, 26, 255))
        # A pressed ring of dots around the centre
        for i in range(20):
            a = i * 2 * math.pi / 20
            x, y = c + math.cos(a) * 7.4 * k, c + math.sin(a) * 7.4 * k
            d.ellipse([x - 0.45 * k, y - 0.45 * k, x + 0.45 * k, y + 0.45 * k], fill=(122, 22, 18, 255))
        # Gloss
        d.ellipse([c - 8.5 * k, c - 9.5 * k, c - 4.5 * k, c - 6.6 * k], fill=(236, 130, 112, 200))

    paste(smooth_shape(28, 28, draw), ox, oy)


seal(104, 90)


# ------------------------------------------------------------------ icons (10×10 in 16-wide cells: y=128 for 0-15, y=208 for 16-31)
GOLD = (238, 192, 72)
GOLD_D = (140, 96, 26)
GREEN = (62, 164, 72)
GREEN_D = (28, 96, 42)
RED = (200, 62, 48)
RED_D = (118, 28, 22)
WHITE = (252, 248, 238)
BROWN = (156, 108, 62)
BROWN_D = (92, 60, 32)
STEEL = (196, 198, 208)
STEEL_D = (96, 98, 110)
OUTL = (44, 30, 18, 255)


def icon_at(i):
    return (16 * (i % 16), 128 if i < 16 else 208)


def icon(i, draw):
    ox, oy = icon_at(i)
    paste(smooth_shape(10, 10, draw), ox, oy)


def P(k, *pts):
    return [(x * k, y * k) for x, y in pts]


def lw(k, w):
    return max(1, int(round(w * k)))


def i_lock(d, k):
    d.arc([2.6 * k, 0.6 * k, 7.4 * k, 6.2 * k], 180, 360, fill=rgba(STEEL_D), width=lw(k, 1.5))
    d.line(P(k, (2.6 + 0.7, 3.4), (2.6 + 0.7, 4.6)), fill=rgba(STEEL_D), width=lw(k, 1.5))
    d.line(P(k, (7.4 - 0.7, 3.4), (7.4 - 0.7, 4.6)), fill=rgba(STEEL_D), width=lw(k, 1.5))
    d.rounded_rectangle([1.2 * k, 4.2 * k, 8.8 * k, 9.6 * k], radius=k * 1.0, fill=rgba(GOLD_D))
    d.rounded_rectangle([1.9 * k, 4.9 * k, 8.1 * k, 8.9 * k], radius=k * 0.6, fill=rgba(GOLD))
    d.ellipse([4.2 * k, 5.6 * k, 5.8 * k, 7.2 * k], fill=OUTL)
    d.polygon(P(k, (4.6, 6.8), (5.4, 6.8), (5.6, 8.3), (4.4, 8.3)), fill=OUTL)


def i_arrow(d, k):
    d.polygon(P(k, (0.6, 3.8), (5.6, 3.8), (5.6, 1.6), (9.4, 5.0), (5.6, 8.4), (5.6, 6.2), (0.6, 6.2)), fill=rgba(INK))


def i_up(d, k):
    d.polygon(P(k, (5, 0.6), (9.6, 5.6), (6.6, 5.6), (6.6, 9.4), (3.4, 9.4), (3.4, 5.6), (0.4, 5.6)), fill=rgba(GREEN_D))
    d.polygon(P(k, (5, 1.8), (8.2, 5.0), (5.8, 5.0), (5.8, 8.6), (4.2, 8.6), (4.2, 5.0), (1.8, 5.0)), fill=rgba(GREEN))


def i_down(d, k):
    d.polygon(P(k, (5, 9.4), (9.6, 4.4), (6.6, 4.4), (6.6, 0.6), (3.4, 0.6), (3.4, 4.4), (0.4, 4.4)), fill=rgba(RED_D))
    d.polygon(P(k, (5, 8.2), (8.2, 5.0), (5.8, 5.0), (5.8, 1.4), (4.2, 1.4), (4.2, 5.0), (1.8, 5.0)), fill=rgba(RED))


def star_points(cx, cy, r1, r2, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = rot + i * math.pi / n
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def i_star(d, k):
    d.polygon([(x * k, y * k) for x, y in star_points(5, 5.3, 5.0, 2.1)], fill=rgba(GOLD_D))
    d.polygon([(x * k, y * k) for x, y in star_points(5, 5.3, 3.9, 1.6)], fill=rgba(GOLD))
    d.polygon([(x * k, y * k) for x, y in star_points(4.6, 4.6, 1.6, 0.7)], fill=(255, 240, 180, 255))


def i_clock(d, k):
    d.ellipse([0.4 * k, 0.4 * k, 9.6 * k, 9.6 * k], fill=rgba(INK))
    d.ellipse([1.4 * k, 1.4 * k, 8.6 * k, 8.6 * k], fill=rgba(WHITE))
    for i in range(12):
        a = i * math.pi / 6
        r1, r2 = 3.0, 3.5 if i % 3 else 2.5
        d.line([(5 * k + math.cos(a) * r1 * k, 5 * k + math.sin(a) * r1 * k), (5 * k + math.cos(a) * r2 * k, 5 * k + math.sin(a) * r2 * k)],
               fill=rgba(INK, 160), width=lw(k, 0.4))
    d.line(P(k, (5, 5), (5, 2.2)), fill=rgba(INK), width=lw(k, 0.9))
    d.line(P(k, (5, 5), (7.2, 6.2)), fill=rgba(RED_D), width=lw(k, 0.8))
    d.ellipse([4.4 * k, 4.4 * k, 5.6 * k, 5.6 * k], fill=rgba(INK))


def i_parcel(d, k):
    d.rectangle([0.6 * k, 2.0 * k, 9.4 * k, 9.2 * k], fill=rgba(BROWN_D))
    d.rectangle([1.3 * k, 2.7 * k, 8.7 * k, 8.5 * k], fill=rgba(BROWN))
    d.polygon(P(k, (1.3, 2.7), (8.7, 2.7), (8.7, 4.0), (1.3, 4.0)), fill=rgba(lerp(BROWN, WHITE, 0.2)))
    d.line(P(k, (5, 2.0), (5, 9.2)), fill=(232, 220, 188, 255), width=lw(k, 0.9))
    d.line(P(k, (0.6, 5.6), (9.4, 5.6)), fill=(232, 220, 188, 255), width=lw(k, 0.9))
    d.ellipse([3.6 * k, 0.4 * k, 5.0 * k, 2.4 * k], outline=(232, 220, 188, 255), width=lw(k, 0.7))
    d.ellipse([5.0 * k, 0.4 * k, 6.4 * k, 2.4 * k], outline=(232, 220, 188, 255), width=lw(k, 0.7))


def i_moon(d, k):
    d.ellipse([0.6 * k, 0.6 * k, 9.4 * k, 9.4 * k], fill=(150, 136, 70, 255))
    d.ellipse([1.2 * k, 1.2 * k, 8.8 * k, 8.8 * k], fill=(240, 228, 156, 255))
    d.ellipse([3.8 * k, -0.2 * k, 10.8 * k, 6.8 * k], fill=(0, 0, 0, 0))
    d.ellipse([2.0 * k, 5.4 * k, 3.0 * k, 6.4 * k], fill=(204, 190, 118, 255))
    d.ellipse([3.6 * k, 7.0 * k, 4.4 * k, 7.8 * k], fill=(204, 190, 118, 255))


def i_storm(d, k):
    c = (126, 130, 146, 255)
    for (x, y, r) in ((3.0, 3.6, 2.4), (5.6, 2.8, 2.8), (7.6, 4.2, 2.0), (4.6, 4.8, 2.2)):
        d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=c)
    d.rectangle([1.2 * k, 4.2 * k, 9.2 * k, 6.0 * k], fill=c)
    d.polygon(P(k, (5.6, 5.2), (3.4, 7.8), (5.0, 7.8), (4.0, 9.8), (7.0, 6.6), (5.4, 6.6), (6.6, 5.2)), fill=(252, 220, 76, 255))


def i_fire(d, k):
    d.polygon(P(k, (5, 0.4), (8.4, 5.0), (8.2, 7.4), (5, 8.6), (1.8, 7.4), (1.6, 5.0), (3.4, 3.2), (3.8, 4.8)), fill=(214, 72, 30, 255))
    d.polygon(P(k, (5.2, 3.0), (7.2, 6.0), (6.8, 7.6), (5, 8.2), (3.2, 7.6), (3.0, 6.0), (4.2, 5.2)), fill=(244, 152, 42, 255))
    d.polygon(P(k, (5.0, 5.2), (6.0, 7.0), (5.0, 7.8), (4.0, 7.0)), fill=(255, 232, 124, 255))
    d.line(P(k, (1.4, 9.2), (8.6, 8.2)), fill=rgba(BROWN_D), width=lw(k, 1.1))
    d.line(P(k, (1.4, 8.2), (8.6, 9.2)), fill=rgba(BROWN), width=lw(k, 1.1))


def i_check(d, k):
    d.line(P(k, (1.0, 5.2), (3.8, 8.0), (9.0, 1.6)), fill=rgba(GREEN_D), width=lw(k, 2.4), joint='curve')
    d.line(P(k, (1.4, 5.2), (3.8, 7.4), (8.6, 1.8)), fill=rgba(GREEN), width=lw(k, 1.4), joint='curve')


def i_cross(d, k):
    for (a, b) in (((1.6, 1.6), (8.4, 8.4)), ((8.4, 1.6), (1.6, 8.4))):
        d.line(P(k, a, b), fill=rgba(RED_D), width=lw(k, 2.4))
    for (a, b) in (((2.0, 2.0), (8.0, 8.0)), ((8.0, 2.0), (2.0, 8.0))):
        d.line(P(k, a, b), fill=rgba(RED), width=lw(k, 1.3))


def i_coin(d, k):
    d.ellipse([0.4 * k, 0.4 * k, 9.6 * k, 9.6 * k], fill=rgba(GOLD_D))
    d.ellipse([1.1 * k, 1.1 * k, 8.9 * k, 8.9 * k], fill=rgba(GOLD))
    d.ellipse([2.4 * k, 2.4 * k, 7.6 * k, 7.6 * k], outline=rgba(GOLD_D, 200), width=lw(k, 0.6))
    d.polygon([(x * k, y * k) for x, y in star_points(5, 5.1, 1.9, 0.8)], fill=rgba(GOLD_D, 220))
    d.arc([1.6 * k, 1.6 * k, 8.4 * k, 8.4 * k], 200, 290, fill=(255, 244, 190, 255), width=lw(k, 0.6))


def i_road(d, k):
    d.polygon(P(k, (3.6, 0.4), (6.4, 0.4), (9.8, 9.8), (0.2, 9.8)), fill=(168, 134, 86, 255))
    d.line(P(k, (3.6, 0.4), (0.2, 9.8)), fill=rgba(BROWN_D), width=lw(k, 0.8))
    d.line(P(k, (6.4, 0.4), (9.8, 9.8)), fill=rgba(BROWN_D), width=lw(k, 0.8))
    for (y0, y1, w) in ((1.0, 2.2, 0.5), (3.6, 5.2, 0.7), (6.6, 8.8, 0.9)):
        d.line(P(k, (5, y0), (5, y1)), fill=(246, 226, 150, 255), width=lw(k, w))


def i_shield(d, k):
    outline = P(k, (0.8, 0.6), (9.2, 0.6), (9.2, 4.8), (5, 9.6), (0.8, 4.8))
    d.polygon(outline, fill=(56, 46, 38, 255))
    d.polygon(P(k, (1.6, 1.4), (5, 1.4), (5, 8.4), (1.6, 4.6)), fill=(206, 208, 218, 255))
    d.polygon(P(k, (5, 1.4), (8.4, 1.4), (8.4, 4.6), (5, 8.4)), fill=(166, 52, 40, 255))
    d.polygon(P(k, (1.6, 1.4), (5, 1.4), (5, 3.0), (1.6, 3.0)), fill=(236, 238, 244, 255))


def i_scales(d, k):
    ink = rgba(INK)
    d.line(P(k, (5, 0.6), (5, 8.6)), fill=ink, width=lw(k, 0.9))
    d.line(P(k, (1.0, 2.0), (9.0, 2.0)), fill=ink, width=lw(k, 0.9))
    d.rounded_rectangle([3.0 * k, 8.4 * k, 7.0 * k, 9.6 * k], radius=k * 0.4, fill=ink)
    for cx in (2.0, 8.0):
        d.line(P(k, (cx, 2.0), (cx - 1.2, 5.4)), fill=rgba(INK, 180), width=lw(k, 0.4))
        d.line(P(k, (cx, 2.0), (cx + 1.2, 5.4)), fill=rgba(INK, 180), width=lw(k, 0.4))
        d.chord([(cx - 1.8) * k, 4.0 * k, (cx + 1.8) * k, 6.8 * k], 0, 180, fill=rgba(GOLD_D))
    d.ellipse([4.3 * k, 0.0, 5.7 * k, 1.4 * k], fill=rgba(GOLD))


def i_scroll(d, k):
    d.rounded_rectangle([1.4 * k, 1.0 * k, 8.6 * k, 9.0 * k], radius=k * 0.6, fill=(230, 214, 172, 255), outline=rgba(BROWN_D), width=lw(k, 0.6))
    for (x0, x1) in ((0.6, 9.4),):
        d.rounded_rectangle([x0 * k, 0.2 * k, x1 * k, 1.8 * k], radius=k * 0.8, fill=rgba(BROWN))
        d.rounded_rectangle([x0 * k, 8.2 * k, x1 * k, 9.8 * k], radius=k * 0.8, fill=rgba(BROWN))
    for y in (3.2, 4.6, 6.0):
        d.line(P(k, (2.6, y), (7.4 if y < 6 else 5.6, y)), fill=rgba(INK, 190), width=lw(k, 0.5))
    d.ellipse([6.0 * k, 5.6 * k, 7.8 * k, 7.4 * k], fill=(176, 40, 32, 255))


def i_hammer(d, k):
    d.line(P(k, (2.0, 9.0), (6.6, 3.6)), fill=rgba(BROWN_D), width=lw(k, 1.6))
    d.line(P(k, (2.2, 8.6), (6.4, 3.8)), fill=rgba(BROWN), width=lw(k, 0.8))
    d.polygon(P(k, (4.4, 2.6), (7.2, 0.4), (9.6, 3.2), (6.8, 5.4)), fill=rgba(STEEL_D))
    d.polygon(P(k, (5.0, 2.6), (7.2, 1.0), (8.8, 2.8), (6.8, 4.4)), fill=rgba(STEEL))


def i_bell(d, k):
    gold = rgba(GOLD)
    d.polygon(P(k, (3.0, 7.6), (3.4, 3.4), (5, 1.6), (6.6, 3.4), (7.0, 7.6), (8.6, 8.4), (1.4, 8.4)), fill=rgba(GOLD_D))
    d.polygon(P(k, (3.6, 7.6), (3.9, 3.6), (5, 2.4), (6.1, 3.6), (6.4, 7.6), (7.4, 7.9), (2.6, 7.9)), fill=gold)
    d.line(P(k, (4.2, 4.0), (4.0, 7.2)), fill=(255, 240, 180, 255), width=lw(k, 0.5))
    d.ellipse([4.2 * k, 8.2 * k, 5.8 * k, 9.8 * k], fill=rgba(GOLD_D))
    d.ellipse([4.5 * k, 0.2 * k, 5.5 * k, 1.8 * k], outline=rgba(GOLD_D), width=lw(k, 0.5))


def i_house(d, k):
    d.polygon(P(k, (0.4, 5.0), (5, 0.8), (9.6, 5.0)), fill=(150, 56, 40, 255))
    d.polygon(P(k, (1.6, 4.8), (5, 1.8), (8.4, 4.8)), fill=(186, 76, 54, 255))
    d.rectangle([1.6 * k, 4.8 * k, 8.4 * k, 9.4 * k], fill=(222, 196, 146, 255), outline=rgba(BROWN_D), width=lw(k, 0.5))
    d.rectangle([4.0 * k, 6.2 * k, 6.0 * k, 9.4 * k], fill=rgba(BROWN))
    d.rectangle([2.4 * k, 5.6 * k, 3.4 * k, 6.6 * k], fill=(120, 170, 210, 255))
    d.rectangle([6.6 * k, 5.6 * k, 7.6 * k, 6.6 * k], fill=(120, 170, 210, 255))


ICONS = [i_lock, i_arrow, i_up, i_down, i_star, i_clock, i_parcel, i_moon, i_storm, i_fire, i_check, i_cross, i_coin, i_road,
         i_shield, i_scales, i_scroll, i_hammer, i_bell, i_house]
for idx, fn in enumerate(ICONS):
    icon(idx, fn)


# ------------------------------------------------------------------ compass rose (0,144,48,48)
def compass_rose():
    def draw(d, k):
        c = 24 * k
        ink = rgba(INK, 230)

        def ring(r, width):
            d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], outline=ink, width=lw(k, width))

        ring(19.6, 0.7)
        ring(18.4, 0.35)
        ring(15.4, 0.5)
        for i in range(72):
            a = i * math.pi / 36
            r2 = 18.4 - (1.6 if i % 9 == 0 else 0.9)
            d.line([(c + math.cos(a) * 18.4 * k, c + math.sin(a) * 18.4 * k), (c + math.cos(a) * r2 * k, c + math.sin(a) * r2 * k)],
                   fill=rgba(INK, 170), width=lw(k, 0.3))
        # Minor points (between the winds)
        for i in range(4):
            a = i * math.pi / 2 - math.pi / 4
            tip = (c + math.cos(a) * 13.5 * k, c + math.sin(a) * 13.5 * k)
            l = (c + math.cos(a - math.pi / 2) * 2.6 * k, c + math.sin(a - math.pi / 2) * 2.6 * k)
            r = (c + math.cos(a + math.pi / 2) * 2.6 * k, c + math.sin(a + math.pi / 2) * 2.6 * k)
            d.polygon([tip, l, (c, c)], fill=(132, 104, 66, 230))
            d.polygon([tip, r, (c, c)], fill=(206, 178, 130, 230))
        # The four winds: one face dark, one light, north in red
        for i in range(4):
            a = i * math.pi / 2 - math.pi / 2
            tip = (c + math.cos(a) * 22.2 * k, c + math.sin(a) * 22.2 * k)
            l = (c + math.cos(a - math.pi / 2) * 3.6 * k, c + math.sin(a - math.pi / 2) * 3.6 * k)
            r = (c + math.cos(a + math.pi / 2) * 3.6 * k, c + math.sin(a + math.pi / 2) * 3.6 * k)
            d.polygon([tip, l, (c, c)], fill=(156, 38, 28, 240) if i == 0 else (68, 48, 30, 235))
            d.polygon([tip, r, (c, c)], fill=(232, 204, 160, 240) if i else (214, 96, 76, 240))
            d.line([tip, l, (c, c), r, tip], fill=rgba(INK, 240), width=lw(k, 0.35))
        d.ellipse([c - 2.2 * k, c - 2.2 * k, c + 2.2 * k, c + 2.2 * k], fill=rgba(BRASS_D))
        d.ellipse([c - 1.6 * k, c - 1.6 * k, c + 1.6 * k, c + 1.6 * k], fill=rgba(BRASS_M))
        d.ellipse([c - 1.2 * k, c - 1.2 * k, c + 0.2 * k, c + 0.2 * k], fill=rgba(BRASS_L))

    paste(smooth_shape(48, 48, draw), 0, 144)


compass_rose()


# ------------------------------------------------------------------ pins (10×14 at y=144, x=48..)
def pin(ox, oy, color):
    def draw(d, k):
        d.line([(4.9 * k, 8.0 * k), (4.9 * k, 13.6 * k)], fill=(70, 70, 76, 255), width=lw(k, 0.9))
        d.line([(5.2 * k, 8.0 * k), (5.2 * k, 13.2 * k)], fill=(150, 150, 160, 255), width=lw(k, 0.35))
        d.ellipse([0.5 * k, 0.5 * k, 9.5 * k, 9.5 * k], fill=rgba(mul(color, 0.55)))
        d.ellipse([1.0 * k, 1.0 * k, 9.0 * k, 9.0 * k], fill=rgba(color))
        d.ellipse([2.8 * k, 3.2 * k, 9.0 * k, 9.0 * k], fill=rgba(mul(color, 0.82)))
        d.ellipse([2.0 * k, 1.8 * k, 5.0 * k, 4.6 * k], fill=(255, 255, 255, 200))

    paste(smooth_shape(10, 14, draw), ox, oy)


pin(48, 144, (206, 52, 40))
pin(58, 144, (232, 182, 62))
pin(68, 144, (72, 112, 204))
pin(78, 144, (62, 164, 72))


# ------------------------------------------------------------------ fleuron for the separators (96,144,24,8)
def fleuron():
    def draw(d, k):
        ink = rgba(INK, 200)
        c = 12 * k
        d.polygon([(c, 0.6 * k), (c + 2.6 * k, 4 * k), (c, 7.4 * k), (c - 2.6 * k, 4 * k)], fill=ink)
        d.polygon([(c, 2.2 * k), (c + 1.2 * k, 4 * k), (c, 5.8 * k), (c - 1.2 * k, 4 * k)], fill=(176, 40, 32, 230))
        for sgn in (-1, 1):
            d.arc([c + sgn * 3.0 * k - (0 if sgn > 0 else 5.6 * k), 1.6 * k, c + sgn * 3.0 * k + (5.6 * k if sgn > 0 else 0), 6.4 * k],
                  180 if sgn > 0 else 0, 360 if sgn > 0 else 180, fill=ink, width=lw(k, 0.5))
            d.ellipse([c + sgn * 9.6 * k - 0.9 * k, 3.1 * k, c + sgn * 9.6 * k + 0.9 * k, 4.9 * k], fill=ink)

    paste(smooth_shape(24, 8, draw), 96, 144)


fleuron()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT)
print('ok', OUT, img.size)


# ------------------------------------------------------------------ preview (approximation of UiKit, at interface scale 2)
def region(u, v, w, h):
    return img.crop((u * S, v * S, (u + w) * S, (v + h) * S))


def nine(dst, sx, sy, sw, sh, b, x, y, w, h):
    src = region(sx, sy, sw, sh)

    def tile(part, tx, ty, tw, th):
        pw, ph = part.size
        if pw == 0 or ph == 0 or tw <= 0 or th <= 0:
            return
        for yy in range(ty, ty + th, ph):
            for xx in range(tx, tx + tw, pw):
                cw, ch = min(pw, tx + tw - xx), min(ph, ty + th - yy)
                dst.alpha_composite(part.crop((0, 0, cw, ch)), (xx, yy))

    B = b * S
    SW, SH = sw * S, sh * S
    x, y, w, h = x * S, y * S, w * S, h * S
    tile(src.crop((0, 0, B, B)), x, y, B, B)
    tile(src.crop((SW - B, 0, SW, B)), x + w - B, y, B, B)
    tile(src.crop((0, SH - B, B, SH)), x, y + h - B, B, B)
    tile(src.crop((SW - B, SH - B, SW, SH)), x + w - B, y + h - B, B, B)
    tile(src.crop((B, 0, SW - B, B)), x + B, y, w - 2 * B, B)
    tile(src.crop((B, SH - B, SW - B, SH)), x + B, y + h - B, w - 2 * B, B)
    tile(src.crop((0, B, B, SH - B)), x, y + B, B, h - 2 * B)
    tile(src.crop((SW - B, B, SW, SH - B)), x + w - B, y + B, B, h - 2 * B)
    if SW - 2 * B > 0 and SH - 2 * B > 0:
        tile(src.crop((B, B, SW - B, SH - B)), x + B, y + B, w - 2 * B, h - 2 * B)


def blit(dst, u, v, w, h, x, y):
    dst.alpha_composite(region(u, v, w, h), (x * S, y * S))


if '--preview' in sys.argv:
    W, H = 352, 236
    canvas = Image.new('RGBA', ((W + 40) * S, (H + 70) * S), (46, 50, 46, 255))
    x0, y0 = 20, 44
    for i in range(1, 5):
        nine(canvas, 0 if i != 2 else 48, 64, 48, 22, 6, x0 + 14 + i * 64, y0 - 18, 62, 22)
    nine(canvas, 64, 0, 64, 64, 0, x0 + 8, y0 + 8, W - 16, H - 16)
    nine(canvas, 0, 0, 48, 48, 12, x0, y0, W, H)
    nine(canvas, 96, 64, 48, 24, 6, x0 + 14, y0 - 20, 62, 30)
    nine(canvas, 200, 0, 24, 24, 4, x0 + 14, y0 + 14, 38, 44)
    blit(canvas, 104, 90, 28, 28, x0 + W - 46, y0 + 16)
    for r in range(4):
        nine(canvas, 128 + (24 if r == 1 else 48 if r == 3 else 0), 0, 24, 24, 4, x0 + 14, y0 + 68 + r * 30, 220, 26)
        blit(canvas, 224, 18 if r == 1 else 0, 18, 18, x0 + 18, y0 + 72 + r * 30)
        nine(canvas, 128 + 32 * (r % 3), 24, 32, 18, 4, x0 + 160, y0 + 73 + r * 30, 66, 16)
    nine(canvas, 0, 48, 64, 8, 3, x0 + 60, y0 + 40, 150, 8)
    canvas.alpha_composite(region(160, 65, 64, 6), ((x0 + 61) * S, (y0 + 41) * S))
    nine(canvas, 144, 64, 8, 32, 3, x0 + W - 24, y0 + 68, 8, 120)
    nine(canvas, 152, 64, 8, 16, 3, x0 + W - 24, y0 + 90, 8, 30)
    for k in range(4):
        blit(canvas, 26 * k, 90, 26, 26, x0 + 244 + 0 * k, y0 + 68 + 32 * k) if k < 3 else None
    blit(canvas, 78, 90, 26, 26, x0 + 244, y0 + 68)
    blit(canvas, 0, 144, 48, 48, x0 + 276, y0 + 100)
    for c in range(4):
        blit(canvas, 48 + 10 * c, 144, 10, 14, x0 + 280 + 12 * c, y0 + 160)
    for i in range(len(ICONS)):
        u, v = icon_at(i)
        blit(canvas, u, v, 10, 10, x0 + 14 + 13 * i, y0 + H - 22)
    blit(canvas, 96, 144, 24, 8, x0 + W // 2 - 12, y0 + 60)
    canvas.resize((canvas.width * 2, canvas.height * 2), Image.NEAREST).save('/tmp/ledger_preview.png')
    img.resize((1024, 1024), Image.NEAREST).save('/tmp/ledger_sheet.png')
    print('preview /tmp/ledger_preview.png')
