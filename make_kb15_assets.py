"""
make_kb15_assets.py ― 第15話「店長は、不在です」（株式会社丑三ツ 営業部長・宵闇）
  営業部長の顔（影の顔に青い目・白い歯のにやり口）、名刺、買収契約書、アルバイト応募用紙（採用の判あり／なし）、
  時計（2:30）、丑三ツの組織図（第15話のあと）
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
BLUE = (90, 200, 255, 255)
def bucho_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"grin": ("slit", "grin"), "grintalk": ("slit", "open"), "blink": ("shut", "grin"), "tired": ("droop", "flat"),
                   "tiredtalk": ("droop", "open"), "cry": ("cry", "wave"), "crytalk": ("cry", "open"), "smile": ("happy", "grin"),
                   "smiletalk": ("happy", "open"), "shock": ("round", "o")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 150; cy = 360
        if eyes == "slit":
            pts = [(cx - 85, cy + 10 * s * 0), (cx, cy - 30), (cx + 85, cy), (cx, cy + 22)]
            if s < 0: pts = [(cx - 85, cy), (cx, cy - 22), (cx + 85, cy - 10), (cx, cy + 22)]
            dg.polygon(pts, fill=BLUE); d.polygon(pts, fill=BLUE)
        elif eyes == "round":
            dg.ellipse((cx - 55, cy - 55, cx + 55, cy + 55), fill=BLUE); d.ellipse((cx - 55, cy - 55, cx + 55, cy + 55), fill=BLUE)
            d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(10, 20, 40, 255))
        elif eyes == "shut": d.line((cx - 80, cy, cx + 80, cy), fill=BLUE, width=14)
        elif eyes == "droop":
            d.polygon([(cx - 80, cy - 5), (cx + 80, cy - 5), (cx + 60, cy + 18), (cx - 60, cy + 18)], fill=BLUE)
            d.line((cx - 90, cy - 30 - 18 * s * -1, cx + 90, cy - 30 + 18 * s * -1), fill=(60, 140, 200, 255), width=10)
        elif eyes == "cry":
            d.line((cx - 70, cy - 30, cx + 10 * s, cy), fill=BLUE, width=16); d.line((cx + 70, cy - 30, cx - 10 * s, cy), fill=BLUE, width=16)
            if True: d.line((cx - 70 * s, cy - 30, cx, cy), fill=BLUE, width=16)
            for k in range(3): d.ellipse((cx - 14, cy + 40 + 60 * k, cx + 14, cy + 80 + 60 * k), fill=(140, 220, 255, 230))
        elif eyes == "happy":
            d.arc((cx - 80, cy - 40, cx + 80, cy + 70), 200, 340, fill=BLUE, width=16); dg.arc((cx - 80, cy - 40, cx + 80, cy + 70), 200, 340, fill=BLUE, width=16)
    my = 560
    if mouth == "grin":
        d.chord((300, my - 70, 724, my + 70), 0, 180, fill=(245, 245, 250, 255))
        for x in range(340, 700, 40): d.line((x, my, x, my + 60), fill=(30, 30, 40, 255), width=5)
    elif mouth == "open":
        d.ellipse((380, my - 50, 644, my + 90), fill=(245, 245, 250, 255)); d.ellipse((410, my - 25, 614, my + 70), fill=(20, 10, 20, 255))
    elif mouth == "flat": d.line((400, my + 20, 624, my + 20), fill=(220, 220, 230, 255), width=14)
    elif mouth == "wave": d.line([(380, my + 20), (440, my), (500, my + 20), (560, my), (620, my + 20), (660, my)], fill=(220, 220, 230, 255), width=14)
    elif mouth == "o": d.ellipse((470, my - 20, 554, my + 70), fill=(245, 245, 250, 255))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_bucho_%s.png" % expr))
for e in ("grin", "grintalk", "blink", "tired", "tiredtalk", "cry", "crytalk", "smile", "smiletalk", "shock"): bucho_face(e)

def paper(w, h, path, draw):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), fill=(250, 248, 240, 255), outline=(120, 110, 100, 255), width=6); draw(d, im); im.save(path)
# 名刺
def meishi(d, im):
    ctext(d, (300, 60), "株式会社 丑三ツ", 44, (30, 50, 110, 255))
    ctext(d, (300, 150), "営業部長", 40, (40, 40, 40, 255)); ctext(d, (300, 230), "宵闇", 96, (10, 10, 10, 255))
    ctext(d, (300, 320), "本社：丑三ツ町", 30, (90, 90, 90, 255))
paper(600, 360, os.path.join(A, "kb15_meishi.png"), meishi)
# 買収契約書
def keiyaku(d, im):
    ctext(d, (400, 90), "買収契約書", 96, (20, 20, 20, 255))
    ctext(d, (400, 230), "貴店を", 52, (20, 20, 20, 255))
    ctext(d, (400, 340), "金 壱億円", 110, (200, 20, 30, 255))
    ctext(d, (400, 450), "にて買い取ります", 52, (20, 20, 20, 255))
    d.rectangle((120, 560, 680, 680), outline=(20, 20, 20, 255), width=5); ctext(d, (180, 620), "署名", 40, (20, 20, 20, 255))
    ctext(d, (400, 760), "株式会社 丑三ツ", 46, (30, 50, 110, 255))
    d.ellipse((560, 700, 700, 840), outline=(200, 20, 30, 255), width=8); ctext(d, (630, 770), "丑三", 44, (200, 20, 30, 255))
paper(800, 900, os.path.join(A, "kb15_keiyaku.png"), keiyaku)
# アルバイト応募用紙（署名あり・採用の判）
def oubo(signed, stamped):
    def f(d, im):
        ctext(d, (400, 90), "アルバイト応募用紙", 74, (20, 20, 20, 255))
        ctext(d, (400, 200), "深夜2時のコンビニ", 46, (30, 110, 60, 255))
        ctext(d, (400, 320), "深夜スタッフ　時給1200円", 50, (200, 20, 30, 255))
        d.rectangle((100, 430, 700, 560), outline=(20, 20, 20, 255), width=5); ctext(d, (160, 495), "氏名", 40, (20, 20, 20, 255))
        if signed: ctext(d, (450, 495), "宵闇", 84, (20, 20, 70, 255))
        ctext(d, (400, 640), "前職：", 40, (20, 20, 20, 255), anchor="rm"); 
        if signed: ctext(d, (410, 640), "丑三ツ 営業部長", 40, (20, 20, 70, 255), anchor="lm")
        if stamped:
            st = Image.new("RGBA", (420, 240), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
            ds.rounded_rectangle((10, 10, 410, 230), 30, outline=(220, 20, 30, 255), width=20); ctext(ds, (210, 120), "採用", 160, (220, 20, 30, 255))
            st = st.rotate(12, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (400 - st.width // 2, 740 - st.height // 2))
    return f
for nm, a, b in (("blank", False, False), ("signed", True, False), ("saiyou", True, True)):
    paper(800, 900, os.path.join(A, "kb15_oubo_%s.png" % nm), oubo(a, b))
# 時計 2:30
def clock(hm):
    im = Image.new("RGBA", (512, 200), (14, 14, 16, 255)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 511, 199), outline=(90, 90, 96, 255), width=8); ctext(d, (70, 100), "AM", 44, (255, 70, 60, 255))
    g = Image.new("RGBA", (512, 200), (0, 0, 0, 0)); dg = ImageDraw.Draw(g); ctext(dg, (300, 104), hm, 150, (255, 60, 50, 255))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(8))); im.alpha_composite(g); return im
clock("2:30").save(os.path.join(A, "kb13_clock_230.png"))
print("ok")
