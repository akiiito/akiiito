"""
make_kb35_assets.py ― 深夜コンビニ第35話「肉まんも、いかがですか」（狼男）のテクスチャ
  人のすがたの顔（face_ookami_*）：ねむそうな青年（たれ目・目の下にくま）。base/talk/blink/shock/shockc/shy/shytalk
  オオカミのすがたの顔（face_wolf_*）：黄色い目・つりあがった眉（鼻づらとくちは立体なので、目と眉だけ）。base/talk/blink/angry/angrytalk/dizzy
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
LINE = (40, 35, 35)
def human(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    eyes = {"base": "sleepy", "talk": "sleepy", "blink": "closed", "shock": "wide", "shockc": "wide", "shy": "down", "shytalk": "down"}[expr]
    mouth = {"base": "line", "talk": "open", "blink": "line", "shock": "o", "shockc": "line", "shy": "wavy", "shytalk": "small"}[expr]
    for sx in (-1, 1):
        cx, cy = W // 2 + 160 * sx, 370
        if eyes == "sleepy":
            d.chord((cx - 60, cy - 50, cx + 60, cy + 50), 0, 180, fill=(70, 60, 60), outline=LINE, width=8)    # 半分とじた目
            d.line([(cx - 70, cy), (cx + 70, cy)], fill=LINE, width=12)
            d.arc((cx - 55, cy + 40, cx + 55, cy + 80), 200, 340, fill=(150, 130, 160), width=6)               # くま
        elif eyes == "closed": d.arc((cx - 60, cy - 30, cx + 60, cy + 30), 20, 160, fill=LINE, width=12)
        elif eyes == "wide":
            d.ellipse((cx - 55, cy - 55, cx + 55, cy + 55), fill=(255, 255, 255), outline=LINE, width=8); d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(30, 25, 25))
        else:
            d.arc((cx - 55, cy - 10, cx + 55, cy + 50), 200, 340, fill=LINE, width=12)                         # ふせた目
            d.ellipse((W // 2 + 230 * sx - 60, 470, W // 2 + 230 * sx + 60, 515), fill=(240, 140, 150, 170))  # 赤くなる
        d.line([(cx - 60, cy - 85 + (10 if eyes == "down" else 0)), (cx + 60, cy - 85 - (15 if eyes == "down" else 0) * sx * 0)], fill=LINE, width=10)
    mx = W // 2
    if mouth == "line": d.line([(mx - 40, 560), (mx + 40, 560)], fill=LINE, width=9)
    elif mouth == "open": d.ellipse((mx - 35, 535, mx + 35, 600), fill=(130, 40, 50), outline=LINE, width=7)
    elif mouth == "o": d.ellipse((mx - 25, 535, mx + 25, 595), fill=(130, 40, 50), outline=LINE, width=7)
    elif mouth == "wavy": d.line([(mx - 50 + 14 * k, 560 + (8 if k % 2 else -8)) for k in range(8)], fill=LINE, width=8)
    else: d.ellipse((mx - 18, 545, mx + 18, 580), fill=(130, 40, 50), outline=LINE, width=6)
    im.save(os.path.join(A, "face_ookami_%s.png" % expr))
def wolf(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        cx, cy = W // 2 + 175 * sx, 330
        if expr == "blink": d.line([(cx - 60, cy), (cx + 60, cy)], fill=LINE, width=14); continue
        if expr == "dizzy":
            for r in (50, 32, 14): d.arc((cx - r, cy - r, cx + r, cy + r), 0, 300, fill=LINE, width=8)
            continue
        d.polygon([(cx - 70, cy - 20 * sx * 0 - 10), (cx + 70, cy - 10), (cx + 50 * sx * 0, cy + 40)], fill=(255, 210, 40), outline=LINE)
        d.ellipse((cx - 70, cy - 40, cx + 70, cy + 40), fill=(255, 205, 40), outline=LINE, width=9)
        d.ellipse((cx - 10, cy - 34, cx + 10, cy + 34), fill=(20, 15, 10))
        up = 40 if expr in ("angry", "angrytalk") else 20
        d.line([(cx - 70 * sx, cy - 55), (cx + 80 * sx, cy - 55 - up)], fill=LINE, width=16)
    im.save(os.path.join(A, "face_wolf_%s.png" % expr))
for e in ("base", "talk", "blink", "shock", "shockc", "shy", "shytalk"): human(e)
for e in ("base", "talk", "blink", "angry", "angrytalk", "dizzy"): wolf(e)
print("ok")
