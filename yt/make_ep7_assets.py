"""
yt/make_ep7_assets.py ― 長編 第7話の素材（顔）
  小豆洗い（あずきあらい・１粒足りないと数える客）：小さいつぶらな目・白い太いまゆ・大きく笑う口・しわ
  python3 yt/make_ep7_assets.py → yt/assets/face_azuki_*.png
  透明人間（第1話の再登場）は顔の絵を使わない（帽子・サングラス・マスクだけ）
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (40, 30, 28, 255); MOUTH = (120, 40, 40, 255); BROW = (250, 250, 245, 255); WRINK = (150, 110, 90, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def azuki(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("dot", "grin"), "talk": ("dot", "open"), "angry": ("angry", "teeth"), "angrytalk": ("angry", "shout"),
                   "smug": ("arc", "grin"), "smugtalk": ("arc", "open"), "shock": ("round", "o"), "shocktalk": ("round", "open"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "open"), "blink": ("shut", "grin"), "soft": ("soft", "smile"),
                   "count": ("wide", "open")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 150, 400
        for k in range(2): d.arc((cx - 70, cy - 150 - k * 22, cx + 70, cy - 60 - k * 22), 200, 340, fill=WRINK, width=6)   # おでこのしわ
        if eyes == "dot": d.ellipse((cx - 20, cy - 24, cx + 20, cy + 24), fill=INK)
        elif eyes == "arc": d.arc((cx - 40, cy - 20, cx + 40, cy + 30), 200, 340, fill=INK, width=12)
        elif eyes == "shut": d.line((cx - 36, cy + 4, cx + 36, cy + 4), fill=INK, width=10)
        elif eyes == "soft": d.arc((cx - 40, cy - 10, cx + 40, cy + 40), 200, 340, fill=INK, width=10)
        elif eyes == "round": d.ellipse((cx - 44, cy - 44, cx + 44, cy + 44), fill=(255, 255, 255, 255), outline=INK, width=8); d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=INK)
        elif eyes == "wide":
            d.ellipse((cx - 50, cy - 50, cx + 50, cy + 50), fill=(255, 255, 255, 255), outline=INK, width=8); d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=INK)
            d.ellipse((cx - 14, cy - 18, cx - 4, cy - 8), fill=(255, 255, 255, 255))
        elif eyes == "angry":
            d.ellipse((cx - 18, cy - 14, cx + 18, cy + 22), fill=INK)
        elif eyes == "cry":
            d.arc((cx - 40, cy - 10, cx + 40, cy + 40), 200, 340, fill=INK, width=10)
            dg.polygon([(cx - 12, cy + 36), (cx + 12, cy + 36), (cx + 20, H), (cx - 20, H)], fill=(140, 200, 255, 210))
        if eyes == "angry": d.polygon([(cx - 90 * s, cy - 110), (cx + 70 * s, cy - 50), (cx + 70 * s, cy - 25), (cx - 90 * s, cy - 80)], fill=BROW, outline=INK)
        elif eyes in ("cry", "round"): d.polygon([(cx - 80 * s, cy - 70), (cx + 60 * s, cy - 110), (cx + 60 * s, cy - 85), (cx - 80 * s, cy - 45)], fill=BROW, outline=INK)
        else: d.rounded_rectangle((cx - 85, cy - 95, cx + 85, cy - 55), 18, fill=BROW, outline=INK, width=4)               # 白い太いまゆ
        dg.ellipse((cx - 50, cy + 70, cx + 50, cy + 110), fill=(255, 140, 140, 110))
    d.ellipse((490, 470, 534, 520), fill=(230, 160, 140, 255), outline=INK, width=4)                                        # 鼻
    my = 590
    if mouth == "grin":
        d.chord((400, my - 60, 624, my + 60), 0, 180, fill=MOUTH, outline=INK, width=8)
        d.rectangle((470, my, 492, my + 22), fill=(255, 255, 240, 255), outline=INK, width=3)                              # 歯が１本
    elif mouth == "smile": d.arc((440, my - 30, 584, my + 40), 20, 160, fill=INK, width=9)
    elif mouth == "open": d.ellipse((450, my - 20, 574, my + 70), fill=MOUTH, outline=INK, width=8); d.rectangle((480, my - 14, 500, my + 6), fill=(255, 255, 240, 255), outline=INK, width=3)
    elif mouth == "teeth": d.rectangle((440, my, 584, my + 36), fill=(255, 255, 240, 255), outline=INK, width=6); [d.line((x, my, x, my + 36), fill=INK, width=4) for x in range(464, 584, 24)]
    elif mouth == "shout": d.polygon([(420, my - 30), (604, my - 30), (570, my + 80), (454, my + 80)], fill=MOUTH, outline=INK)
    elif mouth == "o": d.ellipse((485, my, 539, my + 54), fill=MOUTH, outline=INK, width=6)
    elif mouth == "wavy": d.line([(450, my + 14), (481, my), (512, my + 14), (543, my), (574, my + 14)], fill=INK, width=8)
    if expr in ("angry", "angrytalk"): dg.ellipse((250, 120, 774, 560), fill=(255, 60, 60, 55))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((260 + k * 30, 160, 260 + k * 30, 280), fill=(90, 110, 200, 150), width=10)
    return im, g

for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft", "count"):
    save(*azuki(e), "face_azuki_%s.png" % e)
print("ok")
