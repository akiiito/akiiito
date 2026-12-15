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

# ================================================================ 2026-12-15 作り直し：川獺（かわうそ）の顔
#   猫又はショート第33話「袋は、ご利用ですか」と被るので、客を川獺（川に住む、魚の好きな妖怪）に変えた（yt/shorts_overlap.md）
#   丸い黒目・小さな黒い鼻・ひげ（左右３本）・すました口。レイ（toki）と同じ顔の位置
OINK = (40, 30, 30, 255); OEYE = (45, 30, 25, 255); OLIP = (150, 80, 80, 255)
def kawa(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("round", "flat"), "talk": ("round", "open"), "angry": ("angry", "flat"), "angrytalk": ("angry", "shout"),
                   "smug": ("half", "smirk"), "smugtalk": ("half", "open"), "shock": ("wide", "o"), "shocktalk": ("wide", "open"),
                   "sad": ("sad", "wavy"), "cry": ("cry", "wavy"), "crytalk": ("cry", "open"), "blink": ("shut", "smile"), "soft": ("soft", "smile")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 160, 390
        if eyes in ("round", "angry", "half", "wide", "sad", "cry"):
            r = 78 if eyes == "wide" else 64
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=OEYE)
            d.ellipse((cx - r * 0.55, cy - r * 0.62, cx - r * 0.1, cy - r * 0.15), fill=(255, 255, 255, 255)); d.ellipse((cx + r * 0.2, cy + r * 0.25, cx + r * 0.45, cy + r * 0.5), fill=(255, 255, 255, 230))
            if eyes == "half":
                m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((cx - 90, cy - 100, cx + 90, cy - 8), fill=255); im.paste((0, 0, 0, 0), mask=m)
                d.line((cx - 80, cy - 8, cx + 80, cy - 8), fill=OINK, width=14)
            if eyes == "angry": d.line((cx + 95 * s, cy - 120, cx - 60 * s, cy - 72), fill=OINK, width=14)       # 外が高く、内が低い（怒り）
            elif eyes in ("sad", "cry"): d.line((cx + 80 * s, cy - 80, cx - 60 * s, cy - 112), fill=OINK, width=12)   # 外が低く、内が高い（悲しみ）
            else: d.arc((cx - 80, cy - 160, cx + 80, cy - 80), 200, 340, fill=OINK, width=10)
            if eyes == "cry": dg.polygon([(cx - 14, cy + 70), (cx + 14, cy + 70), (cx + 24, H), (cx - 24, H)], fill=(140, 200, 255, 210))
        elif eyes == "shut": d.arc((cx - 60, cy - 30, cx + 60, cy + 40), 20, 160, fill=OINK, width=12)
        elif eyes == "soft": d.arc((cx - 60, cy - 10, cx + 60, cy + 50), 200, 340, fill=OINK, width=12)
        for k, dy in enumerate((-18, 0, 18)):                                     # ひげ
            d.line((512 + s * 90, 545 + dy, 512 + s * (300 + 10 * k), 525 + dy * 1.8), fill=(70, 50, 45, 255), width=5)
    d.ellipse((490, 500, 534, 532), fill=(35, 25, 25, 255))                            # 鼻
    my = 590
    if mouth == "flat": d.arc((470, my - 30, 512, my + 10), 20, 160, fill=OINK, width=7); d.arc((512, my - 30, 554, my + 10), 20, 160, fill=OINK, width=7)
    elif mouth == "smirk": d.arc((470, my - 30, 512, my + 10), 20, 160, fill=OINK, width=7); d.arc((512, my - 40, 560, my + 5), 20, 140, fill=OINK, width=7)
    elif mouth == "smile": d.arc((462, my - 40, 562, my + 30), 20, 160, fill=OINK, width=8)
    elif mouth == "open": d.ellipse((478, my - 14, 546, my + 46), fill=(140, 60, 60, 255), outline=OINK, width=6)
    elif mouth == "o": d.ellipse((492, my - 6, 532, my + 36), fill=(140, 60, 60, 255), outline=OINK, width=6)
    elif mouth == "shout": d.polygon([(450, my - 20), (574, my - 20), (550, my + 64), (474, my + 64)], fill=(140, 60, 60, 255), outline=OINK)
    elif mouth == "wavy": d.line([(462, my + 10), (487, my), (512, my + 10), (537, my), (562, my + 10)], fill=OINK, width=8)
    if expr in ("angry", "angrytalk"): dg.ellipse((250, 140, 774, 560), fill=(255, 80, 60, 50))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((250 + k * 30, 150, 250 + k * 30, 270), fill=(90, 110, 200, 150), width=10)
    return im, g
for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "sad", "cry", "crytalk", "blink", "soft"):
    save(*kawa(e), "face_kawauso_%s.png" % e)
print("kawauso ok")
