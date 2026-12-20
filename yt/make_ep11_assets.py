"""
yt/make_ep11_assets.py ― 長編 第11話の素材（顔）
  鎌鼬（かまいたち・早い者勝ちの客）：小さな黒い目・ひげ・小さな鼻・出っ歯・すばしっこい顔（シンと同じ顔の位置 yota）
  python3 yt/make_ep11_assets.py → yt/assets/face_kama_*.png
  小豆洗い（第7話）は yt/assets/face_azuki_*.png をそのまま使う
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (35, 25, 20, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def kama(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("dot", "teeth"), "talk": ("dot", "open"), "smug": ("half", "grin"), "smugtalk": ("half", "open"),
                   "angry": ("angry", "teeth"), "angrytalk": ("angry", "shout"), "shock": ("wide", "o"), "shocktalk": ("wide", "open"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "open"), "blink": ("shut", "teeth"), "soft": ("soft", "smile"), "softtalk": ("soft", "open")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 150, 390
        if eyes in ("dot", "angry", "cry"):
            d.ellipse((cx - 34, cy - 40, cx + 34, cy + 40), fill=INK); d.ellipse((cx - 18, cy - 26, cx - 2, cy - 8), fill=(255, 255, 255, 255))
        elif eyes == "half":
            d.ellipse((cx - 34, cy - 30, cx + 34, cy + 40), fill=INK); d.ellipse((cx - 18, cy - 16, cx - 2, cy + 2), fill=(255, 255, 255, 255))
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((cx - 50, cy - 60, cx + 50, cy - 4), fill=255); im.paste((0, 0, 0, 0), mask=m)
            d.line((cx - 44, cy - 4, cx + 44, cy - 10), fill=INK, width=12)
        elif eyes == "wide":
            d.ellipse((cx - 50, cy - 50, cx + 50, cy + 50), fill=(255, 255, 255, 255), outline=INK, width=8); d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=INK)
        elif eyes == "shut": d.line((cx - 34, cy, cx + 34, cy), fill=INK, width=12)
        elif eyes == "soft": d.arc((cx - 40, cy - 20, cx + 40, cy + 40), 200, 340, fill=INK, width=12)
        if eyes == "angry": d.line((cx + 70 * s, cy - 90, cx - 40 * s, cy - 55), fill=INK, width=14)       # 外が高く、内が低い
        elif eyes == "cry":
            d.line((cx + 60 * s, cy - 55, cx - 40 * s, cy - 85), fill=INK, width=12)
            dg.polygon([(cx - 12, cy + 40), (cx + 12, cy + 40), (cx + 20, H), (cx - 20, H)], fill=(140, 200, 255, 210))
        for k, dy in enumerate((-16, 2, 20)):                                          # ひげ
            d.line((512 + s * 80, 520 + dy, 512 + s * (280 + 12 * k), 500 + dy * 1.8), fill=(60, 40, 30, 255), width=5)
    d.ellipse((488, 470, 536, 504), fill=(40, 25, 20, 255))                              # 鼻
    my = 560
    if mouth == "teeth":
        d.line((470, my, 554, my), fill=INK, width=8); d.rectangle((495, my, 529, my + 34), fill=(255, 255, 245, 255), outline=INK, width=5); d.line((512, my, 512, my + 34), fill=INK, width=4)
    elif mouth == "grin":
        d.chord((440, my - 40, 584, my + 50), 0, 180, fill=(140, 50, 50, 255), outline=INK, width=7); d.rectangle((495, my + 4, 529, my + 34), fill=(255, 255, 245, 255), outline=INK, width=4)
    elif mouth == "open":
        d.ellipse((470, my - 10, 554, my + 60), fill=(140, 50, 50, 255), outline=INK, width=7); d.rectangle((495, my - 8, 529, my + 20), fill=(255, 255, 245, 255), outline=INK, width=4)
    elif mouth == "shout":
        d.polygon([(440, my - 20), (584, my - 20), (556, my + 80), (468, my + 80)], fill=(140, 50, 50, 255), outline=INK); d.rectangle((495, my - 18, 529, my + 12), fill=(255, 255, 245, 255), outline=INK, width=4)
    elif mouth == "o": d.ellipse((494, my, 530, my + 40), fill=(140, 50, 50, 255), outline=INK, width=6)
    elif mouth == "smile": d.arc((462, my - 30, 562, my + 40), 20, 160, fill=INK, width=9)
    elif mouth == "wavy": d.line([(462, my + 10), (487, my), (512, my + 10), (537, my), (562, my + 10)], fill=INK, width=8)
    if expr in ("angry", "angrytalk"): dg.ellipse((250, 140, 774, 560), fill=(255, 80, 60, 50))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((250 + k * 30, 150, 250 + k * 30, 270), fill=(90, 110, 200, 150), width=10)
    return im, g

for e in ("base", "talk", "smug", "smugtalk", "angry", "angrytalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft", "softtalk"):
    save(*kama(e), "face_kama_%s.png" % e)
print("ok")
