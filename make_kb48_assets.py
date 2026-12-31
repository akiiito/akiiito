"""
make_kb48_assets.py ― 深夜コンビニ第48話「半分、お持ちします」（子泣き爺）のテクスチャ
  子泣き爺の顔（face_konaki_*）：白いまゆ・白いあごひげ・しわ。赤ちゃんのように泣く顔と、しわくちゃの笑顔。
  base/talk/blink/cry（ぎゅっと目をつぶって大泣き・なみだ）/crytalk/sad（さみしい）/sadtalk/happy（目を細める）/happytalk
  床のひび（kb48_crack.png）：だっこしたシンの足もと
"""
import os, math, random
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (34, 26, 30); BROW = (238, 238, 232); BEARD = (246, 246, 240); MOUTH = (140, 45, 55); TEAR = (120, 190, 255)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # あごひげ（白・もこもこ）：口のまわりから下へ
    for k in range(9):
        x = W // 2 - 220 + 55 * k; d.ellipse((x - 70, 600, x + 70, 760), fill=BEARD, outline=(190, 190, 185), width=4)
    for sx in (-1, 1):
        ex = W // 2 + 170 * sx; ey = 380
        for k in range(4):   # 白いふさふさ眉（下がりぎみ）
            d.line([(ex - 100 + 50 * k, ey - 130 + (12 * k if sx > 0 else 36 - 12 * k)), (ex - 80 + 50 * k, ey - 200 + (12 * k if sx > 0 else 36 - 12 * k))], fill=BROW, width=34)
        d.ellipse((W // 2 + 290 * sx - 60, 510, W // 2 + 290 * sx + 60, 560), fill=(255, 140, 140, 110))   # ほお
        d.arc((ex - 70, ey + 40, ex + 70, ey + 90), 20, 160, fill=(150, 110, 100), width=6)                  # 目の下のしわ
        if expr.startswith("cry"):   # ぎゅっ（＞＜）＋なみだ
            d.line([(ex - 60, ey - 40), (ex + 40 * sx * -1 if False else ex, ey), (ex - 60, ey + 40)] if sx < 0 else [(ex + 60, ey - 40), (ex, ey), (ex + 60, ey + 40)], fill=INK, width=20)
            d.line([(ex - 60, ey - 40), (ex, ey), (ex - 60, ey + 40)] if sx < 0 else [(ex + 60, ey - 40), (ex, ey), (ex + 60, ey + 40)], fill=INK, width=20)
            d.polygon([(ex - 25, ey + 40), (ex + 25, ey + 40), (ex + 40, ey + 230), (ex - 40, ey + 230)], fill=TEAR)
        elif expr == "blink" or expr.startswith("happy"):
            d.arc((ex - 70, ey - 50, ex + 70, ey + 50), 200, 340, fill=INK, width=20)
        elif expr.startswith("sad"):
            d.ellipse((ex - 38, ey - 44, ex + 38, ey + 44), fill=INK)
            d.ellipse((ex - 22, ey - 30, ex - 4, ey - 12), fill=(255, 255, 255))
            d.ellipse((ex - 40, ey + 40, ex - 10, ey + 80), fill=TEAR)                                       # なみだ1つぶ
        else:
            d.ellipse((ex - 36, ey - 42, ex + 36, ey + 42), fill=INK)
            d.ellipse((ex - 22, ey - 30, ex - 4, ey - 12), fill=(255, 255, 255))
    for k in range(3): d.arc((W // 2 - 120, 180 + 26 * k, W // 2 + 120, 240 + 26 * k), 200, 340, fill=(160, 120, 105), width=6)   # おでこのしわ
    mx, my = W // 2, 600
    if expr == "cry":
        d.chord((mx - 150, my - 110, mx + 150, my + 120), 180, 360, fill=MOUTH, outline=INK, width=10)      # 大きく開いた口（おぎゃあ）
        d.rectangle((mx - 150, my, mx + 150, my + 8), fill=MOUTH)
        d.ellipse((mx - 150, my - 110, mx + 150, my + 120), outline=INK, width=10)
        d.ellipse((mx - 140, my - 100, mx + 140, my + 110), fill=MOUTH)
    elif expr == "crytalk":
        d.ellipse((mx - 110, my - 80, mx + 110, my + 90), fill=MOUTH, outline=INK, width=10)
    elif expr.endswith("talk"):
        d.ellipse((mx - 60, my - 35, mx + 60, my + 50), fill=MOUTH, outline=INK, width=10)
    elif expr.startswith("sad"):
        d.arc((mx - 70, my - 10, mx + 70, my + 60), 200, 340, fill=INK, width=14)                            # への字
    elif expr.startswith("happy"):
        d.chord((mx - 110, my - 60, mx + 110, my + 80), 0, 180, fill=MOUTH, outline=INK, width=10)
    else:
        d.arc((mx - 70, my - 40, mx + 70, my + 25), 20, 160, fill=INK, width=14)
    im.save(os.path.join(A, "face_konaki_%s.png" % expr))
for e in ("base", "talk", "blink", "cry", "crytalk", "sad", "sadtalk", "happy", "happytalk"): face(e)

# 床のひび：まん中から放射状に、ぎざぎざの線
S_ = 1024; im = Image.new("RGBA", (S_, S_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(48)
for k in range(11):
    a = k * math.tau / 11 + r.uniform(-0.2, 0.2); x, y = S_ / 2, S_ / 2; pts = [(x, y)]
    for s in range(7):
        a += r.uniform(-0.45, 0.45); L = r.uniform(40, 75); x += L * math.cos(a); y += L * math.sin(a); pts.append((x, y))
        if r.random() < 0.35:
            b = a + r.choice((-1, 1)) * r.uniform(0.6, 1.1); d.line([(x, y), (x + 60 * math.cos(b), y + 60 * math.sin(b))], fill=(40, 36, 34, 230), width=7)
    d.line(pts, fill=(40, 36, 34, 240), width=12, joint="curve")
d.ellipse((S_ / 2 - 150, S_ / 2 - 150, S_ / 2 + 150, S_ / 2 + 150), outline=(40, 36, 34, 200), width=9)
im.save(os.path.join(A, "kb48_crack.png"))
print("ok")
