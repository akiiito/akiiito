"""
make_kb12_assets.py ― 第12話 来店編「鬼は、外」（四天王・鬼）
  鬼の顔（黄色い瞳・男の子の顔のつくり：肌の色は頭の材質で赤くする）
"""
import os
import s3_face as F
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
for e in F.COMBO: F.face(os.path.join(A, "face_oni_%s.png" % e), ((150, 90, 0), (255, 215, 40)), e, girl=False)

# ---------------------------------------------------------------- 組織図（第12話：鬼が明らかに。雪女・天狗・九尾は撃破ずみ。鬼のハンコは動画で押す）
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n, d=A): im.save(os.path.join(d, n))
src = open(os.path.join(HERE, "make_kb9_assets.py"), encoding="utf-8").read()
org = src[src.index("# ---------------------------------------------------------------- 組織図"):]
REP = [
    ('(("oni", "？？？"), ("tengu", "？？？"), ("yuki", "雪女"), ("kyubi", "？？？"))', '(("oni", "鬼"), ("tengu", "天狗"), ("yuki", "雪女"), ("kyubi", "九尾"))'),
    ('fill=(40, 34, 60, 255) if kind != "yuki" else (70, 90, 120, 255)',
     'fill={"yuki": (70, 90, 120, 255), "tengu": (120, 60, 50, 255), "kyubi": (120, 90, 40, 255), "oni": (110, 30, 30, 255)}.get(kind, (40, 34, 60, 255))'),
    ('    else: figure(d, cx, 985, 190, kind, eye=(255, 220, 40, 255))',
     '    elif kind == "tengu": figure(d, cx, 985, 190, "tengu", col=(205, 50, 40, 255), eye=(255, 230, 80, 255))\n'
     '    elif kind == "kyubi": figure(d, cx, 985, 190, "kyubi", col=(245, 190, 80, 255), eye=(200, 60, 20, 255))\n'
     '    else: figure(d, cx, 985, 190, "oni", col=(225, 60, 45, 255), eye=(255, 220, 40, 255))'),
    ('name if kind != "yuki" else "雪女（最弱）", 36 if kind != "yuki" else 30',
     '{"yuki": "雪女（最弱）", "tengu": "天狗（2番目）", "kyubi": "九尾", "oni": "鬼（最強）"}.get(kind, name), 30'),
    ('    if kind == "yuki":\n        st = Image.new', '    if kind in ("yuki", "tengu", "kyubi"):\n        st = Image.new'),
    ('ds.ellipse((10, 10, 210, 210), outline=(230, 30, 40, 255), width=12); ctext(ds, (110, 112), "撃破", 66, (230, 30, 40, 255))',
     'SCOL = (255, 255, 255, 255) if kind == "tengu" else (230, 30, 40, 255); ds.ellipse((10, 10, 210, 210), outline=SCOL, width=12); ctext(ds, (110, 112), "撃破", 66, SCOL, 3 if kind == "tengu" else 0, (60, 10, 20, 255))'),
    ('save(OV, "kb9_org.png", HERE)', 'save(OV, "kb12_org.png", HERE)'),
]
for a, b in REP:
    assert a in org, a
    org = org.replace(a, b)
exec(org)

# ---------------------------------------------------------------- 次回予告：首領（黒いシルエット）と、満タンのポイントカード
BG = Image.new("RGBA", (1080, 1920), (12, 4, 10, 255))
g = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); dg = ImageDraw.Draw(g)
dg.ellipse((140, 420, 940, 1220), fill=(190, 20, 40, 200)); BG.alpha_composite(g.filter(ImageFilter.GaussianBlur(90)))
for k in range(18):                                                   # 集中線
    a = 2 * math.pi * k / 18; dg2 = ImageDraw.Draw(BG)
    dg2.polygon([(540, 820), (540 + 1500 * math.cos(a - 0.04), 820 + 1500 * math.sin(a - 0.04)), (540 + 1500 * math.cos(a + 0.04), 820 + 1500 * math.sin(a + 0.04))], fill=(60, 10, 20, 255))
d = ImageDraw.Draw(BG)
figure(d, 540, 470, 760, "boss", eye=(255, 40, 40, 255))
card = Image.open(os.path.join(A, "kb11_card.png")).convert("RGBA").resize((384, 240)).rotate(12, expand=True, resample=Image.BICUBIC)
sh = Image.new("RGBA", card.size, (0, 0, 0, 0)); sh.putalpha(card.getchannel("A").point(lambda v: v // 2))
glow = Image.new("RGBA", card.size, (120, 255, 160, 0)); glow.putalpha(card.getchannel("A").filter(ImageFilter.GaussianBlur(18)).point(lambda v: min(255, v)))
BG.alpha_composite(glow, (520, 980)); BG.alpha_composite(card, (520, 980))
save(BG, "kb12_boss.png", HERE)
print("ok")
