"""
make_kb9_assets.py ― 第9話 出張編「凍るおでん」（雪女）＋秘密結社「百鬼夜行」
  雪女の顔、氷の名刺、凍った足あと、雪のつぶ、かまくらの入口、アジトの紋章、組織図（黒塗りのシルエット：動画に重ねる 1080×1920）
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
rr = random.Random(9)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n, d=A): im.save(os.path.join(d, n))

# ---- 雪女の顔：氷の青い瞳
IRIS = ((40, 90, 150), (150, 220, 255))
for e in F.COMBO: F.face(os.path.join(A, "face_yuki_%s.png" % e), IRIS, e, girl=True)
# ---- 氷の名刺
c = Image.new("RGBA", (512, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
d.rounded_rectangle([4, 4, 507, 295], 18, fill=(200, 235, 255, 235), outline=(255, 255, 255, 255), width=6)
for _ in range(14):
    x, y = rr.randint(20, 490), rr.randint(20, 280); d.line([(x, y), (x + rr.randint(-40, 40), y + rr.randint(-30, 30))], fill=(240, 250, 255, 255), width=2)
ctext(d, (256, 62), "秘密結社 百鬼夜行", 36, (150, 20, 40))
ctext(d, (256, 118), "四天王", 34, (30, 60, 110))
ctext(d, (256, 190), "雪女", 92, (20, 40, 90))
ctext(d, (256, 262), "ご用命は、雪山まで", 26, (30, 60, 110))
save(c, "kb9_card.png")
# ---- 凍った足あと（はだしの足）
fp = Image.new("RGBA", (128, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(fp)
d.ellipse((30, 60, 98, 200), fill=(190, 230, 255, 230)); d.ellipse((38, 180, 90, 250), fill=(190, 230, 255, 230))
for k, (x, y, r) in enumerate(((36, 40, 12), (56, 26, 11), (76, 26, 10), (92, 36, 9), (102, 52, 8))): d.ellipse((x - r, y - r, x + r, y + r), fill=(190, 230, 255, 230))
save(fp.filter(ImageFilter.GaussianBlur(1.2)), "kb9_foot.png")
# ---- 雪のつぶ
sf = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(sf)
d.ellipse((12, 12, 52, 52), fill=(255, 255, 255, 255)); save(sf.filter(ImageFilter.GaussianBlur(5)), "kb9_flake.png")
# ---- 雪の地面（うすい青のかげ）
sn = Image.new("RGB", (512, 512), (238, 244, 255)); d = ImageDraw.Draw(sn)
for _ in range(500):
    x, y = rr.randint(0, 511), rr.randint(0, 511); v = rr.randint(-14, 4); d.ellipse((x, y, x + rr.randint(4, 20), y + rr.randint(2, 8)), fill=(226 + v, 234 + v, 252))
save(sn.filter(ImageFilter.GaussianBlur(2)), "kb9_snow.png")
# ---- 夜空（雪山）
sk = Image.new("RGB", (1024, 512)); d = ImageDraw.Draw(sk)
for y in range(512): d.line([(0, y), (1024, y)], fill=(int(10 + 30 * y / 512), int(16 + 40 * y / 512), int(48 + 60 * y / 512)))
for _ in range(160):
    x, y = rr.randint(0, 1023), rr.randint(0, 400); r = rr.choice([1, 1, 2]); d.ellipse((x, y, x + r, y + r), fill=(230, 235, 255))
d.ellipse((720, 60, 840, 180), fill=(255, 250, 225))
for k in range(5):                                                     # 遠くの山なみ
    pts = [(0, 512)] + [(x, 400 - 120 * abs(math.sin(x / 150 + k)) - 20 * k) for x in range(0, 1025, 32)] + [(1024, 512)]
    d.polygon(pts, fill=(40 + 12 * k, 50 + 14 * k, 90 + 16 * k))
save(sk, "kb9_sky.png")
# ---- アジトの紋章（赤い輪に「百」）
em = Image.new("RGBA", (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(em)
for k in range(24):
    a = k * 2 * math.pi / 24; d.polygon([(256 + 200 * math.cos(a - 0.08), 256 + 200 * math.sin(a - 0.08)), (256 + 250 * math.cos(a), 256 + 250 * math.sin(a)),
                                         (256 + 200 * math.cos(a + 0.08), 256 + 200 * math.sin(a + 0.08))], fill=(220, 30, 40, 255))
d.ellipse((60, 60, 452, 452), outline=(230, 40, 50, 255), width=22)
ctext(d, (256, 262), "百", 230, (230, 40, 50, 255))
save(em, "kb9_emblem.png")

# ---------------------------------------------------------------- 組織図（黒塗り）
BLK = (8, 8, 14, 255)
def figure(d, cx, top, s, kind, col=BLK, eye=(255, 40, 40, 255)):
    """シルエット：cx=中心, top=頭のてっぺん, s=大きさ"""
    hr = 0.16 * s; hy = top + hr
    if kind == "boss":                                                 # マント＋かんむりの角
        d.polygon([(cx - 0.75 * s, top + 1.25 * s), (cx - 0.3 * s, hy + 0.2 * s), (cx + 0.3 * s, hy + 0.2 * s), (cx + 0.75 * s, top + 1.25 * s)], fill=col)
        for k in range(5):
            x = cx + (k - 2) * 0.07 * s; d.polygon([(x - 0.03 * s, hy - 0.6 * hr), (x, top - 0.18 * s - (0.06 * s if k == 2 else 0)), (x + 0.03 * s, hy - 0.6 * hr)], fill=col)
    if kind == "oni":
        for sx in (-1, 1): d.polygon([(cx + sx * 0.08 * s, hy - 0.8 * hr), (cx + sx * 0.2 * s, top - 0.2 * s), (cx + sx * 0.16 * s, hy - 0.3 * hr)], fill=col)
        d.polygon([(cx + 0.36 * s, top + 0.35 * s), (cx + 0.48 * s, top + 0.3 * s), (cx + 0.45 * s, top + 1.1 * s), (cx + 0.38 * s, top + 1.1 * s)], fill=col)  # こん棒
    if kind == "tengu":
        for sx in (-1, 1): d.polygon([(cx + sx * 0.15 * s, top + 0.45 * s), (cx + sx * 0.75 * s, top + 0.05 * s), (cx + sx * 0.6 * s, top + 0.5 * s), (cx + sx * 0.7 * s, top + 0.75 * s), (cx + sx * 0.2 * s, top + 0.85 * s)], fill=col)
        d.polygon([(cx + 0.05 * s, hy - 0.1 * hr), (cx + 0.36 * s, hy + 0.05 * s), (cx + 0.05 * s, hy + 0.35 * hr)], fill=col)     # 長い鼻
        d.rectangle([cx - 0.05 * s, top - 0.08 * s, cx + 0.05 * s, top + 0.02 * s], fill=col)
    if kind == "kyubi":
        for k in range(9):
            a = math.radians(-160 + k * 17.5)
            d.ellipse((cx + 0.5 * s * math.cos(a) - 0.12 * s, top + 0.75 * s + 0.5 * s * math.sin(a) - 0.12 * s,
                       cx + 0.5 * s * math.cos(a) + 0.12 * s, top + 0.75 * s + 0.5 * s * math.sin(a) + 0.12 * s), fill=col)
            d.line([(cx, top + 0.8 * s), (cx + 0.45 * s * math.cos(a), top + 0.75 * s + 0.45 * s * math.sin(a))], fill=col, width=int(0.1 * s))
        for sx in (-1, 1): d.polygon([(cx + sx * 0.05 * s, hy - 0.8 * hr), (cx + sx * 0.17 * s, top - 0.14 * s), (cx + sx * 0.16 * s, hy - 0.1 * hr)], fill=col)
    if kind == "yuki":
        d.polygon([(cx - 0.17 * s, hy), (cx + 0.17 * s, hy), (cx + 0.2 * s, top + 0.75 * s), (cx - 0.2 * s, top + 0.75 * s)], fill=col)  # 長い髪
    d.ellipse((cx - hr, top, cx + hr, top + 2 * hr), fill=col)                                            # 頭
    d.polygon([(cx - 0.08 * s, hy + hr * 0.7), (cx + 0.08 * s, hy + hr * 0.7), (cx + 0.32 * s, top + 0.5 * s), (cx + 0.36 * s, top + 1.25 * s),
               (cx - 0.36 * s, top + 1.25 * s), (cx - 0.32 * s, top + 0.5 * s)], fill=col)                   # 肩〜胴
    if eye:
        for sx in (-1, 1): d.polygon([(cx + sx * 0.03 * s, hy), (cx + sx * 0.1 * s, hy - 0.025 * s), (cx + sx * 0.09 * s, hy + 0.02 * s)], fill=eye)
OV = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
bg = Image.new("RGBA", (1080, 1920), (10, 6, 16, 225)); OV.alpha_composite(bg)
d = ImageDraw.Draw(OV)
ctext(d, (540, 140), "秘密結社", 56, (240, 240, 240, 255))
ctext(d, (540, 240), "百鬼夜行", 140, (230, 30, 45, 255), 8, (255, 255, 255, 255))
ctext(d, (540, 335), "ひゃっきやこう", 34, (200, 200, 200, 255))
# 首領
glow = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); dg = ImageDraw.Draw(glow)
dg.ellipse((340, 380, 740, 780), fill=(200, 20, 40, 150)); OV.alpha_composite(glow.filter(ImageFilter.GaussianBlur(50)))
d = ImageDraw.Draw(OV)
figure(d, 540, 420, 300, "boss")
d.rectangle([400, 760, 680, 820], fill=(150, 20, 30, 255)); ctext(d, (540, 790), "首領　？？？", 40, (255, 255, 255, 255))
# 四天王
d.line([(540, 820), (540, 860)], fill=(200, 200, 200, 255), width=6); d.line([(150, 860), (930, 860)], fill=(200, 200, 200, 255), width=6)
ctext(d, (540, 900), "四天王", 46, (255, 210, 60, 255), 3, (0, 0, 0, 255))
for k, (kind, name) in enumerate((("oni", "？？？"), ("tengu", "？？？"), ("yuki", "雪女"), ("kyubi", "？？？"))):
    cx = 150 + k * 260
    d.line([(cx, 860), (cx, 950)], fill=(200, 200, 200, 255), width=6)
    d.rectangle([cx - 115, 950, cx + 115, 1230], fill=(40, 34, 60, 255) if kind != "yuki" else (70, 90, 120, 255), outline=(200, 200, 200, 255), width=4)
    if kind == "yuki": figure(d, cx, 975, 190, "yuki", col=(235, 245, 255, 255), eye=(60, 140, 220, 255))
    else: figure(d, cx, 985, 190, kind, eye=(255, 220, 40, 255))
    d.rectangle([cx - 115, 1230, cx + 115, 1290], fill=(20, 20, 30, 255), outline=(200, 200, 200, 255), width=4)
    ctext(d, (cx, 1260), name if kind != "yuki" else "雪女（最弱）", 36 if kind != "yuki" else 30, (255, 255, 255, 255))
    if kind == "yuki":
        st = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
        ds.ellipse((10, 10, 210, 210), outline=(230, 30, 40, 255), width=12); ctext(ds, (110, 112), "撃破", 66, (230, 30, 40, 255))
        st = st.rotate(-15, resample=Image.BICUBIC); OV.alpha_composite(st, (cx - 110, 1000)); d = ImageDraw.Draw(OV)
# 末端
d.rectangle([60, 1320, 1020, 1530], fill=(30, 26, 40, 255), outline=(150, 150, 160, 255), width=4)
ctext(d, (540, 1360), "末端構成員（？）", 38, (200, 200, 200, 255))
for k, nm in enumerate(("のっぺらぼう？", "口裂け女？", "八尺様？", "人体模型？", "花子さん？", "ろくろ首？")):
    ctext(d, (220 + (k % 3) * 320, 1430 + (k // 3) * 60), nm, 36, (255, 255, 255, 255))
save(OV, "kb9_org.png", HERE)
print("ok")
