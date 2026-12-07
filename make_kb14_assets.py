"""
make_kb14_assets.py ― 第14話「見れば、わかるだろう」（のっぺらぼう）
  顔なし（のっぺらぼう／顔をとられた新人）、マニュアル（其の四）、返品シール、マスク（自分で描いたにっこり顔）、
  組織図（第14話のあと：のっぺらぼう来店済＋次の客の投票）
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768

# ---- 顔なし：うっすら鼻すじの影だけ（つるんとした卵の顔）
def blank(path, sweat=False):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse((492, 380, 532, 520), fill=(120, 80, 70, 40))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    if sweat:
        d2 = ImageDraw.Draw(im)
        for x, y, s in ((250, 300, 1.0), (780, 260, 1.2), (820, 420, 0.8)):
            d2.polygon([(x, y - 46 * s), (x - 22 * s, y + 6 * s), (x + 22 * s, y + 6 * s)], fill=(150, 210, 255, 255))
            d2.ellipse((x - 22 * s, y - 16 * s, x + 22 * s, y + 28 * s), fill=(150, 210, 255, 255), outline=(40, 90, 160, 255), width=4)
        for k in range(3):                                            # あせりの線
            d2.line((170 + 30 * k, 520, 150 + 30 * k, 600), fill=(60, 60, 140, 200), width=8)
    im.save(path)
blank(os.path.join(A, "face_nopp_blank.png")); blank(os.path.join(A, "face_nopp_sweat.png"), True)

# ---- マニュアル（表紙）
im = Image.new("RGBA", (640, 880), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((6, 6, 634, 874), 24, fill=(30, 110, 60, 255), outline=(240, 240, 240, 255), width=10)
d.rectangle((6, 150, 634, 250), fill=(250, 140, 40, 255))
ctext(d, (320, 80), "深夜2時のコンビニ", 52, (255, 255, 255, 255))
ctext(d, (320, 200), "異形接客マニュアル", 60, (255, 255, 255, 255))
d.rounded_rectangle((50, 320, 590, 800), 20, fill=(250, 248, 240, 255))
ctext(d, (320, 400), "其の四", 96, (200, 30, 40, 255))
for k, s in enumerate(("顔のない客に、", "顔を", "見せては", "いけない")):
    ctext(d, (320, 520 + 72 * k), s, 62, (30, 30, 30, 255))
im.save(os.path.join(A, "kb14_manual.png"))

# ---- 返品シール（おでこに貼る）
im = Image.new("RGBA", (512, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((8, 8, 504, 292), 40, fill=(255, 230, 40, 255), outline=(220, 30, 40, 255), width=14)
ctext(d, (256, 150), "返品", 160, (220, 30, 40, 255))
im.save(os.path.join(A, "kb14_henpin.png"))

# ---- マスク（白い不織布に、マジックで描いたにっこり顔）
im = Image.new("RGBA", (800, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((20, 20, 780, 500), 120, fill=(250, 250, 252, 255), outline=(200, 205, 215, 255), width=8)
for y in (150, 260, 370): d.line((60, y, 740, y), fill=(225, 228, 235, 255), width=6)
for cx in (250, 550):
    d.arc((cx - 80, 110, cx + 80, 260), 200, 340, fill=(20, 20, 20, 255), width=22)
d.arc((250, 200, 550, 430), 20, 160, fill=(20, 20, 20, 255), width=24)
d.ellipse((120, 270, 210, 330), fill=(255, 150, 160, 200)); d.ellipse((590, 270, 680, 330), fill=(255, 150, 160, 200))
im.save(os.path.join(A, "kb14_mask.png"))

# ---- 組織図（第14話のあと）：kb13_org.png に、のっぺらぼう＝来店済 と 次の客の投票
im = Image.open(os.path.join(HERE, "kb13_org.png")).convert("RGBA"); d = ImageDraw.Draw(im)
d.rectangle((0, 1560, 1080, 1920), fill=(10, 8, 14, 255))
def stamp(cx, cy, txt, col, w=220, h=86, rot=-10, fs=52):
    st = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
    ds.rounded_rectangle((4, 4, w - 4, h - 4), 14, outline=col, width=8); ctext(ds, (w // 2, h // 2), txt, fs, col)
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (cx - st.width // 2, cy - st.height // 2))
d.line((95, 1430, 335, 1430), fill=(230, 30, 40, 255), width=6)
stamp(300, 1385, "来店済", (255, 60, 60, 255), 170, 66, -10, 38)
for (cx, cy), k in (((537, 1430), "A"), ((860, 1430), "B"), ((215, 1490), "C")):
    pass
# 投票（A 口裂け女／B 八尺様／C 人体模型）
d.rounded_rectangle((40, 1580, 1040, 1880), 28, fill=(40, 20, 30, 255), outline=(255, 220, 60, 255), width=6)
ctext(d, (540, 1640), "次に来る客、決めて", 60, (255, 220, 60, 255))
for k, (lab, nm) in enumerate((("A", "口裂け女"), ("B", "八尺様"), ("C", "人体模型"))):
    x = 80 + 315 * k
    d.ellipse((x, 1702, x + 76, 1778), fill=(255, 220, 60, 255)); ctext(d, (x + 38, 1740), lab, 52, (40, 20, 30, 255))
    ctext(d, (x + 90, 1740), nm, 46, (255, 255, 255, 255), anchor="lm")
ctext(d, (540, 1830), "コメントで、いちばん多い客が来店します", 38, (230, 230, 230, 255))
im.convert("RGB").save(os.path.join(HERE, "kb14_org.png"))
print("ok")

# ---- レイ：目を閉じたまま話す顔（blink の目 ＋ coldtalk の口）
for mouth_src, nm in (("coldtalk", "closedtalk"), ("cold", "closed")):
    up = Image.open(os.path.join(A, "face_toki_blink.png")).convert("RGBA"); lo = Image.open(os.path.join(A, "face_toki_%s.png" % mouth_src)).convert("RGBA")
    up.paste(lo.crop((0, 530, 1024, 768)), (0, 530)); up.save(os.path.join(A, "face_toki_%s.png" % nm))
print("ok2")

# ---- 冒頭用：第13話のあとの組織図から「次は、だれが来る？」を消したもの（字幕と重ねない）
im = Image.open(os.path.join(HERE, "kb13_org.png")).convert("RGB"); ImageDraw.Draw(im).rectangle((0, 1560, 1080, 1920), fill=(10, 8, 14))
im.save(os.path.join(HERE, "kb14_org_open.png")); print("ok3")
