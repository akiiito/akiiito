"""
make_kb20_assets.py ― 第20話「当店に、終電はございません」（きさらぎ駅の駅員）
  駅員の顔（青白い・帽子の影・光る黄色い目／つかれた顔／ほっこり顔）、
  掲示カード「当店は 24時間営業／終電はございません」、自動ドアの外の駅のホーム（駅名標「きさらぎ」）、
  次の客のシルエット（白髪のおばあさん＋スピード線。正体は第21話で）
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
INK = (24, 26, 40, 255); GLOW = (255, 220, 60, 255); MOUTH = (90, 40, 60, 255)

def eki_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("glow", "line"), "talk": ("glow", "open"), "blink": ("glow_shut", "line"),
                   "creepy": ("glow", "grin"), "creepytalk": ("glow", "grinopen"),
                   "tired": ("tired", "down"), "tiredtalk": ("tired", "open"),
                   "warm": ("warm", "smile"), "warmtalk": ("warm", "open")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 160; cy = 390
        if eyes in ("glow", "glow_shut"):
            d.ellipse((cx - 80, cy - 70, cx + 80, cy + 70), fill=(20, 22, 40, 255))               # くぼんだ暗い目
            dg.ellipse((cx - 70, cy - 60, cx + 70, cy + 60), fill=(255, 210, 60, 160))
            if eyes == "glow": d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=GLOW)
            else: d.line((cx - 40, cy, cx + 40, cy), fill=GLOW, width=12)
        elif eyes == "tired":
            d.arc((cx - 70, cy - 20, cx + 70, cy + 60), 200, 340, fill=INK, width=11)             # まぶたが重い
            d.ellipse((cx - 22, cy + 8, cx + 22, cy + 40), fill=INK)
            d.arc((cx - 66, cy + 40, cx + 66, cy + 90), 20, 160, fill=(120, 110, 150, 255), width=9)   # くま
            d.line((cx - 80 * s, cy - 120, cx + 60 * s, cy - 95), fill=INK, width=12)              # こまり眉
        elif eyes == "warm":
            d.arc((cx - 70, cy - 10, cx + 70, cy + 80), 200, 340, fill=INK, width=13)
            dg.ellipse((cx - 85, cy + 90, cx + 85, cy + 150), fill=(255, 130, 140, 150))            # ほお
    my = 610
    if mouth == "line": d.line((450, my, 574, my), fill=INK, width=9)
    elif mouth == "open": d.ellipse((470, my - 26, 554, my + 34), fill=MOUTH, outline=INK, width=6)
    elif mouth == "grin": d.arc((370, my - 100, 654, my + 20), 20, 160, fill=INK, width=9)
    elif mouth == "grinopen": d.chord((390, my - 40, 634, my + 40), 0, 180, fill=(40, 10, 30, 255), outline=INK, width=7)
    elif mouth == "down": d.arc((460, my, 564, my + 46), 205, 335, fill=INK, width=9)
    elif mouth == "smile": d.arc((440, my - 40, 584, my + 30), 25, 155, fill=INK, width=10)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(18))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_eki_%s.png" % expr))
for e in ("base", "talk", "blink", "creepy", "creepytalk", "tired", "tiredtalk", "warm", "warmtalk"): eki_face(e)

# 掲示カード「当店は 24時間営業／終電はございません」
im = Image.new("RGBA", (600, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 599, 419), 24, fill=(252, 250, 240, 255), outline=(30, 150, 70, 255), width=14)
d.rectangle((14, 14, 585, 110), fill=(30, 150, 70, 255))
ctext(d, (300, 62), "当店は", 56, (255, 255, 255, 255))
ctext(d, (300, 200), "24時間営業", 86, (20, 20, 20, 255))
ctext(d, (300, 318), "終電はございません", 52, (200, 40, 40, 255))
ctext(d, (470, 388), "店長", 30, (60, 60, 60, 255))
im.save(os.path.join(A, "kb20_24h.png"))

# 自動ドアの外：夜の駅のホーム（横長。ドアの向こうの大きな板に貼る）
PW, PH = 2048, 1024
im = Image.new("RGBA", (PW, PH), (8, 10, 24, 255)); d = ImageDraw.Draw(im)
for y in range(0, 560):                                                                     # 夜空（下ほど少し赤い）
    c = (int(10 + 30 * y / 560), int(10 + 6 * y / 560), int(30 + 10 * y / 560), 255); d.line((0, y, PW, y), fill=c)
rnd = random.Random(20)
for _ in range(80): x, y = rnd.randrange(PW), rnd.randrange(480); d.point((x, y), fill=(200, 200, 230, 255))
d.rectangle((0, 560, PW, 640), fill=(30, 30, 40, 255))                                       # 線路のむこうの土手
for k in range(2):                                                                          # レール
    d.line((0, 680 + 40 * k, PW, 680 + 40 * k), fill=(120, 120, 130, 255), width=6)
d.rectangle((0, 640, PW, 760), fill=(20, 18, 24, 255))
d.rectangle((0, 760, PW, PH), fill=(90, 90, 96, 255))                                        # ホーム
d.rectangle((0, 760, PW, 784), fill=(230, 200, 40, 255))                                     # 黄色い線
for x in range(0, PW, 64): d.line((x, 800, x + 20, PH), fill=(80, 80, 86, 255), width=3)
for px in (300, 1750):                                                                      # 柱と灯り
    d.rectangle((px - 14, 200, px + 14, 760), fill=(60, 60, 70, 255))
    d.ellipse((px - 60, 170, px + 60, 230), fill=(255, 240, 200, 255))
glow = Image.new("RGBA", (PW, PH), (0, 0, 0, 0)); dg = ImageDraw.Draw(glow)
for px in (300, 1750): dg.ellipse((px - 260, 60, px + 260, 400), fill=(255, 230, 170, 70))
im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
d = ImageDraw.Draw(im)
d.rectangle((640, 300, 1408, 600), fill=(250, 250, 250, 255), outline=(40, 40, 40, 255), width=10)   # 駅名標
d.rectangle((640, 520, 1408, 560), fill=(40, 120, 60, 255))
ctext(d, (1024, 400), "きさらぎ", 150, (20, 20, 20, 255))
ctext(d, (1024, 490), "kisaragi", 44, (60, 60, 60, 255))
ctext(d, (760, 580), "← やみ", 30, (20, 20, 20, 255)); ctext(d, (1290, 580), "かたす →", 30, (20, 20, 20, 255))
d.rectangle((1012, 600, 1036, 760), fill=(60, 60, 70, 255))
im.save(os.path.join(A, "kb20_platform.png"))

# 次の客のシルエット（正体は第21話）：白髪のおばあさん（おだんご頭・前かがみで走る）＋スピード線
SW, SH = 800, 1200
im = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
rnd = random.Random(7)
for _ in range(40):                                                                         # スピード線（左へ流れる）
    y = rnd.randrange(250, 1150); x0 = rnd.randrange(0, 200); L = rnd.randrange(200, 520)
    d.line((x0, y, x0 + L, y), fill=(255, 255, 255, rnd.randrange(90, 200)), width=rnd.randrange(3, 9))
K = (10, 10, 16, 255)
d.ellipse((430, 170, 560, 300), fill=K)                                                      # 頭
d.ellipse((520, 130, 600, 210), fill=K)                                                      # おだんご
d.polygon([(420, 300), (600, 290), (660, 700), (360, 720)], fill=K)                          # 前かがみの体
d.polygon([(380, 330), (250, 520), (290, 540), (430, 380)], fill=K)                          # 振る腕（前）
d.polygon([(590, 330), (720, 480), (690, 510), (560, 390)], fill=K)                          # 振る腕（後ろ）
d.polygon([(400, 700), (260, 960), (310, 985), (470, 720)], fill=K)                          # 足（前に大きく）
d.polygon([(600, 690), (700, 960), (650, 990), (540, 720)], fill=K)                          # 足（後ろ）
d.ellipse((450, 215, 476, 241), fill=(255, 60, 60, 255))                                     # 赤く光る目（1つだけ見える）
gl = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse((430, 195, 496, 261), fill=(255, 60, 60, 160))
im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)))
a = im.split()[3].point(lambda v: 255 if v > 200 else 0)                                   # 白い後光（暗い夜でも形が見える）
halo = a.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(10))
glow2 = Image.new("RGBA", im.size, (255, 240, 220, 0)); glow2.putalpha(halo.point(lambda v: int(v * 0.85)))
out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(glow2); out.alpha_composite(im)
out.save(os.path.join(A, "kb20_next.png"))
print("ok")
