"""make_noppe_faces.py ― 深夜コンビニ第3話（のっぺらぼう版）：顔のない顔と、へのへのもへじ
  face_noppe_blank（なにもない）/sweat（汗）/mumble（口のあたりがムグムグ＋汗）/sad（どんより線）/heno/henotalk/henoblink
  顔の絵は 1024x768（目の中心 x=352,672 / y≈390、口 y≈600）"""
import os, math
from PIL import Image, ImageDraw, ImageFont
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
P = lambda n: os.path.join(A, "face_noppe_%s.png" % n)
W_, H_ = 1024, 768
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
INK = (22, 18, 20, 255)
def blank(): return Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
def sweat(im):
    d = ImageDraw.Draw(im)
    for (x, y, s) in ((820, 250, 1.0), (870, 360, 0.7), (190, 300, 0.8)):
        d.polygon([(x, y - 60 * s), (x + 26 * s, y), (x, y + 24 * s), (x - 26 * s, y)], fill=(150, 210, 255, 230))
        d.ellipse((x - 26 * s, y - 22 * s, x + 26 * s, y + 26 * s), fill=(150, 210, 255, 230))
    return im
def mumble(im, open_=False):
    d = ImageDraw.Draw(im)
    pts = [(420 + k * 6, 600 + (14 if open_ else 8) * math.sin(k * 0.9)) for k in range(32)]
    d.line(pts, fill=(200, 140, 130, 200), width=10)
    return im
def gloom(im):
    d = ImageDraw.Draw(im)
    for k in range(9): d.line((300 + k * 52, 60, 300 + k * 52, 190 + 30 * (k % 2)), fill=(90, 60, 140, 200), width=8)
    return im
def heno(talk=False, blink=False):
    im = blank(); d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.truetype(FN, s)
    for cx in (352, 672): d.text((cx, 250), "へ", font=f(170), fill=INK, anchor="mm")
    for cx in (352, 672):
        if blink: d.line((cx - 60, 390, cx + 60, 390), fill=INK, width=16)
        else: d.text((cx, 390), "の", font=f(160), fill=INK, anchor="mm")
    d.text((512, 500), "も", font=f(150), fill=INK, anchor="mm")
    if talk: d.ellipse((450, 560, 574, 670), fill=(120, 30, 40, 255), outline=INK, width=10)
    else: d.text((512, 610), "へ", font=f(180), fill=INK, anchor="mm")
    d.text((900, 420), "じ", font=f(260), fill=INK, anchor="mm")
    bl = blank(); bd = ImageDraw.Draw(bl)
    for cx in (290, 734): bd.ellipse([cx - 80, 500, cx + 80, 560], fill=(255, 120, 130, 120))
    from PIL import ImageOps
    return ImageOps.mirror(Image.alpha_composite(bl, im))          # 顔のデカールは左右が逆に貼られるので、先に裏返しておく
blank().save(P("blank"))
sweat(blank()).save(P("sweat"))
mumble(sweat(blank())).save(P("mumble"))
mumble(sweat(blank()), True).save(P("mumbletalk"))
gloom(blank()).save(P("sad"))
heno().save(P("heno")); heno(talk=True).save(P("henotalk")); heno(blink=True).save(P("henoblink"))
print("ok")
