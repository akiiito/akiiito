"""
make_kb16_assets.py ― 第16話「1円、合いません」（株式会社丑三ツ 経理部長・鬼頭）
  経理部長の顔（赤鬼に丸めがね・太い眉・きば）、そろばん、領収書（上様）、1円玉の棒金の包み紙、1円玉の面
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
INK = (25, 10, 10, 255); GOLD = (230, 180, 60, 255); WHITE = (250, 250, 245, 255); GLOW = (255, 230, 60, 255)
def keiri_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("open", "fang"), "talk": ("open", "open"), "blink": ("shut", "fang"), "smug": ("happy", "smirk"),
                   "smugtalk": ("happy", "open"), "glare": ("glow", "fang"), "glaretalk": ("glow", "open"),
                   "count": ("down", "mutter"), "counttalk": ("down", "open"), "shock": ("round", "o")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 160; cy = 360
        if eyes == "open":
            d.ellipse((cx - 48, cy - 40, cx + 48, cy + 40), fill=WHITE); d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=INK)
        elif eyes == "round":
            d.ellipse((cx - 56, cy - 52, cx + 56, cy + 52), fill=WHITE); d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=INK)
        elif eyes == "down":
            d.chord((cx - 48, cy - 30, cx + 48, cy + 40), 0, 180, fill=WHITE); d.ellipse((cx - 14, cy + 10, cx + 14, cy + 38), fill=INK)
            d.line((cx - 50, cy + 4, cx + 50, cy + 4), fill=INK, width=10)
        elif eyes == "shut": d.line((cx - 50, cy + 6, cx + 50, cy + 6), fill=INK, width=14)
        elif eyes == "happy":
            d.arc((cx - 50, cy - 20, cx + 50, cy + 60), 200, 340, fill=INK, width=14)
            d.ellipse((cx - 60, cy + 70, cx + 60, cy + 110), fill=(255, 120, 140, 160))
        elif eyes == "glow":
            pts = [(cx - 52, cy - 8 + 18 * s), (cx + 52, cy - 8 - 18 * s), (cx + 40, cy + 26), (cx - 40, cy + 26)]
            if s < 0: pts = [(cx - 52, cy - 26), (cx + 52, cy + 10), (cx + 40, cy + 26), (cx - 40, cy + 26)]
            else: pts = [(cx - 52, cy + 10), (cx + 52, cy - 26), (cx + 40, cy + 26), (cx - 40, cy + 26)]
            d.polygon(pts, fill=GLOW); dg.polygon(pts, fill=GLOW)
        # 丸めがね
        d.ellipse((cx - 80, cy - 72, cx + 80, cy + 72), outline=GOLD, width=12)
        if eyes == "glow": d.line((cx - 50, cy - 40, cx - 15, cy - 60), fill=(255, 255, 255, 230), width=12)
        # 太い眉
        if eyes in ("open", "glow", "talk", "down"):
            d.polygon([(cx + 90 * s, cy - 112), (cx - 90 * s, cy - 76), (cx - 90 * s, cy - 54), (cx + 90 * s, cy - 90)], fill=INK) if eyes != "down" else \
                d.polygon([(cx - 90, cy - 96), (cx + 90, cy - 96), (cx + 90, cy - 78), (cx - 90, cy - 78)], fill=INK)
        elif eyes == "round": d.arc((cx - 80, cy - 150, cx + 80, cy - 70), 200, 340, fill=INK, width=18)
        else: d.polygon([(cx - 90, cy - 92), (cx + 90, cy - 92), (cx + 90, cy - 74), (cx - 90, cy - 74)], fill=INK)
    d.line((432, 360, 592, 360), fill=GOLD, width=10)                  # めがねのブリッジ
    my = 575
    if mouth == "fang":
        d.line((400, my, 624, my), fill=INK, width=14)
        for x in (440, 584): d.polygon([(x - 18, my), (x + 18, my), (x, my - 46)], fill=WHITE, outline=INK)
    elif mouth == "smirk":
        d.arc((400, my - 80, 640, my + 30), 20, 160, fill=INK, width=14)
        d.polygon([(566, my + 14), (600, my + 6), (584, my - 34)], fill=WHITE, outline=INK)
    elif mouth == "open":
        d.chord((380, my - 50, 644, my + 90), 0, 180, fill=(80, 10, 20, 255), outline=INK, width=10)
        for x in (430, 594): d.polygon([(x - 20, my + 20), (x + 20, my + 20), (x, my - 30)], fill=WHITE)
        d.line((380, my + 20, 644, my + 20), fill=INK, width=10)
    elif mouth == "mutter": d.ellipse((470, my - 10, 554, my + 40), fill=(80, 10, 20, 255), outline=INK, width=8)
    elif mouth == "o": d.ellipse((462, my - 30, 562, my + 80), fill=(80, 10, 20, 255), outline=INK, width=10)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(16))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_keiri_%s.png" % expr))
for e in ("base", "talk", "blink", "smug", "smugtalk", "glare", "glaretalk", "count", "counttalk", "shock"): keiri_face(e)

# そろばん（正面）
im = Image.new("RGBA", (800, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 799, 299), 18, fill=(90, 50, 25, 255)); d.rectangle((24, 24, 775, 275), fill=(240, 225, 190, 255))
d.rectangle((24, 96, 775, 112), fill=(90, 50, 25, 255))
for k in range(13):
    x = 54 + k * 57; d.line((x, 24, x, 275), fill=(60, 40, 20, 255), width=6)
    up = (k * 7) % 3 == 0
    by = 70 if not up else 88
    d.ellipse((x - 26, by - 16, x + 26, by + 16), fill=(40, 25, 15, 255))
    for j in range(4):
        y = 140 + j * 34 - (20 if (k + j) % 4 == 0 else 0)
        d.ellipse((x - 26, y - 15, x + 26, y + 15), fill=(40, 25, 15, 255))
im.save(os.path.join(A, "kb16_soroban.png"))
# 領収書（上様・1円）
def receipt(path, name):
    im = Image.new("RGBA", (420, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 419, 599), fill=(252, 252, 248, 255), outline=(150, 150, 150, 255), width=4)
    ctext(d, (210, 70), "領 収 書", 64, (30, 30, 30, 255))
    d.line((40, 200, 380, 200), fill=(30, 30, 30, 255), width=4)
    ctext(d, (200, 160), name, 64, (30, 30, 30, 255)); ctext(d, (360, 165), "様", 40, (30, 30, 30, 255))
    ctext(d, (210, 300), "¥1-", 110, (20, 20, 20, 255))
    ctext(d, (210, 400), "但　お立て替えとして", 30, (60, 60, 60, 255))
    ctext(d, (210, 470), "深夜2時のコンビニ", 32, (30, 120, 60, 255))
    d.ellipse((290, 500, 380, 590), outline=(220, 40, 40, 255), width=6); ctext(d, (335, 545), "印", 40, (220, 40, 40, 255))
    im.save(path)
receipt(os.path.join(A, "kb16_ryoshu.png"), "上")
# 棒金の包み紙
im = Image.new("RGBA", (512, 128), (235, 225, 200, 255)); d = ImageDraw.Draw(im)
for x in range(0, 512, 128): ctext(d, (x + 64, 64), "1円 50枚", 34, (40, 80, 160, 255))
im.save(os.path.join(A, "kb16_bokin.png")); print("ok")
