"""
create_kb45.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第45話「店内掲示、ですね」（アマビエ）
  python create_kb45.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型B 推理・参加（C2 2択）・L2。第44話の予告＝アマビエ。第41/43/44話と同じ店の場面・解像度（客は人の体を使わない軽い作り）
  0秒目：びしょぬれの、くちばしと尾びれの客が、ぬれた古い紙を差し出す（海水がしたたる）。「…これ、1000枚、刷りたい」
  → レイ「…原稿が、ぬれています」→「…わたしの絵、病よけって、言われてた」→ シン「それ、迷信じゃ…」→「…めいしん…」（目が光る）
  → 技：しおみず・うろこ吹雪 → PINCH → 2択で止める（make_reel）→ レイ「…店内掲示、ですね」（接客技㉚）→ ふきふき・ういーん・ぺたっ → K.O.
  → 「…はって、くれた」→ レシート（赤：効能　保証いたしかねます）＋シン「…でも、なんか、安心する」→ 答えのカード → 決め台詞
  → §19 F1：ドアの外に、ずんぐり丸い影（べとべとさん）。小物に文字は入れない。
  ※ 病よけは「言い伝え」として描く。医療の効能は言わない（レシートで「保証いたしかねます」）
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb45_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB45" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb45_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB45
    LINES = [list(l) for l in KB45]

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
    "up": {"R": ((-0.14, 0.3, 1.45), (-0.04, 0.52, 1.6)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},          # 右手を上に：ちょうちんの上へ、LEDのろうそくを入れる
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


# ---- アマビエ：長い髪・くちばし・うろこの体・3本の尾びれ（人の体の型を使わない軽い作り）。顔は前に貼る板 face_amabie_*
bpy.ops.object.empty_add(location=(0, 0, 0)); AMA = bpy.context.object; AMA.name = "ama_root"
SCALEM = ST.cmat("ama_scale", (0.35, 0.72, 0.66), shade=(0.18, 0.45, 0.45), gloss=0.4)
HAIRM = ST.cmat("ama_hair", (0.22, 0.2, 0.35), shade=(0.1, 0.08, 0.18))
FINM = ST.cmat("ama_fin", (0.95, 0.55, 0.45), shade=(0.7, 0.3, 0.28))
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.3, radius2=0.17, depth=0.62, location=(0, 0, 0.55)); o = bpy.context.object; o.name = "ama_body"
o.data.materials.append(SCALEM); o.parent = AMA; bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.21, location=(0, 0, 1.05)); o = bpy.context.object; o.name = "ama_head"
o.data.materials.append(SCALEM); o.parent = AMA; bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.3, radius2=0.2, depth=0.95, location=(0, -0.1, 0.78)); o = bpy.context.object; o.name = "ama_hair"
o.scale = (1, 0.5, 1); o.data.materials.append(HAIRM); o.parent = AMA; bpy.ops.object.shade_smooth()                 # 長い髪（うしろ・すそ広がり）
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.22, location=(0, -0.02, 1.12)); o = bpy.context.object; o.name = "ama_bang"
o.scale = (1.02, 1.0, 0.62); o.data.materials.append(HAIRM); o.parent = AMA; bpy.ops.object.shade_smooth()          # 頭の上の髪
for k, x in enumerate((-0.2, 0.2)):
    o = ST.bx("ama_side%d" % k, (x, 0.02, 0.86), (0.07, 0.14, 0.5), HAIRM, 0.03); o.parent = AMA                      # 顔の横に流れる髪
for k, (x, rz) in enumerate(((-0.2, 0.45), (0.0, 0.0), (0.2, -0.45))):                                               # 3本の尾びれ（足）
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.11, radius2=0.0, depth=0.3, location=(x, 0.05, 0.12), rotation=(0, math.pi + rz, 0)); o = bpy.context.object
    o.name = "ama_fin%d" % k; o.scale = (1, 0.3, 1); o.data.materials.append(FINM); o.parent = AMA
for k, x in enumerate((-0.27, 0.27)):                                                                                  # 腕（ひれ）
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.07, radius2=0.0, depth=0.3, location=(x, 0.12, 0.72), rotation=(math.radians(-60), 0, (1 if x < 0 else -1) * 0.5)); o = bpy.context.object
    o.name = "ama_arm%d" % k; o.scale = (1, 0.35, 1); o.data.materials.append(FINM); o.parent = AMA
FACEM, FACE_TEX = T.decal_mat("ama_face_m", A("face_amabie_base.png")); AN.set_spec(FACEM, flat=True)
bpy.ops.mesh.primitive_plane_add(size=1); CFACE = bpy.context.object; CFACE.name = "ama_face"; CFACE.data.materials.append(FACEM); CFACE.visible_shadow = False
FACE_M = Matrix(((-0.38, 0, 0, 0), (0, 0, 1.0, 0.212), (0, 0.38, 0, 1.03), (0, 0, 0, 1)))   # 板の右→-X・上→+Z・表→+Y（頭の前）

# ---- 紙（ぬれた古い紙・コピーした1枚）・タオル・コピー機・掲示のスタンド・水のつぶ・うろこ・水たまり・きらきら
OLDM, _t = T.decal_mat("oldpaper_m", A("amabie_paper_old.png")); AN.set_spec(OLDM, flat=True)
NEWM, _t = T.decal_mat("newpaper_m", A("amabie_paper_new.png")); AN.set_spec(NEWM, flat=True)
bpy.ops.mesh.primitive_plane_add(size=1); OLDP = bpy.context.object; OLDP.name = "prop_oldp"; OLDP.data.materials.append(OLDM); OLDP.scale = (0.21, 0.297, 1)
bpy.ops.mesh.primitive_plane_add(size=1); NEWP = bpy.context.object; NEWP.name = "prop_newp"; NEWP.data.materials.append(NEWM); NEWP.scale = (0.21, 0.297, 1)
TOWEL = ST.bx("prop_towel", (0, 0, 0), (0.16, 0.1, 0.03), ST.cmat("towelm", (0.97, 0.97, 0.97), shade=(0.8, 0.82, 0.86)), 0.01)
COPIER = ST.bx("prop_copier", (0.62, 3.05, 0.55), (0.6, 0.55, 1.1), ST.cmat("copierm", (0.88, 0.88, 0.86), shade=(0.6, 0.6, 0.6)), 0.02)   # レイの左のコピー機
COPYL = ST.bx("prop_copyl", (0.62, 2.79, 0.95), (0.4, 0.02, 0.04), emit_mat("copyl", (0.6, 0.9, 1.0), 0.0), 0.0)                        # 読み取りの光
STAND = ST.bx("prop_stand", (1.15, 2.42, 1.2), (0.26, 0.02, 0.36), ST.cmat("standm", (0.25, 0.25, 0.28), shade=(0.12, 0.12, 0.14)), 0.005)   # カウンターの掲示スタンド
WATERM = ST.cmat("waterm", (0.45, 0.75, 1.0), shade=(0.25, 0.5, 0.85), gloss=0.8)
rnd = random.Random(45)
SPARKS = []
for k in range(26):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=rnd.uniform(0.02, 0.04)); o = bpy.context.object; o.name = "prop_drop%d" % k
    o.data.materials.append(WATERM); SPARKS.append((o, V((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.15, 0.15), rnd.uniform(-0.25, 0.25))), rnd.uniform(0, 0.35)))
DRIPS = []
for k in range(8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018); o = bpy.context.object; o.name = "prop_drip%d" % k
    o.data.materials.append(WATERM); DRIPS.append((o, V((rnd.uniform(-0.28, 0.28), rnd.uniform(0.05, 0.2), 0)), rnd.uniform(0, 1)))
SCM = ST.cmat("scm", (0.45, 0.9, 0.8), shade=(0.2, 0.6, 0.55), gloss=0.9)
SCALES = []
for k in range(22):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=rnd.uniform(0.03, 0.05), depth=0.006); o = bpy.context.object; o.name = "prop_scale%d" % k
    o.data.materials.append(SCM); SCALES.append((o, V((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.3, 0.3))), rnd.uniform(0, 0.4), rnd.uniform(0, 6)))
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.0, depth=0.004, location=(1.62, 1.95, 0.004)); PUDDLE = bpy.context.object; PUDDLE.name = "prop_puddle"
PUDDLE.data.materials.append(ST.cmat("puddlem", (0.55, 0.8, 1.0), shade=(0.35, 0.6, 0.9), gloss=0.9))
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- 次の客の予告（§19 F1）：ドアの外に、ずんぐり丸い影（大きな口の形だけ・べとべとさん）。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.6, location=(0, 0, 0.55)); o = bpy.context.object; o.name = "sk_body"; o.scale = (1.15, 0.8, 0.95)
o.data.materials.append(SILM); o.parent = SKEL
for k, x in enumerate((-0.3, 0.3)):                                                                                   # 短い足
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.09, depth=0.2, location=(x, 0, 0.06)); o = bpy.context.object; o.name = "sk_leg%d" % k; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.75, 0.85, 0.95), 5.0)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "ama_"))]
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "ama_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_star", "prop_copyl", "ama_face", "prop_oldp", "prop_newp"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "ama_")): return 0.0045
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


# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.62, 2.9, 0))                                    # 手もと：カウンターの奥のふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
A_C = V((1.62, 1.95, 0.25))                                  # レジの前（カウンターの高さに顔がくるよう、少し浮く＝尾びれで立つ）
PAPER_HOLD = V((1.62, 2.22, 1.05))                           # 客が差し出す紙
PAPER_DESK = V((1.62, 2.62, 1.036))                          # カウンターの上（ふく所）
NEW_DESK = V((1.95, 2.66, 1.037))                            # コピーした1枚（カウンターの上）
NEW_POST = V((1.15, 2.405, 1.22))                            # 掲示スタンド（客の側に向ける）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb45 と同じ）
def ama_state(t):
    """(行列, 見えるか, 顔)"""
    m_ = mouth("ama", t)
    an = UAA - 0.05 <= t < D1 + 0.4 or HODEN - 0.1 <= t < D2 + 0.5
    if an: e = "angrytalk" if m_ else "angry"
    elif t >= KO: e = "happytalk" if m_ else ("blink" if blink(t, 5) else "happy")
    elif LED <= t < KO: e = "shock"
    elif ISSAI - 0.05 <= t < UAA - 0.05 or IPPON + 1.2 <= t < ISSAI: e = "sadtalk" if m_ else "sad"
    elif blink(t, 5): e = "blink"
    else: e = "talk" if m_ else "base"
    bob = 0.02 * math.sin(t * 2.1) + (0.05 * abs(math.sin(t * 9)) if an else 0.0)
    p = A_C + V((0, 0, bob))
    look = flat(p, REI0)
    vis = t < TAG - 0.1
    return Matrix.Translation(p) @ rot_to(look), vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, A_C); p = REI0
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if HIT1 - 0.6 <= t < HIT3 + 0.3:
        pn = "up"; p = REI0.lerp(REI_D, ramp(t, HIT1 - 0.6, 0.4))
    elif HIT3 + 0.3 <= t < KO + 0.6: p = REI_D.lerp(REI0, ramp(t, HIT3 + 0.3, 0.5))
    if KO + 0.6 <= t < TAG: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0.copy(); look = flat(SHIN0, A_C)
    cv = COLD - 0.05 <= t < UAA + 0.6
    fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1)
    pn = "cover" if cv else ("flail" if fl else "idle")
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def ama_c(t): return ama_state(twos(t))[0] @ V((0, 0, 1.05))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.67, 3.05, 1.42)), V((1.62, 1.95, 1.05)), 22)                      # レイの目の高さ：びしょぬれの客と、ぬれた紙（海水がたれる）
SIDE_CAM = (V((0.4, 2.45, 1.8)), V((1.66, 2.5, 1.25)), 18)                         # 横から：海水の玉・うろこが、レイへ
HIT_CAM = (V((1.05, 1.75, 2.15)), V((1.6, 2.65, 1.1)), 24)                          # 客側の上から：手もと（ふく・コピー・はる）
REC_CAM = (V((0.75, 0.75, 1.45)), V((2.0, 3.2, 1.4)), 22)                           # 客側から：うしろ姿と、掲示の1枚・レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:   # ゆっくり寄る（緩）
        u = ramp(t, 0.0, 2.3); c, l, lens = OPEN_CAM
        return c + V((0.0, -0.2, 0.0)) * u, l, lens + 3 * u, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.6, 0.0)), h + V((0, 0, -0.05)), 22, "nanbon"
    if t < ISSAI - 0.1:   # アマビエの顔のアップ（さびしい顔）
        c = ama_c(t); return c + V((0.05, 0.85, 0.0)), c + V((0, 0, -0.05)), 26, "ippon"
    if t < UAA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, A_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < KAIRIKI - 0.1:   # 急に寄る（目が光る）
        c = ama_c(t); d = lerp(0.95, 0.62, ramp(t, UAA - 0.1, 0.25)); return c + V((0.04, d, 0.02)), c, 26, "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, A_C), 0.9, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return SIDE_CAM + ("hoden",)
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.6, -0.02)), h + V((0, 0, -0.1)), 22, "led"
    if t < HIT3 + 0.35: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1:
        c = ama_c(t); return c + V((0.08, 0.6, 0.0)), c, 22, "ko"
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:   # シンのアップ（ゆっくり寄る）
        u = ramp(t, TANJOU - 0.1, 2.5); c = CU(shin_head(t), flat(SHIN0, A_C), lerp(1.0, 0.8, u), 0.1, -0.03, 28); return c[0], c[1], c[2], "tanjou"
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
FLAT_UP = Matrix.Identity(4)                                                       # 板の表が +Z（カウンターに置く）
FACE_CUST = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")   # 板の表が -Y（客の側）
FACE_REI = Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")                                # 板の表が +Y（レイの側）
def put(o, p, R, sx=0.21, sy=0.297):
    o.matrix_world = Matrix.Translation(p) @ R @ Matrix.Diagonal((sx, sy, 1, 1))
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
    # アマビエ
    am, avis, ae = ama_state(tc)
    AMA.matrix_world = am
    for o in AMA.children_recursive:
        if o.type == "MESH": o.hide_render = not avis
    CFACE.matrix_world = am @ FACE_M; CFACE.hide_render = not avis
    set_face(CFACE.active_material, A("face_amabie_%s.png" % ae))
    # ぬれた古い紙：差し出す → ふく（カウンターの上）→ 客の手にもどる
    tip = rm @ V((-0.04, 0.52, 1.6))
    if tc < HIT1 - 0.5: op = PAPER_HOLD + V((0, 0, 0.015 * math.sin(tc * 2.1))); oR = Matrix.Rotation(math.radians(-15), 4, "X") @ FACE_REI
    elif tc < KO: op = PAPER_DESK; oR = FLAT_UP
    else: op = PAPER_HOLD; oR = Matrix.Rotation(math.radians(-15), 4, "X") @ FACE_REI
    if HIT1 - 0.5 <= tc < HIT1 - 0.2: op = PAPER_HOLD.lerp(PAPER_DESK, ramp(tc, HIT1 - 0.5, 0.3)); oR = FLAT_UP
    put(OLDP, op, oR); OLDP.hide_render = not (avis and t < NEXT)
    # タオル：ふきふき
    tw_on = HIT1 - 0.3 <= tc < HIT2 - 0.1
    TOWEL.hide_render = not tw_on
    if tw_on: TOWEL.location = PAPER_DESK + V((0.06 * math.sin((tc - HIT1) * 30), 0, 0.02))
    # コピー：読み取りの光（ういーん）→ 1枚 → 掲示スタンドへ（ぺたっ）
    for n in COPYL.active_material.node_tree.nodes:
        if "Strength" in n.inputs: n.inputs["Strength"].default_value = 6.0 if HIT2 - 0.25 <= tc < HIT2 + 0.15 else 0.0
    if tc < HIT2: np_ = None
    elif tc < HIT3 - 0.25: np_ = (NEW_DESK, FLAT_UP)
    elif tc < HIT3: np_ = (NEW_DESK.lerp(NEW_POST, ramp(tc, HIT3 - 0.25, 0.25)), FACE_CUST)
    else: np_ = (NEW_POST, FACE_CUST)
    NEWP.hide_render = np_ is None or t >= NEXT
    if np_: put(NEWP, np_[0], np_[1], 0.2, 0.28)
    # 0〜2秒・技のあいだ：体から海水がしたたる
    for o, off, ph in DRIPS:
        u = ((tc + ph) % 0.6) / 0.6
        on = avis and (tc < NANBON or UAA <= tc < LED)
        o.hide_render = not on
        if on: o.location = am @ (off + V((0, 0, 0.9 - 0.85 * u)))
    # 水たまり（床が、海に）
    pr = 0.35 + 0.9 * ramp(tc, KAIRIKI, 1.2) - 0.6 * ramp(tc, KO, 0.6)
    PUDDLE.scale = (pr, pr, 1); PUDDLE.hide_render = t >= NEXT
    # 技1：しおみず（海水の玉が、レイへ）
    cc = am @ V((0, 0.25, 0.95))
    for o, off, d0 in SPARKS:
        u = (tc - KAIRIKI - 0.1 - d0) / 0.55
        on = KAIRIKI + 0.1 <= tc < SHIN2 - 0.1 and 0 < u < 1.2 and avis
        o.hide_render = not on
        if on:
            tg = rei_head(tc) + V((0, 0, -0.2)) + off
            o.location = cc.lerp(tg, min(u, 1.0)) + V((0, 0, 0.15 * math.sin(min(u, 1.0) * math.pi)))
    # 技2：うろこ吹雪（くるくる回るうろこが、レイへ）
    for o, off, d0, sp in SCALES:
        u = (tc - HODEN - 0.1 - d0) / 0.6
        on = HODEN + 0.1 <= tc < CHOICE and 0 < u < 1.3 and avis
        o.hide_render = not on
        if on:
            tg = rei_head(tc) + V((0, 0, -0.25)) + off
            o.location = cc.lerp(tg, min(u, 1.0)); o.rotation_euler = (tc * 9 + sp, tc * 7, sp)
    # きらっ：K.O. で、掲示の1枚のまわりに光の粒
    for k, o in enumerate(STARS):
        on = KO <= tc < ATTAKA + 0.8 and t < NEXT
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - KO) * 3; o.location = NEW_POST + V((0.2 * math.cos(a), -0.03, 0.22 * math.sin(a)))
    # 次の客：ずんぐり丸い影
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.6 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0))) @ Matrix.Rotation(math.radians(10), 4, "Z")
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.location = NEW_POST + V((0, -0.4, 0.2)); CANDL.data.energy = 10 if (KO <= tc < TAG) else 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.5, 0.85, 1.0) if shot in ("open", "ippon", "uaa", "kairiki", "hoden") else ((1.0, 0.82, 0.55) if shot in ("hits", "ko", "receipt", "tanjou", "tagline") else (0.75, 0.85, 1.0))
        RIM.data.energy = 200 if shot in ("open", "ippon", "uaa", "tanjou", "ko") else 140                     # 顔のアップは、ふちの光を強く（③）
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
