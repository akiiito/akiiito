"""
create_kb51.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第51話「駐輪場は、あちらです」（輪入道）
  python create_kb51.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens] [--redo a-b]
  型E 禁止事項（店内への乗り入れは、ご遠慮ください）・L0。第50話の予告＝輪入道（火のついた、車輪の客／顔が、まん中にある／ころがって、やってくる）
  0.25秒：火のついた車輪が自動ドアから入り、店の中を走りまわる（床にこげあと）→「わっ、燃えてる！」→ 1.6秒「店の中を、車輪が／走りまわってる!?」
  → レイ「…お客様、店内への乗り入れは」→ レジの前で止まる：まん中に顔「…わしの顔を、見たな」→ 技：火の輪・たましい、いただき（シンのたましいが、ふわっ）→ PINCH
  → レイ（目をとじて）「…駐輪場は、あちらです」（接客技㉟）→ ぺたっ（駐輪シール）・かちゃ（ロック）・ちゃりん（100円）→ K.O.（外の駐輪場へ）
  → 「…ひと晩、100円か。安いのう」→ レシート → 外の駐輪場：自転車の車輪が、みんな目をひらく →「…駐輪場、満車です」→ 答えのカード → 決め台詞
  → §19 F1：ドアの外に、毛だらけのまるい影＝毛羽毛現。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb51_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB51v3" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb51_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB51
    LINES = [list(l) for l in KB51]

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

REI_POSES = {
    "idle": None,
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},
    "sweep": {"R": ((-0.12, 0.28, 1.12), (-0.03, 0.46, 1.0)), "L": ((0.12, 0.26, 1.2), (0.03, 0.44, 1.12))},      # ほうき・ちりとり・袋
    "hand": {"R": ((-0.16, 0.3, 1.22), (-0.06, 0.55, 1.18)), "L": ((0.16, 0.3, 1.22), (0.06, 0.55, 1.18))},       # 袋をさし出す
    "bow": {"R": ((-0.16, 0.12, 1.1), (-0.04, 0.22, 0.95)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},         # 手を前で重ねる
    "point": {"R": ((-0.3, 0.2, 1.38), (-0.5, 0.45, 1.4))},                                             # あちらです（右手で指す）
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))},
              "carry": {"R": ((-0.18, 0.28, 1.15), (-0.12, 0.5, 1.05)), "L": ((0.18, 0.28, 1.15), (0.12, 0.5, 1.05))}}   # 看板をかかえる     # 口に手（あくび・小声）
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]

def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
def emit_mat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (*col, 1); e_.inputs["Strength"].default_value = s
    nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); return m

def strip(nm, mat):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = nm; o.data.materials.append(mat); return o
def stretch(o, a, b, w=0.06, th=0.006):
    d = b - a; L = max(d.length, 1e-4)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((w, L, th, 1))


# ---- 輪入道：火のついた木の車輪＋まん中の顔（両面）。店の中では半径0.6
WOODM = ST.cmat("woodw", (0.3, 0.18, 0.09), shade=(0.15, 0.08, 0.04))
FLM = emit_mat("flame", (1.0, 0.38, 0.05), 2.2)
def wheel(nm, r, flames=True, face=True):
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.object; root.name = nm
    bpy.ops.object.empty_add(location=(0, 0, 0)); spin = bpy.context.object; spin.name = nm + "_spin"; spin.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.1, location=(0, 0, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.name = nm + "_rim"; o.data.materials.append(WOODM); o.parent = spin
    for k in range(8):
        o = ST.bx(nm + "_spoke%d" % k, (0, 0, 0), (r * 0.06, r * 0.05, r * 1.9), WOODM, 0.0); o.parent = spin; o.rotation_euler = (0, math.radians(22.5 * k), 0)
    fl = []
    if flames:
        for k in range(14):
            a_ = 2 * math.pi * k / 14
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r * 0.16, depth=r * 0.5, location=(r * 1.1 * math.cos(a_), 0, r * 1.1 * math.sin(a_))); o = bpy.context.object
            o.name = nm + "_fl%d" % k; o.data.materials.append(FLM); o.parent = spin; o.rotation_euler = (0, math.pi / 2 - a_, 0); fl.append(o)
    fm = []
    if face:   # 顔は回さない（root の子）：表と裏
        for sgn in (1, -1):
            bpy.ops.mesh.primitive_plane_add(size=r * 1.15, location=(0, sgn * r * 0.06, 0), rotation=(math.radians(90), 0, math.radians(0 if sgn > 0 else 180))); o = bpy.context.object
            o.name = nm + "_face%d" % (sgn + 1); m = ST.tmat(nm + "_facemat%d" % (sgn + 1), A("face_wan_base.png"), base=(0.85, 0.62, 0.47), shade=(0.7, 0.5, 0.38)); o.data.materials.append(m); o.parent = root; fm.append(m)
    return root, spin, fl, fm
WAN, WAN_SPIN, WAN_FL, WAN_FM = wheel("wh_wan", 0.6)
# ---- 外の駐輪場：ラック＋自転車3台（店と平行にとめる＝車輪の面が店を向く）。オチで車輪の顔が目をひらく
METM = ST.cmat("metm", (0.6, 0.62, 0.66), shade=(0.35, 0.37, 0.42))
RACK_Y = -7.3
o = ST.bx("bk_rack", (3.2, RACK_Y - 0.25, 0.3), (3.6, 0.05, 0.05), METM, 0.0)
BIKES = []
for i, x in enumerate((1.8, 3.3, 4.8)):
    cols = [(0.8, 0.2, 0.2), (0.2, 0.4, 0.8), (0.25, 0.6, 0.3)][i]
    fr = ST.cmat("bkfr%d" % i, cols, shade=tuple(c * 0.6 for c in cols))
    ws = []
    for dx in (-0.38, 0.38):
        r_, sp_, fl_, fm_ = wheel("bk_w%d%d" % (i, int(dx > 0)), 0.32, flames=False)
        r_.location = (x + dx, RACK_Y, 0.34); ws.append((r_, fm_))
    ST.bx("bk_frame%d" % i, (x, RACK_Y, 0.55), (0.76, 0.04, 0.05), fr, 0.0)
    o = ST.bx("bk_seat%d" % i, (x - 0.2, RACK_Y, 0.82), (0.18, 0.07, 0.05), ST.cmat("seat", (0.1, 0.1, 0.1)), 0.02)
    o = ST.bx("bk_bar%d" % i, (x + 0.36, RACK_Y, 0.88), (0.05, 0.4, 0.04), fr, 0.0)
    BIKES.append(ws)
# ---- たましい（シン）・こげあと・駐輪シール・ワイヤーロック・100円
SOULM = emit_mat("soulm", (0.85, 0.95, 1.0), 2.5)
bpy.ops.object.empty_add(location=(0, 0, 0)); SOUL = bpy.context.object; SOUL.name = "prop_soulroot"
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.1, location=(0, 0, 0)); o = bpy.context.object; o.name = "prop_soul"; o.data.materials.append(SOULM); o.parent = SOUL
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.08, depth=0.28, location=(0, 0, -0.16), rotation=(math.radians(180), 0, 0)); o = bpy.context.object; o.name = "prop_soultail"; o.data.materials.append(SOULM); o.parent = SOUL
SCM = ST.cmat("scorch", (0.12, 0.09, 0.08), shade=(0.06, 0.05, 0.04))
SCORCH = []
for k in range(70):
    bpy.ops.mesh.primitive_plane_add(size=0.16, location=(0, 0, 0)); o = bpy.context.object; o.name = "prop_scorch%d" % k; o.data.materials.append(SCM); o.scale = (0.5, 1.0, 1); SCORCH.append(o)
STICK = ST.bx("prop_sticker", (0, 0, 0), (0.12, 0.01, 0.08), ST.cmat("stickm", (1.0, 0.85, 0.15), shade=(0.8, 0.6, 0.1)), 0.0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.015, location=(0, 0, 0)); LOCK = bpy.context.object; LOCK.name = "prop_lock"; LOCK.data.materials.append(ST.cmat("lockm", (0.1, 0.1, 0.12)))
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.045, depth=0.008, location=(0, 0, 0), rotation=(math.radians(90), 0, 0)); COIN = bpy.context.object; COIN.name = "prop_coin"; COIN.data.materials.append(ST.cmat("coinm", (0.85, 0.85, 0.82), shade=(0.6, 0.6, 0.62)))
# ---- 次の客の予告（§19 F1）：ドアの外に、毛だらけのまるい影＝毛羽毛現。顔は見せない。小物に文字は入れない
HAIRM = ST.cmat("hairm", (0.22, 0.2, 0.18), shade=(0.1, 0.09, 0.08))
bpy.ops.object.empty_add(location=(0, 0, 0)); FUZZ = bpy.context.object; FUZZ.name = "sk_fuzz"
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.55, location=(0, 0, 0)); o = bpy.context.object; o.name = "sk_ball"; o.data.materials.append(HAIRM); o.parent = FUZZ
import random as _r
_rr = _r.Random(5)
for k in range(60):
    u = _rr.uniform(-1, 1); a_ = _rr.uniform(0, 2 * math.pi); d = V((math.sqrt(1 - u * u) * math.cos(a_), math.sqrt(1 - u * u) * math.sin(a_), u))
    bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=0.05, depth=0.45, location=d * 0.68); o = bpy.context.object; o.name = "sk_hair%d" % k; o.data.materials.append(HAIRM); o.parent = FUZZ
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -16.0, 3.0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object
o.name = "frglow"; o.scale = (30, 12, 1); o.data.materials.append(emit_mat("frglow", (0.55, 0.6, 0.8), 1.2)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "wh_", "bk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False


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
HOT = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); HOT.data.use_shadow = False
GLOW = light("POINT", "glow", (0, 0, 1), 25, (0.7, 0.9, 1.0), LIGHT_RIG); GLOW.data.use_shadow = False; GLOW.data.shadow_soft_size = 0.3
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
CANDL = light("POINT", "candlelight", (0, 0, 1), 0, (1.0, 0.7, 0.35), LIGHT_RIG); CANDL.data.use_shadow = False; CANDL.data.shadow_soft_size = 0.2
DOORL = light("POINT", "doorlight", (1.5, -5.3, 2.2), 0, (0.8, 0.85, 1.0), LIGHT_RIG); DOORL.data.use_shadow = False
light("SUN", "key", (0, 0, 5), 3.0, (1.0, 1.0, 1.0), SHADE_RIG, rot=(math.radians(40), 0, math.radians(-30)))
if STAGE in ("model", "shade", "base", "tex"):
    for o in LIGHT_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.3, 0.3, 0.32, 1); BG.inputs["Strength"].default_value = 0.6
else:
    for o in SHADE_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

# v3：店内ルールの看板を、画像の色そのままで光る材質に（白く飛ばない）
PMAT = ST.etex("poster_v3", A("kb6_poster.png"), 0.85)
for _nm in ("poster", "poster2"):
    _o = bpy.data.objects.get(_nm)
    if _o: _o.data.materials.clear(); _o.data.materials.append(PMAT)
def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_soul", "prop_scorch", "sk_hair", "outside_ground"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "sk_", "wh_", "bk_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0)); SHIN0 = V((2.62, 3.3, 0))
F_C = V((1.6, 2.15, 0))                                      # レジの前で止まる
PARK = V((0.55, RACK_Y, 0))                                   # 外の駐輪場
R_W = 0.6
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5
WP_IN = [(ROLL - 0.6, (1.5, -7.5)), (ROLL + 0.3, (1.5, -3.8)), (0.9, (2.6, -2.6)), (1.4, (2.5, -0.8)), (1.9, (1.0, -0.4)), (2.4, (0.2, -1.8)),
         (2.9, (1.2, -3.2)), (3.4, (2.7, -2.0)), (3.9, (2.3, 0.0)), (4.3, (1.7, 1.3)), (STOP, (1.6, 2.15))]
WP_OUT = [(KO, (1.6, 2.15)), (KO + 0.5, (1.6, -1.0)), (KO + 1.0, (1.5, -4.5)), (KO + 1.4, (1.0, -6.4)), (KO + 1.8, (0.55, RACK_Y))]
def along(wp, t):
    if t <= wp[0][0]: return V(wp[0][1] + (0,)), None
    for (a, p), (b, q) in zip(wp, wp[1:]):
        if t < b:
            u = (t - a) / (b - a); P, Q = V(p + (0,)), V(q + (0,)); return P.lerp(Q, u), (Q - P).normalized()
    return V(wp[-1][1] + (0,)), None
def wan_state(t):
    """(行列, 回転角, 見えるか, 顔)"""
    if t < KO: p, d = along(WP_IN, t)
    else: p, d = along(WP_OUT, t)
    moving = d is not None
    fwd = d if moving else PX
    ang = -t * 9.0 if moving else (-STOP * 9.0 if t < KO else -(KO + 1.8) * 9.0)
    if KAIRIKI <= t < D1 + 0.2: ang = -t * 14.0                                           # 火の輪：その場で回る
    m_ = mouth("wan", t)
    if KAIRIKI - 0.1 <= t < D1 + 0.3 or HODEN - 0.1 <= t < D2 + 0.3: e = "scarytalk" if m_ else "scary"
    elif STOP <= t < WAN1 + 0.4 and not m_: e = "scary"
    elif KO <= t < KO + 0.5: e = "shock"
    elif t >= KO + 0.5: e = ("happytalk" if m_ else "happy") if t < RECEIPT else ("blink" if t < TANJOU else "happy")
    elif blink(t, 5): e = "blink"
    else: e = "talk" if m_ else "base"
    vis = t >= ROLL - 0.6 and t < NEXT - 0.05
    m = Matrix.Translation(V((p.x, p.y, R_W * 1.08))) @ Matrix.Rotation(math.atan2(fwd.y, fwd.x), 4, "Z")
    return m, ang, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C)
    if D2 <= t < LED - 0.25: pn = "stagger"
    if LED - 0.2 <= t < HIT1 - 0.4: pn = "point"
    if HIT1 - 0.4 <= t < KO: pn = "hand"
    if t >= KO: look = flat(REI0, V((1.5, -5.0, 0)))
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    look = flat(SHIN0, F_C); pn = "idle"
    if t < ROLL: look = flat(SHIN0, V((1.5, -5.0, 0)))
    if SHIN1 - 0.1 <= t < PROB + 0.4: pn = "flail"
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_cu(t, dist=0.9, up=0.02, down=0.08, lens=26, side=0.0):
    m = rei_state(twos(t))[0]; h = head(m); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * dist + sd * side + V((0, 0, up)), h + V((0, 0, -down)), lens
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def soul_pos(t):
    """シンのたましい：SHIN2+0.3 で頭から出る → HODEN で車輪へ → KO でもどる"""
    sh = shin_head(t) + V((0, 0, 0.25)); wc = wan_state(twos(t))[0].translation + V((0, 0, 0.9))
    if t < SHIN2 + 0.3 or t >= KO + 0.9: return None
    if t < HODEN: return sh + V((0, 0, 0.25 * ramp(t, SHIN2 + 0.3, 0.5) + 0.03 * math.sin(t * 6)))
    if t < KO: return (sh + V((0, 0, 0.25))).lerp(wc, ramp(t, HODEN, 0.7)) + V((0, 0, 0.03 * math.sin(t * 6)))
    return wc.lerp(sh, ramp(t, KO, 0.8))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.9, 0.2, 1.45)), V((1.4, -4.0, 0.4)), 24)                             # レジのうしろ上から：店の前の床を走る火の車輪
FACE_CAM = (V((1.45, 0.75, 0.8)), V((1.6, 2.15, 0.75)), 26)                          # レジの中から：車輪のまん中の顔
SIDE_CAM = (V((3.5, 1.75, 1.55)), V((2.1, 2.75, 1.5)), 19)                               # 横から：シン・たましい・車輪
HIT_CAM = (V((0.2, 1.1, 1.35)), V((1.6, 2.4, 0.85)), 22)                              # 客側の横から：カウンター越しのレイと車輪
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)
RACK_CAM = (V((3.2, -4.3, 1.0)), V((3.2, -7.3, 0.42)), 26)                            # 窓の内側から：外の駐輪場
NEXT_CAM = (V((1.5, -2.6, 1.2)), V((1.5, -9.0, 1.0)), 24)
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if not CAMO and t < 0.38:   # v3（2027-01-02 本人指示）：0秒は顔の寄り（シン）
        h = shin_head(t); return h + V((-0.05, -0.85, -0.05)), h + V((-0.03, 0, -0.08)), 28, "open"
    if t < REI1 - 0.1: return OPEN_CAM + ("open",)
    if t < STOP - 0.1: return rei_cu(t, 0.9, 0.02, 0.06) + ("rei1",)
    if t < FIGHT0 - 0.35: return FACE_CAM + ("face",)
    if t < SHIN2 - 0.1: return FACE_CAM + ("kairiki",)
    if t < LED - 0.1: return SIDE_CAM + ("soul",)
    if t < HIT1 - 0.6: return rei_cu(t, 0.9, -0.02, 0.12) + ("led",)
    if t < KO: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1: return OPEN_CAM + ("ko",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1: return RACK_CAM + ("ochi",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); return rei_cu(t, lerp(1.25, 1.1, u), -0.1, 0.06, 26, 0.22) + ("tagline",)
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(ROLL, 0.01, 0.4), (STOP, 0.012, 0.3), (D1, 0.015, 0.5), (D2, 0.016, 0.5), (HIT1, 0.004, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.004, 0.3), (KO, 0.01, 0.4)]
HITS = [(a_, g_ * 2.5, d_) for a_, g_, d_ in HITS]   # v3：揺れを強く
SNAP = [a_ for a_, g_, d_ in HITS if g_ >= 0.02]
STOPS = SNAP
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
SC_T = [ROLL + 0.3 + k * (STOP - ROLL - 0.3) / len(SCORCH) for k in range(len(SCORCH))]

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
def place(t):
    tc = twos(t)
    for a_ in STOPS:
        if a_ <= t < a_ + 0.125: tc = twos(a_)                                             # v3：衝突の瞬間、3コマ止める
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    lens = lens * (1 + max([0.2 * max(0.0, 1 - (t - a_) / 0.25) for a_ in SNAP if t >= a_] + [0.0]))   # v3：スナップズーム
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc); rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if LED - 0.3 <= tc < KO: e = "closed"                                              # 顔を見ない（目をとじたまま接客）
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc); svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif SHIN2 + 0.3 <= tc < KO + 0.6: se = "blink"                                    # たましいが、ぬけた
    elif talking("shin", t): se = "shock" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    wm, ang, wvis, we = wan_state(tc)
    WAN.matrix_world = wm; WAN_SPIN.rotation_euler = (0, ang, 0); hide_tree(WAN, not wvis)
    for m in WAN_FM: set_face(m, A("face_wan_%s.png" % we))
    big = 1.0 + (0.6 if KAIRIKI <= tc < D1 + 0.3 else 0.0)
    for k, o in enumerate(WAN_FL):
        f_ = 1.0 + 0.25 * math.sin(tc * 23 + k * 1.7); o.scale = (f_ * big, f_ * big, f_ * big)
    # 外の自転車の車輪の顔：オチで目をひらく
    for ws in BIKES:
        for r_, fm_ in ws:
            for m in fm_: set_face(m, A("face_wan_%s.png" % ("scary" if tc >= TANJOU + 0.25 else "blink")))
    # こげあと（通ったところに残る）
    for k, o in enumerate(SCORCH):
        tt = SC_T[k]; on = tc >= tt and t < NEXT - 0.05
        o.hide_render = not on
        if on:
            p, d = along(WP_IN, tt); d = d or PY; o.location = (p.x, p.y, 0.004); o.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2)
    # たましい
    sp = soul_pos(tc); hide_tree(SOUL, sp is None)
    if sp is not None: SOUL.location = sp
    # 駐輪シール・ロック・100円
    wc = wm.translation
    STICK.hide_render = not (HIT1 <= tc < RECEIPT - 0.1 or (TANJOU - 0.1 <= tc < NEXT - 0.05))
    STICK.matrix_world = wm @ Matrix.Translation(V((0.18, 0.08, 0.2)))
    LOCK.hide_render = not (HIT2 <= tc < NEXT - 0.05)
    LOCK.matrix_world = wm @ Matrix.Translation(V((0, 0, -R_W * 0.85))) @ Matrix.Rotation(math.radians(90), 4, "X")
    con = HIT3 - 0.05 <= tc < HIT3 + 0.5; COIN.hide_render = not con
    if con:
        u = ramp(tc, HIT3 - 0.05, 0.4); COIN.location = (wc + V((0, 0.3, 0.3))).lerp(rm @ V((-0.1, 0.5, 1.15)), u) + V((0, 0, 0.25 * math.sin(math.pi * u)))
    # 次の客：毛だらけのまるい影
    nb = t >= NEXT - 0.05
    FUZZ.location = V((1.5, -7.2, 0.75 + 0.08 * abs(math.sin(t * 5)))); FUZZ.rotation_euler = (0, 0, t * 0.6); hide_tree(FUZZ, not nb)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 60 if nb else 0; DOORL.location = (1.5, -6.6, 2.2); DOORL.data.color = (0.8, 0.85, 1.0)
        CANDL.data.energy = 90 if wvis else 0; CANDL.location = wc + V((0, 0, 0.5))      # 車輪の火の明かり
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.55, 0.25) if shot in ("face", "kairiki", "soul", "hits") else (0.6, 0.8, 1.0) if shot == "ochi" else (1.0, 0.82, 0.55)
        RIM.data.energy =  1.3 * 200 if shot in ("face", "kairiki", "ochi") else 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(ROLL, 0.5), (STOP, 0.5), (D1, 0.6), (D2, 0.6), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.5), (KO, 0.6), (TANJOU + 0.25, 0.5), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, REI1), (OCHI, TAG), (TAG, NEXT)]
SPEED = [(ROLL, LAP + 0.6), (KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
def meta(t, shot):
    return {"t": t, "shot": shot, "imp": max([spike(t, a, g, 0.3) for a, g in IMPS] + [0.0]),
            "focus": any(a <= t < b for a, b in FOCUS), "speed": any(a <= t < b for a, b in SPEED)}

REDO = [int(x) for x in arg("--redo", "").split("-") if x]   # 描きなおすコマの範囲（このフォルダの自分のコマだけ。一時ファイル → os.replace）
frames = TEST if TEST else list(range(1, N + 1, 2))
for f in frames:
    t = (f - 1) / FPS
    path = os.path.join(OUT, "%04d.png" % f)
    if not TEST and os.path.exists(path) and not (REDO and REDO[0] <= f <= REDO[1]):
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

