"""
make_kb29_assets.py ― 第29話「店頭で、お伺いします」（塗り壁）
  塗り壁の目（壁の前に貼る、すきとおった 512×512）：ふつう／まばたき／てれ（目をふせる）／とろける（うれしい）／おどろき／ぐるぐる
  口：ふつう（小さい）／あんまん（くわえている）
"""
import os, math
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
S = 512; C = S // 2
INK = (30, 28, 26, 255); WH = (250, 248, 240, 255)

def eye(kind):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "base":
        d.ellipse((C - 150, C - 170, C + 150, C + 170), fill=WH, outline=INK, width=16)
        d.ellipse((C - 70, C - 60, C + 70, C + 100), fill=INK)
        d.ellipse((C - 40, C - 30, C - 2, C + 8), fill=(255, 255, 255, 255))
    elif kind == "blink":
        d.arc((C - 150, C - 120, C + 150, C + 80), 20, 160, fill=INK, width=24)
    elif kind == "shy":                                       # 目をふせる（上まぶたが下がり、黒目は下）
        d.chord((C - 150, C - 170, C + 150, C + 170), 0, 180, fill=WH, outline=INK, width=16)
        d.line((C - 150, C, C + 150, C), fill=INK, width=20)
        d.pieslice((C - 60, C + 20, C + 60, C + 150), 180, 360, fill=INK)
        d.ellipse((C - 60, C + 20, C + 60, C + 150), fill=INK)
        d.chord((C - 150, C - 170, C + 150, C + 170), 180, 360, fill=(0, 0, 0, 0))
        d.line((C - 150, C, C + 150, C), fill=INK, width=20)
    elif kind == "happy":                                     # とろける（∩ の目）
        d.arc((C - 150, C - 60, C + 150, C + 200), 200, 340, fill=INK, width=30)
        for k in range(3):
            d.line((C - 120 + 30 * k, C + 120, C - 140 + 30 * k, C + 160), fill=(255, 140, 150, 255), width=12)
            d.line((C + 60 + 30 * k, C + 120, C + 40 + 30 * k, C + 160), fill=(255, 140, 150, 255), width=12)
    elif kind == "shock":
        d.ellipse((C - 160, C - 190, C + 160, C + 190), fill=WH, outline=INK, width=16)
        d.ellipse((C - 30, C - 30, C + 30, C + 30), fill=INK)
    elif kind == "dizzy":
        d.ellipse((C - 150, C - 170, C + 150, C + 170), fill=WH, outline=INK, width=16)
        pts = [(C + 8 * a * math.cos(a), C + 8 * a * math.sin(a)) for a in [i * 0.2 for i in range(0, 72)]]
        d.line(pts, fill=INK, width=14)
    im.save(os.path.join(A, "nuri_eye_%s.png" % kind))

def mouth(kind):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "base":
        d.ellipse((C - 60, C - 30, C + 60, C + 40), fill=(70, 40, 40, 255), outline=INK, width=10)
    elif kind == "open":
        d.ellipse((C - 70, C - 60, C + 70, C + 70), fill=(90, 40, 45, 255), outline=INK, width=10)
    elif kind == "bun":                                       # あんまんをくわえる（白い丸）
        d.ellipse((C - 150, C - 140, C + 150, C + 150), fill=(252, 250, 244, 255), outline=INK, width=10)
        d.ellipse((C - 20, C - 120, C + 20, C - 90), fill=(200, 80, 90, 255))
        d.arc((C - 120, C - 20, C + 120, C + 130), 200, 340, fill=(220, 215, 205, 255), width=8)
    im.save(os.path.join(A, "nuri_mouth_%s.png" % kind))

for k in ("base", "blink", "shy", "happy", "shock", "dizzy"): eye(k)
for k in ("base", "open", "bun"): mouth(k)
print("ok")
