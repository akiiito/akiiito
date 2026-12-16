"""
yt/make_ep10_assets.py ― 長編 第10話の素材（顔）
  二口女（ふたくちおんな）の前の顔：いそがしい会社員。目の下のくま・つかれた目（レイと同じ顔の位置 toki）
  二口女のうしろの口：後ろ頭にはる絵（大きな口・歯・舌。髪のすきまから見える）
  python3 yt/make_ep10_assets.py → yt/assets/face_futa_*.png / back_futa_*.png
  一つ目小僧（第3・6話）は yt/assets/face_kozo_*.png をそのまま使う
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (35, 30, 35, 255); IRIS = (95, 70, 60, 255); IRIS2 = (150, 115, 95, 255); LIP = (190, 110, 110, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def front(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("tired", "flat"), "talk": ("tired", "open"), "sad": ("sad", "wavy"), "sadtalk": ("sad", "open"),
                   "shock": ("wide", "o"), "shocktalk": ("wide", "open"), "cry": ("cry", "wavy"), "crytalk": ("cry", "open"),
                   "blink": ("shut", "flat"), "smile": ("happy", "smile"), "smiletalk": ("happy", "open"), "eat": ("shut", "eat")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 160, 390
        if eyes in ("tired", "sad", "wide", "cry"):
            r = 72 if eyes == "wide" else 62
            d.ellipse((cx - r, cy - r * 1.15, cx + r, cy + r * 1.15), fill=(255, 255, 255, 255))
            d.ellipse((cx - r * 0.78, cy - r * 0.95, cx + r * 0.78, cy + r), fill=IRIS); d.ellipse((cx - r * 0.5, cy - r * 0.3, cx + r * 0.5, cy + r * 0.85), fill=IRIS2)
            d.ellipse((cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35), fill=INK)
            d.ellipse((cx - r * 0.6, cy - r * 0.75, cx - r * 0.15, cy - r * 0.3), fill=(255, 255, 255, 230))
            if eyes == "tired":                                                   # 半分とじた、つかれたまぶた
                m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((cx - 90, cy - 110, cx + 90, cy - 22), fill=255); im.paste((0, 0, 0, 0), mask=m)
                d.line((cx - 80, cy - 22, cx + 80, cy - 22), fill=INK, width=14)
            else: d.arc((cx - r - 6, cy - r * 1.2, cx + r + 6, cy + r * 0.6), 200, 340, fill=INK, width=12)
            if eyes in ("sad", "cry"): d.line((cx + 80 * s, cy - 95, cx - 60 * s, cy - 130), fill=INK, width=12)
            else: d.arc((cx - 80, cy - 175, cx + 80, cy - 105), 200, 340, fill=INK, width=10)
            if eyes == "cry": dg.polygon([(cx - 14, cy + 80), (cx + 14, cy + 80), (cx + 24, H), (cx - 24, H)], fill=(140, 200, 255, 210))
        elif eyes == "shut": d.arc((cx - 62, cy - 20, cx + 62, cy + 40), 20, 160, fill=INK, width=12)
        elif eyes == "happy": d.arc((cx - 62, cy - 10, cx + 62, cy + 50), 200, 340, fill=INK, width=12)
        d.arc((cx - 55, cy + 85, cx + 55, cy + 120), 200, 340, fill=(140, 120, 150, 255), width=6)   # 目の下のくま
    my = 600
    if mouth == "flat": d.line((482, my, 542, my), fill=LIP, width=9)
    elif mouth == "smile": d.arc((462, my - 40, 562, my + 30), 20, 160, fill=LIP, width=9)
    elif mouth == "open": d.ellipse((478, my - 16, 546, my + 44), fill=(150, 60, 70, 255), outline=INK, width=6)
    elif mouth == "o": d.ellipse((494, my - 8, 530, my + 34), fill=(150, 60, 70, 255), outline=INK, width=6)
    elif mouth == "wavy": d.line([(462, my + 10), (487, my), (512, my + 10), (537, my), (562, my + 10)], fill=LIP, width=8)
    elif mouth == "eat":                                                          # ほおばる口（ほっぺがふくらむ）
        d.ellipse((470, my - 20, 554, my + 40), fill=(150, 60, 70, 255), outline=INK, width=6)
        d.polygon([(486, my - 8), (538, my - 8), (512, my + 26)], fill=(250, 250, 245, 255), outline=INK)      # おにぎり
        for s in (-1, 1): dg.ellipse((512 + s * 250 - 60, my - 90, 512 + s * 250 + 60, my - 30), fill=(255, 140, 140, 160))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((250 + k * 30, 150, 250 + k * 30, 270), fill=(90, 110, 200, 150), width=10)
    return im, g

def back(expr):
    """うしろの口（後ろ頭にはる）：大きな口・するどい歯・長い舌。sleep はとじてよだれ、tied は髪でふさがる"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    cx, cy = 512, 400; MO = (120, 20, 35, 255); TOOTH = (250, 248, 235, 255); TONG = (220, 70, 90, 255)
    if expr in ("grin", "smug"):
        d.chord((cx - 330, cy - 200, cx + 330, cy + 220), 0, 180, fill=MO, outline=INK, width=14)
        for k in range(9): x = cx - 300 + k * 75; d.polygon([(x, cy + 8), (x + 60, cy + 8), (x + 30, cy + 70)], fill=TOOTH, outline=INK)
        if expr == "smug": d.ellipse((cx + 60, cy + 90, cx + 190, cy + 200), fill=TONG, outline=INK, width=8)
    elif expr in ("shout", "chew"):
        h = 240 if expr == "shout" else 150
        d.ellipse((cx - 300, cy - h, cx + 300, cy + h), fill=MO, outline=INK, width=14)
        for k in range(8):
            x = cx - 250 + k * 66; d.polygon([(x, cy - h + 40), (x + 52, cy - h + 40), (x + 26, cy - h + 110)], fill=TOOTH, outline=INK)
            d.polygon([(x, cy + h - 40), (x + 52, cy + h - 40), (x + 26, cy + h - 110)], fill=TOOTH, outline=INK)
        if expr == "shout": d.ellipse((cx - 110, cy + 20, cx + 110, cy + 190), fill=TONG, outline=INK, width=8)
        else: d.ellipse((cx - 70, cy - 60, cx + 70, cy + 60), fill=(200, 140, 70, 255), outline=INK, width=8)          # ほおばったからあげ
    elif expr == "shock":
        d.ellipse((cx - 160, cy - 200, cx + 160, cy + 200), fill=MO, outline=INK, width=14)
        for k in range(4): x = cx - 120 + k * 62; d.polygon([(x, cy - 160), (x + 50, cy - 160), (x + 25, cy - 100)], fill=TOOTH, outline=INK)
    elif expr == "sleep":
        d.arc((cx - 320, cy - 120, cx + 320, cy + 120), 10, 170, fill=INK, width=18)
        dg.ellipse((cx + 180, cy + 60, cx + 240, cy + 180), fill=(170, 210, 255, 220))                                   # よだれ
    elif expr == "tied":
        d.line((cx - 300, cy, cx + 300, cy), fill=INK, width=18)
    return im, g

for e in ("base", "talk", "sad", "sadtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "smile", "smiletalk", "eat"):
    save(*front(e), "face_futa_%s.png" % e)
for e in ("grin", "smug", "shout", "chew", "shock", "sleep", "tied"):
    save(*back(e), "back_futa_%s.png" % e)
print("ok")
