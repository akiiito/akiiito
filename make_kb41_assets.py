"""
make_kb41_assets.py ― 深夜コンビニ第41話「マイざる、ですね」（小豆洗い）のテクスチャ
  小豆洗いの顔（face_azuki_*）：白いぼさぼさ眉・小さな目・しわ・大きな口に出っ歯2本。
  base/talk/blink/scary（目が光り、口が耳まで）/scarytalk/happy（目を細める）/happytalk/shock
"""
import os, math
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (34, 26, 30); BROW = (130, 128, 124); TOOTH = (252, 250, 236); MOUTH = (110, 35, 45)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        ex = W // 2 + 175 * sx; ey = 360
        for k in range(5):   # 白いぼさぼさ眉（八の字）
            d.line([(ex - 110 + 45 * k, ey - 110 + (14 * k if sx < 0 else 56 - 14 * k)), (ex - 90 + 45 * k, ey - 190 + (14 * k if sx < 0 else 56 - 14 * k))], fill=BROW, width=30)
        d.arc((ex - 110, ey - 150, ex + 110, ey - 60), 200, 340, fill=(200, 200, 195), width=10)
        d.ellipse((W // 2 + 300 * sx - 60, 500, W // 2 + 300 * sx + 60, 550), fill=(255, 150, 150, 90))   # ほお
        d.arc((ex - 70, ey + 40, ex + 70, ey + 90), 20, 160, fill=(150, 110, 100), width=6)                # 目の下のしわ
        if expr in ("blink",) or expr.startswith("happy"):
            d.arc((ex - 70, ey - 50, ex + 70, ey + 50), 200, 340, fill=INK, width=20)
        elif expr.startswith("scary"):
            d.ellipse((ex - 65, ey - 42, ex + 65, ey + 42), fill=(255, 235, 120), outline=INK, width=14)
            d.ellipse((ex - 12, ey - 38, ex + 12, ey + 38), fill=INK)
        elif expr == "shock":
            d.ellipse((ex - 50, ey - 50, ex + 50, ey + 50), fill=(252, 252, 248), outline=INK, width=10)
            d.ellipse((ex - 14, ey - 14, ex + 14, ey + 14), fill=INK)
        else:
            d.ellipse((ex - 40, ey - 48, ex + 40, ey + 48), fill=INK)
            d.ellipse((ex - 24, ey - 34, ex - 4, ey - 14), fill=(255, 255, 255))
    for k in range(3): d.arc((W // 2 - 120, 180 + 26 * k, W // 2 + 120, 240 + 26 * k), 200, 340, fill=(160, 120, 105), width=6)   # おでこのしわ
    mx, my = W // 2, 610
    if expr.startswith("scary"):   # 口が耳まで
        d.chord((mx - 300, my - 120, mx + 300, my + 110), 0, 180, fill=MOUTH, outline=INK, width=10)
        for sx in (-1, 1): d.rectangle((mx + 4 * sx if sx > 0 else mx - 60, my - 8, mx + 60 if sx > 0 else mx - 4, my + 60), fill=TOOTH, outline=INK, width=6)
    elif expr.endswith("talk") or expr == "shock":
        d.ellipse((mx - 110, my - 50, mx + 110, my + 90), fill=MOUTH, outline=INK, width=10)
        for sx in (-1, 1): d.rectangle((mx + 4 if sx > 0 else mx - 50, my - 46, mx + 50 if sx > 0 else mx - 4, my + 10), fill=TOOTH, outline=INK, width=6)
    else:   # にんまり＋出っ歯
        d.arc((mx - 200, my - 120, mx + 200, my + 60), 20, 160, fill=INK, width=18)
        for sx in (-1, 1): d.rectangle((mx + 4 if sx > 0 else mx - 46, my + 50, mx + 46 if sx > 0 else mx - 4, my + 100), fill=TOOTH, outline=INK, width=6)
    im.save(os.path.join(A, "face_azuki_%s.png" % expr))
for e in ("base", "talk", "blink", "scary", "scarytalk", "happy", "happytalk", "shock"): face(e)
print("ok")
