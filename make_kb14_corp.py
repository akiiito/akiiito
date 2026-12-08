"""
make_kb14_corp.py ― 新しい敵の組織「株式会社 丑三ツ（うしみつ）」の組織図（第14話〜）
  百鬼夜行（首領が店を買おうとして失敗）のあと、店の買収をねらう異形の会社。本社はとなり町「丑三ツ町」。
  kb14_corp_open.png：冒頭（営業部のっぺらぼうが今夜の客）／kb14_corp_end.png：最後（返品済・次は営業部長・社長の正体は？）
"""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def person(d, cx, top, h, col, eye=None, tie=None, hat=None, horns=None, egg=False):
    """シルエット：頭（円）＋スーツの胴（台形）"""
    r = h * 0.16; hy = top + r
    w = h * 0.36
    d.polygon([(cx - w * 0.55, hy + r * 1.15), (cx + w * 0.55, hy + r * 1.15), (cx + w, top + h), (cx - w, top + h)], fill=col)
    if tie: d.polygon([(cx, hy + r * 1.2), (cx - h * 0.03, hy + r * 1.6), (cx, top + h * 0.75), (cx + h * 0.03, hy + r * 1.6)], fill=tie)
    d.ellipse((cx - r, top, cx + r, top + 2 * r), fill=(245, 238, 228, 255) if egg else col)
    if hat: d.rectangle((cx - r * 1.1, top - r * 1.1, cx + r * 1.1, top + r * 0.2), fill=col); d.rectangle((cx - r * 1.6, top + r * 0.1, cx + r * 1.6, top + r * 0.35), fill=col)
    if horns:
        for s in (-1, 1): d.polygon([(cx + s * r * 0.5, top + r * 0.3), (cx + s * r * 1.2, top - r * 0.9), (cx + s * r * 0.9, top + r * 0.5)], fill=horns)
    if eye:
        for s in (-1, 1): d.polygon([(cx + s * r * 0.25, hy - r * 0.05), (cx + s * r * 0.65, hy - r * 0.25), (cx + s * r * 0.6, hy + r * 0.12)], fill=eye)
    if egg:
        for s in (-1, 1): d.line((cx + s * r * 0.75, top + r * 0.25, cx + s * r * 0.95, top + r * 0.7), fill=(20, 20, 24, 255), width=6)
        d.chord((cx - r, top - r * 0.15, cx + r, top + r * 1.0), 180, 360, fill=(20, 20, 24, 255))   # 七三の黒髪

def chart(end, stage=14):
    im = Image.new("RGBA", (1080, 1920), (8, 10, 16, 255)); d = ImageDraw.Draw(im)
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(g)
    dg.ellipse((240, 300, 840, 900), fill=(40, 120, 200, 150)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(im)
    if stage < 16: ctext(d, (540, 70), "新たな組織", 46, (120, 200, 255, 255))   # 第16話からは上の字幕のために空ける
    ctext(d, (540, 170), "株式会社 丑三ツ", 104, (255, 255, 255, 255), 6, (30, 60, 140, 255))
    ctext(d, (540, 258), "うしみつ　―深夜のコンビニ、買収します―", 34, (190, 200, 220, 255))
    ctext(d, (540, 312), "本社：丑三ツ町（となり町）", 34, (255, 210, 80, 255))
    # 社長
    person(d, 540, 380, 380, (4, 4, 8, 255), eye=(80, 180, 255, 255), tie=(40, 60, 120, 255))
    d.rectangle((370, 770, 710, 830), fill=(30, 50, 110, 255)); ctext(d, (540, 800), "社長　？？？", 44, (255, 255, 255, 255))
    d.line((540, 830, 540, 880), fill=(200, 200, 210, 255), width=6); d.line((180, 880, 900, 880), fill=(200, 200, 210, 255), width=6)
    heads = [("営業部長", dict(hat=True)), ("経理部長", dict(horns=(4, 4, 8, 255))), ("人事部長", dict())]
    for k, (nm, kw) in enumerate(heads):
        cx = 180 + 360 * k
        d.line((cx, 880, cx, 920), fill=(200, 200, 210, 255), width=6)
        d.rounded_rectangle((cx - 150, 920, cx + 150, 1240), 16, fill=(24, 30, 48, 255), outline=(150, 160, 190, 255), width=4)
        person(d, cx, 950, 220, (2, 2, 6, 255), eye=(80, 180, 255, 255), tie=(40, 60, 120, 255), **kw)
        d.rectangle((cx - 150, 1180, cx + 150, 1240), fill=(12, 14, 24, 255)); ctext(d, (cx, 1210), nm + "　？", 36, (255, 255, 255, 255))
    # 営業部の平社員：のっぺらぼう（明らか）
    d.line((180, 1240, 180, 1300), fill=(200, 200, 210, 255), width=6)
    d.rounded_rectangle((40, 1300, 320, 1620), 16, fill=(60, 64, 76, 255), outline=(255, 255, 255, 255), width=5)
    person(d, 180, 1330, 220, (82, 86, 96, 255), tie=(200, 30, 40, 255), egg=True)
    d.rectangle((40, 1560, 320, 1620), fill=(12, 14, 24, 255)); ctext(d, (180, 1590), "営業　のっぺらぼう", 32, (255, 255, 255, 255))
    for k, (cx, nm) in enumerate(((540, "経理部"), (900, "人事部"))):
        d.line((cx, 1240, cx, 1300), fill=(120, 120, 130, 255), width=4)
        d.rounded_rectangle((cx - 140, 1300, cx + 140, 1420), 16, outline=(110, 115, 130, 255), width=4)
        ctext(d, (cx, 1340), nm + "員", 34, (170, 175, 190, 255)); ctext(d, (cx, 1385), "？？？", 34, (170, 175, 190, 255))
    if end:
        st = Image.new("RGBA", (300, 120), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
        ds.rounded_rectangle((6, 6, 294, 114), 16, outline=(240, 40, 50, 255), width=10); ctext(ds, (150, 60), "返品済", 66, (240, 40, 50, 255))
        st = st.rotate(-12, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (180 - st.width // 2, 1440 - st.height // 2))
        d = ImageDraw.Draw(im)
        if stage == 14:
            d.rounded_rectangle((25, 905, 335, 1255), 20, outline=(255, 220, 60, 255), width=8)
            ctext(d, (180, 1280), "次に来店", 36, (255, 220, 60, 255), 4, (0, 0, 0, 255))
        else:                                                         # 第15話のあと：営業部長は深夜バイトに転職、次は経理部長
            st = Image.new("RGBA", (300, 120), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
            ds.rounded_rectangle((6, 6, 294, 114), 16, outline=(255, 210, 40, 255), width=10); ctext(ds, (150, 60), "転職済", 66, (255, 210, 40, 255))
            st = st.rotate(10, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (180 - st.width // 2, 1060 - st.height // 2))
            d = ImageDraw.Draw(im)
            d.rectangle((30, 1180, 330, 1240), fill=(12, 14, 24, 255)); ctext(d, (180, 1210), "営業部長　宵闇", 36, (255, 255, 255, 255))
            ctext(d, (180, 1280), "→ 深夜バイトに", 32, (255, 210, 40, 255), 4, (0, 0, 0, 255))
            if stage == 15:
                d.rounded_rectangle((385, 905, 695, 1255), 20, outline=(255, 220, 60, 255), width=8)
                ctext(d, (540, 1280), "次に来店", 36, (255, 220, 60, 255), 4, (0, 0, 0, 255))
            else:                                                     # 第16話のあと：経理部長は1円玉を数えつづけている、次は人事部長
                st = Image.new("RGBA", (300, 120), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
                ds.rounded_rectangle((6, 6, 294, 114), 16, outline=(80, 220, 255, 255), width=10); ctext(ds, (150, 60), "計算中", 66, (80, 220, 255, 255))
                st = st.rotate(-8, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (540 - st.width // 2, 1060 - st.height // 2))
                d = ImageDraw.Draw(im)
                d.rectangle((390, 1180, 690, 1240), fill=(12, 14, 24, 255)); ctext(d, (540, 1210), "経理部長　鬼頭", 36, (255, 255, 255, 255))
                ctext(d, (540, 1280), "→ 1円玉を数え中", 32, (80, 220, 255, 255), 4, (0, 0, 0, 255))
                d.rounded_rectangle((745, 905, 1055, 1255), 20, outline=(255, 220, 60, 255), width=8)
                ctext(d, (900, 1280), "次に来店", 36, (255, 220, 60, 255), 4, (0, 0, 0, 255))
        d.rounded_rectangle((380, 1460, 1050, 1880), 28, fill=(30, 20, 30, 255), outline=(255, 220, 60, 255), width=6)
        ctext(d, (715, 1530), "社長の正体は？", 58, (255, 220, 60, 255))
        ctext(d, (715, 1615), "ヒント：顔は、まだ見せない", 34, (230, 230, 230, 255))
        ctext(d, (715, 1700), "予想を、コメントで", 48, (255, 255, 255, 255))
        ctext(d, (715, 1790), "答えは、本社編で", 34, (200, 200, 210, 255))
    return im.convert("RGB")
chart(False).save(os.path.join(HERE, "kb14_corp_open.png")); chart(True).save(os.path.join(HERE, "kb14_corp_end.png"))
chart(True, 15).save(os.path.join(HERE, "kb15_corp_end.png"))
chart(True, 16).save(os.path.join(HERE, "kb16_corp_end.png")); print("ok")
