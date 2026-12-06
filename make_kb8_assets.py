"""
make_kb8_assets.py ― 深夜コンビニ第8話 出張編「のぼるコーヒー牛乳」（ろくろ首）のテクスチャ
  仲居（ろくろ首）の顔、たたみ、ふすま、らんま、障子、掛け軸、布団、コーヒー牛乳のラベル、障子の影（体と頭）
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
FM = "/usr/share/fonts/truetype/fonts-japanese-mincho.ttf"
FM = FM if os.path.exists(FM) else FN
font = lambda s, f=FN: ImageFont.truetype(f, s)
rr = random.Random(8)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm", f=FN):
    d.text(xy, s, font=font(size, f), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n): im.save(os.path.join(A, n))

# ---------------------------------------------------------------- 仲居（ろくろ首）の顔：むらさきの瞳
IRIS = ((60, 20, 80), (170, 90, 200))
for e in F.COMBO:
    F.face(os.path.join(A, "face_roku_%s.png" % e), IRIS, e, girl=True)

# ---------------------------------------------------------------- たたみ（1畳＝縦長。い草のすじ＋黒いふち）
tt = Image.new("RGB", (512, 1024), (196, 196, 130)); d = ImageDraw.Draw(tt)
for x in range(0, 512, 3):
    v = rr.randint(-10, 10); d.line([(x, 0), (x, 1024)], fill=(190 + v, 192 + v, 124 + v))
for y in range(0, 1024, 16): d.line([(0, y), (512, y)], fill=(176, 178, 112), width=1)
d.rectangle([0, 0, 511, 1023], outline=(40, 50, 40), width=22)
save(tt.filter(ImageFilter.GaussianBlur(0.6)), "kb8_tatami.png")
# ふすま（クリーム地に波と松の柄、引き手）
fs = Image.new("RGB", (512, 1024), (238, 228, 200)); d = ImageDraw.Draw(fs)
for k in range(9):
    y0 = 640 + k * 40
    for x in range(0, 512, 4): d.point((x, y0 + 12 * math.sin(x / 30 + k)), fill=(120, 150, 190))
    for x in range(0, 512, 2): d.line([(x, y0 + 12 * math.sin(x / 30 + k)), (x, y0 + 12 * math.sin(x / 30 + k) + 3)], fill=(130, 160, 200))
for cx, cy in ((150, 260), (360, 360)):
    d.line([(cx, cy + 150), (cx + 10, cy)], fill=(90, 70, 50), width=10)
    for a in range(-60, 61, 30): d.ellipse((cx - 70 + a, cy - 30 + abs(a) // 3, cx + 70 + a, cy + 20 + abs(a) // 3), fill=(70, 120, 80))
d.rectangle([0, 0, 511, 1023], outline=(60, 40, 30), width=14)
d.ellipse((430, 470, 480, 560), fill=(150, 120, 60), outline=(90, 70, 40), width=4)
save(fs, "kb8_fusuma.png")
# らんま（欄間：こげ茶の板に、すかし彫りの雲。すき間は真っ黒）
rm = Image.new("RGB", (1024, 256), (92, 60, 36)); d = ImageDraw.Draw(rm)
for k in range(7):
    cx = 80 + k * 145; cy = 128 + 30 * math.sin(k * 1.7)
    for j in range(4): d.ellipse((cx - 55 + j * 25, cy - 30 - (j % 2) * 15, cx + 5 + j * 25, cy + 25 - (j % 2) * 15), fill=(10, 8, 12))
for x in range(0, 1024, 7): d.line([(x, 0), (x, 256)], fill=(86 + rr.randint(-6, 6), 56, 34), width=1) if rr.random() < 0.3 else None
d.rectangle([0, 0, 1023, 255], outline=(60, 38, 22), width=16)
save(rm, "kb8_ranma.png")
# 障子（白い紙＋木の格子。うしろから月あかりで光る）
sj = Image.new("RGB", (512, 512), (236, 240, 252)); d = ImageDraw.Draw(sj)
for k in range(1, 4): d.line([(k * 128, 0), (k * 128, 512)], fill=(120, 90, 60), width=8)
for k in range(1, 6): d.line([(0, k * 85), (512, k * 85)], fill=(120, 90, 60), width=8)
d.rectangle([0, 0, 511, 511], outline=(100, 70, 45), width=16)
save(sj, "kb8_shoji.png")
# 掛け軸「湯」
kj = Image.new("RGB", (256, 768), (230, 222, 196)); d = ImageDraw.Draw(kj)
d.rectangle([0, 0, 255, 767], outline=(120, 70, 50), width=26); d.rectangle([0, 0, 255, 60], fill=(120, 70, 50)); d.rectangle([0, 708, 255, 767], fill=(120, 70, 50))
ctext(d, (128, 330), "湯", 190, (30, 30, 30), f=FM); d.ellipse((150, 520, 190, 560), fill=(200, 40, 40))
save(kj, "kb8_jiku.png")
# 布団（白地に紺の亀甲柄）
fu = Image.new("RGB", (512, 512), (246, 246, 250)); d = ImageDraw.Draw(fu)
for y in range(0, 512, 64):
    for x in range(0, 512, 64):
        ox = 32 if (y // 64) % 2 else 0; cx, cy = x + ox, y + 32
        d.polygon([(cx + 18 * math.cos(a), cy + 18 * math.sin(a)) for a in [k * math.pi / 3 for k in range(6)]], outline=(60, 80, 150), width=3)
save(fu, "kb8_futon.png")
# コーヒー牛乳のラベル（びんの胴に巻く）
lb = Image.new("RGB", (512, 256), (150, 95, 55)); d = ImageDraw.Draw(lb)
d.rectangle([0, 60, 512, 196], fill=(250, 244, 226))
ctext(d, (256, 128), "コーヒー牛乳", 70, (120, 60, 30))
save(lb, "kb8_label.png")
# 障子の影（体：まとめ髪の着物の女性の上半身／頭：まとめ髪の頭だけ）
sh = Image.new("RGBA", (512, 1024), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
c = (20, 24, 50, 235)
d.polygon([(110, 1024), (150, 560), (200, 470), (312, 470), (362, 560), (402, 1024)], fill=c)   # 肩から下（着物）
d.rectangle([236, 400, 276, 480], fill=c)                                                        # 首の付け根
save(sh, "kb8_sil_body.png")
hd = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(hd)
d.ellipse((58, 70, 198, 230), fill=c); d.ellipse((90, 20, 170, 100), fill=c); d.rectangle([108, 220, 148, 256], fill=c)
save(hd, "kb8_sil_head.png")
print("ok")
