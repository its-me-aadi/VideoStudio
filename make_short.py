# make_short.py - myth Short, 1 file. Piper voice + Pillow 2D + ffmpeg.
# Run:  python make_short.py          (real voice)
#       python make_short.py --dry    (silent test, no Piper needed)
import math, os, subprocess, sys, textwrap, wave
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, PAD = 1080, 1920, 30, 0.4
MODEL = "en_US-amy-medium.onnx"  # + .onnx.json beside it
OUT = "out"
DRY = "--dry" in sys.argv

# text, sky top, sky bottom, sun (x,y,r) or None, sea?, tower?, figure (x,y,tilt) or None, big wings?, feathers?
SCENES = [
    ("He flew too close to the sun. But that is not why Icarus fell.",
     (255, 170, 60), (255, 230, 150), (540, 420, 190), True, False, (540, 700, -10), False, False),
    ("Daedalus built a maze for King Minos. Then Minos locked him and his son in a tower.",
     (20, 20, 60), (70, 50, 110), (850, 330, 90), False, True, None, False, False),
    ("No way out by land or sea. So Daedalus watched the birds, and built wings from feathers and wax.",
     (40, 60, 120), (120, 150, 210), None, False, False, None, True, False),
    ("Fly the middle, he warned. Too low, the sea soaks you. Too high, the sun melts you.",
     (90, 170, 240), (200, 235, 255), (540, 300, 150), True, False, (540, 780, 0), False, False),
    ("They took off. Icarus felt free. So he went higher. And higher.",
     (255, 150, 50), (255, 215, 120), (540, 450, 230), True, False, (540, 580, -25), False, False),
    ("The wax melted. The feathers scattered. He fell into the sea.",
     (255, 120, 40), (255, 200, 110), (540, 380, 210), True, False, (700, 900, 150), False, True),
    ("The warning was not the problem. Ignoring it was. Which sky would you fly?",
     (30, 40, 90), (240, 150, 110), (540, 760, 120), True, False, None, False, False),
]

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


def figure(d, x, y, tilt):
    body = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
    b = ImageDraw.Draw(body)
    wing(b, 250, 230, -1)
    wing(b, 250, 230, 1)
    b.rounded_rectangle([215, 215, 285, 360], 28, fill=(200, 90, 60))   # tunic
    b.ellipse([218, 150, 282, 214], fill=(240, 190, 150))               # head
    b.rectangle([225, 355, 245, 440], fill=(240, 190, 150))             # legs
    b.rectangle([255, 355, 275, 440], fill=(240, 190, 150))
    body = body.resize((900, 900), Image.LANCZOS).rotate(tilt, resample=Image.BICUBIC)
    return body


def frame(i, s):
    _, top, bot, sun, sea, tower, fig, bigwings, feathers = s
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
        f = figure(d, x, y, tilt)
        img.paste(f, (x - 450, y - 450), f)
    if feathers:
        for k in range(14):
            fx, fy = 120 + (k * 211) % 840, 300 + (k * 137) % 1000
            d.ellipse([fx, fy, fx + 22, fy + 60], fill=(245, 245, 235))
    # caption: lower-middle, above Shorts UI
    lines = textwrap.wrap(s[0], 20)
    y0 = 1330 - len(lines) * 45
    for n, ln in enumerate(lines):
        d.text((W / 2, y0 + n * 95), ln, font=font, fill="white", anchor="mm",
               stroke_width=7, stroke_fill="black")
    p = f"{OUT}/f{i}.png"
    img.save(p)
    return p


def voice(i, text):
    wav = f"{OUT}/v{i}.wav"
    if DRY:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=22050:cl=mono", "-t", str(len(text.split()) / 2.7), wav], check=True)
    else:
        subprocess.run([sys.executable, "-m", "piper", "-m", MODEL, "-f", wav],
                       input=text.encode(), check=True)
    return wav


os.makedirs(OUT, exist_ok=True)
clips = []
for i, s in enumerate(SCENES):
    png, wav = frame(i, s), voice(i, s[0])
    with wave.open(wav) as w:
        dur = w.getnframes() / w.getframerate() + PAD
    n = int(dur * FPS)
    clip = f"{OUT}/c{i}.mp4"
    zoom = "min(zoom+0.0007,1.2)" if i % 2 == 0 else "if(eq(on,1),1.2,max(zoom-0.0007,1.0))"  # alternate in/out
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-i", wav,
                    "-vf", f"scale=2160:-1,zoompan=z='{zoom}':d={n}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS}",
                    "-af", f"apad=pad_dur={PAD}", "-t", f"{dur:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "44100", clip], check=True)
    clips.append(clip)

with open(f"{OUT}/list.txt", "w") as f:
    f.write("".join(f"file '{os.path.basename(c)}'\n" for c in clips))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", f"{OUT}/list.txt",
                "-c", "copy", "icarus_short.mp4"], check=True)
print("done: icarus_short.mp4")
