"""
make_org_now.py ― 現在の組織図（第13話のあと）：四天王は全員撃破、首領は「失効」→ 常連に
  make_kb12_assets.py の組織図を流用し、鬼にもハンコ、首領の札を書きかえる。出力 kb13_org.png
"""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
FN = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
font = lambda s: ImageFont.truetype(FN, s)
def ctext(d, xy, s, size, fill, stroke=0, sf=None, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)
def save(im, n, d=A): im.save(os.path.join(d, n))
src = open(os.path.join(HERE, "make_kb12_assets.py"), encoding="utf-8").read()
k12 = src[src.index("REP = ["):src.index("for a, b in REP")]
exec(k12)
src9 = open(os.path.join(HERE, "make_kb9_assets.py"), encoding="utf-8").read()
org = src9[src9.index("# ---------------------------------------------------------------- 組織図"):]
REP[4] = (REP[4][0], '    if kind in ("yuki", "tengu", "kyubi", "oni"):\n        st = Image.new')
REP[5] = (REP[5][0], REP[5][1].replace('kind == "tengu"', 'kind in ("tengu", "oni")'))
REP[-1] = ('save(OV, "kb9_org.png", HERE)', 'save(OV, "kb13_org.png", HERE)')
for a, b in REP:
    assert a in org, a
    org = org.replace(a, b)
exec(org)
im = Image.open(os.path.join(HERE, "kb13_org.png")).convert("RGBA"); d = ImageDraw.Draw(im)
d.rectangle((360, 760, 720, 820), fill=(150, 20, 30, 255))
ctext(d, (540, 790), "首領（ポイント失効）", 30, (255, 255, 255, 255))
st = Image.new("RGBA", (420, 170), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
ds.rounded_rectangle((8, 8, 412, 162), 20, outline=(255, 220, 60, 255), width=12)
ctext(ds, (210, 86), "常連？", 96, (255, 220, 60, 255))
st = st.rotate(-10, expand=True, resample=Image.BICUBIC)
im.alpha_composite(st, (540 - st.width // 2, 600 - st.height // 2))
ctext(d, (540, 1640), "次は、だれが来る？", 54, (255, 255, 255, 255))
im.convert("RGB").save(os.path.join(HERE, "kb13_org.png")); print("ok")
