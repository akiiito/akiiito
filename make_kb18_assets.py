"""
make_kb18_assets.py ― 第18話 本社編「店長、副業禁止です」（株式会社丑三ツ 社長＝この店の店長）
  店長の顔（つかれた目・目の下のくま）、シフト表（深夜はぜんぶ店長）、手書きの「本社」の貼り紙、
  防犯カメラのモニター、机の上の「社長」の札、名札
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
W, H = 1024, 768
INK = (30, 22, 20, 255); WHITE = (250, 250, 245, 255); KUMA = (110, 80, 130, 200); TEAR = (140, 210, 255, 235)

def tencho_face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    eyes, mouth = {"base": ("tired", "flat"), "talk": ("tired", "open"), "blink": ("shut", "flat"),
                   "bare": ("tired", "wry"), "baretalk": ("tired", "open"),           # バレた（気まずい笑い）
                   "shock": ("round", "o"), "sad": ("sad", "down"), "sadtalk": ("sad", "open"),
                   "cry": ("cry", "wave"), "crytalk": ("cry", "open"), "smile": ("happy", "smile")}[expr]
    for s in (-1, 1):
        cx = 512 + s * 165; cy = 360
        # 目の下のくま（どの顔にも）
        for k in range(2): d.arc((cx - 62, cy - 10 + k * 22, cx + 62, cy + 60 + k * 22), 20, 160, fill=KUMA, width=9)
        if eyes == "tired":                                                    # 半分とじた目
            d.chord((cx - 52, cy - 38, cx + 52, cy + 38), 0, 180, fill=WHITE); d.ellipse((cx - 17, cy - 4, cx + 17, cy + 30), fill=INK)
            d.line((cx - 56, cy, cx + 56, cy), fill=INK, width=12)
        elif eyes == "round":
            d.ellipse((cx - 54, cy - 48, cx + 54, cy + 48), fill=WHITE, outline=INK, width=6); d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=INK)
        elif eyes == "shut": d.line((cx - 52, cy + 6, cx + 52, cy + 6), fill=INK, width=12)
        elif eyes == "sad":
            d.chord((cx - 50, cy - 30, cx + 50, cy + 38), 0, 180, fill=WHITE); d.ellipse((cx - 15, cy + 6, cx + 15, cy + 34), fill=INK)
            d.line((cx - 54, cy + 4, cx + 54, cy + 4), fill=INK, width=10)
        elif eyes == "cry":
            d.arc((cx - 50, cy - 10, cx + 50, cy + 50), 200, 340, fill=INK, width=13)
            for k in range(3): d.ellipse((cx - 13, cy + 50 + 55 * k, cx + 13, cy + 88 + 55 * k), fill=TEAR)
        elif eyes == "happy":
            d.arc((cx - 50, cy - 20, cx + 50, cy + 60), 200, 340, fill=INK, width=13)
            d.ellipse((cx + 18 * s, cy + 40, cx + 40 * s if s > 0 else cx + 18 * s + 22, cy + 70), fill=TEAR)
        # 眉：八の字（こまり眉）
        yi, yo = (cy - 135, cy - 85) if eyes != "round" else (cy - 150, cy - 120)          # 内側が上がる（こまり眉）
        d.polygon([(cx - 85 * s, yi), (cx + 85 * s, yo), (cx + 85 * s, yo + 15), (cx - 85 * s, yi + 15)], fill=INK)
    my = 580
    if mouth == "flat": d.line((440, my, 584, my + 8), fill=INK, width=11)
    elif mouth == "wry":
        d.line([(430, my + 10), (480, my - 4), (540, my + 4), (600, my - 14)], fill=INK, width=11)
        d.ellipse((760, 210, 800, 270), fill=(140, 210, 255, 220))                # 冷や汗
    elif mouth == "open": d.chord((450, my - 30, 574, my + 60), 0, 180, fill=(90, 30, 35, 255), outline=INK, width=7)
    elif mouth == "o": d.ellipse((478, my - 20, 546, my + 50), fill=(90, 30, 35, 255), outline=INK, width=7)
    elif mouth == "down": d.arc((440, my, 584, my + 60), 205, 335, fill=INK, width=11)
    elif mouth == "wave": d.line([(430, my + 10), (470, my - 6), (512, my + 10), (554, my - 6), (594, my + 10)], fill=INK, width=11)
    elif mouth == "smile": d.arc((430, my - 50, 594, my + 30), 25, 155, fill=INK, width=11)
    # 無精ひげ
    rr = random.Random(18)
    for _ in range(70):
        x = 400 + rr.random() * 224; y = 640 + rr.random() * 80
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(80, 70, 70, 140))
    im.save(os.path.join(A, "face_tencho_%s.png" % expr))
for e in ("base", "talk", "blink", "bare", "baretalk", "shock", "sad", "sadtalk", "cry", "crytalk", "smile"): tencho_face(e)

# シフト表：深夜の行がぜんぶ「店長」
im = Image.new("RGBA", (900, 640), (250, 250, 246, 255)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 899, 639), outline=(60, 60, 60, 255), width=8)
ctext(d, (300, 70), "12月　シフト表", 54, (20, 20, 20, 255))
days = ["月", "火", "水", "木", "金", "土", "日"]; rows = [("朝", ["山田", "山田", "佐藤", "山田", "佐藤", "店長", "店長"]),
                                                        ("昼", ["鈴木", "店長", "鈴木", "鈴木", "店長", "店長", "店長"]),
                                                        ("夕", ["店長", "田中", "店長", "田中", "店長", "店長", "店長"]),
                                                        ("深夜", ["店長"] * 7)]
x0, y0, cw, rh = 140, 150, 108, 105
for k, dd in enumerate(days): ctext(d, (x0 + cw * k + cw / 2, y0 + 25), dd, 36, (40, 40, 40, 255))
for r, (nm, cells) in enumerate(rows):
    y = y0 + 55 + r * rh
    d.line((20, y, 880, y), fill=(120, 120, 120, 255), width=3)
    ctext(d, (80, y + rh / 2), nm, 40 if nm != "深夜" else 44, (20, 20, 20, 255) if nm != "深夜" else (200, 30, 30, 255))
    for k, c in enumerate(cells):
        col = (200, 30, 30, 255) if c == "店長" else (40, 40, 40, 255)
        if nm == "深夜": d.rectangle((x0 + cw * k + 4, y + 6, x0 + cw * (k + 1) - 4, y + rh - 6), fill=(255, 220, 220, 255))
        ctext(d, (x0 + cw * k + cw / 2, y + rh / 2), c, 34, col)
for k in range(8): d.line((x0 + cw * k, y0, x0 + cw * k, y0 + 55 + 4 * rh), fill=(120, 120, 120, 255), width=3)
# 付箋「深夜バイト募集中（応募0件）」
st = Image.new("RGBA", (230, 140), (255, 236, 120, 255)); sd = ImageDraw.Draw(st)
ctext(sd, (115, 45), "深夜バイト", 36, (40, 30, 20, 255)); ctext(sd, (115, 100), "募集中", 40, (200, 30, 30, 255))
st = st.rotate(8, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (630, 4))
im.save(os.path.join(A, "kb18_shift.png"))

# 手書きの貼り紙「株式会社 丑三ツ 本社」（コピー用紙＋テープ）
im = Image.new("RGBA", (700, 500), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.polygon([(20, 30), (680, 12), (690, 480), (12, 490)], fill=(252, 252, 248, 255))
for (x, y) in ((40, 30), (650, 20)): d.rectangle((x - 50, y - 18, x + 50, y + 18), fill=(230, 220, 170, 200))
ctext(d, (350, 150), "株式会社 丑三ツ", 64, (30, 30, 40, 255))
ctext(d, (350, 300), "本 社", 150, (170, 20, 30, 255))
ctext(d, (350, 430), "（店の事務所）", 40, (90, 90, 100, 255))
im = im.rotate(-3, expand=False, resample=Image.BICUBIC)
im.save(os.path.join(A, "kb18_honsha.png"))

# 防犯カメラのモニター（4分割）
im = Image.new("RGBA", (800, 600), (10, 14, 20, 255)); d = ImageDraw.Draw(im)
rr = random.Random(5)
for k, lab in enumerate(("CAM1 レジ", "CAM2 入口", "CAM3 たな", "CAM4 駐車場")):
    x, y = (k % 2) * 400, (k // 2) * 300
    d.rectangle((x + 6, y + 6, x + 394, y + 294), fill=(40, 60, 64, 255))
    d.rectangle((x + 6, y + 200, x + 394, y + 294), fill=(70, 80, 86, 255))
    for j in range(5): d.rectangle((x + 30 + j * 70, y + 70, x + 80 + j * 70, y + 200), fill=(60 + rr.randrange(60), 90, 90, 255))
    d.text((x + 16, y + 14), lab, font=font(26), fill=(230, 240, 230, 255))
    d.text((x + 300, y + 14), "● REC", font=font(22), fill=(255, 60, 60, 255))
d.text((560, 560), "02:00:00", font=font(30), fill=(230, 240, 230, 255))
im.save(os.path.join(A, "kb18_monitor.png"))

# 机の上の札「社長」（段ボールに手書き）
im = Image.new("RGBA", (500, 200), (190, 150, 100, 255)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 499, 199), outline=(140, 100, 60, 255), width=8)
ctext(d, (250, 105), "社　長", 110, (30, 25, 20, 255))
im.save(os.path.join(A, "kb18_shacho_fuda.png"))

# 名札「店長」
im = Image.new("RGBA", (300, 120), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 299, 119), outline=(40, 140, 80, 255), width=8); d.rectangle((0, 0, 299, 34), fill=(40, 140, 80, 255))
ctext(d, (150, 18), "STORE MANAGER", 20, (255, 255, 255, 255)); ctext(d, (150, 78), "店　長", 52, (20, 20, 20, 255))
im.save(os.path.join(A, "kb18_nafuda.png")); print("ok")
