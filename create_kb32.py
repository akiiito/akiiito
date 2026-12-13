"""
create_kb32.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第32話「おつりです」（化け狸）
  python create_kb32.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ・L0。第31話の予告＝化け狸。尺24秒・0秒目に一番おかしい絵（2026-12-13 ユーザー指示：冒頭と尺を変える）
  0秒目：レジのトレイに葉っぱを置く手と、おなかの出たスーツの客「一万円で」→「…葉っぱです」→「一万円です」
  → 技：葉っぱ札・百枚／腹つづみ → PINCH → レイ「…おつりです」（接客技⑰）：葉っぱの束が3回 → K.O.（煙・化けの皮がはがれる）
  → 「…それ、先月の葉っぱ」→ レシート＋シン「先月も、来てたの！？」→ 決め台詞
  → §19 F1：ドアの外に、二本足で立つ、しっぽが2本の影（目が光る）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb32_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB32" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb32_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB32
    LINES = [list(l) for l in KB32]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},  # 腹つづみに、よろける
    "give": {"R": ((-0.16, 0.22, 1.08), (-0.08, 0.42, 1.06)), "L": ((0.16, 0.22, 1.08), (0.08, 0.42, 1.06))},   # 葉っぱの束を、両手でトレイへ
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

# ---- 化け狸：人に化けたスーツの客（ボタンがはじけそうなおなか・頭に葉っぱ・しっぽがはみ出す）
#      rev（化けの皮がはがれた）だけ、肌が茶色・耳が出る・顔が「たぬき」
SUIT = {"blazer": (0.46, 0.33, 0.22), "pants": (0.4, 0.29, 0.2), "shirt": (0.97, 0.96, 0.92), "shoe": (0.15, 0.1, 0.08)}
TANU_POSES = {"pay": {"R": ((-0.22, 0.24, 1.18), (-0.1, 0.5, 1.04))},                                                  # トレイに葉っぱを置く
              "idle": {"R": ((-0.27, 0.1, 1.12), (-0.2, 0.3, 1.02)), "L": ((0.27, 0.1, 1.12), (0.2, 0.3, 1.02))},      # おなかに手
              "drum": {"R": ((-0.3, 0.22, 1.2), (-0.12, 0.38, 1.08)), "L": ((0.3, 0.22, 1.2), (0.12, 0.38, 1.08))},    # ぽんぽこ
              "up": {"R": ((-0.32, 0.08, 1.4), (-0.36, 0.14, 1.68)), "L": ((0.32, 0.08, 1.4), (0.36, 0.14, 1.68))},    # 葉っぱ札、百枚！
              "rev": {"R": ((-0.3, 0.1, 1.2), (-0.28, 0.3, 1.32)), "L": ((0.3, 0.1, 1.2), (0.28, 0.3, 1.32))},         # 化けの皮がはがれて、びっくり
              "revhold": {"R": ((-0.24, 0.2, 1.14), (-0.08, 0.36, 1.1)), "L": ((0.24, 0.2, 1.14), (0.08, 0.36, 1.1))}}  # たぬきうどんを両手で
TANU = {}
FURM = ST.cmat("tanufur", (0.55, 0.38, 0.24), shade=(0.36, 0.24, 0.14))
DARKM = ST.cmat("tanudark", (0.16, 0.11, 0.08), shade=(0.08, 0.05, 0.04))
TIEM = ST.cmat("tanutie", (0.8, 0.15, 0.15), shade=(0.5, 0.06, 0.08))
for pn, arms in TANU_POSES.items():
    face = "tanub" if pn.startswith("rev") else "tanu"
    r_ = T.boy("tanu_" + pn, (0, 0, 0), hair=(0.36, 0.23, 0.12), face=face, arms=arms)[0]
    cmap = dict(SUIT)
    if pn.startswith("rev"): cmap["skin"] = (0.62, 0.45, 0.3)
    recolor(r_, cmap)
    shirt = bpy.data.materials["tanu_" + pn + "_shirt"]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.25, location=(0, 0.1, 1.02)); o = bpy.context.object   # おなか
    o.name = "tanu_" + pn + "_belly"; o.scale = (1.0, 0.95, 1.0); o.data.materials.append(shirt); bpy.ops.object.shade_smooth(); o.parent = r_
    for k in range(3):                                                                                                     # ボタン
        z = 1.16 - 0.13 * k; y = 0.1 + 0.25 * 0.95 * math.cos(math.asin(min(1, abs(z - 1.02) / 0.25))) + 0.005
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.016, location=(0, y, z)); b = bpy.context.object
        b.name = "tanu_" + pn + "_btn"; b.data.materials.append(DARKM); b.parent = r_
    for sx in (-1, 1):                                                                                                     # 上着の前（おなかの両わき）
        o = ST.bx("tanu_" + pn + "_lapel", (0.2 * sx, 0.17, 1.1), (0.08, 0.16, 0.5), bpy.data.materials["tanu_" + pn + "_blazer"], 0.02)
        o.rotation_euler = (0, 0, math.radians(-28 * sx)); o.parent = r_
    o = ST.bx("tanu_" + pn + "_tie", (0, 0.21, 1.31), (0.05, 0.02, 0.1), TIEM, 0.006); o.parent = r_
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.12, location=(0, -0.26, 0.72)); o = bpy.context.object   # しっぽ（はみ出している）
    o.name = "tanu_" + pn + "_tail"; o.scale = (0.9, 1.8, 0.9); o.rotation_euler = (math.radians(-35), 0, 0); o.data.materials.append(FURM); bpy.ops.object.shade_smooth(); o.parent = r_
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.075, location=(0, -0.55, 0.53)); o = bpy.context.object
    o.name = "tanu_" + pn + "_tailtip"; o.scale = (1.0, 1.3, 1.0); o.data.materials.append(DARKM); bpy.ops.object.shade_smooth(); o.parent = r_
    if pn.startswith("rev"):
        for sx in (-1, 1):                                                                                                 # 耳
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.055, location=(0.095 * sx, -0.01, 1.71)); o = bpy.context.object
            o.name = "tanu_" + pn + "_ear"; o.scale = (1, 0.55, 1); o.data.materials.append(FURM); o.parent = r_
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.032, location=(0.095 * sx, 0.018, 1.705)); o = bpy.context.object
            o.name = "tanu_" + pn + "_earin"; o.scale = (1, 0.4, 1); o.data.materials.append(DARKM); o.parent = r_
    TANU[pn] = r_
# ---- 小物：頭の葉っぱ・葉っぱの嵐・腹つづみの音の輪・おつりの葉っぱの束・煙・たぬきうどん
HEADLEAF, _ = decal_plane("prop_headleaf", A("kb31_leaf.png"))
rnd = random.Random(32)
STORM = []
for k in range(44):
    o, _ = decal_plane("prop_leaf%d" % k, A("kb31_leaf.png"))
    STORM.append((o, V((rnd.uniform(0.6, 3.4), rnd.uniform(1.6, 3.7), 0)), rnd.uniform(0, 0.9), rnd.uniform(0, 6.28), rnd.uniform(2, 6)))
RINGM = emit_mat("ringm", (1.0, 0.92, 0.6), 3.0)
RINGS = []
for k in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.018, major_segments=48, minor_segments=8); o = bpy.context.object
    o.name = "prop_ring%d" % k; o.data.materials.append(RINGM); RINGS.append(o)
TRAY_P = V((1.6, 2.32, 1.012))
ST.bx("prop_tray", tuple(TRAY_P + V((0, 0, 0.008))), (0.22, 0.14, 0.016), ST.cmat("traym2", (0.15, 0.4, 0.25), shade=(0.08, 0.24, 0.14)), 0.004)
PAYLEAF, _ = decal_plane("prop_payleaf", A("kb31_leaf.png"))
STACKS = []                                                         # おつり：葉っぱの束（3つ）
for k in range(3):
    lv = []
    for j in range(5):
        o, _ = decal_plane("prop_stack%d_%d" % (k, j), A("kb31_leaf.png")); lv.append(o)
    STACKS.append(lv)
SMOKEM = ST.cmat("smokem", (0.97, 0.97, 0.97), shade=(0.82, 0.84, 0.88))
SMOKE = []
for k in range(10):
    a = k * 2 * math.pi / 10
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0); o = bpy.context.object; o.name = "prop_smoke%d" % k
    o.data.materials.append(SMOKEM); bpy.ops.object.shade_smooth()
    SMOKE.append((o, V((0.32 * math.cos(a), 0.2 * math.sin(a), 0.5 + 0.12 * (k % 3) + 0.5 * (k % 2)))))
UDON = ST.bx("prop_udon", (0, 0, 0), (0.11, 0.11, 0.08), ST.cmat("udonm", (0.95, 0.55, 0.2), shade=(0.7, 0.35, 0.1)), 0.01)
UDONL = ST.bx("prop_udonlid", (0, 0, 0), (0.115, 0.115, 0.01), ST.cmat("udonlid", (0.97, 0.95, 0.9), shade=(0.8, 0.78, 0.72)), 0.004)
# ---- 次の客の予告（§19 F1）：ドアの外に、二本足で立つ、しっぽが2本の影（目が光る）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); NEKO = bpy.context.object; NEKO.name = "neko_root"
def npart(nm, op, m=SILM, **kw):
    op(**kw); o = bpy.context.object; o.name = nm; o.data.materials.append(m); o.parent = NEKO; return o
npart("neko_body", bpy.ops.mesh.primitive_uv_sphere_add, segments=20, ring_count=12, radius=0.3, location=(0, 0, 0.75)).scale = (0.75, 0.6, 1.5)
npart("neko_head", bpy.ops.mesh.primitive_uv_sphere_add, segments=20, ring_count=12, radius=0.2, location=(0, 0, 1.38)).scale = (1.1, 1, 0.9)
for sx in (-1, 1):
    npart("neko_ear", bpy.ops.mesh.primitive_cone_add, vertices=4, radius1=0.08, radius2=0.0, depth=0.17, location=(0.12 * sx, 0, 1.58)).rotation_euler = (0, math.radians(-12 * sx), 0)
    npart("neko_leg", bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=0.06, depth=0.4, location=(0.1 * sx, 0, 0.2))
    o = npart("neko_tail", bpy.ops.mesh.primitive_cone_add, vertices=10, radius1=0.05, radius2=0.015, depth=0.9, location=(0.22 * sx, -0.12, 1.0))
    o.rotation_euler = (math.radians(-20), math.radians(28 * sx), 0)
    npart("neko_eye", bpy.ops.mesh.primitive_uv_sphere_add, m=emit_mat("nekoeye%d" % (sx + 1), (1.0, 0.85, 0.2), 6.0), segments=10, ring_count=6, radius=0.028, location=(0.07 * sx, 0.17, 1.4))
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "neko"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("tanu_"): o.visible_shadow = False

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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "tanu_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "prop_leaf", "prop_headleaf", "prop_payleaf", "prop_stack", "prop_ring", "prop_smoke"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "tanu_")): return 0.0045
    if n.startswith(("prop_", "neko")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TANU_FACE = {pn: bpy.data.materials["tanu_%s_facemat" % pn] for pn in TANU}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
TN_C = V((1.62, 1.8, 0))                                     # レジの前（化け狸）
TN_R = V((2.25, 1.75, 0))                                     # レシートのあいだ：わきによって、たぬきうどんを持つ
D1 = SATSU + 1.0; D2 = PONPO + 0.6                           # 技が当たる瞬間（make_reel_kb32 と同じ）
def tanu_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("tanu", t)
    pn = "idle"; p = TN_C.copy(); look = flat(TN_C, REI0); pitch = 0.0
    e = "talk" if m_ else ("blink" if blink(t, 5) else "base")
    if t < ICHI1 + 0.9: pn = "pay"; e = "smiletalk" if m_ else "smile"           # 0秒目：葉っぱをトレイに置く
    elif t < SATSU - 0.1: e = ("smiletalk" if m_ else "smile")                    # すまし顔（おなかに手）
    if SATSU - 0.1 <= t < ZENBU: pn = "up"; e = "talk" if m_ else "smile"
    if PONPO - 0.1 <= t < OTSURI - 0.1:
        pn = "drum"; e = "talk" if m_ else "smile"; p.z = 0.03 * abs(math.sin(t * 16))
    if OTSURI - 0.1 <= t < KO: e = "base" if t < HIT1 else ("shock" if m_ or t >= HIT2 else "shockc")
    if t >= KO:                                                                   # 化けの皮がはがれる
        pn = "rev"; e = "talk" if m_ else ("shockc" if t < SENGETSU + 1.6 else "base")
        if t < KO + 0.5: p.z = 0.12 * math.sin(math.pi * (t - KO) / 0.5)
    if t >= RECEIPT - 0.1:                                                        # わきによって、たぬきうどんを持っておじぎ
        pn = "revhold"; p = TN_R.copy(); look = flat(TN_R, REI0); e = "smile" if not blink(t, 4) else "blink"
        pitch = math.radians(18) * ramp(t, RECEIPT + 2.2, 0.4) * (1 - ramp(t, RECEIPT + 3.2, 0.4))
    vis = t < TAG - 0.1
    m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(pitch, 4, "X")
    return m, pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, TN_C)
    if D2 <= t < OTSURI - 0.3: pn = "stagger"
    if OTSURI + 0.6 <= t < KO + 0.4: pn = "give"
    if t >= RECEIPT - 0.1: look = flat(REI0, TN_R)
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, TN_C)
    fl = (ZENBU - 0.1 <= t < ZENBU + 1.3) or (KITETA - 0.1 <= t < KITETA + 1.7) or (D1 <= t < ZENBU - 0.1)
    if t >= RECEIPT - 0.1: look = flat(SHIN0, TN_R)
    pn = "flail" if fl else "idle"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def tanu_head(t): return tanu_state(twos(t))[0] @ V((0, 0, 1.57))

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
OPEN_CAM = (V((1.5, 2.95, 1.48)), V((1.66, 1.8, 1.18)), 24)                    # レイの肩ごし：トレイの葉っぱと、おなかの出た客
SIDE_CAM = (V((-1.45, 2.35, 1.75)), V((1.85, 2.4, 1.25)), 22)                    # 横から：葉っぱの嵐・腹つづみ
DRUM_CAM = (V((1.62, 2.9, 1.5)), V((1.62, 1.8, 1.05)), 22)                      # カウンターの中から：ぽんぽこ（全身）
TRAY_CAM = (V((1.0, 1.55, 1.85)), V((1.6, 2.4, 1.0)), 30)                      # 狸の肩ごしに、トレイのおつり
REC_CAM = (V((1.6, 0.25, 1.45)), V((1.85, 3.4, 1.85)), 24)                       # 客側から：レイとシン、わきの狸
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.9)), 34)                        # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < HAPPA - 0.1:
        u = ramp(t, 0.0, 1.4); c, l, lens = OPEN_CAM
        return c + V((0.0, 0.1, 0.03)) * u, l + V((0, 0, 0.12)) * u, lens, "open"
    if t < ICHI2 - 0.1:
        c = CU(rei_head(t), flat(REI0, TN_C), 1.1, 0.1, -0.05, 28); return c[0], c[1] + V((0, 0, 0.08)), c[2], "happa"
    if t < SATSU - 0.1:
        c = CU(tanu_head(t), flat(TN_C, REI0), 1.35, -0.1, -0.1, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "ichi"
    if t < ZENBU - 0.1: return SIDE_CAM + ("satsu",)
    if t < PONPO - 0.1:
        c = CU(shin_head(t), flat(SHIN0, TN_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "zenbu"
    if t < OTSURI - 0.1: return DRUM_CAM + ("ponpo",)
    if t < HIT1 - 0.1:
        c = CU(rei_head(t), flat(REI0, TN_C), 1.15, 0.0, 0.0, 26); return c[0], c[1] + V((0, 0, -0.14)), c[2], "otsuri"
    if t < KO - 0.05: return TRAY_CAM + ("hits",)
    if t < RECEIPT - 0.1:
        c = CU(tanu_head(KO + 0.6), flat(TN_C, REI0), 1.2, 0.06, -0.08, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "ko"
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.05)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, 0.02)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(D1, 0.015, 0.4), (D2, 0.02, 0.5), (HIT1, 0.01, 0.25), (HIT2, 0.01, 0.25), (HIT3, 0.012, 0.3), (KO, 0.018, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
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
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    elif t >= KO: se = "blink" if blink(t, 7) else "shockc"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 化け狸
    tm, tpose, tvis, te = tanu_state(tc)
    body = tpose
    for pn, r_ in TANU.items():
        on = pn == body and tvis; show(r_, on)
        if on: r_.matrix_world = tm
    set_face(TANU_FACE[body], A("face_%s_%s.png" % ("tanub" if body.startswith("rev") else "tanu", te)))
    # 頭の葉っぱ（K.O. で、とんでいく）
    hl = tm @ V((0.02, -0.01, 1.73)); hn = (tm.to_3x3() @ V((0.25, 0.1, 1))).normalized()
    if tc >= KO:
        u = tc - KO; hl = hl + V((0.5 * u, -0.3 * u, 1.8 * u - 2.0 * u * u)); hn = V((math.cos(u * 12), math.sin(u * 12), 0.5)).normalized()
    HEADLEAF.hide_render = not (tvis and tc < KO + 0.9)
    plane_at(HEADLEAF, hl, hn, 0.16, 0.16, (tm.to_3x3() @ PY))
    # トレイの葉っぱ（0秒目から）
    PAYLEAF.hide_render = not (tc < RECEIPT - 0.1)
    pl = TRAY_P + V((0, 0, 0.018))
    if tc < ICHI1 + 0.5: pl = tm @ V((-0.1, 0.5, 1.02)) * (1 - ramp(tc, 0.1, 0.4)) + pl * ramp(tc, 0.1, 0.4)
    plane_at(PAYLEAF, pl, PZ, 0.15, 0.15, V((0.6, 0.8, 0)))
    # 葉っぱの嵐
    for o, p0, d0, rz, spin in STORM:
        u = tc - (D1 - 0.7 + d0 * 0.6)
        on = SATSU <= tc < PONPO - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.6 - 1.4 * u + 0.1 * math.sin(u * 5 + rz)
            floor = 1.03 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.02
            p = V((p0.x + 0.25 * math.sin(u * 3 + rz), p0.y + 0.15 * math.cos(u * 2 + rz), max(floor, z)))
            n = V((math.sin(u * spin + rz), math.cos(u * spin), 0.8)).normalized() if z > floor else PZ
            plane_at(o, p, n, 0.2, 0.2, V((math.cos(rz), math.sin(rz), 0)))
    # 腹つづみ：音の輪
    for k, o in enumerate(RINGS):
        u = (tc - PONPO - 0.2 - 0.25 * k) % 0.75
        on = PONPO + 0.2 <= tc < OTSURI - 0.2
        o.hide_render = not on
        if on:
            r = 0.3 + 1.8 * u
            o.matrix_world = tm @ Matrix.Translation(V((0, 0.3 + 0.9 * u, 1.02))) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((r / 0.3, r / 0.3, 1, 1))
    # おつり：葉っぱの束が、トレイに3回
    for k, lv in enumerate(STACKS):
        h = (HIT1, HIT2, HIT3)[k]
        inhand = rpose == "give" and tc < h and (k == 0 or tc >= (HIT1, HIT2, HIT3)[k - 1])
        ontray = tc >= h and tc < RECEIPT - 0.1
        for j, o in enumerate(lv):
            o.hide_render = not (inhand or ontray)
            if inhand: base = rm @ V((0, 0.44, 1.07))
            else: base = TRAY_P + V((-0.06 + 0.06 * k, 0.02 * (k - 1), 0.02))
            plane_at(o, base + V((0, 0, 0.006 * j)), PZ, 0.12, 0.12, V((math.cos(j * 0.5 + k), math.sin(j * 0.5 + k), 0)))
    # 煙（K.O.）
    for k, (o, off) in enumerate(SMOKE):
        u = tc - KO; on = 0 <= u < 0.9 and tvis
        o.hide_render = not on
        if on:
            r = (0.07 + 0.12 * u) * (1 - ramp(u, 0.45, 0.45)) + 0.001
            o.location = tm @ (off * V((1 + 1.6 * u, 1 + 1.6 * u, 1))); o.scale = (r, r, r)
    # たぬきうどん（レシートのあいだ、狸が持つ）
    ud = tvis and tc >= RECEIPT - 0.1
    UDON.hide_render = UDONL.hide_render = not ud
    if ud:
        UDON.matrix_world = tm @ Matrix.Translation(V((0, 0.36, 1.08))); UDONL.matrix_world = UDON.matrix_world @ Matrix.Translation(V((0, 0, 0.045)))
    # 次の客：ドアの外の影
    nb = t >= NEXT - 0.05
    for o in NEKO.children: o.hide_render = not nb
    NEKO.matrix_world = Matrix.Translation(V((1.45 + 0.08 * ramp(t, NEXT + 0.4, 1.4), -5.55, 0))) @ rot_to(PY) @ Matrix.Diagonal((1.25, 1.25, 1.25, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.85, 0.65) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (D1, 0.6), (D2, 0.7), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
SPEED = [(SATSU, SATSU + 1.0), (PONPO, PONPO + 0.8), (NEXT, END)]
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
