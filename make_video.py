#!/usr/bin/env python3
"""
Astral Age Sprint: One Minute of Star Magic
Original programmatic vertical video generator (Pillow + ffmpeg).

Renders eight distinct 1980s New Age space-magic scenes (5 seconds each,
~40 seconds total) at 720x1280: nebula skies, chrome geometry, glowing
sigils, crystal monoliths, a ringed chrome planet, a star gate, a
constellation temple, and a hooded traveller who opens and closes the
journey. Audio is a generated synth-pad chord progression with sparkle
arpeggios, written with the standard library only.
"""

import math
import os
import random
import subprocess
import sys
import wave
import struct

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 12
SCENE_SECONDS = 5
SCENES = 8
TOTAL_FRAMES = FPS * SCENE_SECONDS * SCENES
ROOT = os.path.dirname(os.path.abspath(__file__))
VIDEO_PATH = os.path.join(ROOT, "video.mp4")
AUDIO_PATH = os.path.join(ROOT, "_pad.wav")

# ---------------------------------------------------------------- helpers

def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def gradient(top, bottom):
    """Vertical gradient image."""
    strip = Image.new("RGB", (1, H))
    px = strip.load()
    for y in range(H):
        px[0, y] = mix(top, bottom, y / (H - 1))
    return strip.resize((W, H))


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def add_nebula(img, rng, palette, blobs=26):
    """Soft coloured gas clouds."""
    layer = Image.new("RGB", (W // 2, H // 2), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(blobs):
        cx, cy = rng.uniform(0, W // 2), rng.uniform(0, H // 2)
        r = rng.uniform(40, 190)
        col = rng.choice(palette)
        d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(38)).resize((W, H))
    # screen-blend-ish: add a fraction of the nebula light
    base = img.load()
    neb = layer.load()
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            r, g, b = base[x, y][:3]
            nr, ng, nb = neb[x, y][:3]
            v = (min(255, r + nr // 2), min(255, g + ng // 2),
                 min(255, b + nb // 2), 255)
            base[x, y] = v
            if x + 1 < W:
                base[x + 1, y] = v
            if y + 1 < H:
                base[x, y + 1] = v
            if x + 1 < W and y + 1 < H:
                base[x + 1, y + 1] = v
    return img


def add_stars(img, rng, count=420):
    d = ImageDraw.Draw(img, "RGBA")
    stars = []
    for _ in range(count):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([1, 1, 1, 2, 2, 3])
        a = rng.randint(90, 255)
        tint = rng.choice([(255, 255, 255), (190, 225, 255), (255, 230, 190), (255, 200, 240)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=tint + (a,))
        stars.append((x, y, r, rng.uniform(0, math.tau)))
    return stars


def glow_ellipse(base, box, colour, blur=26, alpha=170):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=colour + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def draw_traveller(d, cx, ground_y, scale, cloak=(16, 10, 34), rim=(120, 220, 255)):
    """Hooded traveller silhouette with staff, seen from behind."""
    s = scale
    # cloak: flowing bell shape
    cloak_pts = [
        (cx - 26 * s, ground_y - 300 * s),
        (cx + 26 * s, ground_y - 300 * s),
        (cx + 74 * s, ground_y - 120 * s),
        (cx + 96 * s, ground_y),
        (cx + 40 * s, ground_y - 14 * s),
        (cx, ground_y),
        (cx - 40 * s, ground_y - 14 * s),
        (cx - 96 * s, ground_y),
        (cx - 74 * s, ground_y - 120 * s),
    ]
    d.polygon(cloak_pts, fill=cloak + (255,))
    # hood
    d.ellipse([cx - 44 * s, ground_y - 392 * s, cx + 44 * s, ground_y - 288 * s],
              fill=cloak + (255,))
    # rim light on hood and shoulders
    d.arc([cx - 44 * s, ground_y - 392 * s, cx + 44 * s, ground_y - 288 * s],
          start=200, end=340, fill=rim + (220,), width=max(2, int(4 * s)))
    d.line([(cx - 26 * s, ground_y - 300 * s), (cx - 74 * s, ground_y - 120 * s),
            (cx - 96 * s, ground_y)], fill=rim + (150,), width=max(2, int(3 * s)))
    d.line([(cx + 26 * s, ground_y - 300 * s), (cx + 74 * s, ground_y - 120 * s),
            (cx + 96 * s, ground_y)], fill=(255, 170, 230, 130), width=max(2, int(3 * s)))
    # sash
    d.line([(cx - 34 * s, ground_y - 210 * s), (cx + 40 * s, ground_y - 150 * s)],
           fill=(255, 205, 110, 200), width=max(2, int(7 * s)))
    # staff with orb
    sx = cx + 108 * s
    d.line([(sx, ground_y), (sx, ground_y - 400 * s)], fill=(30, 22, 48, 255),
           width=max(3, int(8 * s)))
    d.line([(sx - 3 * s, ground_y), (sx - 3 * s, ground_y - 400 * s)],
           fill=rim + (160,), width=max(1, int(2 * s)))
    return (sx, ground_y - 428 * s)


def chrome_polygon(d, pts, light=(235, 248, 255), mid=(120, 170, 220),
                   dark=(38, 52, 110), pink=(255, 150, 220)):
    """Faceted chrome shape: fan triangles from centroid with varied tones."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    tones = [light, mid, pink, dark, (170, 225, 255), (90, 120, 200)]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        d.polygon([(cx, cy), a, b], fill=tones[i % len(tones)] + (255,))
    d.line(pts + [pts[0]], fill=(255, 255, 255, 235), width=3, joint="curve")


def sigil_ring(d, cx, cy, r, angle, colour, width=4, ticks=24):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=colour + (230,), width=width)
    d.ellipse([cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86],
              outline=colour + (140,), width=max(2, width - 1))
    for i in range(ticks):
        a = angle + i * math.tau / ticks
        long_tick = i % 6 == 0
        r1 = r * (0.78 if long_tick else 0.86)
        d.line([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                (cx + r * math.cos(a), cy + r * math.sin(a))],
               fill=colour + (235,), width=3 if long_tick else 2)
    # inscribed triangle + inverted triangle (star seal)
    for flip in (0, math.pi):
        pts = [(cx + r * 0.72 * math.cos(angle * 0.6 + flip + k * math.tau / 3),
                cy + r * 0.72 * math.sin(angle * 0.6 + flip + k * math.tau / 3))
               for k in range(3)]
        d.line(pts + [pts[0]], fill=colour + (200,), width=3, joint="curve")


# ---------------------------------------------------------------- scenes
# Each scene: (title, gradient top, gradient bottom, nebula palette)

SCENE_DEFS = [
    ("THE TRAVELLER", (10, 6, 44), (52, 14, 84),
     [(70, 30, 140), (30, 80, 160), (150, 40, 130)]),
    ("CHROME PYRAMID", (6, 18, 58), (10, 60, 96),
     [(20, 110, 170), (90, 40, 170), (0, 160, 190)]),
    ("SIGIL OF DAWN", (34, 8, 58), (96, 22, 80),
     [(180, 60, 140), (90, 40, 180), (220, 110, 60)]),
    ("CRYSTAL FIELD", (4, 26, 48), (16, 70, 74),
     [(0, 150, 160), (40, 90, 190), (120, 220, 190)]),
    ("RINGED WORLD", (8, 10, 52), (44, 20, 92),
     [(80, 50, 180), (30, 120, 200), (190, 80, 160)]),
    ("THE STAR GATE", (16, 4, 48), (70, 16, 110),
     [(140, 50, 210), (50, 60, 190), (230, 90, 190)]),
    ("CONSTELLATION TEMPLE", (6, 14, 44), (30, 44, 96),
     [(40, 90, 190), (110, 60, 190), (0, 170, 200)]),
    ("RETURN OF LIGHT", (26, 12, 66), (150, 70, 90),
     [(220, 120, 90), (170, 70, 160), (80, 90, 200)]),
]


def build_base(idx):
    title, top, bottom, palette = SCENE_DEFS[idx]
    rng = random.Random(1000 + idx * 77)
    img = gradient(top, bottom).convert("RGBA")
    img = add_nebula(img, rng, palette).convert("RGBA")
    stars = add_stars(img, rng)
    d = ImageDraw.Draw(img, "RGBA")

    if idx == 0:
        # great arch of light + horizon ridge
        glow_ellipse(img, [60, 180, 660, 980], (90, 140, 255), 60, 110)
        d = ImageDraw.Draw(img, "RGBA")
        d.arc([90, 210, 630, 950], start=180, end=360, fill=(170, 225, 255, 230), width=6)
        d.arc([120, 240, 600, 920], start=180, end=360, fill=(255, 170, 235, 170), width=3)
        ridge = [(0, 1080), (140, 1010), (300, 1060), (470, 1000), (720, 1070),
                 (720, 1280), (0, 1280)]
        d.polygon(ridge, fill=(12, 8, 34, 255))
        d.line(ridge[:5], fill=(140, 210, 255, 200), width=3)
    elif idx == 1:
        # chrome grid floor (80s synthwave horizon)
        horizon = 900
        for i in range(-8, 9):
            d.line([(W / 2 + i * 34, horizon), (W / 2 + i * 150, H)],
                   fill=(0, 220, 255, 150), width=2)
        for j in range(9):
            y = horizon + (j * j) * 4.6
            if y < H:
                d.line([(0, y), (W, y)], fill=(255, 90, 220, 140), width=2)
        d.line([(0, horizon), (W, horizon)], fill=(180, 240, 255, 230), width=3)
    elif idx == 2:
        glow_ellipse(img, [110, 330, 610, 830], (255, 150, 90), 70, 120)
        d = ImageDraw.Draw(img, "RGBA")
        # rays
        for i in range(24):
            a = i * math.tau / 24
            d.line([(360 + 300 * math.cos(a), 580 + 300 * math.sin(a)),
                    (360 + 430 * math.cos(a), 580 + 430 * math.sin(a))],
                   fill=(255, 205, 130, 90), width=4)
    elif idx == 3:
        # crystal monoliths
        rng2 = random.Random(42)
        for cx, hgt, wid in [(110, 520, 90), (250, 760, 120), (420, 620, 100),
                             (560, 840, 130), (665, 460, 80)]:
            tip = (cx + rng2.uniform(-16, 16), 1180 - hgt)
            pts = [(cx - wid / 2, 1180), (cx - wid * 0.28, 1180 - hgt * 0.72),
                   tip, (cx + wid * 0.3, 1180 - hgt * 0.66), (cx + wid / 2, 1180)]
            chrome_polygon(d, pts, light=(215, 255, 245), mid=(90, 210, 200),
                           dark=(16, 70, 90), pink=(150, 240, 220))
        d.rectangle([0, 1170, W, H], fill=(6, 24, 40, 255))
        d.line([(0, 1170), (W, 1170)], fill=(140, 255, 230, 220), width=3)
    elif idx == 4:
        glow_ellipse(img, [130, 300, 590, 760], (120, 130, 255), 60, 110)
        d = ImageDraw.Draw(img, "RGBA")
        # small moon
        d.ellipse([540, 150, 620, 230], fill=(225, 235, 255, 255))
        d.ellipse([565, 140, 640, 225], fill=(16, 16, 60, 255))
    elif idx == 5:
        glow_ellipse(img, [160, 340, 560, 900], (190, 110, 255), 60, 130)
        d = ImageDraw.Draw(img, "RGBA")
        # gate pillars
        for x in (120, 545):
            d.rectangle([x, 420, x + 55, 1120], fill=(24, 16, 58, 255))
            d.rectangle([x, 420, x + 55, 1120], outline=(200, 170, 255, 230), width=3)
            d.polygon([(x - 12, 420), (x + 27, 350), (x + 67, 420)],
                      fill=(60, 40, 120, 255), outline=(255, 200, 250, 230))
        d.rectangle([0, 1110, W, H], fill=(14, 8, 40, 255))
        d.line([(0, 1110), (W, 1110)], fill=(220, 180, 255, 220), width=3)
    elif idx == 6:
        # temple columns + pediment
        d.polygon([(70, 430), (360, 300), (650, 430)], fill=(20, 28, 72, 255),
                  outline=(170, 225, 255, 230))
        d.rectangle([70, 430, 650, 470], fill=(24, 34, 84, 255),
                    outline=(170, 225, 255, 200))
        for i in range(5):
            x = 110 + i * 118
            d.rectangle([x, 470, x + 52, 1080], fill=(18, 26, 68, 255),
                        outline=(140, 205, 255, 210), width=3)
            d.line([(x + 13, 480), (x + 13, 1070)], fill=(90, 150, 230, 160), width=2)
            d.line([(x + 39, 480), (x + 39, 1070)], fill=(90, 150, 230, 160), width=2)
        d.rectangle([50, 1080, 670, 1130], fill=(22, 32, 80, 255),
                    outline=(170, 225, 255, 220))
        d.rectangle([0, 1130, W, H], fill=(8, 12, 40, 255))
    elif idx == 7:
        # rising sun + ridge, traveller returns
        glow_ellipse(img, [160, 420, 560, 900], (255, 170, 100), 70, 150)
        d = ImageDraw.Draw(img, "RGBA")
        for r, col in [(190, (255, 214, 150)), (165, (255, 190, 120)), (140, (255, 165, 105))]:
            d.ellipse([360 - r, 700 - r, 360 + r, 700 + r], fill=col + (255,))
        ridge = [(0, 1040), (180, 980), (380, 1030), (560, 970), (720, 1030),
                 (720, 1280), (0, 1280)]
        d.polygon(ridge, fill=(20, 10, 40, 255))
        d.line(ridge[:5], fill=(255, 200, 150, 220), width=3)

    return img, stars


def draw_animated(img, idx, t, stars):
    """t: seconds inside the scene (0..5). Draws moving elements in place."""
    d = ImageDraw.Draw(img, "RGBA")
    # twinkling stars (subset, cheap)
    for i, (x, y, r, phase) in enumerate(stars):
        if i % 3:
            continue
        a = int(120 + 120 * (0.5 + 0.5 * math.sin(t * 2.4 + phase)))
        d.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1],
                  fill=(255, 255, 255, a))
    # drifting magic motes
    rng = random.Random(idx * 31 + 7)
    for i in range(26):
        bx, by = rng.uniform(0, W), rng.uniform(0, H)
        x = (bx + t * (14 + i % 5 * 6)) % W
        y = (by - t * (22 + i % 4 * 9)) % H
        r = 2 + (i % 3)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 230, 170, 170))

    if idx == 0:
        orb = draw_traveller(d, 330, 1160, 1.0)
        pulse = 16 + 5 * math.sin(t * 3)
        glow_ellipse(img, [orb[0] - 60, orb[1] - 60, orb[0] + 60, orb[1] + 60],
                     (120, 225, 255), 24, 160)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([orb[0] - pulse, orb[1] - pulse, orb[0] + pulse, orb[1] + pulse],
                  fill=(210, 250, 255, 255))
        sigil_ring(d, 360, 470, 150, t * 0.35, (150, 225, 255), 3, 18)
    elif idx == 1:
        bob = 14 * math.sin(t * 1.6)
        cx, cy = 360, 560 + bob
        # floating chrome pyramid (diamond facets)
        chrome_polygon(d, [(cx, cy - 250), (cx + 210, cy + 60), (cx, cy + 130),
                           (cx - 210, cy + 60)])
        d.line([(cx, cy - 250), (cx, cy + 130)], fill=(255, 255, 255, 220), width=3)
        # orbiting chrome octahedra
        for k in range(3):
            a = t * 0.9 + k * math.tau / 3
            ox, oy = cx + 285 * math.cos(a), cy + 120 * math.sin(a)
            s = 34 + 8 * math.sin(t * 2 + k)
            chrome_polygon(d, [(ox, oy - s), (ox + s * 0.7, oy), (ox, oy + s),
                               (ox - s * 0.7, oy)])
        sigil_ring(d, cx, cy + 235, 120, -t * 0.5, (0, 225, 255), 3, 24)
    elif idx == 2:
        sigil_ring(d, 360, 580, 265, t * 0.45, (255, 205, 130), 6, 36)
        sigil_ring(d, 360, 580, 185, -t * 0.7, (255, 150, 220), 4, 24)
        r = 62 + 8 * math.sin(t * 2.6)
        glow_ellipse(img, [360 - 130, 580 - 130, 360 + 130, 580 + 130],
                     (255, 180, 110), 34, 170)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([360 - r, 580 - r, 360 + r, 580 + r], fill=(255, 240, 205, 255))
        d.ellipse([360 - r * 0.6, 580 - r * 0.6, 360 + r * 0.6, 580 + r * 0.6],
                  fill=(255, 255, 245, 255))
    elif idx == 3:
        # light beams rising from crystals + floating shards
        for i, cx in enumerate((110, 250, 420, 560, 665)):
            a = 70 + int(50 * (0.5 + 0.5 * math.sin(t * 2 + i * 1.3)))
            d.polygon([(cx - 14, 700), (cx + 14, 700), (cx + 38, 170), (cx - 38, 170)],
                      fill=(140, 255, 230, a // 6))
        for k in range(5):
            x = 90 + k * 135 + 18 * math.sin(t * 1.4 + k * 2)
            y = 330 + 46 * math.sin(t * 1.1 + k * 1.7)
            s = 30
            chrome_polygon(d, [(x, y - s), (x + s * 0.6, y), (x, y + s),
                               (x - s * 0.6, y)],
                           light=(230, 255, 250), mid=(110, 225, 210),
                           dark=(20, 90, 100), pink=(170, 250, 230))
        sigil_ring(d, 360, 180, 86, t * 0.6, (150, 255, 235), 3, 18)
    elif idx == 4:
        cx, cy, r = 360, 540, 205
        # chrome planet with bands
        for i in range(24):
            y0 = cy - r + i * (2 * r / 24)
            half = math.sqrt(max(0.0, r * r - (y0 + r / 24 - cy) ** 2))
            tone = mix((70, 90, 190), (235, 245, 255),
                       0.5 + 0.5 * math.sin(i * 1.15 + t * 0.7))
            if i % 5 == 2:
                tone = mix(tone, (255, 150, 220), 0.45)
            d.rectangle([cx - half, y0, cx + half, y0 + 2 * r / 24 + 1],
                        fill=tone + (255,))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 230), width=3)
        # rings (front arc over planet, back arc behind handled by order illusion)
        for rr, col, wd in [(300, (255, 190, 240), 10), (335, (150, 225, 255), 6),
                            (368, (255, 225, 170), 4)]:
            box = [cx - rr, cy - rr * 0.34, cx + rr, cy + rr * 0.34]
            d.arc(box, start=8, end=172, fill=col + (235,), width=wd)
            d.arc(box, start=188, end=352, fill=col + (110,), width=wd)
        # orbiting moonlet
        a = t * 1.1
        mx, my = cx + 330 * math.cos(a), cy + 150 * math.sin(a)
        d.ellipse([mx - 20, my - 20, mx + 20, my + 20], fill=(240, 248, 255, 255))
        sigil_ring(d, 360, 1010, 105, -t * 0.5, (190, 200, 255), 3, 24)
    elif idx == 5:
        # swirling portal
        for k in range(7):
            rr = 215 - k * 27
            a0 = math.degrees(t * (0.7 + k * 0.16) + k)
            col = mix((255, 170, 240), (130, 220, 255), k / 6)
            d.arc([360 - rr, 620 - rr * 1.18, 360 + rr, 620 + rr * 1.18],
                  start=a0, end=a0 + 250, fill=col + (235,), width=9 - k)
        r = 44 + 9 * math.sin(t * 3.2)
        glow_ellipse(img, [360 - 120, 620 - 120, 360 + 120, 620 + 120],
                     (220, 170, 255), 30, 180)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([360 - r, 620 - r, 360 + r, 620 + r], fill=(255, 245, 255, 255))
        sigil_ring(d, 360, 620, 258, t * 0.4, (235, 190, 255), 4, 36)
    elif idx == 6:
        # constellation lines drawing themselves between bright stars
        pts = [(130, 190), (240, 120), (360, 200), (470, 110), (590, 190),
               (520, 280), (360, 250), (205, 285)]
        prog = min(1.0, t / 3.6)
        total = len(pts) - 1
        for i in range(total):
            seg = max(0.0, min(1.0, prog * total - i))
            if seg <= 0:
                break
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            d.line([(x0, y0), (lerp(x0, x1, seg), lerp(y0, y1, seg))],
                   fill=(170, 230, 255, 220), width=3)
        for (x, y) in pts:
            r = 7 + 3 * math.sin(t * 3 + x)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255))
            d.line([(x - 18, y), (x + 18, y)], fill=(190, 235, 255, 170), width=2)
            d.line([(x, y - 18), (x, y + 18)], fill=(190, 235, 255, 170), width=2)
        # glowing orb in the temple doorway
        r = 56 + 8 * math.sin(t * 2.4)
        glow_ellipse(img, [360 - 150, 760 - 150, 360 + 150, 760 + 150],
                     (120, 210, 255), 40, 150)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([360 - r, 760 - r, 360 + r, 760 + r], fill=(225, 250, 255, 255))
        sigil_ring(d, 360, 760, 118, t * 0.55, (160, 230, 255), 3, 24)
    elif idx == 7:
        orb = draw_traveller(d, 320, 1140, 0.92, rim=(255, 205, 150))
        pulse = 15 + 5 * math.sin(t * 3)
        glow_ellipse(img, [orb[0] - 58, orb[1] - 58, orb[0] + 58, orb[1] + 58],
                     (255, 210, 150), 24, 170)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([orb[0] - pulse, orb[1] - pulse, orb[0] + pulse, orb[1] + pulse],
                  fill=(255, 248, 225, 255))
        sigil_ring(d, 360, 430, 140, -t * 0.35, (255, 215, 170), 3, 18)
        # birds of light
        for k in range(4):
            x = (90 + k * 150 + t * 46) % (W + 80) - 40
            y = 250 + k * 44 + 12 * math.sin(t * 2.2 + k)
            flap = 10 * math.sin(t * 6 + k * 1.4)
            d.line([(x - 22, y + flap), (x, y), (x + 22, y + flap)],
                   fill=(255, 240, 215, 230), width=4, joint="curve")


def draw_title(img, idx, t):
    title = SCENE_DEFS[idx][0]
    # fade in/out
    a = int(255 * min(1.0, t / 0.7, max(0.0, (SCENE_SECONDS - t) / 0.7)))
    if a <= 0:
        return
    d = ImageDraw.Draw(img, "RGBA")
    f = font(40)
    bbox = d.textbbox((0, 0), title, font=f)
    tw = bbox[2] - bbox[0]
    x, y = (W - tw) / 2, 64
    d.text((x + 2, y + 2), title, font=f, fill=(0, 0, 20, a))
    d.text((x, y), title, font=f, fill=(240, 248, 255, a))
    # small rule under title
    d.line([(W / 2 - 90, y + 62), (W / 2 + 90, y + 62)],
           fill=(255, 215, 160, a), width=3)


# ---------------------------------------------------------------- audio

def make_audio():
    """Synth-pad chord progression + sparkle arpeggio, 40 s stereo WAV."""
    sr = 22050
    dur = SCENE_SECONDS * SCENES
    # Am - F - C - G - Am - F - Dm - E  (frequencies, Hz)
    chords = [
        [110.00, 220.00, 261.63, 329.63],
        [87.31, 174.61, 220.00, 261.63],
        [130.81, 196.00, 261.63, 329.63],
        [98.00, 196.00, 246.94, 293.66],
        [110.00, 220.00, 261.63, 329.63],
        [87.31, 174.61, 220.00, 349.23],
        [73.42, 146.83, 220.00, 293.66],
        [82.41, 164.81, 246.94, 329.63],
    ]
    sparkle_notes = [880.0, 1046.5, 1318.5, 1568.0, 1760.0, 1318.5]
    frames = []
    total = sr * dur
    for n in range(total):
        t = n / sr
        scene = min(SCENES - 1, int(t // SCENE_SECONDS))
        local = t - scene * SCENE_SECONDS
        # crossfade into next chord over the last second of each scene
        blend = max(0.0, local - (SCENE_SECONDS - 1.0)) if scene < SCENES - 1 else 0.0
        val = 0.0
        for ci, weight in ((scene, 1.0 - blend), (min(SCENES - 1, scene + 1), blend)):
            if weight <= 0:
                continue
            for fi, f in enumerate(chords[ci]):
                trem = 0.75 + 0.25 * math.sin(math.tau * 0.11 * t + fi * 1.7)
                val += weight * trem * (
                    0.16 * math.sin(math.tau * f * t)
                    + 0.05 * math.sin(math.tau * f * 2 * t + 0.4)
                    + 0.02 * math.sin(math.tau * f * 3 * t + 1.1)
                )
        # sparkle arpeggio: one soft bell note every half second
        step = int(t * 2)
        st = t - step * 0.5
        f = sparkle_notes[step % len(sparkle_notes)] * (1.0 if scene % 2 == 0 else 0.891)
        val += 0.10 * math.exp(-st * 5.0) * math.sin(math.tau * f * t)
        # global fade in/out
        env = min(1.0, t / 1.5, max(0.0, (dur - t) / 2.0))
        sample = int(max(-1.0, min(1.0, val * env)) * 30000)
        frames.append(struct.pack("<hh", sample, sample))
    with wave.open(AUDIO_PATH, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(frames))


# ---------------------------------------------------------------- main

def main():
    print("Synthesising pad audio...")
    make_audio()
    print("Rendering scenes...")
    bases = [build_base(i) for i in range(SCENES)]

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", AUDIO_PATH,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "20", "-preset", "medium",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-movflags", "+faststart",
        VIDEO_PATH,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for frame in range(TOTAL_FRAMES):
            t_global = frame / FPS
            idx = min(SCENES - 1, int(t_global // SCENE_SECONDS))
            t = t_global - idx * SCENE_SECONDS
            base, stars = bases[idx]
            img = base.copy()
            draw_animated(img, idx, t, stars)
            draw_title(img, idx, t)
            # gentle crossfade at scene boundaries (last 0.5 s)
            if idx < SCENES - 1 and t > SCENE_SECONDS - 0.5:
                nxt_base, nxt_stars = bases[idx + 1]
                nxt = nxt_base.copy()
                draw_animated(nxt, idx + 1, 0.0, nxt_stars)
                alpha = (t - (SCENE_SECONDS - 0.5)) / 0.5
                img = Image.blend(img, nxt, alpha * 0.85)
            proc.stdin.write(img.convert("RGB").tobytes())
            if frame % 60 == 0:
                print(f"  frame {frame}/{TOTAL_FRAMES}")
    finally:
        proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", "replace")
    proc.wait()
    if proc.returncode != 0:
        print(err[-3000:], file=sys.stderr)
        raise SystemExit(f"ffmpeg failed with code {proc.returncode}")
    os.remove(AUDIO_PATH)
    size = os.path.getsize(VIDEO_PATH)
    print(f"Wrote {VIDEO_PATH} ({size} bytes, {TOTAL_FRAMES / FPS:.0f}s, {W}x{H})")


if __name__ == "__main__":
    main()
