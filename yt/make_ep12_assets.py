"""
yt/make_ep12_assets.py ― 長編 第12話の素材：付喪神（古いレジ）の顔（前の板にはる絵）
  python3 yt/make_ep12_assets.py → yt/assets/face_tsuku_<表情>.png（512x320・透明の背景）
  目は丸いメーターの形（昔のレジの金額の窓）。口は、横長の口。
"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets"); os.makedirs(OUT, exist_ok=True)
W, H = 512, 320
INK = (30, 22, 18, 255); WHITE = (250, 248, 240, 255); TEAR = (120, 190, 255, 230); RED = (200, 40, 40, 255)

def eye(d, cx, cy, kind, side):
    r = 62
    if kind == "closed":
        d.arc((cx - r, cy - 30, cx + r, cy + 40), 200, 340, fill=INK, width=12); return
    if kind == "happy":
        d.arc((cx - r, cy - 10, cx + r, cy + 70), 200, 340, fill=INK, width=12); return
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=INK, width=10)
    pr = {"wide": 16, "small": 14}.get(kind, 26)
    off = {"side": (14 * side, 4)}.get(kind, (0, 6))
    d.ellipse((cx + off[0] - pr, cy + off[1] - pr, cx + off[0] + pr, cy + off[1] + pr), fill=INK)
    d.ellipse((cx + off[0] - pr // 2 + 6, cy + off[1] - pr + 4, cx + off[0] + 6, cy + off[1] - pr // 3), fill=WHITE)

def brow(d, cx, cy, kind, side):
    if kind is None: return
    y = cy - 92
    if kind == "angry":  a, b = (cx - 60, y - 10 * -side), (cx + 60, y + 10 * -side); a, b = ((cx - 60, y - 18), (cx + 60, y + 18)) if side < 0 else ((cx - 60, y + 18), (cx + 60, y - 18))
    elif kind == "sad":  a, b = ((cx - 60, y + 14), (cx + 60, y - 14)) if side < 0 else ((cx - 60, y - 14), (cx + 60, y + 14))
    elif kind == "up":   a, b = (cx - 55, y - 12), (cx + 55, y - 12)
    else:                a, b = (cx - 55, y), (cx + 55, y)
    d.line((a, b), fill=INK, width=16)

def mouth(d, kind):
    cx, cy = W // 2, 268
    if kind == "flat":    d.line(((cx - 50, cy), (cx + 50, cy)), fill=INK, width=12)
    elif kind == "smile": d.arc((cx - 70, cy - 50, cx + 70, cy + 20), 20, 160, fill=INK, width=12)
    elif kind == "smirk": d.line(((cx - 60, cy + 6), (cx + 50, cy - 14)), fill=INK, width=12)
    elif kind == "frown": d.arc((cx - 60, cy - 6, cx + 60, cy + 50), 200, 340, fill=INK, width=12)
    elif kind in ("open", "shout"):
        hh = 34 if kind == "open" else 46
        d.rounded_rectangle((cx - 70, cy - hh, cx + 70, cy + hh * 0.6), 18, fill=(90, 20, 25, 255), outline=INK, width=10)
        d.rectangle((cx - 50, cy - hh + 6, cx + 50, cy - hh + 18), fill=WHITE)          # 上の歯（引き出しの金具に見えるように四角）
    elif kind == "o":     d.ellipse((cx - 22, cy - 30, cx + 22, cy + 16), fill=(90, 20, 25, 255), outline=INK, width=8)
    elif kind == "wobble":
        pts = [(cx - 60 + 15 * i, cy + (8 if i % 2 else -8)) for i in range(9)]; d.line(pts, fill=INK, width=10)

FACES = {  # 目・まゆ・口・おまけ
    "base": ("n", "flat", "flat"), "talk": ("n", "flat", "open"),
    "smug": ("small", "flat", "smirk"), "smugtalk": ("small", "flat", "open"),
    "angry": ("small", "angry", "frown"), "angrytalk": ("small", "angry", "shout"),
    "shock": ("wide", "up", "o"), "shocktalk": ("wide", "up", "open"),
    "cry": ("n", "sad", "wobble"), "crytalk": ("n", "sad", "open"),
    "soft": ("happy", "flat", "smile"), "softtalk": ("happy", "flat", "open"),
    "blink": ("closed", "flat", "flat"),
}
for name, (ek, bk, mk) in FACES.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for side, cx in ((-1, 150), (1, 362)):
        eye(d, cx, 120, ek, side); brow(d, cx, 120, bk, side)
        if name.startswith("cry"):
            d.ellipse((cx - 14, 190, cx + 14, 240), fill=TEAR)
        if name.startswith("angry"):
            pass
    mouth(d, mk)
    if name.startswith("angry"):                      # 怒りマーク
        d.line(((440, 30), (470, 30)), fill=RED, width=8); d.line(((455, 15), (455, 45)), fill=RED, width=8)
    im.save(os.path.join(OUT, "face_tsuku_%s.png" % name))
sheet = Image.new("RGBA", (W * 4, H * 4), (200, 170, 110, 255))
for k, name in enumerate(FACES):
    sheet.alpha_composite(Image.open(os.path.join(OUT, "face_tsuku_%s.png" % name)), ((k % 4) * W, (k // 4) * H))
sheet.convert("RGB").save("/tmp/claude-0/s/840844851873/scratchpad/tsuku_faces.png")
print("wrote", len(FACES), "faces")

# ---- 「予備レジ」の札（付喪神の横の面にはる）
from PIL import ImageFont
import glob
fp = [p for p in glob.glob("/usr/share/fonts/**/*.tt*", recursive=True) + glob.glob(os.path.join(os.path.dirname(HERE), "**/*.ttf"), recursive=True) if "DelaGothic" in p or "MPLUSRounded" in p or "Rounded" in p]
lab = Image.new("RGBA", (512, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lab)
d.rounded_rectangle((6, 6, 506, 194), 24, fill=(250, 248, 236, 255), outline=(30, 120, 60, 255), width=12)
f = ImageFont.truetype(fp[0], 110) if fp else ImageFont.load_default()
d.text((256, 100), "予備レジ", font=f, fill=(30, 120, 60, 255), anchor="mm")
lab.save(os.path.join(OUT, "label_yobi.png")); print("label font:", fp[:1])
