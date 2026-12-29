"""
create_kb38.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第38話「お箸、おつけしますか」（ガイコツ）
  python create_kb38.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項・L0。第37話の予告＝ガイコツ。尺25.3秒・0秒目に一番おかしい絵（身近なコンビニの、異常がひとつ）
  0秒目：骨だけの客が、レジの前でカタカタふるえながら、おでんのカップを持っている「…おでん、だいこん」→ レイ「…お箸、おつけしますか」
  →「…自分のが、あります」（指の骨を2本はずして、お箸に）→ シン「指で！？」→ シン「つめたいお茶も、どうぞ！」（新人のまちがい）
  →「…つめたい！」→ 技：骨ブーメラン・カタカタ地震 → PINCH → レイ「…おつゆ、多めにしておきます」（接客技㉓）
  → とぷとぷ・ふーふー・ずずっ（おつゆが、あばら骨のあいだから床へ）→ K.O. →「…骨身に、しみる」→ レシート＋シン「全部、こぼれてる…」→ 決め台詞
  → §19 C1＋F1：ドアの外に、小さなぼうずの影（大きな目がひとつ）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb38_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB38" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb38_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB38
    LINES = [list(l) for l in KB38]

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
    "ladle": {"R": ((-0.18, 0.25, 1.22), (-0.04, 0.52, 1.18))},                                                 # 右手のおたまで、おつゆを足す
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
              "offer": {"R": ((-0.2, 0.25, 1.22), (-0.12, 0.5, 1.2))}}                                               # 右手で、つめたいお茶をさし出す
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

# ---- ガイコツ：骨の形を、箱と球でつくる（ポーズごとに1体）。前が +Y。顔は目の穴・鼻の穴・歯（あごは話すと下がる）
BONE = ST.cmat("bone", (0.94, 0.91, 0.82), shade=(0.68, 0.64, 0.55), rim=0.3)
HOLE = ST.cmat("hole", (0.05, 0.04, 0.05), shade=(0.02, 0.02, 0.02), rim=0.0)
PUP = emit_mat("pupil", (0.75, 0.95, 1.0), 3.0)
def bone_between(nm, a, b, w, root):
    o = strip(nm, BONE); stretch(o, a, b, w, w); o.parent = root; return o
def ball(nm, loc, r, mat, root, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r, location=loc); o = bpy.context.object; o.name = nm
    o.scale = sc; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); o.parent = root; return o
SK_POSES = {"hug": {"R": ((-0.12, 0.16, 1.2), (0.12, 0.14, 1.34)), "L": ((0.12, 0.17, 1.18), (-0.12, 0.15, 1.3))},     # 自分をだいて、ふるえる
            "offer": {"R": ((-0.2, 0.14, 1.12), (-0.08, 0.36, 1.14)), "L": ((0.22, 0.12, 1.1), (0.1, 0.34, 1.1))},   # おでんのカップを両手で
            "chop": {"R": ((-0.22, 0.14, 1.16), (-0.12, 0.38, 1.32)), "L": ((0.2, 0.06, 1.05), (0.2, 0.12, 0.85))},  # 右手：指の骨のお箸
            "throw": {"R": ((-0.3, -0.05, 1.55), (-0.25, -0.12, 1.82)), "L": ((0.26, 0.1, 1.2), (0.32, 0.3, 1.25))}, # 腕の骨を投げる
            "quake": {"R": ((-0.38, 0.05, 1.3), (-0.58, 0.08, 1.25)), "L": ((0.38, 0.05, 1.3), (0.58, 0.08, 1.25))}, # 両手を広げて、カタカタ
            "drink": {"R": ((-0.16, 0.2, 1.3), (-0.04, 0.22, 1.58)), "L": ((0.16, 0.2, 1.3), (0.04, 0.22, 1.58))},  # カップを口へ
            "calm": {"R": ((-0.18, 0.16, 1.12), (-0.05, 0.3, 1.12)), "L": ((0.18, 0.16, 1.12), (0.05, 0.3, 1.12))}}  # カップを胸の前で
SKL, SKL_JAW, SKL_PUP = {}, {}, {}
SH = (0.19, 1.42)
for pn, arms in SK_POSES.items():
    bpy.ops.object.empty_add(location=(0, 0, 0)); r_ = bpy.context.object; r_.name = "skl_" + pn
    ball("skl_%s_skull" % pn, (0, 0.0, 1.67), 0.12, BONE, r_, (0.92, 1.0, 1.05))
    jaw = ST.bx("skl_%s_jaw" % pn, (0, 0.05, 1.555), (0.15, 0.11, 0.05), BONE, 0.01); jaw.parent = r_
    ST.bx("skl_%s_teeth" % pn, (0, 0.108, 1.585), (0.11, 0.006, 0.006), HOLE).parent = r_
    pups = []
    for sx in (-1, 1):
        ball("skl_%s_eye%d" % (pn, sx), (0.045 * sx, 0.098, 1.685), 0.033, HOLE, r_, (1.0, 0.55, 1.1))
        pups.append(ball("skl_%s_pup%d" % (pn, sx), (0.045 * sx, 0.118, 1.685), 0.009, PUP, r_))
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.016, depth=0.012, location=(0, 0.112, 1.635), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = "skl_%s_nose" % pn; o.data.materials.append(HOLE); o.parent = r_
    bone_between("skl_%s_neck" % pn, V((0, 0, 1.45)), V((0, 0, 1.56)), 0.035, r_)
    bone_between("skl_%s_spine" % pn, V((0, -0.02, 0.92)), V((0, -0.02, 1.45)), 0.04, r_)
    for k in range(5):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13 - 0.01 * k, minor_radius=0.012, major_segments=20, minor_segments=6, location=(0, 0.02, 1.38 - 0.065 * k))
        o = bpy.context.object; o.name = "skl_%s_rib%d" % (pn, k); o.scale = (1.0, 0.72, 1.0); o.data.materials.append(BONE); o.parent = r_
    bone_between("skl_%s_clav" % pn, V((-SH[0], 0.02, SH[1])), V((SH[0], 0.02, SH[1])), 0.03, r_)
    ST.bx("skl_%s_pelvis" % pn, (0, 0, 0.9), (0.26, 0.1, 0.1), BONE, 0.02).parent = r_
    for sx in (-1, 1):
        bone_between("skl_%s_femur%d" % (pn, sx), V((0.09 * sx, 0, 0.88)), V((0.1 * sx, 0.02, 0.48)), 0.04, r_)
        bone_between("skl_%s_tibia%d" % (pn, sx), V((0.1 * sx, 0.02, 0.48)), V((0.1 * sx, 0, 0.06)), 0.035, r_)
        ST.bx("skl_%s_foot%d" % (pn, sx), (0.1 * sx, 0.06, 0.03), (0.07, 0.16, 0.04), BONE, 0.01).parent = r_
        side = "R" if sx < 0 else "L"; el, hd = (V(p) for p in arms[side]); sh = V((SH[0] * sx, 0, SH[1]))
        if pn == "throw" and side == "R": hd = el + (el - sh).normalized() * 0.05   # 投げた腕は、ひじから先がない
        bone_between("skl_%s_up%s" % (pn, side), sh, el, 0.035, r_)
        if not (pn == "throw" and side == "R"):
            bone_between("skl_%s_lo%s" % (pn, side), el, hd, 0.03, r_)
            ST.bx("skl_%s_hand%s" % (pn, side), tuple(hd + (hd - el).normalized() * 0.04), (0.06, 0.04, 0.07), BONE, 0.01).parent = r_
    SKL[pn] = r_; SKL_JAW[pn] = (jaw, V(jaw.location)); SKL_PUP[pn] = pups

# ---- おでん（紙のカップ・だいこん・おつゆ）・指の骨のお箸・つめたいお茶の缶・おたま・湯気・こぼれるおつゆ
CUPM = ST.cmat("cup", (0.97, 0.96, 0.93), shade=(0.8, 0.78, 0.74))
SOUPM = ST.cmat("soup", (0.72, 0.5, 0.24), shade=(0.52, 0.34, 0.14), gloss=0.5)
DAIK = ST.cmat("daikon", (0.93, 0.85, 0.62), shade=(0.74, 0.62, 0.4))
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.045, radius2=0.06, depth=0.08); CUP = bpy.context.object; CUP.name = "prop_cup"; CUP.data.materials.append(CUPM); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.056, depth=0.004); SOUP = bpy.context.object; SOUP.name = "prop_soup"; SOUP.data.materials.append(SOUPM)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.032, depth=0.03); DAI = bpy.context.object; DAI.name = "prop_daikon"; DAI.data.materials.append(DAIK)
CHOP = [ST.bx("prop_chop%d" % k, (0, 0, 0), (0.012, 0.012, 0.11), BONE, 0.004) for k in range(2)]
CANM = ST.cmat("can", (0.2, 0.55, 0.32), shade=(0.12, 0.36, 0.2), gloss=0.6)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.03, depth=0.11); CAN = bpy.context.object; CAN.name = "prop_can"; CAN.data.materials.append(CANM)
FROST = []                                                                                 # 缶のつめたい白いもや
for k in range(4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012 + 0.004 * k); o = bpy.context.object; o.name = "prop_frost%d" % k
    o.data.materials.append(ST.cmat("frost%d" % k, (0.85, 0.93, 1.0), shade=(0.7, 0.8, 0.9))); FROST.append(o)
LADLE = ST.bx("prop_ladle", (0, 0, 0), (0.015, 0.015, 0.2), ST.cmat("ladle", (0.7, 0.72, 0.75), shade=(0.45, 0.47, 0.5), gloss=0.6), 0.004)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.03); LBOWL = bpy.context.object; LBOWL.name = "prop_lbowl"; LBOWL.scale = (1, 1, 0.5)
LBOWL.data.materials.append(bpy.data.materials["ladle"])
POUR = strip("prop_pour", SOUPM)                                                           # とぷとぷ：おつゆの流れ
SMOKE = []
for k in range(5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012 + 0.005 * k); o = bpy.context.object; o.name = "prop_smoke%d" % k
    o.data.materials.append(ST.cmat("smoke%d" % k, (0.9, 0.9, 0.92), shade=(0.75, 0.75, 0.78))); SMOKE.append(o)
DRIPS = []                                                                                 # ずずっ：あばら骨のあいだから落ちる、おつゆ
for k in range(10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=5, radius=0.012 + 0.003 * (k % 3)); o = bpy.context.object; o.name = "prop_drip%d" % k
    o.data.materials.append(SOUPM); o.scale = (1, 1, 1.6); DRIPS.append(o)
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.3, depth=0.004); PUDDLE = bpy.context.object; PUDDLE.name = "prop_puddle"; PUDDLE.data.materials.append(SOUPM)
ARMB = ST.bx("prop_armbone", (0, 0, 0), (0.035, 0.035, 0.34), BONE, 0.01)                    # 骨ブーメラン（ひじから先）
# ---- カタカタ地震で落ちる物（たなから）
rnd = random.Random(38)
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 C1・F1）：ドアの外、小さなぼうずの影。大きな目がひとつだけ光る（一つ目小僧）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
def spart(nm, loc, size):
    o = ST.bx(nm, loc, size, SILM, 0.02); o.parent = SKEL; return o
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.2, location=(0, 0, 0.98)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.24, radius2=0.12, depth=0.62, location=(0, 0, 0.5)); o = bpy.context.object; o.name = "sk_body"; o.data.materials.append(SILM); o.parent = SKEL
for sx in (-1, 1): spart("sk_leg", (0.07 * sx, 0, 0.1), (0.06, 0.06, 0.2))
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.11, location=(0, 0.17, 1.0)); o = bpy.context.object; o.name = "sk_eye"   # 大きな目（店の中＝カメラのほうを見る＝ +Y 向き）
o.data.materials.append(emit_mat("sk_eye", (1.0, 0.85, 0.2), 14.0)); o.scale = (1, 0.5, 1); o.parent = SKEL
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -8.5, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.95, 0.85, 0.65), 2.2)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("skl_"): o.visible_shadow = False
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "skl_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow", "prop_smoke", "prop_frost", "prop_pour", "prop_drip", "prop_puddle", "prop_soup", "sk_eye"))
    and not (o.name.startswith("skl_") and ("_pup" in o.name or "_eye" in o.name or "_teeth" in o.name or "_nose" in o.name))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith("skl_"): return 0.0035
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
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
F_C = V((1.62, 1.82, 0))                                     # レジの前（ガイコツ）
CAKE_P = V((1.62, 2.45, 1.05))                               # カウンターの上のおでん（カップの中心）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb38 と同じ）
def skl_state(t):
    """(行列, ポーズ, 見えるか, 話しているか, ふるえの強さ)"""
    look = flat(F_C, REI0); pn = "hug"
    if t < NANBON: pn = "offer"
    if IPPON - 0.1 <= t < COLD: pn = "chop"
    if UAA - 0.05 <= t < KAIRIKI: pn = "hug"
    if KAIRIKI <= t < D1 + 0.6: pn = "throw"
    if D1 + 0.6 <= t < HODEN - 0.1: pn = "hug"
    if HODEN - 0.1 <= t < LED - 0.1: pn = "quake"
    if LED - 0.1 <= t < HIT3 - 0.1: pn = "hug"
    if HIT3 - 0.1 <= t < KO + 0.3: pn = "drink"
    if t >= KO + 0.3: pn = "calm"
    sh = 0.006                                                                # いつも少しカタカタ（寒い）
    if UAA - 0.05 <= t < KAIRIKI or HODEN - 0.1 <= t < LED - 0.1: sh = 0.03   # つめたい！・カタカタ地震
    if t >= HIT2: sh = 0.006 * max(0.0, 1 - (t - HIT2) / 1.0)                 # 温まって、ふるえが止まる
    jx = sh * (1 if int(t * 24) % 2 else -1); jz = sh * 0.4 * (1 if int(t * 24 + 1) % 2 else -1)
    vis = t < TAG - 0.1
    return Matrix.Translation(F_C + V((jx, 0, jz))) @ rot_to(look), pn, vis, mouth("skl", t), sh
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C)
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if LED + 1.2 <= t < HIT2: pn = "ladle"
    if HIT3 - 0.1 <= t < TAG: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, F_C)
    if COLD - 0.2 <= t < UAA + 0.3: p = SHIN0 + V((-0.35, -0.05, 0))                 # となりから、つめたいお茶をさし出す
    cv = ISSAI - 0.05 <= t < ISSAI + 0.8
    of = COLD - 0.2 <= t < UAA + 0.3
    fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1) or (UAA + 0.3 <= t < FIGHT0 + 0.3)
    pn = "cover" if cv else ("offer" if of else ("flail" if fl else "idle"))
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def frk_head(t): return skl_state(twos(t))[0] @ V((0, 0, 1.64))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.85, 2.75, 1.35)), V((1.62, 1.82, 1.42)), 22)                      # カウンターの中から：ふるえるガイコツと、おでんのカップ
SIDE_CAM = (V((1.15, 0.95, 1.8)), V((1.62, 3.0, 1.35)), 20)                         # 横から：骨ブーメラン（腕の骨がレイへ）
ZAP_CAM = (V((2.5, 2.7, 1.15)), V((1.65, 1.9, 1.7)), 16)                         # カウンターの中から見上げる：カタカタ地震（たなから物が落ちる）
CAKE_FIRE = (V((1.82, 2.78, 1.55)), V((1.52, 2.1, 1.48)), 22)                    # ななめから：指の骨のお箸
CAKE_HIT = (CAKE_P + V((0.38, -0.55, 0.32)), CAKE_P + V((0, 0.2, 0.18)), 24)      # おでんのアップ（向こうにレイ）：とぷとぷ・ふーふー
DRINK_CAM = (V((2.95, 1.35, 1.25)), V((1.62, 1.85, 1.0)), 21)                    # 横から：ずずっ → あばら骨のあいだから、おつゆが床へ
REC_CAM = (V((0.45, 0.35, 1.7)), V((2.0, 3.2, 1.45)), 22)                          # 客側から：ガイコツのうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.75)), 34)                        # レジのうしろから：ドアの外の影
COLD_CAM = (V((0.9, 1.15, 1.75)), V((2.3, 3.1, 1.32)), 22)                          # 客側から：シンがつめたいお茶をさし出す
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:
        u = ramp(t, 0.0, 1.4); c, l, lens = OPEN_CAM
        return c + V((-0.04, -0.1, 0.0)) * u, l, lens, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < ISSAI - 0.1: return CAKE_FIRE + ("ippon",)
    if t < COLD - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < UAA - 0.1: return COLD_CAM + ("cold",)
    if t < KAIRIKI - 0.1:
        c = CU(frk_head(t), flat(F_C, REI0), 1.05, -0.08, -0.12, 24); return c[0], c[1], c[2], "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return ZAP_CAM + ("hoden",)
    if t < HIT1 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < HIT3 - 0.1: return CAKE_HIT + ("hits",)
    if t < ATTAKA - 0.1: return DRINK_CAM + ("drink",)
    if t < RECEIPT - 0.1:
        c = CU(frk_head(t), flat(F_C, REI0), 1.2, -0.1, -0.1, 24); return c[0], c[1], c[2], "ko"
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
    if HODEN <= t < LED - 0.1: s += 0.012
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
    # ガイコツ
    km, kpose, kvis, ktalk, ksh = skl_state(tc)
    for pn, r_ in SKL.items():
        on = pn == kpose and kvis
        for o in r_.children: o.hide_render = not on
        if on: r_.matrix_world = km
    jaw, j0 = SKL_JAW[kpose]
    jaw.location = j0 + V((0, 0, -0.025 if ktalk else 0.0)) + V((0, 0, -0.008 if (ksh > 0.02 and int(t * 24) % 2) else 0.0))
    for pp in SKL_PUP[kpose]:                                                          # 目の光：こわい時は小さく、温まったら大きく
        pp.scale = (0.6, 0.6, 0.6) if ksh > 0.02 else ((1.5, 1.5, 1.5) if t >= KO else (1, 1, 1))
    hand = lambda side: km @ (V(SK_POSES[kpose][side][1]) + (V(SK_POSES[kpose][side][1]) - V(SK_POSES[kpose][side][0])).normalized() * 0.06)
    # おでん：0秒目は両手の上 → カウンター → ずずっ（口へ）→ 胸の前
    cvis = t < NEXT - 0.05
    if tc < NANBON: cpos = (hand("R") + hand("L")) / 2 + V((0, 0, 0.02))
    elif kpose == "drink": cpos = km @ V((0, 0.2, 1.55))
    elif kpose == "calm": cpos = (hand("R") + hand("L")) / 2 + V((0, 0, 0.02))
    else: cpos = CAKE_P
    tilt = math.radians(-55) if kpose == "drink" else 0.0
    CUP.hide_render = SOUP.hide_render = DAI.hide_render = not cvis
    if cvis:
        rot = (km.to_euler() if kpose in ("drink", "calm") or tc < NANBON else (0, 0, 0))
        CUP.location = cpos; CUP.rotation_euler = (tilt, 0, rot[2] if isinstance(rot, tuple) is False else 0)
        SOUP.location = cpos + V((0, 0, 0.032)); SOUP.rotation_euler = CUP.rotation_euler
        DAI.location = cpos + V((0, 0, 0.03)); DAI.rotation_euler = CUP.rotation_euler
        SOUP.hide_render = not cvis or tc >= HIT3 + 0.2
    # 指の骨のお箸：右手に2本
    ch = IPPON + 0.2 <= tc < COLD and kvis
    for k, o in enumerate(CHOP):
        o.hide_render = not ch
        if ch:
            hp = hand("R"); o.location = hp + V((0.012 * (k * 2 - 1), 0.04, 0.05)); o.rotation_euler = (math.radians(-25), math.radians(6 * (k * 2 - 1)), 0)
    # つめたいお茶：シンの右手 → ガイコツがさわる
    cn = COLD - 0.1 <= tc < UAA + 0.5 and svis
    CAN.hide_render = not cn
    if cn: CAN.location = sm @ V((-0.12, 0.56, 1.22))
    for k, o in enumerate(FROST):
        u = (tc - COLD) * 1.5 - 0.25 * k
        on = cn and u > 0
        o.hide_render = not on
        if on: o.location = CAN.location + V((0.02 * math.sin(k * 3 + u * 4), 0, 0.07 + 0.06 * (u % 1)))
    # 骨ブーメラン：ひじから先が、レイへ飛んで、もどる
    bm = KAIRIKI + 0.2 <= tc < D1 + 0.6 and kvis
    ARMB.hide_render = not bm
    if bm:
        st_ = km @ V((-0.3, -0.05, 1.6)); tg = rei_head(tc) + V((0, 0, -0.15))
        u = (tc - KAIRIKI - 0.2) / (D1 - KAIRIKI - 0.2)
        if u <= 1: p = st_.lerp(tg, u) + V((0.35 * math.sin(u * math.pi), 0, 0.25 * math.sin(u * math.pi)))
        else: w = (u - 1) / (0.6 / (D1 - KAIRIKI - 0.2)); p = tg.lerp(st_, min(1, w)) + V((-0.3 * math.sin(min(1, w) * math.pi), 0, 0))
        ARMB.location = p; ARMB.rotation_euler = (tc * 25, 0, tc * 7)
    # おたま・とぷとぷ・湯気・ずずっ（こぼれる）
    ld = rpose == "ladle" and rvis
    LADLE.hide_render = LBOWL.hide_render = not ld
    if ld:
        LADLE.location = rm @ V((-0.06, 0.5, 1.24)); LADLE.rotation_euler = (math.radians(-40), 0, rm.to_euler()[2])
        LBOWL.location = CAKE_P + V((0.0, 0.02, 0.16))
    pr = HIT1 <= tc < HIT1 + 0.45 and cvis
    POUR.hide_render = not pr
    if pr: stretch(POUR, CAKE_P + V((0, 0.02, 0.15)), CAKE_P + V((0, 0, 0.035)), 0.012, 0.012)
    for k, o in enumerate(SMOKE):
        u = tc - HIT2 - 0.05 * k
        on = 0 <= u < 0.9 and cvis and kpose != "drink"
        o.hide_render = not on
        if on: o.location = CUP.location + V((0.012 * math.sin(k * 2 + u * 6), 0, 0.06 + 0.25 * u + 0.02 * k))
    for k, o in enumerate(DRIPS):                                                      # あごから、あばら骨のあいだを通って、床へ
        u = tc - (HIT3 + 0.05 + 0.06 * k)
        on = 0 <= u and tc < RECEIPT and kvis
        o.hide_render = not on
        if on:
            z = max(0.02, 1.52 - 4.9 * (u % 0.45) * (u % 0.45) * 3.5)
            o.location = km @ V((0.03 * math.sin(k * 1.7), 0.07 + 0.01 * (k % 3), z))
    pd = tc >= HIT3 + 0.3 and tc < NEXT - 0.05
    PUDDLE.hide_render = not pd
    if pd:
        g = min(1.0, (tc - HIT3 - 0.3) / 1.2); PUDDLE.location = F_C + V((0, 0.08, 0.004)); PUDDLE.scale = (0.3 + 0.7 * g, 0.25 + 0.55 * g, 1)
    # カタカタ地震：たなから物が落ちる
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
    # 次の客：ドアの外、小さなぼうず（大きな目がひとつ、まばたき）
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.45, -5.6 + 0.1 * ramp(t, NEXT + 0.3, 2.0), 0))) @ Matrix.Diagonal((1.1, 1.1, 1.1, 1))
    eye = bpy.data.objects["sk_eye"]; eye.scale = (1, 0.5, 0.15 if (nb and int((t - NEXT) * 3) % 4 == 3) else 1.0)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.location = CAKE_P + V((0, -0.1, 0.25)); CANDL.data.energy = 14 if (HIT1 <= tc < RECEIPT) else 0   # おでんの湯気の、あたたかいあかり
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("uaa", "kairiki", "hoden", "cold") else ((1.0, 0.82, 0.55) if shot in ("hits", "drink", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0)); RIM.data.energy = 140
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
