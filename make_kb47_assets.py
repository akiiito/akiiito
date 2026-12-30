"""
make_kb47_assets.py ― 深夜コンビニ第47話「おやすみなさいませ」（枕返し）のテクスチャ
  枕返しの顔（face_maku_*）：小さな子ども・ねむそうな半目・赤いほお。
  base（半目）/talk/blink/scary（目が白く光る・大きな口）/scarytalk/yawn（大あくび）/sleep（目を閉じて、すやぁ）/sleeptalk（ねごと）/shock
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (34, 26, 30); MOUTH = (150, 45, 55); TONG = (230, 110, 120); LID = (240, 214, 196)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        ex = W // 2 + 165 * sx; ey = 390
        d.ellipse((W // 2 + 290 * sx - 70, 525, W // 2 + 290 * sx + 70, 585), fill=(255, 130, 130, 130))      # ほお
        d.line((ex - 60, ey - 140, ex + 60, ey - 128 if sx < 0 else ey - 152), fill=INK, width=12)           # まゆ（下がりぎみ）
        if expr in ("blink", "sleep", "sleeptalk"):
            d.arc((ex - 75, ey - 40, ex + 75, ey + 50), 20, 160, fill=INK, width=20)                        # とじた目（下向きの弧）
        elif expr.startswith("scary"):
            d.ellipse((ex - 85, ey - 85, ex + 85, ey + 85), fill=(245, 250, 255), outline=INK, width=16)
            d.ellipse((ex - 10, ey - 10, ex + 10, ey + 10), fill=INK)
        elif expr == "shock":
            d.ellipse((ex - 80, ey - 80, ex + 80, ey + 80), fill=(252, 252, 248), outline=INK, width=12)
            d.ellipse((ex - 20, ey - 20, ex + 20, ey + 20), fill=INK)
        elif expr == "yawn":
            d.line((ex - 70, ey, ex + 70, ey), fill=INK, width=20)                                           # ぎゅっ
        else:   # 半目（ねむそう）：黒目の上にまぶた
            d.ellipse((ex - 65, ey - 70, ex + 65, ey + 70), fill=INK)
            d.ellipse((ex - 30, ey + 5, ex - 5, ey + 30), fill=(255, 255, 255))
            d.rectangle((ex - 80, ey - 85, ex + 80, ey - 5), fill=LID)
            d.line((ex - 72, ey - 5, ex + 72, ey - 5), fill=INK, width=14)
    mx, my = W // 2, 620
    if expr.startswith("scary"):
        d.chord((mx - 170, my - 90, mx + 170, my + 130), 0, 180, fill=MOUTH, outline=INK, width=10)
    elif expr == "yawn":
        d.ellipse((mx - 110, my - 90, mx + 110, my + 120), fill=MOUTH, outline=INK, width=10)
        d.ellipse((mx - 55, my + 30, mx + 55, my + 105), fill=TONG)
    elif expr.endswith("talk") or expr == "shock":
        d.ellipse((mx - 50, my - 35, mx + 50, my + 50), fill=MOUTH, outline=INK, width=10)
    elif expr == "sleep":
        d.ellipse((mx - 28, my - 18, mx + 28, my + 30), fill=MOUTH, outline=INK, width=8)                    # すやぁ（小さく開いた口）
    else:
        d.arc((mx - 60, my - 40, mx + 60, my + 25), 20, 160, fill=INK, width=14)
    im.save(os.path.join(A, "face_maku_%s.png" % expr))
for e in ("base", "talk", "blink", "scary", "scarytalk", "yawn", "sleep", "sleeptalk", "shock"): face(e)
print("ok")
