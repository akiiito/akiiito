"""
real_pov2.py ― リアルPOV v2（ドミール制作管理 director_brief・2027-01-02）
  別枠の非公開試作。ブロック調の本編とは別。素材（rpov2_private/：ドミール提供の実写風クリーンプレートと
  巨大妖怪の透過素材）は公開リポジトリに載せない（.git/info/exclude）。このファイルは合成の手順だけ。

  v2b（22:40 ドミール指示の修正）：
    ・遠い顔：左の街灯から横の光・黒い輪郭（髪と頭の縁は闇）・手前の雨と霧で一部が隠れる
    ・視差：店内の手前（レジ・棚）・窓・遠景を別の量だけ動かす（奥行きの推定マップ）
    ・顔：中心が動く／傾く／首を少し振る（射影で左右の奥行き）。窓枠・商品の裏を通って隠れる
    ・目と鼻の反射：店の窓（蛍光灯）の映り込みを角膜・鼻先に。首の向きと光の強さに連動
    ・3段：到達距離も加速の強さも毎回ちがう。第3段の直前に一瞬のため（わずかに引く）。停止でごく小さい反動
    ・息の結露：ガラスが白く曇り、細かい粒。反射もにじむ
  レイヤー（奥 → 手前）：外（雨）→ 顔 → 手前の雨・霧 → ガラス（反射・水滴・結露）→ 店内（遮蔽・床の映り込み）
  画像1枚の拡大やクロスフェードは使わない（顔は毎フレーム、距離から透視計算して置く）。

  使い方（tts の python：numpy / opencv）：
    python real_pov2.py --still 1.0,2.4,3.8,4.7 [--tag b]
    python real_pov2.py --range 3.6,6.2 --dir frames_test_b
    python real_pov2.py --all --dir frames_full_b
"""
import os, sys, math
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "rpov2_private")
def arg(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SCALE = float(arg("--scale", "1.0")); TAG = arg("--tag", "b")
FPS = 24; DUR = 12.0; N = int(DUR * FPS)
W0, H0 = 941, 1672
OW, OH = int(1080 * SCALE) // 2 * 2, int(1920 * SCALE) // 2 * 2
K = OW / W0
rng = np.random.default_rng(11)
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- 距離（3段：到達距離・加速の強さ・行きすぎを段ごとに変える）
D_FAR, D_END = 95.0, 7.5
#      開始, 終了, から, まで, 加速の強さ, 行きすぎ
STG = [(1.1, 2.4, 95.0, 52.0, 1.7, 0.02),
       (2.9, 3.8, 52.0, 17.0, 2.5, 0.035),
       (4.1, 4.7, 17.0, D_END, 3.6, 0.0)]
T_EYES, T_FOG, T_BACK = 6.0, 7.0, 9.0
def ease(u, p):   # 出だしはためて、後半で一気に（p が大きいほど急）
    u = min(1.0, max(0.0, u)); return u ** p / (u ** p + (1 - u) ** p)
def dist(t):
    iv = 1 / D_FAR
    for a, b, d0, d1, p, over in STG:
        if t >= a:
            u = (t - a) / (b - a)
            e = ease(u, p) + over * math.sin(math.pi * min(1.0, u)) * u ** 3 * 1.0
            iv = 1 / d0 + (1 / d1 - 1 / d0) * e
    if 3.8 <= t < 4.1:                       # 第3段の前の「ため」：わずかに引く
        iv *= 1 - 0.035 * math.sin(math.pi * (t - 3.8) / 0.3)
    if t < 1.1: iv *= 1 + 0.01 * math.sin(t * 2.3)
    if t >= 4.7:                             # 停止：ガラスの寸前で、ごく小さい反動（減衰するばね）
        u = t - 4.7
        iv = 1 / D_END * (1 - 0.018 * math.exp(-u * 7) * math.sin(u * 22) + 0.004 * math.sin(u * 1.3) * smooth((u - 0.6) / 1.0))
    if t >= T_BACK:
        u = smooth((t - T_BACK) / 3.0) ** 1.4
        iv = 1 / D_END + (1 / 60.0 - 1 / D_END) * u
    return 1 / iv

# 透視（素材座標）：地平線 y_h・焦点 f（28mm 相当）
Y_H, F, XC, EYE = 760.0, 1100.0, 470.0, 1.6
E_SP = 4.6
GAIN = float(arg("--gain", "1.5"))
PUPIL_R, PUPIL_L = (854.0, 534.0), (432.0, 539.0)
NOSE = (640.0, 725.0)
def iu(d): return (1 / d - 1 / D_FAR) / (1 / D_END - 1 / D_FAR)    # 0（遠い）→ 1（寸前）
def lerp_keys(u, keys):
    for (u0, v0), (u1, v1) in zip(keys, keys[1:]):
        if u <= u1: return v0 + (v1 - v0) * smooth((u - u0) / (u1 - u0 + 1e-9))
    return keys[-1][1]
# 画面上の「右目」の横位置（素材座標）：遠く＝右の窓の左寄り → 第1段の終わりに窓枠と棚の裏 → 第2段で右へ → 片目が窓のまん中
UK = [iu(95.0), iu(52.0), iu(17.0), iu(D_END)]
def head_screen(d, t):
    u = iu(d)
    xe = lerp_keys(u, [(UK[0], 440.0), (UK[1], 370.0), (UK[2], 580.0), (UK[3], 690.0)])
    xe += 6.0 * math.sin(t * 0.8) * (1 - u)               # 遠くで、ゆらり
    Hm = 7.4 + 0.6 * smooth((d - 50) / 45) - (7.4 - 3.9) * smooth((17.0 - d) / (17.0 - D_END))
    y = Y_H - F * (Hm - EYE) / d
    s = F * E_SP / d / (PUPIL_R[0] - PUPIL_L[0])
    return xe, y, s

def head_pose(t, d):
    """首の振り（yaw）・傾き（roll）：段ごとに向きを変えて、こちらを探す。止まると正面へ"""
    yaw = lerp_keys(t, [(0, -10.0), (1.1, -10.0), (2.4, 8.0), (2.9, 8.0), (3.8, -6.0), (4.1, -6.0), (4.7, 2.5), (5.6, 0.0), (9.0, 0.0), (12.0, 6.0)])
    roll = lerp_keys(t, [(0, 4.0), (1.1, 4.0), (2.4, -3.0), (2.9, -3.0), (3.8, 2.5), (4.1, 2.5), (4.7, -1.5), (6.0, 0.0), (9.0, 0.0), (12.0, -3.0)])
    yaw += 1.5 * math.sin(t * 0.7); roll += 0.8 * math.sin(t * 0.5 + 1)
    return yaw, roll

# ---------------------------------------------------------------- 素材と層
def load():
    clean = cv2.imread(os.path.join(P, "photoreal_clean.png")).astype(np.float32) / 255
    cr = cv2.imread(os.path.join(P, "creature_layer.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    a = np.clip(cr[..., 3] / 253.0, 0, 1)
    rgb = cr[..., :3] / 255
    aa = np.maximum(a, 0.06)[..., None]
    rgb = np.clip((rgb - (1 - a[..., None]) * 1.0) / aa, 0, 1)      # 白い背景のふちをはがす
    yy = np.arange(cr.shape[0])[:, None] / cr.shape[0]
    a = a * (1 - np.clip((yy - 0.82) / 0.15, 0, 1)) ** 1.5          # 首の切れ目を闇にとかす
    h, w = a.shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((X - 640) / 520) ** 2 + ((Y - 680) / 600) ** 2)
    rgb = rgb * (1 - 0.45 * np.clip(r, 0, 1.2) ** 2.2)[..., None]   # 頭の丸み
    rgb = np.clip(rgb, 0, 1) ** 1.12
    inner = cv2.GaussianBlur(a, (0, 0), 28)                          # 縁からの近さ（黒い輪郭に使う）
    return clean, rgb, a, inner

def masks(clean):
    g = cv2.cvtColor((clean * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    pane = np.zeros((H0, W0), np.float32)
    cv2.rectangle(pane, (307, 268), (940, 978), 1, -1)
    cv2.rectangle(pane, (0, 268), (280, 402), 1, -1)
    cv2.rectangle(pane, (0, 462), (282, 792), 1, -1)
    occ = np.zeros((H0, W0), np.uint8)
    left = np.zeros((H0, W0), np.uint8); left[:, :300] = 1
    br = ((g > 45) & (left > 0)).astype(np.uint8)
    op = cv2.morphologyEx(br, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    occ |= cv2.dilate(op, np.ones((3, 3), np.uint8))
    lamp = np.zeros_like(occ); cv2.rectangle(lamp, (240, 560), (300, 800), 1, -1)
    occ[lamp > 0] = 0
    cv2.fillPoly(occ, [np.array([[818, 742], [941, 742], [941, 980], [818, 980]])], 1)
    cv2.fillPoly(occ, [np.array([[892, 528], [941, 518], [941, 980], [892, 980]])], 1)
    glass = cv2.GaussianBlur(pane * (1 - occ), (3, 3), 0)
    base = cv2.GaussianBlur(cv2.morphologyEx(clean, cv2.MORPH_OPEN, np.ones((27, 27), np.uint8)), (0, 0), 9)
    refl = np.clip(clean - base, 0, 1)
    keep = np.zeros((H0, W0), np.float32)
    keep[268:800] = 1.0; keep[800:860] = np.linspace(1, 0.25, 60)[:, None]; keep[860:] = 0.25
    keep[lamp > 0] = 0.1; keep[688:800] = np.minimum(keep[688:800], 0.12)
    refl *= (keep * glass)[..., None]
    outside = np.clip(clean - refl, 0, 1)
    floor = np.zeros((H0, W0), np.float32)
    cv2.fillPoly(floor, [np.array([[300, 1005], [830, 1005], [900, 1300], [230, 1300]])], 1)
    floor = cv2.GaussianBlur(floor, (0, 0), 25)
    # 視差の量（奥行きの逆数のめやす）：窓面 0.15・床と天井は手前ほど大・左右の棚は手前ほど大・レジ 1.0
    Y, X = np.mgrid[0:H0, 0:W0].astype(np.float32)
    pf = np.where(Y > 990, 0.15 + 0.85 * np.clip((Y - 990) / 682, 0, 1) ** 1.2, 0)
    pc = np.where(Y < 265, 0.15 + 0.3 * np.clip((265 - Y) / 265, 0, 1), 0)
    pl = np.where(X < 300, 0.15 + 0.7 * np.clip((300 - X) / 300, 0, 1) * np.clip((Y - 380) / 300, 0, 1), 0)
    pr = np.where(X > 815, 0.15 + 0.55 * np.clip((X - 815) / 126, 0, 1) * np.clip((Y - 500) / 300, 0, 1), 0)
    par = np.maximum.reduce([np.full_like(X, 0.15), pf, pc, pl, pr])
    par[Y > 1380] = np.maximum(par[Y > 1380], 1.0)
    par = cv2.GaussianBlur(par, (0, 0), 30)
    par = par * (1 - glass) + 0.15 * glass
    return glass, refl, outside, floor, par

# ---------------------------------------------------------------- 顔
def eye_warp(rgb, a, look):
    if abs(look[0]) < 0.05 and abs(look[1]) < 0.05: return rgb, a
    y0, y1, x0, x1 = 400, 680, 300, 1000                     # 目のまわりだけ計算（速さ）
    sub, sa = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    mx, my = xx.copy(), yy.copy()
    for (px, py) in (PUPIL_R, PUPIL_L):
        wgt = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (62.0 ** 2) * 1.6)
        mx -= look[0] * wgt; my -= look[1] * wgt
    rgb = rgb.copy(); a = a.copy()
    rgb[y0:y1, x0:x1] = cv2.remap(rgb, mx, my, cv2.INTER_CUBIC); a[y0:y1, x0:x1] = cv2.remap(a, mx, my, cv2.INTER_LINEAR)
    return rgb, a

def speculars(rgb, near, yaw, look, store):
    """目と鼻の反射：店の窓（明るい長方形＋蛍光灯）の映り込み。首の向き・目線と逆へずれ、店の光が当たるほど強い"""
    if near < 0.02: return rgb
    rgb = rgb.copy()
    dx = -yaw * 2.2
    for (px, py) in (PUPIL_R, PUPIL_L):
        cx, cy = px - look[0] + dx * 0.6 - 18, py - look[1] + 30
        r = 92
        y0, y1, x0, x1 = int(py - r), int(py + r), int(px - r), int(px + r)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        cornea = np.clip(1 - np.sqrt((xx - px + look[0]) ** 2 + (yy - py + look[1]) ** 2) / 78, 0, 1) ** 0.5
        # 店の中の映り込み：店のプレートを小さく・ゆがめて（凸面）
        sw, sh = 86, 56
        m = cv2.resize(store, (sw, sh), interpolation=cv2.INTER_AREA)
        canvas = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
        ox, oy = int(cx - x0 - sw / 2), int(cy - y0 - sh / 2)
        ox = min(max(ox, 0), canvas.shape[1] - sw); oy = min(max(oy, 0), canvas.shape[0] - sh)
        canvas[oy:oy + sh, ox:ox + sw] = m
        canvas = cv2.GaussianBlur(canvas, (0, 0), 0.9)
        rgb[y0:y1, x0:x1] += canvas * (cornea * 0.13 * near)[..., None]
        # 蛍光灯の映り込み（角膜のキャッチライト）：2本の細い光。首の向き・目線と連動
        cl = np.zeros((y1 - y0, x1 - x0), np.float32)
        lx, ly = int(cx - x0 + 6), int(py - look[1] - y0 - 24)
        for k2 in (0, 1):
            cv2.line(cl, (lx - 20, ly + k2 * 9), (lx + 22, ly + k2 * 9 - 2), 1.0, 3, cv2.LINE_AA)
        cl = cv2.GaussianBlur(cl, (0, 0), 1.1) * cornea
        rgb[y0:y1, x0:x1] += (cl * 0.75 * near)[..., None]
    # 鼻先：ぬれた皮膚のにじんだ光
    y0, y1, x0, x1 = int(NOSE[1] - 70), int(NOSE[1] + 70), int(NOSE[0] - 90), int(NOSE[0] + 90)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    hl = np.exp(-(((xx - NOSE[0] - dx) / 30) ** 2 + ((yy - NOSE[1] - 8) / 16) ** 2))
    rgb[y0:y1, x0:x1] += (hl * 0.16 * near)[..., None] * np.array([1.0, 0.98, 0.92], np.float32)
    return rgb

def place_face(rgb, a, t, d):
    xe, y, s = head_screen(d, t)
    yaw, roll = head_pose(t, d)
    s *= K; xe *= K; y *= K
    src, sa = rgb, a; pre = 1.0
    while s * pre < 0.5 and src.shape[0] > 64:
        src = cv2.pyrDown(src); sa = cv2.pyrDown(sa); pre *= 2
    ss = s * pre
    h, w = sa.shape
    # 首の振り：素材を平面として回す（射影）→ 近い側が大きく、遠い側が詰まる
    cx0, cy0 = w / 2, h / 2; f = w * 1.6
    ya, ra = math.radians(yaw), math.radians(roll)
    Kc = np.array([[f, 0, cx0], [0, f, cy0], [0, 0, 1]], np.float64)
    Ry = np.array([[math.cos(ya), 0, math.sin(ya)], [0, 1, 0], [-math.sin(ya), 0, math.cos(ya)]])
    Rz = np.array([[math.cos(ra), -math.sin(ra), 0], [math.sin(ra), math.cos(ra), 0], [0, 0, 1]])
    Hh = Kc @ Rz @ Ry @ np.linalg.inv(Kc)
    pp = Hh @ np.array([PUPIL_R[0] / pre, PUPIL_R[1] / pre, 1.0]); pp = pp[:2] / pp[2]
    S = np.array([[ss, 0, xe - ss * pp[0]], [0, ss, y - ss * pp[1]], [0, 0, 1]])
    M = S @ Hh
    fr = cv2.warpPerspective(src, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    fa = cv2.warpPerspective(sa, M, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return np.clip(fr, 0, 1), np.clip(fa, 0, 1), (xe, y, s), M, pre

def light_face(fr, fa, fin, d, geo):
    """遠い＝左の街灯からの横の光（暖色）＋闇に沈む縁（黒い輪郭）、近い＝窓からの店の光が下から"""
    xe, y, s = geo
    near = smooth((40.0 - d) / (40.0 - D_END)); far = 1 - near
    yy = (np.arange(OH, dtype=np.float32)[:, None] / OH)
    xx = np.arange(OW, dtype=np.float32)[None, :]
    yb = 978 * K / OH
    spill = np.clip(1 - (yb - yy) / 0.32, 0, 1) ** 1.6
    # 顔の幅の中での横位置（-1 左 … +1 右）
    half = 520 * s
    cxf = xe - 214 * s
    hx = np.clip((xx - cxf) / max(half, 1), -1.3, 1.3)
    side = np.clip(0.5 - 0.5 * hx, 0, 1) ** 1.6                 # 左が明るい
    amb = 0.5 * (0.75 + 0.25 * (1 - yy))
    L = amb * (near * 1.0 + far * 0.55) + far * 1.25 * side + 0.5 * near * spill
    warm = np.array([0.55, 0.78, 1.0], np.float32)             # BGR：暖色
    col = fr * L[..., None] * (far * (0.55 + 0.45 * warm) + near * np.array([1.0, 0.98, 0.95], np.float32)) * GAIN
    # 黒い輪郭：縁に近いほど闇（遠いほど強い）
    edge = np.clip(fin / 0.75, 0, 1) ** (1.2 + 1.8 * far)
    col *= (edge * (0.35 + 0.65 * near) + (1 - (0.35 + 0.65 * near)) * edge ** 2)[..., None]
    haze = 1 - math.exp(-d / 110.0)
    hc = np.array([0.055, 0.05, 0.045], np.float32)
    col = col * (1 - haze * 0.6) + hc * haze * 0.6
    sig = 0.35 + 1.4 * smooth((d - 20) / 80)
    col = cv2.GaussianBlur(col, (0, 0), sig * SCALE + 0.01)
    if near > 0.05:   # 寄り：拡大のやわらかさを締める（輪郭・毛穴・まつげ）＋コントラスト
        bl = cv2.GaussianBlur(col, (0, 0), 2.2 * SCALE)
        col = col + (col - bl) * 0.55 * near
        m = 0.12
        col = m + (col - m) * (1 + 0.28 * near)
    fa2 = cv2.GaussianBlur(fa, (0, 0), sig * SCALE + 0.01)
    return np.clip(col, 0, 1), fa2

def depth_occlusion(d):
    yy = np.arange(OH, dtype=np.float32) / K
    dg = np.where(yy > Y_H + 1, F * EYE / np.maximum(yy - Y_H, 1e-3), 1e9)
    m = (dg >= d).astype(np.float32)
    if d > 60.0: m[(yy > Y_H - 8) & (yy < Y_H + 30)] = 0
    return cv2.GaussianBlur(m[:, None].repeat(4, 1), (1, 9), 0)[:, :1]

# ---------------------------------------------------------------- 雨・水滴・霧
class Rain:
    def __init__(self):
        self.drops = [(rng.uniform(0, 940), rng.uniform(268, 978), rng.uniform(6, 30), rng.uniform(1.5, 3.2), rng.uniform(0, 12)) for _ in range(46)]
        self.fall = [(rng.uniform(0, 940), rng.uniform(0, 1), rng.uniform(0.7, 1.3), rng.uniform(0.5, 1.0)) for _ in range(520)]
        n = cv2.GaussianBlur(rng.random((H0 // 6, W0 // 6)).astype(np.float32), (0, 0), 6)
        self.mist = cv2.resize((n - n.min()) / (n.max() - n.min()), (OW, OH))
        self.cond = rng.random((OH, OW)).astype(np.float32)        # 結露の粒
    def layers(self, t):
        glassL = np.zeros((OH, OW), np.float32); outL = np.zeros((OH, OW), np.float32)
        for (x, y0, v, r, ph) in self.drops:
            tt = t + ph; stop = (math.sin(tt * 0.9 + ph) > 0.2)
            y = y0 + v * (tt * 0.6 if not stop else (math.floor(tt) * 0.5)); y = 268 + (y - 268) % 710
            cv2.circle(glassL, (int(x * K), int(y * K)), max(1, int(r * K)), 0.55, -1, cv2.LINE_AA)
            cv2.line(glassL, (int(x * K), int((y - 18) * K)), (int(x * K), int(y * K)), 0.18, 1, cv2.LINE_AA)
        for (x, ph, sp, br) in self.fall:
            y = ((ph + t * 1.9 * sp) % 1.0) * 760 + 250
            lit = 0.5 + 1.0 * math.exp(-((x - 270) / 160) ** 2)       # 街灯の近くの雨は光る
            cv2.line(outL, (int(x * K), int(y * K)), (int((x - 3) * K), int((y + 30) * K)), 0.22 * br * lit, 1, cv2.LINE_AA)
        mist = np.roll(self.mist, int(t * 9 * K), axis=1)
        return cv2.GaussianBlur(glassL, (0, 0), 0.8), cv2.GaussianBlur(outL, (0, 0), 0.7), mist

# ---------------------------------------------------------------- カメラ（視差つき）
def cam(t):
    """(tx, ty, back)：手持ちの息・段ごとに体が後ろへ（逆向きの慣性）・停止でごく小さい反動。大きな揺れはなし"""
    back = 0.0
    for (a, b, d0, d1, p, o), amp in zip(STG, (0.004, 0.007, 0.012)):
        u = t - (b - 0.12)
        if u > 0: back += amp * (1 - math.exp(-u * 6)) * (1 + 0.22 * math.exp(-u * 3.5) * math.cos(u * 12))
    back *= 1 - smooth((t - T_BACK) / 2.5) * 0.85
    calm = (1 - 0.8 * smooth((t - 4.75) / 0.35)) if t < 5.3 else (0.2 + 0.8 * smooth((t - T_BACK) / 1.5))
    tx = (2.2 * math.sin(t * 0.55) + 0.8 * math.sin(t * 1.9 + 1)) * calm
    ty = (1.6 * math.sin(t * 1.5) + 0.5 * math.sin(t * 2.7)) * calm + 160 * back * 0.0
    return tx, ty, back

# ---------------------------------------------------------------- 1フレーム
class Comp:
    def __init__(self):
        clean, self.rgb, self.a, self.inner = load()
        glass, refl, outside, floor, par = masks(clean)
        R = lambda im: cv2.resize(im, (OW, OH), interpolation=cv2.INTER_LANCZOS4)
        self.clean, self.glass, self.refl, self.outside, self.floor, self.par = R(clean), np.clip(R(glass), 0, 1), np.clip(R(refl), 0, 1), np.clip(R(outside), 0, 1), R(floor), R(par)
        self.store = cv2.resize(clean[900:1672, 150:941][::1, ::-1], (200, 130), interpolation=cv2.INTER_AREA)   # 角膜に映る店内
        self.rain = Rain()
        self.gy, self.gx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    def frame(self, t):
        d = dist(t); near = smooth((40.0 - d) / (40.0 - D_END))
        k = smooth((t - T_EYES) / 0.35)
        look = (-16 * (1 - k), 9 * (1 - k)) if t < T_BACK + 0.3 else (0, 0)
        yaw, roll = head_pose(t, d)
        rgb, a = eye_warp(self.rgb, self.a, look) if t >= 4.0 else (self.rgb, self.a)
        rgb = speculars(rgb, near, yaw, look, self.store)
        fr, fa, geo, M, pre = place_face(rgb, a, t, d)
        inner = self.inner
        for _ in range(int(round(math.log2(pre)))): inner = cv2.pyrDown(inner)
        fin = cv2.warpPerspective(inner, M, (OW, OH), flags=cv2.INTER_LINEAR)
        col, fa = light_face(fr, fa, fin, d, geo)
        fa = fa * depth_occlusion(d)
        gl, rn, mist = self.rain.layers(t)
        out = self.outside.copy()
        out = out * (1 - fa[..., None]) + col * fa[..., None]
        far = 1 - near
        # 顔の手前の雨と霧：遠いほど顔が雨にさえぎられる
        mistA = (0.025 + 0.30 * far ** 1.5) * (0.5 + 0.5 * mist) * fa
        out = out * (1 - mistA[..., None]) + np.array([0.09, 0.085, 0.08], np.float32) * mistA[..., None]
        out = out + rn[..., None] * (0.10 + 0.10 * far) * np.array([0.75, 0.88, 1.0], np.float32)
        # 息の結露：白く曇る（粒つき）・下の景色はにじむ
        fogA = 0.0
        if T_FOG <= t < T_BACK + 1.2:
            fogA = smooth((t - T_FOG) / 0.45) * (1 - smooth((t - T_FOG - 1.0) / 1.8))
        if fogA > 0.01:
            xe, y, s = geo
            fx, fy = xe - 215 * s, y + 250 * s
            blob = np.exp(-(((self.gx - fx) / (250 * K)) ** 2 + ((self.gy - fy) / (170 * K)) ** 2) * 1.1)
            grow = 0.55 + 0.45 * smooth((t - T_FOG) / 0.8)
            blob = np.clip(blob * (0.8 + 0.5 * self.rain.mist) - (1 - grow) * 0.5, 0, 1)
            fm = (blob * fogA * 0.9)[..., None]
            dots = (self.rain.cond > 0.985).astype(np.float32)[..., None] * 0.25
            haze = cv2.GaussianBlur(out, (0, 0), 9 * K) * 0.45 + np.array([0.42, 0.44, 0.46], np.float32) * 0.55 + dots
            out = out * (1 - fm) + haze * fm
            reflw = 1 - 0.5 * fm
        else:
            reflw = 1.0
        out = out + self.refl * reflw + gl[..., None] * np.array([0.5, 0.55, 0.6], np.float32) * (0.35 + 0.5 * near)
        # 視差：店内の各画素は par の量だけ動く（カメラが後ろへ：手前ほど縮む）。外と顔は遠いのでほぼ動かない
        tx, ty, back = cam(t)
        cx, cy = OW / 2, OH * 0.52
        p = self.par
        sc = 1 + back * 1.0 * p
        mx = cx + (self.gx - cx) * sc - tx * p * K * 2.2
        my = cy + (self.gy - cy) * sc - ty * p * K * 2.2
        interior = cv2.remap(self.clean, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        g3 = cv2.remap(self.glass, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)[..., None]
        flo = cv2.remap(self.floor, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        po = 0.03                                               # 外・顔：遠い
        Mo = np.float32([[1 + back * 3.0 * po, 0, -cx * back * 3.0 * po + tx * po * K * 2.2], [0, 1 + back * 3.0 * po, -cy * back * 3.0 * po + ty * po * K * 2.2]])
        Mo = cv2.invertAffineTransform(np.float32([[1 / (1 + back * 3 * po), 0, 0], [0, 1 / (1 + back * 3 * po), 0]])) if False else Mo
        outw = cv2.warpAffine(out, np.float32([[1, 0, tx * po * K * 2.2], [0, 1, ty * po * K * 2.2]]), (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img = interior * (1 - g3) + outw * g3
        # 床のつや面：窓（顔）の映り込み
        yb = int(990 * K); h = OH - yb
        srcf = (col * fa[..., None])[max(0, yb - h):yb][::-1]
        srcf = cv2.GaussianBlur(srcf, (0, 0), sigmaX=4 * K, sigmaY=22 * K)
        fall = np.exp(-np.arange(srcf.shape[0], dtype=np.float32) / (120 * K))[:, None, None]
        img[yb:yb + srcf.shape[0]] += srcf * fall * 0.22 * flo[yb:yb + srcf.shape[0], :, None]
        # 全体：わずかに拡大（縁を見せない）・色・粒子
        Mz = cv2.getRotationMatrix2D((OW / 2, OH / 2), 0, 1.014)
        img = cv2.warpAffine(img, Mz, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        img = np.clip(img, 0, 1) ** 1.04 * 0.97
        grain = rng.normal(0, 0.012, (OH // 2, OW // 2)).astype(np.float32)
        img += cv2.resize(grain, (OW, OH), interpolation=cv2.INTER_LINEAR)[..., None]
        return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), d

def main():
    C = Comp()
    if arg("--still"):
        out = os.path.join(P, "key_" + TAG); os.makedirs(out, exist_ok=True)
        for s in arg("--still").split(","):
            im, d = C.frame(float(s)); cv2.imwrite(os.path.join(out, "k_%05.2f.png" % float(s)), im); print("still", s, "d=%.1f" % d, flush=True)
        return
    if arg("--range"):
        a, b = map(float, arg("--range").split(",")); out = os.path.join(P, arg("--dir", "frames_test_" + TAG))
        fs = range(int(round(a * FPS)), int(round(b * FPS)))
    else:
        out = os.path.join(P, arg("--dir", "frames_full_" + TAG)); fs = range(N)
    os.makedirs(out, exist_ok=True)
    for i, f in enumerate(fs):
        p = os.path.join(out, "%04d.png" % (i + 1))
        im, d = C.frame(f / FPS); tmp = p + ".tmp.png"; cv2.imwrite(tmp, im); os.replace(tmp, p)
        if i % 24 == 0: print("frame", i + 1, "t=%.2f d=%.1f" % (f / FPS, d), flush=True)

if __name__ == "__main__":
    main()
