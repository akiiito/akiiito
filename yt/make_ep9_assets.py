"""
yt/make_ep9_assets.py ― 長編 第9話の素材（顔）
  提灯お化け（ちょうちんおばけ・この店は暗すぎると怒る客）：大きなひとつ目・横に裂けた口・長い舌（提灯の紙にはる）
  python3 yt/make_ep9_assets.py → yt/assets/face_chochin_*.png
  小豆洗い（第7話）・透明人間（第1・7話）は前の素材をそのまま使う
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (40, 20, 16, 255); MOUTH = (110, 25, 20, 255); TONGUE = (220, 60, 70, 255); WHITE = (255, 252, 235, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def chochin(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eye, mouth = {"base": ("glare", "grin"), "talk": ("glare", "open"), "angry": ("angry", "teeth"), "angrytalk": ("angry", "shout"),
                  "smug": ("half", "grin"), "smugtalk": ("half", "open"), "shock": ("tiny", "wavy"), "shocktalk": ("tiny", "o"),
                  "cry": ("cry", "wavy"), "crytalk": ("cry", "shout"), "blink": ("shut", "grin"), "soft": ("soft", "smile")}[expr]
    cx, cy, r = 512, 300, 150
    if eye in ("glare", "angry", "half", "tiny", "cry", "soft"):
        d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=WHITE, outline=INK, width=12)
    if eye == "glare":
        d.ellipse((cx - 55, cy - 50, cx + 55, cy + 60), fill=(200, 60, 30, 255), outline=INK, width=6); d.ellipse((cx - 24, cy - 16, cx + 24, cy + 32), fill=INK)
        d.line([(cx - r, cy - r * 0.95), (cx + r, cy - r * 0.8)], fill=INK, width=20)
    elif eye == "angry":
        d.ellipse((cx - 36, cy - 20, cx + 36, cy + 50), fill=(230, 40, 20, 255), outline=INK, width=6); d.ellipse((cx - 12, cy + 4, cx + 12, cy + 30), fill=INK)
        d.polygon([(cx - r - 20, cy - r * 1.15), (cx + r + 20, cy - r * 0.55), (cx + r + 20, cy - r * 0.35), (cx - r - 20, cy - r * 0.9)], fill=INK)
    elif eye == "half":
        d.ellipse((cx - 50, cy - 10, cx + 50, cy + 70), fill=(200, 60, 30, 255), outline=INK, width=6); d.ellipse((cx - 18, cy + 16, cx + 18, cy + 54), fill=INK)
        d.chord((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), 180, 360, fill=(230, 150, 60, 255), outline=INK, width=12)
    elif eye == "tiny": d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=INK)
    elif eye == "cry":
        d.ellipse((cx - 50, cy - 20, cx + 50, cy + 70), fill=(200, 60, 30, 255), outline=INK, width=6); d.ellipse((cx - 20, cy + 6, cx + 20, cy + 50), fill=INK)
        d.line([(cx - r, cy - r * 0.6), (cx + r, cy - r * 0.95)], fill=INK, width=14)
        dg.polygon([(cx + 60, cy + 100), (cx + 100, cy + 100), (cx + 120, H), (cx + 40, H)], fill=(140, 200, 255, 200))
        dg.polygon([(cx - 100, cy + 100), (cx - 60, cy + 100), (cx - 40, H), (cx - 120, H)], fill=(140, 200, 255, 200))
    elif eye == "soft":
        d.ellipse((cx - 48, cy - 16, cx + 48, cy + 70), fill=(200, 60, 30, 255), outline=INK, width=6); d.ellipse((cx - 18, cy + 10, cx + 18, cy + 50), fill=INK)
        d.line([(cx - r, cy - r * 0.75), (cx + r, cy - r * 0.75)], fill=INK, width=12)
    elif eye == "shut": d.arc((cx - r, cy - 50, cx + r, cy + 90), 200, 340, fill=INK, width=16)
    my = 570
    if mouth == "grin":
        d.chord((330, my - 70, 694, my + 60), 0, 180, fill=MOUTH, outline=INK, width=9)
        d.rounded_rectangle((540, my + 20, 610, my + 200), 30, fill=TONGUE, outline=INK, width=6)                    # 長い舌
    elif mouth == "smile": d.arc((400, my - 50, 624, my + 40), 20, 160, fill=INK, width=10); d.rounded_rectangle((520, my + 10, 570, my + 110), 24, fill=TONGUE, outline=INK, width=5)
    elif mouth in ("open", "o"):
        w = 140 if mouth == "open" else 70
        d.ellipse((512 - w, my - 50, 512 + w, my + 70), fill=MOUTH, outline=INK, width=8)
        d.rounded_rectangle((490, my + 20, 570, my + 220), 32, fill=TONGUE, outline=INK, width=6)
    elif mouth == "teeth":
        d.rectangle((360, my - 20, 664, my + 30), fill=WHITE, outline=INK, width=6); [d.line((x, my - 20, x, my + 30), fill=INK, width=4) for x in range(398, 664, 38)]
    elif mouth == "shout":
        d.polygon([(340, my - 70), (684, my - 70), (630, my + 80), (394, my + 80)], fill=MOUTH, outline=INK)
        d.rounded_rectangle((470, my + 30, 560, my + 240), 34, fill=TONGUE, outline=INK, width=6)
    elif mouth == "wavy":
        d.line([(400, my), (456, my - 18), (512, my), (568, my - 18), (624, my)], fill=INK, width=12)
        d.rounded_rectangle((520, my + 4, 576, my + 120), 26, fill=TONGUE, outline=INK, width=6)
    if expr in ("angry", "angrytalk"): dg.ellipse((250, 60, 774, 560), fill=(255, 80, 40, 60))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(4): dg.line((240 + k * 30, 120, 240 + k * 30, 240), fill=(90, 110, 200, 150), width=10)
    return im, g

def zoom(pair, k=1.3, cy=380):
    cw, ch = W / k, H / k; box = (int(512 - cw / 2), int(cy - ch / 2), int(512 + cw / 2), int(cy + ch / 2))
    return tuple(x.crop(box).resize((W, H), Image.LANCZOS) for x in pair)
for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft"):
    save(*zoom(chochin(e)), "face_chochin_%s.png" % e)
print("ok")
