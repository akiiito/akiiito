"""
make_kb32_assets.py ― 深夜コンビニ第32話「おつりです」（化け狸）のテクスチャ
  化け狸の顔：人に化けた顔（face_tanu_*：ほそい目・まるい眉）と、化けの皮がはがれた顔（face_tanub_*：目のまわりの黒いくま・黒い鼻）
  葉っぱは第31話の kb31_leaf.png を使う
"""
import os
from PIL import Image, ImageDraw, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
IRIS = ((45, 28, 16), (130, 85, 45))
EX = [e for e in F.COMBO] 
for e in EX:
    F.face(os.path.join(A, "face_tanu_%s.png" % e), IRIS, e, girl=False)
    fc = Image.open(os.path.join(A, "face_tanu_%s.png" % e)).convert("RGBA")
    # 化けの皮がはがれた顔：目のまわりの黒いくま（顔の絵の下に敷く）・白いほお・黒い鼻
    m = Image.new("RGBA", (F.W, F.H), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
    for sx in (-1, 1):
        cx = F.W // 2 + 175 * sx
        d.ellipse((cx - 150, 270, cx + 150, 490), fill=(70, 48, 34, 255))
        d.ellipse((cx - 120 + 40 * sx, 470, cx + 120 + 40 * sx, 640), fill=(250, 244, 232, 235))
    m = m.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(m)
    d.ellipse((F.W // 2 - 48, 505, F.W // 2 + 48, 565), fill=(30, 20, 16, 255))
    d.ellipse((F.W // 2 - 26, 512, F.W // 2 - 4, 528), fill=(120, 110, 105, 255))
    Image.alpha_composite(m, fc).save(os.path.join(A, "face_tanub_%s.png" % e))
print("ok")
