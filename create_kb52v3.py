"""
create_kb52.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第52話「扉は、閉めてください」（毛羽毛現）
  python create_kb52.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens] [--redo a-b]
  型C 接客一本（冷蔵庫の扉は、閉めてください）・L1（怪談のゾクッ＋人情）。第51話の予告＝毛羽毛現（全身、毛だらけの客／顔も足も、見えない／しめった場所が、すき）
  0.2秒：あけっぱなしの冷蔵庫の扉から、毛だらけのまるいものが、ころがり出る（毛のすきまに目）→「…ネコ？」→「扉、あけっぱなし 3分／毛が、ふえる!?」（ぼふっ）
  → レイ「…シン君、扉は、閉めてください」→「…しめっぽいの、すき…」→ 技：もふもふ（巨大化）・静電気（シンの髪が立つ・ばちっ）→ PINCH
  → レイ「…ホットの棚は、こちらです」（接客技㊱：追い出さずに、あたたかい所へ案内）→ ぱたん（扉）・ぽかぽか（ホットケース）・しゅるる（かわいて小さく）→ K.O.
  → 「…あったかい」→ レシート → 小さくなった毛の客が、シンの逆立った頭にぴょん（巣）→「…お客様、そこは、店員です」→ 答えのカード → 決め台詞
  → §19 F1：雷の光る夜、ドアの外に、しっぽの光る小さな獣の影＝雷獣。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb52_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB52v3" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb52_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB52
    LINES = [list(l) for l in KB52]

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


# ---- 冷蔵庫の扉（左の壁・5枚目）：あけっぱなし → HIT1 で、ぱたん
DOOR_Y = -3.5 + 0.43 + 4 * 0.857
for o in bpy.data.objects:
    if o.name.startswith(("fdoor", "fhandle")) and abs(o.location.y - DOOR_Y - (0.35 if o.name.startswith("fhandle") else 0.0)) < 0.2:
        o.hide_render = True; o.name = "hidden_" + o.name
bpy.ops.object.empty_add(location=(ST.X0 + 0.83, DOOR_Y - 0.42, 1.15)); HINGE = bpy.context.object; HINGE.name = "prop_hinge"
DOOR = ST.bx("prop_door", (0, 0, 0), (0.03, 0.84, 2.2), ST.cmat("doorm", (0.72, 0.86, 0.95), shade=(0.5, 0.62, 0.75), gloss=0.5), 0.0); DOOR.parent = HINGE; DOOR.location = (0, 0.42, 0)
o = ST.bx("prop_dhandle", (0, 0, 0), (0.03, 0.03, 0.5), ST.cmat("dhm", (0.66, 0.68, 0.7), gloss=0.3), 0.0); o.parent = HINGE; o.location = (0.03, 0.77, 0)
# ---- 毛羽毛現：毛のかたまり（半径1を scale で大きさ）。目は毛のすきま（root の子＝回さない）
HAIRM = ST.cmat("keuhair", (0.2, 0.18, 0.2), shade=(0.08, 0.07, 0.09))
bpy.ops.object.empty_add(location=(0, 0, 0)); FZ = bpy.context.object; FZ.name = "fz_root"
bpy.ops.object.empty_add(location=(0, 0, 0)); FZS = bpy.context.object; FZS.name = "fz_spin"; FZS.parent = FZ
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0, location=(0, 0, 0)); o = bpy.context.object; o.name = "fz_ball"; o.data.materials.append(HAIRM); o.parent = FZS
import random as _r
_rr = _r.Random(7)
for k in range(90):
    u = _rr.uniform(-1, 1); a_ = _rr.uniform(0, 2 * math.pi); d = V((math.sqrt(1 - u * u) * math.cos(a_), math.sqrt(1 - u * u) * math.sin(a_), u))
    if d.y < -0.55 and abs(d.z - 0.15) < 0.35 and abs(d.x) < 0.55: continue          # 目のまわりは、すきま
    bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=0.13, depth=_rr.uniform(0.55, 0.85), location=d * 1.18); o = bpy.context.object; o.name = "fz_hair%d" % k; o.data.materials.append(HAIRM); o.parent = FZS
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
EYEW = ST.cmat("keueyew", (0.97, 0.96, 0.9), shade=(0.8, 0.8, 0.78))
PUPB = ST.cmat("keupupb", (0.04, 0.03, 0.05))
PUPR = emit_mat("keupupr", (0.95, 0.03, 0.02), 2.0)
EYES, PUPS = [], []
for sx in (-0.3, 0.3):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.17, location=(sx, -0.9, 0.18)); e_ = bpy.context.object; e_.name = "fz_eye%d" % (sx > 0); e_.data.materials.append(EYEW); e_.parent = FZ; EYES.append(e_)
    for nm, m in (("b", PUPB), ("r", PUPR)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.085, location=(sx, -1.04, 0.18)); p_ = bpy.context.object; p_.name = "fz_pup%s%d" % (nm, sx > 0); p_.data.materials.append(m); p_.parent = FZ; PUPS.append((nm, p_))
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.13, location=(0, -0.95, -0.22)); MOUTH = bpy.context.object; MOUTH.name = "fz_mouth"; MOUTH.data.materials.append(PUPB); MOUTH.parent = FZ
# ---- シンの逆立った髪（静電気）：頭の上に、とがった毛
SPK = ST.cmat("spk", (0.42, 0.27, 0.16), shade=(0.24, 0.14, 0.08))
bpy.ops.object.empty_add(location=(0, 0, 0)); SPIKE = bpy.context.object; SPIKE.name = "prop_spike"
for k in range(28):
    a_ = 2 * math.pi * k / 28 * 3.0; el = 0.35 + 0.55 * ((k * 7) % 28) / 28
    d = V((math.cos(a_) * math.cos(el), math.sin(a_) * math.cos(el), math.sin(el)))
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.045, depth=0.3, location=d * 0.2); o = bpy.context.object; o.name = "prop_spk%d" % k; o.data.materials.append(SPK); o.parent = SPIKE
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
# ---- 静電気（ばちっ）：黄色いジグザグ
BOLTM = emit_mat("boltm", (1.0, 0.92, 0.3), 5.0)
BOLTS = [strip("prop_bolt%d" % k, BOLTM) for k in range(14)]
# ---- 冷気（扉から出る白いもや）
MISTM = emit_mat("mistm", (0.85, 0.93, 1.0), 0.6)
MISTS = []
for k in range(6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=5, radius=0.22, location=(0, 0, 0)); o = bpy.context.object; o.name = "prop_mist%d" % k; o.data.materials.append(MISTM); MISTS.append(o)
# ---- 次の客の予告（§19 F1）：雷の夜、ドアの外に、しっぽの光る小さな獣の影＝雷獣。顔は見せない
BEASTM = ST.cmat("beastm", (0.08, 0.08, 0.1))
bpy.ops.object.empty_add(location=(0, 0, 0)); BEAST = bpy.context.object; BEAST.name = "sk_beast"
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.3, location=(0, 0, 0.42)); o = bpy.context.object; o.name = "sk_body"; o.scale = (1.5, 0.8, 0.8); o.data.materials.append(BEASTM); o.parent = BEAST
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.2, location=(0.45, 0, 0.62)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(BEASTM); o.parent = BEAST
for ex in (-0.07, 0.07):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.06, depth=0.16, location=(0.48, ex, 0.82)); o = bpy.context.object; o.name = "sk_ear"; o.data.materials.append(BEASTM); o.parent = BEAST
for lx in (-0.28, 0.28):
    for ly in (-0.12, 0.12):
        o = ST.bx("sk_leg", (lx, ly, 0.16), (0.07, 0.07, 0.32), BEASTM, 0.0); o.parent = BEAST
GLOWM = emit_mat("sk_glowm", (1.0, 0.9, 0.3), 6.0)
TAIL = []
for k in range(5):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=5, radius=0.07 - k * 0.006, location=(-0.5 - k * 0.1, 0, 0.5 + k * 0.09)); o = bpy.context.object; o.name = "sk_glow%d" % k; o.data.materials.append(GLOWM); o.parent = BEAST; TAIL.append(o)
LIGHTN = [strip("sk_glowbolt%d" % k, GLOWM) for k in range(6)]
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -16.0, 3.0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object
o.name = "frglow"; o.scale = (30, 12, 1); FGLOWM = emit_mat("frglow", (0.55, 0.6, 0.8), 1.2); o.data.materials.append(FGLOWM); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "fz_"))]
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
     "prop_bolt", "prop_mist", "sk_glow", "outside_ground"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "sk_", "fz_")): return 0.004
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
F_C = V((1.4, 1.55, 0))                                       # レジの前で止まる
HOTTOP = V((3.05, 2.6, 1.475))                                # ホットケースの上
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5
WP = [(FUZZ1, (ST.X0 + 1.05, DOOR_Y + 0.1)), (0.9, (-2.6, 1.3)), (1.6, (-1.6, 1.7)), (2.4, (-0.7, 1.75)), (3.2, (0.2, 1.65)), (KEU1 - 0.3, (1.4, 1.55))]
def along(wp, t):
    if t <= wp[0][0]: return V(wp[0][1] + (0,)), None
    for (a, p), (b, q) in zip(wp, wp[1:]):
        if t < b:
            u = ease((t - a) / (b - a)) * 0.35 + 0.65 * (t - a) / (b - a); P, Q = V(p + (0,)), V(q + (0,)); return P.lerp(Q, u), (Q - P).normalized()
    return V(wp[-1][1] + (0,)), None
def fz_rad(t):
    r = 0.3
    r = lerp(r, 0.5, ramp(t, GROW, 0.25))                                               # ぼふっ
    r = lerp(r, 0.92, ramp(t, KAIRIKI, 0.5))                                            # もふもふ
    r = lerp(r, 0.38, ramp(t, HIT1 + 0.15, 0.5))                                        # ホットケースへ（かわきはじめ）
    r = lerp(r, 0.15, ramp(t, HIT3, 0.35))                                              # しゅるる
    return r * (1.0 + 0.03 * math.sin(t * 7))
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def rei_head(t): return head(rei_state(twos(t))[0])
def fz_pos(t):
    r = fz_rad(t)
    if t < HIT1 + 0.15:
        p, d = along(WP, t); return V((p.x, p.y, r)), d
    if t < HIT2:                                                                        # ぴょんとホットケースへ
        u = ramp(t, HIT1 + 0.15, HIT2 - HIT1 - 0.15); a = V((F_C.x, F_C.y, fz_rad(HIT1 + 0.15))); b = HOTTOP + V((0, 0, r))
        return a.lerp(b, u) + V((0, 0, 0.7 * math.sin(math.pi * u))), None
    if t < TANJOU: return HOTTOP + V((0, 0, r)), None
    sh = shin_head(t) + V((0, 0, 0.3))                                                  # シンの頭へ、ぴょん（逆立った毛の上）
    u = ramp(t, TANJOU, 0.45); return (HOTTOP + V((0, 0, r))).lerp(sh, u) + V((0, 0, 0.5 * math.sin(math.pi * u))), None
def fz_state(t):
    m_ = mouth("keu", t)
    if KAIRIKI - 0.1 <= t < D1 + 0.3 or HODEN - 0.1 <= t < D2 + 0.3: e = "scary"
    elif KEU1 - 0.2 <= t < KEU1 + 2.6: e = "scary"                                     # しめっぽいの、すき（ゾクッ）
    elif FUZZ1 <= t < SHIN1: e = "scary"
    elif HIT2 <= t < KO: e = "blink"
    elif t >= KO: e = "happy" if not (TANJOU <= t < TANJOU + 0.5) else "base"
    elif blink(t, 5): e = "blink"
    else: e = "base"
    return e, m_
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C)
    if D2 <= t < LED - 0.25: pn = "stagger"
    if LED - 0.2 <= t < HIT1 - 0.1: pn = "point"
    if HIT1 - 0.1 <= t < KO: pn = "hand"
    if t >= KO: look = flat(REI0, V((3.0, 2.6, 0)))
    if t >= OCHI - 0.2: look = flat(REI0, SHIN0)
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    look = flat(SHIN0, F_C); pn = "idle"
    if t < FUZZ1 + 0.3: look = flat(SHIN0, V((0.0, 4.0, 0)))
    if SHIN1 - 0.1 <= t < SHIN1 + 0.8: pn = "cover"
    if SHIN2 - 0.1 <= t < HODEN + 0.9: pn = "flail"
    if HIT2 <= t < RECEIPT: look = flat(SHIN0, V((3.05, 2.6, 0)))
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_cu(t, dist=0.9, up=0.02, down=0.08, lens=26, side=0.0):
    m = rei_state(twos(t))[0]; h = head(m); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * dist + sd * side + V((0, 0, up)), h + V((0, 0, -down)), lens
def shin_cu(t, dist=1.0, up=0.05, down=0.0, lens=26, side=0.0):
    m = shin_state(twos(t))[0]; h = head(m, 1.5); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * dist + sd * side + V((0, 0, up)), h + V((0, 0, -down)), lens
SPIKE_ON = SHIN2 - 0.05
def ochi_cam(t, k=0.42):
    """オチ：シンと頭の上の毛の客を、画面の右はしへ（まん中の上はレシート）"""
    m = shin_state(twos(t))[0]; h = head(m, 1.6); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * 1.5 + V((0, 0, 0.05)), h + sd * k + V((0, 0, 0.05)), 26

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((-2.8, 2.9, 1.1)), V((-2.95, 0.4, 0.4)), 28)                        # 通路の先から：あけっぱなしの冷蔵庫の扉
GROW_CAM = (V((0.55, 2.95, 1.55)), V((-0.9, 1.6, 0.45)), 24)                         # レジの中から：ころがってくる毛のかたまり
FACE_CAM = (V((1.3, -0.75, 0.95)), V((1.4, 1.55, 0.75)), 26)                         # 客側から：レジの前の毛の客（目）
BIG_CAM = (V((1.3, -1.6, 1.3)), V((1.4, 1.55, 1.05)), 22)                            # もふもふ（巨大化）
BOLT_CAM = (V((3.2, -0.7, 1.5)), V((2.0, 2.4, 1.2)), 20)                          # 横から：静電気（毛の客 → シン）
DOOR_CAM = (V((-2.8, 2.3, 1.45)), V((-3.15, 0.0, 1.0)), 24)                        # ぱたん（冷蔵庫の扉）
HOT_CAM = (V((2.35, 1.15, 1.6)), V((3.0, 2.65, 1.5)), 26)                            # ホットケースの上
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)
NEXT_CAM = (V((1.5, -2.6, 1.2)), V((1.5, -9.0, 1.0)), 24)
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if not CAMO and t < 0.35:   # v3（2027-01-02 本人指示）：0秒は顔の寄り（シン）
        return shin_cu(t, 0.62, 0.0, 0.04, 28) + ("open",)
    if t < SHIN1 - 0.05: return OPEN_CAM + ("open",)
    if t < PROB - 0.05: return shin_cu(t, 0.95, 0.03, 0.02) + ("shin1",)
    if t < REI1 - 0.1: return GROW_CAM + ("grow",)
    if t < KEU1 - 0.1: return rei_cu(t, 0.9, 0.02, 0.06) + ("rei1",)
    if t < FIGHT0 - 0.35: return FACE_CAM + ("face",)   # （POV は客の背中しか見えないため戻す。レジの手元の POV は grow・hot のカット）
    if t < SHIN2 - 0.1: return BIG_CAM + ("kairiki",)
    if t < HODEN - 0.05: return shin_cu(t, 1.05, 0.12, -0.05) + ("shin2",)
    if t < LED - 0.1: return BOLT_CAM + ("bolt",)
    if t < HIT1 - 0.15: return rei_cu(t, 0.9, -0.02, 0.12) + ("led",)
    if t < HIT2 - 0.15: return DOOR_CAM + ("door",)
    if t < RECEIPT - 0.1: return HOT_CAM + ("hot",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1: return ochi_cam(t) + ("ochi",)   # 見上げて、頭と毛の客を画面の下半分へ（上のレシートと重ねない）
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); return rei_cu(t, lerp(1.25, 1.1, u), -0.1, 0.06, 26, 0.22) + ("tagline",)
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(FUZZ1, 0.006, 0.3), (GROW, 0.012, 0.3), (D1, 0.015, 0.5), (D2, 0.018, 0.5), (HIT1, 0.006, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.004, 0.3), (KO, 0.01, 0.4)]
HITS = [(a_, g_ * 2.5, d_) for a_, g_, d_ in HITS]   # v3：揺れを強く
SNAP = [a_ for a_, g_, d_ in HITS if g_ >= 0.02]
STOPS = SNAP
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
_last_hair = [None]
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
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc); svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose in ("flail", "cover"): se = "shock" if mouth("shin", t) else "shockc"
    elif TANJOU + 0.4 <= tc < TAG: se = "shockc"
    elif talking("shin", t): se = "shock" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # シンの逆立った髪
    son = svis and tc >= SPIKE_ON; hide_tree(SPIKE, not son)
    if son:
        s_ = ramp(tc, SPIKE_ON, 0.2) * (1.0 + (0.25 if HODEN <= tc < D2 + 0.3 else 0.0))
        SPIKE.matrix_world = Matrix.Translation(shin_head(tc) + V((0, 0, -0.02))) @ sm.to_3x3().to_4x4() @ Matrix.Diagonal((s_ + 1e-3, s_ + 1e-3, s_ + 1e-3, 1))
    # 冷蔵庫の扉
    ang = -math.radians(95) * (1.0 - ramp(tc, HIT1 - 0.05, 0.2))
    HINGE.rotation_euler = (0, 0, ang)
    dopen = tc < HIT1 + 0.1
    for k, o in enumerate(MISTS):
        on = dopen and t < NEXT - 0.05; o.hide_render = not on
        if on:
            ph = (tc * 0.5 + k / 6.0) % 1.0; o.location = (ST.X0 + 1.0 + ph * 0.9, DOOR_Y + 0.15 * math.sin(k * 2.1), 0.15 + 0.1 * k % 0.5)
            s_ = 0.6 + ph * 1.2; o.scale = (s_, s_, s_ * 0.5)
    # 毛羽毛現
    r = fz_rad(tc); p, d = fz_pos(tc)
    fvis = FUZZ1 - 0.05 <= tc < NEXT - 0.05 and shot != "led"   # レイのアップ：うしろの大きな毛がカメラにかからないよう消す（hold の確認で直し）
    dv = cp - p; dv.z = 0
    yaw = math.atan2(dv.x, -dv.y) if dv.length > 1e-4 else 0.0
    FZ.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((r, r, r, 1))
    FZS.rotation_euler = (-tc * 4.0 if d is not None else 0.0, 0, tc * (0.3 if d is None else 0.0))
    hide_tree(FZ, not fvis)
    if fvis:
        e, m_ = fz_state(tc)
        ez = {"blink": 0.12, "happy": 0.3, "scary": 1.15}.get(e, 1.0)
        for o in EYES: o.scale = (1.0 if e != "scary" else 1.2, 1.0, ez)
        for nm, o in PUPS: o.hide_render = (nm == "r") != (e == "scary") or e in ("blink", "happy")
        MOUTH.hide_render = not m_; MOUTH.scale = (1.0, 0.4, 0.6 if m_ else 0.1)
    hc = (0.2, 0.18, 0.2) if tc < HIT2 else ((0.88, 0.8, 0.7) if tc >= HIT3 else (0.5, 0.45, 0.45))   # かわくと、ふわふわの明るい毛
    if _last_hair[0] != hc: AN.set_spec(HAIRM, base=hc, shade=tuple(c * 0.45 for c in hc)); _last_hair[0] = hc
    # 静電気（ばちっ）
    bon = HODEN <= tc < D2 + 0.4 or (D1 - 0.3 <= tc < D1 + 0.1)
    a_ = p + V((0, 0, r * 0.6)); b_ = shin_head(tc) + V((0, 0, 0.1))
    rr_ = random.Random(int(tc * 24))
    pts = [a_.lerp(b_, k / 7) + (V((rr_.uniform(-1, 1), rr_.uniform(-1, 1), rr_.uniform(-1, 1))) * 0.12 if 0 < k < 7 else V((0, 0, 0))) for k in range(8)]
    c_ = p + V((0, 0, r * 0.6)); d_ = head(rm) + V((0, 0, 0.1))
    pts2 = [c_.lerp(d_, k / 7) + (V((rr_.uniform(-1, 1), rr_.uniform(-1, 1), rr_.uniform(-1, 1))) * 0.12 if 0 < k < 7 else V((0, 0, 0))) for k in range(8)]
    for k, o in enumerate(BOLTS):
        on = bon and (k < 7 or tc >= HODEN); o.hide_render = not on
        if on:
            P = pts if k < 7 else pts2; j = k % 7; stretch(o, P[j], P[j + 1], 0.05, 0.02)
    # 次の客：雷獣（ドアの外・しっぽが光る）＋稲光
    nb = t >= NEXT - 0.05
    BEAST.location = V((1.2, -7.0, 0.0)); BEAST.rotation_euler = (0, 0, math.radians(200)); hide_tree(BEAST, not nb)
    flash = nb and ((t - NEXT) % 1.3) < 0.12
    for o in TAIL: o.hide_render = not nb
    lp = [V((2.6 + (0.4 if k % 2 else -0.2) * (1 if k < 3 else -0.6), -12.0, 7.0 - k * 1.15)) for k in range(7)]
    for k, o in enumerate(LIGHTN):
        o.hide_render = not flash
        if flash: stretch(o, lp[k], lp[k + 1], 0.12, 0.05)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        dim = 0.45 if (t < REI1 - 0.1 or KEU1 - 0.1 <= t < FIGHT0 - 0.35) else 0.7 if (HODEN <= t < LED - 0.1) else 1.0   # 怪談の間は暗く（緩急）
        for o in CEIL: o.data.energy = 62 * dim; o.data.color = (0.72, 0.95, 0.93)   # v3：青緑の店内
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = (600 if flash else 50) if nb else 0; DOORL.location = (1.5, -6.6, 2.2); DOORL.data.color = (0.85, 0.88, 1.0)
        CANDL.data.energy = 120 if dopen else (60 if HIT2 <= tc < TANJOU else 0)
        CANDL.data.color = (0.6, 0.8, 1.0) if dopen else (1.0, 0.62, 0.3)
        if CANDL.data.energy == 0:   # v3：扉の光がないときは、暖色のレジ
            CANDL.data.energy = 55; CANDL.data.color = (1.0, 0.66, 0.35); CANDL.location = V((1.5, 2.9, 1.9))
        CANDL.location = V((ST.X0 + 1.0, DOOR_Y, 1.2)) if dopen else HOTTOP + V((0, -0.3, 0.4))
        if not dopen and not (HIT2 <= tc < TANJOU): CANDL.location = V((1.5, 2.9, 1.9))   # v3：暖色のレジ
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.55, 0.75, 1.0) if shot in ("open", "grow", "face", "kairiki", "bolt") else (1.0, 0.7, 0.4) if shot in ("hot", "ochi") else (1.0, 0.82, 0.55)
        RIM.data.energy =  1.3 * 220 if shot in ("open", "face", "kairiki") else 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot


IMPS = [(FUZZ1, 0.5), (GROW, 0.5), (D1, 0.6), (D2, 0.6), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.5), (KO, 0.6), (TANJOU + 0.45, 0.5), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, SHIN1), (KEU1, FIGHT0 - 0.35), (OCHI, TAG), (TAG, NEXT)]
SPEED = [(PROB, REI1), (KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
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

