"""make_jinmen_faces.py ― 深夜コンビニ第2話：人面犬（jinmen）の顔。犬の頭に貼る「疲れた中年男性の顔」。
  base（死んだ目）/talk/angry/angrytalk/shock/dizzy/heart/smile"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
W_, H_ = 512, 512
SKIN = (226, 184, 150, 255); LINE = (40, 26, 20, 255)
def base_face():
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((76, 60, 436, 470), fill=SKIN)                                  # 顔（犬の毛の中に人の顔）
    r = random.Random(3)
    for k in range(900):                                                     # ひげそり跡
        x, y = r.uniform(120, 392), r.uniform(320, 455)
        if ((x - 256) / 170) ** 2 + ((y - 265) / 205) ** 2 < 0.95: d.point((x, y), fill=(90, 80, 75, 200))
    im = im.filter(ImageFilter.GaussianBlur(0.6)); d = ImageDraw.Draw(im)
    d.polygon([(256, 240), (226, 318), (240, 330), (272, 330), (286, 318)], fill=(214, 166, 130, 255))   # 鼻
    d.arc((222, 300, 262, 336), 200, 340, fill=LINE, width=4); d.arc((250, 300, 290, 336), 200, 340, fill=LINE, width=4)
    for x in (126, 386): d.ellipse((x - 22, 190, x + 22, 250), fill=(206, 160, 128, 255))   # 頬骨の影
    for y in (120, 136): d.arc((170, y, 342, y + 40), 200, 340, fill=(180, 140, 110, 255), width=3)    # おでこのしわ
    return im
def eyes(d, kind):
    for cx, s in ((180, -1), (332, 1)):
        if kind in ("base", "talk"):                                         # 死んだ目（半目＋くま）
            d.ellipse((cx - 34, 196, cx + 34, 236), fill=(250, 248, 240, 255), outline=LINE, width=4)
            d.ellipse((cx - 11, 206, cx + 11, 230), fill=LINE)
            d.rectangle((cx - 38, 186, cx + 38, 213), fill=SKIN); d.line((cx - 36, 213, cx + 36, 213), fill=LINE, width=6)
            d.arc((cx - 32, 226, cx + 32, 256), 20, 160, fill=(150, 110, 100, 255), width=4)
            d.line((cx - 42, 176 + 8 * s * 0, cx + 42, 180), fill=LINE, width=12)                  # 太い眉
        elif kind in ("angry", "angrytalk"):
            d.ellipse((cx - 32, 196, cx + 32, 236), fill=(250, 248, 240, 255), outline=LINE, width=4)
            d.ellipse((cx - 9, 206, cx + 9, 226), fill=LINE)
            d.line((cx - 44, 170 if s < 0 else 196, cx + 44, 196 if s < 0 else 170), fill=LINE, width=14)
            d.line((cx - 40, 190 if s < 0 else 208, cx + 40, 208 if s < 0 else 190), fill=SKIN, width=10)
        elif kind == "shock":
            d.ellipse((cx - 36, 188, cx + 36, 244), fill=(250, 248, 240, 255), outline=LINE, width=4)
            d.ellipse((cx - 6, 210, cx + 6, 222), fill=LINE); d.arc((cx - 44, 150, cx + 44, 190), 200, 340, fill=LINE, width=10)
        elif kind == "dizzy":
            d.line([(cx + 3 * a * math.cos(a), 216 + 3 * a * math.sin(a)) for a in [i * 0.2 for i in range(60)]], fill=LINE, width=6)
            d.line((cx - 40, 172, cx + 40, 176), fill=LINE, width=12)
        elif kind == "heart":
            d.polygon([(cx, 248)] + [(cx + 40 * math.sin(a) ** 3, 212 - (32 * math.cos(a) - 12 * math.cos(2 * a) - 5 * math.cos(3 * a) - 2 * math.cos(4 * a))) for a in [i * 0.1 for i in range(63)]], fill=(240, 50, 110, 255))
            d.line((cx - 40, 168, cx + 40, 164 if s < 0 else 172), fill=LINE, width=12)
        elif kind == "smile":
            d.arc((cx - 30, 200, cx + 30, 240), 200, 340, fill=LINE, width=7); d.line((cx - 40, 176, cx + 40, 176), fill=LINE, width=12)
def mouth(d, kind):
    if kind == "closed": d.line((206, 384, 306, 380), fill=LINE, width=6); d.arc((180, 372, 212, 396), 90, 200, fill=LINE, width=4)
    elif kind == "talk": d.ellipse((222, 368, 290, 412), fill=(90, 20, 25, 255), outline=LINE, width=4); d.rectangle((228, 368, 284, 378), fill=(240, 236, 220, 255))
    elif kind == "grit":
        d.rounded_rectangle((190, 362, 322, 408), 14, fill=(245, 242, 230, 255), outline=LINE, width=5)
        for x in range(212, 322, 22): d.line((x, 364, x, 406), fill=LINE, width=3)
        d.line((192, 385, 320, 385), fill=LINE, width=3)
    elif kind == "yell": d.ellipse((196, 352, 316, 438), fill=(90, 20, 25, 255), outline=LINE, width=5); d.rectangle((210, 354, 302, 368), fill=(240, 236, 220, 255)); d.ellipse((232, 400, 280, 430), fill=(200, 70, 80, 255))
    elif kind == "drool": d.arc((206, 360, 306, 410), 20, 160, fill=LINE, width=6); d.ellipse((284, 398, 300, 436), fill=(170, 220, 255, 230))
    elif kind == "wavy": d.line([(206 + x, 388 + 8 * math.sin(x / 10)) for x in range(0, 100, 4)], fill=LINE, width=6)
for name, ek, mk in (("base", "base", "closed"), ("talk", "base", "talk"), ("blink", "smile", "closed"), ("angry", "angry", "grit"), ("angrytalk", "angry", "yell"),
                     ("shock", "shock", "yell"), ("dizzy", "dizzy", "wavy"), ("heart", "heart", "drool"), ("hearttalk", "heart", "talk"), ("smile", "smile", "closed")):
    im = base_face(); d = ImageDraw.Draw(im); eyes(d, ek); mouth(d, mk)
    if name == "blink":
        im = base_face(); d = ImageDraw.Draw(im)
        for cx in (180, 332): d.line((cx - 34, 216, cx + 34, 216), fill=LINE, width=6); d.line((cx - 42, 176, cx + 42, 180), fill=LINE, width=12)
        mouth(d, "closed")
    im.save(os.path.join(A, "face_jinmen_%s.png" % name))
print("ok")
