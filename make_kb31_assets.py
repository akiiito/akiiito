"""
make_kb31_assets.py ― 深夜コンビニ第31話「お代は、いただいております」（座敷わらし）のテクスチャ
  座敷わらしの顔（黒目がちで、こげ茶の瞳）・うれし泣きの顔、10円玉（文字なし）、古いクッキー缶のふた（文字なし）、葉っぱ
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
IRIS = ((40, 22, 14), (150, 92, 52))
for e in F.COMBO:
    F.face(os.path.join(A, "face_zashi_%s.png" % e), IRIS, e, girl=True)
def tears(src, dst):
    """うれし泣き：目の下から、青い涙のすじ"""
    im = Image.open(os.path.join(A, src)).convert("RGBA"); d = ImageDraw.Draw(im)
    for cx in (F.W // 2 - 205, F.W // 2 + 205):
        d.line([(cx, 445), (cx - 6, 560)], fill=(120, 190, 255, 230), width=34)
        d.ellipse((cx - 28, 545, cx + 16, 600), fill=(120, 190, 255, 230))
        d.ellipse((cx - 8, 450, cx + 4, 470), fill=(235, 250, 255, 255))
    im.save(os.path.join(A, dst))
tears("face_zashi_smile.png", "face_zashi_cry.png")
tears("face_zashi_blushtalk.png", "face_zashi_crytalk.png")
tears("face_zashi_blushsmile.png", "face_zashi_crysmile.png")
# 10円玉（銅色・ふちの線と、まん中の丸い模様。文字は入れない）
im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.ellipse((4, 4, 252, 252), fill=(184, 104, 58)); d.ellipse((18, 18, 238, 238), outline=(140, 72, 36), width=6)
d.ellipse((70, 70, 186, 186), outline=(150, 80, 42), width=8)
for k in range(12):
    a = k * math.pi / 6; d.ellipse((128 + 85 * math.cos(a) - 5, 128 + 85 * math.sin(a) - 5, 128 + 85 * math.cos(a) + 5, 128 + 85 * math.sin(a) + 5), fill=(150, 80, 42))
d.ellipse((60, 40, 120, 80), fill=(214, 140, 90))
im.save(os.path.join(A, "kb31_coin.png"))
# 古いクッキー缶のふた（色あせた青・白い花の模様。文字なし）
im = Image.new("RGB", (512, 512), (70, 104, 150)); d = ImageDraw.Draw(im)
d.ellipse((16, 16, 496, 496), outline=(220, 200, 120), width=14)
rr = random.Random(31)
for k in range(9):
    a = k * 2 * math.pi / 9; cx, cy = 256 + 150 * math.cos(a), 256 + 150 * math.sin(a)
    for j in range(5):
        b = j * 2 * math.pi / 5; d.ellipse((cx + 22 * math.cos(b) - 16, cy + 22 * math.sin(b) - 16, cx + 22 * math.cos(b) + 16, cy + 22 * math.sin(b) + 16), fill=(238, 236, 226))
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(220, 190, 90))
d.ellipse((196, 196, 316, 316), fill=(238, 236, 226)); d.ellipse((226, 226, 286, 286), fill=(220, 190, 90))
im = im.filter(ImageFilter.GaussianBlur(0.8)); im.save(os.path.join(A, "kb31_tinlid.png"))
# 葉っぱ（次の客の予告）
im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
pts = [(128 + 75 * math.sin(math.pi * k / 40), 20 + 5.4 * k) for k in range(41)] + [(128 - 75 * math.sin(math.pi * k / 40), 20 + 5.4 * k) for k in range(40, -1, -1)]
d.polygon(pts, fill=(70, 150, 60)); d.line([(128, 20), (128, 240)], fill=(40, 100, 35), width=6)
for k in range(5):
    y = 60 + 35 * k; d.line([(128, y), (128 - 40, y - 25)], fill=(40, 100, 35), width=3); d.line([(128, y), (128 + 40, y - 25)], fill=(40, 100, 35), width=3)
im.save(os.path.join(A, "kb31_leaf.png"))
print("ok")
