"""
yt/make_ep15_assets.py ― 長編 第15話の素材：一本だたら（目がひとつの、かじ屋）の顔（体の前にはる絵）
  python3 yt/make_ep15_assets.py → yt/assets/face_ippon_<表情>.png（512x384・透明の背景）
  まん中に大きな目がひとつ・太いまゆ（ひとつ）・大きな口・白いひげ。squint は、目をほそめて見る顔。
"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets"); os.makedirs(OUT, exist_ok=True)
W, H = 512, 384
INK = (30, 22, 18, 255); WHITE = (255, 255, 250, 255); TEAR = (120, 190, 255, 230); SWEAT = (150, 210, 255, 230); RED = (200, 40, 40, 255)
MOUTH = (120, 30, 35, 255)

def eye(d, cx, cy, kind, side):
    if kind == "closed": d.arc((cx - 50, cy - 20, cx + 50, cy + 30), 200, 340, fill=INK, width=14); return
    if kind == "happy":  d.arc((cx - 50, cy - 4, cx + 50, cy + 56), 200, 340, fill=INK, width=14); return
    if kind == "squint":
        d.line(((cx - 70, cy), (cx + 70, cy - 6)), fill=INK, width=16); d.ellipse((cx - 16, cy - 14, cx + 16, cy + 10), fill=INK); return
    r = {"wide": 84, "small": 62, "big": 74}.get(kind, 74)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=INK, width=10)
    pr = {"wide": 16, "small": 20}.get(kind, 30)
    d.ellipse((cx - pr, cy - pr + 4, cx + pr, cy + pr + 4), fill=INK)

def brow(d, cx, cy, kind, side):
    y = cy - 70
    if kind == "angry":  pts = ((cx - 64, y - 20), (cx + 64, y + 16)) if side < 0 else ((cx - 64, y + 16), (cx + 64, y - 20))
    elif kind == "sad":  pts = ((cx - 64, y + 14), (cx + 64, y - 18)) if side < 0 else ((cx - 64, y - 18), (cx + 64, y + 14))
    elif kind == "up":   pts = ((cx - 60, y - 22), (cx + 60, y - 22))
    else:                pts = ((cx - 60, y - 6), (cx + 60, y - 6))
    d.line(pts, fill=INK, width=22)

def mouth(d, kind):
    cx, cy = W // 2, 280
    if kind == "flat":    d.line(((cx - 70, cy), (cx + 70, cy)), fill=INK, width=12)
    elif kind == "grin":
        d.chord((cx - 100, cy - 40, cx + 100, cy + 50), 0, 180, fill=MOUTH, outline=INK, width=10)
        for k in range(5): d.rectangle((cx - 80 + 34 * k, cy + 4, cx - 52 + 34 * k, cy + 20), fill=WHITE)
    elif kind in ("open", "shout"):
        hh = 40 if kind == "open" else 56
        d.ellipse((cx - 80, cy - hh, cx + 80, cy + hh), fill=MOUTH, outline=INK, width=10)
        d.rectangle((cx - 50, cy - hh + 8, cx + 50, cy - hh + 22), fill=WHITE)
    elif kind == "frown": d.arc((cx - 70, cy - 10, cx + 70, cy + 60), 200, 340, fill=INK, width=12)
    elif kind == "smile": d.arc((cx - 80, cy - 60, cx + 80, cy + 20), 20, 160, fill=INK, width=12)
    elif kind == "wobble":
        pts = [(cx - 70 + 17.5 * i, cy + (10 if i % 2 else -10)) for i in range(9)]; d.line(pts, fill=INK, width=10)

FACES = {"base": ("n", "flat", "flat"), "talk": ("n", "flat", "open"),
         "smug": ("small", "flat", "grin"), "smugtalk": ("small", "flat", "open"),
         "angry": ("small", "angry", "frown"), "angrytalk": ("small", "angry", "shout"),
         "shock": ("wide", "up", "open"), "shocktalk": ("wide", "up", "shout"),
         "squint": ("squint", "squint", "frown"), "squinttalk": ("squint", "squint", "open"),
         "cry": ("n", "sad", "wobble"), "crytalk": ("n", "sad", "open"),
         "soft": ("happy", "flat", "smile"), "softtalk": ("happy", "flat", "open"), "blink": ("closed", "flat", "flat")}
for name, (ek, bk, mk) in FACES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = W // 2
    eye(d, cx, 150, ek if ek != "n" else "big", -1)
    if bk == "angry":  d.line(((cx - 80, 50), (cx, 80), (cx + 80, 50)), fill=INK, width=22, joint="curve")
    elif bk == "sad":  d.line(((cx - 80, 80), (cx, 52), (cx + 80, 80)), fill=INK, width=22, joint="curve")
    elif bk == "up":   d.line(((cx - 80, 40), (cx + 80, 40)), fill=INK, width=22)
    elif bk == "squint": d.line(((cx - 80, 82), (cx + 80, 74)), fill=INK, width=22)
    else:              d.line(((cx - 80, 60), (cx + 80, 60)), fill=INK, width=22)
    if name.startswith("cry"): d.ellipse((cx + 50, 200, cx + 82, 270), fill=TEAR)
    for k in range(7): d.ellipse((cx - 150 + 50 * k - 30, 330, cx - 150 + 50 * k + 30, 384), fill=(240, 240, 236, 255))      # 白いひげ
    if name.startswith("angry"):
        d.line(((440, 30), (480, 30)), fill=RED, width=9); d.line(((460, 10), (460, 50)), fill=RED, width=9)
    mouth(d, mk)
    im.save(os.path.join(OUT, "face_ippon_%s.png" % name))
sheet = Image.new("RGBA", (W * 4, H * 4), (190, 150, 110, 255))
for k, name in enumerate(FACES):
    sheet.alpha_composite(Image.open(os.path.join(OUT, "face_ippon_%s.png" % name)), ((k % 4) * W, (k // 4) * H))
sheet.convert("RGB").save("/tmp/claude-0/s/840844851873/scratchpad/ippon_faces.png")
print("wrote", len(FACES), "faces")
