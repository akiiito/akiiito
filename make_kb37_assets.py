"""
make_kb37_assets.py ― 深夜コンビニ第37話「ろうそくは、何本ですか」（フランケン）のテクスチャ
  フランケンの顔（face_frank_*）：ねむたそうな小さい目・太くまっすぐな眉・おでこと、ほおの、ぬい目。
  base/talk/blink/angry（火がこわい：目を見ひらく）/angrytalk/happy（目を細めて、少しわらう）/happytalk。
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (30, 34, 28)
def stitch(d, x0, y0, x1, y1, n):
    d.line([(x0, y0), (x1, y1)], fill=INK, width=8)
    for k in range(n + 1):
        u = k / n; x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
        d.line([(x - 4, y - 22), (x + 4, y + 22)], fill=INK, width=7)
def frank(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    stitch(d, 250, 150, 780, 165, 9)                                    # おでこの、ぬい目
    stitch(d, 700, 470, 800, 560, 3)                                    # ほおの、ぬい目
    scared = expr.startswith("angry"); happy = expr.startswith("happy")
    for sx in (-1, 1):
        cx, cy = W // 2 + 165 * sx, 370
        by = cy - (110 if scared else 70)
        d.line([(cx - 85, by - (14 * sx if scared else 0)), (cx + 85, by + (14 * sx if scared else 0))], fill=INK, width=26)   # 太い眉
        if expr == "blink": d.line([(cx - 55, cy + 5), (cx + 55, cy + 5)], fill=INK, width=12); continue
        if happy: d.arc((cx - 55, cy - 25, cx + 55, cy + 45), 200, 340, fill=INK, width=13); continue
        if scared:
            d.ellipse((cx - 50, cy - 55, cx + 50, cy + 55), fill=(250, 250, 245), outline=INK, width=8)
            d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=INK)
        else:
            d.chord((cx - 52, cy - 40, cx + 52, cy + 45), 0, 180, fill=(250, 250, 245), outline=INK, width=8)   # 半分とじた、ねむたい目
            d.line([(cx - 60, cy + 2), (cx + 60, cy + 2)], fill=INK, width=12)
            d.ellipse((cx - 20, cy + 2, cx + 20, cy + 38), fill=INK)
    mx, my = W // 2, 590
    if expr == "angrytalk": d.ellipse((mx - 55, my - 40, mx + 55, my + 50), fill=(70, 30, 30), outline=INK, width=8)
    elif expr == "angry":
        d.line([(mx - 70 + 28 * k, my + (14 if k % 2 else -14)) for k in range(6)], fill=INK, width=10)   # ふるえる口
    elif expr == "happytalk": d.chord((mx - 60, my - 30, mx + 60, my + 40), 0, 180, fill=(70, 30, 30), outline=INK, width=8)
    elif happy: d.arc((mx - 60, my - 40, mx + 60, my + 20), 20, 160, fill=INK, width=11)
    elif expr == "talk": d.rectangle((mx - 50, my - 18, mx + 50, my + 22), fill=(70, 30, 30), outline=INK, width=8)
    else: d.line([(mx - 65, my), (mx + 65, my)], fill=INK, width=12)
    im.save(os.path.join(A, "face_frank_%s.png" % expr))
for e in ("base", "talk", "blink", "angry", "angrytalk", "happy", "happytalk"): frank(e)
print("ok")
