"""Draw one scene as a 1080x1920 PNG (Pillow, 2D).

Scene tuple order:
 text, sky top, sky bottom, sun (x,y,r) or None, sea?, tower?,
 figure (x,y,tilt) or None, big wings?, feathers?
"""
import math
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

from .settings import H, W

FONTS = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FONT = next((p for p in FONTS if os.path.exists(p)), None)
font = ImageFont.truetype(FONT, 76) if FONT else ImageFont.load_default(76)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def wing(d, cx, cy, sign, scale=1.0, col=(245, 245, 235)):
    # 5 feathers fanned out from the shoulder
    for i in range(5):
        ang = math.radians(-70 + i * 28)
        L = (170 + i * 18) * scale
        x2 = cx + sign * math.cos(ang) * L
        y2 = cy + math.sin(ang) * L
        d.line([(cx, cy), (x2, y2)], fill=col, width=int(30 * scale))
        d.ellipse([x2 - 16 * scale, y2 - 16 * scale, x2 + 16 * scale, y2 + 16 * scale], fill=col)


def figure(tilt):
    body = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
    b = ImageDraw.Draw(body)
    wing(b, 250, 230, -1)
    wing(b, 250, 230, 1)
    b.rounded_rectangle([215, 215, 285, 360], 28, fill=(200, 90, 60))   # tunic
    b.ellipse([218, 150, 282, 214], fill=(240, 190, 150))               # head
    b.rectangle([225, 355, 245, 440], fill=(240, 190, 150))             # legs
    b.rectangle([255, 355, 275, 440], fill=(240, 190, 150))
    return body.resize((900, 900), Image.LANCZOS).rotate(tilt, resample=Image.BICUBIC)


def scene_png(scene, path):
    text, top, bot, sun, sea, tower, fig, bigwings, feathers = scene
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(top, bot, y / H))
    if sun:
        x, y, r = sun
        for k in range(5, 0, -1):  # glow
            g = lerp(bot, (255, 255, 200), 0.15 * (6 - k))
            d.ellipse([x - r - k * 22, y - r - k * 22, x + r + k * 22, y + r + k * 22], fill=g)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 245, 190))
    if tower:
        d.rectangle([300, 700, 780, 1500], fill=(40, 35, 55))
        d.rectangle([260, 640, 820, 720], fill=(55, 48, 75))
        d.rectangle([480, 900, 600, 1050], fill=(255, 210, 90))  # lit window
        d.rectangle([0, 1500, W, H], fill=(25, 22, 40))
    if sea:
        d.rectangle([0, 1450, W, H], fill=(25, 80, 140))
        for k in range(8):
            yy = 1500 + k * 55
            for xx in range(-40, W + 80, 140):
                d.arc([xx, yy, xx + 120, yy + 40], 200, 340, fill=(120, 190, 240), width=6)
    if bigwings:
        wing(d, 540, 900, -1, 2.0)
        wing(d, 540, 900, 1, 2.0)
        d.rectangle([520, 880, 560, 1300], fill=(150, 110, 70))  # wax bar
    if fig:
        x, y, tilt = fig
        f = figure(tilt)
        img.paste(f, (x - 450, y - 450), f)
    if feathers:
        for k in range(14):
            fx, fy = 120 + (k * 211) % 840, 300 + (k * 137) % 1000
            d.ellipse([fx, fy, fx + 22, fy + 60], fill=(245, 245, 235))
    # caption: lower-middle, above Shorts UI
    lines = textwrap.wrap(text, 20)
    y0 = 1330 - len(lines) * 45
    for n, ln in enumerate(lines):
        d.text((W / 2, y0 + n * 95), ln, font=font, fill="white", anchor="mm",
               stroke_width=7, stroke_fill="black")
    img.save(path)
    return path
