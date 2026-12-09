"""
make_kb19_assets.py ― 第19話「店内での通話は、ご遠慮ください」（メリーさん）
  メリーさんの顔（西洋人形：大きな青い目・まつげ・まるいほお。こわい顔＝黒い目＋細い笑み）、
  掲示カード「店内での通話は、ご遠慮ください」、メリーさんのスマホ画面（電池1%／充電中）、
  モバイルバッテリーのパッケージ、店の電話機の正面
"""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
INK = (40, 22, 26, 255); WHITE = (252, 252, 250, 255); BLUE = (60, 120, 220, 255); BLUE2 = (150, 200, 255, 255)
CHEEK = (255, 120, 140, 150); MOUTH = (200, 60, 80, 255)

def mary_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("doll", "small"), "talk": ("doll", "open"), "blink": ("shut", "small"),
                   "creepy": ("void", "grin"), "creepytalk": ("void", "grinopen"),          # 後ろにいるの（黒い目・細い笑み）
                   "sad": ("sad", "down"), "sadtalk": ("sad", "open"),
                   "happy": ("happy", "smile"), "happytalk": ("happy", "open"),
                   "sly": ("half", "grin"), "slytalk": ("half", "grinopen")}[expr]           # また、電話するね（にんまり）
    for s in (-1, 1):
        cx = 512 + s * 165; cy = 400
        dg.ellipse((cx - 85, cy + 110, cx + 85, cy + 175), fill=CHEEK)                      # まるいほお
        if eyes in ("doll", "sad", "half"):
            ry = 95 if eyes == "doll" else 80
            d.ellipse((cx - 78, cy - ry, cx + 78, cy + ry), fill=WHITE, outline=INK, width=7)
            d.ellipse((cx - 58, cy - ry + 18, cx + 58, cy + ry - 8), fill=BLUE)
            d.ellipse((cx - 50, cy - 10, cx + 50, cy + ry - 14), fill=BLUE2)                 # ガラス玉の下の光
            d.ellipse((cx - 26, cy - 24, cx + 26, cy + 28), fill=INK)
            d.ellipse((cx - 38, cy - ry + 26, cx - 8, cy - ry + 56), fill=WHITE)
            for k in range(4):                                                              # 上まつげ
                a = math.radians(200 + k * 25 if s < 0 else 340 - k * 25)
                x0, y0 = cx + 78 * math.cos(a), cy + ry * math.sin(a)
                d.line((x0, y0, x0 + 30 * math.cos(a), y0 + 30 * math.sin(a)), fill=INK, width=8)
            if eyes == "sad":
                d.line((cx - 95 * s, cy - 150, cx + 70 * s, cy - 120), fill=INK, width=12)     # こまり眉
            if eyes == "half":
                d.chord((cx - 82, cy - ry - 4, cx + 82, cy + ry + 4), 180, 360, fill=(255, 226, 214, 255))   # まぶたが半分
                d.line((cx - 84, cy, cx + 84, cy), fill=INK, width=10)
        elif eyes == "void":                                                                 # 黒くて大きい目＋小さな白い点
            d.ellipse((cx - 82, cy - 100, cx + 82, cy + 100), fill=(14, 8, 12, 255), outline=INK, width=6)
            d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=(255, 255, 255, 255))
            dg.ellipse((cx - 100, cy - 118, cx + 100, cy + 118), fill=(120, 20, 60, 120))
        elif eyes == "shut": d.arc((cx - 70, cy - 30, cx + 70, cy + 50), 20, 160, fill=INK, width=12)
        elif eyes == "happy": d.arc((cx - 70, cy - 10, cx + 70, cy + 90), 200, 340, fill=INK, width=13)
    my = 615
    if mouth == "small": d.ellipse((492, my - 8, 532, my + 16), fill=MOUTH)
    elif mouth == "open": d.ellipse((480, my - 22, 544, my + 34), fill=(110, 25, 40, 255), outline=INK, width=5)
    elif mouth == "grin": d.arc((380, my - 90, 644, my + 20), 20, 160, fill=INK, width=9)
    elif mouth == "grinopen":
        d.chord((390, my - 40, 634, my + 40), 0, 180, fill=(70, 10, 25, 255), outline=INK, width=7)
    elif mouth == "down": d.arc((470, my, 554, my + 40), 205, 335, fill=INK, width=9)
    elif mouth == "smile": d.arc((450, my - 40, 574, my + 24), 25, 155, fill=INK, width=10)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(16))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_mary_%s.png" % expr))
for e in ("base", "talk", "blink", "creepy", "creepytalk", "sad", "sadtalk", "happy", "happytalk", "sly", "slytalk"): mary_face(e)

# 掲示カード「店内での通話は、ご遠慮ください」
im = Image.new("RGBA", (600, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 599, 419), 24, fill=(252, 250, 240, 255), outline=(30, 90, 200, 255), width=14)
d.rectangle((14, 14, 585, 110), fill=(30, 90, 200, 255))
ctext(d, (300, 62), "お客様へ", 56, (255, 255, 255, 255))
ctext(d, (300, 195), "店内での通話は", 66, (20, 20, 20, 255))
ctext(d, (300, 300), "ご遠慮ください", 70, (30, 90, 200, 255))
ctext(d, (470, 385), "店長", 34, (60, 60, 60, 255))
im.save(os.path.join(A, "kb19_tsuwa.png"))

# メリーさんのスマホ画面（縦長）：電池1%／充電中
def phone(name, pct, charging):
    im = Image.new("RGBA", (360, 720), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 359, 719), 46, fill=(240, 180, 200, 255))                         # ピンクのケース
    d.rounded_rectangle((18, 18, 341, 701), 34, fill=(16, 16, 28, 255))
    ctext(d, (180, 120), "2:00", 92, (240, 240, 255, 255))
    ctext(d, (180, 190), "12月9日（水）", 30, (200, 200, 220, 255))
    col = (240, 40, 40, 255) if pct < 20 else (60, 210, 90, 255)
    d.rounded_rectangle((70, 300, 270, 400), 14, outline=(240, 240, 240, 255), width=8); d.rectangle((270, 330, 288, 370), fill=(240, 240, 240, 255))
    d.rectangle((82, 312, 82 + max(6, int(176 * pct / 100)), 388), fill=col)
    if charging:
        d.polygon([(180, 300), (150, 360), (176, 360), (164, 410), (210, 340), (184, 340), (200, 300)], fill=(255, 230, 60, 255))
    ctext(d, (180, 470), "%d%%" % pct, 88, col)
    ctext(d, (180, 570), "充電中" if charging else "充電してください", 36, (240, 240, 255, 255))
    ctext(d, (180, 650), "メリー", 30, (240, 180, 200, 255))
    im.save(os.path.join(A, name))
phone("kb19_phone_1.png", 1, False); phone("kb19_phone_chg.png", 12, True)

# モバイルバッテリーのパッケージ
im = Image.new("RGBA", (420, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 419, 559), 20, fill=(245, 245, 240, 255), outline=(40, 40, 40, 255), width=6)
d.rectangle((6, 6, 413, 110), fill=(30, 160, 80, 255))
ctext(d, (210, 58), "モバイル", 56, (255, 255, 255, 255))
d.rounded_rectangle((110, 150, 310, 380), 24, fill=(40, 40, 46, 255))
d.polygon([(215, 185), (175, 270), (205, 270), (190, 345), (250, 250), (218, 250), (235, 185)], fill=(255, 220, 50, 255))
ctext(d, (210, 430), "バッテリー", 54, (20, 20, 20, 255))
ctext(d, (210, 505), "¥1,980", 56, (210, 30, 30, 255))
im.save(os.path.join(A, "kb19_battery.png"))
print("ok")
