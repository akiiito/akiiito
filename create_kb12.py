"""
create_kb12.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第12話 来店編「四天王最強」（鬼）　※作り直し版
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb12.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  冒頭0秒：金棒の一撃でレジカウンターが真っ二つ（V字に沈む）。これまでの技が通じない鬼を、レイと新人の二人で倒す
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb12_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB12" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb12_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB12
    LINES = [list(l) for l in KB12]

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

# ---- レジカウンターを真ん中（BX）で二つに分ける：左右の半分は外側の下の角を軸に、内側へかたむく（V字）
BX = 1.9
CL, CR = bpy.data.objects.new("ctr_pivL", None), bpy.data.objects.new("ctr_pivR", None)
for o, p in ((CL, (0.2, 2.6, 0.0)), (CR, (3.6, 2.6, 0.0))): bpy.context.collection.objects.link(o); o.location = p
bpy.context.view_layer.update()
SPAN = {"counter": ((1.9, 2.6, 0.48), (3.4, 0.7, 0.96), 0.015), "ctrtop": ((1.9, 2.6, 0.985), (3.5, 0.8, 0.05), 0.012),
        "ctrstripe": ((1.9, 2.243, 0.78), (3.4, 0.02, 0.12), 0.0), "ctrstripe2": ((1.9, 2.243, 0.69), (3.4, 0.02, 0.03), 0.0)}
def parent_keep(o, p):
    mw = o.matrix_world.copy(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); o.matrix_world = mw
for o in list(bpy.data.objects):
    if o.type != "MESH" or o.parent is not None: continue
    base = o.name.split(".")[0]
    if base in SPAN and abs(o.location.x - 1.9) < 0.01:
        (c, sz, bev) = SPAN[base]; m = o.data.materials[0]
        x0, x1 = c[0] - sz[0] / 2, c[0] + sz[0] / 2
        for nm, a, b, piv in (("L", x0, BX - 0.01, CL), ("R", BX + 0.01, x1, CR)):
            h = ST.bx(base + "_" + nm, ((a + b) / 2, c[1], c[2]), (b - a, sz[1], sz[2]), m, bev) if bev else ST.bx(base + "_" + nm, ((a + b) / 2, c[1], c[2]), (b - a, sz[1], sz[2]), m)
            parent_keep(h, piv)
        bpy.data.objects.remove(o, do_unlink=True); continue
    p = o.matrix_world.translation
    if 0.1 < p.x < 3.7 and 2.15 < p.y < 3.05 and 0.9 < p.z < 1.7:          # カウンターの上のもの（レジ・スチーマー・肉まん）
        parent_keep(o, CL if p.x < BX else CR)
def counter_break(t):
    """V字のかたむき（度）"""
    a = 0.0
    if t >= SLAM: a = 8.0 * ramp(t, SLAM, 0.12) + 2.5 * math.exp(-6 * (t - SLAM)) * math.sin(30 * (t - SLAM))
    if t >= SMASH2: a += 5.0 * ramp(t, SMASH2, 0.1) + 1.5 * math.exp(-6 * (t - SMASH2)) * math.sin(30 * (t - SMASH2))
    return a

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
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m)
    if parent: o.parent = parent
    return o

GIRL_L = ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))
MASU_L = ((0.18, 0.16, 1.1), (0.06, 0.3, 1.12))
REI_POSES = {
    "idle": None,
    "stop": {"R": ((-0.2, 0.2, 1.22), (-0.14, 0.42, 1.36)), "L": GIRL_L},                         # 手のひらで「ストップ」
    "ask": {"R": ((-0.2, 0.24, 1.18), (-0.14, 0.46, 1.22)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "think": {"R": ((-0.18, 0.12, 1.3), (-0.12, 0.04, 1.58)), "L": ((0.18, 0.16, 1.08), (0.04, 0.2, 1.1))},   # 頭に手（ピンチ）
    "masu": {"R": ((-0.18, 0.16, 1.1), (-0.06, 0.3, 1.12)), "L": MASU_L},                         # 升を両手で
    "throw": {"R": ((-0.2, 0.28, 1.3), (-0.16, 0.52, 1.42)), "L": MASU_L},                       # 豆をまく
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "carry": {"R": ((-0.22, 0.2, 1.12), (-0.17, 0.4, 1.0)), "L": ((0.22, 0.2, 1.12), (0.17, 0.4, 1.0))},   # 段ボールをかかえる
              "throw": {"R": ((-0.22, 0.26, 1.4), (-0.18, 0.52, 1.52)), "L": ((0.22, 0.2, 1.12), (0.1, 0.34, 1.1))}}   # 豆をまく
SHIN = {}
for pn, arms in SHIN_POSES.items():
    arms = {k: v for k, v in (arms or {}).items() if v}
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms or None)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 鬼：赤い肌、黄色い瞳、二本のツノ・キバ、トラ柄のパンツ（2m60・がっしり）
ONI_S = 1.45
ONC = {"hair": (0.1, 0.08, 0.1), "skin": (0.9, 0.24, 0.18), "blazer": (0.9, 0.24, 0.18), "shirt": (0.9, 0.24, 0.18), "pants": (1.0, 0.76, 0.12), "shoe": (0.18, 0.12, 0.1)}
HAND_HOLD = V((-0.18, 0.42, 1.28))
ONI_POSES = {"hold": {"R": ((-0.22, 0.2, 1.2), tuple(HAND_HOLD + V((0, 0, 0.02))))},
             "flail": {"R": ((-0.22, 0.2, 1.2), tuple(HAND_HOLD + V((0, 0, 0.02)))), "L": ((0.3, 0.12, 1.42), (0.3, 0.3, 1.62))}}   # 片手で顔をかばう
HORN = ST.cmat("horn", (0.98, 0.94, 0.8), shade=(0.8, 0.72, 0.55), rim=0.3)
STRIPE = ST.cmat("tigerstripe", (0.08, 0.06, 0.06))
ONI = {}
for pn, arms in ONI_POSES.items():
    nm = "oni_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.12, 0.1, 0.12), face="oni", arms=arms); recolor(r_, ONC)
    for o in r_.children:
        if o.name.startswith(nm + "_legs"): o.scale = (1.25, 1.25, 1.0)
    for sx in (-1, 1):
        cone(nm + "_horn", (0.072 * sx, 0.0, 1.72), 0.03, 0.004, 0.14, (0, 0.3 * sx, 0), HORN, r_)
        cone(nm + "_tusk", (0.034 * sx, 0.12, 1.515), 0.011, 0.0, 0.035, (0, 0, 0), HORN, r_, 8)
        for z in (0.32, 0.5, 0.68):
            W.cyl(nm + "_stripe", (0.085 * sx, 0, z), 0.0865, 0.035, STRIPE).parent = r_
    ONI[pn] = r_
# ---- 金棒（つけ根＝にぎり：+Z に 1.2m）
IRON = ST.cmat("iron", (0.3, 0.3, 0.34), shade=(0.12, 0.12, 0.16), gloss=0.45, gpos=0.6, rim=0.3)
CLUB = empty("club_piv")
o = W.cyl("club_grip", (0, 0, 0.14), 0.034, 0.36, ST.cmat("clubgrip", (0.35, 0.18, 0.12))); o.parent = CLUB
cone("club_body", (0, 0, 0.72), 0.055, 0.095, 0.96, (0, 0, 0), IRON, CLUB, 20)
o = usph("club_cap", (0, 0, 1.2), 0.095, (1, 1, 0.5), IRON, 16); o.parent = CLUB
for k in range(24):
    z = 0.4 + (k // 6) * 0.2; a = (k % 6) * math.pi / 3 + (k // 6) * 0.5; r = 0.055 + 0.04 * (z - 0.24) / 0.96
    cone("club_stud", (r * math.cos(a), r * math.sin(a), z), 0.018, 0.0, 0.05, (0, math.pi / 2, a), IRON, CLUB, 8).rotation_euler = Euler((0, math.pi / 2, a), "ZYX")
# ---- 升・段ボール（在庫の福豆）・豆
WOOD = ST.cmat("masuwood", (0.92, 0.78, 0.55), shade=(0.72, 0.55, 0.36))
MASU = empty("masu_piv")
for nm, loc, size in (("masu_b", (0, 0, 0.0), (0.13, 0.13, 0.012)), ("masu_w", (0, 0.06, 0.04), (0.13, 0.012, 0.08)), ("masu_w", (0, -0.06, 0.04), (0.13, 0.012, 0.08)),
                      ("masu_w", (0.06, 0, 0.04), (0.012, 0.13, 0.08)), ("masu_w", (-0.06, 0, 0.04), (0.012, 0.13, 0.08))):
    ST.bx(nm, loc, size, WOOD).parent = MASU
BEANM = ST.cmat("beanm", (0.95, 0.8, 0.5), shade=(0.75, 0.55, 0.3), rim=0.3)
ST.bx("masu_beans", (0, 0, 0.06), (0.11, 0.11, 0.01), BEANM).parent = MASU
BOX = empty("box_piv")
CARD = ST.cmat("cardboard", (0.78, 0.6, 0.38), shade=(0.6, 0.44, 0.26))
ST.bx("box_body", (0, 0, 0.0), (0.46, 0.34, 0.3), CARD, 0.01).parent = BOX
ST.bx("box_tape", (0, 0, 0.151), (0.47, 0.06, 0.004), ST.cmat("boxtape", (0.9, 0.85, 0.7))).parent = BOX
PACK = ST.cmat("beanpack", (0.9, 0.2, 0.18), shade=(0.65, 0.1, 0.1))
for k in range(6): ST.bx("box_pack", (-0.14 + (k % 3) * 0.14, -0.06 + (k // 3) * 0.12, 0.19), (0.12, 0.1, 0.06), PACK, 0.01).parent = BOX
BEANS = [usph("bean", (0, 0, 0), 0.016, (1.0, 0.9, 0.85), BEANM, 8) for _ in range(90)]
AN.NO_LINE.add("bean")
SWEAT = usph("sweat", (0, 0, 0), 0.03, (0.7, 0.5, 1.2), ST.cmat("sweatm", (0.62, 0.86, 1.0), gloss=0.8, gpos=0.5, rim=0.4), 12)
AN.DYN_SCALE.add("sweat")

# 土ぼこり（カメラに向ける板）
PUFF_M, _ = T.decal_mat("puff_m", A("kb9_flake.png")); AN.set_spec(PUFF_M, base=(0.97, 0.95, 1.0), flat=True)
PUFFS = []
for k in range(28):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "puff"; o.data.materials.append(PUFF_M); o.visible_shadow = False; PUFFS.append(o)
AN.NO_LINE.add("puff"); AN.DYN_SCALE.add("puff")

# ================================================================ ライト
LIGHT_RIG, SHADE_RIG = [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        o = light("AREA", "ceil", (x, y, ST.ZC - 0.1), 70, (0.88, 0.95, 1.0), LIGHT_RIG, 2.2); o.data.use_shadow = False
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
BLOB_REI, BLOB_ONI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_oni", 0.75), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "oni_", "puff", "bean", "masu", "club", "box_", "sweat")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "puff", "bean", "blob", "hidden_", "club_stud", "sweat"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "masu", "box_")): return 0.0045
    if n.startswith(("oni_", "club")): return 0.006
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
ONI_FACE = {pn: bpy.data.materials["oni_%s_facemat" % pn] for pn in ONI}

# ================================================================ 位置
NY, PY, NX, PX = V((0, -1, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((1, 0, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
ONI0 = V((2.23, 1.5, 0))                                     # 金棒の手が、カウンターの真ん中（x=1.9）にくる
SHIN0 = V((0.6, 0.6, 0))                                     # 最初の場所
SHIN_HIDE = V((-1.55, -1.6, 0))                              # 在庫を取りに（たなのかげ）
SHIN2 = V((0.95, 1.85, 0))                                   # 段ボールを持って、カウンターの左はし
HIP = 0.85
def bow(p, d, ang): return Matrix.Translation(p) @ rot_to(d) @ Matrix.Translation(V((0, 0, HIP))) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(V((0, 0, -HIP)))
def SCM(k=1.0): return Matrix.Diagonal((ONI_S * 1.25 * k, ONI_S * 1.15 * k, ONI_S, 1))
D_ONI = flat(ONI0, REI0)

def rei_state(t):
    d = flat(REI0, ONI0).lerp(NY, 0.5).normalized()
    if GOENRYO <= t < KOWASU: pn = "stop"
    elif ATATAME <= t < NURUI + 0.3: pn = "ask"
    elif NURUI + 0.3 <= t < ONIWA1: pn = "think"
    elif ONIWA1 <= t < ZAIKO - 0.3 or FINISH <= t < KO + 0.4: pn = "throw"
    elif ZAIKO - 0.3 <= t < FINISH: pn = "masu"
    else: pn = "idle"
    p = REI0.copy(); tilt = 0.0
    for a, back, dur in ((SMASH2, 0.3, 1.1), (NURUI + 0.3, 0.22, 0.9)):     # 衝撃で、うしろへ
        if a <= t < a + dur:
            u = (t - a) / dur; k = math.sin(math.pi * min(1.0, u * 1.6)) if u < 0.6 else max(0.0, 1 - (u - 0.6) / 0.4) * math.sin(math.pi * 0.96)
            p = p + V((0, back * k, 0)); tilt = 0.25 * k
    if PINCH <= t < ONIWA1: tilt = 0.06 * math.sin(3 * t)
    if t >= ARIGATO + 0.5:
        u = t - ARIGATO - 0.5; a = math.radians(42) * (ramp(u, 0, 0.4) - ramp(u, 1.4, 0.4))
        return bow(REI0, NY, a), "idle", True
    return Matrix.Translation(p) @ rot_to(d) @ Matrix.Rotation(tilt, 4, "X"), pn, True

KNEEL = -0.5
def oni_state(t):
    """(行列, ポーズ, 見えるか)"""
    pn = "flail" if FINISH + 0.2 <= t < KO + 0.3 else "hold"
    if t < FINISH + 0.2:
        pump = 1.0 + (0.04 * max(0.0, math.sin(10 * (t - NURUI))) if NURUI <= t < NURUI + 0.8 else 0.0)
        jit = V((0.02 * math.sin(60 * t), 0, 0)) if ONIWA1 + 0.5 <= t < KIKANU else V((0, 0, 0))
        return Matrix.Translation(ONI0 + jit) @ rot_to(D_ONI) @ SCM(pump), pn, True
    if t < KO:                                                     # 豆の嵐：うしろへ、じりじり
        u = ramp(t, FINISH + 0.2, KO - FINISH - 0.2)
        p = ONI0 - D_ONI * 0.45 * u + V((0.03 * math.sin(55 * t), 0, 0.05 * abs(math.sin(18 * t))))
        return Matrix.Translation(p) @ rot_to(D_ONI) @ SCM(), pn, True
    pk = ONI0 - D_ONI * 0.45
    if t < SARU:                                                   # ひざをつく
        k = ramp(t, KO, 0.35)
        return Matrix.Translation(pk + V((0, 0, KNEEL * k))) @ rot_to(D_ONI) @ SCM(), pn, True
    # 立ちあがって、自動ドアから出ていく
    u = clamp((t - SARU) / (RENDER_END - SARU))
    up = ramp(t, SARU, 0.4)
    q = pk.lerp(V((1.5, -4.0, 0)), ease(min(1.0, u / 0.75))) if u < 0.75 else V((1.5, -4.0, 0)).lerp(V((1.5, -6.6, 0)), (u - 0.75) / 0.25)
    d = D_ONI.lerp(NY, ramp(t, SARU + 0.2, 0.5)).normalized()
    return Matrix.Translation(q + V((0, 0, KNEEL * (1 - up) + 0.03 * abs(math.sin(7 * t))))) @ rot_to(d) @ SCM(), "hold", True
def shin_state(t):
    if t < PINCH:
        pn = "flail" if (SHIN1 <= t < SHIN1 + 1.9 or SMASH2 <= t < SMASH2 + 1.0 or NURUI <= t < PINCH) else "idle"
        hop = 0.1 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
        return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, ONI0)), pn, True
    if t < ZAIKO - 1.0:                                            # 在庫を取りに走る
        u = ramp(t, PINCH, 0.9); p = SHIN0.lerp(SHIN_HIDE, u) + V((0, 0, 0.05 * abs(math.sin(12 * t))))
        return Matrix.Translation(p) @ rot_to(flat(SHIN0, SHIN_HIDE)), "idle", u < 0.98
    if t < FINISH:                                                 # 段ボールをかかえて、もどる
        u = ramp(t, ZAIKO - 1.0, 1.6); p = SHIN_HIDE.lerp(SHIN2, u) + V((0, 0, 0.05 * abs(math.sin(12 * t)) * (1 - u)))
        d = flat(SHIN_HIDE, SHIN2).lerp(flat(SHIN2, ONI0), ramp(t, ZAIKO + 0.4, 0.4)).normalized()
        return Matrix.Translation(p) @ rot_to(d), "carry", True
    if t < KO + 0.4: return Matrix.Translation(SHIN2) @ rot_to(flat(SHIN2, ONI0)), "throw", True
    look = ONI0 if t < SARU else REI0
    return Matrix.Translation(SHIN2) @ rot_to(flat(SHIN2, look)), "idle", True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def oni_head(t): return head(oni_state(twos(t))[0], False)

# ---- 金棒の角度（0°＝まっすぐ上、+で前へ）
TH_SLAM = 160.0
def club_theta(t):
    if t < SLAM: return lerp(20.0, TH_SLAM, (t / SLAM) ** 2)
    if t < ONI1 + 0.4: return TH_SLAM - 5 * math.exp(-8 * (t - SLAM)) * abs(math.sin(25 * (t - SLAM)))
    if t < KOWASU + 0.2: return lerp(TH_SLAM, -25.0, ramp(t, ONI1 + 0.4, 0.6))
    if t < SMASH2 - 0.12: return lerp(-25.0, -65.0, ramp(t, KOWASU + 0.2, 0.9))
    if t < SMASH2: return lerp(-65.0, TH_SLAM + 4, (t - SMASH2 + 0.12) / 0.12)
    if t < NURUI: return lerp(TH_SLAM + 4, -25.0, ramp(t, SMASH2 + 0.6, 0.6))
    if t < FINISH + 0.2: return -25.0 + (10 * math.sin(20 * t) if NURUI <= t < NURUI + 0.8 else 0.0)
    if t < KO: return lerp(-25.0, 40.0, ramp(t, FINISH + 0.2, 2.0))
    if t < SARU: return lerp(40.0, 150.0, ramp(t, KO, 0.35))         # ひざをついて、金棒を床に
    return lerp(150.0, -25.0, ramp(t, SARU, 0.5))
def club_matrix(t, om):
    hand = om @ HAND_HOLD
    d = V((om[0][1], om[1][1], 0)).normalized()
    return Matrix.Translation(hand) @ rot_to(d) @ Matrix.Rotation(math.radians(-club_theta(t)), 4, "X")

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
SIDE = (V((-0.4, 2.4, 1.45)), V((1.85, 2.35, 1.5)), 15)
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < REI1: return V((0.85, 4.0, 1.5)), V((2.05, 1.6, 1.7)), 24, "hook"              # レイの肩ごし：金棒がカウンターに
    if t < ORG1:
        c = CU(rei_head(t), flat(REI0, ONI0).lerp(NY, 0.5), 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "rei1"
    if t < ONI1:
        c = CU(shin_head(t), flat(SHIN0, ONI0), 0.9, 0.12, 0.0, 28); return c[0], c[1], c[2], "shin1"
    if t < VS:
        c = CU(oni_head(t), D_ONI, 1.5, -0.15, -0.55, 24); return c[0], c[1] + V((0, 0, -0.05)), c[2], "oni1"
    if t < GOENRYO: return SIDE[0], SIDE[1], SIDE[2], "vs"
    if t < GOENRYO + 1.3:
        c = CU(rei_head(t), flat(REI0, ONI0), 1.05, 0.12, 0.0, 28); return c[0], c[1], c[2], "goenryo"
    if t < KOWASU: return SIDE[0], SIDE[1], SIDE[2], "goenryo2"
    if t < SMASH2 + 1.0: return V((1.5, 3.0, 1.2)), V((2.05, 1.5, 2.0)), 18, "kowasu"  # 鬼を下から
    if t < ATATAME: return SIDE[0], SIDE[1], SIDE[2], "smash2"
    if t < NURUI:
        c = CU(rei_head(t), flat(REI0, ONI0), 1.0, 0.12, 0.0, 28); return c[0], c[1], c[2], "atatame"
    if t < PINCH:
        c = CU(oni_head(t), D_ONI, 1.45, 0.15, -0.6, 22); return c[0], c[1] + V((0, 0, -0.1)), c[2], "nurui"
    if t < ONIWA1:
        c = CU(rei_head(t), flat(REI0, ONI0), 0.9, 0.12, -0.02, 32); return c[0], c[1], c[2], "pinch"
    if t < KIKANU: return REI0 + V((-0.55, 0.75, 1.65)), ONI0 + V((0, 0, 1.6)), 20, "oniwa1"
    if t < ZAIKO:
        c = CU(oni_head(t), D_ONI, 1.5, -0.15, -0.55, 24); return c[0], c[1] + V((0, 0, -0.05)), c[2], "kikanu"
    if t < ISSHO: return V((2.3, -1.3, 1.6)), shin_head(t) + V((0, 0, -0.55)), 20, "zaiko"
    if t < FINISH:
        c = CU(rei_head(t), flat(REI0, ONI0), 1.0, 0.12, -0.05, 28); return c[0], c[1] + V((0, 0, -0.1)), c[2], "issho"
    if t < TSUYOI: return V((3.55, 1.35, 1.45)), V((1.2, 2.35, 1.45)), 15, "finish"
    if t < SARU:
        c = CU(oni_head(t), D_ONI, 1.4, 0.15, -0.25, 24); return c[0], c[1], c[2], "tsuyoi"
    if t < ARIGATO: return V((2.6, 2.0, 2.0)), V((1.5, -3.5, 1.2)), 18, "saru"
    if t < ARIGATO + 0.4: return V((2.6, 2.0, 2.0)), V((1.5, -3.5, 1.2)), 18, "saru"
    return REI0 + V((0.15, -1.6, 1.35)), REI0 + V((0, 0, 1.15)), 28, "arigato"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(SLAM, 0.12), (SMASH2, 0.12), (KO, 0.12)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((SLAM, 0.08, 0.7), (SMASH2, 0.07, 0.7), (NURUI, 0.03, 0.8), (FINISH + 0.2, 0.012, 2.6), (KO, 0.04, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    if SARU + 0.5 <= t: return ramp(t, SARU + 0.5, 0.3)
    return 0.0
def billboard(o, cp): o.rotation_euler = (cp - o.location).to_track_quat("Z", "Y").to_euler()
def place_puffs(t, cp):
    srcs = []
    brk = V((BX, 2.45, 0.95))
    if SLAM <= t < SLAM + 1.1: srcs.append((brk, SLAM, 14))
    if SMASH2 <= t < SMASH2 + 1.1: srcs.append((brk, SMASH2, 14))
    k = 0
    for p, t0, n in srcs:
        for j in range(n):
            if k >= len(PUFFS): break
            o = PUFFS[k]; k += 1; ph = j * 2.399; u = clamp((t - t0) / 1.0)
            o.location = p + V((math.cos(ph) * 0.7 * (0.3 + u), math.sin(ph) * 0.3 * (0.3 + u) - 0.2, 0.25 * u * (1 + (j % 3))))
            s_ = (0.24 + 0.24 * u) * (1 - u ** 2)
            o.scale = (max(0.001, s_), max(0.001, s_), 1); o.hide_render = s_ < 0.01; billboard(o, cp)
    for o in PUFFS[k:]: o.hide_render = True
def place_beans(t, rm, om, sm):
    k = 0
    def put(p):
        nonlocal k
        if k < len(BEANS): BEANS[k].location = p; BEANS[k].hide_render = False; k += 1
    rh = rm @ V((-0.16, 0.56, 1.42)); tgt = om.to_translation() + V((0, 0, 1.75))
    if ONIWA1 + 0.25 <= t < KIKANU + 0.4:                        # ふつうの豆：当たって、はね返る
        for j in range(14):
            t0 = ONIWA1 + 0.25 + 0.05 * j; u = (t - t0) / 0.35
            if u < 0: continue
            rr = random.Random(j); off = V((rr.uniform(-0.3, 0.3), 0, rr.uniform(-0.4, 0.3))); hit = tgt + off
            if u < 1: put(rh.lerp(hit, u) + V((0, 0, 0.25 * math.sin(math.pi * u))))
            else:
                v = (t - t0 - 0.35); back = -D_ONI * (0.0) + D_ONI * 0.0
                p = hit + (rh - hit).normalized() * 0.9 * v + V((rr.uniform(-0.4, 0.4) * v, 0, 1.2 * v - 4.9 * v * v))
                if p.z > 0.02: put(p)
    if FINISH + 0.15 <= t < KO + 0.1:                            # 豆の嵐（二人で）
        sh = sm @ V((-0.18, 0.56, 1.52))
        for src, n, ph in ((rh, 40, 0.0), (sh, 40, 0.5)):
            for j in range(n):
                u = ((t - FINISH) * 2.6 + j / n + ph) % 1.0
                if t - FINISH - 0.15 < u / 2.6: continue
                rr = random.Random(j * 7 + int(ph * 10)); off = V((rr.uniform(-0.45, 0.45), rr.uniform(-0.1, 0.1), rr.uniform(-0.7, 0.4)))
                put(src.lerp(tgt + off, u) + V((0, 0, 0.3 * math.sin(math.pi * u))))
    for b in BEANS[k:]: b.hide_render = True

def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    a = math.radians(counter_break(t)); CL.rotation_euler = (0, a, 0); CR.rotation_euler = (0, -a, 0)
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if SMASH2 <= t < SMASH2 + 0.6 or NURUI + 0.3 <= t < NURUI + 0.9: e = "shockc"
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    masu_on = rpose in ("masu", "throw")
    for o in objs(MASU):
        if o.type == "MESH": o.hide_render = not masu_on
    if masu_on: MASU.matrix_world = rm @ Matrix.Translation(V((0.03 if rpose == "throw" else 0.0, 0.32, 1.1)))
    # 汗（はじめは一滴、ピンチで大きく）
    sw_on = REI1 + 0.4 <= t < KO + 1.0
    SWEAT.hide_render = not sw_on
    if sw_on:
        big = 1.6 if PINCH <= t < FINISH else 1.0; drip = 0.04 * ((t * 0.7) % 1.0)
        SWEAT.matrix_world = rm @ Matrix.Translation(V((-0.13, 0.05, 1.58 - drip))) @ Matrix.Diagonal((big, big, big, 1))
    # 鬼
    om, opose, ovis = oni_state(tc)
    for pn, r_ in ONI.items():
        on = pn == opose and ovis; show(r_, on)
        if on: r_.matrix_world = om
    if NURUI <= t < PINCH: oe = "shock"                              # 咆哮
    elif FINISH + 0.2 <= t < KO + 0.4: oe = "shockc"
    elif TSUYOI - 0.3 <= t < DAGA: oe = "smiletalk" if mouth("oni", t) else "smile"
    elif talking("oni", t): oe = "coldtalk" if mouth("oni", t) else "cold"
    elif blink(t, 5): oe = "blink"
    else: oe = "cold"
    set_face(ONI_FACE[opose], A("face_oni_%s.png" % oe))
    CLUB.matrix_world = club_matrix(t, om)
    for o in objs(CLUB):
        if o.type == "MESH": o.hide_render = not ovis
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if SHIN1 <= t < SHIN1 + 2.0 or SMASH2 <= t < SMASH2 + 1.0 or NURUI <= t < PINCH or ZAIKO <= t < ZAIKO + 1.6 or FINISH <= t < KO:
        se = "shock" if mouth("shin", t) or FINISH <= t < KO else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 段ボール
    box_on = spose == "carry" or (FINISH <= t)
    for o in objs(BOX):
        if o.type == "MESH": o.hide_render = not box_on
    if spose == "carry": BOX.matrix_world = sm @ Matrix.Translation(V((0, 0.42, 1.08)))
    elif box_on: BOX.matrix_world = Matrix.Translation(SHIN2 + V((-0.42, 0.1, 0.15)))
    place_beans(t, rm, om, sm)
    place_puffs(t, cp)
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    op = om.to_translation(); BLOB_ONI.location = (op.x, op.y, 0.0035); BLOB_ONI.hide_render = op.y < -5.0
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = t < KO + 0.5
        pinch = PINCH <= t < ONIWA1
        RIM.data.color = (1.0, 0.2, 0.15) if pinch else ((1.0, 0.3, 0.2) if fight else (0.7, 0.85, 1.0))
        RIM.data.energy = 280 if pinch else (240 if fight else 120)
    return shot

IMPS = [(SLAM, 1.0), (VS, 0.6), (SMASH2, 1.0), (NURUI, 0.7), (FINISH, 0.8), (KO, 1.0)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(SLAM, REI1), (SMASH2, SMASH2 + 0.8), (NURUI, ONIWA1), (FINISH, KO), (KO, KO + 0.7)]
SPEED = [(SMASH2 - 0.2, SMASH2 + 0.2), (FINISH, KO)]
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
