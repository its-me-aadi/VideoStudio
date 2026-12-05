"""Norse Mythology Shorts - Thor cinematic 2D frame generator.

Resolution: 1080x1920
Compatible with the existing 9-element scene tuple structure.

Scene tuple:
(text, sky_top, sky_bottom, sun, sea, tower, figure, big_wings, feathers)

Thor-specific visuals are selected using narration keywords.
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
# NORSE WORLD / ASGARD
# ---------------------------------------------------------

def asgard(d, darkness=0):
    gold = (max(45, 180-darkness), max(40, 145-darkness), max(35, 90-darkness))
    shadow = (max(20, 75-darkness), max(20, 65-darkness), max(30, 95-darkness))

    # Distant mountain silhouettes.
    d.polygon([(0, 900), (180, 620), (360, 900), (560, 560),
               (780, 900), (980, 650), (W, 900), (W, H), (0, H)],
              fill=(35, 45, 68))

    # Golden hall.
    d.rectangle((180, 720, 900, 1370), fill=shadow)
    d.polygon([(120, 740), (540, 420), (960, 740)], fill=gold)
    d.rectangle((145, 700, 935, 790), fill=gold)

    for x in range(220, 900, 135):
        d.rectangle((x, 790, x+55, 1320), fill=gold)
        d.ellipse((x-8, 770, x+63, 815), fill=(215, 185, 120))
        d.rectangle((x-12, 1300, x+67, 1350), fill=shadow)

    d.rectangle((0, 1370, W, H), fill=(22, 28, 43))


# ---------------------------------------------------------
# THOR AND MJOLNIR
# ---------------------------------------------------------

def hammer(d, x, y, scale=1.0, metal=(165, 180, 195), glow_color=None):
    """Draw Mjolnir with a short handle and broad rectangular head."""
    s = scale
    if glow_color:
        d.ellipse((x-100*s, y-130*s, x+100*s, y+130*s),
                  outline=glow_color, width=max(2, int(7*s)))
    # Handle behind the head.
    d.rounded_rectangle((x-13*s, y-10*s, x+13*s, y+230*s),
                        radius=max(2, int(8*s)), fill=(105, 65, 40))
    d.rectangle((x-18*s, y+175*s, x+18*s, y+195*s), fill=(205, 180, 120))
    d.rounded_rectangle((x-95*s, y-75*s, x+95*s, y+45*s),
                        radius=max(5, int(16*s)), fill=metal,
                        outline=(225, 230, 235), width=max(2, int(7*s)))
    d.line((x-65*s, y-50*s, x+65*s, y-50*s),
           fill=(235, 240, 245), width=max(2, int(5*s)))


def thor(d, x=540, y=900, scale=1.0, holding_hammer=True):
    """Draw Thor as a powerful red-haired, bearded Norse warrior."""
    s = scale
    skin = (205, 150, 120)
    hair = (145, 55, 28)
    armor = (95, 105, 120)
    cape = (115, 30, 35)

    # Cape and body.
    d.polygon([(x-75*s, y-15*s), (x+75*s, y-15*s),
               (x+210*s, y+470*s), (x-190*s, y+470*s)], fill=cape)
    d.polygon([(x-75*s, y+10*s), (x+75*s, y+10*s),
               (x+125*s, y+390*s), (x-125*s, y+390*s)], fill=armor)

    # Armor details.
    for offset in [-65, -25, 25, 65]:
        d.line((x+offset*s, y+75*s, x+offset*1.3*s, y+340*s),
               fill=(165, 170, 180), width=max(2, int(5*s)))
    d.arc((x-100*s, y+30*s, x+100*s, y+230*s),
          10, 170, fill=(220, 185, 120), width=max(3, int(8*s)))

    # Neck and head.
    d.rectangle((x-24*s, y-35*s, x+24*s, y+65*s), fill=skin)
    d.ellipse((x-68*s, y-190*s, x+68*s, y-25*s), fill=skin)

    # Long red hair framing the face.
    d.ellipse((x-88*s, y-220*s, x+88*s, y-55*s), fill=hair)
    d.ellipse((x-55*s, y-170*s, x+55*s, y-20*s), fill=skin)
    d.polygon([(x-58*s, y-140*s), (x-105*s, y+100*s),
               (x-55*s, y+55*s), (x-35*s, y-80*s)], fill=hair)
    d.polygon([(x+58*s, y-140*s), (x+105*s, y+100*s),
               (x+55*s, y+55*s), (x+35*s, y-80*s)], fill=hair)

    # Beard.
    d.polygon([(x-48*s, y-30*s), (x+48*s, y-30*s),
               (x+35*s, y+75*s), (x, y+125*s),
               (x-35*s, y+75*s)], fill=hair)

    # Eyes, brows and nose.
    for ex in [-27, 27]:
        d.ellipse((x+(ex-7)*s, y-105*s, x+(ex+7)*s, y-91*s),
                  fill=(35, 30, 28))
        d.line((x+(ex-12)*s, y-119*s, x+(ex+10)*s, y-116*s),
               fill=hair, width=max(2, int(5*s)))
    d.line((x, y-100*s, x-5*s, y-65*s), fill=(130, 85, 75),
           width=max(2, int(4*s)))

    # Legs.
    d.line((x-48*s, y+380*s, x-75*s, y+610*s),
           fill=(65, 70, 82), width=max(10, int(38*s)))
    d.line((x+48*s, y+380*s, x+80*s, y+610*s),
           fill=(65, 70, 82), width=max(10, int(38*s)))

    # Bracers.
    d.rounded_rectangle((x-125*s, y+115*s, x-80*s, y+220*s),
                        radius=8, fill=(185, 155, 95))
    d.rounded_rectangle((x+80*s, y+115*s, x+125*s, y+220*s),
                        radius=8, fill=(185, 155, 95))

    if holding_hammer:
        hammer(d, x+175*s, y+80*s, 0.78*s)


# ---------------------------------------------------------
# JORMUNGANDR - THE WORLD SERPENT
# ---------------------------------------------------------

def serpent(d, x=540, y=900, scale=1.0, angry=True):
    """Draw the World Serpent rising in a huge coiling arc."""
    s = scale
    body = (35, 105, 90)
    belly = (125, 155, 115)
    outline = (15, 55, 55)

    # Large coiling body.
    points = []
    for i in range(45):
        t = i / 44
        px = x + math.sin(t * math.pi * 2.2) * 300*s
        py = y + (t - 0.5) * 680*s
        points.append((px, py))
    d.line(points, fill=outline, width=max(25, int(125*s)))
    d.line(points, fill=body, width=max(18, int(95*s)))

    # Scale-like highlights along the visible coil.
    for i in range(8, 40, 3):
        px, py = points[i]
        d.arc((px-35*s, py-22*s, px+35*s, py+30*s),
              10, 160, fill=(100, 165, 130), width=max(2, int(5*s)))

    # Raised head.
    hx = x + 190*s
    hy = y - 340*s
    d.polygon([(hx-65*s, hy+20*s), (hx+35*s, hy-65*s),
               (hx+145*s, hy-35*s), (hx+115*s, hy+65*s),
               (hx+20*s, hy+100*s)], fill=body, outline=outline)
    d.ellipse((hx+35*s, hy-28*s, hx+58*s, hy-5*s),
              fill=(255, 190, 55) if angry else (230, 220, 120))
    d.ellipse((hx+100*s, hy-28*s, hx+123*s, hy-5*s),
              fill=(255, 190, 55) if angry else (230, 220, 120))
    d.polygon([(hx+55*s, hy+55*s), (hx+150*s, hy+35*s),
               (hx+100*s, hy+85*s)], fill=(25, 35, 35))
    # Fangs.
    d.polygon([(hx+75*s, hy+42*s), (hx+88*s, hy+80*s),
               (hx+98*s, hy+45*s)], fill=(235, 230, 205))
    d.polygon([(hx+112*s, hy+40*s), (hx+125*s, hy+72*s),
               (hx+132*s, hy+35*s)], fill=(235, 230, 205))



def longship(d, x=540, y=1320, scale=1.0):
    """Draw a Norse longship cutting through rough water."""
    s = scale
    hull = [(x-360*s, y), (x-270*s, y+105*s), (x+250*s, y+105*s),
            (x+365*s, y), (x+230*s, y+45*s), (x-245*s, y+45*s)]
    d.polygon(hull, fill=(95, 48, 32), outline=(205, 155, 90))
    d.line((x-300*s, y+35*s, x+300*s, y+35*s),
           fill=(225, 180, 105), width=max(2, int(8*s)))
    # Shield row along the gunwale.
    for sx in range(-240, 260, 80):
        d.ellipse((x+(sx-27)*s, y-5*s, x+(sx+27)*s, y+48*s),
                  fill=(175, 115, 55), outline=(235, 195, 120),
                  width=max(1, int(3*s)))
    # Mast and striped sail.
    d.line((x, y-390*s, x, y+5*s), fill=(95, 65, 45),
           width=max(4, int(13*s)))
    d.polygon([(x+12*s, y-365*s), (x+245*s, y-145*s),
               (x+12*s, y-110*s)], fill=(205, 195, 165),
              outline=(105, 75, 55))
    for i in range(1, 5):
        yy = y-365*s + i*50*s
        d.line((x+20*s, yy, x+(i*45+20)*s, y+(-365+i*50+190)*s),
               fill=(145, 45, 45), width=max(2, int(5*s)))


def runic_details(d, x=540, y=520, width=700):
    """Subtle Norse-inspired geometric ornament, not readable text."""
    left, right = x-width//2, x+width//2
    d.line((left, y, right, y), fill=(190, 155, 95), width=4)
    for px in range(left+25, right-15, 70):
        d.polygon([(px, y-18), (px+18, y), (px, y+18), (px-18, y)],
                  outline=(210, 175, 110), width=3)
        d.line((px-10, y-10, px+10, y+10), fill=(210, 175, 110), width=2)

def storm_sea(d, horizon=1320):
    d.rectangle((0, horizon, W, H), fill=(15, 40, 65))
    for row in range(8):
        y = horizon + row*65
        for x in range(-40, W, 180):
            d.arc((x, y, x+130, y+45), 190, 345,
                  fill=(65, 110, 135), width=4)


# ---------------------------------------------------------
# STONE / RAGNAROK ATMOSPHERE
# ---------------------------------------------------------

def mountains(d):
    d.polygon([(0, 1250), (170, 850), (350, 1250),
               (580, 760), (820, 1250), (1000, 900),
               (W, 1250), (W, H), (0, H)], fill=(30, 38, 55))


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
        glow(img, sx, sy, sr, (185, 205, 255), 90)
        d = ImageDraw.Draw(img)
        d.ellipse((sx-sr, sy-sr, sx+sr, sy+sr), fill=(225, 232, 245))

    # Scene-specific compositions. The tests are deliberately ordered so a
    # late mention of Ragnarok cannot steal the final-scene composition.

    # 1. Opening hero reveal. Keep this before the prophecy branch because
    # the hook also uses the word "destined".
    if "thor, the god of thunder" in narration:
        mountains(d)
        thor(d, 540, 850, 1.36)
        lightning(d, 1, 6)
        glow(img, 715, 950, 245, (110, 155, 255), 125)
        particles(d, 1, 80)

    # 14. Thor's legacy / closing image.
    elif "even a god" in narration or "price of ragnarok" in narration or "escape his fate" in narration:
        mountains(d)
        thor(d, 540, 850, 1.22, holding_hammer=False)
        hammer(d, 790, 1060, 0.62, glow_color=(140, 180, 255))
        lightning(d, 14, 4)
        glow(img, 540, 680, 300, (115, 155, 230), 115)
        particles(d, 14, 80, (205, 215, 235))
        runic_details(d, 540, 590, 760)

    # 13. Venom takes its toll; Thor's final nine steps.
    elif "venom" in narration or "poison" in narration or "nine steps" in narration:
        mountains(d)
        thor(d, 540, 850, 1.18, holding_hammer=False)
        glow(img, 540, 1050, 230, (105, 165, 105), 110)
        particles(d, 13, 95, (150, 190, 125))
        # Nine fading footprints lead away from the serpent.
        for i in range(9):
            fx = 260 + i*68
            fy = 1480 + (i % 2)*32
            d.ellipse((fx, fy, fx+28, fy+58), fill=(105, 125, 105))
        lightning(d, 13, 2, (165, 190, 210))

    # 12. Jormungandr falls.
    elif "struck down" in narration or "defeating the monster" in narration or "defeated the serpent" in narration:
        storm_sea(d, 1240)
        serpent(d, 700, 1110, 1.0, angry=False)
        thor(d, 285, 880, 1.0)
        lightning(d, 12, 5, (220, 235, 255))
        glow(img, 680, 850, 245, (190, 220, 255), 120)
        particles(d, 12, 65)

    # 11. The titanic clash.
    elif "clashed" in narration or "final confrontation" in narration or "battle of legends" in narration:
        mountains(d)
        serpent(d, 760, 1020, 1.08)
        thor(d, 250, 900, 1.05)
        lightning(d, 11, 6)
        glow(img, 540, 850, 260, (105, 155, 235), 120)
        particles(d, 11, 65)

    # 10. Mjolnir's thunder strike.
    elif "thunderous strike" in narration or "raised mjolnir" in narration or "unleashed" in narration:
        storm_sea(d, 1260)
        serpent(d, 760, 1080, 0.98)
        thor(d, 250, 900, 1.0)
        lightning(d, 10, 7, (225, 235, 255))
        glow(img, 560, 760, 270, (160, 200, 255), 145)

    # 9. The serpent bursts out of the sea.
    elif "erupted" in narration or "rose from the depths" in narration or "rose from" in narration:
        storm_sea(d, 1240)
        serpent(d, 530, 1050, 1.42)
        longship(d, 300, 1460, 0.72)
        lightning(d, 9, 5)
        glow(img, 750, 720, 230, (85, 155, 145), 120)
        particles(d, 9, 75, (155, 205, 195))

    # 8. Thor's boat crosses the storm.
    elif "stormy sea" in narration or "beneath the waves" in narration or "across the sea" in narration:
        storm_sea(d, 1150)
        longship(d, 540, 1390, 1.05)
        thor(d, 540, 880, 0.82)
        lightning(d, 8, 4)
        glow(img, 540, 1030, 250, (80, 135, 185), 95)

    # 7. Thor sets out for the final battle.
    elif "marched" in narration or "greatest challenge" in narration or "final battle approached" in narration:
        mountains(d)
        thor(d, 540, 850, 1.25)
        lightning(d, 7, 3)
        glow(img, 720, 900, 200, (125, 170, 245), 105)
        runic_details(d, 540, 590, 720)

    # 6. The prophecy of Ragnarok.
    elif "prophecy" in narration or "ragnarok" in narration or "destined" in narration:
        mountains(d)
        lightning(d, 6, 7, (255, 190, 135))
        glow(img, 540, 660, 310, (190, 75, 55), 125)
        particles(d, 6, 115, (235, 145, 105))
        runic_details(d, 540, 530, 780)

    # 5. The serpent coils around Midgard.
    elif "midgard" in narration or "encircling the entire world" in narration or "coiled around" in narration:
        storm_sea(d, 1180)
        serpent(d, 500, 1050, 1.48, angry=False)
        mountains(d)
        # A small globe makes the scale of the serpent clear.
        d.ellipse((355, 650, 725, 1020), outline=(170, 195, 175), width=8)
        d.arc((390, 650, 690, 1020), 70, 290, fill=(170, 195, 175), width=5)
        d.arc((355, 735, 725, 935), 0, 180, fill=(170, 195, 175), width=5)
        particles(d, 5, 70, (120, 175, 160))

    # 4. First glimpse of Jormungandr in the deep.
    elif "jormungandr" in narration or "world serpent" in narration or "beneath the ocean" in narration:
        storm_sea(d, 1160)
        serpent(d, 520, 1080, 1.25)
        lightning(d, 4, 3)
        glow(img, 760, 730, 250, (65, 145, 130), 115)
        particles(d, 4, 65, (105, 165, 150))

    # 3. Close-up of Mjolnir.
    elif "mjolnir" in narration or "hammer" in narration:
        mountains(d)
        hammer(d, 540, 850, 2.15, glow_color=(170, 205, 255))
        lightning(d, 3, 5)
        glow(img, 540, 900, 290, (120, 170, 255), 135)
        runic_details(d, 540, 1190, 620)

    # 2. Thor in the halls of Asgard.
    elif "asgard" in narration or "realm" in narration:
        asgard(d, 0)
        thor(d, 540, 900, 0.92, holding_hammer=True)
        glow(img, 540, 600, 260, (245, 190, 105), 105)
        particles(d, 2, 85, (235, 205, 145))
        runic_details(d, 540, 570, 760)

    # Safe generic fallback, retaining the existing 9-field tuple contract.
    else:
        if tower:
            asgard(d, 30)
        if fig:
            thor(d, fig[0], fig[1], 1.0)
        if sea:
            storm_sea(d)
        if bigwings:
            lightning(d, 20, 3)
        if feathers:
            particles(d, 21, 70)

    img = vignette(img)
    img = add_caption(img, text)

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    img.save(path, quality=95)
    return path
