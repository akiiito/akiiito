"""
yt/make_thumb_ep16.py ― 長編 第16話のサムネ（1280x720）
  R1：左に雪ん子（笠・雪だるまと）の、いちばんの一言（数字入り）を大きな縦書きで。右に無表情のレイと返しの一言。
  R18：ラベル「雪ん子」「あと2時間でとける」。決め手の「クール便」は出さない（結末の意外性を守る）。
  python3 yt/make_thumb_ep16.py → yt/thumb_ep16.png
"""
import os, sys
os.environ["EP"] = "16"
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_ep as M, manga as G
from make_thumb_ep15 import crop_face, tag

W, H = 1280, 720

def main():
    out = Image.new("RGB", (W, H), (10, 8, 18))
    left = crop_face("s_yuki_full", "yuki", 700, 0.95)
    left = Image.blend(left, Image.new("RGB", left.size, (40, 80, 160)), 0.12)
    right = crop_face("s_rei_cu_y", "rei", 640, 1.0)
    out.paste(left, (90, 0)); out.paste(right, (W - 640, 0))
    d = ImageDraw.Draw(out)
    d.polygon([(610, 0), (700, 0), (650, H), (560, H)], fill=(10, 10, 16))
    d.polygon([(630, 0), (680, 0), (630, H), (580, H)], fill=(120, 210, 255))
    t1 = G.vtext("春まで\n78日\n預かって！", M.font(M.FONT_D, 70), (255, 255, 255), (20, 60, 140), 10, pitch=0.98)
    out.paste(t1, (12, 12), t1)
    t2 = G.vtext("お預かりは\nできません", M.font(M.FONT_D, 64), (255, 255, 255), (10, 60, 30), 10, pitch=0.98)
    out.paste(t2, (W - t2.width - 12, 20), t2)
    tag(d, (20, 640), "雪ん子", (40, 110, 200))
    tag(d, (190, 640), "あと2時間でとける", (170, 30, 50))
    out.save(os.path.join(HERE, "thumb_ep16.png"))
    print("wrote thumb_ep16.png")

if __name__ == "__main__":
    main()
