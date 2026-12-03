"""make_teke_faces.py ― 深夜コンビニ第3話：テケテケ（teke）の顔と「床ぬれてます」の札
  stare（点の目）/talk/blink/angry/angrytalk（どんより線）/shock/dizzy/heart/hearttalk/smile"""
import os, math
from PIL import Image, ImageDraw, ImageFont
import s3_face as F
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
P = lambda n: os.path.join(A, "face_teke_%s.png" % n)
IRIS = ((40, 8, 14), (150, 30, 40))
LASH = (40, 26, 30, 255)
for e in ("base", "talk", "blink", "cold", "coldtalk", "shock", "shockc", "smile", "smiletalk"): F.face(P(e), IRIS, e, girl=True)
def clear(im, box):
    px = im.load()
    for x in range(box[0], box[2]):
        for y in range(box[1], box[3]): px[x, y] = (0, 0, 0, 0)
def dot_eyes(im):
    d = ImageDraw.Draw(im)
    for cx in (352, 672):
        clear(im, (cx - 125, 190, cx + 125, 500)); d = ImageDraw.Draw(im)
        d.ellipse((cx - 92, 285, cx + 92, 475), fill=(255, 255, 255, 255), outline=LASH, width=10)
        d.ellipse((cx - 13, 368, cx + 13, 394), fill=(20, 10, 12, 255))
        d.line((cx - 100, 270, cx + 100, 262), fill=LASH, width=14)
    return im
def gloom(im):
    d = ImageDraw.Draw(im)
    for k in range(9): d.line((300 + k * 52, 60, 300 + k * 52, 190 + 30 * (k % 2)), fill=(90, 60, 140, 200), width=8)
    return im
def big_mouth(im):
    clear(im, (380, 540, 650, 680)); d = ImageDraw.Draw(im)
    d.ellipse((420, 540, 604, 690), fill=(120, 20, 35, 255), outline=(50, 10, 15, 255), width=6)
    d.rectangle((440, 542, 584, 566), fill=(245, 242, 235, 255)); d.ellipse((470, 630, 554, 682), fill=(220, 90, 110, 255))
    return im
dot_eyes(Image.open(P("base")).convert("RGBA")).save(P("stare"))
dot_eyes(Image.open(P("talk")).convert("RGBA")).save(P("staretalk"))
gloom(Image.open(P("cold")).convert("RGBA")).save(P("angry"))
big_mouth(gloom(Image.open(P("coldtalk")).convert("RGBA"))).save(P("angrytalk"))
def noeyes(im): clear(im, (200, 200, 830, 540)); return im
im = noeyes(Image.open(P("shockc")).convert("RGBA")); d = ImageDraw.Draw(im)
for cx in (352, 672): d.line([(cx + 6 * a * math.cos(a), 400 + 6 * a * math.sin(a)) for a in [i * 0.2 for i in range(60)]], fill=(30, 20, 20, 255), width=12)
im.save(P("dizzy"))
for n, src in (("heart", "smile"), ("hearttalk", "smiletalk")):
    im = noeyes(Image.open(P(src)).convert("RGBA")); d = ImageDraw.Draw(im)
    for cx in (352, 672):
        d.polygon([(cx, 470)] + [(cx + 80 * math.sin(a) ** 3, 400 - (65 * math.cos(a) - 25 * math.cos(2 * a) - 10 * math.cos(3 * a) - 5 * math.cos(4 * a))) for a in [i * 0.1 for i in range(63)]], fill=(240, 50, 110, 255))
    im.save(P(n))
# 床ぬれてます（A型看板）
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
im = Image.new("RGBA", (512, 768), (255, 205, 20, 255)); d = ImageDraw.Draw(im)
d.rectangle((14, 14, 498, 754), outline=(20, 20, 20, 255), width=14)
d.text((256, 120), "注意", font=ImageFont.truetype(FN, 110), fill=(20, 20, 20, 255), anchor="mm")
d.ellipse((156, 230, 356, 300), fill=(20, 20, 20, 255))                       # すべる人
d.ellipse((290, 300, 350, 360), fill=(20, 20, 20, 255)); d.line((310, 370, 210, 470), fill=(20, 20, 20, 255), width=26)
d.line((210, 470, 330, 520), fill=(20, 20, 20, 255), width=22); d.line((210, 470, 120, 430), fill=(20, 20, 20, 255), width=22)
d.line((280, 400, 380, 380), fill=(20, 20, 20, 255), width=20); d.line((60, 560, 450, 560), fill=(20, 20, 20, 255), width=10)
d.text((256, 640), "床ぬれてます", font=ImageFont.truetype(FN, 70), fill=(20, 20, 20, 255), anchor="mm")
im.save(os.path.join(A, "kb_wet.png"))
print("ok")
