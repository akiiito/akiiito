"""
make_kb23_assets.py ― 第23話「この店、こわすぎる」（幽霊）
  幽霊の顔（たれ目・うすむらさきの瞳・目の下の青いくま／おどろき／ほっこり）
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (40, 30, 50, 255); MOUTH = (90, 40, 60, 255)

def eye(d, cx, cy, s, kind):
    if kind in ("sad", "shock"):
        if kind == "sad":
            top = (180, 170, 215, 255); bot = (110, 100, 160, 255)
            for k in range(60):                                            # たれ目の瞳（グラデーション）
                c = tuple(int(top[i] + (bot[i] - top[i]) * k / 59) for i in range(3)) + (255,)
                d.ellipse((cx - 62, cy - 50 + k, cx + 62, cy + 80 - (59 - k) * 0), fill=None)
            d.ellipse((cx - 62, cy - 45, cx + 62, cy + 95), fill=(150, 140, 200, 255))
            d.ellipse((cx - 30, cy - 5, cx + 30, cy + 60), fill=(50, 40, 80, 255))
            d.ellipse((cx - 42 + 16 * s, cy - 30, cx - 14 + 16 * s, cy - 2), fill=(255, 255, 255, 255))
            d.polygon([(cx - 85, cy - 40 - 14 * s), (cx + 85, cy - 40 + 14 * s), (cx + 85, cy - 10 + 14 * s), (cx - 85, cy - 10 - 14 * s)], fill=INK)   # 重いまぶた（たれ目）
            d.rectangle((cx - 90, cy - 120, cx + 90, cy - 41 + 14 * abs(s)), fill=(0, 0, 0, 0))
        else:
            d.ellipse((cx - 66, cy - 60, cx + 66, cy + 100), fill=(255, 255, 255, 255), outline=INK, width=10)
            d.ellipse((cx - 14, cy + 6, cx + 14, cy + 34), fill=(60, 50, 90, 255))
        d.line((cx - 100 * s, cy - 130, cx + 60 * s, cy - 100), fill=INK, width=12)                       # 八の字の眉（困り顔）
    elif kind == "shut":
        d.line((cx - 70, cy + 22, cx + 70, cy + 22), fill=INK, width=12)
        d.line((cx - 100 * s, cy - 130, cx + 60 * s, cy - 100), fill=INK, width=12)
    elif kind == "happy":
        d.arc((cx - 70, cy - 10, cx + 70, cy + 80), 200, 340, fill=INK, width=13)
        d.line((cx - 90 * s, cy - 95, cx + 70 * s, cy - 110), fill=INK, width=12)

def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("sad", "small"), "talk": ("sad", "o"), "blink": ("shut", "small"),
                   "shock": ("shock", "wavy"), "shocktalk": ("shock", "scream"),
                   "happy": ("happy", "smile"), "happytalk": ("happy", "o")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 165; cy = 380
        if eyes != "happy": dg.ellipse((cx - 80, cy + 70, cx + 80, cy + 125), fill=(120, 140, 220, 120))   # 目の下の青いくま
        else: dg.ellipse((cx - 85, cy + 85, cx + 85, cy + 150), fill=(255, 160, 170, 150))            # ほっこり（ほお）
        eye(d, cx, cy, s, eyes)
    my = 600
    if mouth == "small": d.line((490, my, 534, my + 4), fill=INK, width=8)
    elif mouth == "o": d.ellipse((488, my - 22, 536, my + 30), fill=MOUTH, outline=INK, width=6)
    elif mouth == "wavy": d.line([(470, my), (490, my - 10), (512, my), (534, my - 10), (556, my)], fill=INK, width=8)
    elif mouth == "scream": d.ellipse((462, my - 40, 562, my + 60), fill=MOUTH, outline=INK, width=7)
    elif mouth == "smile": d.arc((470, my - 40, 554, my + 20), 25, 155, fill=INK, width=9)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_yurei_%s.png" % expr))

for e in ("base", "talk", "blink", "shock", "shocktalk", "happy", "happytalk"): face(e)
print("ok")
