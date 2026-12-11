"""
yt/make_ep5_assets.py ― 長編 第5話の素材（顔）
  河太郎（かわたろう・河童の大親分）：太いまゆ・ぎょろっとした目・大きな黄色いくちばし
  河童さん（ショート第25話の、ていねいな河童）：丸い目・小さいくちばし・ほおの赤み
  python3 yt/make_ep5_assets.py → yt/assets/face_kawataro_*.png / face_kappa_*.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (28, 30, 24, 255); BEAK = (250, 200, 60, 255); BEAKD = (200, 140, 30, 255); MOUTH = (120, 40, 40, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def beak(d, mode, big):
    """くちばし（上と下）。mode：closed / open / shout / smile / wavy"""
    k = 1.25 if big else 0.9; cx, y = 512, 560
    w, h = 120 * k, 50 * k
    if mode in ("open", "shout"):
        gap = 40 * k if mode == "open" else 80 * k
        d.polygon([(cx - w, y - h * 0.4 - gap / 2), (cx + w, y - h * 0.4 - gap / 2), (cx, y + h * 0.3 - gap / 2)], fill=BEAK, outline=INK)
        d.ellipse((cx - w * 0.75, y - gap / 2 - h * 0.1, cx + w * 0.75, y + gap / 2 + h * 0.2), fill=MOUTH, outline=INK, width=6)
        d.polygon([(cx - w * 0.8, y + gap / 2), (cx + w * 0.8, y + gap / 2), (cx, y + h * 1.0 + gap / 2)], fill=BEAKD, outline=INK)
    else:
        d.polygon([(cx - w, y - h * 0.5), (cx + w, y - h * 0.5), (cx + w * 0.5, y + h * 0.5), (cx, y + h * 0.9), (cx - w * 0.5, y + h * 0.5)], fill=BEAK, outline=INK)
        if mode == "closed": d.line([(cx - w * 0.9, y - h * 0.1), (cx + w * 0.9, y - h * 0.1)], fill=INK, width=7)
        elif mode == "smile": d.arc((cx - w * 0.9, y - h * 1.0, cx + w * 0.9, y + h * 0.4), 20, 160, fill=INK, width=8)
        elif mode == "frown": d.arc((cx - w * 0.8, y - h * 0.2, cx + w * 0.8, y + h * 1.2), 200, 340, fill=INK, width=8)
        elif mode == "wavy": d.line([(cx - w * 0.8, y), (cx - w * 0.4, y - 12), (cx, y), (cx + w * 0.4, y - 12), (cx + w * 0.8, y)], fill=INK, width=8)
        d.ellipse((cx - 30 * k, y - h * 0.45, cx - 16 * k, y - h * 0.3), fill=INK); d.ellipse((cx + 16 * k, y - h * 0.45, cx + 30 * k, y - h * 0.3), fill=INK)

def kawataro(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("glare", "closed"), "talk": ("glare", "open"), "angry": ("angry", "frown"), "angrytalk": ("angry", "shout"),
                   "smug": ("half", "smile"), "smugtalk": ("half", "open"), "shock": ("round", "wavy"), "shocktalk": ("round", "open"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "shout"), "blink": ("shut", "closed"), "soft": ("soft", "smile")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 170, 370
        if eyes in ("glare", "angry", "half", "soft"):
            d.ellipse((cx - 72, cy - 62, cx + 72, cy + 66), fill=(255, 255, 240, 255), outline=INK, width=9)
            pr = 26 if eyes != "angry" else 18
            d.ellipse((cx - pr, cy - pr + 8, cx + pr, cy + pr + 8), fill=INK)
            if eyes == "half": d.chord((cx - 72, cy - 62, cx + 72, cy + 66), 180, 360, fill=(70, 140, 80, 255), outline=INK, width=9)
            if eyes == "soft": d.chord((cx - 72, cy - 62, cx + 72, cy + 66), 190, 350, fill=(70, 140, 80, 255), outline=INK, width=9)
        elif eyes == "round":
            d.ellipse((cx - 80, cy - 74, cx + 80, cy + 80), fill=(255, 255, 255, 255), outline=INK, width=9); d.ellipse((cx - 10, cy, cx + 10, cy + 20), fill=INK)
        elif eyes == "cry":
            d.arc((cx - 66, cy - 10, cx + 66, cy + 60), 200, 340, fill=INK, width=14)
            dg.polygon([(cx - 16, cy + 50), (cx + 16, cy + 50), (cx + 26, H), (cx - 26, H)], fill=(140, 200, 255, 210))
        elif eyes == "shut": d.arc((cx - 66, cy - 20, cx + 66, cy + 50), 200, 340, fill=INK, width=14)
        if eyes == "angry": d.polygon([(cx - 100 * s, cy - 130), (cx + 90 * s, cy - 70), (cx + 90 * s, cy - 40), (cx - 100 * s, cy - 100)], fill=INK)
        elif eyes in ("cry", "round"): d.line([(cx - 70 * s, cy - 100), (cx + 70 * s, cy - 140)], fill=INK, width=20)
        else: d.line([(cx - 90, cy - 110), (cx + 90, cy - 105)], fill=INK, width=24)                   # 太いまゆ
    beak(d, mouth, True)
    if expr in ("angry", "angrytalk"): dg.ellipse((200, 100, 820, 560), fill=(255, 60, 60, 60))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((260 + k * 30, 160, 260 + k * 30, 280), fill=(90, 110, 200, 150), width=10)
    return im, g

def kappa(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("big", "smile"), "talk": ("big", "open"), "blink": ("shut", "smile"), "smile": ("happy", "smile"),
                   "smiletalk": ("happy", "open"), "shock": ("round", "wavy"), "sad": ("sad", "frown"), "cry": ("cry", "wavy"),
                   "crytalk": ("cry", "open"), "dizzy": ("dizzy", "wavy")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 160, 380
        if eyes == "big":
            d.ellipse((cx - 60, cy - 64, cx + 60, cy + 66), fill=(255, 255, 255, 255), outline=INK, width=8)
            d.ellipse((cx - 34, cy - 30, cx + 34, cy + 46), fill=(40, 70, 50, 255)); d.ellipse((cx - 22, cy - 22, cx, cy), fill=(255, 255, 255, 255))
        elif eyes == "happy": d.arc((cx - 55, cy - 10, cx + 55, cy + 60), 200, 340, fill=INK, width=14)
        elif eyes == "shut": d.line((cx - 50, cy + 16, cx + 50, cy + 16), fill=INK, width=12)
        elif eyes == "round": d.ellipse((cx - 58, cy - 58, cx + 58, cy + 62), fill=(255, 255, 255, 255), outline=INK, width=8); d.ellipse((cx - 10, cy, cx + 10, cy + 22), fill=INK)
        elif eyes == "sad":
            d.ellipse((cx - 50, cy - 40, cx + 50, cy + 56), fill=(255, 255, 255, 255), outline=INK, width=8); d.ellipse((cx - 24, cy - 6, cx + 24, cy + 46), fill=(40, 70, 50, 255))
            d.line([(cx - 50 * s, cy - 100), (cx + 40 * s, cy - 76)], fill=INK, width=10)
        elif eyes == "cry":
            d.arc((cx - 50, cy - 10, cx + 50, cy + 56), 200, 340, fill=INK, width=12)
            dg.polygon([(cx - 14, cy + 50), (cx + 14, cy + 50), (cx + 22, H), (cx - 22, H)], fill=(140, 200, 255, 210))
        elif eyes == "dizzy":
            for a in range(3): d.arc((cx - 50 + a * 14, cy - 40 + a * 12, cx + 50 - a * 14, cy + 50 - a * 12), 0, 300, fill=INK, width=7)
        dg.ellipse((cx - 55, cy + 90, cx + 55, cy + 140), fill=(255, 150, 160, 140))
    beak(d, mouth, False)
    return im, g

for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft"):
    save(*kawataro(e), "face_kawataro_%s.png" % e)
for e in ("base", "talk", "blink", "smile", "smiletalk", "shock", "sad", "cry", "crytalk", "dizzy"):
    save(*kappa(e), "face_kappa_%s.png" % e)
print("ok")
