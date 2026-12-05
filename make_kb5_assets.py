"""make_kb5_assets.py ― 第5話（八尺様）の小物の絵：高さ制限の札、ポイント8倍カード、黄黒しま"""
import os
from PIL import Image, ImageDraw, ImageFont
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
f = lambda s: ImageFont.truetype(FN, s)
# 高さ制限の札（横長）
im = Image.new("RGB", (900, 300), (250, 250, 245)); d = ImageDraw.Draw(im)
d.rectangle((10, 10, 890, 290), outline=(200, 20, 30), width=18)
d.text((450, 100), "高さ制限", font=f(110), fill=(200, 20, 30), anchor="mm")
d.text((450, 220), "2.1m", font=f(120), fill=(20, 20, 20), anchor="mm")
im.save(os.path.join(A, "kb5_limit.png"))
# 黄色と黒のしま（バー）
im = Image.new("RGB", (1024, 128), (250, 200, 20)); d = ImageDraw.Draw(im)
for k in range(-2, 12): d.polygon([(k * 100, 128), (k * 100 + 50, 128), (k * 100 + 178, 0), (k * 100 + 128, 0)], fill=(25, 25, 25))
im.save(os.path.join(A, "kb5_stripe.png"))
# ポイントカード（大きいボード）
im = Image.new("RGB", (800, 500), (255, 210, 40)); d = ImageDraw.Draw(im)
d.rounded_rectangle((12, 12, 788, 488), 40, outline=(220, 40, 40), width=16)
d.text((400, 110), "本日", font=f(90), fill=(220, 40, 40), anchor="mm")
d.text((400, 260), "ポイント", font=f(130), fill=(30, 30, 30), anchor="mm")
d.text((400, 410), "8倍", font=f(150), fill=(220, 40, 40), anchor="mm")
im.save(os.path.join(A, "kb5_point.png"))
print("ok")
