"""
make_kb13_assets.py ― 第13話「99万ポイントの客」（百鬼夜行の首領）
  首領の顔（赤い瞳）、ポイントカード（999,999pt／失効／新しいカード）、壁のデジタル時計（2:58／2:59／3:00／2:00）
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import s3_face as F
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
for e in F.COMBO: F.face(os.path.join(A, "face_boss_%s.png" % e), ((110, 0, 0), (255, 40, 40)), e, girl=False)

FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)

# ---- ポイントカード（1024x640）：表に大きく残高、右下に小さく「有効期限：本日」（見返すと最初から書いてある）
def card(pts, kind):
    im = Image.new("RGBA", (1024, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 1016, 632), 48, fill=(40, 150, 80, 255), outline=(250, 250, 250, 255), width=10)
    d.rectangle((8, 120, 1016, 200), fill=(250, 140, 40, 255))
    ctext(d, (512, 70), "深夜2時のコンビニ", 64, (255, 255, 255, 255))
    ctext(d, (512, 160), "ポイントカード", 52, (255, 255, 255, 255))
    ctext(d, (512, 350), pts, 150 if len(pts) < 10 else 128, (255, 255, 255, 255), 6, (20, 80, 40, 255))
    ctext(d, (512, 470), "pt", 70, (255, 240, 200, 255))
    if kind != "new":
        d.rounded_rectangle((560, 540, 1000, 610), 12, fill=(255, 255, 255, 255))
        ctext(d, (780, 575), "有効期限：本日 2:59", 40, (220, 30, 40, 255))
    else:
        ctext(d, (512, 575), "またのご来店を、お待ちしております", 40, (255, 255, 255, 255))
    if kind == "shikkou":
        st = Image.new("RGBA", (520, 300), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
        ds.rounded_rectangle((10, 10, 510, 290), 30, outline=(230, 20, 30, 255), width=22)
        ctext(ds, (260, 150), "失効", 190, (230, 20, 30, 255))
        st = st.rotate(14, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(st, (512 - st.width // 2, 330 - st.height // 2))
    return im
card("999,999", "front").save(os.path.join(A, "kb13_card_front.png"))
card("999,499", "shikkou").save(os.path.join(A, "kb13_card_shikkou.png"))
card("0", "new").save(os.path.join(A, "kb13_card_new.png"))

# ---- 壁のデジタル時計（512x200）：黒地に赤い7セグ風の数字
def clock(hm):
    im = Image.new("RGBA", (512, 200), (14, 14, 16, 255)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 511, 199), outline=(90, 90, 96, 255), width=8)
    ctext(d, (70, 100), "AM", 44, (255, 70, 60, 255))
    g = Image.new("RGBA", (512, 200), (0, 0, 0, 0)); dg = ImageDraw.Draw(g)
    ctext(dg, (300, 104), hm, 150, (255, 60, 50, 255))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(8))); im.alpha_composite(g)
    return im
for hm in ("2:58", "2:59", "3:00", "2:00"):
    clock(hm).save(os.path.join(A, "kb13_clock_%s.png" % hm.replace(":", "")))
print("ok")
