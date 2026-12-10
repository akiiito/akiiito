"""
make_kb26_assets.py ― 第26話「シフトに、入ってません」（ぬらりひょん）
  ぬらりひょんの顔（T.boy の顔の板に貼る 1024×768）：白くたれた長い眉・細い目・白い口ひげ・しわ。
  ふつう／まばたき／しゃべる／にんまり／にんまり＋しゃべる／おどろき（汗）／おどろき＋しゃべる／ぐるぐる（目が回る）／すする（目を閉じる）
"""
import os, math
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
INK = (40, 30, 30, 255); WHITE = (250, 250, 248, 255); GRAY = (150, 150, 155, 255)

def brow(d, s):
    """白い、たれた長い眉（外へ長くのびて下がる）"""
    cx = 512 + s * 150
    pts = [(cx - 70 * s, 248), (cx + 10 * s, 232), (cx + 90 * s, 240), (cx + 150 * s, 285), (cx + 175 * s, 345)]
    d.line(pts, fill=GRAY, width=34, joint="curve"); d.line(pts, fill=WHITE, width=24, joint="curve")

def eye(d, s, kind):
    cx, cy = 512 + s * 150, 330
    if kind == "slit":                                                     # 細い目（ふつう）
        d.arc((cx - 60, cy - 30, cx + 60, cy + 30), 200, 340, fill=INK, width=12)
        d.ellipse((cx - 9, cy - 22, cx + 9, cy - 4), fill=INK)
    elif kind == "shut":
        d.line((cx - 55, cy - 8, cx + 55, cy - 8), fill=INK, width=11)
    elif kind == "grin":                                                   # にんまり（下向きの弧）
        d.arc((cx - 60, cy - 40, cx + 60, cy + 30), 200, 340, fill=INK, width=13)
    elif kind == "shock":
        d.ellipse((cx - 48, cy - 52, cx + 48, cy + 52), fill=(255, 255, 255, 255), outline=INK, width=10)
        d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=INK)
    elif kind == "dizzy":
        d.ellipse((cx - 50, cy - 54, cx + 50, cy + 54), fill=(255, 255, 255, 255), outline=INK, width=10)
        pts = [(cx + (3 + k * 0.42) * math.cos(k * 0.2 * s), cy + (3 + k * 0.42) * math.sin(k * 0.2 * s)) for k in range(105)]
        d.line(pts, fill=INK, width=7)
    for k in range(2):                                                     # 目じりのしわ
        d.line((cx + 70 * s, cy + 10 + 16 * k, cx + 100 * s, cy + 2 + 22 * k), fill=(120, 90, 80, 255), width=5)

def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(g)
    kind = {"base": "slit", "blink": "shut", "talk": "slit", "smile": "grin", "smiletalk": "grin",
            "shock": "shock", "shocktalk": "shock", "dizzy": "dizzy", "sip": "shut"}[expr]
    for s in (-1, 1):
        eye(d, s, kind); brow(d, s)
        if kind == "grin": dg.ellipse((512 + s * 165 - 55, 395, 512 + s * 165 + 55, 440), fill=(240, 140, 130, 120))
    d.line((512, 380, 500, 440, 520, 445), fill=(150, 100, 90, 255), width=7)            # 鼻
    talk = expr in ("talk", "smiletalk", "shocktalk")
    if talk: d.ellipse((462, 480, 562, 560), fill=(90, 30, 35, 255), outline=INK, width=6)
    elif expr in ("shock", "dizzy"): d.ellipse((490, 495, 534, 535), fill=(90, 30, 35, 255), outline=INK, width=5)
    elif kind == "grin": d.arc((440, 450, 584, 530), 20, 160, fill=INK, width=9)
    else: d.line((470, 505, 554, 505), fill=INK, width=8)
    for s in (-1, 1):                                                      # 白い口ひげ（たれる）
        pts = [(512, 462), (512 + 60 * s, 468), (512 + 115 * s, 500), (512 + 135 * s, 545)]
        d.line(pts, fill=GRAY, width=30, joint="curve"); d.line(pts, fill=WHITE, width=21, joint="curve")
    if expr in ("shock", "shocktalk"):                                     # 汗
        d.polygon([(735, 230), (712, 285), (735, 305), (758, 285)], fill=(130, 200, 255, 255), outline=INK)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); out.alpha_composite(im)
    out.save(os.path.join(A, "face_nura_%s.png" % expr))

for e in ("base", "blink", "talk", "smile", "smiletalk", "shock", "shocktalk", "dizzy", "sip"): face(e)
print("ok")
