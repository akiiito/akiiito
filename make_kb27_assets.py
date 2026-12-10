"""
make_kb27_assets.py ― 第27話「おたたみ、いたします」（一反木綿）
  一反木綿の目（布の先に貼る、すきとおった 512×256）：ふつう／まばたき／おどろき／うれしい（∩）／かなしい（たれ目）／ぐるぐる
"""
import os, math
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 512, 256
INK = (25, 22, 30, 255)

def eye(d, s, kind):
    cx, cy = 256 + s * 92, 128
    if kind == "base":                                         # 細長い目
        d.ellipse((cx - 46, cy - 16, cx + 46, cy + 16), fill=INK)          # 細長い目（横長のだ円）
        d.ellipse((cx - 14, cy - 10, cx - 2, cy + 2), fill=(250, 250, 250, 255))
    elif kind == "blink":
        d.line((cx - 50, cy + 8, cx + 50, cy + 2), fill=INK, width=12)
    elif kind == "shock":
        d.ellipse((cx - 36, cy - 40, cx + 36, cy + 40), fill=INK)
        d.ellipse((cx - 12, cy - 26, cx + 6, cy - 8), fill=(250, 250, 250, 255))
    elif kind == "happy":                                      # にっこり（∩）
        d.arc((cx - 50, cy - 26, cx + 50, cy + 56), 200, 340, fill=INK, width=16)
    elif kind == "sad":                                        # たれ目（外側が下がる）
        d.polygon([(cx - 50 * s, cy - 14), (cx + 44 * s, cy + 6), (cx + 38 * s, cy + 24), (cx - 50 * s, cy + 4)], fill=INK)
        d.ellipse((cx - 6, cy - 4, cx + 6, cy + 8), fill=(250, 250, 250, 255))
    elif kind == "dizzy":
        pts = [(cx + 3.4 * a * math.cos(a), cy + 3.4 * a * math.sin(a)) for a in [i * 0.25 for i in range(0, 60)]]
        d.line(pts, fill=INK, width=8)

for kind in ("base", "blink", "shock", "happy", "sad", "dizzy"):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for s in (-1, 1): eye(d, s, kind)
    cw, ch = int(W / 1.6), int(H / 1.6)                        # 1.6倍に大きく（まん中を切り出して広げる）
    im = im.crop(((W - cw) // 2, (H - ch) // 2, (W + cw) // 2, (H + ch) // 2)).resize((W, H), Image.LANCZOS)
    im.save(os.path.join(A, "ittan_eyes_%s.png" % kind))
print("ok")
