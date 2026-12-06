"""
make_kb7_assets.py ― 深夜コンビニ第7話 出張編「消えるトイレットペーパー」（トイレの花子さん）のテクスチャ
  花子の顔、トイレットペーパー、包装、切れはし（赤いクレヨンの「3」）、学校トイレのタイル・ドア・表示、窓の月、段ボール「定期便」、特売POP
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
rr = random.Random(7)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n): im.save(os.path.join(A, n))

# ---------------------------------------------------------------- 花子の顔（黒目がちで赤い瞳）
IRIS = ((70, 8, 18), (200, 40, 60))
for e in F.COMBO:
    F.face(os.path.join(A, "face_hanako_%s.png" % e), IRIS, e, girl=True)

# ---------------------------------------------------------------- トイレットペーパー（側面：白地にうすい花のエンボス）
tp = Image.new("RGB", (512, 256), (250, 250, 248)); d = ImageDraw.Draw(tp)
for y in range(0, 256, 32):
    for x in range(0, 512, 32):
        ox = 16 if (y // 32) % 2 else 0
        cx, cy = x + ox, y + 16
        for k in range(5):
            a = k * 2 * math.pi / 5; d.ellipse((cx + 6 * math.cos(a) - 3, cy + 6 * math.sin(a) - 3, cx + 6 * math.cos(a) + 3, cy + 6 * math.sin(a) + 3), fill=(232, 236, 244))
d.line([(0, 3), (512, 3)], fill=(225, 228, 232), width=3); d.line([(0, 252), (512, 252)], fill=(225, 228, 232), width=3)
save(tp, "kb7_tp.png")
# 12ロールの包装
pk = Image.new("RGB", (512, 512), (246, 248, 252)); d = ImageDraw.Draw(pk)
d.rectangle([0, 150, 512, 360], fill=(70, 140, 225))
for k in range(9): d.ellipse((20 + k * 56, 60, 60 + k * 56, 100), fill=(255, 190, 210))
ctext(d, (256, 215), "やわらか", 74, (255, 255, 255), 4, (30, 80, 160)); ctext(d, (256, 305), "12ロール ダブル", 46, (255, 255, 160))
ctext(d, (256, 430), "深夜2時のコンビニ", 34, (70, 140, 225))
save(pk, "kb7_pack.png")
# 紙の切れはし（ギザギザのふち＋赤いクレヨンの「3」）
sc = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(sc)
pts = []
for k in range(40):
    a = k * 2 * math.pi / 40; r = 105 + rr.uniform(-12, 8); pts.append((128 + r * math.cos(a) * 1.0, 128 + r * math.sin(a) * 0.8))
d.polygon(pts, fill=(250, 250, 246, 255))
lay = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
ctext(dl, (128, 132), "3", 150, (215, 30, 35, 255))
lay = lay.filter(ImageFilter.GaussianBlur(0.6))
px = lay.load()
for y in range(256):                                                         # クレヨンのかすれ
    for x in range(256):
        if px[x, y][3] > 0 and rr.random() < 0.18: px[x, y] = (0, 0, 0, 0)
sc = Image.alpha_composite(sc, lay); save(sc, "kb7_scrap3.png")
blank = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); ImageDraw.Draw(blank).polygon(pts, fill=(250, 250, 246, 255)); save(blank, "kb7_scrap.png")

# ---------------------------------------------------------------- 学校トイレ：壁タイル（古い水色）、床（白黒の市松）、ドア、表示
wt = Image.new("RGB", (512, 512), (120, 130, 132)); d = ImageDraw.Draw(wt)
for ty in range(8):
    for tx in range(8):
        v = rr.randint(-8, 8); c = (176 + v, 212 + v, 214 + v)
        d.rectangle([tx * 64 + 2, ty * 64 + 2, tx * 64 + 61, ty * 64 + 61], fill=c)
        if rr.random() < 0.08: d.line([(tx * 64 + rr.randint(5, 55), ty * 64 + 4), (tx * 64 + rr.randint(5, 55), ty * 64 + 60)], fill=(140, 160, 160), width=1)
save(wt, "kb7_wall.png")
ft = Image.new("RGB", (512, 512)); d = ImageDraw.Draw(ft)
for ty in range(4):
    for tx in range(4):
        v = rr.randint(-6, 6); c = (215 + v, 214 + v, 208 + v) if (tx + ty) % 2 == 0 else (70 + v, 74 + v, 82 + v)
        d.rectangle([tx * 128, ty * 128, tx * 128 + 127, ty * 128 + 127], fill=c)
d2 = ImageDraw.Draw(ft)
for _ in range(60):
    x, y = rr.randint(0, 511), rr.randint(0, 511); d2.ellipse((x, y, x + rr.randint(3, 14), y + rr.randint(2, 8)), fill=(150, 150, 140))
save(ft.filter(ImageFilter.GaussianBlur(0.5)), "kb7_floor.png")
for n, num in (("kb7_door1.png", "1"), ("kb7_door2.png", "2"), ("kb7_door3.png", "3")):
    dr = Image.new("RGB", (256, 512), (232, 150, 160)); d = ImageDraw.Draw(dr)
    d.rectangle([0, 0, 255, 511], outline=(200, 120, 130), width=8)
    d.rectangle([88, 70, 168, 150], fill=(250, 250, 250), outline=(150, 150, 150), width=3); ctext(d, (128, 112), num, 60, (40, 40, 40))
    d.rectangle([200, 260, 226, 300], fill=(150, 150, 160))                    # 鍵
    if num == "3":
        for k in range(6): d.line([(rr.randint(20, 230), rr.randint(180, 480)), (rr.randint(20, 230), rr.randint(180, 480))], fill=(205, 125, 135), width=2)
    save(dr, n)
sg = Image.new("RGB", (512, 256), (250, 250, 250)); d = ImageDraw.Draw(sg)
d.rectangle([0, 0, 511, 255], outline=(60, 60, 60), width=8)
d.ellipse((70, 40, 130, 100), fill=(220, 40, 50)); d.polygon([(100, 100), (50, 220), (150, 220)], fill=(220, 40, 50))
ctext(d, (330, 128), "女子トイレ", 64, (40, 40, 40)); save(sg, "kb7_sign.png")
# 窓の外：夜空と月
ms = Image.new("RGB", (512, 512), (16, 22, 50)); d = ImageDraw.Draw(ms)
for y in range(512): d.line([(0, y), (512, y)], fill=(int(16 + 20 * y / 512), int(22 + 26 * y / 512), int(50 + 40 * y / 512)))
for _ in range(80):
    x, y = rr.randint(0, 511), rr.randint(0, 380); r = rr.choice([1, 1, 2]); d.ellipse((x, y, x + r, y + r), fill=(230, 235, 255))
d.ellipse((300, 70, 420, 190), fill=(255, 248, 215)); d.ellipse((330, 70, 440, 175), fill=(16, 22, 50)) if False else None
d.rectangle([0, 400, 512, 512], fill=(12, 14, 28))
for k in range(6): d.rectangle([k * 90 + 10, 380 - rr.randint(0, 60), k * 90 + 80, 512], fill=(20, 22, 40))
save(ms, "kb7_moon.png")
# ---------------------------------------------------------------- 段ボール「定期便」と特売POP
bx = Image.new("RGB", (512, 512), (196, 150, 98)); d = ImageDraw.Draw(bx)
for _ in range(400):
    x, y = rr.randint(0, 511), rr.randint(0, 511); d.point((x, y), fill=(180, 136, 88))
d.rectangle([0, 236, 512, 276], fill=(210, 175, 120))                         # ガムテープ
ctext(d, (256, 120), "定期便", 110, (40, 60, 130), 0)
ctext(d, (256, 340), "トイレットペーパー", 52, (40, 60, 130)); ctext(d, (256, 410), "毎週おとどけ", 46, (200, 40, 40))
d.rectangle([20, 20, 492, 492], outline=(150, 110, 70), width=6)
save(bx, "kb7_box.png")
pp = Image.new("RGB", (512, 320), (255, 230, 40)); d = ImageDraw.Draw(pp)
d.rectangle([0, 0, 511, 319], outline=(220, 30, 30), width=14)
ctext(d, (256, 80), "特売", 96, (220, 30, 30), 4, (255, 255, 255)); ctext(d, (256, 190), "12ロール", 56, (30, 30, 30)); ctext(d, (256, 265), "¥398", 70, (220, 30, 30))
save(pp, "kb7_pop.png")
print("ok")
# 契約書
ct = Image.new("RGB", (420, 600), (252, 252, 248)); d = ImageDraw.Draw(ct)
ctext(d, (210, 60), "定期配送", 54, (30, 30, 30)); ctext(d, (210, 118), "契約書", 54, (30, 30, 30))
for k in range(9): d.line([(40, 190 + k * 32), (380, 190 + k * 32)], fill=(190, 190, 190), width=2)
ctext(d, (210, 210), "トイレットペーパー 12ロール", 24, (40, 40, 40)); ctext(d, (210, 242), "毎週 おとどけ", 24, (40, 40, 40))
ctext(d, (210, 274), "おとどけ先：3階 女子トイレ 3番目", 20, (40, 40, 40))
d.ellipse((260, 440, 380, 560), outline=(220, 30, 30), width=8); ctext(d, (320, 500), "経費", 40, (220, 30, 30))
save(ct, "kb7_contract.png")
print("ok2")
