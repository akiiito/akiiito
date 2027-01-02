"""
yt/make_thumb_ep17.py ― 長編 第17話のサムネ（1280x720）
  2027-01-02 の指示（CTR 1.2%）：迷惑接客トラブルを1つだけ、はっきり。左に包丁をかかげる山姥と「包丁12本 朝までに研げ！」。右に無表情のレイと「研ぎは 承って おりません」。
  ラベル「山姥」「朝まで4時間」。決め手の「休憩時間」は出さない（結末の意外性を守る）。
  python3 yt/make_thumb_ep17.py → yt/thumb_ep17.png
"""
import os, sys
os.environ["EP"] = "17"
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_ep as M, manga as G
from make_thumb_ep15 import crop_face, tag

W, H = 1280, 720

def main():
    out = Image.new("RGB", (W, H), (10, 8, 18))
    im, _ = M.still("s_hook_slam")                                   # 山姥と、カウンターの包丁12本（同じコマに入る）
    left = im.crop((540, 0, 1840, 1080)).resize((867, 720), Image.LANCZOS)
    left = Image.blend(left, Image.new("RGB", left.size, (120, 20, 30)), 0.10)
    right = crop_face("s_rei_cu_ya", "rei", 560, 1.0)
    out.paste(left, (0, 0)); out.paste(right, (W - 560, 0))
    d = ImageDraw.Draw(out)
    d.polygon([(690, 0), (780, 0), (730, H), (640, H)], fill=(10, 10, 16))
    d.polygon([(710, 0), (760, 0), (710, H), (660, H)], fill=(255, 210, 60))
    t1 = G.vtext("包丁12本\n朝までに\n研げ！", M.font(M.FONT_D, 72), (255, 235, 90), (120, 0, 30), 10, pitch=0.98)
    out.paste(t1, (405, 10), t1)
    t2 = G.vtext("研ぎは\n承って\nおりません", M.font(M.FONT_D, 58), (255, 255, 255), (10, 60, 30), 10, pitch=0.98)
    out.paste(t2, (W - t2.width - 12, 20), t2)
    tag(d, (20, 640), "山姥", (200, 30, 40))
    tag(d, (160, 640), "朝まで4時間", (60, 70, 110))
    out.save(os.path.join(HERE, "thumb_ep17.png"))
    print("wrote thumb_ep17.png")

if __name__ == "__main__":
    main()
