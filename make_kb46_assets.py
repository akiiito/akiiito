"""
make_kb46_assets.py ― 深夜コンビニ第46話「お先に、どうぞ」（べとべとさん）のテクスチャ
  betobeto_print.png：べとべとさんの足あと（まるい、ねばっとした跡＋小さな3つのつぶ）。背景は透明。床・カウンターに貼る
  shin_print.png：シンのくつの跡（くつ底の形）。背景は透明
  wax_sign.png：黄色い立て札「ワックス乾燥中」（自作の文字・絵）
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
def blob_print():
    W = H = 512; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = (70, 52, 40, 235)
    d.ellipse((96, 150, 416, 450), fill=col)                      # まるい跡
    for x, y in ((150, 70), (256, 40), (362, 70)):                # 小さなつぶ（指のかわり）
        d.ellipse((x - 38, y - 38, x + 38, y + 38), fill=col)
    for x, y, r in ((420, 330, 22), (110, 400, 16), (300, 470, 14)):   # はね
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    im = im.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(im)
    d.ellipse((170, 210, 270, 270), fill=(200, 180, 160, 120))    # ねばっとした光
    im.save(os.path.join(A, "betobeto_print.png"))
def shoe_print():
    W, H = 256, 512; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = (40, 38, 48, 235)
    d.rounded_rectangle((40, 30, 216, 300), 80, fill=col)         # つま先側
    d.rounded_rectangle((60, 330, 196, 490), 60, fill=col)        # かかと
    for y in range(60, 290, 40): d.line((60, y, 196, y), fill=(0, 0, 0, 0), width=10)   # くつ底のみぞ
    im.filter(ImageFilter.GaussianBlur(2)).save(os.path.join(A, "shin_print.png"))
def wax_sign():
    W, H = 512, 720; im = Image.new("RGBA", (W, H), (250, 205, 40, 255)); d = ImageDraw.Draw(im)
    d.rectangle((14, 14, W - 14, H - 14), outline=(30, 30, 30, 255), width=14)
    f = ImageFont.truetype(FONT, 96)
    for k, s in enumerate(("ワックス", "乾燥中")):
        w = d.textlength(s, font=f); d.text(((W - w) / 2, 70 + k * 120, ), s, font=f, fill=(30, 30, 30, 255))
    # すべって転ぶ人の絵（自作の記号）
    d.ellipse((150, 380, 210, 440), fill=(30, 30, 30, 255))
    d.line((180, 440, 260, 520), fill=(30, 30, 30, 255), width=26)
    d.line((260, 520, 360, 470), fill=(30, 30, 30, 255), width=22)
    d.line((260, 520, 330, 600), fill=(30, 30, 30, 255), width=22)
    d.line((210, 470, 140, 520), fill=(30, 30, 30, 255), width=20)
    d.line((90, 640, 420, 640), fill=(30, 30, 30, 255), width=14)
    for x in (120, 200, 280): d.arc((x, 600, x + 60, 660), 200, 340, fill=(30, 30, 30, 255), width=8)
    im.save(os.path.join(A, "wax_sign.png"))
blob_print(); shoe_print(); wax_sign(); print("ok")
