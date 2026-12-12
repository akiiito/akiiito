"""
create_kb30.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第30話「ご一緒に、いかがですか」（吸血鬼）
  python create_kb30.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens] [--remirror]
  型A バトル一本・L0。第29話の予告＝吸血鬼。レジの前の客が、防犯ミラーに映らない（シンだけが映る。レイも映らない＝隠れた異常）
  → 「にんにく、抜きで」→「ただいま、にんにくフェア中です」→ 技：こうもり分身・かみつき → PINCH
  → レイ「ご一緒に、いかがですか」（接客技⑮）：にんにく増量・ガーリックトースト・試食 → K.O.（小さなこうもりになる）
  → 「きょうは、かえる」→ レシート（鏡：異常なし）→ シン「レイさん、にんにく平気なんですね」→ 決め台詞（§19 C3）
  → §19 F1：おかし売り場の奥に、おかっぱ頭の小さな影。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb30_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB30" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb30_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB30
    LINES = [list(l) for l in KB30]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},  # かみつかれて、よろける
    "offer": {"R": ((-0.15, 0.26, 1.15), (-0.04, 0.46, 1.25)), "L": ((0.15, 0.26, 1.15), (0.04, 0.46, 1.25))},     # にんにく・トースト・試食を、さし出す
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

# ---- 吸血鬼：黒いマント・青白い顔・黒髪・高いえり。ローカル原点＝足もと、+Y が顔。背はレイと同じくらい
CAPEM = ST.cmat("capem", (0.08, 0.06, 0.1), shade=(0.03, 0.02, 0.05))
LINM = ST.cmat("capelin", (0.62, 0.06, 0.1), shade=(0.36, 0.02, 0.05))
SKINV = ST.cmat("vampskin", (0.86, 0.86, 0.9), shade=(0.62, 0.62, 0.72), rim=0.3)
HAIRV = ST.cmat("vamphair", (0.07, 0.07, 0.1), shade=(0.03, 0.03, 0.05))
SHIRTM = ST.cmat("vampshirt", (0.96, 0.96, 0.98), shade=(0.72, 0.72, 0.8))
bpy.ops.object.empty_add(location=(0, 0, 0)); VAMPO = bpy.context.object; VAMPO.name = "vamp_root"
def vpart(o, m, nm):
    o.name = nm; o.data.materials.append(m); o.parent = VAMPO; return o
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.4, radius2=0.15, depth=1.3, location=(0, -0.02, 0.65))
CAPE = vpart(bpy.context.object, CAPEM, "vamp_cape")
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.385, radius2=0.14, depth=1.28, location=(0, -0.01, 0.65))
CAPEIN = vpart(bpy.context.object, LINM, "vamp_capein"); CAPEIN.scale = (1.0, 1.06, 1.0)        # 前のすきまに見える、赤い裏地
ST.bx("vamp_shirt", (0, 0.19, 1.1), (0.1, 0.03, 0.34), SHIRTM, 0.01).parent = VAMPO
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.055, depth=0.14, location=(0, 0, 1.33)); vpart(bpy.context.object, SKINV, "vamp_neck")
ST.bx("vamp_tie", (0, 0.212, 1.25), (0.07, 0.02, 0.04), LINM, 0.008).parent = VAMPO
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.15, location=(0, 0, 1.52)); o = vpart(bpy.context.object, SKINV, "vamp_head"); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.158, location=(0, -0.025, 1.575)); o = vpart(bpy.context.object, HAIRV, "vamp_hair"); o.scale = (1.0, 1.0, 0.78); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.05, radius2=0.0, depth=0.09, location=(0, 0.135, 1.62)); o = vpart(bpy.context.object, HAIRV, "vamp_peak"); o.rotation_euler = (math.radians(180), 0, math.radians(45)); o.scale = (1, 0.5, 1)
for sx in (-1, 1):                                                       # 高いえり（うしろに立つ）
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.085, radius2=0.0, depth=0.3, location=(0.13 * sx, -0.07, 1.42)); o = vpart(bpy.context.object, LINM, "vamp_collar")
    o.rotation_euler = (math.radians(-12), math.radians(-18 * sx), 0); o.scale = (1, 0.3, 1)
VEYE, _ = decal_plane("vamp_eyedecal", A("vamp_eye_base.png"))
VMOUTH, _ = decal_plane("vamp_mouthdecal", A("vamp_mouth_close.png"))
# ---- こうもり（技1：分身）：黒い玉＋つばさ2枚＋赤い目
BATM = ST.cmat("batm", (0.1, 0.08, 0.13), shade=(0.04, 0.03, 0.06))
BEYEM = emit_mat("beyem", (1.0, 0.1, 0.08), 5.0)
def make_bat(nm, s):
    bpy.ops.object.empty_add(location=(0, 0, 0)); r_ = bpy.context.object; r_.name = nm
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.05 * s, location=(0, 0, 0)); b = bpy.context.object; b.name = nm + "_body"; b.data.materials.append(BATM); b.parent = r_; b.scale = (1, 0.9, 1.1)
    wings = []
    for sx in (-1, 1):
        bpy.ops.object.empty_add(location=(0.03 * s * sx, 0, 0.01 * s)); h = bpy.context.object; h.name = nm + "_hinge"; h.parent = r_
        w = ST.bx(nm + "_wing", (0.075 * s * sx, 0, 0), (0.15 * s, 0.07 * s, 0.006), BATM, 0.0); w.parent = h; wings.append((h, sx))
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.02 * s, radius2=0, depth=0.04 * s, location=(0.025 * s * sx, 0, 0.055 * s)); e = bpy.context.object; e.name = nm + "_earb"; e.data.materials.append(BATM); e.parent = r_
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.009 * s, location=(0.018 * s * sx, 0.044 * s, 0.012 * s)); e = bpy.context.object; e.name = nm + "_beye"; e.data.materials.append(BEYEM); e.parent = r_
    return r_, wings
BATS = []
rnd = random.Random(30)
for k in range(12):
    r_, w = make_bat("bat%d" % k, rnd.uniform(1.0, 1.5)); BATS.append((r_, w, rnd.uniform(0, 6.28), rnd.uniform(0.7, 1.2), rnd.uniform(-1, 1), rnd.uniform(0, 0.5)))
KBAT, KBAT_W = make_bat("kobat", 2.6)                                         # K.O. のあとの小さなこうもり（顔つき）
for o in list(KBAT.children):
    if o.name.endswith("_beye"): bpy.data.objects.remove(o, do_unlink=True)
KBFACE, _ = decal_plane("kobat_face", A("vamp_eye_dizzy.png"))
PUFFM = ST.cmat("puffm", (0.95, 0.95, 0.98), shade=(0.8, 0.8, 0.86))
PUFF = []
for k in range(7):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.16, location=(0, 0, 0)); o = bpy.context.object; o.name = "prop_puff%d" % k; o.data.materials.append(PUFFM)
    PUFF.append((o, V((math.cos(k * 0.9) * 0.22, math.sin(k * 1.7) * 0.12, 0.6 + 0.16 * k))))
# ---- 小物：にんにく・ガーリックトーストの箱・試食トレイ（文字なし）
GARM = ST.cmat("garlicm", (0.97, 0.95, 0.9), shade=(0.8, 0.76, 0.72))
bpy.ops.object.empty_add(location=(0, 0, 0)); GARLIC = bpy.context.object; GARLIC.name = "prop_garlic"
for k in range(6):
    a_ = k * math.pi / 3
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.045, location=(0.03 * math.cos(a_), 0.03 * math.sin(a_), 0)); o = bpy.context.object; o.name = "prop_garlic_c"; o.data.materials.append(GARM); o.scale = (1, 1, 1.15); o.parent = GARLIC
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.03, radius2=0.004, depth=0.07, location=(0, 0, 0.07)); o = bpy.context.object; o.name = "prop_garlic_t"; o.data.materials.append(GARM); o.parent = GARLIC
TOAST = ST.bx("prop_toastbox", (0, 0, 0), (0.2, 0.06, 0.14), ST.cmat("toastbox", (0.96, 0.72, 0.28), shade=(0.7, 0.45, 0.15)), 0.01)
TOASTW = ST.bx("prop_toastwin", (0, 0, 0), (0.12, 0.004, 0.07), ST.cmat("toastwin", (0.88, 0.62, 0.3), shade=(0.6, 0.36, 0.14)), 0.0)
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.02), ST.cmat("traym", (0.96, 0.96, 0.96), shade=(0.78, 0.78, 0.82)), 0.005)
CUBES = []
for k in range(6):
    o = ST.bx("prop_cube%d" % k, (0, 0, 0), (0.035, 0.035, 0.03), ST.cmat("cubem", (0.92, 0.7, 0.35), shade=(0.66, 0.44, 0.18)), 0.005); CUBES.append((o, V((-0.07 + 0.07 * (k % 3), -0.035 + 0.07 * (k // 3), 0.025))))
# ---- 防犯ミラー（レジのうしろ、たなの上）。映る絵は前もって1回だけ描く（レイと吸血鬼とこうもりは映らない）
MIR_P = V((2.25, 4.22, 2.49)); MIR_N = V((0, -1, -0.42)).normalized(); MIR_R = 0.3
MIRF = ST.cmat("mirframe", (0.3, 0.3, 0.33), shade=(0.15, 0.15, 0.17), gloss=0.5)
bpy.ops.mesh.primitive_torus_add(major_radius=MIR_R + 0.015, minor_radius=0.022, location=tuple(MIR_P)); MRING = bpy.context.object; MRING.name = "mir_ring"; MRING.data.materials.append(MIRF)
MRING.rotation_euler = MIR_N.to_track_quat("Z", "Y").to_euler()
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=MIR_R, location=tuple(MIR_P - MIR_N * 0.075)); MBACK = bpy.context.object; MBACK.name = "mir_back"; MBACK.data.materials.append(MIRF)
MBACK.scale = (1, 1, 0.25); MBACK.rotation_euler = MRING.rotation_euler
ST.bx("mir_arm", tuple(MIR_P + V((0, 0.2, 0.08))), (0.04, 0.32, 0.04), MIRF)
MIR_PNG = A("kb30_mirror.png")
MIRROR = None
# ---- 次の客の影（§19 F1）：おかし売り場の奥、おかっぱ頭の小さな影
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); ZASHI = bpy.context.object; ZASHI.name = "zashi_root"
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.2, radius2=0.1, depth=0.55, location=(0, 0, 0.275)); o = bpy.context.object; o.name = "zashi_body"; o.data.materials.append(SILM); o.parent = ZASHI
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.14, location=(0, 0, 0.7)); o = bpy.context.object; o.name = "zashi_head"; o.data.materials.append(SILM); o.parent = ZASHI
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.16, depth=0.17, location=(0, -0.01, 0.7)); o = bpy.context.object; o.name = "zashi_okappa"; o.data.materials.append(SILM); o.parent = ZASHI   # おかっぱ（まっすぐ切りそろえた髪）
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.16, location=(0, -0.01, 0.76)); o = bpy.context.object; o.name = "zashi_top"; o.data.materials.append(SILM); o.parent = ZASHI; o.scale = (1, 1, 0.8)
ZEYEM = emit_mat("zeyem", (1.0, 0.95, 0.85), 3.0)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.014, location=(0.045 * sx, 0.137, 0.66)); o = bpy.context.object; o.name = "zashi_eye"; o.data.materials.append(ZEYEM); o.parent = ZASHI
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "vamp", "bat", "kobat", "mir_", "zashi"))]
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "vamp_eyedecal", "vamp_mouthdecal", "kobat_face", "mir_glass", "zashi_eye"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "vamp", "bat", "kobat", "mir_", "zashi")): return 0.004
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
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
VAMP_C = V((1.72, 1.55, 0))                                  # レジの前
VAMP_BITE = V((1.66, 1.98, 0))                               # カウンターに身をのりだす
KBAT_P = V((2.15, 2.5, 1.2))                                 # K.O. のあと：カウンターの上の小さなこうもり
SWARM_C = V((1.9, 2.55, 1.55))                               # こうもりが群れる所（レイとシンのあたり）
def vamp_state(t):
    """(行列, 見えるか, 目, 口, 縮み)"""
    p = VAMP_C.copy(); pitch = 0.0; eye = "blink" if blink(t, 2) else "base"; mo = "close"; sx = 1.0; sc_ = 1.0
    look = flat(VAMP_C, REI0)
    if talking("vamp", t): mo = "open" if mouth("vamp", t) else "close"
    if FAIR + 0.6 <= t < NANDA: eye = "shock"
    if NANDA <= t < GOISSHO: eye = "angry"
    if NANDA <= t < KAMI: sx = 1.0 + 0.18 * ramp(t, NANDA + 0.2, 0.3) + 0.12 * ramp(t, KOMORI, 0.3) * (1 - ramp(t, KOMORI + 1.2, 0.5))   # マントがひろがる
    if KAMI <= t < GOISSHO:                                               # かみつき：のりだして、レイの首へ
        u = ramp(t, KAMI, 0.45) * (1 - ramp(t, KAMI + 1.7, 0.4)); p = VAMP_C.lerp(VAMP_BITE, u); pitch = math.radians(24) * u
        if u > 0.5: mo = "open"
    if GOISSHO <= t < HIT1: eye = "base"; mo = "close"
    if t >= HIT1:                                                         # にんにくで、のけぞる
        n = sum(1 for h in (HIT1, HIT2, HIT3) if t >= h)
        last = max(h for h in (HIT1, HIT2, HIT3) if t >= h)
        pitch = -math.radians(10 + 5 * n) * (0.6 + 0.4 * (1 - ramp(t, last, 0.3))); p = VAMP_C + NY * 0.06 * n
        eye = "shock"; mo = "grit"
    if t >= KO: eye = "dizzy"; mo = "open"; sc_ = 1.0 - ramp(t, KO + 0.15, 0.3)
    m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(pitch, 4, "X") @ Matrix.Diagonal((sx * sc_, sc_, sc_, 1))
    return m, t < KO + 0.45, eye, mo
def rei_state(t):
    pn = "idle"; look = flat(REI0, VAMP_C)
    if KAMI + 0.5 <= t < GOISSHO - 0.4: pn = "stagger"
    if GOISSHO - 0.1 <= t < KO + 0.5: pn = "offer"
    if HEIKI <= t < TAG: look = flat(REI0, VAMP_C)                          # 答えない（前を向いたまま）
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    look = flat(SHIN0, VAMP_C)
    fl = (IRI - 0.1 <= t < IRI + 1.7) or (DARAKE - 0.1 <= t < DARAKE + 1.6)
    if KAERU <= t < RECEIPT: look = flat(SHIN0, KBAT_P)
    if HEIKI - 0.2 <= t < TAG: look = flat(SHIN0, REI0)
    pn = "flail" if fl else "idle"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def bat_pos(k, t):
    _, _, ph, sp, yo, d0 = BATS[k]
    t0 = KOMORI + 0.1 + d0 * 0.6
    if t < t0 or t >= KAMI - 0.15: return None
    u = ramp(t, t0, 0.5); a = ph + (t - t0) * 3.2 * sp
    sc0 = SWARM_C.lerp(V((2.45, 2.65, 1.6)), ramp(t, DARAKE - 0.3, 0.4))
    orbit = sc0 + V((0.95 * math.cos(a), 0.45 * math.sin(a) + 0.15 * yo, 0.3 * math.sin(a * 1.7 + ph) + 0.1 * yo))
    src = VAMP_C + V((0, 0.2, 1.2))
    p = src.lerp(orbit, u)
    if t >= KAMI - 0.6: p = p.lerp(src, ramp(t, KAMI - 0.6, 0.45))
    d = V((-math.sin(a), math.cos(a) * 0.5, 0)).normalized()
    return p, d
def kbat_state(t):
    if t < KO + 0.3 or t >= RECEIPT - 0.1: return None
    p = KBAT_P + V((0, 0, 0.03 * math.sin(t * 7)))
    if t >= SAIKYO + 0.2:                                                    # とんで、帰る（ドアの方へ）
        u = ramp(t, SAIKYO + 0.2, 1.6); p = p.lerp(V((1.5, -4.5, 2.0)), u)
    return p, flat(KBAT_P, V((1.6, 0.5, 0)))
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def vamp_head(t): return vamp_state(twos(t))[0] @ V((0, 0, 1.47))

def plane_at(o, p, n, w, h, up0=None):
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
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
OPEN_CAM = (V((-0.35, 0.0, 1.75)), V((1.95, 3.35, 1.85)), 26)                     # 客側から：吸血鬼の背中・レイとシン・上の防犯ミラー
SIDE_CAM = (V((-1.45, 2.35, 1.85)), V((1.85, 2.4, 1.5)), 22)                    # 横から：こうもりの群れ・のけぞり
KAMI_CAM = (V((-1.2, 2.6, 1.75)), V((1.65, 2.55, 1.5)), 24)                      # 横から：のりだして、レイの首へ
KBAT_CAM = (V((2.05, 1.55, 1.3)), V((2.15, 2.5, 1.18)), 30)                     # カウンターの上の小さなこうもり
REC_CAM = (V((1.95, 0.35, 1.55)), V((2.05, 3.4, 1.8)), 24)                      # 客側から：レイとシン、防犯ミラー
NEXT_CAM = (V((-1.55, 1.7, 1.3)), V((-1.55, -3.4, 0.85)), 26)                   # おかし売り場の通路の奥
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < IRA - 0.1: return OPEN_CAM + ("open",)
    if t < NUKI - 0.1:
        c = CU(rei_head(t), flat(REI0, VAMP_C), 1.15, 0.1, -0.05, 26); return c[0], c[1] + V((0, 0, 0.12)), c[2], "ira"
    if t < FAIR - 0.1:
        c = CU(vamp_head(t), flat(VAMP_C, REI0), 1.0, -0.1, -0.03, 28); return c[0], c[1], c[2], "nuki"
    if t < NANDA - 0.1:
        c = CU(rei_head(t), flat(REI0, VAMP_C), 1.05, -0.08, -0.05, 28); return c[0], c[1] + V((0, 0, 0.1)), c[2], "fair"
    if t < KOMORI - 0.1:
        c = CU(vamp_head(t), flat(VAMP_C, REI0), 0.9, 0.08, -0.05, 28); return c[0], c[1], c[2], "nanda"
    if t < DARAKE - 0.1: return SIDE_CAM + ("komori",)
    if t < KAMI - 0.1:
        c = CU(shin_head(t), flat(SHIN0, VAMP_C), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "darake"
    if t < GOISSHO - 0.1: return KAMI_CAM + ("kami",)
    if t < HIT1 - 0.1:
        c = CU(rei_head(t), flat(REI0, VAMP_C), 1.1, 0.0, 0.0, 26); return c[0], c[1] + V((0, 0, -0.1)), c[2], "goissho"
    if t < KAERU - 0.1: return SIDE_CAM + ("hits",)
    if t < SAIKYO - 0.1: return KBAT_CAM + ("kaeru",)
    if t < RECEIPT - 0.1:
        c = CU(shin_head(t), flat(SHIN0, VAMP_C), 0.95, -0.1, -0.03, 28); return c[0], c[1], c[2], "saikyo"
    if t < HEIKI - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN0, V((1.2, 2.4, 0))), 0.95, 0.0, -0.03, 28); return c[0], c[1], c[2], "heiki"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.18, -1.05, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, 0.32)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
D1 = KOMORI + 0.7; D2 = KAMI + 0.5
HITS = [(NANDA + 0.2, 0.01, 0.3), (D1, 0.015, 0.4), (D2, 0.02, 0.5), (HIT1, 0.012, 0.3), (HIT2, 0.012, 0.3), (HIT3, 0.015, 0.3), (KO, 0.02, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

def set_img(o, name):
    face_node(o.data.materials[0]).image = bpy.data.images.load(A(name), check_existing=True)

# ================================================================ 1コマ
def place(t, mirror_pass=False):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05 and not mirror_pass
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
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 吸血鬼
    vm, vvis, veye, vmo = vamp_state(tc)
    vvis = vvis and t < NEXT - 0.05 and not mirror_pass
    VAMPO.matrix_world = vm
    for o in VAMPO.children:
        if o.type == "MESH": o.hide_render = not vvis
    VEYE.hide_render = VMOUTH.hide_render = not vvis
    if vvis:
        fwd = (vm.to_3x3() @ PY).normalized(); up = (vm.to_3x3() @ PZ).normalized()
        plane_at(VEYE, vm @ V((0, 0.153, 1.54)), fwd, 0.21, 0.105, up); set_img(VEYE, "vamp_eye_%s.png" % veye)
        plane_at(VMOUTH, vm @ V((0, 0.14, 1.45)), fwd, 0.13, 0.13, up); set_img(VMOUTH, "vamp_mouth_%s.png" % vmo)
    # こうもりの群れ
    for k, (r_, wings, ph, sp, yo, d0) in enumerate(BATS):
        bp = None if mirror_pass else bat_pos(k, t)
        for o in r_.children_recursive:
            if o.type == "MESH": o.hide_render = bp is None
        if bp:
            r_.matrix_world = Matrix.Translation(bp[0]) @ rot_to(bp[1])
            for h, sx in wings: h.rotation_euler = (0, math.radians(50) * sx * math.sin(t * 38 + ph), 0)
    # K.O. のあと：小さなこうもり（顔つき）と、けむり
    kb = None if mirror_pass else kbat_state(t)
    for o in KBAT.children_recursive:
        if o.type == "MESH" and not o.name.endswith("_beye"): o.hide_render = kb is None
    KBFACE.hide_render = kb is None
    if kb:
        KBAT.matrix_world = Matrix.Translation(kb[0]) @ rot_to(kb[1])
        for h, sx in KBAT_W: h.rotation_euler = (0, math.radians(45) * sx * math.sin(t * 30), 0)
        fwd = rot_to(kb[1]).to_3x3() @ PY
        plane_at(KBFACE, kb[0] + fwd * 0.14 + V((0, 0, 0.015)), fwd, 0.17, 0.085)
        set_img(KBFACE, "vamp_eye_%s.png" % ("dizzy" if t < KAERU + 0.4 else ("blink" if blink(t, 4) else "base")))
    for k, (o, off) in enumerate(PUFF):
        u = (t - KO - 0.1) / 0.6
        on = 0 <= u < 1 and not mirror_pass
        o.hide_render = not on
        if on:
            s_ = math.sin(math.pi * u) * (0.8 + 0.1 * k)
            o.location = VAMP_C + off + V((0, 0, 0.25 * u)); o.scale = (s_, s_, s_)
    # 小物：にんにく → ガーリックトースト → 試食
    def hold(o, on, m):
        for x in [o] + list(o.children):
            if x.type == "MESH": x.hide_render = not on
        if on: o.matrix_world = m
    hand = rm @ Matrix.Translation(V((0, 0.5, 1.27)))
    reach = lambda a: rm @ Matrix.Translation(V((0, 0.5 + 0.18 * (1 - ramp(tc, a + 0.2, 0.3)) * ramp(tc, a, 0.12), 1.27)))
    g_on = rvis and HIT1 - 0.05 <= tc < HIT2 - 0.05
    hold(GARLIC, g_on, reach(HIT1) @ Matrix.Translation(V((0, 0, 0.02))))
    tb_on = rvis and (GOISSHO - 0.1 <= tc < HIT1 - 0.05 or HIT2 - 0.05 <= tc < HIT3 - 0.05)
    hold(TOAST, tb_on, (reach(HIT2) if tc >= HIT1 else rm @ Matrix.Translation(V((0, 0.42, 1.08)))) @ Matrix.Translation(V((0, 0, 0.04))))
    TOASTW.hide_render = not tb_on
    if tb_on: TOASTW.matrix_world = TOAST.matrix_world @ Matrix.Translation(V((0, 0.032, 0.0)))
    tr_on = rvis and HIT3 - 0.05 <= tc < KO + 0.5
    hold(TRAY, tr_on, reach(HIT3))
    for o, off in CUBES:
        o.hide_render = not tr_on
        if tr_on: o.matrix_world = TRAY.matrix_world @ Matrix.Translation(off)
    # 次の客：おかっぱの影
    nb = t >= NEXT - 0.05 and not mirror_pass
    for o in ZASHI.children: o.hide_render = not nb
    ZASHI.matrix_world = Matrix.Translation(V((-1.55 - 0.12 * ramp(t, NEXT + 0.6, 1.0), -2.95, 0))) @ rot_to(PY)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if MIRROR: MIRROR.hide_render = mirror_pass
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.75, 0.85, 1.0) if shot != "next" else (1.0, 0.8, 0.6); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

# ================================================================ 防犯ミラーの絵（1回だけ描く。レイ・吸血鬼・こうもりは映らない）
def render_mirror():
    import numpy as np
    place(IRA, mirror_pass=True)
    for o in (MRING, MBACK): o.hide_render = True
    eye = MIR_P - MIR_N * 0.05
    aim(cam, eye, eye + V((0, -1, -0.55)).normalized()); cam.data.lens = 13
    rx, ry = sc.render.resolution_x, sc.render.resolution_y; pc = sc.render.resolution_percentage
    sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.resolution_percentage = 100
    tmp = MIR_PNG.replace(".png", "_raw.png"); sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, pc
    for o in (MRING, MBACK): o.hide_render = False
    im = bpy.data.images.load(tmp); a = np.array(im.pixels[:], dtype=np.float32).reshape(512, 512, 4)
    a = a[:, ::-1, :].copy()                                                  # 鏡なので左右が逆
    yy, xx = np.mgrid[0:512, 0:512]; r = np.sqrt((xx - 255.5) ** 2 + (yy - 255.5) ** 2) / 256.0
    a[..., :3] = a[..., :3] * (0.92 - 0.25 * r[..., None] ** 2) + np.array([0.03, 0.05, 0.08]) * r[..., None]   # 少し暗く、ふちは青く
    hl = np.exp(-(((xx - 330) / 60.0) ** 2 + ((yy - 380) / 30.0) ** 2)); a[..., :3] += 0.25 * hl[..., None]   # 光のつや
    a[..., 3] = (r < 0.995).astype(np.float32)
    out = bpy.data.images.new("mirror_out", 512, 512, alpha=True); out.pixels.foreach_set(a.ravel())
    out.filepath_raw = MIR_PNG; out.file_format = "PNG"; out.save()
    os.remove(tmp)
if STAGE == "light" and (not os.path.exists(MIR_PNG) or "--remirror" in sys.argv): render_mirror()
if os.path.exists(MIR_PNG):
    MIRROR, _ = decal_plane("mir_glass", MIR_PNG)
    plane_at(MIRROR, MIR_P + MIR_N * 0.003, MIR_N, MIR_R * 2, MIR_R * 2)

IMPS = [(0.4, 0.4), (NANDA + 0.2, 0.5), (D1, 0.6), (D2, 0.7), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.8), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(IRI, IRI + 1.4), (TAG, NEXT)]
SPEED = [(KOMORI, KOMORI + 1.0), (KAMI, KAMI + 0.8), (NEXT, END)]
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
