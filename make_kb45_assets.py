"""
make_kb45_assets.py ― 深夜コンビニ第45話「店内掲示、ですね」（アマビエ）のテクスチャ
  face_amabie_*：アマビエの顔（ひし形の目・くちばし）。base/talk/blink/sad/sadtalk/angry/angrytalk/happy/happytalk/shock。背景は透明（うろこ色の頭に貼る）
  amabie_paper_old.png：ぬれた古い紙（自作の、長い髪・くちばし・3本の尾びれの絵。にじみ・しみ）
  amabie_paper_new.png：店でコピーした1枚（同じ絵・白い紙・はっきり）
  ※ 病よけは「言い伝え」として描く。紙に効能の文字は入れない
"""
import os, random
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
INK = (30, 30, 40); BEAK = (240, 170, 60)
def face(expr):
    W = H = 1024; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for ex in (W // 2 - 190, W // 2 + 190):
        ey = 430
        if expr == "blink" or expr.startswith("happy"):
            d.arc((ex - 95, ey - 60, ex + 95, ey + 80), 200, 340, fill=INK, width=26)
        elif expr.startswith("sad"):
            d.polygon([(ex - 90, ey - 10), (ex, ey - 50), (ex + 90, ey + 10), (ex, ey + 60)], fill=(255, 255, 255), outline=INK, width=14)
            d.ellipse((ex - 26, ey - 10, ex + 26, ey + 42), fill=INK)
            d.line((ex - 90, ey - 90, ex + 70, ey - 120) if ex < W // 2 else (ex - 70, ey - 120, ex + 90, ey - 90), fill=INK, width=14)
            d.ellipse((ex + (40 if ex < W // 2 else -70), ey + 70, ex + (70 if ex < W // 2 else -40), ey + 130), fill=(120, 190, 255))   # なみだ
        elif expr.startswith("angry"):
            d.polygon([(ex - 100, ey), (ex, ey - 70), (ex + 100, ey), (ex, ey + 70)], fill=(120, 230, 255), outline=INK, width=16)
            d.ellipse((ex - 18, ey - 30, ex + 18, ey + 30), fill=INK)
            d.line((ex - 110, ey - 130, ex + 90, ey - 70) if ex < W // 2 else (ex - 90, ey - 70, ex + 110, ey - 130), fill=INK, width=22)
        elif expr == "shock":
            d.ellipse((ex - 95, ey - 95, ex + 95, ey + 95), fill=(255, 255, 255), outline=INK, width=14)
            d.ellipse((ex - 20, ey - 20, ex + 20, ey + 20), fill=INK)
        else:
            d.polygon([(ex - 95, ey), (ex, ey - 65), (ex + 95, ey), (ex, ey + 65)], fill=(255, 255, 255), outline=INK, width=14)
            d.ellipse((ex - 34, ey - 40, ex + 34, ey + 40), fill=INK)
            d.ellipse((ex - 22, ey - 30, ex - 2, ey - 10), fill=(255, 255, 255))
    bx, by = W // 2, 640
    op = 70 if (expr.endswith("talk") or expr == "shock") else 0
    d.polygon([(bx - 110, by - 40), (bx + 110, by - 40), (bx, by + 120)], fill=BEAK, outline=INK)                      # 上のくちばし
    if op: d.polygon([(bx - 80, by + 10), (bx + 80, by + 10), (bx, by + 110 + op)], fill=(200, 90, 60), outline=INK)    # 口の中
    d.line((bx - 110, by - 40, bx, by + 120), fill=INK, width=12); d.line((bx + 110, by - 40, bx, by + 120), fill=INK, width=12); d.line((bx - 110, by - 40, bx + 110, by - 40), fill=INK, width=12)
    for k in range(10):   # ほおのうろこ
        x = bx + (-300 if k < 5 else 220) + (k % 5) * 18; y = 700 + (k % 5) * 30
        d.arc((x, y, x + 70, y + 60), 0, 180, fill=(40, 120, 110), width=8)
    im.save(os.path.join(A, "face_amabie_%s.png" % expr))
for e in ("base", "talk", "blink", "sad", "sadtalk", "angry", "angrytalk", "happy", "happytalk", "shock"): face(e)

def paper(old):
    W, H = 600, 840
    bg = (205, 190, 150) if old else (250, 250, 246)
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    ink = (70, 60, 50) if old else (25, 25, 30)
    cx = W // 2
    d.polygon([(cx - 150, 170), (cx + 150, 170), (cx + 170, 560), (cx - 170, 560)], fill=ink)               # 長い髪
    d.ellipse((cx - 110, 150, cx + 110, 360), fill=bg, outline=ink, width=8)                                 # 顔
    for ex in (cx - 50, cx + 50):
        d.polygon([(ex - 25, 240), (ex, 222), (ex + 25, 240), (ex, 258)], outline=ink, width=6)
    d.polygon([(cx - 30, 280), (cx + 30, 280), (cx, 330)], outline=ink, width=6)                             # くちばし
    d.ellipse((cx - 120, 340, cx + 120, 600), fill=bg, outline=ink, width=8)                                 # 体
    for r in range(4):
        for c in range(5):
            x = cx - 90 + c * 40 + (r % 2) * 20; y = 380 + r * 45
            d.arc((x - 18, y - 14, x + 18, y + 14), 0, 180, fill=ink, width=4)                               # うろこ
    for k, dx in enumerate((-80, 0, 80)):                                                                    # 3本の尾びれ
        d.polygon([(cx + dx - 30, 590), (cx + dx + 30, 590), (cx + dx + (k - 1) * 30, 720)], fill=bg, outline=ink, width=7)
    d.line((60, 90, W - 60, 90), fill=ink, width=4); d.line((60, 770, W - 60, 770), fill=ink, width=4)
    if old:
        rnd = random.Random(45)
        sh = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(sh)
        for k in range(14):
            x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(40, 140)
            sd.ellipse((x - r, y - r, x + r, y + r), fill=rnd.randint(40, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(25))
        stain = Image.new("RGB", (W, H), (130, 120, 95)); im = Image.composite(stain, im, sh)
        im = im.filter(ImageFilter.GaussianBlur(1.6))
    im.save(os.path.join(A, "amabie_paper_%s.png" % ("old" if old else "new")))
paper(True); paper(False)
print("ok")
