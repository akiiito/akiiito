"""post_kb5.py ― 深夜コンビニ 第5話の仕上げ：post_kb2 の処理（ブルーム・衝撃線・グリッチ・蛍光灯の白）のあと、
  夜っぽさを足す：暗部を少し青く・コントラストを強く・周辺を落とす・輪郭を少しシャープに（1080x1920 で描いたので細部を活かす）
  python3 post_kb5.py --src frames_KB5 --dst frames_KB5_post"""
import os, numpy as np
from PIL import Image, ImageFilter
import post_kb2 as K2
P = K2.P
VIG = None
def grade(pth):
    global VIG
    im = Image.open(pth).convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
    a = np.asarray(im, np.float32) / 255
    if VIG is None:
        h, w = a.shape[:2]; yy = np.linspace(-1, 1, h)[:, None]; xx = np.linspace(-1, 1, w)[None, :]
        VIG = (1 - 0.32 * np.clip((xx ** 2 * 0.8 + yy ** 2) - 0.25, 0, None))[..., None]
    a = np.clip((a * 0.93 - 0.5) * 1.2 + 0.5, 0, 1)                           # 少し暗く・コントラスト
    a = a * a * (3 - 2 * a) * 0.35 + a * 0.65                                 # Sカーブ
    lum = a @ np.array([0.2126, 0.7152, 0.0722])
    sh = np.clip(1 - lum * 2.2, 0, 1)[..., None]                              # 暗いところだけ
    a = a + sh * np.array([-0.02, 0.0, 0.035])                                # 夜の青
    a = a * VIG
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(pth)
def process(name):
    K2.process(name); grade(os.path.join(P.DST, name))
if __name__ == "__main__":
    names = sorted(f for f in os.listdir(P.SRC) if f.endswith(".png") and "_tmp" not in f)
    if P.ONLY: names = [n for n in names if n[:4] in P.ONLY]
    todo = [n for n in names if P.ONLY or not os.path.exists(os.path.join(P.DST, n))]
    for i, n in enumerate(todo):
        process(n)
        if i % 50 == 0: print("post", n, "%d/%d" % (i + 1, len(todo)), flush=True)
    print("done", len(todo))
