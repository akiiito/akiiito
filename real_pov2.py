"""
real_pov2.py ― リアルPOV v2（ドミール制作管理 director_brief・2027-01-02 22時）
  別枠の非公開試作。ブロック調の本編とは別。素材（rpov2_private/：ドミール提供の実写風クリーンプレートと
  巨大妖怪の透過素材）は公開リポジトリに載せない（.git/info/exclude）。このファイルは合成の手順だけ。

  レイヤー（奥 → 手前）：
    1. 店の外（クリーンプレートのガラス内から、ガラスの反射を引いたもの）＋外の雨
    2. 巨大な顔（3D の距離 d から、透視で位置・大きさを計算。地面・フェンスより奥なら下が隠れる）
       ・距離で暗さ・霞み・ぼけ、近いほど店の光が顔の下から当たる（窓からのもれ光）
    3. ガラス面：反射（蛍光灯・店内の映り込み・水滴）を加算／流れる水滴／息のくもり
    4. 店内（窓枠・棚・商品・ラック・冷蔵庫・レジ）＝遮蔽。床のつや面に窓（顔）の映り込み
    5. カメラ：段ごとに、体が逆へのけぞる慣性（小さく・ばねで戻る）。粒子ノイズ・色
  画像1枚の拡大やクロスフェードは使わない（顔は毎フレーム、距離から透視計算して置く）。

  使い方（tts の python：numpy / opencv）：
    python real_pov2.py --still 1.0,2.4,3.8,4.7        静止画（rpov2_private/key）
    python real_pov2.py --range 2.5,5.2 [--scale 1.0]  区間（rpov2_private/frames_test）
    python real_pov2.py --all [--scale 0.5]            全12秒（rpov2_private/frames_full or frames_prev）
"""
import os, sys, math
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "rpov2_private")
def arg(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SCALE = float(arg("--scale", "1.0"))
FPS = 24; DUR = 12.0; N = int(DUR * FPS)
W0, H0 = 941, 1672                      # 素材の大きさ（座標はこの大きさで書く）
OW, OH = int(1080 * SCALE) // 2 * 2, int(1920 * SCALE) // 2 * 2
K = OW / W0                             # 素材座標 → 出力座標
rng = np.random.default_rng(11)

def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- 距離の設計（3段の加速：段ごとに速く・間は短く）
D_FAR, D1, D2, D_END = 95.0, 50.0, 16.0, 7.5       # m（カメラから目まで。ガラスはカメラから約6.5m）
STG = [(1.1, 2.4, D_FAR, D1), (2.9, 3.8, D1, D2), (4.1, 4.7, D2, D_END)]
T_EYES, T_FOG, T_BACK = 6.0, 7.0, 9.0
def surge(u, over=0.0):   # 出だしはためて、後半で一気に（加速）、最後は止まる。over：行きすぎて戻る
    u = min(1.0, max(0.0, u)); e = u ** 2.2 / (u ** 2.2 + (1 - u) ** 2.2)
    return e + over * math.sin(math.pi * min(1, u * 1.0)) * u ** 3
def dist(t):
    d = D_FAR * (1 + 0.004 * math.sin(t * 1.7))            # 予兆：遠くでわずかに揺れる
    for i, (a, b, d0, d1) in enumerate(STG):
        if t >= a:
            u = (t - a) / (b - a)
            # 距離は 1/d が画面の大きさ：1/d で補間すると、見かけの大きさの伸びが加速になる
            iv = 1 / d0 + (1 / d1 - 1 / d0) * surge(u, 0.05 if i == 2 else 0.03)
            d = 1 / iv
    if t >= 4.7:
        d = D_END * (1 + 0.006 * math.sin((t - 4.7) * 1.3) * smooth((t - 5.0) / 1.0))   # 寸前で、呼吸
    if t >= T_BACK:
        u = smooth((t - T_BACK) / 3.0) ** 1.4
        d = 1 / (1 / D_END + (1 / 70.0 - 1 / D_END) * u)
    return d

# 透視（素材座標）：地平線 y_h・焦点 f（28mm 相当）
Y_H, F, XC, EYE = 760.0, 1100.0, 470.0, 1.6
E_SP = 4.6          # 目と目の間（m）：頭の高さ 20m 級
GAIN = float(arg("--gain", "1.5"))
PUPIL_R, PUPIL_L = (854.0, 534.0), (432.0, 539.0)    # 素材の瞳（右目＝画面右）
def head_screen(d):
    u = smooth((D_FAR - d) / (D_FAR - D_END))
    # 目の高さ（m）：あごが地面より上に浮く高さ（目からあごまで約6.7m）→ 第3段でガラスの前へ下がって、のぞきこむ
    Hm = 7.4 + 0.6 * smooth((d - 50) / 50) - (7.4 - 3.9) * smooth((16.0 - d) / (16.0 - D_END))
    X = 5.5 + (1.5 - 5.5) * u ** 0.7                       # 横（m）
    x = XC + F * X / d; y = Y_H - F * (Hm - EYE) / d
    s = F * E_SP / d / (PUPIL_R[0] - PUPIL_L[0])
    return x, y, s

# ---------------------------------------------------------------- 素材と層
def load():
    clean = cv2.imread(os.path.join(P, "photoreal_clean.png")).astype(np.float32) / 255
    cr = cv2.imread(os.path.join(P, "creature_layer.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    a = np.clip(cr[..., 3] / 253.0, 0, 1)
    rgb = cr[..., :3] / 255
    # 白い背景のふち（髪）の色をはがす：C = (C - (1-a)*白) / a
    aa = np.maximum(a, 0.06)[..., None]
    rgb = np.clip((rgb - (1 - a[..., None]) * 1.0) / aa, 0, 1)
    # 首の切れ目：下を闇にとかす（大首）
    yy = np.arange(cr.shape[0])[:, None] / cr.shape[0]
    a = a * (1 - np.clip((yy - 0.82) / 0.15, 0, 1)) ** 1.5
    # 丸みの陰：顔の中心（鼻）から外へ暗く（頭の球の形・髪の奥は闇）
    h, w = a.shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((X - 640) / 520) ** 2 + ((Y - 680) / 600) ** 2)
    rgb = rgb * (1 - 0.45 * np.clip(r, 0, 1.2) ** 2.2)[..., None]
    rgb = np.clip(rgb, 0, 1) ** 1.12
    return clean, rgb, a

def masks(clean):
    g = cv2.cvtColor((clean * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    pane = np.zeros((H0, W0), np.float32)
    cv2.rectangle(pane, (307, 268), (940, 978), 1, -1)
    cv2.rectangle(pane, (0, 268), (280, 402), 1, -1)
    cv2.rectangle(pane, (0, 462), (282, 792), 1, -1)
    occ = np.zeros((H0, W0), np.uint8)
    left = np.zeros((H0, W0), np.uint8); left[:, :300] = 1
    br = ((g > 45) & (left > 0)).astype(np.uint8)          # 左の窓：棚・商品・びん（明るい大きな塊）
    op = cv2.morphologyEx(br, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    occ |= cv2.dilate(op, np.ones((3, 3), np.uint8))
    lamp = np.zeros_like(occ); cv2.rectangle(lamp, (240, 560), (300, 800), 1, -1)   # 外の街灯は「外」
    occ[lamp > 0] = 0
    cv2.fillPoly(occ, [np.array([[818, 742], [941, 742], [941, 980], [818, 980]])], 1)   # 右のラック
    cv2.fillPoly(occ, [np.array([[892, 528], [941, 518], [941, 980], [892, 980]])], 1)   # 冷蔵庫
    glass = pane * (1 - occ)
    glass = cv2.GaussianBlur(glass, (3, 3), 0)
    # ガラスの反射：細い明るい線（蛍光灯・水滴）＝高域。外の明るいもの（街灯・ぬれた地面）は外に残す
    base = cv2.morphologyEx(clean, cv2.MORPH_OPEN, np.ones((27, 27), np.uint8))
    base = cv2.GaussianBlur(base, (0, 0), 9)
    refl = np.clip(clean - base, 0, 1)
    keep = np.zeros((H0, W0), np.float32)
    keep[268:800] = 1.0
    keep[800:860] = np.linspace(1, 0.25, 60)[:, None]; keep[860:] = 0.25
    keep[lamp > 0] = 0.1
    keep[688:800] = np.minimum(keep[688:800], 0.12)    # 遠くの自販機・家の明かり（外のもの）は反射に入れない
    refl *= (keep * glass)[..., None]
    outside = np.clip(clean - refl, 0, 1)
    # 床のつや面（窓の映り込みが出るところ）
    floor = np.zeros((H0, W0), np.float32)
    cv2.fillPoly(floor, [np.array([[300, 1005], [830, 1005], [900, 1300], [230, 1300]])], 1)
    floor = cv2.GaussianBlur(floor, (0, 0), 25)
    return glass, refl, outside, floor

# ---------------------------------------------------------------- 顔の描画
def eye_warp(rgb, a, look):   # 瞳を動かす（こちらを見る）：瞳のまわりだけ、なめらかに押す
    if abs(look[0]) < 0.05 and abs(look[1]) < 0.05: return rgb, a
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, my = xx.copy(), yy.copy()
    for (px, py) in (PUPIL_R, PUPIL_L):
        r2 = ((xx - px) ** 2 + (yy - py) ** 2) / (62.0 ** 2)
        wgt = np.exp(-r2 * 1.6)
        mx -= look[0] * wgt; my -= look[1] * wgt
    return cv2.remap(rgb, mx, my, cv2.INTER_CUBIC), cv2.remap(a, mx, my, cv2.INTER_LINEAR)

def place_face(rgb, a, t, d):
    x, y, s = head_screen(d)
    s *= K; x *= K; y *= K
    rot = math.radians(1.2 * math.sin(t * 0.45) + (0.0 if t < 4.7 else 0.6 * math.sin((t - 4.7) * 0.9)))
    src, sa = rgb, a
    pre = 1.0
    while s * pre < 0.5 and src.shape[0] > 64:              # 小さいときは先に縮める（ちらつき防止）
        src = cv2.pyrDown(src); sa = cv2.pyrDown(sa); pre *= 2
    ss = s * pre
    px, py = PUPIL_R[0] / pre, PUPIL_R[1] / pre
    c, sn = math.cos(rot) * ss, math.sin(rot) * ss
    M = np.float32([[c, -sn, x - (c * px - sn * py)], [sn, c, y - (sn * px + c * py)]])
    fr = cv2.warpAffine(src, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    fa = cv2.warpAffine(sa, M, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return np.clip(fr, 0, 1), np.clip(fa, 0, 1), (x, y, s)

def light_face(fr, fa, d, geo):
    """距離による光：遠い＝夜空と左の街灯だけ（ほぼ闇）、近い＝窓からの店の光が顔の下から当たる"""
    x, y, s = geo
    near = smooth((40.0 - d) / (40.0 - D_END))
    yy = (np.arange(OH, dtype=np.float32)[:, None] / OH)
    xx = (np.arange(OW, dtype=np.float32)[None, :] / OW)
    # 店のもれ光：窓の下（ガラスの下端 978）に近いほど強く、上は闇
    yb = 978 * K / OH
    spill = np.clip(1 - (yb - yy) / 0.32, 0, 1) ** 1.6
    amb = 0.55 + 0.1 * (1 - near)                           # 夜の環境光（雨の夜空・駐車場の照り返し）
    street = 0.10 * np.clip(1 - xx * 1.4, 0, 1) * (1 - near * 0.5)   # 左の街灯（暖色）
    L = amb * (0.75 + 0.25 * (1 - yy)) * (1 + 0.45 * (1 - near)) + 0.5 * near * spill
    col = fr * L[..., None] if L.ndim == 2 else fr * L
    col = col + fr * street[..., None] * np.array([0.35, 0.65, 1.0], np.float32)[None, None, ::-1]
    col *= np.array([0.95, 0.98, 1.0], np.float32) * GAIN   # 店の光の色（青白い）・露出
    # 霞（距離）：遠いほど外の闇の色へ
    haze = 1 - math.exp(-d / 110.0)
    hc = np.array([0.055, 0.05, 0.045], np.float32)
    col = col * (1 - haze * 0.6) + hc * haze * 0.6
    # ぼけ：焦点は店内。遠い顔はわずかに、寸前は少し
    sig = 0.6 + 1.4 * smooth((d - 20) / 80) + 0.5 * near
    col = cv2.GaussianBlur(col, (0, 0), sig * SCALE + 0.01)
    fa2 = cv2.GaussianBlur(fa, (0, 0), sig * SCALE + 0.01)
    return np.clip(col, 0, 1), fa2

def depth_occlusion(d):
    """地面・フェンス：顔より手前の地面の行は、顔を隠す（素材座標で地面の行 y の距離 = F*1.6/(y-Y_H)）"""
    yy = np.arange(OH, dtype=np.float32) / K
    dg = np.where(yy > Y_H + 1, F * EYE / np.maximum(yy - Y_H, 1e-3), 1e9)
    m = (dg >= d).astype(np.float32)                        # 1：顔が見える（地面がより遠い）
    fence = 60.0                                            # 奥のフェンス・植え込み（地平線のすぐ下）
    if d > fence: m[(yy > Y_H - 8) & (yy < Y_H + 30)] = 0
    m = cv2.GaussianBlur(m[:, None].repeat(4, 1), (1, 9), 0)[:, :1]
    return m

# ---------------------------------------------------------------- 雨・水滴
class Rain:
    def __init__(self):
        self.drops = [(rng.uniform(307, 940), rng.uniform(268, 978), rng.uniform(6, 30), rng.uniform(1.5, 3.2), rng.uniform(0, 12)) for _ in range(38)]
        self.fall = [(rng.uniform(300, 940), rng.uniform(0, 1), rng.uniform(0.7, 1.3)) for _ in range(260)]
    def layers(self, t):
        glassL = np.zeros((OH, OW), np.float32); outL = np.zeros((OH, OW), np.float32)
        for (x, y0, v, r, ph) in self.drops:    # ガラスを流れる水滴：止まって、すべる
            tt = t + ph; stop = (math.sin(tt * 0.9 + ph) > 0.2)
            y = y0 + v * (tt * 0.6 if not stop else (math.floor(tt) * 0.5))
            y = 268 + (y - 268) % 710
            cv2.circle(glassL, (int(x * K), int(y * K)), max(1, int(r * K)), 0.55, -1, cv2.LINE_AA)
            cv2.line(glassL, (int(x * K), int((y - 18) * K)), (int(x * K), int(y * K)), 0.18, 1, cv2.LINE_AA)
        for (x, ph, sp) in self.fall:            # 外の雨：窓の近くの光に照らされた細い線
            y = ((ph + t * 1.9 * sp) % 1.0) * 760 + 250
            cv2.line(outL, (int(x * K), int(y * K)), (int((x - 3) * K), int((y + 26) * K)), 0.2, 1, cv2.LINE_AA)
        return cv2.GaussianBlur(glassL, (0, 0), 0.8), cv2.GaussianBlur(outL, (0, 0), 0.7)

# ---------------------------------------------------------------- カメラ（慣性）
def cam_react(t):
    """段ごとに、体が逆（後ろ）へ：小さく縮めて、ばねで戻る。止まったら、ぴたっと。離れるとき、ほどける"""
    z = 0.0
    for (a, b, d0, d1), amp in zip(STG, (0.004, 0.007, 0.011)):
        u = t - (b - 0.15)
        if u > 0: z += amp * (1 - math.exp(-u * 6)) * (1 + 0.25 * math.exp(-u * 3) * math.cos(u * 11))
    z *= 1 - smooth((t - T_BACK) / 2.5) * 0.85
    by = 1.2 * math.sin(t * 1.5) * (1 - 0.8 * smooth((t - 4.8) / 0.4)) * (1 if t < 5.2 else 0.25 + 0.75 * smooth((t - T_BACK) / 1.5))
    return 1.0 - z, by

# ---------------------------------------------------------------- 1フレーム
class Comp:
    def __init__(self):
        clean, self.rgb, self.a = load()
        glass, refl, outside, floor = masks(clean)
        R = lambda im: cv2.resize(im, (OW, OH), interpolation=cv2.INTER_LANCZOS4)
        self.clean, self.glass, self.refl, self.outside, self.floor = R(clean), np.clip(R(glass), 0, 1), np.clip(R(refl), 0, 1), np.clip(R(outside), 0, 1), R(floor)
        self.rain = Rain()
    def frame(self, t):
        d = dist(t)
        k = smooth((t - T_EYES) / 0.35)
        look = (-16 * (1 - k), 9 * (1 - k)) if t < T_BACK + 0.3 else (0, 0)   # はじめは店の床を見る → こちらへ
        rgb, a = eye_warp(self.rgb, self.a, look) if t >= 4.0 else (self.rgb, self.a)
        fr, fa, geo = place_face(rgb, a, t, d)
        col, fa = light_face(fr, fa, d, geo)
        fa = fa * depth_occlusion(d)
        vis = t >= 0.0
        out = self.outside.copy()
        gl, rn = self.rain.layers(t)
        near = smooth((40.0 - d) / (40.0 - D_END))
        out = out + rn[..., None] * (0.05 + 0.10 * near) * np.array([0.9, 0.95, 1.0], np.float32)
        if vis: out = out * (1 - fa[..., None]) + col * fa[..., None]
        # ガラス：息のくもり（顔の鼻・口の前）
        fogA = 0.0
        if T_FOG <= t < T_BACK + 1.0:
            fogA = smooth((t - T_FOG) / 0.5) * (1 - smooth((t - T_FOG - 0.9) / 1.6))
        if fogA > 0.01:
            x, y, s = geo
            fx, fy = x - 90 * s, y + 420 * s
            yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
            blob = np.exp(-(((xx - fx) / (230 * K)) ** 2 + ((yy - fy) / (150 * K)) ** 2) * 1.2)
            noise = cv2.GaussianBlur(rng.random((OH // 8, OW // 8)).astype(np.float32), (0, 0), 1.5)
            noise = cv2.resize(noise, (OW, OH)); blob *= 0.75 + 0.5 * noise
            fm = (blob * fogA * 0.55)[..., None]
            out = out * (1 - fm) + (cv2.GaussianBlur(out, (0, 0), 6 * K) * 0.7 + np.array([0.33, 0.35, 0.36], np.float32) * 0.3) * fm
        # ガラスの反射は顔の上にのる（加算）＋流れる水滴
        out = out + self.refl + gl[..., None] * np.array([0.5, 0.55, 0.6], np.float32) * (0.35 + 0.5 * near)
        g3 = self.glass[..., None]
        img = self.clean * (1 - g3) + out * g3
        # 床のつや面：窓の映り込み（ガラスの下端で上下反転・縦にぼかす）
        if vis:
            yb = int(990 * K); h = OH - yb
            src = (col * fa[..., None])[max(0, yb - h):yb][::-1]
            src = cv2.GaussianBlur(src, (0, 0), sigmaX=4 * K, sigmaY=22 * K)
            fall = np.exp(-np.arange(src.shape[0], dtype=np.float32) / (120 * K))[:, None, None]
            img[yb:yb + src.shape[0]] += src * fall * 0.22 * self.floor[yb:yb + src.shape[0], :, None]
        # カメラの慣性（逆へ）
        z, by = cam_react(t)
        M = cv2.getRotationMatrix2D((OW / 2, OH * 0.55), 0, 1.0 / z * 1.0 + 0.012)
        M[1, 2] += by * K
        img = cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        # 撮影の色と粒子：少し暗く、緑がかった蛍光灯、動く粒子
        img = np.clip(img, 0, 1) ** 1.04 * 0.97
        grain = rng.normal(0, 0.012, (OH // 2, OW // 2)).astype(np.float32)
        img += cv2.resize(grain, (OW, OH), interpolation=cv2.INTER_LINEAR)[..., None]
        return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), d

def main():
    C = Comp()
    if arg("--still"):
        out = os.path.join(P, "key"); os.makedirs(out, exist_ok=True)
        for s in arg("--still").split(","):
            im, d = C.frame(float(s)); cv2.imwrite(os.path.join(out, "k_%05.2f.png" % float(s)), im); print("still", s, "d=%.1f" % d, flush=True)
        return
    if arg("--range"):
        a, b = map(float, arg("--range").split(",")); out = os.path.join(P, arg("--dir", "frames_test"))
        fs = range(int(round(a * FPS)), int(round(b * FPS)))
    else:
        out = os.path.join(P, arg("--dir", "frames_full")); fs = range(N)
    os.makedirs(out, exist_ok=True)
    for i, f in enumerate(fs):
        p = os.path.join(out, "%04d.png" % (i + 1))
        im, d = C.frame(f / FPS); tmp = p + ".tmp.png"; cv2.imwrite(tmp, im); os.replace(tmp, p)
        if i % 24 == 0: print("frame", i + 1, "t=%.2f d=%.1f" % (f / FPS, d), flush=True)

if __name__ == "__main__":
    main()
