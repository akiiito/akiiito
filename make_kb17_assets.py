"""
make_kb17_assets.py ― 第17話「人を見る目は、あります」（株式会社丑三ツ 人事部長・百目鬼）
  人事部長の顔（顔じゅうに目。閉じ→ひらく→全部ひらく→ギョロッ→しょんぼり）、頭と手の目（単体）、
  「従業員の副業を禁止します」の掲示カード、本社への招待状
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
INK = (20, 18, 30, 255); WHITE = (250, 250, 245, 255); IRIS = (150, 40, 60, 255); RED = (255, 40, 40, 255)

def eye(d, dg, cx, cy, r, state):
    """1つの目。state: open / shut / glare / sad / happy"""
    if state == "open":
        d.ellipse((cx - r, cy - 0.75 * r, cx + r, cy + 0.75 * r), fill=WHITE, outline=INK, width=max(4, r // 9))
        d.ellipse((cx - 0.45 * r, cy - 0.45 * r, cx + 0.45 * r, cy + 0.45 * r), fill=IRIS)
        d.ellipse((cx - 0.22 * r, cy - 0.22 * r, cx + 0.22 * r, cy + 0.22 * r), fill=INK)
        d.ellipse((cx - 0.3 * r, cy - 0.38 * r, cx - 0.1 * r, cy - 0.18 * r), fill=WHITE)
    elif state == "glare":
        d.ellipse((cx - 1.05 * r, cy - 0.85 * r, cx + 1.05 * r, cy + 0.85 * r), fill=WHITE, outline=INK, width=max(4, r // 9))
        d.ellipse((cx - 0.16 * r, cy - 0.16 * r, cx + 0.16 * r, cy + 0.16 * r), fill=RED)
        dg.ellipse((cx - 1.1 * r, cy - 0.9 * r, cx + 1.1 * r, cy + 0.9 * r), fill=(255, 30, 30, 200))
        for k in range(4):                                          # 血走り
            a = (k * 1.7 + cx * 0.01)
            import math
            x0, y0 = cx + 0.95 * r * math.cos(a), cy + 0.7 * r * math.sin(a)
            d.line((x0, y0, cx + 0.45 * r * math.cos(a + 0.2), cy + 0.35 * r * math.sin(a + 0.2)), fill=(220, 40, 40, 255), width=max(2, r // 14))
    elif state == "sad":
        d.chord((cx - r, cy - 0.75 * r, cx + r, cy + 0.75 * r), 0, 180, fill=WHITE, outline=INK, width=max(4, r // 9))
        d.ellipse((cx - 0.3 * r, cy + 0.05 * r, cx + 0.3 * r, cy + 0.6 * r), fill=INK)
        d.line((cx - 1.05 * r, cy - 0.05 * r, cx + 1.05 * r, cy + 0.15 * r), fill=INK, width=max(5, r // 7))
    elif state == "happy":
        d.arc((cx - r, cy - 0.4 * r, cx + r, cy + 1.2 * r), 200, 340, fill=INK, width=max(5, r // 7))
    else:                                                           # shut
        d.arc((cx - r, cy - 0.9 * r, cx + r, cy + 0.5 * r), 20, 160, fill=INK, width=max(5, r // 7))

# 顔の目の配置（中央の大きな目から順にひらく）：(x, y, r)
EYES = [(512, 330, 92), (300, 300, 62), (724, 300, 62), (420, 140, 42), (610, 130, 46), (180, 170, 38),
        (850, 180, 40), (215, 470, 40), (812, 470, 42), (512, 500, 30)]
def jinji_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"shut": ("shut", "smile"), "wake1": ("w1", "smile"), "wake2": ("w2", "smile"),
                   "base": ("open", "smile"), "talk": ("open", "open"), "blink": ("shut", "smile"),
                   "glare": ("glare", "grin"), "glaretalk": ("glare", "open"),
                   "sad": ("sad", "down"), "sadtalk": ("sad", "open"),
                   "smile": ("happy", "smile"), "smiletalk": ("happy", "open")}[expr]
    for k, (x, y, r) in enumerate(EYES):
        st = eyes
        if eyes == "w1": st = "open" if k == 0 else "shut"
        if eyes == "w2": st = "open" if k < 3 else "shut"
        eye(d, dg, x, y, r, st)
    my = 640
    if mouth == "smile": d.arc((380, my - 70, 644, my + 20), 25, 155, fill=INK, width=10)
    elif mouth == "grin":
        d.chord((380, my - 40, 644, my + 50), 0, 180, fill=WHITE, outline=INK, width=8)
        for x in range(410, 640, 32): d.line((x, my + 5, x, my + 40), fill=INK, width=4)
    elif mouth == "open": d.chord((420, my - 40, 604, my + 70), 0, 180, fill=(70, 15, 30, 255), outline=INK, width=8)
    elif mouth == "down": d.arc((420, my + 0, 604, my + 70), 205, 335, fill=INK, width=10)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_jinji_%s.png" % expr))
for e in ("shut", "wake1", "wake2", "base", "talk", "blink", "glare", "glaretalk", "sad", "sadtalk", "smile", "smiletalk"): jinji_face(e)

# 頭・手につける単体の目（肌色の円の上に目）
SKIN = (200, 210, 190, 255)
for st in ("open", "shut", "glare", "sad"):
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); g = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eye(d, dg, 128, 128, 100, st)
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(8))); out.alpha_composite(im)
    out.save(os.path.join(A, "kb17_eye_%s.png" % st))

# 掲示カード「従業員の副業を禁止します」
im = Image.new("RGBA", (600, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 599, 419), 24, fill=(252, 250, 240, 255), outline=(200, 30, 30, 255), width=14)
d.rectangle((14, 14, 585, 110), fill=(200, 30, 30, 255))
ctext(d, (300, 62), "従業員の皆さまへ", 52, (255, 255, 255, 255))
ctext(d, (300, 200), "副業を", 92, (20, 20, 20, 255))
ctext(d, (300, 305), "禁止します", 92, (200, 30, 30, 255))
ctext(d, (470, 385), "店長", 34, (60, 60, 60, 255))
im.save(os.path.join(A, "kb17_fukugyo.png"))

# 招待状（封筒の表）
im = Image.new("RGBA", (640, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 639, 419), fill=(18, 16, 26, 255), outline=(200, 160, 70, 255), width=10)
d.rectangle((24, 24, 615, 395), outline=(200, 160, 70, 255), width=3)
ctext(d, (320, 92), "招 待 状", 76, (230, 195, 110, 255))
ctext(d, (320, 190), "株式会社 丑三ツ　本社", 40, (235, 235, 235, 255))
ctext(d, (320, 245), "（丑三ツ町）", 32, (180, 180, 190, 255))
ctext(d, (320, 320), "社長が、お待ちしております", 38, (235, 235, 235, 255))
d.ellipse((520, 300, 600, 380), fill=(170, 20, 30, 255)); ctext(d, (560, 340), "丑", 46, (255, 220, 200, 255))
im.save(os.path.join(A, "kb17_shotai.png")); print("ok")
