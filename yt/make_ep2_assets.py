"""
yt/make_ep2_assets.py ― 長編 第2話の素材（顔）
  大入道（やさしい大男）：困ったような八の字のまゆ・小さく丸い目・ほおの赤み・小さい口
  天邪鬼（迷惑系配信者）：つり目（黄色い目・細い瞳）・片方だけ上がるまゆ・八重歯のにやり顔
  python3 yt/make_ep2_assets.py → yt/assets/face_nyudo_*.png / face_ama_*.png
"""
import os, math
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (40, 30, 34, 255); MOUTH = (110, 40, 50, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

# ---------------------------------------------------------------- 大入道
def nyudo(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth, blush = {"base": ("dot", "small", 1), "talk": ("dot", "o", 1), "blink": ("shut", "small", 1),
                          "shock": ("round", "wavy", 0), "cry": ("cry", "wavy", 1), "crytalk": ("cry", "o", 1),
                          "shy": ("happy", "smile", 2), "smile": ("happy", "smile", 1), "smiletalk": ("happy", "o", 1),
                          "eat": ("happy", "chew", 2)}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 150, 390
        d.line((cx - 85 * s, cy - 135, cx + 60 * s, cy - 100), fill=INK, width=28)       # 太い八の字のまゆ（困り顔）
        if eyes == "dot": d.ellipse((cx - 40, cy - 40, cx + 40, cy + 46), fill=INK); d.ellipse((cx - 20, cy - 26, cx + 2, cy - 4), fill=(255, 255, 255, 255))
        elif eyes == "shut": d.arc((cx - 55, cy - 15, cx + 55, cy + 50), 200, 340, fill=INK, width=15)
        elif eyes == "round": d.ellipse((cx - 50, cy - 50, cx + 50, cy + 56), fill=(255, 255, 255, 255), outline=INK, width=9); d.ellipse((cx - 12, cy - 6, cx + 12, cy + 20), fill=INK)
        elif eyes == "happy": d.arc((cx - 60, cy - 25, cx + 60, cy + 60), 200, 340, fill=INK, width=16)
        elif eyes == "cry":
            d.arc((cx - 45, cy - 10, cx + 45, cy + 50), 200, 340, fill=INK, width=12)
            dg.polygon([(cx - 18, cy + 30), (cx + 18, cy + 30), (cx + 26, 768), (cx - 26, 768)], fill=(140, 200, 255, 190))
        if blush: dg.ellipse((cx - 70, cy + 70, cx + 70, cy + 125), fill=(255, 140, 150, 120 * blush))
    my = 590
    if mouth == "small": d.arc((488, my - 10, 536, my + 20), 20, 160, fill=INK, width=8)
    elif mouth == "o": d.ellipse((490, my - 18, 534, my + 28), fill=MOUTH, outline=INK, width=6)
    elif mouth == "wavy": d.line([(476, my + 6), (494, my - 4), (512, my + 6), (530, my - 4), (548, my + 6)], fill=INK, width=8)
    elif mouth == "smile": d.arc((470, my - 40, 554, my + 24), 25, 155, fill=INK, width=9)
    elif mouth == "chew": d.ellipse((478, my - 8, 546, my + 26), fill=MOUTH, outline=INK, width=6)
    return im, g

# ---------------------------------------------------------------- 天邪鬼
def ama(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("sly", "smirk"), "talk": ("sly", "open"), "grin": ("sly", "grin"), "grintalk": ("sly", "laugh"),
                   "angry": ("angry", "teeth"), "angrytalk": ("angry", "shout"), "shock": ("round", "wavy"), "shocktalk": ("round", "o"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "shout"), "blink": ("shut", "smirk")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 160, 385
        up = 30 if (s == 1 and eyes == "sly") else 0                                    # 片方だけ上がるまゆ
        if eyes in ("angry",): d.line((cx - 80 * s, cy - 130, cx + 60 * s, cy - 80), fill=INK, width=16)
        elif eyes == "cry": d.line((cx - 80 * s, cy - 85, cx + 60 * s, cy - 125), fill=INK, width=14)
        else: d.line((cx - 70, cy - 105 - up, cx + 70, cy - 115 - up), fill=INK, width=14)
        if eyes in ("sly", "angry"):                                                     # つり目：黄色い目・細い瞳
            pts = [(cx - 70 * s, cy + 10), (cx + 70 * s, cy - 35), (cx + 60 * s, cy + 30), (cx - 50 * s, cy + 40)]
            d.polygon(pts, fill=(255, 220, 70, 255), outline=INK); d.line(pts + [pts[0]], fill=INK, width=8)
            d.ellipse((cx - 8, cy - 18, cx + 8, cy + 30), fill=INK)
        elif eyes == "round":
            d.ellipse((cx - 55, cy - 45, cx + 55, cy + 60), fill=(255, 255, 255, 255), outline=INK, width=9); d.ellipse((cx - 9, cy, cx + 9, cy + 22), fill=INK)
        elif eyes == "cry":
            d.line([(cx - 50, cy + 5), (cx, cy + 28), (cx + 50, cy + 5)], fill=INK, width=12)
            dg.polygon([(cx - 16, cy + 30), (cx + 16, cy + 30), (cx + 24, 768), (cx - 24, 768)], fill=(140, 200, 255, 180))
        elif eyes == "shut": d.line((cx - 50, cy + 10, cx + 50, cy + 10), fill=INK, width=12)
    my = 585
    if mouth == "smirk":
        d.arc((450, my - 50, 590, my + 30), 20, 110, fill=INK, width=10)
        d.polygon([(540, my + 22), (552, my + 22), (546, my + 44)], fill=(255, 255, 255, 255), outline=INK)   # 八重歯
    elif mouth in ("open", "o"): d.ellipse((485, my - 20, 545, my + 34), fill=MOUTH, outline=INK, width=6)
    elif mouth == "grin":
        d.chord((430, my - 60, 594, my + 40), 0, 180, fill=(255, 255, 255, 255), outline=INK, width=7)
        for x in (470, 548): d.polygon([(x, my - 10), (x + 16, my - 10), (x + 8, my + 18)], fill=(255, 255, 255, 255), outline=INK)
    elif mouth == "laugh":
        d.chord((430, my - 60, 594, my + 70), 0, 180, fill=MOUTH, outline=INK, width=7)
        for x in (466, 544): d.polygon([(x, my - 10), (x + 18, my - 10), (x + 9, my + 22)], fill=(255, 255, 255, 255))
    elif mouth == "teeth":
        d.rectangle((452, my - 10, 572, my + 24), fill=(255, 255, 255, 255), outline=INK, width=6)
        for x in range(472, 572, 20): d.line((x, my - 10, x, my + 24), fill=INK, width=4)
    elif mouth == "shout": d.polygon([(446, my - 30), (578, my - 30), (556, my + 56), (468, my + 56)], fill=MOUTH, outline=INK)
    elif mouth == "wavy": d.line([(470, my + 8), (491, my - 4), (512, my + 8), (533, my - 4), (554, my + 8)], fill=INK, width=8)
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((300 + k * 30, 200, 300 + k * 30, 300), fill=(90, 110, 200, 160), width=10)   # 青ざめ
    return im, g

for e in ("base", "talk", "blink", "shock", "cry", "crytalk", "shy", "smile", "smiletalk", "eat"):
    save(*nyudo(e), "face_nyudo_%s.png" % e)
for e in ("base", "talk", "grin", "grintalk", "angry", "angrytalk", "shock", "shocktalk", "cry", "crytalk", "blink"):
    save(*ama(e), "face_ama_%s.png" % e)
print("ok")
