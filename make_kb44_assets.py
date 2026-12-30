"""
make_kb44_assets.py ― 深夜コンビニ第44話「電池式、ですね」（提灯お化け）のテクスチャ
  提灯お化けの顔（face_chochin_*）：ちょうちんの紙に、大きなひとつ目と、舌を出した口。
  base/talk/blink/weak（火が弱い・目が半分）/weaktalk/scary（目が赤く光る・大きな口）/scarytalk/happy/happytalk/shock
  背景は透明（ちょうちんの紙の色の上に貼る）
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 1024
INK = (40, 22, 20); MOUTH = (120, 30, 35); TONG = (230, 70, 90)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ex, ey = W // 2, 400
    if expr == "blink" or expr.startswith("happy"):
        d.arc((ex - 170, ey - 120, ex + 170, ey + 140), 200, 340, fill=INK, width=34)
    elif expr.startswith("weak"):
        d.chord((ex - 170, ey - 150, ex + 170, ey + 150), 0, 180, fill=(250, 246, 230), outline=INK, width=20)
        d.line((ex - 175, ey, ex + 175, ey), fill=INK, width=24)
        d.ellipse((ex - 45, ey + 10, ex + 45, ey + 100), fill=INK)
    elif expr.startswith("scary"):
        d.ellipse((ex - 180, ey - 160, ex + 180, ey + 160), fill=(255, 230, 120), outline=INK, width=22)
        d.ellipse((ex - 40, ey - 120, ex + 40, ey + 120), fill=(200, 20, 20))
    elif expr == "shock":
        d.ellipse((ex - 180, ey - 170, ex + 180, ey + 170), fill=(250, 248, 236), outline=INK, width=20)
        d.ellipse((ex - 34, ey - 34, ex + 34, ey + 34), fill=INK)
    else:
        d.ellipse((ex - 170, ey - 150, ex + 170, ey + 150), fill=(250, 246, 230), outline=INK, width=20)
        d.ellipse((ex - 75, ey - 80, ex + 75, ey + 80), fill=INK)
        d.ellipse((ex - 50, ey - 60, ex - 10, ey - 20), fill=(255, 255, 255))
    mx, my = W // 2, 720
    if expr.startswith("scary"):
        d.chord((mx - 260, my - 110, mx + 260, my + 150), 0, 180, fill=MOUTH, outline=INK, width=16)
        d.rounded_rectangle((mx - 70, my + 10, mx + 70, my + 300), 60, fill=TONG, outline=INK, width=12)
    elif expr.endswith("talk") or expr == "shock":
        d.ellipse((mx - 120, my - 60, mx + 120, my + 110), fill=MOUTH, outline=INK, width=14)
        d.rounded_rectangle((mx - 55, my + 30, mx + 55, my + 190), 50, fill=TONG, outline=INK, width=10)
    else:   # 舌をぺろっ
        d.arc((mx - 160, my - 80, mx + 160, my + 60), 20, 160, fill=INK, width=20)
        d.rounded_rectangle((mx - 50, my + 40, mx + 50, my + 170), 45, fill=TONG, outline=INK, width=10)
    im.save(os.path.join(A, "face_chochin_%s.png" % expr))
for e in ("base", "talk", "blink", "weak", "weaktalk", "scary", "scarytalk", "happy", "happytalk", "shock"): face(e)
print("ok")
