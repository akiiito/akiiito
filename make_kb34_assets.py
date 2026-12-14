"""
make_kb34_assets.py ― 深夜コンビニ第34話「お札、お預かりします」（キョンシー）のテクスチャ
  キョンシーの顔（face_kyon_*）：青白い顔・ほおの赤み。札があるあいだは目をとじている。札がとれると赤い目ときば。
    表情 base/talk/blink/wild/wildtalk/stop/stoptalk
  おふだ（kb34_ofuda.png）：黄色い紙に赤い線の模様（文字は入れない：小物の文字は読める向きでないといけないので、字にしない）
  レシート（kb34_receipt.png）：白い紙に灰色の印字の線（文字にしない）
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
W, H = 1024, 768
LINE = (40, 40, 50)
def face(expr):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    eyes = {"base": "closed", "talk": "closed", "blink": "closed", "wild": "red", "wildtalk": "red", "stop": "dots", "stoptalk": "dots"}[expr]
    mouth = {"base": "line", "talk": "open", "blink": "line", "wild": "fang", "wildtalk": "fangopen", "stop": "wavy", "stoptalk": "small"}[expr]
    for sx in (-1, 1):
        cx, cy = W // 2 + 165 * sx, 360
        d.ellipse((W // 2 + 230 * sx - 55, 470, W // 2 + 230 * sx + 55, 515), fill=(235, 130, 150, 150))   # ほおの赤み（キョンシーらしい）
        if eyes == "closed":
            d.arc((cx - 75, cy - 50, cx + 75, cy + 40), 20, 160, fill=LINE, width=14)                 # とじた目（下向きの弧）
        elif eyes == "red":
            d.ellipse((cx - 70, cy - 55, cx + 70, cy + 55), fill=(255, 245, 240), outline=LINE, width=10)
            d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(230, 20, 30))
            d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(60, 0, 0))
            d.line([(cx - 70 * sx, cy - 62), (cx + 85 * sx, cy - 100)], fill=LINE, width=14)   # つりあがった眉（内側が下）
        else:
            d.ellipse((cx - 70, cy - 60, cx + 70, cy + 60), fill=(255, 255, 255), outline=LINE, width=10)
            d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(20, 20, 20))
    mx = W // 2
    if mouth == "line": d.line([(mx - 50, 540), (mx + 50, 540)], fill=LINE, width=10)
    elif mouth == "open": d.ellipse((mx - 40, 515, mx + 40, 585), fill=(120, 30, 40), outline=LINE, width=8)
    elif mouth in ("fang", "fangopen"):
        h = 600 if mouth == "fangopen" else 570
        d.rounded_rectangle((mx - 90, 515, mx + 90, h), radius=20, fill=(110, 20, 30), outline=LINE, width=8)
        for fx in (-55, 55): d.polygon([(mx + fx - 18, 519), (mx + fx + 18, 519), (mx + fx, 560)], fill=(255, 255, 255))
    elif mouth == "wavy":
        pts = [(mx - 70 + 20 * k, 540 + (10 if k % 2 else -10)) for k in range(8)]; d.line(pts, fill=LINE, width=9)
    else: d.ellipse((mx - 22, 525, mx + 22, 565), fill=(120, 30, 40), outline=LINE, width=7)
    if eyes == "dots":   # あせ
        d.polygon([(W // 2 + 330, 250), (W // 2 + 310, 300), (W // 2 + 350, 300)], fill=(150, 200, 255)); d.ellipse((W // 2 + 308, 285, W // 2 + 352, 325), fill=(150, 200, 255))
    im.save(os.path.join(A, "face_kyon_%s.png" % expr))
for e in ("base", "talk", "blink", "wild", "wildtalk", "stop", "stoptalk"): face(e)

# おふだ：黄色い紙・赤い線の模様（字ではない）
im = Image.new("RGBA", (200, 560), (245, 215, 80, 255)); d = ImageDraw.Draw(im)
d.rectangle((6, 6, 193, 553), outline=(200, 40, 30), width=6)
d.ellipse((60, 40, 140, 120), outline=(200, 40, 30), width=10)
for k in range(5):
    y = 160 + 70 * k; d.arc((40, y, 160, y + 60), 0 if k % 2 else 180, 180 if k % 2 else 360, fill=(200, 40, 30), width=10)
d.line([(100, 120), (100, 520)], fill=(200, 40, 30), width=8)
im.save(os.path.join(A, "kb34_ofuda.png"))
# レシート：白い紙・灰色の印字の線（字ではない）
im = Image.new("RGBA", (200, 520), (250, 250, 248, 255)); d = ImageDraw.Draw(im)
for k in range(14):
    y = 30 + 34 * k; w = [150, 90, 130, 160, 110, 140][k % 6]
    d.rectangle((25, y, 25 + w, y + 12), fill=(150, 150, 150))
for x in range(0, 200, 20): d.polygon([(x, 520), (x + 10, 508), (x + 20, 520)], fill=(0, 0, 0, 0))
im.save(os.path.join(A, "kb34_receipt.png"))
print("ok")
