"""
make_kb39_assets.py ― 深夜コンビニ第39話「2つ目、半額です」（一つ目小僧）のテクスチャ
  一つ目小僧の顔（face_hitotsu_*）：顔のまん中に、大きな目がひとつ（まばたきしない）・小さな口・ほおの赤み。
  base/talk/blink/cry（目に涙がたまる）/crytalk/stare（じーっ：瞳が小さく、ふちが赤い）/happy（目を細める）/happytalk/sparkle（目がきらきら）
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (34, 26, 30); WHITE = (252, 252, 248); IRIS = (60, 40, 30); TEAR = (150, 205, 255, 235)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy, rx, ry = W // 2, 330, 290, 225
    for sx in (-1, 1): d.ellipse((W // 2 + 300 * sx - 70, 500, W // 2 + 300 * sx + 70, 560), fill=(255, 150, 150, 120))   # ほお
    d.arc((cx - rx - 20, cy - ry - 95, cx + rx + 20, cy - ry + 5), 200, 340, fill=INK, width=16)                       # 大きな眉（ひとつ）
    if expr == "blink":
        d.arc((cx - rx, cy - 60, cx + rx, cy + 60), 10, 170, fill=INK, width=18)
    elif expr.startswith("happy"):
        d.arc((cx - rx, cy - 40, cx + rx, cy + 140), 200, 340, fill=INK, width=20)
    else:
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=WHITE, outline=INK, width=14)
        r = 70 if expr == "stare" else 140
        if expr == "stare":
            for k in range(6):   # 赤い血すじ
                import math
                a = math.radians(20 + k * 60); d.line([(cx + int((rx - 10) * math.cos(a)), cy + int((ry - 10) * math.sin(a))),
                                                       (cx + int((rx - 60) * math.cos(a + 0.2)), cy + int((ry - 60) * math.sin(a + 0.2)))], fill=(220, 60, 60), width=6)
        d.ellipse((cx - r, cy - r + 10, cx + r, cy + r + 10), fill=IRIS)
        d.ellipse((cx - r // 2, cy - r // 2 + 10, cx + r // 2, cy + r // 2 + 10), fill=(10, 8, 8))
        d.ellipse((cx - r // 2 - 10, cy - r // 2 - 25, cx - r // 2 + 35, cy - r // 2 + 20), fill=(255, 255, 255))   # 光
        if expr == "sparkle":
            for (px, py, s) in ((cx + 40, cy + 40, 30), (cx - 60, cy + 60, 18)):
                d.polygon([(px, py - s), (px + s // 3, py - s // 3), (px + s, py), (px + s // 3, py + s // 3), (px, py + s), (px - s // 3, py + s // 3), (px - s, py), (px - s // 3, py - s // 3)], fill=(255, 255, 255))
        if expr.startswith("cry"):
            d.chord((cx - rx + 10, cy - 20, cx + rx - 10, cy + ry - 5), 0, 180, fill=TEAR)                             # 目にたまった涙
            for sx in (-1, 1): d.polygon([(cx + 150 * sx, cy + 150), (cx + 175 * sx, cy + 330), (cx + 125 * sx, cy + 330)], fill=TEAR)
    mx, my = W // 2, 620
    if expr.endswith("talk"): d.ellipse((mx - 38, my - 25, mx + 38, my + 35), fill=(120, 40, 50), outline=INK, width=8)
    elif expr.startswith("cry"): d.arc((mx - 45, my - 5, mx + 45, my + 50), 200, 340, fill=INK, width=10)
    elif expr.startswith("happy") or expr == "sparkle": d.arc((mx - 45, my - 40, mx + 45, my + 20), 20, 160, fill=INK, width=10)
    else: d.line([(mx - 30, my), (mx + 30, my)], fill=INK, width=10)
    im.save(os.path.join(A, "face_hitotsu_%s.png" % expr))
for e in ("base", "talk", "blink", "cry", "crytalk", "stare", "staretalk", "happy", "happytalk", "sparkle"): face(e)
print("ok")
