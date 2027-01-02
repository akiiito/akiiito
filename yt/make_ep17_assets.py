"""
yt/make_ep17_assets.py ― 長編 第17話の素材：山姥の顔（頭の前にはる絵）と、カウンターに立てる「休憩中」の札
  python3 yt/make_ep17_assets.py → yt/assets/face_ymb_<表情>.png（512x384）・yt/assets/plate_kyukei.png
  太い白まゆ・目じりのしわ・かぎ鼻・大きな口（笑うと、きばが２本）。
"""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets"); os.makedirs(OUT, exist_ok=True)
W, H = 512, 384
INK = (40, 28, 22, 255); WHITE = (255, 255, 255, 255); BROW = (245, 245, 240, 255); WR = (120, 80, 60, 200)
TEAR = (120, 190, 255, 230); RED = (200, 40, 40, 255); MOUTH = (120, 30, 40, 255)

def brow(d, cx, side, kind):
    y = {"angry": 92, "shock": 70, "cry": 84}.get(kind, 86)
    if kind == "angry": pts = [(cx - 60 * side, y - 18), (cx + 50 * side, y + 14)]
    elif kind == "cry": pts = [(cx - 60 * side, y + 14), (cx + 50 * side, y - 14)]
    else: pts = [(cx - 60 * side, y + 4), (cx + 50 * side, y - 6)]
    d.line(pts, fill=INK, width=34); d.line(pts, fill=BROW, width=24)

def eye(d, cx, cy, kind, side):
    if kind in ("closed", "happy"):
        box = (cx - 38, cy - 10, cx + 38, cy + 34) if kind == "closed" else (cx - 38, cy, cx + 38, cy + 44)
        d.arc(box, 200, 340, fill=INK, width=10)
    elif kind == "wide":
        d.ellipse((cx - 36, cy - 36, cx + 36, cy + 36), fill=WHITE, outline=INK, width=8); d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=INK)
    elif kind == "angry":
        d.ellipse((cx - 30, cy - 14, cx + 30, cy + 22), fill=(255, 235, 120, 255), outline=INK, width=8); d.ellipse((cx - 8, cy - 6, cx + 8, cy + 14), fill=INK)
    else:
        d.ellipse((cx - 22, cy - 20, cx + 22, cy + 24), fill=INK); d.ellipse((cx - 12, cy - 14, cx, cy - 2), fill=WHITE)
    for k in range(3):                                                    # 目じりのしわ
        a = 40 + 18 * k
        d.line(((cx + 44 * side, cy - 4 + 10 * (k - 1)), (cx + 66 * side, cy - 12 + 18 * (k - 1))), fill=WR, width=5)

def mouth(d, kind):
    cx, cy = W // 2, 272
    if kind == "grin":
        d.chord((cx - 80, cy - 40, cx + 80, cy + 40), 0, 180, fill=MOUTH, outline=INK, width=8)
        d.polygon([(cx - 50, cy), (cx - 36, cy), (cx - 43, cy + 20)], fill=WHITE); d.polygon([(cx + 36, cy), (cx + 50, cy), (cx + 43, cy + 20)], fill=WHITE)
    elif kind == "open":
        d.ellipse((cx - 40, cy - 14, cx + 40, cy + 40), fill=MOUTH, outline=INK, width=8)
        d.polygon([(cx - 28, cy - 8), (cx - 16, cy - 8), (cx - 22, cy + 8)], fill=WHITE)
    elif kind == "line": d.line(((cx - 50, cy + 6), (cx + 50, cy + 6)), fill=INK, width=9)
    elif kind == "frown": d.arc((cx - 50, cy, cx + 50, cy + 50), 200, 340, fill=INK, width=9)
    elif kind == "smile": d.arc((cx - 56, cy - 34, cx + 56, cy + 22), 20, 160, fill=INK, width=9)
    elif kind == "wobble": d.line([(cx - 48 + 12 * i, cy + 8 + (7 if i % 2 else -7)) for i in range(9)], fill=INK, width=8)
    elif kind == "o": d.ellipse((cx - 20, cy - 8, cx + 20, cy + 34), fill=MOUTH, outline=INK, width=7)

FACES = {"base": ("n", "line", "n"), "talk": ("n", "open", "n"), "grin": ("n", "grin", "n"), "grintalk": ("angry", "grin", "angry"),
         "angry": ("angry", "frown", "angry"), "angrytalk": ("angry", "open", "angry"), "shock": ("wide", "o", "shock"), "shocktalk": ("wide", "open", "shock"),
         "cry": ("closed", "wobble", "cry"), "crytalk": ("closed", "open", "cry"), "soft": ("happy", "smile", "n"), "softtalk": ("happy", "open", "n"),
         "blink": ("closed", "line", "n")}
for name, (ek, mk, bk) in FACES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for side, cx in ((-1, 160), (1, 352)):
        eye(d, cx, 150, ek, side); brow(d, cx, side, bk)
        if name.startswith("cry"): d.ellipse((cx - 12 + 10 * side, 190, cx + 12 + 10 * side, 250), fill=TEAR)
    d.line(((W // 2 - 6, 150), (W // 2 + 22, 222), (W // 2 - 10, 226)), fill=INK, width=9, joint="curve")   # かぎ鼻
    d.arc((W // 2 - 120, 190, W // 2 - 60, 300), 100, 200, fill=WR, width=6); d.arc((W // 2 + 60, 190, W // 2 + 120, 300), -20, 80, fill=WR, width=6)  # ほうれい線
    mouth(d, mk)
    if name.startswith("angry"):
        d.line(((440, 40), (476, 40)), fill=RED, width=8); d.line(((458, 22), (458, 58)), fill=RED, width=8)
    im.save(os.path.join(OUT, "face_ymb_%s.png" % name))

# 「休憩中」の札（カウンターに立てる板に、はる）
pl = Image.new("RGBA", (512, 256), (252, 250, 240, 255)); d = ImageDraw.Draw(pl)
d.rectangle((8, 8, 503, 247), outline=(30, 120, 60, 255), width=14)
f = ImageFont.truetype(os.path.join(HERE, "fonts", "MPLUSRounded1c-ExtraBold.ttf"), 120)
w = d.textlength("休憩中", font=f); d.text(((512 - w) / 2, 40), "休憩中", font=f, fill=(30, 30, 30, 255))
pl.save(os.path.join(OUT, "plate_kyukei.png"))

sheet = Image.new("RGBA", (W * 4, H * 4), (225, 200, 175, 255))
for k, name in enumerate(FACES):
    sheet.alpha_composite(Image.open(os.path.join(OUT, "face_ymb_%s.png" % name)), ((k % 4) * W, (k // 4) * H))
sheet.convert("RGB").save("/tmp/claude-0/s/840844851873/scratchpad/yama_faces.png")
print("wrote", len(FACES), "faces + plate")
