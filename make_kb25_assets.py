"""
make_kb25_assets.py ― 第25話「おじぎは、ていねいに」（河童）
  河童の顔（目だけ。口はくちばしの立体）：ふつう／まばたき／にっこり／きらきら／ぐるぐる（目が回る）／おどろき
"""
import os, math
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (25, 35, 25, 255)

def star(d, cx, cy, r, col):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)

def eye(d, cx, cy, s, kind):
    if kind in ("round", "shock"):
        r = 95 if kind == "round" else 105
        d.ellipse((cx - r, cy - r * 1.15, cx + r, cy + r * 1.15), fill=(255, 255, 255, 255), outline=INK, width=12)
        pr = 62 if kind == "round" else 26
        d.ellipse((cx - pr + 8 * s, cy - pr * 1.1 + 10, cx + pr + 8 * s, cy + pr * 1.1 + 10), fill=(20, 25, 20, 255))
        if kind == "round":
            d.ellipse((cx - 36 + 8 * s, cy - 50, cx - 4 + 8 * s, cy - 18), fill=(255, 255, 255, 255))
            d.ellipse((cx + 14 + 8 * s, cy + 22, cx + 30 + 8 * s, cy + 38), fill=(255, 255, 255, 255))
    elif kind == "sparkle":
        d.ellipse((cx - 95, cy - 110, cx + 95, cy + 110), fill=(255, 255, 255, 255), outline=INK, width=12)
        d.ellipse((cx - 70, cy - 70, cx + 70, cy + 85), fill=(30, 40, 60, 255))
        star(d, cx - 18, cy - 20, 40, (255, 255, 255, 255)); star(d, cx + 30, cy + 40, 18, (255, 240, 160, 255))
    elif kind == "shut":
        d.arc((cx - 85, cy - 60, cx + 85, cy + 60), 15, 165, fill=INK, width=14)
    elif kind == "happy":
        d.arc((cx - 85, cy - 20, cx + 85, cy + 110), 200, 340, fill=INK, width=16)
    elif kind == "dizzy":
        d.ellipse((cx - 95, cy - 110, cx + 95, cy + 110), fill=(255, 255, 255, 255), outline=INK, width=12)
        pts = []
        for k in range(120):
            a = k * 0.19 * s; rr = 4 + k * 0.62
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * 1.1))
        d.line(pts, fill=INK, width=9)
    if kind in ("round", "sparkle", "happy"):
        d.line((cx - 55 * s, cy - 150, cx + 45 * s, cy - 160), fill=INK, width=12)          # 小さい眉（まじめ）
    elif kind in ("shock", "dizzy"):
        d.line((cx - 60 * s, cy - 165, cx + 50 * s, cy - 140), fill=INK, width=12)          # 困り眉

def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    kind = {"base": "round", "blink": "shut", "happy": "happy", "sparkle": "sparkle", "dizzy": "dizzy", "shock": "shock"}[expr]
    for s in (-1, 1):
        cx = 512 + s * 175; cy = 330
        if kind in ("happy", "sparkle"): dg.ellipse((cx - 80, cy + 120, cx + 80, cy + 185), fill=(255, 150, 150, 170))   # ほお
        eye(d, cx, cy, s, kind)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_kappa_%s.png" % expr))

for e in ("base", "blink", "happy", "sparkle", "dizzy", "shock"): face(e)
print("ok")
