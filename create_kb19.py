"""
create_kb19.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第19話「店内での通話は、ご遠慮ください」（メリーさん）
  python create_kb19.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型H 都市伝説の再解釈。店の電話に「わたし、メリーさん。今、駅にいるの」→「今、お店の前にいるの」（自動ドアが勝手にひらく）
  →「今、あなたの後ろにいるの」（レイの肩の後ろに、宙に浮いた西洋人形）。レイはふり向かずに「…お客様」
  →「店内での通話は、ご遠慮ください」。用件はスマホの充電 → モバイルバッテリー1980円。最後に店の電話がまた鳴る（着信：きさらぎ駅）。
  第18話の反省：1画面2人まで／最後の絵をはっきり（レイと、となりで充電するメリーさん）／ホラー3か所／次回の引き。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb19_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB19" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb19_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB19
    LINES = [list(l) for l in KB19]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12

# ================================================================ 店
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
S = ST.build(A)
DOORS = S["DOORS"]

# ================================================================ 人物
UNI = {"blazer": (0.22, 0.62, 0.38), "skirt": (0.16, 0.17, 0.22), "ribbon": (0.97, 0.97, 0.97)}
def recolor(root, cmap, hair_gloss=True):
    for o in [root] + list(root.children_recursive):
        if o.type != "MESH": continue
        for m in o.data.materials:
            if not m: continue
            key = m.name.split("_")[-1]
            if key in cmap: AN.set_spec(m, base=cmap[key], shade=None)
            if "hair" in m.name and hair_gloss: AN.set_spec(m, gloss=0.55, gpos=0.62, rough=0.3)
            if "skin" in m.name: AN.set_spec(m, rim=0.25)
def objs(r_): return [r_] + list(r_.children_recursive)
def show(r_, on):
    for o in objs(r_):
        if o.type in ("MESH", "CURVE") and not o.name.startswith("hidden_"): o.hide_render = not on
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o

HOLD = {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))}
REI_POSES = {
    "idle": None,
    "tel": {"R": ((-0.22, 0.1, 1.17), (-0.14, 0.06, 1.38))},                     # 受話器を耳に
    "card": HOLD,                                                                # モバイルバッテリーをかかげる
    "sign": {"R": ((-0.2, 0.22, 1.08), (-0.15, 0.42, 1.1)), "L": ((0.2, 0.22, 1.08), (0.15, 0.42, 1.1))},   # 掲示カード：下の角を持つ（文字に手がかからない）
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- メリーさん（新キャラ）：西洋人形。金色の巻き髪・青いドレス・赤い大きなリボン・白いくつ下。少し宙に浮く
MC = {"blazer": (0.28, 0.42, 0.86), "skirt": (0.28, 0.42, 0.86), "shirt": (0.98, 0.97, 0.95), "ribbon": (0.88, 0.12, 0.22),
      "sock": (0.97, 0.97, 0.97), "shoe": (0.12, 0.08, 0.08)}
BOW = ST.cmat("marybow", (0.88, 0.12, 0.22), shade=(0.6, 0.06, 0.14), gloss=0.3)
MARY_POSES = {"idle": None,
              "tel": {"R": ((-0.2, 0.1, 1.17), (-0.13, 0.06, 1.37))},                                  # スマホを耳に
              "show": {"R": ((-0.17, 0.22, 1.1), (-0.05, 0.36, 1.24)), "L": ((0.17, 0.22, 1.1), (0.05, 0.36, 1.24))},   # スマホの画面を見せる
              "hold": {"R": ((-0.17, 0.2, 1.06), (-0.05, 0.32, 1.12)), "L": ((0.17, 0.2, 1.06), (0.07, 0.32, 1.08))}}   # 充電しながら抱える
MARY = {}
for pn, arms in MARY_POSES.items():
    nm = "mary_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.97, 0.8, 0.38), face="mary", ponytail=False, arms=arms); recolor(r_, MC)
    hm = [m for o in r_.children if o.name.startswith(nm + "_hair") for m in o.data.materials][0]
    H.upgrade(r_, nm, hm, seed=19)
    for s_ in (-1, 1):                                                       # 縦ロール（たてまき）
        cone(nm + "_curl", (0.15 * s_, -0.03, 1.22), 0.055, 0.012, 0.36, (0, 0, 0), hm, r_, 14)
        for k in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.05 - 0.011 * k, minor_radius=0.012, location=(0.15 * s_, -0.03, 1.33 - 0.1 * k))
            o = bpy.context.object; o.name = nm + "_curlring"; o.data.materials.append(hm); o.rotation_euler = (math.radians(14), 0, 0); o.parent = r_
        cone(nm + "_curlb", (0.08 * s_, -0.1, 1.2), 0.05, 0.012, 0.34, (math.radians(-8), 0, 0), hm, r_, 14)
        cone(nm + "_bow", (0.075 * s_, -0.02, 1.64), 0.055, 0.01, 0.12, (0, math.radians(90 * s_), 0), BOW, r_, 12)   # 頭の上の赤いリボン
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(0, -0.02, 1.64)); o = bpy.context.object; o.name = nm + "_bowknot"; o.data.materials.append(BOW); o.parent = r_
    MARY[pn] = r_
MSC = Matrix.Diagonal((0.84, 0.84, 0.84, 1))                                 # 人形なので小さめ
# ---- 小道具：店の電話（本体＋受話器）・メリーさんのスマホ・掲示カード・モバイルバッテリー
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
CARD, _ = decal_plane("card", A("kb19_tsuwa.png"))
PKG, _ = decal_plane("battpkg", A("kb19_battery.png"))
SCREEN, SCREEN_TEX = decal_plane("mscreen", A("kb19_phone_1.png"))
TELM = ST.cmat("telbody", (0.86, 0.84, 0.78), shade=(0.6, 0.58, 0.55), gloss=0.2)
TEL_P = V((1.22, 2.9, 1.01))
TELBASE = ST.bx("telbase", (TEL_P.x, TEL_P.y, TEL_P.z + 0.04), (0.2, 0.22, 0.08), TELM, 0.015)
HANDSET = ST.bx("handset", (0, 0, 0), (0.05, 0.055, 0.21), TELM, 0.012)
PHONE = ST.bx("mphone", (0, 0, 0), (0.075, 0.012, 0.15), ST.cmat("mphonecase", (0.94, 0.7, 0.78)), 0.008)
BATT_O = ST.bx("battbox", (0, 0, 0), (0.07, 0.025, 0.12), ST.cmat("battbody", (0.16, 0.16, 0.18), gloss=0.3), 0.01)
# ================================================================ ライト
LIGHT_RIG, SHADE_RIG, CEIL = [], [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        o = light("AREA", "ceil", (x, y, ST.ZC - 0.1), 70, (0.88, 0.95, 1.0), LIGHT_RIG, 2.2); o.data.use_shadow = False; CEIL.append(o)
o = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); o.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
light("SUN", "key", (0, 0, 5), 3.0, (1.0, 1.0, 1.0), SHADE_RIG, rot=(math.radians(40), 0, math.radians(-30)))
if STAGE in ("model", "shade", "base", "tex"):
    for o in LIGHT_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.3, 0.3, 0.32, 1); BG.inputs["Strength"].default_value = 0.6
else:
    for o in SHADE_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN, BLOB_MARY = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_mary", 0.4)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "mary_", "card", "battpkg", "mscreen", "handset", "mphone", "battbox")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
NOLINE = {"card", "battpkg", "mscreen"}
AN.NO_LINE.update(NOLINE); AN.DYN_SCALE.update({"card", "battpkg", "mscreen", "handset", "mphone", "battbox"})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "card", "battpkg", "mscreen")) and o.name not in NOLINE]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "mary_")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
MARY_FACE = {pn: bpy.data.materials["mary_%s_facemat" % pn] for pn in MARY}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
MARY_BACK = V((1.24, 3.72, 0))                               # レイの右肩の後ろ（客から見て左・少し奥）
MARY_FAR = V((1.06, 3.98, 0))                                # ふり向いたあと：少し下がる（カードを見せる間合い）
MARY_SIDE = V((1.3, 3.34, 0))                                # 最後：レイのとなり（カウンターの中）
FLOAT = 0.34                                                 # 宙に浮く高さ
def rei_state(t):
    if t < OKYAKU + 0.5: pn = "tel"
    elif TSUWA - 0.1 <= t < JUDEN + 0.2: pn = "sign"
    elif BATT - 0.1 <= t < MATA: pn = "card"
    else: pn = "idle"
    look = NY
    if TSUWA - 0.35 <= t < SHINAI: look = NY.lerp(flat(REI0, MARY_FAR), ramp(t, TSUWA - 0.35, 0.3)).normalized()    # メリーさんへふり向く
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    if MERA <= t < MERA + 1.6 or SHINAI <= t < SHINAI + 1.2: pn = "flail"
    else: pn = "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, REI0).lerp(NY, 0.6).normalized()), pn, True
def mary_state(t):
    if t < USHIRO: return Matrix.Identity(4), "idle", False
    if t < SHINAI:
        p = MARY_BACK if t < OKYAKU + 0.6 else MARY_FAR; look = flat(p, REI0)
        if t < TSUWA: pn = "tel"
        elif JUDEN - 0.1 <= t < BATT + 0.5: pn = "show"
        elif t >= MATA - 0.1: pn = "hold"
        else: pn = "idle"
        rise = FLOAT * ramp(t, USHIRO - 0.05, 0.25)                        # 下からすっと上がってくる
    else:
        p = MARY_SIDE; look = NY; pn = "hold"; rise = FLOAT * 0.6
    bob = 0.015 * math.sin(t * 2.6)
    m = Matrix.Translation(p + V((0, 0, rise + bob - 0.1 * (1 - ramp(t, USHIRO - 0.05, 0.25))))) @ rot_to(look) @ MSC
    return m, pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def mary_head(t): return head(mary_state(twos(t))[0])

def plane_at(o, p, n, w, h, up0=None):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))
def box_at(o, p, fwd, up=V((0, 0, 1))):
    """箱 o を p に、正面 fwd（ローカル -Y を向ける）・上 up で置く"""
    fwd = fwd.normalized(); up = (up - fwd * fwd.dot(up)).normalized(); x = fwd.cross(up) * -1
    o.matrix_world = Matrix(((x.x, -fwd.x, up.x, p.x), (x.y, -fwd.y, up.y, p.y), (x.z, -fwd.z, up.z, p.z), (0, 0, 0, 1)))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
REI_FRONT = (V((1.72, 2.05, 1.42)), V((1.5, 3.45, 1.4)), 30)                 # レイの正面（後ろの空間も入る）
def OVER_MARY(t):                                                             # メリーさんの目線（POV）：レイと、手元のカード／バッテリー
    rm = rei_state(twos(t))[0]; cp = rm @ V((0, 0.4, 1.2)); mh = mary_head(t)
    d = flat(mh, cp); sd = V((-d.y, d.x, 0))
    return mh + d * 0.1 + sd * 0.1 + V((0, 0, 0.0)), cp.lerp(rei_head(t), 0.45), 22
def REI_POV(t):                                                               # レイの目線：メリーさんの顔
    rh = rei_head(t); mh = mary_head(t); d = flat(rh, mh); sd = V((-d.y, d.x, 0))
    return rh + d * 0.16 + sd * 0.1 + V((0, 0, 0.03)), mh + V((0, 0, -0.04)), 30
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < MERA:                                                                                     # 受話器を持つレイ（ゆっくり寄る）
        u = ramp(t, 0.0, MERA); c = CU(rei_head(t), NY, lerp(1.05, 0.8, u), 0.12, -0.03, 28); return c[0], c[1], c[2], "hook"
    if t < DENWA:
        c = CU(shin_head(t), flat(SHIN0, REI0).lerp(NY, 0.6), 0.9, -0.12, -0.03, 28); return c[0], c[1], c[2], "mera"
    if t < MAE - 0.6:
        c = CU(rei_head(t), NY, 0.95, -0.1, -0.03, 28); return c[0], c[1], c[2], "denwa"
    if t < DOOR + 0.9:                                                                               # 入口：自動ドアが勝手にひらく
        u = ramp(t, MAE - 0.6, DOOR + 0.9 - MAE + 0.6)
        return V((1.5, -1.6, 1.5)).lerp(V((1.5, -2.3, 1.42)), u), V((1.5, -5.0, 1.15)), 24, "door"
    if t < OKYAKU:                                                                                   # レイの正面：後ろには、だれも … → いる
        u = ramp(t, USHIRO, OKYAKU - USHIRO); c0, l0, ln = REI_FRONT
        return c0.lerp(V((1.62, 2.35, 1.44)), u), l0, ln, "ushiro"
    if t < TSUWA - 0.35:
        c = CU(rei_head(t), NY, 0.8, 0.05, -0.04, 30); return c[0], c[1], c[2], "okyaku"
    if t < JUDEN:
        c = OVER_MARY(t); return c[0], c[1], c[2], "tsuwa"
    if t < JUDEN + 1.4:                                                                              # メリーさん（こまり顔）
        c = REI_POV(t); return c[0], c[1], c[2], "juden"
    if t < BATT:                                                                                     # スマホの画面：1%
        return phone_cam(t) + ("phone",)
    if t < MATA:
        c = OVER_MARY(t); return c[0], c[1], c[2], "batt"
    if t < SHINAI:
        c = REI_POV(t); return c[0], c[1] + V((0, 0, -0.04)), 28, "mata"
    if t < TAG:
        c = CU(shin_head(t), flat(SHIN0, REI0).lerp(NY, 0.6), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "shinai"
    u = ramp(t, TAG, END - TAG)                                                                      # 最後：レイと、となりで充電するメリーさん
    return V((1.5, 2.05, 1.4)).lerp(V((1.49, 2.2, 1.39)), u), V((1.45, 3.3, 1.32)), 30, "tagline"
def phone_cam(t):
    mm, _, _ = mary_state(twos(t)); sp = mm @ V((0, 0.4, 1.26)); n = (mm.to_3x3() @ PY).normalized()
    return sp + n * 0.24 + V((0, 0, 0.02)), sp, 30

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(USHIRO + 0.05, 0.12), (TSUWA + 0.6, 0.08)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((USHIRO + 0.05, 0.03, 0.5), (TSUWA + 0.6, 0.025, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def door_open(t): return ramp(t, DOOR, 0.35) * (1 - ramp(t, USHIRO + 1.0, 0.5))
RINGS = [(0.0, 0.5), (MAE - 0.6, 0.5), (RING2, 1.2)]
def ringing(t): return any(a <= t < a + d for a, d in RINGS)
def flicker(t):
    if DOOR <= t < USHIRO + 0.35:
        k = int(t * 14); return 0.08 if k % 5 in (1, 3) or k % 7 == 0 else 0.5
    return 1.0

# ================================================================ 1コマ
def mary_face(t):
    tk = mouth("mary", t)
    if t < TSUWA + 1.2: return ("creepytalk" if tk else "creepy")
    if t < JUDEN - 0.2: return "sad"
    if t < BATT + 1.4: return ("sadtalk" if tk else "sad") if talking("mary", t) else ("blink" if blink(t, 4) else "sad")
    if t < MATA - 0.1: return "happy"
    if t < SHINAI: return ("slytalk" if tk else "sly")
    if t >= RING2 + 0.3: return "sly"
    return "happy" if not blink(t, 6) else "blink"
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 受話器（レイの耳）／電話機（鳴るとふるえる）
    if rpose == "tel":
        hp = rm @ V((-0.15, 0.06, 1.36)); box_at(HANDSET, hp, (rm.to_3x3() @ V((-1, 0.3, 0))).normalized(), (rm.to_3x3() @ V((0.0, 0.25, 1))).normalized())
        HANDSET.hide_render = False
    else:
        HANDSET.hide_render = False
        HANDSET.matrix_world = Matrix.Translation(TEL_P + V((0, 0, 0.11))) @ Matrix.Rotation(math.pi / 2, 4, "X")
    jit = V((0.004 * math.sin(t * 90), 0, 0.003 * abs(math.sin(t * 70)))) if ringing(t) else V((0, 0, 0))
    TELBASE.location = TEL_P + V((0, 0, 0.04)) + jit
    # メリーさん
    mm, mpose, mvis = mary_state(tc)
    for pn, r_ in MARY.items():
        on = pn == mpose and mvis; show(r_, on)
        if on: r_.matrix_world = mm
    if mvis: set_face(MARY_FACE[mpose], A("face_mary_%s.png" % mary_face(t)))
    fwd = (mm.to_3x3() @ PY).normalized() if mvis else PY
    if mvis and mpose == "tel":
        pp = mm @ V((-0.13, 0.06, 1.37)); box_at(PHONE, pp, (mm.to_3x3() @ V((-1, 0.2, 0))).normalized()); PHONE.hide_render = False; SCREEN.hide_render = True
    elif mvis and mpose in ("show", "hold"):
        pp = mm @ (V((0, 0.4, 1.26)) if mpose == "show" else V((-0.02, 0.36, 1.13)))
        box_at(PHONE, pp, -fwd); PHONE.hide_render = False
        plane_at(SCREEN, pp + fwd * 0.008, fwd, 0.064, 0.13); SCREEN.hide_render = False
        set_face(SCREEN.data.materials[0], A("kb19_phone_1.png" if mpose == "show" else "kb19_phone_chg.png"))
    else: PHONE.hide_render = True; SCREEN.hide_render = True
    if mvis and mpose == "hold":
        box_at(BATT_O, mm @ V((0.08, 0.34, 1.07)), -fwd); BATT_O.hide_render = False
    else: BATT_O.hide_render = True
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    elif USHIRO <= t < TSUWA: se = "shockc"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 掲示カード／モバイルバッテリー：レイの胸の前に（かかげる）
    CARD.hide_render = True; PKG.hide_render = True
    if rpose in ("card", "sign"):
        u = ramp(t, (TSUWA if t < JUDEN + 0.5 else BATT) - 0.1, 0.3)
        n = (rm.to_3x3() @ PY).normalized()
        if t < JUDEN + 0.5: plane_at(CARD, rm @ V((0, 0.45, lerp(1.1, 1.22, u))), n, 0.3, 0.21); CARD.hide_render = False
        else: plane_at(PKG, rm @ V((0, 0.4, lerp(1.06, 1.2, u))), n, 0.17, 0.227); PKG.hide_render = False
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    mp = mm.to_translation(); BLOB_MARY.location = (mp.x, mp.y, 0.005); BLOB_MARY.hide_render = not mvis
    if STAGE == "light":
        eerie = t < TSUWA
        fl = flicker(t)
        for o in CEIL: o.data.energy = 70 * (0.32 if eerie else 1.0) * (fl if fl < 1 else 1.0)
        for n in TUBE_EM: n.inputs[1].default_value = 3.0 * (0.35 if fl < 0.2 else 1.0)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.75, 0.35, 1.0) if eerie else (0.7, 0.85, 1.0)
        RIM.data.energy = 260 if eerie else 110
        # キーライトはカメラ側の斜め上から（顔の下半分がトゥーンの影＝ピンクにならないように：第18話の反省）
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(USHIRO + 0.05, 1.0), (TSUWA + 0.6, 0.7), (DOOR, 0.3), (RING2, 0.3)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(USHIRO, OKYAKU), (TSUWA + 0.5, JUDEN)]
SPEED = []
def meta(t, shot):
    return {"t": t, "shot": shot, "imp": max([spike(t, a, g, 0.3) for a, g in IMPS] + [0.0]),
            "focus": any(a <= t < b for a, b in FOCUS), "speed": any(a <= t < b for a, b in SPEED)}

frames = TEST if TEST else list(range(1, N + 1, 2))
for f in frames:
    t = (f - 1) / FPS
    path = os.path.join(OUT, "%04d.png" % f)
    if not TEST and os.path.exists(path):
        nx = os.path.join(OUT, "%04d.png" % (f + 1))
        if f + 1 <= N and not os.path.exists(nx):
            shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
        continue
    shot = place(t)
    json.dump(meta(t, shot), open(os.path.join(OUT, "%04d.json" % f), "w"))
    if TEST: print("PROJ t=%.2f shot=%s" % (t, shot))
    tmp = os.path.join(OUT, "%04d_tmp.png" % f)
    sc.render.filepath = tmp
    import time; t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    if not TEST and f + 1 <= N:
        json.dump(meta(f / FPS, shot), open(os.path.join(OUT, "%04d.json" % (f + 1)), "w"))
        nx = os.path.join(OUT, "%04d.png" % (f + 1)); shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
    print("frame %s t=%.2f %.1fs" % (path, t, time.time() - t0), flush=True)
