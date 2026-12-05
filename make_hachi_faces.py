"""make_hachi_faces.py ― 深夜コンビニ第5話：八尺様（hachi）の顔。黒目がちで、「ぽ」の口（すぼめた丸）
  base / talk（ぽ）/ blink / heart・hearttalk（ハート目）/ blush・blushtalk / shock・shockc / angry・angrytalk"""
import os, math
from PIL import Image, ImageDraw
import s3_face as F
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
P = lambda n: os.path.join(A, "face_hachi_%s.png" % n)
IRIS = ((8, 8, 14), (55, 55, 75))
for e in ("base", "blink", "blush", "shockc", "cold", "smile"): F.face(P(e), IRIS, e, girl=True)
def clear_mouth(im):
    px = im.load()
    for x in range(400, 625):
        for y in range(540, 680): px[x, y] = (0, 0, 0, 0)
    return im
def po(d, big=1.0):                                            # 「ぽ」：すぼめた縦長の丸
    mx, my = 512, 610
    d.ellipse([mx - 22 * big, my - 30 * big, mx + 22 * big, my + 30 * big], fill=(90, 20, 35, 255), outline=(50, 12, 20, 255), width=6)
    d.ellipse([mx - 12 * big, my + 4 * big, mx + 12 * big, my + 24 * big], fill=(210, 100, 120, 255))
def heart_eyes(im):
    px = im.load()
    for x in range(im.size[0]):
        for y in range(180, 505):
            if abs(x - 352) < 130 or abs(x - 672) < 130: px[x, y] = (0, 0, 0, 0)
    d = ImageDraw.Draw(im)
    for cx in (352, 672):
        d.polygon([(cx + 80 * math.sin(a) ** 3, 400 - (65 * math.cos(a) - 25 * math.cos(2 * a) - 10 * math.cos(3 * a) - 5 * math.cos(4 * a))) for a in [i * 0.1 for i in range(63)]], fill=(240, 50, 110, 255))
    return im
Image.open(P("base")).save(P("base"))
im = clear_mouth(Image.open(P("base"))); po(ImageDraw.Draw(im)); im.save(P("talk"))
im = clear_mouth(Image.open(P("blush"))); po(ImageDraw.Draw(im)); im.save(P("blushtalk"))
im = clear_mouth(Image.open(P("shockc"))); po(ImageDraw.Draw(im), 1.4); im.save(P("shock"))
im = clear_mouth(Image.open(P("cold"))); im.save(P("angry"))
d = ImageDraw.Draw(im); d.line([(490, 610), (534, 606)], fill=(60, 20, 25, 255), width=7); im.save(P("angry"))
im = clear_mouth(Image.open(P("cold"))); po(ImageDraw.Draw(im), 1.2); im.save(P("angrytalk"))
im = heart_eyes(clear_mouth(Image.open(P("blush")))); ImageDraw.Draw(im).arc([470, 580, 554, 630], 20, 160, fill=(60, 20, 25, 255), width=7); im.save(P("heart"))
im = heart_eyes(clear_mouth(Image.open(P("blush")))); po(ImageDraw.Draw(im)); im.save(P("hearttalk"))
print("ok")
