"""
make_kb49_assets.py ― 深夜コンビニ第49話「砂は、お持ち帰りですか」（砂かけ婆）のテクスチャ
  砂かけ婆の顔（face_suna_*）：細い目・にやり・しわ・白いまゆ。scary は目がぎょろり＋歯の見える笑い。
  base/talk/blink/scary/scarytalk/shock/happy/happytalk
"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (34, 26, 30); MOUTH = (120, 35, 45); TOOTH = (250, 246, 220)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        ex = W // 2 + 165 * sx; ey = 380
        d.line([(ex - 70, ey - 120 + (20 if sx > 0 else 0)), (ex + 70, ey - 120 + (0 if sx > 0 else 20))], fill=(235, 235, 230), width=22)   # 白いまゆ（つりぎみ）
        d.arc((ex - 75, ey + 40, ex + 75, ey + 95), 20, 160, fill=(150, 110, 100), width=6)
        d.arc((ex - 60, ey - 75, ex + 60, ey - 40), 200, 340, fill=(160, 120, 105), width=5)
        if expr.startswith("scary"):
            d.ellipse((ex - 70, ey - 60, ex + 70, ey + 60), fill=(255, 250, 225), outline=INK, width=14)
            d.ellipse((ex - 16, ey - 16, ex + 16, ey + 16), fill=INK)
        elif expr == "shock":
            d.ellipse((ex - 50, ey - 50, ex + 50, ey + 50), fill=(252, 252, 248), outline=INK, width=10); d.ellipse((ex - 12, ey - 12, ex + 12, ey + 12), fill=INK)
        elif expr == "blink" or expr.startswith("happy"):
            d.arc((ex - 65, ey - 40, ex + 65, ey + 40), 200, 340, fill=INK, width=18)
        else:   # 細い目（にやり）
            d.chord((ex - 65, ey - 30, ex + 65, ey + 30), 0, 180, fill=INK)
    for k in range(3): d.arc((W // 2 - 130, 170 + 26 * k, W // 2 + 130, 230 + 26 * k), 200, 340, fill=(160, 120, 105), width=6)
    for sx in (-1, 1): d.arc((W // 2 + 170 * sx - 60, 520, W // 2 + 170 * sx + 60, 640), 90 if sx < 0 else 0, 180 if sx < 0 else 90, fill=(150, 110, 100), width=6)   # ほうれい線
    mx, my = W // 2, 600
    if expr.startswith("scary"):
        d.chord((mx - 200, my - 100, mx + 200, my + 110), 0, 180, fill=MOUTH, outline=INK, width=10)
        for k in range(-3, 4, 2): d.rectangle((mx + 40 * k - 16, my + 2, mx + 40 * k + 16, my + 40), fill=TOOTH, outline=INK, width=4)
        if expr == "scarytalk": d.chord((mx - 120, my + 20, mx + 120, my + 90), 0, 180, fill=(70, 20, 30))
    elif expr.endswith("talk") or expr == "shock":
        d.ellipse((mx - 60, my - 30, mx + 60, my + 55), fill=MOUTH, outline=INK, width=10)
        d.rectangle((mx - 15, my - 28, mx + 15, my), fill=TOOTH)                                   # 歯1本
    elif expr.startswith("happy"):
        d.chord((mx - 110, my - 60, mx + 110, my + 70), 0, 180, fill=MOUTH, outline=INK, width=10)
    else:   # にやり（かた方だけ上がる）
        d.line([(mx - 110, my + 10), (mx, my + 30), (mx + 110, my - 20)], fill=INK, width=14, joint="curve")
    im.save(os.path.join(A, "face_suna_%s.png" % expr))
for e in ("base", "talk", "blink", "scary", "scarytalk", "shock", "happy", "happytalk"): face(e)
print("ok")
