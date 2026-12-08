"""
create_kb16.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第16話「1円、合いません」（株式会社丑三ツ 経理部長・鬼頭）
  python create_kb16.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型C 接客一本。元部下の宵闇（いまは深夜バイト）を連れもどしに来た経理部長（赤鬼・そろばん）。「1円、合いません」。
  レイは1円を立て替え、領収書は「上様」。最後はマニュアル其の六「数える客には、数えさせる」→ 1円玉の棒金を割る →
  鬼は床の1円玉を数えつづける（この店は3時にならない）。組織図の間は描かずに直前のコマを複製。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb16_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB16" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb16_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB16
    LINES = [list(l) for l in KB16]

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
    "offer": {"R": ((-0.18, 0.24, 1.12), (-0.07, 0.46, 1.08)), "L": ((0.18, 0.24, 1.12), (0.07, 0.46, 1.08))},   # 領収書をさしだす
    "coin": {"R": ((-0.18, 0.26, 1.12), (-0.1, 0.5, 1.06)), "L": GIRL_L},                                      # 1円玉をカウンターに置く
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "bokin": {"R": ((-0.2, 0.22, 1.2), (-0.06, 0.42, 1.22)), "L": ((0.2, 0.22, 1.2), (0.06, 0.42, 1.22))},      # 棒金を両手で割る
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 元 営業部長・宵闇（いまは深夜バイト）：制服の上からシルクハット。顔は影で、青い目
BCU = {"hair": (0.04, 0.04, 0.05), "skin": (0.13, 0.13, 0.18), "blazer": UNI["blazer"], "shirt": (0.97, 0.97, 0.98), "pants": (0.06, 0.06, 0.08), "shoe": (0.03, 0.03, 0.04)}
BU_POSES = {"idle": None,
            "hide": {"R": ((-0.2, 0.12, 1.4), (-0.12, 0.26, 1.58)), "L": ((0.2, 0.12, 1.4), (0.12, 0.26, 1.58))}}     # 頭をかかえて、かくれる
HAT = ST.cmat("silkhat", (0.04, 0.04, 0.05), shade=(0.02, 0.02, 0.03), gloss=0.5, gpos=0.6, rim=0.3)
BAND = ST.cmat("hatband", (0.6, 0.08, 0.1))
BOW = ST.cmat("bowtie", (0.65, 0.08, 0.1), shade=(0.4, 0.04, 0.06))
BU = {}
for pn, arms in BU_POSES.items():
    nm = "bucho_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.04, 0.04, 0.05), face="bucho", expr="grin", arms=arms); recolor(r_, BCU)
    for o in list(r_.children):
        if o.name.startswith((nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
    W.cyl(nm + "_brim", (0, -0.01, 1.685), 0.2, 0.014, HAT).parent = r_
    W.cyl(nm + "_crown", (0, -0.01, 1.81), 0.122, 0.24, HAT).parent = r_
    W.cyl(nm + "_band", (0, -0.01, 1.715), 0.124, 0.04, BAND).parent = r_
    for s_ in (-1, 1): cone(nm + "_bow", (0.03 * s_, 0.13, 1.37), 0.03, 0.004, 0.06, (0, math.radians(90 * s_), 0), BOW, r_, 8)
    BU[pn] = r_
# ---- 丑三ツ 経理部長・鬼頭（新キャラ）：赤鬼。丸めがね・灰色のスーツ・2本の角・そろばん
KC = {"hair": (0.05, 0.04, 0.04), "skin": (0.78, 0.2, 0.15), "blazer": (0.36, 0.37, 0.4), "shirt": (0.95, 0.95, 0.92), "pants": (0.3, 0.31, 0.34), "shoe": (0.05, 0.04, 0.04)}
KE_POSES = {"idle": None,
            "abacus": {"R": ((-0.2, 0.2, 1.1), (-0.12, 0.4, 1.02)), "L": ((0.2, 0.2, 1.1), (0.14, 0.4, 1.02))},         # そろばんを胸の前で
            "grab": {"R": ((-0.2, 0.3, 1.32), (-0.16, 0.62, 1.32)), "L": ((0.2, 0.1, 1.1), (0.2, 0.16, 0.92))},       # 宵闇へ手をのばす
            "point": {"R": ((-0.2, 0.3, 1.3), (-0.14, 0.62, 1.38)), "L": ((0.2, 0.1, 1.1), (0.2, 0.16, 0.92))},      # レジを指さす
            "crouch": {"R": ((-0.2, 0.25, 1.0), (-0.14, 0.48, 0.86)), "L": ((0.2, 0.25, 1.0), (0.14, 0.48, 0.86))}}   # 床の1円玉を数える
HORN = ST.cmat("horn", (0.95, 0.9, 0.72), shade=(0.7, 0.6, 0.45), gloss=0.3)
KE = {}
for pn, arms in KE_POSES.items():
    nm = "keiri_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.05, 0.04, 0.04), face="keiri", expr="base", arms=arms); recolor(r_, KC)
    for o in list(r_.children):
        if o.name.startswith((nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
    for s_ in (-1, 1): cone(nm + "_horn", (0.07 * s_, -0.01, 1.76), 0.024, 0.003, 0.1, (0, math.radians(16 * s_), 0), HORN, r_, 12)
    KE[pn] = r_
# ---- 小道具：そろばん・1円玉・領収書・棒金・床にちらばる1円玉
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
SOROBAN, _ = decal_plane("soroban", A("kb16_soroban.png"))
RECEIPT, _ = decal_plane("ryoshu", A("kb16_ryoshu.png"))
COIN_M = ST.cmat("coin1", (0.82, 0.83, 0.86), shade=(0.55, 0.56, 0.6), gloss=0.7, gpos=0.5)
bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.018, depth=0.0025); ONE = bpy.context.object; ONE.name = "coin_one"; ONE.data.materials.append(COIN_M)
BOKIN_M = ST.cmat("bokin", (0.92, 0.88, 0.76))
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.013, depth=0.1, rotation=(0, math.radians(90), 0)); BOKIN = bpy.context.object; BOKIN.name = "bokin"; BOKIN.data.materials.append(BOKIN_M)
import random
rng = random.Random(16)
NCOIN = 240
COINS = []
for i in range(NCOIN):
    o = bpy.data.objects.new("coin_%03d" % i, ONE.data); bpy.context.collection.objects.link(o)
    r = 0.55 * math.sqrt(rng.random()); a = rng.random() * 2 * math.pi
    land = V((2.15 + r * math.cos(a), 1.55 + 0.7 * r * math.sin(a), 0.002 + 0.0016 * rng.randint(0, 2)))
    COINS.append((o, COIN + 0.15 + 0.75 * i / NCOIN, land, (rng.random() * 0.4, rng.random() * 0.4, rng.random() * 6.3)))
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
BLOB_REI, BLOB_BU, BLOB_SHIN, BLOB_KE = blob("blob_rei", 0.5), blob("blob_bu", 0.55), blob("blob_shin", 0.5), blob("blob_ke", 0.6)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "bucho_", "keiri_", "soroban", "ryoshu", "coin", "bokin", "clockface")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.NO_LINE.update({"soroban", "ryoshu", "clockface", "coin_one"} | {"coin_%03d" % i for i in range(NCOIN)}); AN.DYN_SCALE.update({"soroban", "ryoshu", "coin_one", "bokin"} | {"coin_%03d" % i for i in range(NCOIN)})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "soroban", "ryoshu", "clockface", "coin"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "bucho_", "keiri_")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def set_img(o, img): face_node(o.data.materials[0]).image = img
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
BU_FACE = {pn: bpy.data.materials["bucho_%s_facemat" % pn] for pn in BU}
KE_FACE = {pn: bpy.data.materials["keiri_%s_facemat" % pn] for pn in KE}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
BU_IN = V((2.11, 3.45, 0))                                   # 宵闇：レイと新人のあいだ（カウンターの中）
BU_HIDE = V((2.98, 3.62, 0))                                 # 新人のうしろにかくれる
KE0 = V((1.85, 2.0, 0))                                      # 経理部長：レイの前（カウンターの外）
KE_GRAB = V((2.3, 2.02, 0))                                  # 宵闇へ手をのばす
KE_SIT = V((2.15, 2.0, 0))                                   # カウンターを背に、床の1円玉の前にしゃがむ
CTR_K = V((1.85, 2.55, 1.022))                               # カウンターの上：1円玉
RCPT = V((1.42, 2.55, 1.024))                                # カウンターの上：領収書（鬼の手にかからない所）
BSC = Matrix.Diagonal((1.08, 1.08, 1.12, 1))                 # 宵闇は背が高い
KSC = Matrix.Diagonal((1.16, 1.12, 1.06, 1))                 # 経理部長はがっしり
def ke_state(t):
    if t >= ORG + 0.3 and t < TAG - 0.3: return Matrix.Identity(4), "idle", False
    if t >= COIN + 0.5:                                                                          # しゃがんで数える
        bob = 0.015 * math.sin(t * 40) if t >= COUNT else 0.0
        m = Matrix.Translation(KE_SIT + V((0, 0, -0.5 + bob))) @ rot_to(NY) @ Matrix.Rotation(-0.2, 4, "X")
        return m @ KSC, "crouch", t < TAG - 0.3 or t >= TAG - 0.3
    p = KE0.copy(); look = REI0; pn = "abacus"; lean = 0.0
    if t < BUCHO1: look = REI0.lerp(BU_IN, 0.6)
    if TSURETE - 0.2 <= t < SHIN1 + 0.8:
        u = ramp(t, TSURETE - 0.2, 0.4); p = KE0.lerp(KE_GRAB, u); look = BU_HIDE; pn = "grab"; lean = 0.12 * u
    if UESAMA2 - 0.1 <= t < REJI - 0.2: lean = -0.08                                            # 上様：胸をはる
    if REJI - 0.2 <= t < SONOROKU + 0.6: pn = "point"; look = REI0; lean = 0.1
    if COIN - 0.2 <= t < COIN + 0.5: look = SHIN0
    m = Matrix.Translation(p) @ rot_to(flat(p, look)) @ Matrix.Rotation(-lean, 4, "X")
    return m @ KSC, pn, True
def bu_state(t):
    if BUCHO1 - 0.2 <= t < TATEKAE:                                                             # 新人のうしろにかくれる
        u = ramp(t, BUCHO1 - 0.2, 0.3)
        m = Matrix.Translation(BU_IN.lerp(BU_HIDE, u) + V((0, 0, -0.22 * u))) @ rot_to(flat(BU_HIDE, KE0))
        return m @ BSC, "hide", True
    p = BU_IN; look = KE0 if t < COIN else KE_SIT
    if t < BUCHO1 - 0.2: look = KE0
    return Matrix.Translation(p) @ rot_to(flat(p, look)) @ BSC, "idle", not (ORG + 0.3 <= t < TAG - 0.3)
def rei_state(t):
    if TATEKAE + 0.3 <= t < RYOSHU: pn = "coin"
    elif UESAMA - 0.2 <= t < UESAMA2 + 0.4: pn = "offer"
    else: pn = "idle"
    look = NY
    if SONOROKU <= t < COIN: look = flat(REI0, SHIN0).lerp(NY, 0.5).normalized()
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    if KAZOERU + 0.6 <= t < COIN + 0.5: pn = "bokin"
    elif SHIN1 <= t < SHIN1 + 1.4: pn = "flail"
    else: pn = "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    look = KE0 if t < COIN + 0.5 else KE_SIT
    if KAZOERU + 0.6 <= t < COIN + 0.5: look = V((2.4, 2.0, 0))
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, look)), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def bu_head(t): return head(bu_state(twos(t))[0], False)
def ke_head(t): return head(ke_state(twos(t))[0], False)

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
SKIP = [(ORG + 0.3, TAG - 0.3)]                                       # 組織図が全面をおおう間は描かない
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < BUCHO1: return V((1.4, 2.95, 1.22)), ke_head(t) + V((0, 0, 0.02)), 22, "hook"                     # レイの肩の横から見あげる：赤鬼とそろばん
    if t < KEIHI: return V((1.9, 2.2, 1.5)), V((2.8, 3.45, 1.35)), 24, "bucho1"                              # 客の側から：新人のうしろにかくれる宵闇
    if t < TSURETE:
        c = CU(ke_head(t), flat(KE0, REI0), 0.95, -0.12, -0.08, 26); return c[0], c[1] + V((0, 0, -0.1)), c[2], "keihi"
    if t < SHIN1: return V((1.45, 1.4, 1.72)), V((2.7, 3.35, 1.32)), 22, "tsurete"                              # 鬼の肩ごし：新人のうしろの宵闇へ手をのばす
    if t < TATEKAE:
        c = CU(shin_head(t), flat(SHIN0, KE_GRAB), 0.9, -0.12, -0.03, 28); return c[0], c[1], c[2], "shin1"
    if t < RYOSHU:
        c = CU(rei_head(t), NY, 1.05, 0.1, -0.06, 27); return c[0], c[1] + V((0, 0, -0.08)), c[2], "tatekae"
    if t < UESAMA:
        c = CU(ke_head(t), flat(KE0, REI0), 0.85, 0.1, -0.1, 26); return c[0], c[1], c[2], "ryoshu"
    if t < UESAMA2: return V((1.42, 2.22, 1.42)), RCPT + V((0, 0.02, 0)), 30, "uesama"                      # 領収書のアップ（鬼の左から）
    if t < REJI:
        c = CU(ke_head(t), flat(KE0, REI0), 0.85, -0.1, -0.05, 26); return c[0], c[1], c[2], "uesama2"
    if t < SONOROKU: return V((1.72, 2.75, 1.05)), ke_head(t) + V((0, 0, 0.05)), 20, "reji"               # 下からあおる：角と光る目
    if t < COIN:
        c = CU(rei_head(t), NY.lerp(flat(REI0, SHIN0), 0.3).normalized(), 1.0, 0.0, -0.02, 28); return c[0], c[1], c[2], "manual"
    if t < KAZOENE: return V((3.5, 1.3, 1.35)), V((2.35, 2.3, 0.85)), 22, "coin"                              # ななめ前から：棒金を割る → ジャラララ
    if t < COUNT: return V((2.2, 1.15, 0.85)), ke_head(t) + V((0, 0, -0.08)), 30, "kazoene"                   # 床から：しゃがんだ鬼
    if t < GOYUKKURI: return V((2.3, 1.25, 1.85)), V((2.15, 1.75, 0.35)), 26, "count"                          # 上から：数える
    if t < ISSHO:
        c = CU(rei_head(t), NY, 1.0, 0.1, -0.02, 28); return c[0], c[1], c[2], "goyukkuri"
    if t < ORG + 0.3: return V((2.1, 0.45, 1.3)), V((2.1, 3.2, 1.05)), 20, "issho"                            # 客の側から：数える鬼と店員3人
    u = ramp(t, TAG, END - TAG)
    return V((1.5, 1.95, 1.3)).lerp(V((1.52, 2.15, 1.32)), u), V((1.48, 4.3, 1.92)), 24, "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(REJI + 0.1, 0.1), (COIN, 0.1)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((REJI + 0.1, 0.035, 0.5), (COIN, 0.04, 0.6)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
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
    # 経理部長
    km, kpose, kvis = ke_state(tc)
    for pn, r_ in KE.items():
        on = pn == kpose and kvis; show(r_, on)
        if on: r_.matrix_world = km
    tk = mouth("keiri", t)
    if REJI - 0.2 <= t < SONOROKU + 0.6: ke = "glaretalk" if tk else "glare"
    elif UESAMA2 - 0.1 <= t < REJI - 0.2: ke = "smugtalk" if tk else "smug"
    elif COIN <= t < KAZOENE: ke = "shock"
    elif t >= KAZOENE: ke = "counttalk" if (tk or (t >= COUNT and int(t * 10) % 2 == 0)) else "count"
    elif talking("keiri", t): ke = "talk" if tk else "base"
    elif blink(t, 5): ke = "blink"
    else: ke = "base"
    set_face(KE_FACE[kpose], A("face_keiri_%s.png" % ke))
    # 宵闇
    bm, bpose, bvis = bu_state(tc)
    for pn, r_ in BU.items():
        on = pn == bpose and bvis; show(r_, on)
        if on: r_.matrix_world = bm
    btk = mouth("bucho", t)
    if BUCHO1 - 0.2 <= t < TATEKAE: be = ("crytalk" if btk else "shock") if talking("bucho", t) else "shock"
    elif t >= ISSHO - 0.2: be = "tiredtalk" if btk else "tired"
    elif t >= COIN + 0.5: be = "smile"
    elif blink(t, 5): be = "blink"
    else: be = "grin"
    set_face(BU_FACE[bpose], A("face_bucho_%s.png" % be))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if SHIN1 <= t < SHIN1 + 1.4 or COIN <= t < COIN + 0.6: se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # そろばん：鬼の胸の前（しゃがんだら床で）
    if kvis and kpose == "abacus":
        plane_at(SOROBAN, km @ V((0.0, 0.42, 1.02)), (km.to_3x3() @ PY).normalized(), 0.3, 0.11); SOROBAN.hide_render = False
    elif kvis and kpose in ("grab", "point"):                                            # 左手にさげる
        plane_at(SOROBAN, km @ V((0.2, 0.2, 0.95)), (km.to_3x3() @ PY).normalized(), 0.3, 0.11); SOROBAN.hide_render = False
    elif kvis and kpose == "crouch":
        plane_at(SOROBAN, km @ V((0.0, 0.52, 0.86)), (km.to_3x3() @ PY).normalized().lerp(V((0, 0, 1)), 0.5), 0.3, 0.11); SOROBAN.hide_render = False
    else: SOROBAN.hide_render = True
    # 1円玉（立て替え）と領収書
    ONE.hide_render = not (TATEKAE + 0.6 <= t < REJI)
    if not ONE.hide_render: ONE.location = CTR_K + V((-0.06, 0.0, 0.001)); ONE.rotation_euler = (0, 0, 0)
    if UESAMA - 0.2 <= t < REJI:
        p = rm @ V((0.0, 0.5, 1.12)) if t < UESAMA + 0.15 else RCPT
        n = NY.lerp(V((0, 0, 1)), 0.3) if t < UESAMA + 0.15 else V((0, -0.2, 1))
        plane_at(RECEIPT, p, n, 0.14, 0.2); RECEIPT.hide_render = False
    else: RECEIPT.hide_render = True
    # 棒金：新人の両手 → 割れる
    if KAZOERU + 0.6 <= t < COIN + 0.15:
        BOKIN.location = sm @ V((0.0, 0.44, 1.22)); BOKIN.rotation_euler = (0, math.radians(90), math.atan2(-(sm.to_3x3() @ PY).x, (sm.to_3x3() @ PY).y)); BOKIN.hide_render = False
    else: BOKIN.hide_render = True
    # 床にちらばる1円玉
    src = SHIN0 + V((-0.2, -0.75, 1.22))
    for o, ts, land, rot in COINS:
        if t < ts or ORG + 0.3 <= t < TAG - 0.3 or t >= TAG - 0.3: o.hide_render = True; continue
        o.hide_render = False
        u = clamp((t - ts) / 0.4)
        p = src.lerp(land, u); p.z = lerp(src.z, land.z, u * u) + 0.35 * math.sin(math.pi * u) * (1 - u)
        if u >= 1.0 and t >= COUNT:                                          # 数えた1円玉は、鬼の足もとの山へ
            k = COINS.index((o, ts, land, rot))
            if k < NCOIN * clamp((t - COUNT) / (ORG - COUNT)):
                p = KE_SIT + V((0.22 + 0.04 * (k % 5), -0.2, 0.0025 * (k // 5) % 0.3))
        o.location = p; o.rotation_euler = rot if u >= 1.0 else (t * 20 + rot[2], t * 13, 0)
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    bp = bm.to_translation(); BLOB_BU.location = (bp.x, bp.y, 0.0035); BLOB_BU.hide_render = not bvis
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    kp = km.to_translation(); BLOB_KE.location = (kp.x, kp.y, 0.0045); BLOB_KE.hide_render = not kvis
    if STAGE == "light":
        eerie = t < BUCHO1 or REJI <= t < SONOROKU + 0.4
        dim = 0.6 if eerie else 1.0
        for o in CEIL: o.data.energy = 70 * dim
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.35, 0.25) if eerie else (0.7, 0.85, 1.0)
        RIM.data.energy = 260 if eerie else 110
    return shot

IMPS = [(TATEKAE + 0.5, 0.4), (UESAMA + 0.4, 0.4), (REJI + 0.1, 0.8), (KAZOERU + 0.5, 0.5), (COIN, 1.0)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(REJI, SONOROKU), (COIN, KAZOENE)]
SPEED = [(COUNT, GOYUKKURI)]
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
