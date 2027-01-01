"""
make_kb51_assets.py ― 深夜コンビニ第51話「駐輪場は、あちらです」（輪入道）のテクスチャ
  輪入道の顔（face_wan_*）：車輪のまん中の、こわいおじいさんの顔。四角い板に貼るので、まわりは車輪の木の色でうめる（透明なし）。
  base/talk/blink/scary/scarytalk/shock/happy/happytalk
"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W = 512
INK = (30, 18, 14); WOOD = (64, 38, 20); SKIN = (214, 160, 120); MOUTH = (110, 30, 30)
def face(expr):
    im = Image.new("RGB", (W, W), WOOD); d = ImageDraw.Draw(im)
    d.ellipse((46, 46, W - 46, W - 46), fill=SKIN, outline=INK, width=10)
    cx, cy = W // 2, W // 2
    for sx in (-1, 1):
        ex, ey = cx + 95 * sx, cy - 30
        d.polygon([(ex - 70, ey - 70 + (25 if sx < 0 else 0)), (ex + 70, ey - 70 + (0 if sx < 0 else 25)), (ex + 70, ey - 52 + (0 if sx < 0 else 25)), (ex - 70, ey - 52 + (25 if sx < 0 else 0))], fill=INK)   # 太いまゆ（怒り）
        if expr.startswith("scary"):
            d.ellipse((ex - 46, ey - 38, ex + 46, ey + 38), fill=(255, 240, 200), outline=INK, width=8); d.ellipse((ex - 18, ey - 18, ex + 18, ey + 18), fill=(220, 30, 20))
        elif expr == "shock":
            d.ellipse((ex - 40, ey - 40, ex + 40, ey + 40), fill=(252, 252, 248), outline=INK, width=8); d.ellipse((ex - 10, ey - 10, ex + 10, ey + 10), fill=INK)
        elif expr == "blink" or expr.startswith("happy"):
            d.arc((ex - 45, ey - 25, ex + 45, ey + 25), 200 if expr == "blink" else 20, 340 if expr == "blink" else 160, fill=INK, width=12)
        else:
            d.ellipse((ex - 40, ey - 26, ex + 40, ey + 26), fill=(250, 246, 235), outline=INK, width=8); d.ellipse((ex - 14, ey - 14, ex + 14, ey + 14), fill=INK)
    d.polygon([(cx, cy - 10), (cx - 26, cy + 45), (cx + 26, cy + 45)], fill=(190, 130, 95), outline=INK)   # 鼻
    my = cy + 100
    if expr.startswith("scary"):
        d.chord((cx - 110, my - 50, cx + 110, my + 60), 0, 180, fill=MOUTH, outline=INK, width=8)
        for k in range(-2, 3): d.polygon([(cx + 40 * k - 14, my + 5), (cx + 40 * k + 14, my + 5), (cx + 40 * k, my + 30)], fill=(250, 246, 220))
        if expr == "scarytalk": d.chord((cx - 70, my + 10, cx + 70, my + 55), 0, 180, fill=(60, 15, 15))
    elif expr.endswith("talk") or expr == "shock":
        d.ellipse((cx - 45, my - 25, cx + 45, my + 40), fill=MOUTH, outline=INK, width=8)
    elif expr.startswith("happy"):
        d.chord((cx - 80, my - 45, cx + 80, my + 45), 0, 180, fill=MOUTH, outline=INK, width=8)
    else:
        d.line([(cx - 80, my + 15), (cx, my), (cx + 80, my + 15)], fill=INK, width=12)   # への字
    im.save(os.path.join(A, "face_wan_%s.png" % expr))
for e in ("base", "talk", "blink", "scary", "scarytalk", "shock", "happy", "happytalk"): face(e)
print("ok")
