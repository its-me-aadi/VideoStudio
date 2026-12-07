"""Greek Mythology Shorts - Poseidon cinematic 2D frame generator.

Resolution: 1080x1920
Compatible with the existing 9-element scene tuple structure.

Scene tuple:
(text, sky_top, sky_bottom, sun, sea, tower, figure, big_wings, feathers)

Poseidon-specific visuals are selected using narration keywords.
"""

import math
import os
import random
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Support both package imports and direct execution.
try:
    from .settings import H, W
except ImportError:
    try:
        from settings import H, W
    except ImportError:
        W, H = 1080, 1920


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

FONT_PATHS = [
    "C:/Windows/Fonts/georgiab.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_PATH = next((p for p in FONT_PATHS if os.path.exists(p)), None)


def get_font(size):
    if FONT_PATH:
        return ImageFont.truetype(FONT_PATH, size)
    return ImageFont.load_default()


# ---------------------------------------------------------
# BASIC DRAWING UTILITIES
# ---------------------------------------------------------

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(top, bottom):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line((0, y, W, y), fill=lerp(top, bottom, y / max(1, H - 1)))
    return img


def glow(img, x, y, radius, color, strength=100):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(12, 0, -1):
        r = radius * i / 5
        alpha = int(strength * (1 - i / 13))
        d.ellipse((x-r, y-r, x+r, y+r), fill=(*color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(40))
    base = img.convert("RGBA")
    img.paste(Image.alpha_composite(base, layer).convert("RGB"))


def particles(d, seed=10, count=60, color=(220, 220, 235)):
    rng = random.Random(seed)
    for _ in range(count):
        x = rng.randint(30, W-30)
        y = rng.randint(150, 1500)
        r = rng.randint(2, 6)
        d.ellipse((x-r, y-r, x+r, y+r), fill=color)


def lightning(d, seed=1, count=3, color=(220, 235, 255)):
    """Draw branching bolts across the upper half of the frame."""
    rng = random.Random(seed)
    for _ in range(count):
        x = rng.randint(120, W-120)
        y = rng.randint(100, 420)
        points = [(x, y)]
        for _step in range(rng.randint(5, 8)):
            x += rng.randint(-85, 85)
            y += rng.randint(65, 115)
            points.append((x, y))
        d.line(points, fill=color, width=9)
        d.line(points, fill=(255, 255, 255), width=3)


def vignette(img):
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((-150, -150, W+150, H+150), fill=220)
    mask = mask.filter(ImageFilter.GaussianBlur(150))
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(img, dark, mask)


# ---------------------------------------------------------
# UNDERSEA PALACE
# ---------------------------------------------------------

def sea_palace(d, darkness=0):
    stone = (max(40, 168-darkness), max(40, 176-darkness), max(45, 168-darkness))
    shadow = (max(16, 28-darkness//2), max(18, 62-darkness//3), max(28, 88-darkness//3))
    gold = (max(50, 196-darkness), max(40, 158-darkness), max(30, 78-darkness))

    # Distant reef.
    d.polygon([(0, 980), (160, 820), (340, 980), (560, 760),
               (780, 980), (960, 840), (W, 980), (W, H), (0, H)],
              fill=(18, 58, 78))

    # Hall and pediment.
    d.rectangle((190, 760, 890, 1360), fill=shadow)
    d.polygon([(140, 780), (540, 470), (940, 780)], fill=stone)
    d.rectangle((155, 740, 925, 820), fill=gold)

    for x in range(230, 880, 140):
        d.rectangle((x, 820, x+48, 1320), fill=stone)
        d.ellipse((x-6, 800, x+54, 848), fill=gold)
        d.rectangle((x-10, 1300, x+58, 1355), fill=shadow)

    d.rectangle((0, 1360, W, H), fill=(10, 36, 58))


# ---------------------------------------------------------
# POSEIDON AND TRIDENT
# ---------------------------------------------------------

def trident(d, x, y, scale=1.0, metal=(206, 168, 78), glow_color=None):
    """Draw a three-pronged trident, prongs toward the top of the frame."""
    s = scale
    if glow_color:
        d.ellipse((x-90*s, y-250*s, x+90*s, y+220*s),
                  outline=glow_color, width=max(2, int(7*s)))
    shaft = (112, 74, 36)
    d.line((x, y-160*s, x, y+250*s), fill=shaft, width=max(6, int(16*s)))
    d.rectangle((x-22*s, y+40*s, x+22*s, y+62*s), fill=metal)
    d.rectangle((x-22*s, y+150*s, x+22*s, y+172*s), fill=metal)
    # Crossbar and three prongs.
    d.line((x-78*s, y-150*s, x+78*s, y-150*s), fill=metal, width=max(4, int(12*s)))
    d.line((x, y-150*s, x, y-280*s), fill=metal, width=max(4, int(12*s)))
    d.line((x-78*s, y-150*s, x-78*s, y-250*s), fill=metal, width=max(4, int(12*s)))
    d.line((x+78*s, y-150*s, x+78*s, y-250*s), fill=metal, width=max(4, int(12*s)))
    for px in (-78, 0, 78):
        d.polygon([(x+(px-12)*s, y-248*s), (x+px*s, y-300*s),
                   (x+(px+12)*s, y-248*s)], fill=metal)


def poseidon(d, x=540, y=900, scale=1.0, holding_trident=True):
    """Draw Poseidon as a bearded sea god in a pale robe and teal cape."""
    s = scale
    skin = (198, 150, 118)
    hair = (18, 52, 72)
    robe = (226, 222, 206)
    cape = (16, 92, 112)
    gold = (212, 176, 86)

    # Cape and robe.
    d.polygon([(x-70*s, y-10*s), (x+70*s, y-10*s),
               (x+200*s, y+470*s), (x-185*s, y+470*s)], fill=cape)
    d.polygon([(x-68*s, y+15*s), (x+68*s, y+15*s),
               (x+108*s, y+400*s), (x-108*s, y+400*s)], fill=robe)
    d.rectangle((x-90*s, y+150*s, x+90*s, y+178*s), fill=gold)

    # Folds.
    for offset in [-40, 0, 40]:
        d.line((x+offset*s, y+180*s, x+offset*1.15*s, y+370*s),
               fill=(186, 182, 166), width=max(2, int(5*s)))

    # Neck and head.
    d.rectangle((x-22*s, y-30*s, x+22*s, y+55*s), fill=skin)
    d.ellipse((x-66*s, y-185*s, x+66*s, y-28*s), fill=skin)

    # Sea-dark hair and beard.
    d.ellipse((x-86*s, y-215*s, x+86*s, y-55*s), fill=hair)
    d.ellipse((x-52*s, y-165*s, x+52*s, y-22*s), fill=skin)
    d.polygon([(x-56*s, y-130*s), (x-100*s, y+90*s),
               (x-48*s, y+40*s), (x-30*s, y-70*s)], fill=hair)
    d.polygon([(x+56*s, y-130*s), (x+100*s, y+90*s),
               (x+48*s, y+40*s), (x+30*s, y-70*s)], fill=hair)
    d.polygon([(x-46*s, y-28*s), (x+46*s, y-28*s),
               (x+32*s, y+70*s), (x, y+118*s),
               (x-32*s, y+70*s)], fill=hair)

    # Crown.
    d.polygon([(x-58*s, y-145*s), (x-36*s, y-205*s), (x-14*s, y-150*s),
               (x, y-220*s), (x+14*s, y-150*s), (x+36*s, y-205*s),
               (x+58*s, y-145*s)], fill=gold)

    # Eyes, brows and nose.
    for ex in [-26, 26]:
        d.ellipse((x+(ex-7)*s, y-100*s, x+(ex+7)*s, y-86*s),
                  fill=(28, 32, 40))
        d.line((x+(ex-12)*s, y-114*s, x+(ex+10)*s, y-110*s),
               fill=hair, width=max(2, int(5*s)))
    d.line((x, y-95*s, x-4*s, y-62*s), fill=(130, 90, 78),
           width=max(2, int(4*s)))

    # Legs.
    d.line((x-42*s, y+385*s, x-70*s, y+610*s),
           fill=(186, 168, 130), width=max(10, int(34*s)))
    d.line((x+42*s, y+385*s, x+74*s, y+610*s),
           fill=(186, 168, 130), width=max(10, int(34*s)))

    # Armbands.
    d.rounded_rectangle((x-120*s, y+110*s, x-78*s, y+200*s),
                        radius=8, fill=gold)
    d.rounded_rectangle((x+78*s, y+110*s, x+120*s, y+200*s),
                        radius=8, fill=gold)

    if holding_trident:
        trident(d, x+168*s, y+20*s, 0.72*s)


def olive_tree(d, x=540, y=980, scale=1.0):
    """Twisted olive trunk, silver-green crown, and a few dark fruit."""
    s = scale
    trunk = (92, 62, 38)
    leaf = (78, 112, 62)
    silver = (156, 168, 112)
    d.polygon([(x-18*s, y+280*s), (x+22*s, y+280*s),
               (x+8*s, y-20*s), (x-40*s, y-80*s),
               (x-10*s, y-10*s)], fill=trunk)
    d.polygon([(x-8*s, y+40*s), (x+70*s, y-120*s),
               (x+28*s, y-20*s)], fill=trunk)
    for cx, cy, r in ((0, -40, 150), (-90, 10, 110), (100, 0, 115),
                      (-20, -130, 100), (50, -110, 90)):
        d.ellipse((x+(cx-r)*s, y+(cy-r*0.75)*s, x+(cx+r)*s, y+(cy+r*0.75)*s),
                  fill=leaf)
        d.ellipse((x+(cx-r*0.45)*s, y+(cy-r*0.35)*s,
                   x+(cx+r*0.2)*s, y+(cy+r*0.15)*s), fill=silver)
    rng = random.Random(7)
    for _ in range(14):
        ox = x + rng.randint(-120, 120)*s
        oy = y + rng.randint(-140, 60)*s
        d.ellipse((ox, oy, ox+10*s, oy+14*s), fill=(48, 62, 28))


def acropolis(d, y=1180):
    """A marble temple on a rocky hill."""
    d.polygon([(0, y+80), (180, y-220), (420, y+40),
               (700, y-260), (980, y+20), (W, y+60),
               (W, H), (0, H)], fill=(72, 78, 88))
    d.polygon([(80, y+40), (1000, y+20), (W, y+180), (0, y+200)],
              fill=(98, 92, 78))
    # Temple.
    d.rectangle((330, y-430, 760, y-40), fill=(214, 206, 188))
    d.polygon([(280, y-410), (545, y-620), (810, y-410)], fill=(232, 224, 204))
    d.rectangle((300, y-450, 790, y-400), fill=(196, 164, 86))
    for x in range(360, 730, 70):
        d.rectangle((x, y-400, x+28, y-50), fill=(236, 230, 214))


def salt_spring(d, x=620, y=1180):
    """A rock split by a jet of seawater."""
    d.polygon([(x-180, y+40), (x-40, y-160), (x+30, y-40),
               (x+190, y+20), (x+80, y+180), (x-120, y+170)],
              fill=(88, 90, 98))
    d.polygon([(x-20, y-20), (x+10, y-280), (x+55, y-40), (x+20, y+30)],
              fill=(186, 214, 228))
    d.ellipse((x-30, y-340, x+70, y-250), fill=(210, 230, 238))
    d.ellipse((x-70, y+20, x+150, y+150), fill=(64, 130, 156))


def greek_ship(d, x=540, y=1360, scale=1.0):
    """A small Greek ship with a painted eye and a square sail."""
    s = scale
    hull = [(x-300*s, y), (x-230*s, y+90*s), (x+210*s, y+90*s),
            (x+280*s, y), (x+40*s, y-30*s)]
    d.polygon(hull, fill=(96, 58, 36), outline=(196, 150, 78))
    d.polygon([(x+250*s, y-10*s), (x+360*s, y-25*s), (x+250*s, y+25*s)],
              fill=(70, 42, 28))
    d.ellipse((x+150*s, y-8*s, x+190*s, y+28*s), fill=(230, 230, 220))
    d.ellipse((x+164*s, y+4*s, x+176*s, y+16*s), fill=(20, 30, 40))
    d.line((x-20*s, y-300*s, x-20*s, y), fill=(90, 60, 40),
           width=max(4, int(12*s)))
    d.polygon([(x-8*s, y-280*s), (x+170*s, y-250*s),
               (x+170*s, y-120*s), (x-8*s, y-100*s)],
              fill=(214, 206, 186), outline=(120, 90, 60))


def meander(d, x=540, y=520, width=700):
    """A simple Greek key band. Ornament only, not readable text."""
    left, right = x-width//2, x+width//2
    d.line((left, y, right, y), fill=(196, 164, 86), width=4)
    for px in range(left+20, right-40, 56):
        d.rectangle((px, y-16, px+36, y+16), outline=(212, 184, 110), width=3)
        d.line((px+18, y-16, px+18, y+16), fill=(212, 184, 110), width=3)


def storm_sea(d, horizon=1320):
    d.rectangle((0, horizon, W, H), fill=(10, 42, 68))
    for row in range(8):
        y = horizon + row*65
        for x in range(-40, W, 180):
            d.arc((x, y, x+130, y+45), 190, 345,
                  fill=(48, 120, 148), width=4)


def wave(d, y=980, color=(28, 110, 150), crest=(210, 230, 236)):
    """One tall breaking wave across the frame."""
    pts = [(0, y+220)]
    for i in range(0, W+40, 40):
        pts.append((i, y + int(70*math.sin(i/90.0))))
    pts += [(W, H), (0, H)]
    d.polygon(pts, fill=color)
    crest_pts = []
    for i in range(0, W+40, 30):
        crest_pts.append((i, y + int(70*math.sin(i/90.0)) - 18))
    if len(crest_pts) > 1:
        d.line(crest_pts, fill=crest, width=10)


# ---------------------------------------------------------
# COAST
# ---------------------------------------------------------

def cliffs(d):
    d.polygon([(0, 1280), (150, 860), (340, 1280),
               (560, 780), (820, 1280), (1000, 900),
               (W, 1280), (W, H), (0, H)], fill=(48, 58, 72))


# ---------------------------------------------------------
# CAPTIONS
# ---------------------------------------------------------

def add_caption(img, text):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    max_width = W - 110
    size = 76
    while size >= 40:
        f = get_font(size)
        lines = textwrap.wrap(text, width=27)
        if all(d.textbbox((0, 0), line, font=f)[2] <= max_width
               for line in lines):
            break
        size -= 4

    f = get_font(size)
    lines = textwrap.wrap(text, width=27)
    line_height = size + 22
    total_height = len(lines) * line_height
    y = 1350 - total_height // 2

    d.rounded_rectangle((35, y-35, W-35, y+total_height+35),
                        radius=30, fill=(0, 0, 0, 145))

    for line in lines:
        bbox = d.textbbox((0, 0), line, font=f, stroke_width=3)
        width = bbox[2] - bbox[0]
        d.text(((W-width)//2, y), line, font=f,
               fill=(255, 250, 235), stroke_width=4,
               stroke_fill=(10, 15, 25))
        y += line_height

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


# ---------------------------------------------------------
# SCENE RENDERER
# ---------------------------------------------------------

def scene_png(scene, path):
    """Render one 9-field story scene to a PNG. Keep this API for run.py."""
    text, top, bot, sun, sea, tower, fig, bigwings, feathers = scene
    narration = text.lower()

    img = gradient(top, bot)
    d = ImageDraw.Draw(img)

    if sun:
        sx, sy, sr = sun
        glow(img, sx, sy, sr, (170, 205, 230), 90)
        d = ImageDraw.Draw(img)
        d.ellipse((sx-sr, sy-sr, sx+sr, sy+sr), fill=(226, 236, 244))

    # Scene-specific compositions. Later scenes are tested first so a shared
    # word such as "olive", "sea", or "Poseidon" cannot steal an earlier frame.

    # 1. Opening hero. Checked before every other Poseidon line.
    if "poseidon, god of the oceans" in narration:
        cliffs(d)
        storm_sea(d, 1280)
        poseidon(d, 540, 820, 1.32)
        glow(img, 720, 900, 240, (70, 160, 190), 120)
        particles(d, 1, 80, (180, 220, 230))

    # 14. Closing image: the city and the sea.
    elif "the sea poseidon" in narration or "athena's, the sea" in narration:
        acropolis(d, 1500)
        storm_sea(d, 1180)
        poseidon(d, 540, 780, 1.12)
        glow(img, 540, 620, 280, (80, 150, 190), 110)
        particles(d, 14, 70, (190, 220, 230))
        meander(d, 540, 560, 740)

    # 13. Sailors learn the cost of anger.
    elif "sailors learned" in narration or "fear his anger" in narration:
        storm_sea(d, 1100)
        wave(d, 900, (16, 72, 112))
        greek_ship(d, 620, 1280, 0.85)
        poseidon(d, 280, 760, 0.95)
        lightning(d, 13, 4, (190, 220, 245))
        particles(d, 13, 60, (170, 200, 214))

    # 12. The open sea is still his kingdom.
    elif "remained his kingdom" in narration or "open sea remained" in narration:
        storm_sea(d, 1120)
        wave(d, 860, (18, 96, 140))
        poseidon(d, 540, 800, 1.15)
        glow(img, 540, 980, 260, (60, 150, 180), 100)
        particles(d, 12, 75, (180, 220, 230))

    # 11. The flood drops. The olive is still there.
    elif "still stood" in narration or "flood fell" in narration:
        acropolis(d, 1320)
        storm_sea(d, 1460)
        olive_tree(d, 540, 860, 1.15)
        glow(img, 540, 860, 220, (120, 160, 90), 90)
        particles(d, 11, 40, (180, 200, 160))

    # 10. Waves climb the hills.
    elif "climbed the hills" in narration or "huge waves" in narration:
        cliffs(d)
        wave(d, 720, (14, 78, 120))
        wave(d, 980, (20, 100, 145), (230, 240, 245))
        poseidon(d, 250, 700, 0.9)
        lightning(d, 10, 3)
        particles(d, 10, 50, (190, 220, 230))

    # 9. Poseidon floods Attica.
    elif "attica" in narration or "flooded the fields" in narration:
        acropolis(d, 900)
        storm_sea(d, 1080)
        wave(d, 1000, (18, 88, 120))
        poseidon(d, 540, 620, 0.85)
        lightning(d, 9, 4, (200, 220, 245))
        particles(d, 9, 55, (160, 200, 210))

    # 8. The city takes Athena's name.
    elif "named it athens" in narration or "chose her" in narration:
        acropolis(d, 1240)
        olive_tree(d, 540, 980, 0.85)
        glow(img, 545, 760, 200, (220, 190, 120), 100)
        meander(d, 540, 560, 700)
        particles(d, 8, 40, (230, 210, 160))

    # 7. Athena's olive. "still stood" is already handled above.
    elif "planted an olive" in narration or "olive tree" in narration:
        cliffs(d)
        olive_tree(d, 540, 900, 1.45)
        glow(img, 540, 820, 240, (140, 180, 90), 100)
        particles(d, 7, 45, (190, 210, 150))

    # 6. The trident breaks the rock.
    elif "salt water" in narration or "struck the rock" in narration:
        cliffs(d)
        salt_spring(d, 690, 1120)
        poseidon(d, 300, 820, 1.05)
        glow(img, 700, 980, 200, (120, 190, 210), 110)
        particles(d, 6, 60, (200, 230, 235))

    # 5. Each god must offer one gift.
    elif "one gift" in narration or "offer one" in narration:
        acropolis(d, 1280)
        glow(img, 360, 980, 160, (70, 150, 180), 110)
        glow(img, 740, 980, 160, (150, 170, 80), 100)
        trident(d, 360, 1040, 0.7, glow_color=(120, 190, 210))
        meander(d, 540, 560, 720)
        particles(d, 5, 50, (220, 210, 170))

    # 4. The gods meet on the hill.
    elif "bare hill" in narration or "gods gathered" in narration:
        acropolis(d, 1100)
        glow(img, 800, 280, 180, (230, 200, 140), 90)
        meander(d, 540, 520, 760)
        particles(d, 4, 35, (230, 220, 190))

    # 3. Close view of the trident.
    elif "trident" in narration or "split the earth" in narration:
        cliffs(d)
        trident(d, 540, 980, 2.05, glow_color=(140, 200, 220))
        glow(img, 540, 860, 280, (80, 160, 190), 130)
        meander(d, 540, 1280, 620)
        particles(d, 3, 50, (180, 220, 230))

    # 2. The palace under the waves.
    elif "under the waves" in narration or "palace ruled" in narration:
        sea_palace(d, 0)
        poseidon(d, 540, 900, 0.9)
        glow(img, 540, 560, 250, (90, 180, 200), 105)
        particles(d, 2, 90, (170, 220, 230))
        meander(d, 540, 560, 740)

    # Safe generic fallback, retaining the existing 9-field tuple contract.
    else:
        if tower:
            sea_palace(d, 30)
        if fig:
            poseidon(d, fig[0], fig[1], 1.0)
        if sea:
            storm_sea(d)
        if bigwings:
            lightning(d, 20, 3)
        if feathers:
            particles(d, 21, 70, (180, 220, 230))

    img = vignette(img)
    img = add_caption(img, text)

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    img.save(path, quality=95)
    return path
