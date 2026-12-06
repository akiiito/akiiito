"""
make_kb10_assets.py ― 第10話 出張編「飛んでいく肉まん」（四天王・天狗）
  天狗の顔、黒い羽根、一本歯の下駄あと、果たし状、木の葉、山頂の夜空、ポイントカード、組織図（天狗が明らかになった版：1080×1920）
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
rr = random.Random(10)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n, d=A): im.save(os.path.join(d, n))

# ---- 天狗の顔：金色の目（男の子の顔のつくりで、肌は赤）
for e in F.COMBO: F.face(os.path.join(A, "face_tengu_%s.png" % e), ((150, 100, 10), (255, 220, 80)), e, girl=False)
# ---- 黒い羽根
fe = Image.new("RGBA", (128, 384), (0, 0, 0, 0)); d = ImageDraw.Draw(fe)
d.line([(64, 370), (64, 20)], fill=(60, 60, 70, 255), width=5)
for k in range(34):
    y = 40 + k * 9; w = 50 * math.sin(math.pi * (k + 2) / 38)
    for sx in (-1, 1): d.line([(64, y), (64 + sx * w, y - 22)], fill=(15 + rr.randint(0, 15), 15, 25 + rr.randint(0, 15), 255), width=6)
save(fe.filter(ImageFilter.GaussianBlur(0.8)), "kb10_feather.png")
# ---- 一本歯の下駄のあと（台の形＋まん中に一本の歯）
gt = Image.new("RGBA", (128, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(gt)
d.rounded_rectangle((18, 10, 110, 246), 30, outline=(70, 50, 40, 220), width=8)
d.rectangle((24, 112, 104, 146), fill=(60, 40, 30, 235))
d.ellipse((58, 40, 70, 52), fill=(160, 30, 30, 220))
save(gt.filter(ImageFilter.GaussianBlur(1.0)), "kb10_geta.png")
# ---- 果たし状
ht = Image.new("RGBA", (512, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(ht)
d.rectangle((6, 6, 505, 333), fill=(250, 246, 232, 255), outline=(120, 100, 80, 255), width=4)
d.rectangle((6, 6, 505, 40), fill=(230, 222, 200, 255))
ctext(d, (256, 92), "果たし状", 70, (20, 20, 20))
ctext(d, (256, 168), "深夜2時のコンビニ　レイ殿", 32, (30, 30, 30))
ctext(d, (256, 216), "山頂にて、待つ", 34, (30, 30, 30))
ctext(d, (256, 276), "秘密結社 百鬼夜行　四天王　天狗", 26, (170, 20, 30))
ctext(d, (420, 312), "（雪女とは、ちがう）", 18, (90, 90, 90))
save(ht, "kb10_letter.png")
# ---- 木の葉（突風）
lf = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(lf)
d.ellipse((8, 20, 56, 44), fill=(90, 160, 70, 255)); d.line([(8, 32), (56, 32)], fill=(50, 100, 40, 255), width=2)
save(lf, "kb10_leaf.png")
# ---- 山頂の夜空（大きな月・雲海）
sk = Image.new("RGB", (1024, 512)); d = ImageDraw.Draw(sk)
for y in range(512): d.line([(0, y), (1024, y)], fill=(int(14 + 40 * y / 512), int(14 + 30 * y / 512), int(44 + 60 * y / 512)))
for _ in range(180):
    x, y = rr.randint(0, 1023), rr.randint(0, 380); r = rr.choice([1, 1, 2]); d.ellipse((x, y, x + r, y + r), fill=(235, 235, 255))
gl = Image.new("RGB", (1024, 512)); dg = ImageDraw.Draw(gl); dg.ellipse((640, 20, 900, 280), fill=(120, 110, 70)); sk = Image.blend(sk, Image.composite(gl, sk, gl.convert("L").point(lambda v: 255 if v else 0)), 0.5)
sk = Image.fromarray(__import__("numpy").maximum(__import__("numpy").array(sk), __import__("numpy").array(gl.filter(ImageFilter.GaussianBlur(40))))); d = ImageDraw.Draw(sk)
d.ellipse((700, 80, 840, 220), fill=(255, 245, 205))
for k in range(4):                                                     # 雲海
    y0 = 360 + 26 * k
    for x in range(-40, 1064, 60):
        r = rr.randint(30, 60); d.ellipse((x - r, y0 - r * 0.5, x + r, y0 + r * 0.5), fill=(150 + 20 * k, 150 + 22 * k, 185 + 16 * k))
    d.rectangle((0, y0, 1024, 512), fill=(150 + 20 * k, 150 + 22 * k, 185 + 16 * k))
save(sk, "kb10_sky.png")
# ---- 山頂の地面（岩と草）
gr = Image.new("RGB", (512, 512), (78, 92, 74)); d = ImageDraw.Draw(gr)
for _ in range(700):
    x, y = rr.randint(0, 511), rr.randint(0, 511); v = rr.randint(-18, 18)
    if rr.random() < 0.4: d.ellipse((x, y, x + rr.randint(6, 24), y + rr.randint(4, 14)), fill=(110 + v, 108 + v, 104 + v))
    else: d.line([(x, y), (x + rr.randint(-3, 3), y - rr.randint(4, 10))], fill=(70 + v, 110 + v, 60 + v), width=2)
save(gr.filter(ImageFilter.GaussianBlur(1.2)), "kb10_ground.png")
# ---- ポイントカード（深夜2時のコンビニ）
pc = Image.new("RGBA", (512, 320), (0, 0, 0, 0)); d = ImageDraw.Draw(pc)
d.rounded_rectangle((4, 4, 507, 315), 26, fill=(40, 150, 80, 255), outline=(255, 255, 255, 255), width=6)
d.rectangle((4, 70, 507, 96), fill=(240, 120, 30, 255))
ctext(d, (256, 42), "深夜2時のコンビニ", 44, (255, 255, 255))
ctext(d, (256, 140), "ポイントカード", 50, (255, 255, 255))
for k in range(10):
    x = 70 + (k % 5) * 93; y = 215 + (k // 5) * 62
    d.ellipse((x - 24, y - 24, x + 24, y + 24), outline=(255, 255, 255, 255), width=4)
    if k < 9: ctext(d, (x, y), "済", 26, (255, 230, 120))
save(pc, "kb10_card.png")

# ---------------------------------------------------------------- 組織図（第10話：天狗が明らかに）
src = open(os.path.join(HERE, "make_kb9_assets.py"), encoding="utf-8").read()
org = src[src.index("# ---------------------------------------------------------------- 組織図"):]
org = org.replace('(("oni", "？？？"), ("tengu", "？？？"), ("yuki", "雪女"), ("kyubi", "？？？"))', '(("oni", "？？？"), ("tengu", "天狗"), ("yuki", "雪女"), ("kyubi", "？？？"))')
org = org.replace('fill=(40, 34, 60, 255) if kind != "yuki" else (70, 90, 120, 255)', 'fill={"yuki": (70, 90, 120, 255), "tengu": (120, 60, 50, 255)}.get(kind, (40, 34, 60, 255))')
org = org.replace('    else: figure(d, cx, 985, 190, kind, eye=(255, 220, 40, 255))',
                  '    elif kind == "tengu": figure(d, cx, 985, 190, "tengu", col=(205, 50, 40, 255), eye=(255, 230, 80, 255))\n    else: figure(d, cx, 985, 190, kind, eye=(255, 220, 40, 255))')
org = org.replace('name if kind != "yuki" else "雪女（最弱）", 36 if kind != "yuki" else 30', '{"yuki": "雪女（最弱）", "tengu": "天狗（2番目）"}.get(kind, name), 36 if kind not in ("yuki", "tengu") else 30')
org = org.replace('save(OV, "kb9_org.png", HERE)', 'save(OV, "kb10_org.png", HERE)')
exec(org)
