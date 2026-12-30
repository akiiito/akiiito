"""
create_kb43.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第43話「お取り替え、ですね」（豆腐小僧）
  python create_kb43.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項（新人がお客さまの商品を味見する）・L0。第42話の予告＝豆腐小僧。第41話の場面と体の型を使う（描画の負荷は同じ）
  0秒目：かさをかぶった小さな客が、お盆にのせたカビの生えた豆腐を差し出す。「…とうふ、取り替えてください」
  → レイ「…レシートは、ございますか」（この話の決まり：交換にはレシートが必要）→「…はい」（黄ばんだ長いレシート）
  → シン「200年前の、うちのレシート！」→ シン「ちょっと、味見…」→「…たべたね」（目が白く光る）
  → 技：ぷるぷる（ゆれる輪）・カビ胞子 → PINCH → レイ「…お取り替え、ですね」（接客技㉘）→ すっ・ぺたっ・ぴっ → K.O.
  → 「…ぷるぷる、です」→ レシート（赤：味見した店員 1名（カビ））＋シン（カビの顔）「…ぼくも、取り替えてください」→ 答えのカード → 決め台詞
  → §19 F1：ドアの外に、宙に浮かぶ光るちょうちん（提灯お化け）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb43_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB43" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb43_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB43
    LINES = [list(l) for l in KB43]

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
    "drop": {"R": ((-0.14, 0.32, 1.32), (-0.04, 0.56, 1.3)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},      # 右手：豆腐の取り替え・ぴっ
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
              "offer": {"R": ((-0.2, 0.25, 1.22), (-0.12, 0.5, 1.2))}}                                               # 右手で、豆腐のかどをつまむ（味見）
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


# ---- 豆腐小僧：T.boy を小さく（0.82倍）。大きなかさ・赤茶の着物・こげ茶のはかま。顔は face_tofu_*。両手でお盆
HS = 0.82
TOFU_POSES = {"offer": {"R": ((-0.2, 0.22, 1.24), (-0.1, 0.44, 1.34)), "L": ((0.2, 0.22, 1.24), (0.1, 0.44, 1.34))},       # お盆を、両手で差し出す
              "idle": {"R": ((-0.2, 0.12, 1.08), (-0.14, 0.2, 0.92)), "L": ((0.2, 0.12, 1.08), (0.14, 0.2, 0.92))},       # 手を前に下ろす（お盆はカウンター）
              "scary": {"R": ((-0.28, 0.12, 1.42), (-0.3, 0.3, 1.66)), "L": ((0.28, 0.12, 1.42), (0.3, 0.3, 1.66))},      # 両手をあげて、おどかす
              "happy": {"R": ((-0.2, 0.22, 1.22), (-0.1, 0.42, 1.36)), "L": ((0.2, 0.22, 1.22), (0.1, 0.42, 1.36))}}     # お盆を高く見せる
KASAM = ST.cmat("kasam", (0.78, 0.62, 0.36), shade=(0.52, 0.38, 0.2))
TOFU = {}
for pn, arms in TOFU_POSES.items():
    r_ = T.boy("tofu_" + pn, (0, 0, 0), hair=(0.12, 0.1, 0.1), face="tofu", arms=arms)[0]
    recolor(r_, {"blazer": (0.72, 0.3, 0.24), "pants": (0.3, 0.22, 0.16), "shirt": (0.95, 0.92, 0.86), "shoe": (0.55, 0.4, 0.24)}, hair_gloss=False)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.42, radius2=0.03, depth=0.2, location=(0, 0.02, 1.84)); o = bpy.context.object   # 大きなかさ
    o.name = "tofu_" + pn + "_kasa"; o.data.materials.append(KASAM); o.parent = r_; bpy.ops.object.shade_smooth()
    TOFU[pn] = r_

# ---- お盆・カビの豆腐（緑のふわふわ）・200年前のレシート（黄ばんだ長い紙）・新しい豆腐（パック）・賞味期限のシール・ゆれる輪・カビ胞子・ぴっ・きらきら
TRAYM = ST.cmat("trayk", (0.45, 0.16, 0.12), shade=(0.28, 0.08, 0.06), gloss=0.4)
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.3, 0.22, 0.015), TRAYM, 0.004)
TOFUM = ST.cmat("tofum", (0.98, 0.97, 0.92), shade=(0.82, 0.8, 0.74))
OLD = ST.bx("prop_oldtofu", (0, 0, 0), (0.12, 0.09, 0.06), ST.cmat("oldtofum", (0.86, 0.86, 0.72), shade=(0.66, 0.66, 0.5)), 0.008)
MOLDM = ST.cmat("moldm", (0.5, 0.72, 0.32), shade=(0.3, 0.5, 0.18))
MOLDS = []
rnd = random.Random(43)
for k in range(9):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=rnd.uniform(0.014, 0.024)); o = bpy.context.object; o.name = "prop_mold%d" % k
    o.data.materials.append(MOLDM); o.scale = (1, 1, 0.7); MOLDS.append((o, V((rnd.uniform(-0.045, 0.045), rnd.uniform(-0.03, 0.03), 0.032))))
OLDREC = ST.bx("prop_oldrec", (0, 0, 0), (0.07, 0.32, 0.003), ST.cmat("oldrecm", (0.88, 0.78, 0.5), shade=(0.68, 0.58, 0.32)), 0.0)   # 黄ばんだ長いレシート（文字は入れない）
NEW = ST.bx("prop_newtofu", (0, 0, 0), (0.12, 0.09, 0.06), TOFUM, 0.008)
NEWLID = ST.bx("prop_newlid", (0, 0, 0.032), (0.13, 0.1, 0.006), ST.cmat("lidm", (0.85, 0.92, 0.98), shade=(0.65, 0.75, 0.85), gloss=0.7), 0.003); NEWLID.parent = NEW
PIECE = ST.bx("prop_piece", (0, 0, 0), (0.035, 0.03, 0.03), ST.cmat("piecem", (0.86, 0.86, 0.72), shade=(0.66, 0.66, 0.5)), 0.004)   # 味見のひとかけ
STICK = ST.bx("prop_sticker", (0, 0, 0), (0.05, 0.035, 0.003), ST.cmat("stickm2", (1.0, 0.55, 0.15), shade=(0.8, 0.38, 0.08)), 0.0)
RINGM = emit_mat("ringm", (0.95, 0.95, 0.85), 2.5)
RINGS = []
for k in range(4):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.18, minor_radius=0.008, major_segments=36, minor_segments=6); o = bpy.context.object
    o.name = "prop_ring%d" % k; o.data.materials.append(RINGM); RINGS.append(o)
SPOREM = emit_mat("sporem", (0.55, 0.9, 0.35), 1.6)
SPORES = []
for k in range(40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=rnd.uniform(0.012, 0.028)); o = bpy.context.object; o.name = "prop_spore%d" % k
    o.data.materials.append(SPOREM)
    SPORES.append((o, V((rnd.uniform(-1.0, 1.4), rnd.uniform(0.2, 1.5), rnd.uniform(0.1, 1.0))), rnd.uniform(0, 0.3)))
BEAMM = emit_mat("beam", (1.0, 0.2, 0.15), 5.0)
BEAM = ST.bx("prop_beam", (0, 0, 0), (0.006, 1.0, 0.006), BEAMM, 0.0)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- 次の客の予告（§19 F1）：ドアの外に、宙に浮かぶ光るちょうちん（提灯お化け）。ひとつ目と舌は影の形だけ。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.26, location=(0, 0, 1.45)); o = bpy.context.object; o.name = "sk_lamp"; o.scale = (1, 1, 1.25)
o.data.materials.append(emit_mat("sk_lamp", (1.0, 0.45, 0.12), 2.5)); o.parent = SKEL
for k, z in enumerate((1.22, 1.33, 1.45, 1.57, 1.68)):
    r = 0.26 * math.sqrt(max(0.0, 1 - ((z - 1.45) / 0.325) ** 2)) + 0.004
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.008, location=(0, 0, z)); o = bpy.context.object; o.name = "sk_rib%d" % k; o.data.materials.append(SILM); o.parent = SKEL
for z in (1.1, 1.8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.13, depth=0.05, location=(0, 0, z)); o = bpy.context.object; o.name = "sk_cap"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.07, location=(0, 0.24, 1.5)); o = bpy.context.object; o.name = "sk_eye"; o.scale = (1, 0.3, 1.2); o.data.materials.append(SILM); o.parent = SKEL
o = ST.bx("sk_tongue", (0, 0.27, 1.28), (0.06, 0.05, 0.16), emit_mat("sk_tongue", (0.9, 0.2, 0.25), 2.0), 0.02); o.rotation_euler = (math.radians(25), 0, 0); o.parent = SKEL
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.55, 0.6, 0.8), 1.2)); FGLOW = o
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "tofu_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_beam", "prop_star", "prop_ring", "prop_spore", "sk_lamp", "sk_tongue"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "tofu_")): return 0.0045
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
TOFU_FACE = {pn: bpy.data.materials["tofu_%s_facemat" % pn] for pn in TOFU}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.62, 2.9, 0))                                    # 取り替え：カウンターの奥のふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
SHIN_T = V((1.98, 2.85, 0))                                   # 味見：お盆のそばまで来る
F_C = V((1.62, 2.02, 0))                                     # レジの前（豆腐小僧）
TRAY_P = V((1.62, 2.42, 1.0))                                # カウンターに置いたお盆
OLDREC_P = V((1.36, 2.5, 1.0))                               # 200年前のレシート（お盆のとなり）
NEW_P = V((2.0, 2.62, 1.035))                                # 新しい豆腐（レイの手もと）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb43 と同じ）
HSC = Matrix.Diagonal((HS, HS, HS, 1))
EYE_H = 1.6
def tofu_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("tofu", t); look = flat(F_C, REI0); pn = "idle"
    if t < IPPON: pn = "offer"
    sc_ = UAA - 0.05 <= t < KAIRIKI or HODEN - 0.1 <= t < D2 + 0.5
    if sc_: pn = "scary"
    if t >= KO: pn = "happy"
    if sc_ or KAIRIKI <= t < D1 + 0.4: e = "scarytalk" if m_ else "scary"
    elif COLD + 0.3 <= t < UAA - 0.05 or LED <= t < LED + 0.9: e = "shock"
    elif t >= HIT2: e = "happytalk" if m_ else "happy"
    elif blink(t, 5): e = "blink"
    else: e = "talk" if m_ else "base"
    lean = 0.08 if pn == "scary" else 0.0
    vis = t < TAG - 0.1
    return Matrix.Translation(F_C) @ rot_to(look) @ HSC @ Matrix.Rotation(lean, 4, "X"), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C); p = REI0
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if HIT1 - 0.6 <= t < HIT3 + 0.3:
        pn = "drop"; p = REI0.lerp(REI_D, ramp(t, HIT1 - 0.6, 0.4))
    elif HIT3 + 0.3 <= t < KO + 0.6: p = REI_D.lerp(REI0, ramp(t, HIT3 + 0.3, 0.5))
    if KO + 0.6 <= t < TAG: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0.copy(); look = flat(SHIN0, F_C)
    if COLD - 0.4 <= t < UAA + 0.4:      # 味見：お盆のそばへ → 右手でつまむ → もどる
        u = ramp(t, COLD - 0.4, 0.4) * (1 - ramp(t, UAA, 0.4)); p = SHIN0.lerp(SHIN_T, u); look = flat(p, TRAY_P)
    cv = UAA - 0.05 <= t < UAA + 0.6
    fl = (ISSAI - 0.05 <= t < ISSAI + 1.4) or (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1)
    pn = "idle" if COLD - 0.1 <= t < COLD + 0.4 else ("cover" if cv else ("flail" if fl else "idle"))
    if COLD + 0.6 <= t < UAA - 0.05: pn = "cover"                 # ぱくっ → もぐもぐ（口に手）
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def tofu_eye(t): return tofu_state(twos(t))[0] @ V((0, 0.14, EYE_H))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.67, 2.95, 1.4)), V((1.62, 2.02, 1.22)), 21)                        # レイの目の高さ：お盆の上の、カビの豆腐と、かさの小さな客
PAY_CAM = (V((1.55, 2.95, 1.55)), V((1.5, 2.42, 1.0)), 24)                            # 上から（手元のアップ）：お盆の豆腐と、黄ばんだ長いレシート
TASTE_CAM = (V((1.0, 2.35, 1.5)), V((1.9, 2.7, 1.3)), 24)                         # 横から：シンが、豆腐のかどをつまむ
SIDE_CAM = (V((1.2, 1.1, 1.45)), V((1.62, 3.0, 1.35)), 20)                          # 肩ごしに：ゆれる輪がレイへ
SPORE_CAM = (V((1.6, 1.25, 1.6)), V((2.0, 3.1, 1.1)), 20)                           # 客側から：カビ胞子が店じゅうに
HIT_CAM = (V((2.1, 2.1, 1.38)), V((1.62, 2.48, 1.03)), 26)                          # 手元のアップ：豆腐の取り替え・シール・ぴっ
KO_CAM = (V((1.66, 2.75, 1.38)), V((1.62, 2.02, 1.2)), 28)                          # 正面から：うれしい顔と、新しい豆腐
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)                          # 客側から：豆腐小僧のうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.2)), 30)                          # レジのうしろから：ドアの外のちょうちん
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:   # ゆっくり寄る（緩）
        u = ramp(t, 0.0, 2.2); c, l, lens = OPEN_CAM
        return c + V((0.0, -0.18, -0.03)) * u, l, lens + 3 * u, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < ISSAI - 0.1: return PAY_CAM + ("ippon",)
    if t < COLD - 0.45:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < UAA - 0.1: return TASTE_CAM + ("cold",)
    if t < KAIRIKI - 0.1:   # 急に寄る（目が白く光る）
        e = tofu_eye(t); d = lerp(0.85, 0.6, ramp(t, UAA - 0.1, 0.25)); return e + V((0.04, d, 0.04)), e + V((0, 0, -0.1)), 26, "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 0.85, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return SPORE_CAM + ("hoden",)
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < HIT3 + 0.35: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1: return KO_CAM + ("ko",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:   # カビの顔のアップ（ゆっくり寄る）
        u = ramp(t, TANJOU - 0.1, 2.5)
        c = CU(shin_head(t), flat(SHIN0, F_C), lerp(0.95, 0.75, u), 0.08, -0.03, 28); return c[0], c[1], c[2], "tanjou"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(UAA, 0.01, 0.4), (D1, 0.026, 0.6), (D2, 0.02, 0.5), (HIT1, 0.004, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.006, 0.3), (KO, 0.014, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if KAIRIKI <= t < D1: s += 0.006
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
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
    moldy = tc >= UAA - 0.3                                                # 味見のあと、シンの顔にカビ（最後まで）
    set_face(SHIN_FACE[spose], A(("face_yota_mold_%s.png" if moldy else "face_yota_%s.png") % se))
    # 豆腐小僧
    am, apose, avis, ae = tofu_state(tc)
    for pn, r_ in TOFU.items():
        on = pn == apose and avis; show(r_, on)
        if on: r_.matrix_world = am
    set_face(TOFU_FACE[apose], A("face_tofu_%s.png" % ae))
    hand = lambda side: am @ V(TOFU_POSES[apose][side][1])
    # お盆：差し出す → カウンター → K.O. のあと高く見せる
    if apose in ("offer", "happy"): tp = (hand("R") + hand("L")) / 2 + V((0, 0.08, -0.01)); tr = am.to_euler()
    else: tp = TRAY_P + V((0, 0, 0.012)); tr = (0, 0, 0)
    TRAY.location = tp; TRAY.rotation_euler = tr; hide_tree(TRAY, not avis)
    top = tp + V((0, 0, 0.012))
    # カビの豆腐：お盆の上（ぷるぷるでゆれる）→ すっ でさげる
    wob = 1 + 0.12 * math.sin(tc * 38) if (KAIRIKI <= tc < D1 + 0.3) else 1.0
    old_on = avis and tc < HIT1
    if HIT1 - 0.35 <= tc < HIT1: op = top.lerp(rm @ V((-0.04, 0.56, 1.25)), ramp(tc, HIT1 - 0.35, 0.3))
    else: op = top + V((0, 0, 0.03))
    OLD.location = op; OLD.rotation_euler = tr; OLD.scale = (1, 1, wob); hide_tree(OLD, not old_on)
    for o, off in MOLDS:
        o.location = op + V((off.x, off.y, off.z * wob)); o.hide_render = not old_on
    # 味見：ひとかけを、お盆からシンの口へ
    pu = ramp(tc, COLD + 0.25, 0.5)
    pc_on = COLD + 0.2 <= tc < COLD + 0.85 and svis
    PIECE.location = (op + V((0.04, 0.03, 0.03))).lerp(sm @ V((0, 0.14, 1.48)), pu) + V((0, 0, 0.15 * math.sin(pu * math.pi))); PIECE.hide_render = not pc_on
    # 200年前のレシート：はい（IPPON）からカウンターに → 取り替えのあと、しまう
    rec_on = IPPON + 0.15 <= tc < KO and t < NEXT
    OLDREC.location = OLDREC_P + V((0, 0, 0.004)); OLDREC.rotation_euler = (0, 0, math.radians(12)); hide_tree(OLDREC, not rec_on)
    # 新しい豆腐：レイの手もと → すっ でお盆へ → ぺたっ でシール
    if tc < HIT1 - 0.35: np_ = NEW_P
    elif tc < HIT1: np_ = (rm @ V((-0.04, 0.56, 1.25))).lerp(top + V((0, 0, 0.03)), ramp(tc, HIT1 - 0.2, 0.2))
    else: np_ = top + V((0, 0, 0.03))
    new_on = t < NEXT - 0.05 and (avis or tc < HIT1) and tc >= LED
    wob2 = 1 + 0.1 * math.sin(tc * 30) if KO <= tc < ATTAKA + 1.2 else 1.0              # ぷるぷる（うれしい）
    NEW.location = np_; NEW.rotation_euler = tr if tc >= HIT1 else (0, 0, 0); NEW.scale = (1, 1, wob2); hide_tree(NEW, not new_on)
    st_on = new_on and tc >= HIT2
    STICK.location = np_ + V((0.0, -0.046, 0.0)); STICK.rotation_euler = (math.pi / 2, 0, 0); STICK.hide_render = not st_on
    if st_on: STICK.matrix_world = Matrix.Translation(np_) @ NEW.rotation_euler.to_matrix().to_4x4() @ Matrix.Translation(V((0, 0, 0.0365 * wob2))) @ Matrix.Diagonal((1, 1, 1, 1))
    # 技1：ぷるぷる（ゆれる輪：豆腐からレイへ）
    for k, o in enumerate(RINGS):
        u = ((tc - KAIRIKI - 0.1) * 1.6 - 0.25 * k)
        on = KAIRIKI + 0.1 <= tc < D1 + 0.3 and 0 <= u <= 1 and avis
        o.hide_render = not on
        if on:
            tg = rei_head(tc) + V((0, 0, -0.15)); p0 = op + V((0, 0, 0.05)); d = (tg - p0)
            o.location = p0.lerp(tg, u); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); s_ = 0.4 + 1.4 * u; o.scale = (s_, s_, s_)
    # 技2：カビ胞子（豆腐から店じゅうへ、ふわっと広がる）
    for o, off, d0 in SPORES:
        u = (tc - HODEN - 0.05 - d0) / 0.7
        on = HODEN + 0.05 <= tc < LED - 0.1 and u > 0
        o.hide_render = not on
        if on:
            src = op + V((0, 0, 0.05)); dst = V((1.6, 2.6, 1.2)) + off
            o.location = src.lerp(dst, min(u, 1.0)) + V((0.03 * math.sin(tc * 5 + d0 * 20), 0, 0.02 * math.sin(tc * 4 + d0 * 30)))
    # ぴっ：レイの手から新しい豆腐へ赤い光
    tip = rm @ V((-0.04, 0.56, 1.3))
    bm = HIT3 <= tc < HIT3 + 0.3 and rvis
    BEAM.hide_render = not bm
    if bm:
        a = tip; b = np_ + V((0, 0, 0.03)); d = b - a
        BEAM.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((1, max(d.length, 0.01), 1, 1))
    # きらっ：K.O. で、お盆のまわりに光の粒
    for k, o in enumerate(STARS):
        on = KO <= tc < ATTAKA + 0.8 and avis
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - KO) * 3; o.location = np_ + V((0.2 * math.cos(a), 0.0, 0.1 * math.sin(a) + 0.12))
    # 次の客：宙に浮かぶ、光るちょうちん
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.2, 0.06 * math.sin(t * 3.0)))) @ Matrix.Rotation(0.12 * math.sin(t * 2.2), 4, "Y") @ Matrix.Diagonal((1.5, 1.5, 1.5, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.location = np_ + V((0, 0.2, 0.25)); CANDL.data.energy = 10 if (KO <= tc < ATTAKA + 1.0) else 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("open", "uaa", "kairiki") else ((0.6, 1.0, 0.5) if shot in ("hoden", "shin2", "tanjou") else ((1.0, 0.82, 0.55) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0)))
        RIM.data.energy = 200 if shot in ("open", "uaa", "tanjou", "ko", "shin2") else 140                     # 顔のアップは、ふちの光を強く（③）
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (UAA, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, NANBON), (TANJOU, TAG), (TAG, NEXT)]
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
