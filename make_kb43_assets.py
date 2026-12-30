"""
make_kb43_assets.py ― 深夜コンビニ第43話「お取り替え、ですね」（豆腐小僧）のテクスチャ
  豆腐小僧の顔（face_tofu_*）：まるい大きな目・小さな口・赤いほお（子ども）。
  base/talk/blink/scary（目が白く光る・大きな口）/scarytalk/happy（目を細める）/happytalk/shock
  シンの顔のカビ版（face_yota_mold_*）：元の顔に緑のカビの点（ふわふわ）を足す。base/talk/blink/shock/shockc
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (34, 26, 30); MOUTH = (150, 45, 55); TONG = (230, 110, 120)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        ex = W // 2 + 165 * sx; ey = 380
        d.ellipse((W // 2 + 290 * sx - 70, 520, W // 2 + 290 * sx + 70, 580), fill=(255, 130, 130, 120))   # ほお
        d.arc((ex - 70, ey - 170, ex + 70, ey - 110), 200, 340, fill=INK, width=14)                          # まゆ（細い）
        if expr == "blink" or expr.startswith("happy"):
            d.arc((ex - 80, ey - 50, ex + 80, ey + 60), 200, 340, fill=INK, width=22)
        elif expr.startswith("scary"):
            d.ellipse((ex - 85, ey - 85, ex + 85, ey + 85), fill=(245, 250, 255), outline=INK, width=16)
            d.ellipse((ex - 10, ey - 10, ex + 10, ey + 10), fill=INK)
        elif expr == "shock":
            d.ellipse((ex - 80, ey - 80, ex + 80, ey + 80), fill=(252, 252, 248), outline=INK, width=12)
            d.ellipse((ex - 20, ey - 20, ex + 20, ey + 20), fill=INK)
        else:   # まるい大きな目
            d.ellipse((ex - 70, ey - 80, ex + 70, ey + 80), fill=INK)
            d.ellipse((ex - 40, ey - 55, ex - 5, ey - 20), fill=(255, 255, 255))
            d.ellipse((ex + 15, ey + 20, ex + 32, ey + 37), fill=(255, 255, 255))
    mx, my = W // 2, 610
    if expr.startswith("scary"):
        d.chord((mx - 170, my - 90, mx + 170, my + 130), 0, 180, fill=MOUTH, outline=INK, width=10)
        d.ellipse((mx - 60, my + 20, mx + 60, my + 150), fill=TONG, outline=INK, width=8)
    elif expr.endswith("talk") or expr == "shock":
        d.ellipse((mx - 60, my - 40, mx + 60, my + 60), fill=MOUTH, outline=INK, width=10)
    else:
        d.arc((mx - 70, my - 50, mx + 70, my + 30), 20, 160, fill=INK, width=14)
    im.save(os.path.join(A, "face_tofu_%s.png" % expr))
for e in ("base", "talk", "blink", "scary", "scarytalk", "happy", "happytalk", "shock"): face(e)

SPOTS = [(250, 150, 40), (330, 120, 30), (700, 140, 34), (200, 540, 46), (260, 610, 32), (800, 520, 40), (760, 620, 30), (840, 430, 26), (180, 420, 26)]   # おでこ・ほお（目と口はあける）
def mold(src):
    im = Image.open(os.path.join(A, "face_yota_%s.png" % src)).convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sx, sy = im.size[0] / W, im.size[1] / H
    for x, y, r in SPOTS:
        x, y, r = x * sx, y * sy, r * sx
        d.ellipse((x - r, y - r, x + r, y + r), fill=(120, 175, 80, 220))
        for k in range(7):
            a = k * 0.9; d.ellipse((x + r * 0.8 * math.cos(a) - r * 0.45, y + r * 0.8 * math.sin(a) - r * 0.45, x + r * 0.8 * math.cos(a) + r * 0.45, y + r * 0.8 * math.sin(a) + r * 0.45), fill=(150, 200, 100, 200))
    lay = lay.filter(ImageFilter.GaussianBlur(2))
    alpha = im.split()[3]
    out = Image.alpha_composite(im, lay)
    out.save(os.path.join(A, "face_yota_mold_%s.png" % src))
for e in ("base", "talk", "blink", "shock", "shockc"): mold(e)
print("ok")
