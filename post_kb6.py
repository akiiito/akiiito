"""post_kb6.py ― 第6話（アニメ調）の仕上げ。色はさわらず、アニメの撮影処理だけを足す
  ・ブルーム：明るいところ（蛍光灯・レジ画面・ハイライト）だけをにじませる（2段のぼかし）
  ・輪郭を少しだけシャープに（アンシャープマスク）
  ・集中線（focus：黒いマンガの線）／スピード線（speed：白い流れ線）／インパクト（imp：一瞬の白飛び＋色ずれ）
  ・うすいビネット
  python3 post_kb6.py [--src frames_KB6] [--dst frames_KB6_post] [--only 0001,0002]"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SRC = arg("--src", "frames_KB6"); DST = arg("--dst", "frames_KB6_post")
ONLY = set(arg("--only", "").split(",")) - {""}
os.makedirs(DST, exist_ok=True)

def blur(a, r):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255

def focus_lines(W, H, seed, n=120, inner=0.34):
    rng = np.random.default_rng(seed)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); cx, cy = W / 2, H * 0.45
    R = math.hypot(W, H)
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); w = rng.uniform(0.002, 0.009)
        r0 = R * rng.uniform(inner, inner + 0.15)
        p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        d.polygon([p0, (cx + math.cos(a - w) * R, cy + math.sin(a - w) * R), (cx + math.cos(a + w) * R, cy + math.sin(a + w) * R)], fill=255)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255

def speed_streaks(W, H, seed, n=50):
    rng = np.random.default_rng(seed)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for k in range(n):
        y = rng.uniform(0, H); x0 = rng.uniform(-W * 0.3, W); L = rng.uniform(0.2, 0.6) * W
        if 0.3 * H < y < 0.65 * H and rng.random() < 0.7: continue          # 真ん中（キャラ）はあけておく
        d.line([(x0, y), (x0 + L, y - L * 0.08)], fill=int(rng.uniform(120, 255)), width=int(rng.integers(2, 6)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32)[..., None] / 255

VIG = None
def process(name):
    global VIG
    a = np.asarray(Image.open(os.path.join(SRC, name)).convert("RGB"), np.float32) / 255
    H, W = a.shape[:2]
    mp = os.path.join(SRC, name[:-4] + ".json")
    m = json.load(open(mp)) if os.path.exists(mp) else {}
    fr = int(name[:4]); seed = (fr + 1) // 2                                # 2コマ打ちに合わせて線も2コマで変える
    # ブルーム
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hi = a * np.clip((lum[..., None] - 0.93) / 0.07, 0, 1) ** 2
    small = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR), np.float32) / 255
    b1 = blur(small, 3); b2 = blur(small, 12)
    bl = np.asarray(Image.fromarray((np.clip(b1 * 0.6 + b2 * 0.9, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
    a = a + bl * 0.35
    # シャープ
    a = a + (a - blur(a, 1.4)) * 0.45
    # 効果
    imp = float(m.get("imp", 0.0))
    if m.get("focus"):
        L = focus_lines(W, H, seed); a = a * (1 - L * 0.85)
    if m.get("speed"):
        a = a + speed_streaks(W, H, seed) * 0.35
    if imp > 0.02:
        sh = int(10 * imp)
        if sh > 0:
            r = np.roll(a[..., 0], sh, 1); b = np.roll(a[..., 2], -sh, 1); a = np.stack([r, a[..., 1], b], -1)
        a = a + imp * 0.08
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W]; d2 = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2
        VIG = (1 - 0.18 * np.clip(d2, 0, 1))[..., None].astype(np.float32)
    a = a * VIG
    # 2026-12-31：同じ中身のコマはハードリンクでまとめてある → その場で上書きせず、新しい一時ファイルに書いて原子的に置き換える（他のコマを変えない）
    out = os.path.join(DST, name); tmp = out + ".post_tmp.png"
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(tmp)
    os.replace(tmp, out)

if __name__ == "__main__":
    names = sorted(f for f in os.listdir(SRC) if f.endswith(".png") and "_tmp" not in f)
    if ONLY: names = [n for n in names if n[:4] in ONLY]
    todo = [n for n in names if ONLY or not os.path.exists(os.path.join(DST, n))]
    LINK = os.environ.get("KB_POST_LINK", "0") == "1"   # 2027-01-03：容量節約。元のコマが前のコマと同じファイル（ハードリンク）で、設定（json）も同じなら、出力もハードリンクにする（絵は同じ）
    prev = None
    for i, n in enumerate(todo):
        if LINK:
            sp = os.path.join(SRC, n); jp = sp[:-4] + ".json"
            mj = json.load(open(jp)) if os.path.exists(jp) else {}; mj.pop("t", None)          # 時刻以外（imp・focus・speed）が同じ
            key = (os.stat(sp).st_ino, json.dumps(mj, sort_keys=True), (int(n[:4]) + 1) // 2)      # 線の乱数（2コマ打ち）も同じ
            if prev and prev[0] == key and os.path.exists(prev[1]):
                out = os.path.join(DST, n); tmp = out + ".post_tmp.png"
                if os.path.exists(tmp): os.remove(tmp)
                os.link(prev[1], tmp); os.replace(tmp, out); prev = (key, out); continue
            process(n); prev = (key, os.path.join(DST, n))
        else:
            process(n)
        if i % 50 == 0: print("post", n, "%d/%d" % (i + 1, len(todo)), flush=True)
    print("done", len(todo))
