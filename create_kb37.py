"""
create_kb37.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第37話「ろうそくは、何本ですか」（フランケン）
  python create_kb37.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型A 格闘・L2。第36話の予告＝フランケン。尺25.3秒・0秒目に一番おかしい絵（2026-12-13 ユーザー指示）
  0秒目：天井に頭がつきそうな大男が、小さなケーキを両手にのせて「…ケーキ、ひとつ」→「…ろうそくは、何本ですか」→「…1本」→ シン「1さい！？」
  → レイがろうそくに火をつける → 火がこわくて「ウアァ！」→ 技：怪力・放電 → PINCH → レイ「…LEDのろうそくに、おとりかえします」（接客技㉒）
  → ふっ（火を消す）・ぽちっ（LEDがつく）・ぱちぱち（レイの拍手）→ K.O. →「…あったかい、色」→ レシート＋シン「おたんじょうび、だったんだ…」→ 決め台詞
  → §19 F1：ドアの外に、骨だけのやせた影（カタカタ）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb37_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB37" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb37_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB37
    LINES = [list(l) for l in KB37]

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
    "light": {"R": ((-0.18, 0.25, 1.2), (-0.06, 0.5, 1.12))},                                                   # 右手で、ろうそくに火をつける
    "led": {"R": ((-0.16, 0.25, 1.18), (-0.02, 0.52, 1.1)), "L": ((0.16, 0.25, 1.18), (0.04, 0.5, 1.1))},          # 両手で、LEDのろうそくを置く
    "clap": {"R": ((-0.2, 0.18, 1.2), (-0.02, 0.32, 1.3)), "L": ((0.2, 0.18, 1.2), (0.02, 0.32, 1.3))},            # 胸の前で、小さく拍手
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))}}       # 口に手（1さい！？）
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

# ---- フランケン：T.boy を大きく（1.3倍）して、緑の肌・黒い上着。頭は平らな黒髪の板、首にボルト。顔は face_frank_*
SKIN = (0.6, 0.74, 0.54)
FR_S = 1.3
BOLTM = ST.cmat("bolt", (0.62, 0.64, 0.68), shade=(0.36, 0.38, 0.42), gloss=0.6)
FR_POSES = {"offer": {"R": ((-0.22, 0.2, 1.12), (-0.07, 0.42, 1.12)), "L": ((0.22, 0.2, 1.12), (0.07, 0.42, 1.12))},     # 両手にケーキ
            "idle": {"R": ((-0.24, 0.08, 1.12), (-0.2, 0.25, 0.98)), "L": ((0.24, 0.08, 1.12), (0.2, 0.25, 0.98))},
            "scared": {"R": ((-0.26, 0.2, 1.3), (-0.12, 0.3, 1.55)), "L": ((0.26, 0.2, 1.3), (0.12, 0.3, 1.55))},     # 火がこわい：顔の前に手
            "raise": {"R": ((-0.26, 0.05, 1.6), (-0.2, 0.15, 1.88)), "L": ((0.26, 0.05, 1.6), (0.2, 0.15, 1.88))},     # 両手をふりあげる
            "slam": {"R": ((-0.26, 0.3, 1.2), (-0.2, 0.5, 0.86)), "L": ((0.26, 0.3, 1.2), (0.2, 0.5, 0.86))},         # カウンターをたたく
            "zap": {"R": ((-0.4, 0.05, 1.3), (-0.62, 0.08, 1.2)), "L": ((0.4, 0.05, 1.3), (0.62, 0.08, 1.2))},         # 両手を広げて、ビリビリ
            "calm": {"R": ((-0.2, 0.15, 1.08), (-0.04, 0.3, 0.98)), "L": ((0.2, 0.15, 1.08), (0.04, 0.3, 0.98))}}      # 手を前で組む
FRK = {}
for pn, arms in FR_POSES.items():
    r_ = T.boy("frk_" + pn, (0, 0, 0), hair=(0.06, 0.06, 0.07), face="frank", arms=arms)[0]
    recolor(r_, {"blazer": (0.17, 0.19, 0.17), "pants": (0.12, 0.12, 0.14), "shirt": (0.4, 0.42, 0.38), "shoe": (0.08, 0.08, 0.08), "skin": SKIN}, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith(("frk_" + pn + "_tuft", "frk_" + pn + "_bang")): bpy.data.objects.remove(o)
    hm = bpy.data.materials["frk_" + pn + "_hair"]
    o = ST.bx("frk_%s_flat" % pn, (0, -0.015, 1.665), (0.25, 0.25, 0.09), hm, 0.01); o.parent = r_          # 平らな頭
    o = ST.bx("frk_%s_fringe" % pn, (0, 0.11, 1.645), (0.24, 0.05, 0.07), hm, 0.01); o.parent = r_          # まっすぐな前髪
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.016, depth=0.1, location=(0.06 * sx, 0, 1.44), rotation=(0, math.pi / 2, 0))
        o = bpy.context.object; o.name = "frk_%s_bolt%d" % (pn, sx); o.data.materials.append(BOLTM); o.parent = r_
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.03, depth=0.025, location=(0.115 * sx, 0, 1.44), rotation=(0, math.pi / 2, 0))
        o = bpy.context.object; o.name = "frk_%s_nut%d" % (pn, sx); o.data.materials.append(BOLTM); o.parent = r_
    FRK[pn] = r_
FRK_BOLT = (0.13, 1.44)                                                               # ボルトの先（体の座標・倍率前）
# ---- ケーキ（白いスポンジ・いちご）・ろうそく・火・LEDのろうそく・プレート
CAKEM = ST.cmat("cake", (0.98, 0.96, 0.9), shade=(0.82, 0.78, 0.7))
STRAW = ST.cmat("straw", (0.92, 0.12, 0.16), shade=(0.62, 0.06, 0.1), gloss=0.5)
CAKE = []
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.065, depth=0.07, location=(0, 0, 0.035)); o = bpy.context.object; o.name = "prop_cake"
o.data.materials.append(CAKEM); bpy.ops.object.shade_smooth(); CAKE.append((o, V((0, 0, 0))))
for k in range(5):
    a = k * 2 * math.pi / 5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.014); o = bpy.context.object; o.name = "prop_straw%d" % k
    o.data.materials.append(STRAW); bpy.ops.object.shade_smooth(); CAKE.append((o, V((0.045 * math.cos(a), 0.045 * math.sin(a), 0.08))))
CANDM = ST.cmat("candle", (0.55, 0.75, 0.98), shade=(0.35, 0.5, 0.75))
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.006, depth=0.06); CANDLE = bpy.context.object; CANDLE.name = "prop_candle"; CANDLE.data.materials.append(CANDM)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.012, radius2=0.0, depth=0.04); FLAME = bpy.context.object; FLAME.name = "prop_flame"
FLAME.data.materials.append(emit_mat("flame", (1.0, 0.55, 0.15), 8.0))
LEDM = ST.cmat("ledc", (0.97, 0.97, 0.95), shade=(0.8, 0.8, 0.78))
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.012, depth=0.05); LEDC = bpy.context.object; LEDC.name = "prop_led"; LEDC.data.materials.append(LEDM)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.011); LEDF = bpy.context.object; LEDF.name = "prop_ledf"
LEDF.data.materials.append(emit_mat("ledf", (1.0, 0.78, 0.4), 6.0)); LEDF.scale = (1, 1, 1.5)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.03, depth=0.004); PLATE = bpy.context.object; PLATE.name = "prop_plate"   # おめでとうのプレート（文字なし）
PLATE.data.materials.append(ST.cmat("plate", (0.42, 0.24, 0.14), shade=(0.3, 0.16, 0.1)))
LIGHTER = ST.bx("prop_lighter", (0, 0, 0), (0.02, 0.012, 0.06), ST.cmat("lighter", (0.9, 0.3, 0.2), shade=(0.6, 0.18, 0.12)), 0.003)
SMOKE = []
for k in range(5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.01 + 0.004 * k); o = bpy.context.object; o.name = "prop_smoke%d" % k
    o.data.materials.append(ST.cmat("smoke%d" % k, (0.85, 0.85, 0.88), shade=(0.7, 0.7, 0.74))); SMOKE.append(o)
# ---- 放電：ボルトから、ぎざぎざの稲妻（光る細い板を、つないでのばす）
ZAPM = emit_mat("zap", (0.65, 0.85, 1.0), 9.0)
def strip(nm, mat):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = nm; o.data.materials.append(mat); return o
def stretch(o, a, b, w=0.06, th=0.006):
    d = b - a; L = max(d.length, 1e-4)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((w, L, th, 1))
ZAPS = [[strip("prop_zap%d_%d" % (j, k), ZAPM) for k in range(7)] for j in range(4)]
SPARK = [[strip("prop_spark%d_%d" % (j, k), ZAPM) for k in range(3)] for j in range(2)]     # 0秒目から：ボルトに小さな火花
# ---- 怪力で落ちる物（たなから）
rnd = random.Random(37)
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：ドアの外、骨だけのやせた影（ガイコツ）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
def spart(nm, loc, size):
    o = ST.bx(nm, loc, size, SILM, 0.005); o.parent = SKEL; return o
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.13, location=(0, 0, 1.7)); o = bpy.context.object; o.name = "sk_skull"; o.data.materials.append(SILM); o.parent = SKEL; o.scale = (0.9, 1, 1.05)
spart("sk_jaw", (0, 0.02, 1.55), (0.14, 0.1, 0.05)); spart("sk_spine", (0, 0, 1.1), (0.04, 0.04, 0.8))
for k in range(5): spart("sk_rib%d" % k, (0, 0, 1.42 - 0.07 * k), (0.34 - 0.03 * k, 0.03, 0.025))
spart("sk_pelvis", (0, 0, 0.82), (0.28, 0.06, 0.1))
for sx in (-1, 1):
    spart("sk_leg", (0.1 * sx, 0, 0.4), (0.04, 0.04, 0.8)); spart("sk_shoulder", (0.2 * sx, 0, 1.47), (0.06, 0.04, 0.04))
    spart("sk_arm", (0.24 * sx, 0.05, 1.12), (0.035, 0.035, 0.7)); spart("sk_hand", (0.24 * sx, 0.06, 0.74), (0.05, 0.03, 0.08))
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -8.5, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.95, 0.85, 0.65), 2.2)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("frk_"): o.visible_shadow = False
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "frk_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow", "prop_zap", "prop_spark", "prop_flame", "prop_ledf", "prop_smoke"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "frk_")): return 0.0045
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
FRK_FACE = {pn: bpy.data.materials["frk_%s_facemat" % pn] for pn in FRK}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
F_C = V((1.62, 1.72, 0))                                     # レジの前（フランケン）
CAKE_P = V((1.62, 2.45, 1.005))                              # カウンターの上のケーキ
D1 = KAIRIKI + 0.9; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb37 と同じ）
FSC = Matrix.Diagonal((FR_S, FR_S, FR_S, 1))
def frk_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("frk", t); look = flat(F_C, REI0); pn = "idle"
    if t < NANBON: pn = "offer"
    fear = UAA - 0.05 <= t < HIT1
    if UAA - 0.05 <= t < KAIRIKI or SHIN2 - 0.1 <= t < HODEN - 0.1 or LED - 0.1 <= t < HIT2: pn = "scared"
    if KAIRIKI <= t < D1: pn = "raise"
    if D1 <= t < SHIN2 - 0.1: pn = "slam"
    if HODEN - 0.1 <= t < LED - 0.1: pn = "zap"
    if t >= HIT2: pn = "calm"
    if fear: e = "angrytalk" if m_ else "angry"
    elif t >= HIT2: e = "happytalk" if m_ else ("blink" if blink(t, 4) and t < KO else "happy")
    else: e = "talk" if m_ else ("blink" if blink(t, 5) else "base")
    bob = 0.0
    if pn == "zap": bob = 0.015 * math.sin(t * 90)                        # ビリビリ、ふるえる
    if pn == "scared": bob = 0.006 * math.sin(t * 70)
    vis = t < TAG - 0.1
    return Matrix.Translation(F_C + V((bob, 0, 0))) @ rot_to(look) @ FSC, pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C)
    if FIRE - 0.45 <= t < FIRE + 0.45: pn = "light"
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if LED - 0.1 <= t < HIT2 + 0.15: pn = "led"
    if HIT3 - 0.1 <= t < KO + 0.6: pn = "clap"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, F_C)
    cv = ISSAI - 0.05 <= t < ISSAI + 0.9
    fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.2) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1)
    pn = "cover" if cv else ("flail" if fl else "idle")
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def frk_head(t): return frk_state(twos(t))[0] @ V((0, 0, 1.57))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.8, 2.62, 1.3)), V((1.62, 1.72, 1.7)), 18)                        # カウンターの中から見上げる：天井につきそうな大男と、小さなケーキ
SIDE_CAM = (V((-1.2, 2.2, 1.8)), V((1.7, 2.2, 1.6)), 26)                      # 横から：怪力（カウンターをたたく）
ZAP_CAM = (V((2.5, 2.7, 1.15)), V((1.65, 1.8, 1.95)), 15)                        # カウンターの中から見上げる：放電と、天井のあかり
CAKE_FIRE = (CAKE_P + V((0.42, -0.3, 0.16)), CAKE_P + V((0, 0.05, 0.09)), 34)      # ケーキのアップ：火をつける
CAKE_HIT = (CAKE_P + V((0.33, -0.45, 0.295)), CAKE_P + V((0, 0.30, 0.145)), 26)       # ケーキのアップ（向こうにレイ）：ふっ・ぽちっ・ぱちぱち
REC_CAM = (V((0.45, 0.35, 1.7)), V((2.0, 3.2, 1.45)), 22)                          # 客側から：フランケンのうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.95)), 34)                        # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:
        u = ramp(t, 0.0, 1.5); c, l, lens = OPEN_CAM
        return c + V((-0.05, -0.08, 0.04)) * u, l, lens, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < ISSAI - 0.1:
        c = CU(frk_head(t), flat(F_C, REI0), 1.15, 0.1, -0.12, 26); return c[0], c[1], c[2], "ippon"
    if t < FIRE - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < UAA - 0.1: return CAKE_FIRE + ("fire",)
    if t < KAIRIKI - 0.1:
        c = CU(frk_head(t), flat(F_C, REI0), 1.1, -0.08, -0.15, 24); return c[0], c[1], c[2], "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return ZAP_CAM + ("hoden",)
    if t < HIT1 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < KO - 0.05: return CAKE_HIT + ("hits",)
    if t < RECEIPT - 0.1:
        c = CU(frk_head(t), flat(F_C, REI0), 1.25, -0.1, -0.1, 24); return c[0], c[1], c[2], "ko"
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(UAA, 0.012, 0.5), (D1, 0.028, 0.6), (D2, 0.02, 0.5), (HIT1, 0.006, 0.2), (HIT2, 0.006, 0.2), (HIT3, 0.008, 0.3), (KO, 0.014, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if HODEN <= t < LED - 0.1: s += 0.008
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def zigzag(a, b, n, seed, amp):
    r = random.Random(seed); pts = [a]
    for k in range(1, n):
        u = k / n; p = a + (b - a) * u
        pts.append(p + V((r.uniform(-amp, amp), r.uniform(-amp, amp), r.uniform(-amp, amp))) * math.sin(u * math.pi))
    pts.append(b); return pts
CEIL_E = [o.data.energy for o in CEIL]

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
    elif KO <= t < TAG: se = "blink" if blink(t, 7) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # フランケン
    fm, fpose, fvis, fe = frk_state(tc)
    for pn, r_ in FRK.items():
        on = pn == fpose and fvis; show(r_, on)
        if on: r_.matrix_world = fm
    set_face(FRK_FACE[fpose], A("face_frank_%s.png" % fe))
    # ケーキ：0秒目は、フランケンの両手の上。そのあとカウンターの上
    cvis = t < NEXT - 0.05
    cpos = fm @ V((0, 0.43, 1.15)) if tc < NANBON else CAKE_P
    for o, off in CAKE:
        o.hide_render = not cvis
        if cvis: o.location = cpos + off
    top = cpos + V((0, 0, 0.07))
    cd = IPPON + 0.5 <= tc < HIT2 and cvis
    CANDLE.hide_render = not cd
    if cd: CANDLE.location = top + V((0, 0, 0.03))
    fl = FIRE <= tc < HIT1 and cvis
    FLAME.hide_render = not fl
    if fl:
        fs = 1.0 + 0.25 * math.sin(t * 40)
        FLAME.location = top + V((0, 0, 0.08)); FLAME.scale = (1, 1, fs)
    ld = tc >= HIT2 and cvis
    LEDC.hide_render = not ld; LEDF.hide_render = not ld; PLATE.hide_render = not ld
    if ld:
        LEDC.location = top + V((0, 0, 0.025)); LEDF.location = top + V((0, 0, 0.065))
        PLATE.location = top + V((0.03, -0.035, 0.012)); PLATE.rotation_euler = (math.radians(-60), 0, 0)
    # ライター：レイの右手
    lt = rpose == "light" and rvis
    LIGHTER.hide_render = not lt
    if lt: LIGHTER.location = rm @ V((-0.06, 0.52, 1.14))
    for k, o in enumerate(SMOKE):                                                     # ふっ：火を消したけむり
        u = tc - HIT1 - 0.04 * k
        on = 0 <= u < 0.6 and cvis
        o.hide_render = not on
        if on: o.location = top + V((0.01 * math.sin(k * 2 + u * 6), 0, 0.09 + 0.25 * u + 0.02 * k))
    # 放電：ボルトの先から、天井のあかり・カウンターへ
    bolts = [fm @ V((FRK_BOLT[0] * sx, 0, FRK_BOLT[1])) for sx in (-1, 1)]
    zp = HODEN <= tc < LED - 0.1 and fvis
    tgts = [V((1.4, 2.6, 2.7)), V((-0.3, 1.2, 2.7)), V((3.0, 2.9, 1.7)), V((0.6, 2.45, 1.0))]
    for j, segs in enumerate(ZAPS):
        pts = zigzag(bolts[j % 2], tgts[j], len(segs), int(tc * 12) * 7 + j, 0.25)
        for k, o in enumerate(segs):
            o.hide_render = not zp
            if zp: stretch(o, pts[k], pts[k + 1], 0.025, 0.025)
    sp = fvis and ((t < NANBON - 0.1) or (UAA <= tc < KAIRIKI) or zp) and (int(tc * 12) % 3 != 1 or zp)
    for j, segs in enumerate(SPARK):                                                  # ボルトの小さな火花
        sx = (-1, 1)[j]
        pts = zigzag(bolts[j], bolts[j] + V((0.12 * sx, 0.02, 0.1)) + (fm.to_3x3() @ V((0.03 * sx, 0, 0))), len(segs), int(tc * 12) * 5 + j, 0.04)
        for k, o in enumerate(segs):
            o.hide_render = not sp
            if sp: stretch(o, pts[k], pts[k + 1], 0.012, 0.012)
    # 怪力：たなから物が落ちる
    for o, p0, d0, spin in SNACKS:
        u = tc - (D1 + 0.05 + d0 * 0.6)
        on = D1 <= tc < LED - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # 次の客：ドアの外、カタカタゆれる骨だけの影
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    jit = 0.03 * math.sin((t - NEXT) * 30) if int(t * 8) % 2 else 0.0
    SKEL.matrix_world = Matrix.Translation(V((1.45, -5.5 + 0.12 * ramp(t, NEXT + 0.3, 2.0), 0))) @ rot_to(PY) @ Matrix.Rotation(jit, 4, "Y") @ Matrix.Diagonal((1.1, 1.1, 1.1, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        fk = zp and random.Random(int(tc * 12)).random() < 0.45                        # 放電：天井のあかりが、ちかちか
        for o, e0 in zip(CEIL, CEIL_E): o.data.energy = e0 * (0.12 if fk else 1.0)
        CANDL.location = top + V((0, -0.05, 0.12))
        CANDL.data.energy = (12 if fl else 0) + (18 if ld else 0)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.45, 0.35) if shot in ("uaa", "kairiki") else ((0.6, 0.8, 1.0) if shot == "hoden" else ((1.0, 0.82, 0.55) if shot in ("hits", "ko", "receipt", "tagline", "fire") else (0.75, 0.85, 1.0))); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (UAA, 0.8), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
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
