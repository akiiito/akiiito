"""
yt/make_thumb_ep14.py ― 長編 第14話のサムネ（1280x720）
  R1：左に悪役（天井からぶらさがる釣瓶落としの大きな顔）と、いちばんの一言を大きな縦書きで。右に無表情のレイと返しの一言。
  R18：ラベル「釣瓶落とし」「天井まで 2m80cm」（冒頭の数字の問い）。決め手の「みんなでロープ」は出さない。
  python3 yt/make_thumb_ep14.py → yt/thumb_ep14.png
"""
import os, sys
os.environ["EP"] = "14"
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
    left = crop_face("s_hook_hang", "tsurube", 700, 0.95)
    left = Image.blend(left, Image.new("RGB", left.size, (110, 20, 30)), 0.12)
    right = crop_face("s_rei_cu_up", "rei", 640, 1.0)
    out.paste(left, (90, 0)); out.paste(right, (W - 640, 0))
    d = ImageDraw.Draw(out)
    d.polygon([(610, 0), (700, 0), (650, H), (560, H)], fill=(10, 10, 16))
    d.polygon([(630, 0), (680, 0), (630, H), (580, H)], fill=(255, 210, 60))
    t1 = G.vtext("天井まで\n持って\nこい！", M.font(M.FONT_D, 72), (255, 235, 90), (120, 0, 30), 10, pitch=0.98)
    out.paste(t1, (12, 12), t1)
    t2 = G.vtext("レジは\n下に\nあります", M.font(M.FONT_D, 66), (255, 255, 255), (10, 60, 30), 10, pitch=0.98)
    out.paste(t2, (W - t2.width - 12, 20), t2)
    tag(d, (20, 640), "釣瓶落とし", (200, 30, 40))
    tag(d, (250, 640), "天井 2m80cm", (60, 70, 110))
    out.save(os.path.join(HERE, "thumb_ep14.png"))
    print("wrote thumb_ep14.png")

if __name__ == "__main__":
    main()
