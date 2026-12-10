"""
yt/make_ep1_assets.py ― YouTube 長編 第1話「お客様は、神様ですか？」の素材
  貧乏神（自称・神様）の顔：白くて太いまゆ・小さい目・目の下のくま・しわ・白いあごひげ
  表情：base talk blink angry angrytalk grin grintalk shock shocktalk cry crytalk eat
  python3 yt/make_ep1_assets.py  → yt/assets/face_binbo_*.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1024, 768
INK = (45, 35, 35, 255); MOUTH = (95, 40, 45, 255); BROW = (238, 236, 228, 255); BROWL = (150, 145, 140, 255)
BEARD = (236, 234, 226, 255)

def brow(d, cx, cy, s, kind):
    # 太くて白い、ぼさぼさのまゆ（輪郭は灰色）
    if kind == "angry": pts = [(cx - 110 * s, cy - 150), (cx + 70 * s, cy - 95), (cx + 75 * s, cy - 60), (cx - 105 * s, cy - 110)]
    elif kind == "sad": pts = [(cx - 105 * s, cy - 95), (cx + 75 * s, cy - 150), (cx + 80 * s, cy - 115), (cx - 100 * s, cy - 60)]
    elif kind == "up": pts = [(cx - 100 * s, cy - 165), (cx + 80 * s, cy - 170), (cx + 80 * s, cy - 130), (cx - 100 * s, cy - 125)]
    else: pts = [(cx - 105 * s, cy - 120), (cx + 75 * s, cy - 125), (cx + 78 * s, cy - 88), (cx - 100 * s, cy - 82)]
    d.polygon(pts, fill=BROW, outline=BROWL, width=6)
    for k in range(6):                                                  # 毛先
        x = pts[0][0] + (pts[1][0] - pts[0][0]) * k / 5; y = pts[0][1] + (pts[1][1] - pts[0][1]) * k / 5
        d.line((x, y + 6, x - 14 * s, y - 22), fill=BROWL, width=5)

def eye(d, cx, cy, s, kind):
    if kind == "small":                                                # 小さい、しょぼっとした目
        d.ellipse((cx - 34, cy - 10, cx + 34, cy + 46), fill=(250, 248, 240, 255), outline=INK, width=7)
        d.ellipse((cx - 16, cy + 4, cx + 16, cy + 38), fill=INK)
        d.line((cx - 55, cy - 8, cx + 50, cy - 4), fill=INK, width=12)          # 重いまぶた
    elif kind == "glare":                                              # にらむ
        d.polygon([(cx - 60, cy - 5 + 18 * s * 0), (cx + 55, cy + 5), (cx + 45, cy + 45), (cx - 50, cy + 45)], fill=(250, 248, 240, 255), outline=INK)
        d.ellipse((cx - 12, cy + 10, cx + 12, cy + 38), fill=(170, 30, 30, 255))
        d.line((cx - 65, cy - 8 - 14 * s, cx + 60, cy + 14 * s), fill=INK, width=14)
    elif kind == "round":                                              # おどろき
        d.ellipse((cx - 55, cy - 40, cx + 55, cy + 70), fill=(255, 255, 255, 255), outline=INK, width=9)
        d.ellipse((cx - 9, cy + 6, cx + 9, cy + 26), fill=INK)
    elif kind == "shut":
        d.arc((cx - 50, cy - 20, cx + 50, cy + 50), 200, 340, fill=INK, width=11)
    elif kind == "grin":                                               # にやり（細い目）
        d.arc((cx - 55, cy - 10, cx + 55, cy + 60), 200, 340, fill=INK, width=12)
    elif kind == "cry":                                                # 泣き：ぎゅっと閉じた目＋なみだ
        d.line([(cx - 50, cy + 5), (cx, cy + 28), (cx + 50, cy + 5)], fill=INK, width=12)

def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); dg = ImageDraw.Draw(g)
    eyes, br, mouth = {"base": ("small", "flat", "frown"), "talk": ("small", "flat", "open"), "blink": ("shut", "flat", "frown"),
                       "angry": ("glare", "angry", "teeth"), "angrytalk": ("glare", "angry", "shout"),
                       "grin": ("grin", "angry", "grin"), "grintalk": ("grin", "angry", "laugh"),
                       "shock": ("round", "up", "wavy"), "shocktalk": ("round", "up", "o"),
                       "cry": ("cry", "sad", "wavy"), "crytalk": ("cry", "sad", "open"), "eat": ("cry", "sad", "chew")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 160; cy = 380
        dg.ellipse((cx - 70, cy + 55, cx + 70, cy + 100), fill=(110, 90, 130, 110))          # 目の下のくま（貧乏の疲れ）
        brow(d, cx, cy, -s, br); eye(d, cx, cy, s, eyes)
        if eyes == "cry":
            dg.polygon([(cx - 20, cy + 30), (cx + 20, cy + 30), (cx + 28, 768), (cx - 28, 768)], fill=(140, 200, 255, 170))   # なみだの川
    for s in (-1, 1):                                                  # ほうれい線
        d.line([(512 + s * 80, 515), (512 + s * 100, 560), (512 + s * 95, 600)], fill=(150, 120, 110, 255), width=5)
    d.line((380, 250, 460, 245), fill=(170, 140, 130, 255), width=4); d.line((560, 245, 640, 250), fill=(170, 140, 130, 255), width=4)   # 額のしわ（まゆの上）
    my = 590
    if mouth == "frown": d.arc((470, my, 554, my + 40), 200, 340, fill=INK, width=9)
    elif mouth == "open": d.ellipse((482, my - 12, 542, my + 32), fill=MOUTH, outline=INK, width=6)
    elif mouth == "teeth":
        d.rectangle((462, my - 8, 562, my + 26), fill=(245, 240, 225, 255), outline=INK, width=6)
        for x in range(482, 562, 20): d.line((x, my - 8, x, my + 26), fill=INK, width=4)
    elif mouth == "shout":
        d.polygon([(450, my - 30), (574, my - 30), (552, my + 50), (472, my + 50)], fill=MOUTH, outline=INK)
        d.rectangle((462, my - 26, 562, my - 10), fill=(245, 240, 225, 255))
    elif mouth == "grin":
        d.chord((440, my - 50, 584, my + 40), 0, 180, fill=(245, 240, 225, 255), outline=INK, width=6)
        d.rectangle((520, my - 6, 540, my + 18), fill=MOUTH)                            # 歯が1本ない
    elif mouth == "laugh":
        d.chord((440, my - 50, 584, my + 60), 0, 180, fill=MOUTH, outline=INK, width=6)
        d.rectangle((452, my - 6, 572, my + 8), fill=(245, 240, 225, 255))
    elif mouth == "wavy": d.line([(470, my + 10), (491, my - 2), (512, my + 10), (533, my - 2), (554, my + 10)], fill=INK, width=8)
    elif mouth == "o": d.ellipse((490, my - 22, 534, my + 30), fill=MOUTH, outline=INK, width=6)
    elif mouth == "chew":
        d.ellipse((470, my - 5, 554, my + 25), fill=MOUTH, outline=INK, width=6)
        dg.ellipse((380, 500, 450, 545), fill=(255, 150, 150, 140)); dg.ellipse((574, 500, 644, 545), fill=(255, 150, 150, 140))
    # 白いあごひげ（口の下から、あごへ）
    d.polygon([(440, my + 58), (584, my + 58), (560, 740), (512, 768), (464, 740)], fill=BEARD, outline=BROWL)
    for x in range(460, 570, 22): d.line((x, my + 70, x + 6, 740), fill=BROWL, width=3)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(10))); out.alpha_composite(im)
    out.save(os.path.join(OUT, "face_binbo_%s.png" % expr))

for e in ("base", "talk", "blink", "angry", "angrytalk", "grin", "grintalk", "shock", "shocktalk", "cry", "crytalk", "eat"): face(e)
print("ok")
