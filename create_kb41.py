"""
create_kb41.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第41話「マイざる、ですね」（小豆洗い）
  python create_kb41.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ（レジ袋の声かけ）・L1。第40話の予告＝小豆洗い。尺25.3秒・0秒目に一番おかしい絵
  0秒目：ざるを持った、背の低いしわだらけの老人がレジに。「…小豆とごうか、袋もらおうか」（言い伝えの「小豆とごうか、人とって食おうか」）
  → レイ「…袋は、3円です」→「…3円」（小豆を3粒トレーに）→ シン「お金じゃないです！」→「…人とって、食おうか」（口が耳まで）→ シン「ひっ！」
  → 技：しょきしょき（音の波）・あずき散らし（床に小豆、シンがすべる）→ PINCH → レイ「…マイざる、ですね」（接客技㉖）
  → ざっ（小豆の袋をざるへ）・しょきしょき（うれしい）・ぴっ → K.O. →「…マイざる」→ レシート＋シン「エコな、妖怪だ…」→ 決め台詞
  → §19 C5（レジ袋、いる派？いらない派？）＋F1：ドアの外に、長い髪の女の影（二口女）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb41_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB41" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb41_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB41
    LINES = [list(l) for l in KB41]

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
    "drop": {"R": ((-0.14, 0.32, 1.32), (-0.04, 0.56, 1.3)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},      # 右手：小豆の袋をざるへ・ぴっ
    "bow": {"R": ((-0.16, 0.12, 1.1), (-0.04, 0.22, 0.95)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},         # 手を前で重ねる
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))},      # 口に手（指で！？）
              "offer": {"R": ((-0.2, 0.25, 1.22), (-0.12, 0.5, 1.2))}}                                               # 右手で、2つ目の目薬をさし出す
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


# ---- 小豆洗い：T.boy を小さく（0.82倍）。白髪まじりのはげ頭・灰茶の着物・こげ茶のはかま・ぞうり。顔は face_azuki_*
HS = 0.82
AZU_POSES = {"offer": {"R": ((-0.2, 0.2, 1.16), (-0.1, 0.42, 1.2)), "L": ((0.2, 0.2, 1.16), (0.1, 0.42, 1.2))},       # ざるを、両手で差し出す
             "idle": {"R": ((-0.2, 0.18, 1.12), (-0.1, 0.36, 1.12)), "L": ((0.2, 0.18, 1.12), (0.1, 0.36, 1.12))},       # ざるを胸の前に
             "pay": {"R": ((-0.18, 0.25, 1.16), (-0.06, 0.48, 1.06)), "L": ((0.2, 0.18, 1.12), (0.1, 0.36, 1.12))},      # 右手で小豆を3粒、トレーへ
             "scary": {"R": ((-0.28, 0.12, 1.42), (-0.3, 0.3, 1.66)), "L": ((0.28, 0.12, 1.42), (0.3, 0.3, 1.66))},      # 両手をあげて、おどかす
             "shake": {"R": ((-0.22, 0.2, 1.2), (-0.12, 0.4, 1.28)), "L": ((0.22, 0.2, 1.2), (0.12, 0.4, 1.28))},       # ざるをゆする（しょきしょき）
             "happy": {"R": ((-0.2, 0.22, 1.22), (-0.1, 0.42, 1.38)), "L": ((0.2, 0.22, 1.22), (0.1, 0.42, 1.38))}}     # ざるを高く見せる
AZU = {}
for pn, arms in AZU_POSES.items():
    r_ = T.boy("azu_" + pn, (0, 0, 0), hair=(0.86, 0.86, 0.84), face="azuki", arms=arms)[0]
    recolor(r_, {"blazer": (0.5, 0.44, 0.36), "pants": (0.3, 0.22, 0.16), "shirt": (0.92, 0.9, 0.84), "shoe": (0.55, 0.4, 0.24)}, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith(("azu_" + pn + "_tuft", "azu_" + pn + "_bang")): bpy.data.objects.remove(o)
    AZU[pn] = r_

# ---- ざる・小豆（トレーの3粒・散らばる小豆・袋の中身）・小豆の袋・レジ袋・音の波・きらきら
ZARUM = ST.cmat("zarum", (0.86, 0.72, 0.45), shade=(0.62, 0.48, 0.28))
bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.06, radius2=0.115, depth=0.05, end_fill_type="NOTHING"); ZARU = bpy.context.object
ZARU.name = "prop_zaru"; ZARU.data.materials.append(ZARUM); ZARU.modifiers.new("sol", "SOLIDIFY").thickness = 0.008
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.06, depth=0.006, location=(0, 0, -0.025)); o = bpy.context.object; o.name = "prop_zarub"; o.data.materials.append(ZARUM); o.parent = ZARU
BEANM = ST.cmat("beanm", (0.55, 0.12, 0.12), shade=(0.32, 0.06, 0.06), gloss=0.5)
def bean(nm, r=0.012):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=r); o = bpy.context.object; o.name = nm; o.data.materials.append(BEANM); o.scale = (1.25, 1, 1); return o
PAYB = [bean("prop_pay%d" % k, 0.016) for k in range(3)]                                     # トレーの3粒（お代のつもり）
TRAY = ST.bx("prop_tray", (1.62, 2.42, 1.012), (0.24, 0.16, 0.01), ST.cmat("traym", (0.25, 0.27, 0.3), shade=(0.15, 0.16, 0.18)), 0.004)
rnd = random.Random(41)
SCAT = [(bean("prop_scat%d" % k, 0.018), V((rnd.uniform(-1.2, 1.2), rnd.uniform(-1.6, -0.4), 0)), rnd.uniform(0, 0.25)) for k in range(36)]   # あずき散らし
INB = [bean("prop_inb%d" % k, 0.014) for k in range(14)]                                     # ざるの中の小豆
PACKM = ST.cmat("packm", (0.92, 0.9, 0.84), shade=(0.72, 0.7, 0.64))
PACK = ST.bx("prop_pack", (0, 0, 0), (0.13, 0.05, 0.19), PACKM, 0.01)                         # 生あずきの袋（文字は入れない）
PWIN = ST.bx("prop_packwin", (0, -0.027, 0.0), (0.09, 0.004, 0.09), BEANM, 0.0); PWIN.parent = PACK
BAGM = ST.cmat("bagm", (0.97, 0.97, 0.97), shade=(0.82, 0.83, 0.85), gloss=0.4)
BAG = ST.bx("prop_bag", (0, 0, 0), (0.3, 0.004, 0.45), BAGM, 0.0)                              # レジ袋（たたんだまま、レイの手もと）
RINGM = emit_mat("ringm", (0.95, 0.8, 0.5), 2.5)
RINGS = []
for k in range(4):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.008, major_segments=36, minor_segments=6); o = bpy.context.object
    o.name = "prop_ring%d" % k; o.data.materials.append(RINGM); RINGS.append(o)
BEAMM = emit_mat("beam", (1.0, 0.2, 0.15), 5.0)
BEAM = ST.bx("prop_beam", (0, 0, 0), (0.006, 1.0, 0.006), BEAMM, 0.0)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.022, radius2=0.0, depth=0.004); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- 次の客の予告（§19 F1）：ドアの外に、長い髪の女の影（二口女）。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.3, radius2=0.15, depth=1.3, location=(0, 0, 0.65)); o = bpy.context.object; o.name = "sk_body"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.13, location=(0, 0, 1.45)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(SILM); o.parent = SKEL
o = ST.bx("sk_hair", (0, -0.06, 1.05), (0.34, 0.12, 0.9), SILM, 0.04); o.parent = SKEL       # 長い髪（せなか）
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.02, location=(0.05 * sx, 0.12, 1.47)); o = bpy.context.object
    o.name = "sk_eye%d" % sx; o.data.materials.append(emit_mat("sk_eye%d" % sx, (1.0, 0.85, 0.3), 8.0)); o.scale = (1.3, 0.6, 0.8); o.parent = SKEL
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.95, 0.85, 0.65), 6.0)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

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

def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "azu_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_beam", "prop_star", "prop_ring", "sk_eye"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "azu_")): return 0.0045
    if n.startswith(("prop_", "sk_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
AZU_FACE = {pn: bpy.data.materials["azu_%s_facemat" % pn] for pn in AZU}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.62, 2.9, 0))                                    # 小豆をざるへ：カウンターの奥のふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
F_C = V((1.62, 2.02, 0))                                     # レジの前（小豆洗い）
PACK_P = V((1.95, 2.55, 1.01))                               # カウンターの上の小豆の袋
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb41 と同じ）
HSC = Matrix.Diagonal((HS, HS, HS, 1))
EYE_H = 1.6
def azu_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("azu", t); look = flat(F_C, REI0); pn = "idle"
    if t < NANBON - 0.05: pn = "offer"
    if IPPON - 0.1 <= t < ISSAI + 0.6: pn = "pay"
    sc_ = COLD - 0.05 <= t < KAIRIKI or HODEN - 0.1 <= t < D2 + 0.5
    if sc_: pn = "scary"
    if KAIRIKI <= t < D1 + 0.4 or HIT2 - 0.05 <= t < HIT3: pn = "shake"
    if t >= KO: pn = "happy"
    if sc_ or KAIRIKI <= t < D1 + 0.4: e = "scarytalk" if m_ else "scary"
    elif LED <= t < LED + 0.9: e = "shock"
    elif t >= HIT2: e = "happytalk" if m_ else "happy"
    elif blink(t, 5): e = "blink"
    else: e = "talk" if m_ else "base"
    bob = 0.006 * math.sin(t * 60) if pn == "shake" else 0.0
    lean = 0.08 if pn == "scary" else 0.0
    vis = t < TAG - 0.1
    return Matrix.Translation(F_C + V((bob, 0, 0))) @ rot_to(look) @ HSC @ Matrix.Rotation(lean, 4, "X"), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C); p = REI0
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if HIT1 - 0.6 <= t < HIT3 + 0.3:
        pn = "drop"; p = REI0.lerp(REI_D, ramp(t, HIT1 - 0.6, 0.4))
    elif HIT3 + 0.3 <= t < KO + 0.6: p = REI_D.lerp(REI0, ramp(t, HIT3 + 0.3, 0.5))
    if KO + 0.6 <= t < TAG: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
SLIP = (D2 - 0.1, LED - 0.1)                                  # あずき散らしで、シンがすべる
def shin_state(t):
    p = SHIN0.copy(); look = flat(SHIN0, F_C); tilt = 0.0
    cv = UAA - 0.05 <= t < UAA + 0.6
    fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (ISSAI - 0.05 <= t < ISSAI + 1.2) or (SLIP[0] <= t < SLIP[1])
    pn = "cover" if cv else ("flail" if fl else "idle")
    if SLIP[0] <= t < SLIP[1]:
        u = t - SLIP[0]; p.x += 0.25 * math.sin(u * 9); tilt = 0.25 * math.sin(u * 7)
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look) @ Matrix.Rotation(tilt, 4, "Y"), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def azu_eye(t): return azu_state(twos(t))[0] @ V((0, 0.14, EYE_H))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.67, 2.7, 1.34)), V((1.62, 2.02, 1.16)), 24)                        # レイの目の高さ：ざるを差し出す、しわだらけの小さな老人
PAY_CAM = (V((1.45, 2.75, 1.3)), V((1.62, 2.2, 1.06)), 26)                          # ななめ上から：トレーに小豆3粒
SIDE_CAM = (V((1.2, 1.1, 1.45)), V((1.62, 3.0, 1.35)), 20)                          # 肩ごしに：音の波がレイへ
SLIP_CAM = (V((1.6, 1.3, 1.55)), V((2.5, 3.3, 0.85)), 22)                           # 客側から：床の小豆で、すべるシン
HIT_CAM = (V((1.85, 2.62, 1.25)), V((1.62, 2.1, 1.12)), 22)                          # 横から：レイの手の袋 → ざる
DRINK_CAM = (V((1.66, 2.72, 1.35)), V((1.62, 2.02, 1.12)), 28)                       # 上から：うれしい顔と、小豆の入ったざる
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)                          # 客側から：小豆洗いのうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:
        u = ramp(t, 0.0, 2.0); c, l, lens = OPEN_CAM
        return c + V((0.0, -0.1, -0.02)) * u, l, lens, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < ISSAI - 0.1: return PAY_CAM + ("ippon",)
    if t < COLD - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < UAA - 0.1:
        e = azu_eye(t); return e + V((0.05, 0.72, 0.05)), e + V((0, 0, -0.1)), 26, "cold"
    if t < KAIRIKI - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 0.9, -0.1, -0.03, 28); return c[0], c[1], c[2], "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return SLIP_CAM + ("hoden",)
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < HIT3 + 0.35: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1: return DRINK_CAM + ("ko",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "tanjou"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(COLD, 0.008, 0.4), (D1, 0.026, 0.6), (D2, 0.02, 0.5), (HIT1, 0.004, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.006, 0.3), (KO, 0.014, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if KAIRIKI <= t < D1: s += 0.006
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose in ("flail", "cover"): se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 小豆洗い
    am, apose, avis, ae = azu_state(tc)
    for pn, r_ in AZU.items():
        on = pn == apose and avis; show(r_, on)
        if on: r_.matrix_world = am
    set_face(AZU_FACE[apose], A("face_azuki_%s.png" % ae))
    hand = lambda side: am @ V(AZU_POSES[apose][side][1])
    # ざる：両手のあいだ（払う時は左手、おどかす時はカウンター）
    ZARU.hide_render = not avis
    if apose == "scary": zp = V((1.38, 2.36, 1.045)); zr = (0, 0, 0)
    elif apose == "pay": zp = hand("L") + V((0.04, 0.06, 0.02)); zr = am.to_euler()
    else: zp = (hand("R") + hand("L")) / 2 + V((0, 0.06, 0.03)); zr = am.to_euler()
    if apose == "shake": zp = zp + V((0.015 * math.sin(t * 55), 0, 0.01 * math.sin(t * 40)))
    ZARU.location = zp; ZARU.rotation_euler = zr
    full = tc >= HIT1 and avis                                                   # ざるの中の小豆（ざっ のあと）
    for k, o in enumerate(INB):
        o.hide_render = not full
        if full:
            a = k * 2.4; r = 0.02 + 0.04 * ((k * 7) % 5) / 5
            o.location = zp + V((r * math.cos(a), r * math.sin(a), 0.012 + 0.004 * (k % 3) + (0.01 * abs(math.sin(t * 50 + k)) if apose == "shake" else 0)))
    # トレーの3粒（K.O. のあと、お返し）
    for k, o in enumerate(PAYB):
        on = IPPON + 0.3 <= tc < KO + 0.4
        o.hide_render = not on
        if on: o.location = V((1.57 + 0.05 * k, 2.42 + 0.02 * (k % 2), 1.03))
    TRAY.hide_render = not (t < NEXT - 0.05)
    # レジ袋（たたんで、レイの手もと → 反撃でしまう）
    BAG.hide_render = not (tc < HIT1 - 0.6)
    BAG.location = V((1.95, 2.72, 1.015)); BAG.rotation_euler = (math.pi / 2, 0, 0.3)
    # 小豆の袋：カウンター → レイの手でざるへ（ざっ）→ カウンター（ぴっ）
    PACK.hide_render = not (t < KO)
    tip = rm @ V((-0.04, 0.56, 1.3))
    if rpose == "drop" and HIT1 - 0.5 <= tc < HIT1 + 0.35:
        PACK.location = tip + V((0, 0, 0.02)); PACK.rotation_euler = (math.radians(-110) * ramp(tc, HIT1 - 0.25, 0.2), 0, 0)
    else: PACK.location = PACK_P + V((0, 0, 0.095)); PACK.rotation_euler = (0, 0, 0)
    # 小豆がざるへ落ちる（ざっ）
    # 技1：しょきしょき（音の波：ざるからレイへ、広がる輪）
    for k, o in enumerate(RINGS):
        u = ((tc - KAIRIKI - 0.1) * 1.6 - 0.25 * k)
        on = KAIRIKI + 0.1 <= tc < D1 + 0.3 and 0 <= u <= 1 and avis
        if HIT2 <= tc < HIT2 + 0.5 and avis: u = (tc - HIT2) * 2 - 0.2 * k; on = 0 <= u <= 1     # うれしい、しょきしょき（小さい）
        o.hide_render = not on
        if on:
            tg = rei_head(tc) + V((0, 0, -0.15)); p0 = zp + V((0, 0, 0.05)); d = (tg - p0)
            o.location = p0.lerp(tg, u); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); s_ = 0.4 + 1.4 * u; o.scale = (s_, s_, s_)
    # 技2：あずき散らし（ざるから、シンの足もとへ）
    for o, off, d0 in SCAT:
        u = (tc - HODEN - 0.1 - d0) / 0.45
        on = HODEN + 0.1 <= tc < KO and u > 0
        o.hide_render = not on
        if on:
            dst = V((2.35, 3.25, 0.02)) + V((off.x * 0.7, off.y * 0.35 + 0.35, 0))
            src = V((1.4, 2.36, 1.08))
            if u < 1: o.location = src.lerp(dst, u) + V((0, 0, 0.6 * math.sin(u * math.pi)))
            else: o.location = dst
    # ぴっ：レイの手から袋へ赤い光
    bm = HIT3 <= tc < HIT3 + 0.3 and rvis
    BEAM.hide_render = not bm
    if bm:
        a = tip; b = PACK.location + V((0, 0, 0.0)); d = b - a
        BEAM.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((1, max(d.length, 0.01), 1, 1))
    # きらっ：K.O. で、ざるのまわりに星
    for k, o in enumerate(STARS):
        on = KO <= tc < ATTAKA + 0.8 and avis
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - KO) * 3; o.location = zp + V((0.22 * math.cos(a), 0.05, 0.12 * math.sin(a) + 0.1))
            o.rotation_euler = (math.pi / 2, 0, a); s_ = 0.7 + 0.5 * abs(math.sin((tc - KO) * 9 + k)); o.scale = (s_, s_, 1)
    # 次の客：長い髪の女の影
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.7 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0)))
    for sx in (-1, 1):
        bpy.data.objects["sk_eye%d" % sx].scale = (1.3, 0.6, 0.12 if (nb and int((t - NEXT) * 3) % 4 == 3) else 0.8)
    for o in (ZARU, PACK):   # 子（ざるの底・袋の窓）も親といっしょに隠す（第41話の本描画で、ざるの底と袋の窓だけ残った）
        for c in o.children: c.hide_render = o.hide_render
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.location = zp + V((0, 0.2, 0.25)); CANDL.data.energy = 10 if (KO <= tc < ATTAKA + 1.0) else 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("cold", "kairiki", "uaa") else ((1.0, 0.5, 0.45) if shot == "hoden" else ((1.0, 0.82, 0.55) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0))); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (COLD, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(COLD, UAA), (TAG, NEXT)]
SPEED = [(KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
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
