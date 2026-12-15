"""
yt/make_thumb_ep6.py ― 長編 第6話のサムネ（1280x720）
  R1：左に悪役（川獺。2026-12-15 に猫又から変えた）と、いちばんひどい一言を大きな縦書きで。右に無表情のレイと返しの一言。
  python3 yt/make_thumb_ep6.py → yt/thumb_ep6.png
"""
import os, sys
os.environ["EP"] = "6"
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

def main():
    out = Image.new("RGB", (W, H), (10, 8, 18))
    left = crop_face("s_kawa_cu_angry", "kawa", 700, 0.85)
    left = Image.blend(left, Image.new("RGB", left.size, (70, 20, 100)), 0.22)
    right = crop_face("s_rei_cu_kawa", "rei", 640, 1.0)
    out.paste(left, (0, 0)); out.paste(right, (W - 640, 0))
    d = ImageDraw.Draw(out)
    d.polygon([(610, 0), (700, 0), (650, H), (560, H)], fill=(10, 10, 16))
    d.polygon([(630, 0), (680, 0), (630, H), (580, H)], fill=(255, 210, 60))
    t1 = G.vtext("半分、\nまずかったわ！\n返品なさい！", M.font(M.FONT_D, 86), (255, 235, 90), (120, 0, 30), 11, pitch=0.98)
    out.paste(t1, (12, 12), t1)
    t2 = G.vtext("…いいえ。\n召し上がって\nおります", M.font(M.FONT_D, 70), (255, 255, 255), (10, 60, 30), 10, pitch=0.98)
    out.paste(t2, (W - t2.width - 12, 20), t2)
    M.outlined(d, (470, 650), "K.O.", M.font(M.FONT_D, 90), (235, 40, 40), (255, 255, 255), 8)
    out.save(os.path.join(HERE, "thumb_ep6.png"))
    print("wrote thumb_ep6.png")

if __name__ == "__main__":
    main()
