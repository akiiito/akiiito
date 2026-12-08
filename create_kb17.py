"""
create_kb17.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第17話「人を見る目は、あります」（株式会社丑三ツ 人事部長・百目鬼）25秒版
  python create_kb17.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項。顔じゅうに目がある人事部長が、レイを本社に引き抜きに来る（カウンターごしの面接）。
  長所は「深夜に強い」、短所は「朝が来ない」。全部の目がギョロッ → レイは掲示カード「当店、副業禁止です」。
  人事部長は規則には逆らえず、本社への招待状を置いて帰る。うしろで前回の経理部長がまだ1円玉を数えている。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb17_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB17" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb17_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB17
    LINES = [list(l) for l in KB17]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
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
    o.name = name; o.data.materials.append(m)
    if parent: o.parent = parent
    return o

GIRL_L = ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))
REI_POSES = {
    "idle": None,
    "card": {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))},          # 掲示カードをかかげる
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
# ---- 元 営業部長・宵闇（深夜バイト）：ちょい役
BCU = {"hair": (0.04, 0.04, 0.05), "skin": (0.13, 0.13, 0.18), "blazer": UNI["blazer"], "shirt": (0.97, 0.97, 0.98), "pants": (0.06, 0.06, 0.08), "shoe": (0.03, 0.03, 0.04)}
HAT = ST.cmat("silkhat", (0.04, 0.04, 0.05), shade=(0.02, 0.02, 0.03), gloss=0.5, gpos=0.6, rim=0.3)
BAND = ST.cmat("hatband", (0.6, 0.08, 0.1))
nm = "bucho_idle"
BU, _ = T.boy(nm, (0, 0, 0), hair=(0.04, 0.04, 0.05), face="bucho", expr="grin"); recolor(BU, BCU)
for o in list(BU.children):
    if o.name.startswith((nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
W.cyl(nm + "_brim", (0, -0.01, 1.685), 0.2, 0.014, HAT).parent = BU
W.cyl(nm + "_crown", (0, -0.01, 1.81), 0.122, 0.24, HAT).parent = BU
W.cyl(nm + "_band", (0, -0.01, 1.715), 0.124, 0.04, BAND).parent = BU
# ---- 前回の経理部長・鬼頭：ちょい役（床で1円玉を数えつづける）
KC = {"hair": (0.05, 0.04, 0.04), "skin": (0.78, 0.2, 0.15), "blazer": (0.36, 0.37, 0.4), "shirt": (0.95, 0.95, 0.92), "pants": (0.3, 0.31, 0.34), "shoe": (0.05, 0.04, 0.04)}
HORN = ST.cmat("horn", (0.95, 0.9, 0.72), shade=(0.7, 0.6, 0.45), gloss=0.3)
nm = "keiri_crouch"
KE, _ = T.boy(nm, (0, 0, 0), hair=(0.05, 0.04, 0.04), face="keiri", expr="count",
              arms={"R": ((-0.2, 0.25, 1.0), (-0.14, 0.48, 0.86)), "L": ((0.2, 0.25, 1.0), (0.14, 0.48, 0.86))}); recolor(KE, KC)
for o in list(KE.children):
    if o.name.startswith((nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
for s_ in (-1, 1): cone(nm + "_horn", (0.07 * s_, -0.01, 1.76), 0.024, 0.003, 0.1, (0, math.radians(16 * s_), 0), HORN, KE, 12)
# ---- 丑三ツ 人事部長・百目鬼（新キャラ）：顔じゅうに目。青白い肌・紫紺のスーツ・なでつけた灰色の髪。頭と手の甲にも目
JC = {"hair": (0.5, 0.5, 0.55), "skin": (0.74, 0.8, 0.72), "blazer": (0.2, 0.15, 0.3), "shirt": (0.95, 0.95, 0.97), "pants": (0.16, 0.12, 0.22), "shoe": (0.05, 0.04, 0.06)}
JJ_POSES = {"idle": None,
            "ask": {"R": ((-0.18, 0.2, 1.12), (-0.05, 0.34, 1.15)), "L": ((0.18, 0.2, 1.12), (0.05, 0.34, 1.15))},       # 手を組んで面接
            "point": {"R": ((-0.2, 0.3, 1.3), (-0.14, 0.62, 1.38)), "L": ((0.2, 0.1, 1.1), (0.2, 0.16, 0.92))},       # レイを指名
            "spread": {"R": ((-0.3, 0.15, 1.35), (-0.36, 0.32, 1.6)), "L": ((0.3, 0.15, 1.35), (0.36, 0.32, 1.6))},   # 手のひらの目も見せる
            "give": {"R": ((-0.2, 0.3, 1.2), (-0.12, 0.58, 1.06)), "L": ((0.2, 0.1, 1.1), (0.2, 0.16, 0.92))}}       # 招待状をカウンターに
JEYE_M, JEYE_TEX = T.decal_mat("jeye_m", A("kb17_eye_shut.png")); AN.set_spec(JEYE_M, flat=True)
JEYES = []
def eye_plane(name, loc, n, size, parent):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.data.materials.append(JEYE_M); o.visible_shadow = False
    n = V(n).normalized(); up = V((0, 0, 1)) - n * n.z; up = up.normalized() if up.length > 1e-4 else V((0, 1, 0)); x = up.cross(n)
    o.matrix_world = Matrix(((x.x, up.x, n.x, loc[0]), (x.y, up.y, n.y, loc[1]), (x.z, up.z, n.z, loc[2]), (0, 0, 0, 1))) @ Matrix.Diagonal((size, size, 1, 1))
    o.parent = parent; JEYES.append(o); return o
JJ = {}
HEAD_EYES = [(0, 0.55, 0.83, 0.06), (-0.9, 0.3, 0.3, 0.055), (0.9, 0.3, 0.3, 0.055), (-0.55, -0.35, 0.75, 0.045), (0.55, -0.35, 0.75, 0.045), (0, -0.95, 0.3, 0.06)]
for pn, arms in JJ_POSES.items():
    nm = "jinji_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=JC["hair"], face="jinji", expr="shut", arms=arms); recolor(r_, JC)
    for o in list(r_.children):
        if o.name.startswith((nm + "_tuft", nm + "_bang", nm + "_hair")): o.hide_render = True; o.name = "hidden_" + o.name   # はげ頭（目が見える）
    hc = V((0, 0, 1.57))
    for k, (dx, dy, dz, sz) in enumerate(HEAD_EYES):
        d = V((dx, dy, dz)).normalized(); d2 = V((d.x * 0.94, d.y * 0.97, d.z * 1.02)); eye_plane(nm + "_heye%d" % k, hc + d2 * 0.128, d, sz, r_)
    hands = {"R": (-0.22, 0.05, 0.86), "L": (0.22, 0.05, 0.86)}
    for sd, (el, hn) in (arms or {}).items(): hands[sd] = (hn[0], hn[1], hn[2] - 0.02)
    for sd, hp in hands.items():                                                # 手の甲（外側）の目
        hv = V(hp); out = V((hv.x, 0.0, 0.0)).normalized() if abs(hv.x) > 1e-3 else V((1, 0, 0))
        if pn == "spread": out = V((0, 1, 0.3)).normalized()                     # 手のひらをレイへ向ける
        elif pn in ("ask", "point", "give") and sd == "R" or pn == "ask": out = V((out.x * 0.5, 0.6, 0.5)).normalized()
        eye_plane(nm + "_hand_eye" + sd, hv + out * 0.042, out, 0.04, r_)
    JJ[pn] = r_
JSC = Matrix.Diagonal((1.02, 1.02, 1.1, 1))                                    # 人事部長は細くて背が高い
# ---- 小道具：掲示カード・招待状・時計・床の1円玉（前回のつづき）
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
CARD, _ = decal_plane("card", A("kb17_fukugyo.png"))
ENV, _ = decal_plane("shotai", A("kb17_shotai.png"))
SOROBAN, _ = decal_plane("soroban", A("kb16_soroban.png"))
COIN_M = ST.cmat("coin1", (0.82, 0.83, 0.86), shade=(0.55, 0.56, 0.6), gloss=0.7, gpos=0.5)
bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.022, depth=0.003); ONE = bpy.context.object; ONE.name = "coin_one"; ONE.data.materials.append(COIN_M)
ONE.hide_render = True
import random
rng = random.Random(17)
KE_SIT = V((2.75, 1.7, 0))                                    # 経理部長：入口の近くの床
COINS = []
for i in range(70):
    o = bpy.data.objects.new("coin_%03d" % i, ONE.data); bpy.context.collection.objects.link(o)
    if i < 40:
        r = 0.4 * math.sqrt(rng.random()); a = rng.random() * 2 * math.pi
        o.location = (KE_SIT.x + r * math.cos(a), KE_SIT.y - 0.35 + 0.6 * r * math.sin(a), 0.002)
        o.rotation_euler = (rng.random() * 0.3, rng.random() * 0.3, rng.random() * 6.3)
    else:
        k = i - 40; o.location = (KE_SIT.x + 0.25 + 0.05 * (k % 3), KE_SIT.y - 0.2, 0.002 + 0.003 * (k // 3))
    COINS.append(o)
ST.bx("clockbox", (1.35, 4.37, 2.5), (0.56, 0.1, 0.25), ST.cmat("clockbody", (0.08, 0.08, 0.09)), 0.01)
CLOCK, _ = decal_plane("clockface", A("kb13_clock_200.png"))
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
BLOB_REI, BLOB_BU, BLOB_SHIN, BLOB_KE, BLOB_JJ = blob("blob_rei", 0.5), blob("blob_bu", 0.55), blob("blob_shin", 0.5), blob("blob_ke", 0.6), blob("blob_jj", 0.55)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "bucho_", "keiri_", "jinji_", "card", "shotai", "soroban", "coin", "clockface")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
NOLINE = {"card", "shotai", "soroban", "clockface", "coin_one"} | {o.name for o in COINS} | {o.name for o in JEYES}
AN.NO_LINE.update(NOLINE); AN.DYN_SCALE.update({"card", "shotai", "soroban", "coin_one"} | {o.name for o in COINS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "card", "shotai", "soroban", "clockface", "coin")) and o.name not in NOLINE]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "bucho_", "keiri_", "jinji_")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
BU_FACE = bpy.data.materials["bucho_idle_facemat"]
KE_FACE = bpy.data.materials["keiri_crouch_facemat"]
JJ_FACE = {pn: bpy.data.materials["jinji_%s_facemat" % pn] for pn in JJ}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
BU_IN = V((2.11, 3.45, 0))                                   # 宵闇：レイと新人のあいだ
JJ0 = V((1.85, 2.0, 0))                                      # 人事部長：レイの前（カウンターの外）
ENV_P = V((1.5, 2.55, 1.024))                                # 招待状を置く所
BSC = Matrix.Diagonal((1.08, 1.08, 1.12, 1))
KSC = Matrix.Diagonal((1.16, 1.12, 1.06, 1))
KE_M = Matrix.Translation(KE_SIT + V((0, 0, -0.5))) @ Matrix.Rotation(math.atan2(-NY.x, NY.y), 4, "Z") @ Matrix.Rotation(-0.2, 4, "X") @ KSC
def jj_state(t):
    pn = "ask"; look = REI0; lean = 0.0
    if t < SHIN1: pn = "idle"
    if SAIYO - 0.1 <= t < CHOSHO: pn = "point"
    if MITEIRU - 0.1 <= t < OKOTOBA + 0.3: pn = "spread"
    if SHIKATA - 0.1 <= t < HONSHA + 0.6: pn = "idle"; lean = 0.15 * ramp(t, SHIKATA - 0.1, 0.4)        # しょんぼり
    if HONSHA + 0.6 <= t: pn = "give" if t < SHACHO + 0.3 else "idle"
    if t >= SHACHO + 0.3: look = V((1.85, 0.0, 0))                                              # 帰っていく
    p = JJ0
    if t >= SHACHO + 0.3: p = JJ0.lerp(V((2.6, 0.9, 0)), ramp(t, SHACHO + 0.3, 1.6))
    m = Matrix.Translation(p) @ rot_to(flat(p, look) if (look - p).length > 1e-3 else NY) @ Matrix.Rotation(lean, 4, "X")
    return m @ JSC, pn, not (t >= TAG - 0.3)
def bu_state(t): return Matrix.Translation(BU_IN) @ rot_to(flat(BU_IN, JJ0)) @ BSC, "idle", True
def rei_state(t):
    pn = "card" if OKOTOBA + 0.4 <= t < SHIKATA + 0.3 else "idle"
    look = NY
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    if SHIN1 <= t < SHIN1 + 1.6 or SHACHO <= t < SHACHO + 1.3: pn = "flail"
    else: pn = "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, JJ0)), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def jj_head(t): return head(jj_state(twos(t))[0], False)

def plane_at(o, p, n, w, h):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
    n = n.normalized(); up = V((0, 0, 1)) - n * n.z
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
SKIP = []
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < SHIN1:                                                                                          # 顔のアップ：目が順にひらく（ゆっくり寄る）
        u = ramp(t, 0.0, SHIN1); c = CU(jj_head(t), flat(JJ0, REI0), lerp(0.8, 0.6, u), 0.06, -0.03, 28); return c[0], c[1], c[2], "hook"
    if t < SAIYO:
        c = CU(shin_head(t), flat(SHIN0, JJ0), 0.9, -0.12, -0.03, 28); return c[0], c[1], c[2], "shin1"
    if t < SAIYO + 1.4: return V((1.2, 3.6, 1.72)), jj_head(t) + V((0, 0, -0.18)), 28, "saiyo"            # レイの肩ごし：人事部長がこちらを指名
    if t < CHOSHO:                                                                                          # 床で数えつづける経理部長（ちょい役）
        kh = KE_M @ V((0, 0, 1.57)); return KE_SIT + V((0.05, -0.85, 0.85)), kh + V((0, 0, -0.1)), 28, "keiri_cameo"
    if t < CHOSHO_A:
        c = CU(jj_head(t), flat(JJ0, REI0), 0.85, -0.12, -0.04, 27); return c[0], c[1], c[2], "chosho"
    if t < TANSHO:
        c = CU(rei_head(t), NY, 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "chosho_a"
    if t < TANSHO_A:
        c = CU(jj_head(t), flat(JJ0, REI0), 0.85, 0.12, -0.04, 27); return c[0], c[1], c[2], "tansho"
    if t < MITEIRU:                                                                                        # レイ＋うしろの時計（2:00）
        c = CU(rei_head(t), NY, 1.0, -0.12, -0.05, 26); return c[0], c[1] + V((0, 0, 0.12)), c[2], "tansho_a"
    if t < OKOTOBA:                                                                                        # 下からあおる：全部の目
        c = CU(jj_head(t), flat(JJ0, REI0), 0.58, 0.0, -0.24, 24); return c[0], c[1] + V((0, 0, 0.1)), c[2], "miteiru"
    if t < KINSHI:
        c = CU(rei_head(t), NY, 1.0, -0.1, -0.03, 28); return c[0], c[1], c[2], "okotoba"
    if t < SHIKATA:                                                                                        # 人事部長の肩ごしに：掲示カード
        cp = rei_state(twos(t))[0] @ V((0, 0.47, 1.3)); return V((1.78, 2.25, 1.55)), cp + V((0, 0, 0.04)), 30, "kinshi"
    if t < HONSHA + 1.0:
        c = CU(jj_head(t), flat(JJ0, REI0), 0.85, 0.1, -0.05, 27); return c[0], c[1], c[2], "shikata"
    if t < SHACHO: return V((1.5, 2.25, 1.38)), ENV_P + V((0, 0.02, 0)), 40, "honsha"                      # 招待状のアップ
    if t < TAG:
        c = CU(shin_head(t), flat(SHIN0, JJ0), 0.95, -0.15, -0.03, 26); return c[0], c[1], c[2], "shacho"
    u = ramp(t, TAG, END - TAG)
    return V((1.5, 1.95, 1.3)).lerp(V((1.52, 2.15, 1.32)), u), V((1.48, 4.3, 1.92)), 24, "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(MITEIRU + 0.05, 0.1), (KINSHI + 0.6, 0.08)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((MITEIRU + 0.05, 0.035, 0.5), (KINSHI + 0.6, 0.03, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def jj_face(t):
    tk = mouth("jinji", t)
    if t < MENSETSU: return "shut", "shut"
    if t < MENSETSU + 0.45: return "wake1", "shut"
    if t < MENSETSU + 0.9: return "wake2", "shut"
    if MITEIRU <= t < OKOTOBA + 0.4: return ("glaretalk" if tk else "glare"), "glare"
    if SHIKATA - 0.1 <= t < HONSHA + 0.6: return ("sadtalk" if tk else "sad"), "sad"
    if t >= SHACHO: return "smile", "open"
    if talking("jinji", t): return ("talk" if tk else "base"), "open"
    if blink(t, 5): return "blink", "shut"
    return "base", "open"
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    plane_at(CLOCK, V((1.35, 4.315, 2.5)), NY, 0.5, 0.195)
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 人事部長
    jm, jpose, jvis = jj_state(tc)
    for pn, r_ in JJ.items():
        on = pn == jpose and jvis; show(r_, on)
        if on: r_.matrix_world = jm
        for o in r_.children:
            if o in JEYES: o.hide_render = not on
    fe, ee = jj_face(t)
    set_face(JJ_FACE[jpose], A("face_jinji_%s.png" % fe))
    JEYE_TEX.image = bpy.data.images.load(A("kb17_eye_%s.png" % ee), check_existing=True)
    # 宵闇（ちょい役）
    bm, _, _ = bu_state(tc); BU.matrix_world = bm
    if SHACHO <= t < TAG: be = "shock"
    elif t < SAIYO: be = "shock"                                           # 人事部長がこわい
    elif blink(t, 5): be = "blink"
    else: be = "grin"
    set_face(BU_FACE, A("face_bucho_%s.png" % be))
    # 経理部長（ちょい役）：床で数えつづける
    KE.matrix_world = Matrix.Translation(V((0, 0, 0.015 * math.sin(t * 40)))) @ KE_M
    set_face(KE_FACE, A("face_keiri_%s.png" % ("counttalk" if int(t * 10) % 2 == 0 else "count")))
    plane_at(SOROBAN, KE_M @ V((0.0, 0.52, 0.86)), (KE_M.to_3x3() @ PY).normalized().lerp(V((0, 0, 1)), 0.5), 0.3, 0.11)
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 掲示カード：レイの胸の前に（かかげる）
    if rpose == "card":
        u = ramp(t, OKOTOBA + 0.4, 0.3)
        plane_at(CARD, rm @ V((0, 0.47, lerp(1.12, 1.3, u))), (rm.to_3x3() @ PY).normalized(), 0.3, 0.21); CARD.hide_render = False
    else: CARD.hide_render = True
    # 招待状：人事部長の手 → カウンター
    if HONSHA + 0.6 <= t:
        if t < HONSHA + 1.0: p = jm @ V((-0.12, 0.6, 1.06)); n = (jm.to_3x3() @ NY).normalized().lerp(V((0, 0, 1)), 0.5)
        else: p = ENV_P; n = V((0, -0.15, 1))
        plane_at(ENV, p, n, 0.2, 0.13); ENV.hide_render = False
    else: ENV.hide_render = True
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    BLOB_BU.location = (BU_IN.x, BU_IN.y, 0.0035)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    BLOB_KE.location = (KE_SIT.x, KE_SIT.y, 0.0045)
    jp = jm.to_translation(); BLOB_JJ.location = (jp.x, jp.y, 0.005); BLOB_JJ.hide_render = not jvis
    if STAGE == "light":
        eerie = t < SHIN1 or MITEIRU <= t < OKOTOBA + 0.2
        dim = 0.55 if eerie else 1.0
        for o in CEIL: o.data.energy = 70 * dim
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.75, 0.35, 1.0) if eerie else (0.7, 0.85, 1.0)
        RIM.data.energy = 280 if eerie else 110
    return shot

IMPS = [(SAIYO + 0.2, 0.4), (MITEIRU + 0.05, 0.9), (KINSHI + 0.6, 0.7), (HONSHA + 1.0, 0.3), (SHACHO, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(MITEIRU, OKOTOBA), (KINSHI + 0.5, SHIKATA)]
SPEED = []
def meta(t, shot):
    return {"t": t, "shot": shot, "imp": max([spike(t, a, g, 0.3) for a, g in IMPS] + [0.0]),
            "focus": any(a <= t < b for a, b in FOCUS), "speed": any(a <= t < b for a, b in SPEED)}

def skipped(t): return any(a <= t < b for a, b in SKIP)
frames = TEST if TEST else list(range(1, N + 1, 2))
for f in frames:
    t = (f - 1) / FPS
    path = os.path.join(OUT, "%04d.png" % f)
    if not TEST and os.path.exists(path):
        nx = os.path.join(OUT, "%04d.png" % (f + 1))
        if f + 1 <= N and not os.path.exists(nx):
            shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
        continue
    if not TEST and skipped(t) and f > 2 and os.path.exists(os.path.join(OUT, "%04d.png" % (f - 1))):
        for g in (f, f + 1):                                         # 組織図の下：直前のコマを複製
            if g > N: continue
            json.dump(meta((g - 1) / FPS, "org"), open(os.path.join(OUT, "%04d.json" % g), "w"))
            shutil.copy(os.path.join(OUT, "%04d.png" % (f - 1)), os.path.join(OUT, "%04d.png.cp" % g)); os.replace(os.path.join(OUT, "%04d.png.cp" % g), os.path.join(OUT, "%04d.png" % g))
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
