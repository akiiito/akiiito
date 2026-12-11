"""
make_kb28_assets.py ― 第28話「傘袋を、ご利用ください」（からかさお化け）
  からかさお化けのひとつ目（傘の前に貼る、すきとおった 512×512）：ふつう／まばたき／にやり（細目）／おどろき／ぐるぐる／（傘立てのビニール傘用）赤い目
"""
import os, math
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
S = 512; C = S // 2
INK = (25, 20, 30, 255); WH = (252, 250, 240, 255)

def eye(kind):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind in ("base", "red"):
        d.ellipse((C - 200, C - 150, C + 200, C + 150), fill=WH, outline=INK, width=18)
        col = (200, 30, 40, 255) if kind == "red" else INK
        d.ellipse((C - 80, C - 90, C + 80, C + 90), fill=col)
        d.ellipse((C - 50, C - 60, C - 10, C - 20), fill=(255, 255, 255, 255))
    elif kind == "blink":
        d.arc((C - 200, C - 120, C + 200, C + 90), 20, 160, fill=INK, width=26)
    elif kind == "smug":                                        # にやり（上まぶたが下がる）
        d.chord((C - 200, C - 150, C + 200, C + 150), 10, 170, fill=WH, outline=INK, width=18)
        d.line((C - 200, C, C + 200, C), fill=INK, width=22)
        d.pieslice((C - 80, C - 70, C + 80, C + 90), 0, 180, fill=INK)
    elif kind == "shock":
        d.ellipse((C - 210, C - 190, C + 210, C + 190), fill=WH, outline=INK, width=18)
        d.ellipse((C - 40, C - 40, C + 40, C + 40), fill=INK)
    elif kind == "dizzy":
        d.ellipse((C - 200, C - 150, C + 200, C + 150), fill=WH, outline=INK, width=18)
        pts = [(C + 9 * a * math.cos(a), C + 9 * a * math.sin(a)) for a in [i * 0.2 for i in range(0, 75)]]
        d.line(pts, fill=INK, width=14)
    im.save(os.path.join(A, "kasa_eye_%s.png" % kind))

for k in ("base", "blink", "smug", "shock", "dizzy", "red"): eye(k)
print("ok")
