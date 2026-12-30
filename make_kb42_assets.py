"""
make_kb42_assets.py ― 深夜コンビニ第42話「おふたり、ですね」（二口女）のテクスチャ
  前の顔（face_futa_*）：大人の女性。切れ長の目・長いまつげ・小さな口。base/talk/blink/shy（照れ・目をそらす）/shytalk/happy/happytalk/shock
  うしろ頭の口（backmouth_*）：黒髪の中の大きな口。closed（髪の分け目に見える線）/open（大口・歯・舌）/chew（もぐもぐ）/smile（満足）
"""
import os, math
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (30, 24, 30); LIP = (150, 40, 60); MOUTH = (90, 20, 35); TOOTH = (252, 250, 240); TONGUE = (220, 90, 110)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        ex = W // 2 + 170 * sx; ey = 380
        d.line([(ex - 75, ey - 105), (ex + 75, ey - 120 + (0 if sx < 0 else 0))], fill=(40, 30, 35), width=12)          # 細いまゆ
        d.ellipse((W // 2 + 290 * sx - 60, 500, W // 2 + 290 * sx + 60, 545), fill=(255, 140, 150, 110 if expr.startswith("shy") else 70))
        if expr == "blink" or expr.startswith("happy"):
            d.arc((ex - 75, ey - 45, ex + 75, ey + 45), 200 if expr == "blink" else 20, 340 if expr == "blink" else 160, fill=INK, width=16)
        elif expr == "shock":
            d.ellipse((ex - 55, ey - 55, ex + 55, ey + 55), fill=(252, 252, 250), outline=INK, width=10)
            d.ellipse((ex - 16, ey - 16, ex + 16, ey + 16), fill=INK)
        else:
            look = -22 if expr.startswith("shy") else 0                                   # 照れ：目をそらす
            d.chord((ex - 80, ey - 50, ex + 80, ey + 50), 180, 360, fill=(252, 252, 250), outline=INK, width=10)
            d.ellipse((ex - 28 + look, ey - 46, ex + 28 + look, ey + 10), fill=(60, 30, 50))
            d.ellipse((ex - 14 + look, ey - 38, ex + 0 + look, ey - 24), fill=(255, 255, 255))
            d.line([(ex - 82, ey + 2), (ex + 82, ey + 2)], fill=INK, width=12)
            for k in range(3): d.line([(ex + (60 + 10 * k) * sx, ey - 40 + 8 * k), (ex + (85 + 12 * k) * sx, ey - 62 + 6 * k)], fill=INK, width=8)   # まつげ
    mx, my = W // 2, 600
    if expr.endswith("talk") or expr == "shock":
        d.ellipse((mx - 55, my - 30, mx + 55, my + 50), fill=MOUTH, outline=INK, width=8)
    elif expr.startswith("happy"):
        d.chord((mx - 80, my - 40, mx + 80, my + 50), 0, 180, fill=MOUTH, outline=INK, width=8)
    elif expr.startswith("shy"):
        d.line([(mx - 40, my + 10), (mx - 10, my), (mx + 15, my + 10), (mx + 40, my)], fill=LIP, width=9)
    else:
        d.arc((mx - 60, my - 30, mx + 60, my + 20), 20, 160, fill=LIP, width=10)
    im.save(os.path.join(A, "face_futa_%s.png" % expr))
def back(expr):
    """うしろ頭の口：黒髪に貼る（まわりは透明）"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    mx, my = W // 2, H // 2 + 40
    if expr == "closed":   # 髪の分け目に見える、うすい線（よく見ると口）
        d.line([(mx - 300, my), (mx - 150, my + 18), (mx, my + 22), (mx + 150, my + 18), (mx + 300, my)], fill=(120, 30, 50), width=16)
    elif expr == "smile":
        d.chord((mx - 300, my - 120, mx + 300, my + 130), 0, 180, fill=MOUTH, outline=LIP, width=22)
        for k in range(-4, 5): d.rectangle((mx + 56 * k - 24, my + 2, mx + 56 * k + 24, my + 46), fill=TOOTH, outline=INK, width=5)
    else:
        op = 230 if expr == "open" else 120
        d.ellipse((mx - 320, my - op, mx + 320, my + op), fill=MOUTH, outline=LIP, width=24)
        d.ellipse((mx - 170, my + op * 0.25, mx + 170, my + op * 0.95), fill=TONGUE)
        for k in range(-5, 6):   # 上の歯・下の歯（とがった歯）
            x = mx + 52 * k; w = 24
            d.polygon([(x - w, my - op * 0.82), (x + w, my - op * 0.82), (x, my - op * 0.82 + 70)], fill=TOOTH, outline=INK)
            if abs(k) < 5: d.polygon([(x - w, my + op * 0.82), (x + w, my + op * 0.82), (x, my + op * 0.82 - 60)], fill=TOOTH, outline=INK)
    im.save(os.path.join(A, "backmouth_%s.png" % expr))
for e in ("base", "talk", "blink", "shy", "shytalk", "happy", "happytalk", "shock"): face(e)
for e in ("closed", "open", "chew", "smile"): back(e)
print("ok")
