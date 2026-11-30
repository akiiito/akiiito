"""make_gk6_tex.py ― アフターストーリー用の小物：16:45の時計、怪物の胸の「焼けた時計」（python3）"""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
F = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
def clock(hh, mm, path, burnt=False):
    S = 512; im = Image.new("RGB", (S, S), (240, 238, 230) if not burnt else (70, 30, 18)); d = ImageDraw.Draw(im); c = S / 2
    ink = (30, 30, 30) if not burnt else (255, 150, 60)
    d.ellipse([6, 6, S - 6, S - 6], outline=(40, 40, 40) if not burnt else (20, 8, 4), width=18)
    for k in range(60):
        a = k / 60 * 2 * math.pi; r0 = 210 if k % 5 else 185
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + 228 * math.sin(a), c - 228 * math.cos(a))], fill=ink, width=10 if k % 5 == 0 else 3)
    f = ImageFont.truetype(F, 44)
    for h in range(1, 13):
        a = h / 12 * 2 * math.pi; d.text((c + 150 * math.sin(a), c - 150 * math.cos(a)), str(h), font=f, fill=ink, anchor="mm")
    def hand(frac, ln, w, col):
        a = frac * 2 * math.pi; d.line([(c - 20 * math.sin(a), c + 20 * math.cos(a)), (c + ln * math.sin(a), c - ln * math.cos(a))], fill=col, width=w)
    hc = (20, 20, 20) if not burnt else (255, 230, 160)
    hand((hh % 12 + mm / 60) / 12, 120, 16, hc); hand(mm / 60, 190, 10, hc); hand(0.0, 200, 4, (190, 30, 30) if not burnt else (255, 60, 30))
    d.ellipse([c - 14, c - 14, c + 14, c + 14], fill=hc)
    if burnt:                                   # 焦げとひび
        import random; r = random.Random(4)
        for _ in range(26):
            x, y = r.uniform(0, S), r.uniform(0, S); pts = [(x, y)]
            for _ in range(5): x += r.uniform(-50, 50); y += r.uniform(-50, 50); pts.append((x, y))
            d.line(pts, fill=(255, 110, 30), width=r.randint(2, 5))
        im = im.filter(ImageFilter.GaussianBlur(0.8))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse([2, 2, S - 2, S - 2], fill=255)
    im = im.convert("RGBA"); im.putalpha(m); im.save(os.path.join(A, path))
clock(16, 45, "gk_clock_1645.png")
clock(16, 44, "gk_clock_core.png", burnt=True)
print("ok")
