"""
make_kb6_assets.py ― 深夜コンビニ第6話「パーツの多い客」（人体模型）のテクスチャ
  工程「テクスチャ」で使う絵：商品ラベルのアトラス、床・天井タイル、筋肉、人体模型の顔、レジ袋、値札、ポスター（当店の物理法則）
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
rr = random.Random(6)


def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)


# ---------------------------------------------------------------- 商品ラベル（8x8 マス、1マス 128px）
CELL = 128
NAMES = ["カップめん", "しお", "しょうゆ", "みそ", "ポテチ", "うすしお", "コンソメ", "のりしお", "お茶", "緑茶", "麦茶", "コーラ",
         "サイダー", "牛乳", "プリン", "チョコ", "グミ", "ガム", "おにぎり", "パン", "カレー", "スープ", "ラムネ", "せんべい",
         "わさび", "からあげ", "やきそば", "うどん", "ジュース", "コーヒー", "水", "アイス"]
PAL = [(220, 50, 40), (30, 90, 190), (240, 190, 30), (30, 150, 80), (240, 240, 235), (230, 110, 30), (130, 60, 160), (40, 40, 45),
       (240, 130, 150), (60, 170, 200), (150, 90, 50), (200, 30, 90)]


def label(i):
    im = Image.new("RGB", (CELL, CELL)); d = ImageDraw.Draw(im)
    bg = PAL[i % len(PAL)]; ac = PAL[(i * 5 + 3) % len(PAL)]
    if ac == bg: ac = (250, 250, 250)
    d.rectangle([0, 0, CELL, CELL], fill=bg)
    k = i % 4
    if k == 0:   d.rectangle([0, 40, CELL, 86], fill=ac)
    elif k == 1: d.ellipse([18, 22, 110, 106], fill=ac)
    elif k == 2: d.polygon([(0, 0), (CELL, 0), (0, 90)], fill=ac)
    else:
        for j in range(0, CELL, 22): d.rectangle([j, 0, j + 10, CELL], fill=ac)
        d.rectangle([10, 42, 118, 86], fill=bg)
    nm = NAMES[i % len(NAMES)]; s = 30 if len(nm) <= 3 else (24 if len(nm) <= 4 else 19)
    tc = (255, 255, 255) if sum(bg) < 450 else (30, 30, 35)
    ctext(d, (64, 64), nm, s, tc, 3, (20, 20, 25) if tc[0] > 200 else (255, 255, 255))
    if i % 3 == 0:
        d.ellipse([88, 6, 122, 40], fill=(250, 230, 40)); ctext(d, (105, 23), "NEW", 11, (200, 30, 30))
    if i % 5 == 2: ctext(d, (64, 112), "¥%d" % (98 + (i * 37) % 300), 16, tc)
    # 縁の1px は平均色（箱の側面に使う）
    return im


atlas = Image.new("RGB", (CELL * 8, CELL * 8))
for i in range(64): atlas.paste(label(i), ((i % 8) * CELL, (i // 8) * CELL))
atlas.save(os.path.join(A, "kb6_atlas.png"))

# ---------------------------------------------------------------- 床（2x2 タイル＝1m 角）／天井
fl = Image.new("RGB", (512, 512), (196, 200, 204)); d = ImageDraw.Draw(fl)
for tx in range(2):
    for ty in range(2):
        v = rr.randint(-6, 6); c = (200 + v, 203 + v, 206 + v)
        d.rectangle([tx * 256 + 3, ty * 256 + 3, tx * 256 + 252, ty * 256 + 252], fill=c)
        for _ in range(140):
            x, y = tx * 256 + rr.randint(6, 248), ty * 256 + rr.randint(6, 248); g = rr.randint(150, 230)
            d.point((x, y), fill=(g, g, g + 4))
for k in (0, 256): d.rectangle([k, 0, k + 3, 512], fill=(150, 154, 158)); d.rectangle([0, k, 512, k + 3], fill=(150, 154, 158))
fl.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(A, "kb6_floor.png"))
ce = Image.new("RGB", (256, 256), (225, 226, 228)); d = ImageDraw.Draw(ce)
for _ in range(500):
    x, y = rr.randint(4, 251), rr.randint(4, 251); d.ellipse([x, y, x + 2, y + 2], fill=(190, 192, 196))
d.rectangle([0, 0, 255, 3], fill=(180, 182, 186)); d.rectangle([0, 0, 3, 255], fill=(180, 182, 186))
ce.save(os.path.join(A, "kb6_ceil.png"))

# ---------------------------------------------------------------- 筋肉（すじ模様）
mu = Image.new("RGB", (512, 512), (196, 52, 58)); d = ImageDraw.Draw(mu)
for k in range(90):
    x = rr.randint(-40, 552); w = rr.randint(3, 9); c = rr.choice([(160, 34, 44), (220, 80, 80), (178, 42, 50)])
    pts = [(x + 14 * math.sin(y / 70 + k), y) for y in range(-10, 530, 20)]
    d.line(pts, fill=c, width=w)
mu.filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(A, "kb6_muscle.png"))
# 内臓（つやのある表面のまだら）
for nm, base in (("heart", (205, 40, 55)), ("lung", (205, 105, 120)), ("liver", (130, 40, 40)), ("stomach", (230, 150, 120)), ("gut", (240, 175, 150)), ("brain", (240, 170, 180))):
    im = Image.new("RGB", (256, 256), base); d = ImageDraw.Draw(im)
    for _ in range(60):
        x, y, r = rr.randint(0, 256), rr.randint(0, 256), rr.randint(6, 22)
        c = tuple(max(0, min(255, v + rr.randint(-25, 18))) for v in base); d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    if nm == "brain":
        for _ in range(40):
            x, y = rr.randint(0, 256), rr.randint(0, 256)
            d.arc([x - 30, y - 18, x + 30, y + 18], rr.randint(0, 180), rr.randint(180, 360), fill=(200, 110, 125), width=4)
    if nm == "heart":
        for _ in range(8):
            x = rr.randint(0, 256); d.line([(x, 0), (x + rr.randint(-40, 40), 128), (x + rr.randint(-40, 40), 256)], fill=(60, 90, 190), width=4)
    im.filter(ImageFilter.GaussianBlur(2)).save(os.path.join(A, "kb6_%s.png" % nm))

# ---------------------------------------------------------------- 人体模型の顔（左半分＝筋肉側：まぶたのない目玉）
IRIS = ((40, 70, 120), (120, 170, 210))
def eyeball(d, cx, cy, look=(0, 0), big=1.0, spiral=False):
    d.ellipse([cx - 92 * big, cy - 92 * big, cx + 92 * big, cy + 92 * big], fill=(250, 246, 240, 255), outline=(150, 40, 45, 255), width=6)
    for k in range(7):                                                       # 血管
        a = k * 0.9 + 0.3; r0 = 60 * big
        pts = [(cx + math.cos(a + j * 0.08) * (92 - j * 6) * big, cy + math.sin(a + j * 0.08) * (92 - j * 6) * big) for j in range(6)]
        d.line(pts, fill=(220, 60, 70, 255), width=3)
    ix, iy = cx + look[0] * 30, cy + look[1] * 30
    if spiral:
        pts = [(ix + math.cos(a) * a * 5.5, iy + math.sin(a) * a * 5.5) for a in [j * 0.25 for j in range(60)]]
        d.line(pts, fill=(40, 30, 40, 255), width=7); return
    d.ellipse([ix - 46, iy - 46, ix + 46, iy + 46], fill=(70, 110, 160, 255))
    d.ellipse([ix - 20, iy - 20, ix + 20, iy + 20], fill=(15, 15, 20, 255))
    d.ellipse([ix - 34, iy - 34, ix - 12, iy - 12], fill=(255, 255, 255, 255))


def jface(expr):
    base = {"base": "base", "blink": "blink", "talk": "talk", "shock": "shock", "shocktalk": "shock", "smile": "smile", "smiletalk": "smiletalk",
            "dizzy": "base", "dizzytalk": "talk", "blush": "blush", "blushtalk": "blushtalk"}[expr]
    p = os.path.join(A, "_tmp_face.png"); F.face(p, IRIS, base, girl=False); im = Image.open(p); os.remove(p)
    px = im.load()
    for x in range(0, 520):                                                  # 左半分の目・眉・ほおを消す
        for y in range(150, 580):
            if x < 500: px[x, y] = (0, 0, 0, 0)
    d = ImageDraw.Draw(im)
    big = 1.18 if "shock" in expr else 1.0
    eyeball(d, 352, 380, (0.25, 0.1), big, spiral=expr.startswith("dizzy"))
    if expr.startswith("dizzy"):                                              # 右目もぐるぐる
        for x in range(560, 800):
            for y in range(180, 520): px[x, y] = (0, 0, 0, 0)
        pts = [(672 + math.cos(a) * a * 5.5, 380 + math.sin(a) * a * 5.5) for a in [j * 0.25 for j in range(60)]]
        d.line(pts, fill=(40, 30, 40, 255), width=7)
    # 口のまわり：左半分は歯がむき出し
    for k in range(5):
        x = 420 + k * 18; d.rectangle([x, 588, x + 15, 612], fill=(250, 248, 235, 255), outline=(150, 120, 110, 255), width=2)
    im.save(os.path.join(A, "face_jinzo_%s.png" % expr))


for e in ("base", "blink", "talk", "shock", "shocktalk", "smile", "smiletalk", "dizzy", "dizzytalk", "blush", "blushtalk"): jface(e)
# 心臓の顔（最後にドキッ♡と照れる）
for e in ("base", "blush"):
    im = Image.new("RGBA", (512, 384), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for cx in (190, 322):
        if e == "blush": d.arc([cx - 36, 150, cx + 36, 210], 200, 340, fill=(40, 20, 25, 255), width=10)
        else: d.ellipse([cx - 22, 150, cx + 22, 206], fill=(30, 20, 25, 255)); d.ellipse([cx - 12, 156, cx, 172], fill=(255, 255, 255, 255))
    if e == "blush":
        for cx in (150, 362): d.ellipse([cx - 40, 220, cx + 40, 252], fill=(255, 150, 170, 200))
    d.arc([226, 222, 286, 262], 20, 160, fill=(40, 20, 25, 255), width=8)
    im.save(os.path.join(A, "face_heart_%s.png" % e))

# ---------------------------------------------------------------- レジ袋の印刷・値札・バーコード画面・ポスター
bag = Image.new("RGBA", (512, 512), (246, 248, 250, 255)); d = ImageDraw.Draw(bag)
d.rectangle([0, 150, 512, 190], fill=(40, 150, 80, 255)); d.rectangle([0, 196, 512, 210], fill=(240, 120, 40, 255))
ctext(d, (256, 290), "ありがとう", 70, (40, 150, 80, 255)); ctext(d, (256, 370), "ございました", 60, (40, 150, 80, 255))
ctext(d, (256, 450), "深夜2時のコンビニ", 34, (240, 120, 40, 255))
bag.save(os.path.join(A, "kb6_bag.png"))

tag = Image.new("RGBA", (512, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(tag)
d.rounded_rectangle([8, 8, 504, 292], 30, fill=(255, 235, 60, 255), outline=(220, 40, 40, 255), width=14)
ctext(d, (256, 86), "人体模型（頭）", 44, (40, 30, 30, 255)); ctext(d, (256, 196), "¥198", 130, (220, 30, 30, 255), 4, (255, 255, 255, 255))
tag.save(os.path.join(A, "kb6_tag.png"))

scr = Image.new("RGB", (256, 180), (20, 60, 110)); d = ImageDraw.Draw(scr)
d.rectangle([0, 0, 256, 34], fill=(40, 160, 90)); ctext(d, (128, 17), "レジ 1", 22, (255, 255, 255))
ctext(d, (128, 82), "¥ 0", 50, (255, 255, 255)); ctext(d, (128, 148), "いらっしゃいませ", 22, (180, 220, 255))
scr.save(os.path.join(A, "kb6_regscr.png"))

po = Image.new("RGB", (600, 840), (255, 250, 235)); d = ImageDraw.Draw(po)
d.rectangle([0, 0, 600, 150], fill=(40, 150, 80)); ctext(d, (300, 78), "当店の物理法則", 64, (255, 255, 255), 4, (20, 80, 40))
for k, (a, b) in enumerate((("其の一", "落とし物は、3回はねる"), ("其の二", "レジ袋には、なんでも入る"), ("其の三", "値段がつくと、止まる"))):
    y = 230 + k * 190
    d.rounded_rectangle([30, y - 60, 570, y + 90], 24, fill=(255, 255, 255), outline=(240, 120, 40), width=8)
    ctext(d, (300, y - 12), a, 40, (240, 120, 40)); ctext(d, (300, y + 46), b, 40, (30, 30, 30))
ctext(d, (300, 800), "※深夜2時〜3時のみ有効", 30, (200, 40, 40))
po.save(os.path.join(A, "kb6_poster.png"))

st = Image.new("RGB", (512, 128), (40, 150, 80)); d = ImageDraw.Draw(st)
ctext(d, (256, 64), "中華まん", 64, (255, 255, 255), 4, (200, 40, 40))
st.save(os.path.join(A, "kb6_steam.png"))
print("ok")
