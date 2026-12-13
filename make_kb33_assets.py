"""
make_kb33_assets.py ― 深夜コンビニ第33話「袋は、ご利用ですか」（猫又）のテクスチャ
  猫又の顔（face_neko_*）：黄緑の目とたての瞳・ピンクの鼻・ω の口・ひげ。表情は base/blink/talk/smile/smiletalk/shock/shockc/content
  キョンシーの影は形だけ（文字なし）
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
EYE = (150, 200, 60); LINE = (40, 30, 30)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    eyes = {"base": "open", "talk": "open", "blink": "closed", "smile": "happy", "smiletalk": "happy",
            "shock": "wide", "shockc": "wide", "content": "happy"}[expr]
    mouth = {"base": "w", "talk": "open", "blink": "w", "smile": "w", "smiletalk": "open", "shock": "o", "shockc": "w", "content": "w"}[expr]
    for sx in (-1, 1):
        cx, cy = W // 2 + 170 * sx, 360
        if eyes in ("open", "wide"):
            r = 95 if eyes == "wide" else 85
            d.ellipse((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85), fill=EYE, outline=LINE, width=10)
            pw = 14 if eyes == "wide" else 26
            d.ellipse((cx - pw, cy - r * 0.7, cx + pw, cy + r * 0.7), fill=(20, 20, 20))
            d.ellipse((cx + 18, cy - 45, cx + 44, cy - 19), fill=(255, 255, 255))
        elif eyes == "closed":
            d.line([(cx - 80, cy + 5), (cx + 80, cy + 5)], fill=LINE, width=14)
        else:   # にっこり（へ の字の反対）
            d.arc((cx - 80, cy - 40, cx + 80, cy + 80), 200, 340, fill=LINE, width=14)
        for k in (-1, 0, 1):   # ひげ
            x0 = W // 2 + 150 * sx; d.line([(x0, 520 + 22 * k), (x0 + 210 * sx, 495 + 48 * k)], fill=LINE, width=6)
    if expr == "content":
        for sx in (-1, 1):
            cx = W // 2 + 200 * sx; d.ellipse((cx - 60, 450, cx + 60, 500), fill=(250, 160, 170, 180))
    d.polygon([(W // 2 - 30, 470), (W // 2 + 30, 470), (W // 2, 505)], fill=(240, 140, 150), outline=LINE)
    if mouth == "w":
        d.arc((W // 2 - 52, 480, W // 2 + 2, 540), 0, 180, fill=LINE, width=8); d.arc((W // 2 - 2, 480, W // 2 + 52, 540), 0, 180, fill=LINE, width=8)
    elif mouth == "open":
        d.ellipse((W // 2 - 38, 515, W // 2 + 38, 590), fill=(150, 40, 50), outline=LINE, width=7)
    else:
        d.ellipse((W // 2 - 28, 515, W // 2 + 28, 580), fill=(150, 40, 50), outline=LINE, width=7)
    im.save(os.path.join(A, "face_neko_%s.png" % expr))
for e in ("base", "talk", "blink", "smile", "smiletalk", "shock", "shockc", "content"): face(e)
print("ok")
