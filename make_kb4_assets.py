"""make_kb4_assets.py ― 第4話（口裂け女）の小物の絵：つり看板「深夜セール」"""
import os
from PIL import Image, ImageDraw, ImageFont
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_assets")
im = Image.new("RGB", (800, 300), (230, 40, 50)); d = ImageDraw.Draw(im)
d.rectangle((14, 14, 786, 286), outline=(255, 230, 60), width=12)
d.text((400, 150), "深夜セール", font=ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", 150), fill=(255, 245, 120), anchor="mm")
im.save(os.path.join(A, "kb4_pop.png")); print("ok")
