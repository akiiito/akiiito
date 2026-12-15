"""
yt/make_ep4_assets.py ― 長編 第4話の素材（顔）
  唐傘（からかさ）：大きな1つ目・への字の口・長い赤い舌（昔話の唐傘お化けの形。顔は傘の布にはる）
  てるてる坊主：子どもがペンでかいたような、点の目と線の口
  python3 yt/make_ep4_assets.py → yt/assets/face_kasa_*.png / face_teru_*.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (30, 22, 26, 255); MOUTH = (110, 25, 40, 255); TONGUE = (225, 70, 90, 255); RED = (210, 40, 50, 255)

def save(im, g, name):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(OUT, name))

def kasa(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eye, mouth = {"base": ("glare", "grump"), "talk": ("glare", "open"), "angry": ("angry", "grump"), "angrytalk": ("angry", "shout"),
                  "smug": ("half", "grin"), "smugtalk": ("half", "open"), "shock": ("tiny", "wavy"), "shocktalk": ("tiny", "o"),
                  "cry": ("cry", "wavy"), "crytalk": ("cry", "shout"), "blink": ("shut", "grump"), "soft": ("soft", "small")}[expr]
    cx, cy, r = 512, 300, 165
    if eye in ("glare", "angry", "half", "tiny", "cry", "soft"):
        d.ellipse((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85), fill=(255, 252, 240, 255), outline=INK, width=12)
    if eye == "glare":
        d.ellipse((cx - 62, cy - 50, cx + 62, cy + 74), fill=(230, 160, 40, 255), outline=INK, width=6); d.ellipse((cx - 26, cy - 12, cx + 26, cy + 40), fill=INK)
        d.ellipse((cx - 50, cy - 40, cx - 22, cy - 12), fill=(255, 255, 255, 255))
        d.line([(cx - r - 10, cy - r * 0.95), (cx + r + 10, cy - r * 0.75)], fill=INK, width=22)              # 太いまゆ（1本）
    elif eye == "angry":
        d.ellipse((cx - 40, cy - 20, cx + 40, cy + 60), fill=(220, 40, 30, 255), outline=INK, width=6); d.ellipse((cx - 14, cy + 6, cx + 14, cy + 34), fill=INK)
        d.polygon([(cx - r - 20, cy - r * 1.15), (cx + r + 20, cy - r * 0.55), (cx + r + 20, cy - r * 0.35), (cx - r - 20, cy - r * 0.9)], fill=INK)
        for k in (-1, 1): d.line([(cx + k * 120, cy + 10), (cx + k * 80, cy + 40), (cx + k * 110, cy + 70)], fill=RED, width=6)   # 血走った目
    elif eye == "half":
        d.ellipse((cx - 52, cy - 10, cx + 52, cy + 80), fill=(230, 160, 40, 255), outline=INK, width=6); d.ellipse((cx - 20, cy + 22, cx + 20, cy + 62), fill=INK)
        d.chord((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85), 180, 360, fill=(160, 60, 80, 255), outline=INK, width=12)  # まぶたが半分
    elif eye == "tiny":
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=INK)
    elif eye == "cry":
        d.ellipse((cx - 62, cy - 30, cx + 62, cy + 80), fill=(230, 160, 40, 255), outline=INK, width=6); d.ellipse((cx - 26, cy + 4, cx + 26, cy + 56), fill=INK)
        d.ellipse((cx - 50, cy - 20, cx - 22, cy + 8), fill=(255, 255, 255, 255))
        d.line([(cx - r, cy - r * 0.7), (cx + r, cy - r * 1.05)], fill=INK, width=16)
        dg.polygon([(cx + 60, cy + 120), (cx + 100, cy + 120), (cx + 120, H), (cx + 40, H)], fill=(140, 200, 255, 200))
        dg.polygon([(cx - 100, cy + 120), (cx - 60, cy + 120), (cx - 40, H), (cx - 120, H)], fill=(140, 200, 255, 200))
    elif eye == "soft":
        d.ellipse((cx - 56, cy - 20, cx + 56, cy + 80), fill=(230, 160, 40, 255), outline=INK, width=6); d.ellipse((cx - 22, cy + 10, cx + 22, cy + 56), fill=INK)
        d.ellipse((cx - 44, cy - 10, cx - 20, cy + 14), fill=(255, 255, 255, 255))
        d.line([(cx - r, cy - r * 0.8), (cx + r, cy - r * 0.8)], fill=INK, width=14)
    elif eye == "shut":
        d.arc((cx - r, cy - 60, cx + r, cy + 100), 200, 340, fill=INK, width=16)
    my = 580
    if mouth == "grump":
        d.line([(400, my + 20), (512, my - 20), (624, my + 20)], fill=INK, width=14)
        d.rounded_rectangle((540, my + 2, 600, my + 170), 28, fill=TONGUE, outline=INK, width=6)          # 舌（いつも出ている）
    elif mouth == "small":
        d.arc((460, my - 30, 564, my + 20), 20, 160, fill=INK, width=10)
        d.rounded_rectangle((520, my + 8, 570, my + 110), 24, fill=TONGUE, outline=INK, width=6)
    elif mouth == "grin":
        d.chord((390, my - 60, 634, my + 50), 0, 180, fill=MOUTH, outline=INK, width=8)
        d.rounded_rectangle((520, my + 10, 590, my + 190), 30, fill=TONGUE, outline=INK, width=6)
    elif mouth in ("open", "o"):
        w = 90 if mouth == "open" else 60
        d.ellipse((512 - w, my - 50, 512 + w, my + 60), fill=MOUTH, outline=INK, width=8)
        d.rounded_rectangle((500, my + 10, 570, my + 200), 30, fill=TONGUE, outline=INK, width=6)
    elif mouth == "shout":
        d.polygon([(380, my - 60), (644, my - 60), (600, my + 70), (424, my + 70)], fill=MOUTH, outline=INK)
        d.rounded_rectangle((480, my + 20, 560, my + 230), 34, fill=TONGUE, outline=INK, width=6)
    elif mouth == "wavy":
        d.line([(420, my), (466, my - 16), (512, my), (558, my - 16), (604, my)], fill=INK, width=12)
        d.rounded_rectangle((520, my + 4, 576, my + 120), 26, fill=TONGUE, outline=INK, width=6)
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(4): dg.line((250 + k * 30, 120, 250 + k * 30, 240), fill=(90, 110, 200, 150), width=10)
    if expr in ("angry", "angrytalk"):
        dg.ellipse((260, 40, 760, 560), fill=(255, 60, 60, 60))
    return im, g

def teru(expr):
    """子どもがマジックでかいた顔（点の目・線の口）"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("dot", "smile"), "talk": ("dot", "o"), "smile": ("happy", "grin"), "smiletalk": ("happy", "o"),
                   "sad": ("sad", "frown"), "cry": ("cry", "wavy"), "crytalk": ("cry", "o"), "shock": ("big", "wavy"),
                   "blink": ("shut", "smile"), "brave": ("brave", "line"), "bravetalk": ("brave", "o")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 150, 360
        if eyes == "dot": d.ellipse((cx - 34, cy - 44, cx + 34, cy + 44), fill=INK); d.ellipse((cx - 18, cy - 30, cx - 2, cy - 12), fill=(255, 255, 255, 255))
        elif eyes == "big": d.ellipse((cx - 48, cy - 56, cx + 48, cy + 56), fill=(255, 255, 255, 255), outline=INK, width=10); d.ellipse((cx - 12, cy - 6, cx + 12, cy + 18), fill=INK)
        elif eyes == "happy": d.arc((cx - 50, cy - 30, cx + 50, cy + 50), 200, 340, fill=INK, width=16)
        elif eyes == "shut": d.line((cx - 46, cy + 10, cx + 46, cy + 10), fill=INK, width=14)
        elif eyes == "sad":
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 44), fill=INK)
            d.line([(cx - 50 * s, cy - 90), (cx + 40 * s, cy - 70)], fill=INK, width=12)
        elif eyes == "cry":
            d.arc((cx - 50, cy - 10, cx + 50, cy + 60), 200, 340, fill=INK, width=14)
            dg.polygon([(cx - 14, cy + 40), (cx + 14, cy + 40), (cx + 22, H), (cx - 22, H)], fill=(140, 200, 255, 210))
        elif eyes == "brave":
            d.ellipse((cx - 32, cy - 36, cx + 32, cy + 44), fill=INK); d.ellipse((cx - 16, cy - 22, cx, cy - 6), fill=(255, 255, 255, 255))
            d.line([(cx + 50 * s, cy - 100), (cx - 40 * s, cy - 76)], fill=INK, width=14)              # きりっとしたまゆ
        dg.ellipse((cx - 60, cy + 70, cx + 60, cy + 120), fill=(255, 150, 160, 120))
    my = 560
    if mouth == "smile": d.arc((440, my - 50, 584, my + 30), 20, 160, fill=INK, width=12)
    elif mouth == "grin": d.chord((430, my - 50, 594, my + 50), 0, 180, fill=MOUTH, outline=INK, width=8)
    elif mouth == "o": d.ellipse((478, my - 26, 546, my + 40), fill=MOUTH, outline=INK, width=8)
    elif mouth == "frown": d.arc((450, my, 574, my + 70), 200, 340, fill=INK, width=12)
    elif mouth == "wavy": d.line([(440, my + 6), (476, my - 10), (512, my + 6), (548, my - 10), (584, my + 6)], fill=INK, width=12)
    elif mouth == "line": d.line((466, my + 10, 558, my + 10), fill=INK, width=12)
    return im, g

def zoom(pair, k=1.35, cy=360):
    """傘の布は小さいので、顔の部分を拡大して画面いっぱいにする"""
    cw, ch = W / k, H / k; box = (int(512 - cw / 2), int(cy - ch / 2), int(512 + cw / 2), int(cy + ch / 2))
    return tuple(x.crop(box).resize((W, H), Image.LANCZOS) for x in pair)
for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft"):
    save(*zoom(kasa(e)), "face_kasa_%s.png" % e)
for e in ("base", "talk", "smile", "smiletalk", "sad", "cry", "crytalk", "shock", "blink", "brave", "bravetalk"):
    save(*teru(e), "face_teru_%s.png" % e)
print("ok")

# ================================================================ 2026-12-15 作り直し：雨女（あめおんな）の顔
#   ショート第28話（からかさお化け・傘袋）と被るので、悪役を唐傘から雨女に変えた（yt/shorts_overlap.md）
#   青みがかった灰色の目・半分とじたまぶた・目の下のくま・青白いくちびる・おでこにはりついた、ぬれた前髪
AINK = (30, 30, 45, 255); IRIS = (90, 120, 160, 255); IRIS2 = (150, 180, 210, 255); LIP = (150, 120, 160, 255)
def ame(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, mouth = {"base": ("half", "flat"), "talk": ("half", "open"), "angry": ("angry", "flat"), "angrytalk": ("angry", "shout"),
                   "smug": ("lazy", "smirk"), "smugtalk": ("lazy", "open"), "shock": ("wide", "o"), "shocktalk": ("wide", "open"),
                   "cry": ("cry", "wavy"), "crytalk": ("cry", "open"), "blink": ("shut", "flat"), "soft": ("soft", "smile"),
                   "softtalk": ("soft", "open")}[expr]
    for s in (-1, 1):
        cx, cy = 512 + s * 165, 390
        if eyes in ("half", "angry", "lazy", "wide", "cry", "soft"):
            top = {"half": cy - 30, "angry": cy - 20, "lazy": cy - 10, "wide": cy - 85, "cry": cy - 40, "soft": cy - 35}[eyes]
            d.ellipse((cx - 80, cy - 95, cx + 80, cy + 95), fill=(255, 255, 255, 255))
            d.ellipse((cx - 62, cy - 80, cx + 62, cy + 85), fill=IRIS); d.ellipse((cx - 40, cy - 30, cx + 40, cy + 75), fill=IRIS2)
            d.ellipse((cx - 28, cy - 30, cx + 28, cy + 30), fill=AINK)
            d.ellipse((cx - 45, cy - 60, cx - 15, cy - 25), fill=(255, 255, 255, 230))
            if eyes != "wide":                                                         # 半分とじたまぶた（肌の色で上をかくす）
                d.rectangle((cx - 100, cy - 140, cx + 100, top), fill=(0, 0, 0, 0))
                im2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(im2).rectangle((cx - 100, cy - 140, cx + 100, top), fill=(255, 255, 255, 255))
                im.paste((0, 0, 0, 0), mask=im2.split()[3])
            d.line((cx - 92, top + (8 if eyes != "angry" else -10 * s * -1), cx + 92, top - (0 if eyes != "angry" else 22 * s)), fill=AINK, width=16)   # まぶたの線
            if eyes == "angry": d.line((cx + 95 * s, cy - 125, cx - 70 * s, cy - 72), fill=AINK, width=14)        # 外が高く、内が低い（怒り）
            elif eyes == "cry": d.line((cx + 80 * s, cy - 80, cx - 60 * s, cy - 115), fill=AINK, width=12)       # 外が低く、内が高い（悲しみ）
            else: d.arc((cx - 90, cy - 170, cx + 90, cy - 90), 200, 340, fill=AINK, width=10)
        elif eyes == "shut": d.arc((cx - 70, cy - 30, cx + 70, cy + 40), 20, 160, fill=AINK, width=12)
        d.arc((cx - 60, cy + 85, cx + 60, cy + 125), 200, 340, fill=(120, 120, 160, 255), width=6)      # 目の下のくま
        if eyes == "cry":
            dg.polygon([(cx - 14, cy + 90), (cx + 14, cy + 90), (cx + 24, H), (cx - 24, H)], fill=(140, 200, 255, 210))
    my = 600
    if mouth == "flat": d.line((482, my, 542, my + 4), fill=LIP, width=9)
    elif mouth == "smirk": d.arc((470, my - 30, 560, my + 20), 20, 120, fill=LIP, width=9)
    elif mouth == "smile": d.arc((470, my - 30, 554, my + 20), 20, 160, fill=LIP, width=9)
    elif mouth == "open": d.ellipse((478, my - 18, 546, my + 40), fill=(110, 60, 90, 255), outline=AINK, width=6)
    elif mouth == "o": d.ellipse((492, my - 10, 532, my + 34), fill=(110, 60, 90, 255), outline=AINK, width=6)
    elif mouth == "shout": d.polygon([(450, my - 24), (574, my - 24), (550, my + 64), (474, my + 64)], fill=(110, 60, 90, 255), outline=AINK)
    elif mouth == "wavy": d.line([(462, my + 10), (487, my), (512, my + 10), (537, my), (562, my + 10)], fill=LIP, width=8)
    for x0, w in ((300, 40), (380, 30), (600, 34), (690, 42)):                       # ぬれた前髪（おでこにはりつく）
        d.polygon([(x0, 0), (x0 + w, 0), (x0 + w * 0.7, 210), (x0 + w * 0.4, 260), (x0 + w * 0.2, 200)], fill=(18, 18, 28, 255))
    if expr in ("angry", "angrytalk"): dg.ellipse((250, 140, 774, 560), fill=(80, 120, 255, 55))
    if expr in ("shock", "shocktalk", "cry", "crytalk"):
        for k in range(3): dg.line((250 + k * 30, 150, 250 + k * 30, 270), fill=(90, 110, 200, 150), width=10)
    return im, g
for e in ("base", "talk", "angry", "angrytalk", "smug", "smugtalk", "shock", "shocktalk", "cry", "crytalk", "blink", "soft", "softtalk"):
    save(*ame(e), "face_ame_%s.png" % e)
print("ame ok")
