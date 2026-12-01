"""post_ik1.py ― 異形狩り 第1話の仕上げ（post_gk6 と同じ処理）：post_gk1 の処理のあと、世界のバグ（ずれ・色割れ）と、割れた画面（ひび）を重ねる
  python3 post_gk5.py --src frames_IK1 --dst frames_IK1_post"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import post_gk1 as P
import post_gk4 as G
SRC, DST = P.SRC, P.DST
W_, H_ = P.W_, P.H_
def make_crack():
    """画面のひび：中心から放射状に走る線＋輪のように回るひび（白い光と黒い影）"""
    rng = np.random.default_rng(13)
    cx, cy = W_ * 0.6, H_ * 0.33
    dark = Image.new("L", (W_, H_), 0); lite = Image.new("L", (W_, H_), 0)
    dd, dl = ImageDraw.Draw(dark), ImageDraw.Draw(lite)
    rays = []
    for k in range(17):
        a = 2 * math.pi * k / 17 + rng.uniform(-0.15, 0.15); r = 0; x, y = cx, cy; pts = [(x, y)]
        L = rng.uniform(0.55, 1.3) * max(W_, H_)
        while r < L:
            st = rng.uniform(40, 120); a += rng.uniform(-0.25, 0.25); x += math.cos(a) * st; y += math.sin(a) * st; r += st; pts.append((x, y))
        rays.append(pts)
        w = int(rng.integers(3, 7))
        dd.line(pts, fill=255, width=w); dl.line([(px + 2, py + 1) for px, py in pts], fill=255, width=max(1, w - 2))
        for j in range(1, len(pts) - 1, 2):                                  # 枝分かれ
            if rng.random() < 0.5:
                bx, by = pts[j]; ba = a + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1); q = [(bx, by)]
                for _ in range(int(rng.integers(2, 5))):
                    bx += math.cos(ba) * rng.uniform(30, 80); by += math.sin(ba) * rng.uniform(30, 80); ba += rng.uniform(-0.3, 0.3); q.append((bx, by))
                dd.line(q, fill=200, width=2); dl.line([(px + 1, py + 1) for px, py in q], fill=200, width=1)
    for ring_r in (70, 150, 260):                                             # 輪のひび
        for k in range(len(rays)):
            p0 = rays[k][min(len(rays[k]) - 1, int(ring_r / 80) + 1)]; p1 = rays[(k + 1) % len(rays)][min(len(rays[(k + 1) % len(rays)]) - 1, int(ring_r / 80) + 1)]
            if rng.random() < 0.7: dd.line([p0, p1], fill=220, width=3); dl.line([(p0[0] + 1, p0[1] + 1), (p1[0] + 1, p1[1] + 1)], fill=220, width=1)
    dd.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=255)
    dark = np.asarray(dark.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
    lite = np.asarray(lite.filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255
    return dark, lite
CRK = None
def process(name):
    global CRK
    P.process(name)
    m = json.load(open(os.path.join(SRC, name[:-4] + ".json")))
    g, cr = m.get("glitch", 0.0), m.get("crack", 0.0)
    if g < 0.01 and cr < 0.01: return
    a = np.asarray(Image.open(os.path.join(DST, name)).convert("RGB"), np.float32) / 255
    fr = int(name[:4])
    if cr > 0.01:
        if CRK is None: CRK = make_crack()
        dk, lt = CRK
        a = a * (1 - 0.85 * dk * cr) + lt * cr * 0.95
    if g > 0.01: a = G.glitch(a, g, fr)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(DST, name))
if __name__ == "__main__":
    names = sorted(f for f in os.listdir(SRC) if f.endswith(".png") and "_tmp" not in f)
    if P.ONLY: names = [n for n in names if n[:4] in P.ONLY]
    todo = [n for n in names if P.ONLY or not os.path.exists(os.path.join(DST, n))]
    for i, n in enumerate(todo):
        process(n)
        if i % 50 == 0: print("post", n, "%d/%d" % (i + 1, len(todo)), flush=True)
    print("done", len(todo))
