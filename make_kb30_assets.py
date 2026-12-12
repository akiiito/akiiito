"""
make_kb30_assets.py ― 第30話「ご一緒に、いかがですか」（吸血鬼）
  吸血鬼の目（2つ並び・すきとおった 512×256）：ふつう／まばたき／おこり／おどろき／ぐるぐる
  口（512×256）：とじ（きばが2本）／あけ（きば）／くいしばり
"""
import os, math
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 512, 256
INK = (20, 14, 18, 255); RED = (220, 30, 40, 255); WH = (250, 246, 240, 255)

def eyes(kind):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for cx, sgn in ((150, 1), (362, -1)):
        cy = 140
        if kind in ("base", "angry"):
            d.polygon([(cx - 75, cy), (cx, cy - 38), (cx + 75, cy), (cx, cy + 32)], fill=WH, outline=INK)
            d.ellipse((cx - 26, cy - 28, cx + 26, cy + 28), fill=RED)
            d.ellipse((cx - 6, cy - 22, cx + 6, cy + 22), fill=INK)
            d.line([(cx - 78, cy), (cx, cy - 40), (cx + 78, cy)], fill=INK, width=10)
            if kind == "angry":
                d.line([(cx - 85 * sgn, cy - 75), (cx + 70 * sgn, cy - 40)], fill=INK, width=18)
            else:
                d.line([(cx - 80, cy - 62), (cx + 80, cy - 70)], fill=INK, width=14)
        elif kind == "blink":
            d.line([(cx - 75, cy), (cx + 75, cy)], fill=INK, width=12)
        elif kind == "shock":
            d.ellipse((cx - 60, cy - 55, cx + 60, cy + 55), fill=WH, outline=INK, width=10)
            d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=RED)
        elif kind == "dizzy":
            d.ellipse((cx - 60, cy - 55, cx + 60, cy + 55), fill=WH, outline=INK, width=10)
            pts = [(cx + 3.2 * a * math.cos(a), cy + 3.2 * a * math.sin(a)) for a in [i * 0.2 for i in range(0, 80)]]
            d.line(pts, fill=INK, width=8)
    im.save(os.path.join(A, "vamp_eye_%s.png" % kind))

def mouth(kind):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = W // 2, 100
    if kind == "close":
        d.arc((cx - 90, cy - 60, cx + 90, cy + 40), 20, 160, fill=INK, width=10)
        for sx in (-40, 40): d.polygon([(sx + cx - 13, cy + 32), (sx + cx + 13, cy + 32), (sx + cx, cy + 75)], fill=WH, outline=INK)
    elif kind == "open":
        d.chord((cx - 85, cy - 30, cx + 85, cy + 110), 0, 180, fill=(110, 20, 30, 255), outline=INK, width=10)
        d.line([(cx - 85, cy + 40), (cx + 85, cy + 40)], fill=INK, width=10)
        for sx in (-45, 45): d.polygon([(sx + cx - 15, cy + 44), (sx + cx + 15, cy + 44), (sx + cx, cy + 95)], fill=WH, outline=INK)
    elif kind == "grit":
        d.rectangle((cx - 80, cy + 10, cx + 80, cy + 60), fill=WH, outline=INK, width=8)
        for x in range(cx - 60, cx + 61, 30): d.line([(x, cy + 10), (x, cy + 60)], fill=INK, width=5)
    im.save(os.path.join(A, "vamp_mouth_%s.png" % kind))

for k in ("base", "blink", "angry", "shock", "dizzy"): eyes(k)
for k in ("close", "open", "grit"): mouth(k)
print("ok")
