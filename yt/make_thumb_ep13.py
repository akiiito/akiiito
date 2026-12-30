"""
yt/make_thumb_ep13.py ― 長編 第13話のサムネ（1280x720）
  R1：左に悪役（すねこすり・びしょぬれで、かまってほしい顔）と、いちばんの一言を大きな縦書きで。右に無表情のレイと返しの一言。
  R18：ラベル「すねこすり」「びしょぬれ」。決め手の「足ふきマット」「ふかふか」は出さない。
  python3 yt/make_thumb_ep13.py → yt/thumb_ep13.png
"""
import os, sys
os.environ["EP"] = "13"
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_ep as M, manga as G

W, H = 1280, 720
def crop_face(name, who, wpx, zoom=1.0):
    im, meta = M.still(name)
    c = meta["chars"].get(who, {"x": 0.5, "y": 0.4})
    cw = int(M.W * 0.5 / zoom); ch = int(cw * H / wpx)
    cx, cy = int(c["x"] * M.W), int(c["y"] * M.H + ch * 0.22)
    x0 = min(max(cx - cw // 2, 0), M.W - cw); y0 = min(max(cy - ch // 2, 0), M.H - ch)
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((wpx, H), Image.LANCZOS)

def tag(d, xy, text, bg, fg=(255, 255, 255)):
    f = M.font(M.FONT_D, 40); x, y = xy
    w = int(d.textlength(text, font=f)) + 28
    d.rounded_rectangle((x, y, x + w, y + 58), 12, fill=bg, outline=(255, 255, 255), width=4)
    d.text((x + 14, y + 4), text, font=f, fill=fg)

def main():
    out = Image.new("RGB", (W, H), (10, 8, 18))
    left = crop_face("s_sune_gloat", "sune", 700, 0.9)
    left = Image.blend(left, Image.new("RGB", left.size, (110, 20, 30)), 0.12)
    right = crop_face("s_rei_cu", "rei", 640, 1.0)
    out.paste(left, (90, 0)); out.paste(right, (W - 640, 0))
    d = ImageDraw.Draw(out)
    d.polygon([(610, 0), (700, 0), (650, H), (560, H)], fill=(10, 10, 16))
    d.polygon([(630, 0), (680, 0), (630, H), (580, H)], fill=(255, 210, 60))
    t1 = G.vtext("かまって\nくれなきゃ\n帰らない！", M.font(M.FONT_D, 72), (255, 235, 90), (120, 0, 30), 10, pitch=0.98)
    out.paste(t1, (12, 12), t1)
    t2 = G.vtext("当店は\n24時間\nあいてます", M.font(M.FONT_D, 66), (255, 255, 255), (10, 60, 30), 10, pitch=0.98)
    out.paste(t2, (W - t2.width - 12, 20), t2)
    tag(d, (20, 640), "すねこすり", (200, 30, 40))
    tag(d, (270, 640), "びしょぬれ", (60, 70, 110))
    out.save(os.path.join(HERE, "thumb_ep13.png"))
    print("wrote thumb_ep13.png")

if __name__ == "__main__":
    main()
