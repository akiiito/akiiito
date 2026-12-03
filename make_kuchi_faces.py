"""make_kuchi_faces.py ― 深夜コンビニ第2話：口裂け女（kuchi）の顔。耳まで裂けた口 slit/slittalk、ぐるぐる目 dizzy、ハート目 heart"""
import os, math
from PIL import Image, ImageDraw
import s3_face as F
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
P = lambda n: os.path.join(A, "face_kuchi_%s.png" % n)
for e in F.COMBO: F.face(P(e), ((70, 10, 20), (200, 40, 60)), e, girl=True)
def nomouth(src):
    im = Image.open(P(src)).convert("RGBA"); px = im.load()
    for x in range(380, 650):
        for y in range(540, 660): px[x, y] = (0, 0, 0, 0)
    return im
def noeyes(im):
    px = im.load()
    for x in range(im.size[0]):
        for y in range(180, 540):
            if abs(x - 352) < 130 or abs(x - 672) < 130: px[x, y] = (0, 0, 0, 0)
    return im
def slit(d, open_=0.0):
    """耳まで裂けた口。open_ 0=閉じ（縫い目つき）／1=がばっと開く"""
    L, R_, y = 120, 904, 585
    top = [(x, y - 70 * ((x - 512) / 392) ** 2 * 1.2 - 8 * open_) for x in range(L, R_ + 1, 8)]
    bot = [(x, y - 70 * ((x - 512) / 392) ** 2 * 1.2 + open_ * 150 * (1 - ((x - 512) / 392) ** 2)) for x in range(R_, L - 1, -8)]
    if open_ > 0:
        d.polygon(top + bot, fill=(60, 0, 10, 255), outline=(30, 0, 5, 255))
        for k in range(24):                                          # ギザ歯（上）
            x = L + 30 + k * 30; yt = y - 70 * ((x - 512) / 392) ** 2 * 1.2 - 8 * open_
            d.polygon([(x - 13, yt), (x + 13, yt), (x, yt + 34)], fill=(250, 248, 240, 255))
        for k in range(20):                                          # 下
            x = L + 60 + k * 33; yb = y - 70 * ((x - 512) / 392) ** 2 * 1.2 + open_ * 150 * (1 - ((x - 512) / 392) ** 2)
            d.polygon([(x - 12, yb), (x + 12, yb), (x, yb - 28)], fill=(250, 248, 240, 255))
        d.ellipse((440, y + 60, 584, y + 120), fill=(200, 60, 80, 255))  # 舌
    else:
        d.line(top, fill=(120, 10, 25, 255), width=12)
        for k in range(9):                                           # 縫い目
            x = L + 40 + k * 88; yy = y - 70 * ((x - 512) / 392) ** 2 * 1.2
            d.line([(x - 6, yy - 18), (x + 6, yy + 18)], fill=(60, 10, 15, 255), width=6)
for n, src, op in (("slit", "base", 0.0), ("slittalk", "talk", 1.0), ("slitsmile", "smile", 0.0), ("slitshock", "shock", 0.55)):
    im = nomouth(src); slit(ImageDraw.Draw(im), op); im.save(P(n))
im = noeyes(nomouth("shock")); d = ImageDraw.Draw(im)                 # ぐるぐる目
for cx in (352, 672):
    d.line([(cx + 6 * a * math.cos(a), 400 + 6 * a * math.sin(a)) for a in [i * 0.2 for i in range(60)]], fill=(30, 20, 20, 255), width=12)
slit(d, 0.45); im.save(P("dizzy"))
im = noeyes(nomouth("smile")); d = ImageDraw.Draw(im)                 # ハート目（べっこう飴）
for cx in (352, 672):
    d.polygon([(cx, 470)] + [(cx + 80 * math.sin(a) ** 3, 400 - (65 * math.cos(a) - 25 * math.cos(2 * a) - 10 * math.cos(3 * a) - 5 * math.cos(4 * a))) for a in [i * 0.1 for i in range(63)]], fill=(240, 50, 110, 255))
slit(d, 0.35); d.ellipse((560, 690, 590, 760), fill=(170, 220, 255, 220)); im.save(P("heart"))
print("ok")
