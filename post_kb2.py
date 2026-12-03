"""post_kb1.py ― 深夜コンビニ 第2話の仕上げ：post_ik1 と同じ処理（ブルーム・衝撃線・グリッチ）のあと、夕方の暖色を打ち消して蛍光灯の青白さに寄せる
  python3 post_kb1.py --src frames_KB1 --dst frames_KB1_post"""
import os, numpy as np
from PIL import Image
import post_ik1 as PI
P = PI.P
def process(name):
    PI.process(name)
    pth = os.path.join(P.DST, name)
    a = np.asarray(Image.open(pth).convert("RGB"), np.float32) / 255
    a = a * np.array([0.95, 1.0, 1.06])                                     # 暖色→蛍光灯の白
    lum = a @ np.array([0.2126, 0.7152, 0.0722])
    a = lum[..., None] + (a - lum[..., None]) * 1.18                         # 少しだけ色を濃く
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(pth)
if __name__ == "__main__":
    names = sorted(f for f in os.listdir(P.SRC) if f.endswith(".png") and "_tmp" not in f)
    if P.ONLY: names = [n for n in names if n[:4] in P.ONLY]
    todo = [n for n in names if P.ONLY or not os.path.exists(os.path.join(P.DST, n))]
    for i, n in enumerate(todo):
        process(n)
        if i % 50 == 0: print("post", n, "%d/%d" % (i + 1, len(todo)), flush=True)
    print("done", len(todo))
