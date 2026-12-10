"""
yt/make_ep3_assets.py ― 長編 第3話の素材（顔）
  化け狐（つり銭詐欺の客）：細いつり目＋赤いアイライン・すました口・扇子で口をかくす顔
  子だぬき：大きな丸い目・目のまわりの茶色いくまどり・ほおの赤み
  python3 yt/make_ep3_assets.py → yt/assets/face_kitsune_*.png / face_tanuki_*.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (40, 28, 32, 255); MOUTH = (140, 40, 60, 255); RED = (220, 50, 60, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def kitsune(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("sly", "smile"), "talk": ("sly", "open"), "smug": ("shut", "smile"), "smugtalk": ("shut", "open"),
                   "angry": ("angry", "teeth"), "angrytalk": ("angry", "shout"), "shock": ("round", "wavy"), "shocktalk": ("round", "o"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "shout"), "blink": ("shut", "small")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 160, 385
        if eyes == "sly":
            d.polygon([(cx - 75 * s, cy + 20), (cx + 75 * s, cy - 30), (cx + 60 * s, cy + 20), (cx - 50 * s, cy + 35)], fill=(255, 250, 235, 255))
            d.ellipse((cx - 16, cy - 12, cx + 16, cy + 30), fill=(180, 60, 40, 255)); d.ellipse((cx - 6, cy, cx + 6, cy + 20), fill=INK)
            d.line([(cx - 80 * s, cy + 22), (cx + 80 * s, cy - 34)], fill=INK, width=12)
            d.line([(cx + 70 * s, cy - 30), (cx + 100 * s, cy - 52)], fill=RED, width=10)                 # 赤いアイライン（目じり）
        elif eyes == "shut":
            d.arc((cx - 60, cy - 10, cx + 60, cy + 40), 200, 340, fill=INK, width=12)
            d.line([(cx + 55 * s, cy), (cx + 90 * s, cy - 22)], fill=RED, width=9)
        elif eyes == "angry":
            d.polygon([(cx - 75 * s, cy + 5), (cx + 75 * s, cy - 20), (cx + 60 * s, cy + 25), (cx - 50 * s, cy + 30)], fill=(255, 250, 235, 255))
            d.ellipse((cx - 10, cy - 6, cx + 10, cy + 22), fill=(200, 30, 30, 255))
            d.line([(cx - 85 * s, cy - 70), (cx + 55 * s, cy - 30)], fill=INK, width=14)
            d.line([(cx + 70 * s, cy - 20), (cx + 100 * s, cy - 45)], fill=RED, width=10)
        elif eyes == "round":
            d.ellipse((cx - 50, cy - 45, cx + 50, cy + 55), fill=(255, 255, 255, 255), outline=INK, width=9); d.ellipse((cx - 9, cy, cx + 9, cy + 20), fill=INK)
        elif eyes == "cry":
            d.line([(cx - 50, cy + 5), (cx, cy + 26), (cx + 50, cy + 5)], fill=INK, width=12)
            dg.polygon([(cx - 16, cy + 30), (cx + 16, cy + 30), (cx + 24, 768), (cx - 24, 768)], fill=(140, 200, 255, 180))
        if eyes not in ("round", "cry"): d.line([(cx - 40, cy - 95), (cx + 40, cy - 100)], fill=INK, width=8)   # 細いまゆ
        else: d.line([(cx - 40 * s, cy - 90), (cx + 40 * s, cy - 110)], fill=INK, width=8)
    my = 585
    if mouth == "smile": d.arc((470, my - 30, 554, my + 20), 20, 160, fill=RED, width=9)
    elif mouth == "small": d.line((495, my, 529, my), fill=RED, width=8)
    elif mouth in ("open", "o"): d.ellipse((488, my - 16, 536, my + 30), fill=MOUTH, outline=INK, width=6)
    elif mouth == "teeth":
        d.rectangle((462, my - 8, 562, my + 22), fill=(255, 255, 255, 255), outline=INK, width=6)
        for x in range(482, 562, 20): d.line((x, my - 8, x, my + 22), fill=INK, width=4)
    elif mouth == "shout": d.polygon([(450, my - 26), (574, my - 26), (552, my + 52), (472, my + 52)], fill=MOUTH, outline=INK)
    elif mouth == "wavy": d.line([(470, my + 8), (491, my - 4), (512, my + 8), (533, my - 4), (554, my + 8)], fill=INK, width=8)
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((300 + k * 30, 200, 300 + k * 30, 300), fill=(90, 110, 200, 150), width=10)
    return im, g

def tanuki(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("big", "smile"), "talk": ("big", "o"), "blink": ("shut", "smile"), "smile": ("happy", "grin"),
                   "smiletalk": ("happy", "o"), "shock": ("round", "wavy"), "cry": ("cry", "wavy"), "crytalk": ("cry", "o"),
                   "sad": ("big", "frown")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 165, 395
        d.ellipse((cx - 115, cy - 85, cx + 115, cy + 95), fill=(120, 80, 50, 255))                         # たぬきのくまどり
        if eyes == "big":
            d.ellipse((cx - 62, cy - 62, cx + 62, cy + 66), fill=(255, 255, 255, 255), outline=INK, width=8)
            d.ellipse((cx - 38, cy - 34, cx + 38, cy + 50), fill=(70, 45, 30, 255)); d.ellipse((cx - 26, cy - 26, cx - 2, cy - 2), fill=(255, 255, 255, 255))
        elif eyes == "shut": d.arc((cx - 55, cy - 20, cx + 55, cy + 45), 200, 340, fill=(255, 255, 255, 255), width=14)
        elif eyes == "happy": d.arc((cx - 55, cy - 10, cx + 55, cy + 60), 200, 340, fill=(255, 255, 255, 255), width=16)
        elif eyes == "round": d.ellipse((cx - 58, cy - 58, cx + 58, cy + 62), fill=(255, 255, 255, 255), outline=INK, width=8); d.ellipse((cx - 10, cy, cx + 10, cy + 22), fill=INK)
        elif eyes == "cry":
            d.ellipse((cx - 62, cy - 62, cx + 62, cy + 66), fill=(255, 255, 255, 255), outline=INK, width=8)
            d.ellipse((cx - 34, cy - 20, cx + 34, cy + 50), fill=(70, 45, 30, 255))
            dg.polygon([(cx - 14, cy + 60), (cx + 14, cy + 60), (cx + 22, 768), (cx - 22, 768)], fill=(140, 200, 255, 200))
        dg.ellipse((cx - 60, cy + 110, cx + 60, cy + 160), fill=(255, 140, 150, 130))
    d.ellipse((488, 510, 536, 548), fill=(40, 28, 26, 255))                                              # 鼻
    my = 600
    if mouth == "smile": d.arc((480, my - 20, 544, my + 20), 20, 160, fill=INK, width=8)
    elif mouth == "grin": d.chord((470, my - 30, 554, my + 40), 0, 180, fill=MOUTH, outline=INK, width=6)
    elif mouth == "o": d.ellipse((490, my - 14, 534, my + 30), fill=MOUTH, outline=INK, width=6)
    elif mouth == "wavy": d.line([(476, my + 6), (494, my - 4), (512, my + 6), (530, my - 4), (548, my + 6)], fill=INK, width=8)
    elif mouth == "frown": d.arc((480, my, 544, my + 36), 200, 340, fill=INK, width=8)
    return im, g

for e in ("base", "talk", "smug", "smugtalk", "angry", "angrytalk", "shock", "shocktalk", "cry", "crytalk", "blink"):
    save(*kitsune(e), "face_kitsune_%s.png" % e)
for e in ("base", "talk", "blink", "smile", "smiletalk", "shock", "cry", "crytalk", "sad"):
    save(*tanuki(e), "face_tanuki_%s.png" % e)
print("ok")
