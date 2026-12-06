"""
make_kb11_assets.py ― 第11話 来店編「レイが、ふたり」（四天王・九尾）
  九尾の顔（金の瞳・女の子）、ポイントカード（スタンプ10個＝満タン）、組織図（九尾が明らかになった版：1080×1920）
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n, d=A): im.save(os.path.join(d, n))

# ---- 九尾の顔：金色の瞳（女の子の顔のつくり）
for e in F.COMBO: F.face(os.path.join(A, "face_kyubi_%s.png" % e), ((170, 90, 10), (255, 215, 90)), e, girl=True)
# ---- ポイントカード（スタンプ10個：満タン）
pc = Image.new("RGBA", (512, 320), (0, 0, 0, 0)); d = ImageDraw.Draw(pc)
d.rounded_rectangle((4, 4, 507, 315), 26, fill=(40, 150, 80, 255), outline=(255, 255, 255, 255), width=6)
d.rectangle((4, 70, 507, 96), fill=(240, 120, 30, 255))
ctext(d, (256, 42), "深夜2時のコンビニ", 44, (255, 255, 255))
ctext(d, (256, 140), "ポイントカード", 50, (255, 255, 255))
for k in range(10):
    x = 70 + (k % 5) * 93; y = 215 + (k // 5) * 62
    d.ellipse((x - 24, y - 24, x + 24, y + 24), outline=(255, 255, 255, 255), width=4)
    ctext(d, (x, y), "済", 26, (255, 230, 120) if k < 9 else (255, 90, 90))
save(pc, "kb11_card.png")

# ---------------------------------------------------------------- 組織図（第11話：九尾が明らかに。雪女・天狗は撃破ずみ）
src = open(os.path.join(HERE, "make_kb9_assets.py"), encoding="utf-8").read()
org = src[src.index("# ---------------------------------------------------------------- 組織図"):]
org = org.replace('(("oni", "？？？"), ("tengu", "？？？"), ("yuki", "雪女"), ("kyubi", "？？？"))', '(("oni", "？？？"), ("tengu", "天狗"), ("yuki", "雪女"), ("kyubi", "九尾"))')
org = org.replace('fill=(40, 34, 60, 255) if kind != "yuki" else (70, 90, 120, 255)',
                  'fill={"yuki": (70, 90, 120, 255), "tengu": (120, 60, 50, 255), "kyubi": (120, 90, 40, 255)}.get(kind, (40, 34, 60, 255))')
org = org.replace('    else: figure(d, cx, 985, 190, kind, eye=(255, 220, 40, 255))',
                  '    elif kind == "tengu": figure(d, cx, 985, 190, "tengu", col=(205, 50, 40, 255), eye=(255, 230, 80, 255))\n'
                  '    elif kind == "kyubi": figure(d, cx, 985, 190, "kyubi", col=(245, 190, 80, 255), eye=(200, 60, 20, 255))\n'
                  '    else: figure(d, cx, 985, 190, kind, eye=(255, 220, 40, 255))')
org = org.replace('name if kind != "yuki" else "雪女（最弱）", 36 if kind != "yuki" else 30',
                  '{"yuki": "雪女（最弱）", "tengu": "天狗（2番目）", "kyubi": "九尾"}.get(kind, name), 36 if kind == "oni" else 30')
org = org.replace('    if kind == "yuki":\n        st = Image.new', '    if kind in ("yuki", "tengu"):\n        st = Image.new')
org = org.replace('ds.ellipse((10, 10, 210, 210), outline=(230, 30, 40, 255), width=12); ctext(ds, (110, 112), "撃破", 66, (230, 30, 40, 255))',
                  'SCOL = (255, 255, 255, 255) if kind == "tengu" else (230, 30, 40, 255); ds.ellipse((10, 10, 210, 210), outline=SCOL, width=12); ctext(ds, (110, 112), "撃破", 66, SCOL, 3 if kind == "tengu" else 0, (60, 10, 20, 255))')
org = org.replace('save(OV, "kb9_org.png", HERE)', 'save(OV, "kb11_org.png", HERE)')
exec(org)
