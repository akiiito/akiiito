"""
create_kb42.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第42話「おふたり、ですね」（二口女）
  python create_kb42.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型B 推理・参加（§19 C2 の2択で止める）＋人情・L2。改善方針（§21）の実験回。尺25.3秒＋止め
  0秒目：客のうしろから、長い黒髪のうしろ頭に大きな口。髪の手で持ったからあげ棒を、もぐもぐ食べている。前の口は「…サラダだけ、ください」
  → レイ「…サラダ、おひとつですね」→ うしろの口「からあげ、5本！」→ 前「…うしろは、気にしないで」→ シン「気に、なりますよ！」→ がぱっ
  → 技：髪のばし（スチーマーのからあげを取る）・はらの虫（ぐううう、店がゆれる）→ PINCH → 2択（止め）→ レイ「…おふたり、ですね」（接客技㉗）
  → さっ（サラダを前へ）・ひょい（からあげを、うしろの髪へ）・ぴっ → K.O. → 前とうしろ「…いただきます」→ レシート＋前「…ほんとは、わたしも食べたかった」
  → 答えのカード（オチの直後・止め）→ 決め台詞 → §19 F1：ドアの外に、かさをかぶった小さな影とお盆の白い四角（豆腐小僧）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb42_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB42" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb42_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB42
    LINES = [list(l) for l in KB42]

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
    "drop": {"R": ((-0.14, 0.32, 1.32), (-0.04, 0.56, 1.3)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},      # 右手：サラダ・からあげの袋をわたす・ぴっ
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


# ---- 二口女：T.girl（大人の女性）。長い黒髪（背中まで）・ベージュのコート・黒いスカート。前の顔は face_futa_*、うしろ頭の口は backmouth_*（貼る板）
FUTA_POSES = {"idle": {"R": ((-0.18, 0.12, 1.08), (-0.08, 0.24, 1.0)), "L": ((0.18, 0.12, 1.08), (0.08, 0.24, 1.0))},     # 手を前で重ねる
              "shy": {"R": ((-0.18, 0.18, 1.12), (-0.1, 0.14, 1.36)), "L": ((0.18, 0.12, 1.08), (0.08, 0.24, 1.0))},      # 右手でほおをおさえる
              "hold": {"R": ((-0.2, 0.2, 1.12), (-0.08, 0.38, 1.12)), "L": ((0.2, 0.2, 1.12), (0.08, 0.38, 1.12))},     # サラダを両手で受けとる
              "pray": {"R": ((-0.18, 0.2, 1.15), (-0.02, 0.28, 1.28)), "L": ((0.18, 0.2, 1.15), (0.02, 0.28, 1.28))},   # いただきます（手を合わせる）
              "shock": {"R": ((-0.26, 0.1, 1.3), (-0.2, 0.2, 1.48)), "L": ((0.26, 0.1, 1.3), (0.2, 0.2, 1.48))}}        # はっとする
COAT = {"blazer": (0.82, 0.7, 0.52), "skirt": (0.12, 0.12, 0.14), "sock": (0.1, 0.1, 0.12), "ribbon": (0.82, 0.7, 0.52)}
HAIRM = ST.cmat("futahair", (0.06, 0.05, 0.08), shade=(0.02, 0.02, 0.03), gloss=0.3)
def build_futa(nm, arms):
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.06, 0.05, 0.08), face="futa", ponytail=False, arms=arms); recolor(r_, COAT, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_ribbon",)): o.hide_render = True; o.name = "hidden_" + o.name
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.16, location=(0, -0.05, 1.43)); o = bpy.context.object   # 頭のうしろの丸い髪
    o.name = nm + "_backhair"; o.scale = (1.0, 0.95, 1.05); o.data.materials.append(HAIRM); o.parent = r_; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.1, 1.08)); o = bpy.context.object; o.name = nm + "_longhair"   # 背中までの長い髪
    o.scale = (0.28, 0.07, 0.5); o.data.materials.append(HAIRM); o.parent = r_
    bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.03; bv.segments = 3
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.125 * sd, 0.02, 1.26)); o = bpy.context.object; o.name = nm + "_sidehair"
        o.scale = (0.035, 0.1, 0.46); o.data.materials.append(HAIRM); o.parent = r_
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.012; bv.segments = 2
    return r_
FUTA = {pn: build_futa("futa_" + pn, arms) for pn, arms in FUTA_POSES.items()}

# ---- うしろ頭の口（貼る板・顔のように絵を差しかえる）・髪の手（2本）
BMM, BM_TEX = T.decal_mat("prop_bmouth_m", A("backmouth_closed.png")); AN.set_spec(BMM, flat=True)
bpy.ops.mesh.primitive_plane_add(size=1); BMOUTH = bpy.context.object; BMOUTH.name = "prop_bmouth"; BMOUTH.data.materials.append(BMM)
HAIRS = [strip("prop_hair%d" % k, HAIRM) for k in range(2)]
# ---- サラダ（ふたつきの容器）・からあげ棒（6本：1本は0秒目に食べている、5本はスチーマー）・からあげの袋・はらの虫の輪・ぴっの光・きらきら
CLEARM = ST.cmat("clearm", (0.9, 0.94, 0.96), shade=(0.7, 0.76, 0.8), gloss=0.7)
LEAFM = ST.cmat("leafm", (0.45, 0.8, 0.35), shade=(0.25, 0.55, 0.2))
TOMM = ST.cmat("tomm", (0.95, 0.25, 0.2), shade=(0.7, 0.12, 0.1))
SALAD = ST.bx("prop_salad", (0, 0, 0), (0.17, 0.12, 0.03), CLEARM, 0.01)
SALAD_KIDS = []
for k in range(6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.03); o = bpy.context.object; o.name = "prop_saladleaf%d" % k
    o.data.materials.append(LEAFM if k < 5 else TOMM); o.scale = (1.2, 1, 0.6); SALAD_KIDS.append((o, V((-0.055 + 0.022 * k, 0.02 * (-1) ** k, 0.03))))
KARAM = ST.cmat("karam", (0.78, 0.48, 0.18), shade=(0.5, 0.28, 0.1))
STICKM = ST.cmat("stickm", (0.9, 0.8, 0.6), shade=(0.7, 0.6, 0.42))
def kstick(nm):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.005, depth=0.2); o = bpy.context.object; o.name = nm; o.data.materials.append(STICKM)
    for j in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.028, location=(0, 0, 0.02 + 0.045 * j)); b = bpy.context.object
        b.name = nm + "_k%d" % j; b.data.materials.append(KARAM); b.scale = (1.1, 0.9, 0.85); b.parent = o
    return o
KS = [kstick("prop_ks%d" % k) for k in range(6)]
KBAG = ST.bx("prop_kbag", (0, 0, 0), (0.11, 0.05, 0.15), ST.cmat("kbagm", (0.92, 0.82, 0.62), shade=(0.7, 0.6, 0.42)), 0.006)   # からあげの紙袋（文字は入れない）
RINGM = emit_mat("ringm", (1.0, 0.55, 0.35), 2.5)
RINGS = []
for k in range(4):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.01, major_segments=36, minor_segments=6); o = bpy.context.object
    o.name = "prop_ring%d" % k; o.data.materials.append(RINGM); RINGS.append(o)
BEAMM = emit_mat("beam", (1.0, 0.2, 0.15), 5.0)
BEAM = ST.bx("prop_beam", (0, 0, 0), (0.006, 1.0, 0.006), BEAMM, 0.0)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- はらの虫：たなが揺れて物が落ちる
rnd = random.Random(42)
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(20):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(1.9, 3.4), rnd.uniform(2.9, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：ドアの外に、かさをかぶった小さな影がお盆を持つ（豆腐小僧）。お盆の上に白い四角（豆腐）だけ光る。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.24, radius2=0.12, depth=0.7, location=(0, 0, 0.35)); o = bpy.context.object; o.name = "sk_body"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.14, location=(0, 0, 0.85)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.38, radius2=0.0, depth=0.2, location=(0, 0, 1.03)); o = bpy.context.object; o.name = "sk_kasa"; o.data.materials.append(SILM); o.parent = SKEL
o = ST.bx("sk_tray", (0, 0.2, 0.55), (0.3, 0.22, 0.02), SILM, 0.0); o.parent = SKEL
o = ST.bx("sk_tofu", (0, 0.2, 0.6), (0.12, 0.1, 0.08), emit_mat("sk_tofu", (1.0, 0.98, 0.92), 3.0), 0.0); o.parent = SKEL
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "futa_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_beam", "prop_star", "prop_ring", "prop_bmouth", "sk_tofu"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "futa_")): return 0.0045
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
FUTA_FACE = {pn: bpy.data.materials["futa_%s_facemat" % pn] for pn in FUTA}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.62, 2.9, 0))                                    # 手わたし：カウンターの奥のふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
F_C = V((1.62, 2.02, 0))                                     # レジの前（二口女）
SALAD_P = V((1.5, 2.45, 1.01))                               # カウンターの上のサラダ
HOTC = V((3.05, 2.6, 1.15))                                  # 中華まんスチーマー（からあげ棒）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb42 と同じ）
def futa_state(t):
    """(行列, ポーズ, 見えるか, 前の顔, うしろの口)"""
    m_ = mouth("futa", t); mb = mouth("back", t); pn = "idle"; e = "base"
    if ISSAI - 0.1 <= t < COLD + 0.3 or TANJOU - 0.1 <= t < TAG: pn = "shy"
    if UAA - 0.05 <= t < KAIRIKI or D2 <= t < LED: pn = "shock"
    if HIT1 - 0.05 <= t < ATTAKA - 0.1 or RECEIPT <= t < TANJOU - 0.1: pn = "hold"
    if ATTAKA - 0.1 <= t < RECEIPT: pn = "pray"
    if pn == "shy": e = "shytalk" if m_ else "shy"
    elif pn == "shock": e = "shock"
    elif t >= KO: e = "happytalk" if m_ else "happy"
    elif blink(t, 4): e = "blink"
    else: e = "talk" if m_ else "base"
    if TANJOU - 0.1 <= t < TAG and t > TANJOU + 1.2: e = "happytalk" if m_ else "happy"
    # うしろの口：0秒目は、からあげをもぐもぐ／さけぶ時は大口／技のあいだは大口／もらったあとは、にっこり・もぐもぐ
    b = "closed"
    if t < NANBON: b = "chew" if int(t * 6) % 2 else "open"
    if mb: b = "open" if int(t * 12) % 3 != 2 else "chew"
    if UAA <= t < UAA + 0.5 or KAIRIKI <= t < D1 + 0.2 or HODEN <= t < D2 + 0.4: b = "open"
    if t >= HIT2 + 0.1: b = "chew" if (int(t * 6) % 2 and t < RECEIPT + 1.5) else "smile"
    if ATTAKA <= t < ATTAKA + 1.0: b = "open" if mouth("futa", t) else "smile"
    look = flat(F_C, REI0)
    bob = 0.006 * math.sin(t * 40) if HODEN <= t < D2 + 0.4 else 0.0
    vis = t < TAG - 0.1
    return Matrix.Translation(F_C + V((bob, 0, 0))) @ rot_to(look), pn, vis, e, b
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
    cv = UAA - 0.05 <= t < UAA + 0.7
    fl = (COLD - 0.05 <= t < COLD + 1.1) or (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1)
    pn = "cover" if cv else ("flail" if fl else "idle")
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def futa_head(t): return head(futa_state(twos(t))[0], 1.42)
BM_LOC = V((0, -0.215, 1.4))                                   # うしろ頭の口（体の座標）
def futa_back(t): return futa_state(twos(t))[0] @ BM_LOC

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.9, 1.05, 1.5)), V((1.6, 2.1, 1.36)), 22)                           # 客のうしろ・ななめから：うしろ頭の大きな口が、からあげを食べている。奥にレイ
SIDE_CAM = (V((0.7, 1.0, 1.55)), V((2.3, 2.8, 1.25)), 20)                           # 客側の引き：髪がのびてスチーマーへ
ZAP_CAM = (V((2.55, 1.6, 1.5)), V((1.7, 2.3, 1.2)), 18)                             # カウンターごしに見下ろす：はらの虫・たなが揺れる
TWO_CAM = (V((0.6, 1.55, 1.9)), V((1.7, 2.65, 1.2)), 22)                            # 横から2人：二口女（前とうしろの口）とレイ
HAND_CAM = (V((2.2, 2.35, 1.38)), V((1.62, 2.3, 1.1)), 30)                         # 手元のアップ：サラダを前の手へ
REC_CAM = (V((0.9, 0.85, 1.4)), V((1.9, 3.0, 1.35)), 22)                            # 客のうしろから：にっこりの口と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def BACK_CU(t, dist=0.7, lens=28):
    b = futa_back(t); return b + V((0.05, -dist, 0.04)), b + V((0, 0, -0.02)), lens
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:   # ゆっくり寄る（緩）
        u = ramp(t, 0.0, 2.4); c, l, lens = OPEN_CAM
        return c.lerp(V((1.78, 1.32, 1.46)), u), l, lens + 4 * u, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < ISSAI - 0.1:    # 切り返し：うしろの口のアップ（急に寄る）
        c, l, lens = BACK_CU(t, lerp(0.85, 0.62, ramp(t, IPPON - 0.1, 0.25))); return c, l, lens, "ippon"
    if t < UAA - 0.1:
        h = futa_head(t); return h + V((0.04, 0.78, 0.02)), h + V((0, 0, -0.04)), 28, "issai"   # 前の顔（照れ）
    if t < UAA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "cold"
    if t < KAIRIKI - 0.1:
        c, l, lens = BACK_CU(t, lerp(0.7, 0.45, ramp(t, UAA - 0.1, 0.2))); return c, l, lens, "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < CHOICE - 0.15: return ZAP_CAM + ("hoden",)
    if t < LED - 0.02: return TWO_CAM + ("choice",)
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < HIT2 - 0.1: return HAND_CAM + ("hit1",)
    if t < HIT3 - 0.1: return TWO_CAM + ("hit2",)
    if t < KO - 0.1: return HAND_CAM + ("hit3",)
    if t < ATTAKA - 0.1:
        h = futa_head(t); return h + V((0.03, 0.72, 0.12)), h + V((0, 0, -0.06)), 28, "ko"
    if t < RECEIPT - 0.1: return TWO_CAM + ("attaka",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:
        h = futa_head(t); u = ramp(t, TANJOU - 0.1, 2.5); return h + V((0.05, lerp(0.85, 0.65, u), 0.02)), h + V((0, 0, -0.05)), 28, "tanjou"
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
    if HODEN <= t < CHOICE - 0.15: s += 0.008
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
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 二口女
    fm, fpose, fvis, fe, fb = futa_state(tc)
    for pn, r_ in FUTA.items():
        on = pn == fpose and fvis; show(r_, on)
        if on: r_.matrix_world = fm
    set_face(FUTA_FACE[fpose], A("face_futa_%s.png" % fe))
    BMOUTH.hide_render = not fvis
    BM_TEX.image = bpy.data.images.load(A("backmouth_%s.png" % fb), check_existing=True)
    BMOUTH.matrix_world = fm @ Matrix.Translation(BM_LOC) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Diagonal((0.27, 0.2, 1, 1))
    hand = lambda side: fm @ V(FUTA_POSES[fpose][side][1])
    mouthp = fm @ V((0, -0.3, 1.36))                                     # うしろの口の前（からあげを持つ所）
    root = lambda sd: fm @ V((0.13 * sd, -0.12, 1.28))                    # 髪の手のつけ根（頭のうしろ・左右）
    # 髪の手：どこへのびるか（なければ隠す）
    tg = [None, None]
    if t < IPPON - 0.1 or (HIT2 + 0.2 <= tc and fvis):
        tg[0] = mouthp + V((0.05, 0, -0.06))                                # からあげ（袋）を口の前に持つ
    if KAIRIKI <= tc < D1 + 0.4:
        u = ramp(tc, KAIRIKI, 0.45)
        tg[0] = root(1).lerp(HOTC, u if tc < D1 - 0.25 else 1 - ramp(tc, D1 - 0.25, 0.4))    # スチーマーへのびて、からあげを取る
        tg[1] = root(-1).lerp(rei_head(tc) + V((0, 0, -0.25)), ramp(tc, KAIRIKI + 0.25, 0.5) if tc < D1 + 0.1 else 1 - ramp(tc, D1 + 0.1, 0.3))   # レイをはたく
    if HIT2 - 0.25 <= tc < HIT2 + 0.2:
        tg[0] = root(1).lerp(rm @ V((-0.04, 0.56, 1.3)), ramp(tc, HIT2 - 0.25, 0.2))           # レイの手から、からあげの袋を受けとる
    for k, o in enumerate(HAIRS):
        on = tg[k] is not None and fvis
        o.hide_render = not on
        if on:
            a = root(1 if k == 0 else -1); stretch(o, a, tg[k] + V((0, 0, 0.0001)), w=0.05, th=0.02)
    # からあげ棒：0秒目は1本を口の前／5本はスチーマー → 髪で取って消える
    for k, o in enumerate(KS):
        if k == 0:
            on = t < IPPON - 0.1 and fvis
            if on: o.location = (tg[0] or mouthp) + V((0, 0, -0.02)); o.rotation_euler = (math.radians(70), 0, 0)
        else:
            gone = tc >= D1 - 0.25
            on = not gone and t < NEXT
            if on:
                if KAIRIKI <= tc < D1 - 0.25 and tg[0] is not None and (tc - KAIRIKI) > 0.3: o.location = tg[0] + V((0.02 * k, 0, 0))
                else: o.location = HOTC + V((-0.24 + 0.1 * k, 0.05, 0.0)); o.rotation_euler = (0, math.radians(10), 0)
        hide_tree(o, not on)
    # からあげの袋：カウンター → レイの手 → 髪の手（口の前）
    kb_on = (LED <= tc < NEXT - 0.05)
    if tc < HIT2 - 0.3: kbp = V((1.95, 2.6, 1.085))
    elif tc < HIT2 - 0.05: kbp = rm @ V((-0.04, 0.56, 1.3))
    else: kbp = (tg[0] if tg[0] is not None else mouthp) + V((0, 0, -0.07))
    if not fvis and tc >= HIT2: kb_on = False
    KBAG.location = kbp; KBAG.rotation_euler = (0, 0, 0); hide_tree(KBAG, not kb_on)
    # サラダ：カウンター → レイの手 → 前の手
    sl_on = t < NEXT - 0.05 and (fvis or tc < HIT1)
    tip = rm @ V((-0.04, 0.56, 1.3))
    if tc < HIT1 - 0.5: sp = SALAD_P + V((0, 0, 0.02))
    elif tc < HIT1: sp = tip + V((0, 0, -0.02))
    elif fpose == "pray": sp = V((1.62, 2.4, 1.03))
    else: sp = (hand("R") + hand("L")) / 2 + V((0, 0.03, 0.02))
    SALAD.location = sp; SALAD.rotation_euler = (0, 0, 0); hide_tree(SALAD, not sl_on)
    for o, off in SALAD_KIDS:
        o.location = sp + off; o.hide_render = not sl_on
    # はらの虫：おなかのあたりから輪が広がる
    for k, o in enumerate(RINGS):
        u = ((tc - HODEN - 0.05) * 1.4 - 0.25 * k)
        on = HODEN <= tc < CHOICE - 0.15 and 0 <= u <= 1 and fvis
        o.hide_render = not on
        if on:
            c0 = fm @ V((0, -0.05, 1.0)); o.location = c0; o.rotation_euler = (0, 0, 0); s_ = 0.6 + 2.2 * u; o.scale = (s_, s_, 1)
    # ぴっ：レイの手から袋へ赤い光
    bm = HIT3 <= tc < HIT3 + 0.3 and rvis
    BEAM.hide_render = not bm
    if bm:
        a = tip; b = SALAD.location + V((0, 0, 0.03)); d = b - a
        BEAM.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((1, max(d.length, 0.01), 1, 1))
    # きらっ：K.O. で、頭のまわりに光の粒
    for k, o in enumerate(STARS):
        on = KO <= tc < ATTAKA + 0.8 and fvis
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - KO) * 3; o.location = fm @ V((0.22 * math.cos(a), 0.05, 1.45 + 0.12 * math.sin(a)))
    # はらの虫：たなが揺れて物が落ちる
    for o, p0, d0, spin in SNACKS:
        u = tc - (D2 + 0.05 + d0 * 0.6)
        on = D2 <= tc < LED - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # 次の客：かさの小さな影
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.6 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0)))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.location = fm @ V((0, 0.4, 1.5)); CANDL.data.energy = 12 if (KO <= tc < TAG) else 0           # あたたかいあかり（人情の場面）
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("open", "ippon", "uaa", "kairiki") else ((1.0, 0.5, 0.45) if shot in ("hoden", "choice") else ((1.0, 0.82, 0.55) if shot in ("hit1", "hit2", "hit3", "ko", "attaka", "receipt", "tanjou", "tagline") else (0.75, 0.85, 1.0)))
        RIM.data.energy = 200 if shot in ("open", "ippon", "uaa", "tanjou", "ko") else 140                       # 顔・口のアップは、ふちの光を強く（③）
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.5), (UAA, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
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
