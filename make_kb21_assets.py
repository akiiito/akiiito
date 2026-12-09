"""
make_kb21_assets.py ― 第21話「温めますか？」（ターボババア）
  ターボババアの顔（しわ・赤く光る細い目・大きな口／にやり／ごきげん）、
  のり弁のふた、湯気、走ったあとのスピードの帯
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
INK = (40, 30, 30, 255); RED = (255, 50, 40, 255); MOUTH = (110, 30, 40, 255)

def baba_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("glare", "frown"), "talk": ("glare", "shout"), "blink": ("shut", "frown"),
                   "grin": ("glare", "grin"), "grintalk": ("glare", "shout"),
                   "happy": ("happy", "smile"), "happytalk": ("happy", "shout")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 165; cy = 380
        if eyes == "glare":
            d.polygon([(cx - 80, cy - 10 + 18 * s * 0), (cx + 80, cy - 10), (cx + 70, cy + 30), (cx - 70, cy + 30)], fill=(30, 10, 10, 255))
            dg.ellipse((cx - 60, cy - 40, cx + 60, cy + 60), fill=(255, 40, 30, 170))
            d.ellipse((cx - 20, cy - 6, cx + 20, cy + 26), fill=RED)
            d.line((cx - 95 * s, cy - 70, cx + 70 * s, cy - 30), fill=(230, 230, 235, 255), width=26)   # 白いつり眉
        elif eyes == "shut":
            d.line((cx - 70, cy + 12, cx + 70, cy + 12), fill=INK, width=12)
            d.line((cx - 95 * s, cy - 70, cx + 70 * s, cy - 30), fill=(230, 230, 235, 255), width=26)
        elif eyes == "happy":
            d.arc((cx - 70, cy - 10, cx + 70, cy + 70), 200, 340, fill=INK, width=13)
            d.line((cx - 80, cy - 60, cx + 80, cy - 70), fill=(230, 230, 235, 255), width=22)
        for k in range(3):                                                                  # 目じりのしわ
            d.line((cx + s * 95, cy + 6 + 16 * k - 16, cx + s * 135, cy - 6 + 24 * k - 16), fill=(150, 110, 100, 255), width=6)
    d.arc((330, 470, 470, 560), 200, 290, fill=(150, 110, 100, 255), width=7)              # ほうれい線
    d.arc((554, 470, 694, 560), 250, 340, fill=(150, 110, 100, 255), width=7)
    my = 610
    if mouth == "frown": d.arc((440, my, 584, my + 60), 205, 335, fill=INK, width=10)
    elif mouth == "shout":
        d.chord((420, my - 50, 604, my + 70), 0, 360, fill=MOUTH, outline=INK, width=7)
        d.rectangle((470, my - 48, 500, my - 22), fill=(250, 250, 240, 255))                   # 歯が1本
    elif mouth == "grin":
        d.chord((380, my - 60, 644, my + 50), 10, 170, fill=MOUTH, outline=INK, width=7)
        d.rectangle((486, my - 8, 514, my + 22), fill=(250, 250, 240, 255))
    elif mouth == "smile": d.arc((430, my - 50, 594, my + 40), 25, 155, fill=INK, width=11)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(16))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_baba_%s.png" % expr))
for e in ("base", "talk", "blink", "grin", "grintalk", "happy", "happytalk"): baba_face(e)

# のり弁のふた（上から見た絵）
im = Image.new("RGBA", (600, 440), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 599, 439), 30, fill=(20, 20, 22, 255))
d.rounded_rectangle((22, 22, 577, 417), 20, fill=(235, 240, 245, 200))
d.rectangle((40, 150, 560, 400), fill=(30, 40, 30, 255))                                      # のり
d.ellipse((330, 170, 520, 300), fill=(225, 160, 70, 255))                                     # 白身フライ
d.rectangle((70, 300, 300, 380), fill=(200, 120, 60, 255))                                    # ちくわ天
d.ellipse((90, 175, 170, 255), fill=(240, 200, 60, 255))
d.rectangle((40, 40, 560, 130), fill=(200, 30, 40, 255))
ctext(d, (300, 86), "のり弁当  ¥398", 60, (255, 255, 255, 255))
im.save(os.path.join(A, "kb21_bento.png"))

# 湯気（白いゆらぎ・すける）
im = Image.new("RGBA", (400, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
for k, x0 in enumerate((110, 200, 290)):
    pts = [(x0 + 40 * math.sin(y / 60 + k), 560 - y) for y in range(0, 520, 10)]
    d.line(pts, fill=(255, 255, 255, 230), width=34, joint="curve")
im = im.filter(ImageFilter.GaussianBlur(14))
im.save(os.path.join(A, "kb21_steam.png"))

# 走ったあとの帯（横長：右が濃く、左へ消える）
im = Image.new("RGBA", (1200, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
rnd = random.Random(21)
for _ in range(36):
    y = rnd.randrange(30, 370); L = rnd.randrange(400, 1150); w = rnd.randrange(6, 22)
    c = rnd.choice([(255, 255, 255), (200, 120, 230), (255, 230, 200)])
    for k in range(0, L, 20):
        a = int(220 * (k / L) ** 1.5)
        d.line((1200 - L + k, y, 1200 - L + k + 20, y), fill=c + (a,), width=w)
im = im.filter(ImageFilter.GaussianBlur(3))
im.save(os.path.join(A, "kb21_streak.png"))
print("ok")
