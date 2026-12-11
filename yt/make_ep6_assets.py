"""
yt/make_ep6_assets.py ― 長編 第6話の素材（顔）
  猫又（ねこまた・食べかけを返品する客）：金色の目と細い黒目・ひげ・ωの口と小さなきば
  python3 yt/make_ep6_assets.py → yt/assets/face_nekomata_*.png
  子だぬき（第3話の再登場）は yt/assets/face_tanuki_*.png をそのまま使う
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (36, 26, 30, 255); MOUTH = (150, 50, 70, 255); GOLD = (240, 190, 40, 255); WHITE = (255, 255, 255, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def nekomata(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("cat", "w"), "talk": ("cat", "open"), "angry": ("angry", "hiss"), "angrytalk": ("angry", "hiss"),
                   "smug": ("half", "w"), "smugtalk": ("half", "open"), "shock": ("round", "wavy"), "shocktalk": ("round", "open"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "open"), "blink": ("shut", "w"), "soft": ("soft", "w"), "sad": ("sad", "frown")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 165, 380
        if eyes in ("cat", "angry", "half", "soft", "sad"):
            d.polygon([(cx - 80 * s, cy + 30), (cx - 40 * s, cy - 40), (cx + 70 * s, cy - 50), (cx + 85 * s, cy + 10), (cx + 20 * s, cy + 50)], fill=GOLD, outline=INK)
            pw = 9 if eyes in ("angry",) else 16
            d.ellipse((cx - pw, cy - 44, cx + pw, cy + 44), fill=INK)                                      # 細い黒目
            d.ellipse((cx - 30 * s - 9, cy - 30, cx - 30 * s + 9, cy - 12), fill=WHITE)
            if eyes == "half": d.chord((cx - 90, cy - 70, cx + 90, cy + 50), 180, 360, fill=(250, 235, 230, 255)); d.line([(cx - 85, cy - 10), (cx + 85, cy - 10)], fill=INK, width=10)
            if eyes == "soft": d.chord((cx - 90, cy - 70, cx + 90, cy + 40), 180, 360, fill=(250, 235, 230, 255)); d.line([(cx - 85, cy - 15), (cx + 85, cy - 15)], fill=INK, width=8)
            d.line([(cx - 80 * s, cy + 30), (cx - 40 * s, cy - 40), (cx + 70 * s, cy - 50), (cx + 100 * s, cy - 70)], fill=INK, width=10)   # 目じりのはね
        elif eyes == "round":
            d.ellipse((cx - 70, cy - 66, cx + 70, cy + 70), fill=GOLD, outline=INK, width=9); d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=INK)
        elif eyes == "cry":
            d.arc((cx - 60, cy - 10, cx + 60, cy + 60), 200, 340, fill=INK, width=12)
            dg.polygon([(cx - 14, cy + 50), (cx + 14, cy + 50), (cx + 22, H), (cx - 22, H)], fill=(140, 200, 255, 210))
        elif eyes == "shut": d.arc((cx - 60, cy - 20, cx + 60, cy + 50), 200, 340, fill=INK, width=12)
        if eyes == "angry": d.line([(cx - 90 * s, cy - 120), (cx + 70 * s, cy - 70)], fill=INK, width=14)
        elif eyes in ("sad", "cry", "round"): d.line([(cx - 60 * s, cy - 100), (cx + 60 * s, cy - 125)], fill=INK, width=10)
        else: d.line([(cx - 60, cy - 105), (cx + 60, cy - 112)], fill=INK, width=9)
        for k in (-1, 0, 1):                                                                                   # ひげ
            d.line([(512 + s * 95, 560 + k * 26), (512 + s * 300, 545 + k * 55)], fill=INK, width=5)
        dg.ellipse((cx - 55, cy + 90, cx + 55, cy + 135), fill=(255, 150, 170, 120))
    d.polygon([(497, 525), (527, 525), (512, 543)], fill=(240, 130, 150, 255), outline=INK)                       # 鼻
    my = 560
    if mouth == "w":
        d.arc((462, my - 20, 512, my + 24), 0, 180, fill=INK, width=8); d.arc((512, my - 20, 562, my + 24), 0, 180, fill=INK, width=8)
    elif mouth in ("open", "hiss"):
        d.chord((452, my - 10, 572, my + 80), 0, 180, fill=MOUTH, outline=INK, width=7)
        for x in (478, 546): d.polygon([(x - 8, my + 26), (x + 8, my + 26), (x, my + 50)], fill=WHITE, outline=INK)   # きば
        if mouth == "hiss": dg.ellipse((300, 150, 724, 600), fill=(255, 60, 60, 55))
    elif mouth == "wavy": d.line([(470, my + 14), (491, my + 2), (512, my + 14), (533, my + 2), (554, my + 14)], fill=INK, width=8)
    elif mouth == "frown": d.arc((470, my + 10, 554, my + 60), 200, 340, fill=INK, width=8)
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((260 + k * 30, 160, 260 + k * 30, 280), fill=(90, 110, 200, 150), width=10)
    return im, g

for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft", "sad"):
    save(*nekomata(e), "face_nekomata_%s.png" % e)
print("ok")
