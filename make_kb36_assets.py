"""
make_kb36_assets.py ― 深夜コンビニ第36話「ご自宅用ですか」（ミイラ）のテクスチャ
  ミイラの顔（face_mummy_*）：包帯の重なり（ななめの線）と、すきまから見える目（ふだんは黄色い点、怒ると赤く光る）。
  base/talk/blink/angry/angrytalk/happy/happytalk。顔の板は頭の前にあるので、包帯の線も顔の板に描く。
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
LINE = (95, 80, 60)
def mummy(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(-6, 9):                                                    # 包帯の重なり（ななめ）
        y = 90 + 80 * k
        d.line([(80, y), (W - 80, y + 70)], fill=LINE + (200,), width=7)
    d.polygon([(150, 290), (W - 150, 300), (W - 160, 430), (160, 420)], fill=(40, 30, 28, 255))   # 目のすきま（暗い）
    for sx in (-1, 1):
        cx, cy = W // 2 + 170 * sx, 360
        if expr == "blink": d.line([(cx - 45, cy), (cx + 45, cy)], fill=(230, 210, 120), width=10); continue
        if expr.startswith("happy"):
            d.arc((cx - 50, cy - 20, cx + 50, cy + 50), 200, 340, fill=(255, 230, 140), width=14); continue
        col = (255, 60, 40) if expr.startswith("angry") else (255, 225, 110)
        r = 34 if expr.startswith("angry") else 26
        d.ellipse((cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14), fill=col[:3] + (90,))   # 光のにじみ
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        if expr.startswith("angry"): d.line([(cx - 60 * sx, cy - 70), (cx + 70 * sx, cy - 40)], fill=(40, 30, 28), width=16)
    mx = W // 2
    if expr.endswith("talk"): d.polygon([(mx - 60, 545), (mx + 60, 550), (mx + 55, 610), (mx - 55, 605)], fill=(40, 30, 28))   # 包帯のすきまの口
    else: d.line([(mx - 60, 575), (mx + 60, 580)], fill=(40, 30, 28), width=12)
    im.save(os.path.join(A, "face_mummy_%s.png" % expr))
for e in ("base", "talk", "blink", "angry", "angrytalk", "happy", "happytalk"): mummy(e)
print("ok")
