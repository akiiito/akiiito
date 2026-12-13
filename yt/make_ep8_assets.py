"""
yt/make_ep8_assets.py ― 長編 第8話の素材（顔）
  山彦（やまびこ・言ったことをぜんぶまねする客）：まんまるの目・大きな口（声を返すので、口が大きい）・毛のふち
  python3 yt/make_ep8_assets.py → yt/assets/face_yama_*.png
  河童さん（第5話の再登場）は yt/assets/face_kappa_*.png をそのまま使う
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (34, 26, 22, 255); MOUTH = (130, 35, 45, 255); TONGUE = (230, 100, 110, 255); WHITE = (255, 255, 255, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def yama(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("round", "smile"), "talk": ("round", "open"), "angry": ("angry", "teeth"), "angrytalk": ("angry", "shout"),
                   "smug": ("half", "grin"), "smugtalk": ("half", "big"), "shock": ("tiny", "o"), "shocktalk": ("tiny", "big"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "open"), "blink": ("shut", "smile"), "soft": ("soft", "smile"),
                   "whisper": ("round", "small")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 160, 360
        if eyes in ("round", "half", "soft", "angry"):
            d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=WHITE, outline=INK, width=9)
            pr = 34 if eyes != "angry" else 22
            d.ellipse((cx - pr, cy - pr + 6, cx + pr, cy + pr + 6), fill=INK); d.ellipse((cx - pr + 6, cy - pr + 8, cx - pr + 22, cy - pr + 24), fill=WHITE)
            if eyes == "half": d.chord((cx - 72, cy - 72, cx + 72, cy + 72), 180, 360, fill=(150, 105, 70, 255), outline=INK, width=9)
            if eyes == "soft": d.chord((cx - 72, cy - 72, cx + 72, cy + 60), 185, 355, fill=(150, 105, 70, 255), outline=INK, width=9)
            if eyes == "angry": d.line([(cx - 90 * s, cy - 110), (cx + 70 * s, cy - 60)], fill=INK, width=16)
        elif eyes == "tiny": d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=WHITE, outline=INK, width=9); d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=INK)
        elif eyes == "shut": d.arc((cx - 60, cy - 20, cx + 60, cy + 50), 200, 340, fill=INK, width=12)
        elif eyes == "cry":
            d.arc((cx - 60, cy - 10, cx + 60, cy + 60), 200, 340, fill=INK, width=12)
            dg.polygon([(cx - 14, cy + 50), (cx + 14, cy + 50), (cx + 22, H), (cx - 22, H)], fill=(140, 200, 255, 210))
        dg.ellipse((cx - 55, cy + 95, cx + 55, cy + 140), fill=(255, 150, 140, 110))
    d.ellipse((492, 470, 532, 505), fill=INK)                                                                   # 鼻
    my = 580
    if mouth == "smile": d.arc((420, my - 50, 604, my + 40), 20, 160, fill=INK, width=10)
    elif mouth == "small": d.ellipse((492, my - 6, 532, my + 24), fill=MOUTH, outline=INK, width=6)
    elif mouth == "open": d.ellipse((440, my - 30, 584, my + 80), fill=MOUTH, outline=INK, width=8); d.ellipse((470, my + 30, 554, my + 76), fill=TONGUE)
    elif mouth == "big": d.ellipse((400, my - 50, 624, my + 120), fill=MOUTH, outline=INK, width=9); d.ellipse((450, my + 50, 574, my + 116), fill=TONGUE)   # 大きな口（声を返す）
    elif mouth == "grin": d.chord((410, my - 50, 614, my + 70), 0, 180, fill=MOUTH, outline=INK, width=8); d.rectangle((440, my + 4, 584, my + 22), fill=WHITE)
    elif mouth == "teeth": d.rectangle((430, my, 594, my + 40), fill=WHITE, outline=INK, width=6); [d.line((x, my, x, my + 40), fill=INK, width=4) for x in range(457, 594, 27)]
    elif mouth == "shout": d.polygon([(410, my - 40), (614, my - 40), (580, my + 110), (444, my + 110)], fill=MOUTH, outline=INK)
    elif mouth == "o": d.ellipse((480, my - 10, 544, my + 56), fill=MOUTH, outline=INK, width=6)
    elif mouth == "wavy": d.line([(450, my + 14), (481, my), (512, my + 14), (543, my), (574, my + 14)], fill=INK, width=8)
    if expr in ("angry", "angrytalk"): dg.ellipse((250, 120, 774, 600), fill=(255, 60, 60, 55))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((240 + k * 30, 140, 240 + k * 30, 260), fill=(90, 110, 200, 150), width=10)
    return im, g

for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft", "whisper"):
    save(*yama(e), "face_yama_%s.png" % e)
print("ok")
