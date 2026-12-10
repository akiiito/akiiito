"""
yt/make_thumb_ep1.py ― 長編 第1話のサムネ（1280x720）
  左：怒る自称・神様（紫のどんより）／右：無表情のレイ。文字は2つだけ（客の台詞＋レイの返し）。
  python3 yt/make_thumb_ep1.py → yt/thumb_ep1.png
"""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_ep1 as M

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
    left = crop_face("s_binbo_cu_talk", "binbo", 700, 1.05)
    tint = Image.new("RGB", left.size, (70, 20, 100)); left = Image.blend(left, tint, 0.28)
    right = crop_face("s_rei_cu_b", "rei", 640, 1.15)
    out.paste(left, (0, 0)); out.paste(right, (W - 640, 0))
    d = ImageDraw.Draw(out)
    d.polygon([(610, 0), (700, 0), (650, H), (560, H)], fill=(10, 10, 16))
    d.polygon([(630, 0), (680, 0), (630, H), (580, H)], fill=(255, 210, 60))
    import manga as G                                                # 文字は縦書き・大きく（漫画動画のサムネの形）
    t1 = G.vtext("お客様は\n神様だろ！", M.font(M.FONT_D, 104), (255, 235, 90), (120, 0, 30), 12, pitch=0.98)
    out.paste(t1, (12, 12), t1)
    t2 = G.vtext("…いいえ", M.font(M.FONT_D, 120), (255, 255, 255), (10, 60, 30), 12, pitch=0.98)
    out.paste(t2, (W - t2.width - 14, 40), t2)
    am = G.anger_mark(120); out.paste(am, (470, 150), am)
    M.outlined(d, (440, 640), "K.O.", M.font(M.FONT_D, 96), (235, 40, 40), (255, 255, 255), 8)
    out.save(os.path.join(HERE, "thumb_ep1.png"))
    print("wrote thumb_ep1.png")

if __name__ == "__main__":
    main()
