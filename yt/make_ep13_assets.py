"""
yt/make_ep13_assets.py ― 長編 第13話の素材：すねこすりの顔（頭の前にはる絵）
  python3 yt/make_ep13_assets.py → yt/assets/face_sune_<表情>.png（512x384・透明の背景）
  まるい目・小さな三角の鼻・「ω」の口。plead は、うるうるの大きな目。
"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets"); os.makedirs(OUT, exist_ok=True)
W, H = 512, 384
INK = (35, 26, 22, 255); WHITE = (255, 255, 255, 255); NOSE = (230, 120, 130, 255); TEAR = (120, 190, 255, 230)
CHEEK = (255, 150, 160, 120); RED = (200, 40, 40, 255)

def eye(d, cx, cy, kind, side):
    if kind == "closed": d.arc((cx - 46, cy - 20, cx + 46, cy + 30), 200, 340, fill=INK, width=12); return
    if kind == "happy":  d.arc((cx - 46, cy - 4, cx + 46, cy + 56), 200, 340, fill=INK, width=12); return
    if kind == "angry":
        d.ellipse((cx - 30, cy - 26, cx + 30, cy + 34), fill=INK)
        d.polygon([(cx - 50, cy - 50), (cx + 50, cy - 50), (cx + 50, cy - 6 if side < 0 else cy - 40), (cx - 50, cy - 40 if side < 0 else cy - 6)], fill=(0, 0, 0, 0))
        d.line(((cx - 46, cy - 36), (cx + 46, cy - 6)) if side < 0 else ((cx - 46, cy - 6), (cx + 46, cy - 36)), fill=INK, width=12); return
    r = {"plead": 52, "wide": 44}.get(kind, 40)
    d.ellipse((cx - r, cy - r * 1.1, cx + r, cy + r * 1.1), fill=INK)
    d.ellipse((cx - r * 0.55, cy - r * 0.85, cx - r * 0.05, cy - r * 0.3), fill=WHITE)
    d.ellipse((cx + r * 0.15, cy + r * 0.25, cx + r * 0.4, cy + r * 0.5), fill=WHITE)
    if kind == "plead":
        d.ellipse((cx - r * 0.1, cy - r * 0.2, cx + r * 0.25, cy + r * 0.15), fill=WHITE)
    if kind == "wide":
        d.ellipse((cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5), fill=WHITE); d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=INK)

def mouth(d, kind):
    cx, cy = W // 2, 262
    d.polygon([(cx - 16, cy - 30), (cx + 16, cy - 30), (cx, cy - 14)], fill=NOSE)              # 鼻
    if kind == "w":
        d.arc((cx - 36, cy - 20, cx, cy + 14), 0, 180, fill=INK, width=8); d.arc((cx, cy - 20, cx + 36, cy + 14), 0, 180, fill=INK, width=8)
    elif kind == "open":
        d.ellipse((cx - 26, cy - 8, cx + 26, cy + 36), fill=(170, 50, 70, 255), outline=INK, width=7)
        d.ellipse((cx - 12, cy + 14, cx + 12, cy + 32), fill=(240, 120, 140, 255))
    elif kind == "smirk": d.arc((cx - 40, cy - 22, cx + 40, cy + 14), 10, 120, fill=INK, width=8)
    elif kind == "frown": d.arc((cx - 30, cy - 4, cx + 30, cy + 34), 200, 340, fill=INK, width=8)
    elif kind == "wobble":
        pts = [(cx - 40 + 10 * i, cy + (6 if i % 2 else -6)) for i in range(9)]; d.line(pts, fill=INK, width=7)
    elif kind == "o": d.ellipse((cx - 14, cy - 6, cx + 14, cy + 24), fill=(170, 50, 70, 255), outline=INK, width=6)

FACES = {"base": ("n", "w"), "talk": ("n", "open"), "smug": ("closed", "smirk"), "smugtalk": ("closed", "open"),
         "angry": ("angry", "frown"), "angrytalk": ("angry", "open"), "shock": ("wide", "o"), "shocktalk": ("wide", "open"),
         "cry": ("plead", "wobble"), "crytalk": ("plead", "open"), "soft": ("happy", "w"), "softtalk": ("happy", "open"),
         "blink": ("closed", "w"), "plead": ("plead", "w"), "pleadtalk": ("plead", "open")}
for name, (ek, mk) in FACES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for side, cx in ((-1, 150), (1, 362)):
        if name not in ("angry", "angrytalk"):
            d.ellipse((cx - 50 + 20 * side, 200, cx + 50 + 20 * side, 250), fill=CHEEK)        # ほっぺ
        eye(d, cx, 150, ek, side)
        if name.startswith("cry"): d.ellipse((cx - 14 + 30 * side, 200, cx + 14 + 30 * side, 262), fill=TEAR)
    mouth(d, mk)
    if name.startswith("angry"):
        d.line(((440, 40), (476, 40)), fill=RED, width=8); d.line(((458, 22), (458, 58)), fill=RED, width=8)
    im.save(os.path.join(OUT, "face_sune_%s.png" % name))
sheet = Image.new("RGBA", (W * 4, H * 4), (170, 140, 110, 255))
for k, name in enumerate(FACES):
    sheet.alpha_composite(Image.open(os.path.join(OUT, "face_sune_%s.png" % name)), ((k % 4) * W, (k // 4) * H))
sheet.convert("RGB").save("/tmp/claude-0/s/840844851873/scratchpad/sune_faces.png")
print("wrote", len(FACES), "faces")

# ---- 「清掃中」の立て札の文字
from PIL import ImageFont
fp = os.path.join(HERE, "fonts", "DelaGothicOne-Regular.ttf")
lab = Image.new("RGBA", (400, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(lab)
d.rectangle((0, 0, 400, 520), fill=(255, 214, 40, 255)); d.rectangle((14, 14, 386, 506), outline=(30, 30, 30, 255), width=10)
f = ImageFont.truetype(fp, 120)
for k, ch in enumerate("清掃中"): d.text((200, 100 + 150 * k), ch, font=f, fill=(30, 30, 30, 255), anchor="mm")
lab.save(os.path.join(OUT, "sign_seiso.png"))
