"""
create_kb33.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第33話「袋は、ご利用ですか」（猫又）
  python create_kb33.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型A 格闘・L1。第32話の予告＝猫又。尺25.0秒・0秒目に一番おかしい絵（2026-12-13 ユーザー指示）
  0秒目：二本足で立つ、しっぽ2本のねこが、レジにねこ缶を12こ「…ねこ缶、12こ」→「…袋は、ご利用ですか」→「いらん」（見つめたまま缶を落とす）
  → 技：おとし技・ねこパンチ百連 → PINCH → §19 C2（A ねこじゃらし／B 紙袋）→ レイ「…袋、ご用意しました」（接客技⑱）
  → がさっ・じーっ・すっぽり → K.O.（袋にとびこむ。しっぽ2本だけ出ている）→「…いる」→ レシート＋シン「袋に、負けた…」→ 決め台詞
  → §19 F1：ドアの外に、両手を前にのばして跳ぶ影（おふだ・ぼうし）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb33_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB33" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb33_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB33
    LINES = [list(l) for l in KB33]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},  # ねこパンチに、よろける
    "bag": {"R": ((-0.2, 0.22, 1.12), (-0.18, 0.44, 1.12)), "L": ((0.2, 0.22, 1.12), (0.18, 0.44, 1.12))},       # 紙袋の口を、両手で広げる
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

# ---- 猫又：二本足で立つ、灰色のねこ（白いむね・三角の耳・しっぽ2本）。体は T.boy を毛の色にぬりかえる
FUR = (0.56, 0.56, 0.62)
NEKO_POSES = {"idle": {"R": ((-0.25, 0.12, 1.15), (-0.13, 0.3, 1.22)), "L": ((0.25, 0.12, 1.15), (0.13, 0.3, 1.22))},   # 両手（前足）を胸の前で丸める
              "push": {"R": ((-0.22, 0.26, 1.16), (-0.12, 0.55, 1.05)), "L": ((0.25, 0.12, 1.15), (0.13, 0.3, 1.22))},  # 前足で、缶をちょいちょい
              "punchR": {"R": ((-0.2, 0.3, 1.36), (-0.08, 0.62, 1.4)), "L": ((0.25, 0.12, 1.2), (0.14, 0.28, 1.3))},    # ねこパンチ（右）
              "punchL": {"L": ((0.2, 0.3, 1.36), (0.08, 0.62, 1.4)), "R": ((-0.25, 0.12, 1.2), (-0.14, 0.28, 1.3))},    # ねこパンチ（左）
              "crouch": {"R": ((-0.22, 0.2, 1.0), (-0.12, 0.42, 0.98)), "L": ((0.22, 0.2, 1.0), (0.12, 0.42, 0.98))}}   # 袋を見つめて、かまえる
NEKO = {}; NTAILS = {}
FURM = ST.cmat("nekofur", FUR, shade=tuple(c * 0.62 for c in FUR))
WHITEM = ST.cmat("nekowhite", (0.97, 0.97, 0.97), shade=(0.78, 0.8, 0.86))
PINKM = ST.cmat("nekopink", (0.95, 0.6, 0.65), shade=(0.7, 0.4, 0.45))
def tail_chain(nm, parent, side, n=13):
    out = []
    for k in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.046 - 0.0012 * k); o = bpy.context.object
        o.name = "%s_tail%d" % (nm, k); o.data.materials.append(FURM if k < n - 1 else WHITEM); bpy.ops.object.shade_smooth(); o.parent = parent
        out.append((o, k, side))
    return out
def tail_pos(k, side, t, base=V((0, -0.16, 0.86)), sc=1.0):
    """しっぽ：うしろへ出て、上へ立ち、先が少しまがる。左右にゆらゆら"""
    u = k / 12.0; sw = 0.06 * math.sin(t * 3.0 + side * 1.3 + u * 2.0)
    return base + V((side * (0.05 + 0.1 * u) + sw * u, -0.06 - 0.16 * u, 0.03 + 0.3 * u * u)) * sc
for pn, arms in NEKO_POSES.items():
    r_ = T.boy("neko_" + pn, (0, 0, 0), hair=FUR, face="neko", arms=arms)[0]
    recolor(r_, {"blazer": FUR, "pants": FUR, "skin": FUR, "shoe": FUR, "shirt": (0.97, 0.97, 0.97)}, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith(("neko_" + pn + "_bang",)): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.13, location=(0, 0.08, 1.1)); o = bpy.context.object   # 白いむね
    o.name = "neko_" + pn + "_chest"; o.scale = (0.95, 0.5, 1.6); o.data.materials.append(WHITEM); bpy.ops.object.shade_smooth(); o.parent = r_
    for sx in (-1, 1):                                                                                              # 三角の耳
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.065, radius2=0.0, depth=0.13, location=(0.085 * sx, -0.005, 1.71)); o = bpy.context.object
        o.name = "neko_" + pn + "_ear"; o.rotation_euler = (0, math.radians(-14 * sx), math.radians(45)); o.data.materials.append(FURM); o.parent = r_
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.035, radius2=0.0, depth=0.08, location=(0.085 * sx, 0.02, 1.7)); o = bpy.context.object
        o.name = "neko_" + pn + "_earin"; o.rotation_euler = (0, math.radians(-14 * sx), math.radians(45)); o.data.materials.append(PINKM); o.parent = r_
    NTAILS[pn] = tail_chain("neko_" + pn, r_, -1) + tail_chain("neko_" + pn, r_, 1)
    NEKO[pn] = r_
# ---- 小物：ねこ缶12こ・おとし技で落ちる物・紙袋・袋の中のねこ（耳と顔としっぽ）
rnd = random.Random(33)
CANM = [ST.cmat("can%d" % k, c, shade=tuple(x * 0.65 for x in c), gloss=0.5) for k, c in enumerate(((0.3, 0.55, 0.9), (0.95, 0.45, 0.4), (0.95, 0.8, 0.3)))]
CANS = []
for k in range(12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.034, depth=0.05); o = bpy.context.object; o.name = "prop_can%d" % k
    o.data.materials.append(CANM[k % 3])
    p0 = V((1.4 + 0.075 * (k % 6), 2.3 + 0.075 * ((k // 6) % 2), 1.04)) if k < 12 else V((0, 0, 0))
    CANS.append((o, p0, rnd.uniform(-3, 3)))
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
KRAFT = ST.cmat("kraft", (0.82, 0.62, 0.4), shade=(0.6, 0.42, 0.26))
KRAFTIN = ST.cmat("kraftin", (0.62, 0.45, 0.28), shade=(0.42, 0.3, 0.18))
bpy.ops.object.empty_add(location=(0, 0, 0)); BAG = bpy.context.object; BAG.name = "prop_bag"
BW, BD, BH = 0.38, 0.26, 0.42
for nm, loc, size in (("front", (0, BD / 2, BH / 2), (BW, 0.008, BH)), ("back", (0, -BD / 2, BH / 2), (BW, 0.008, BH)),
                      ("left", (-BW / 2, 0, BH / 2), (0.008, BD, BH)), ("right", (BW / 2, 0, BH / 2), (0.008, BD, BH)), ("bottom", (0, 0, 0.004), (BW, BD, 0.008))):
    o = ST.bx("prop_bag_" + nm, loc, size, KRAFT, 0.0); o.parent = BAG
o = ST.bx("prop_bag_inner", (0, 0, BH * 0.5), (BW - 0.03, BD - 0.03, BH * 0.96), KRAFTIN, 0.0); o.parent = BAG
bpy.ops.object.empty_add(location=(0, 0, 0)); BAGCAT = bpy.context.object; BAGCAT.name = "prop_bagcat"     # 袋の中のねこ：頭（耳・顔）
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.13, location=(0, 0, 0)); o = bpy.context.object
o.name = "prop_bagcat_head"; o.data.materials.append(FURM); bpy.ops.object.shade_smooth(); o.parent = BAGCAT
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.06, radius2=0.0, depth=0.12, location=(0.08 * sx, -0.005, 0.15)); o = bpy.context.object
    o.name = "prop_bagcat_ear"; o.rotation_euler = (0, math.radians(-14 * sx), math.radians(45)); o.data.materials.append(FURM); o.parent = BAGCAT
BCFACE, _ = decal_plane("prop_bagcatface", A("face_neko_content.png"))
BTAILS = tail_chain("prop_bagcat", BAGCAT, -1) + tail_chain("prop_bagcat", BAGCAT, 1)
# ---- 次の客の予告（§19 F1）：ドアの外に、両手を前にのばした、ぼうしの影（おでこに、おふだ）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); KYON = bpy.context.object; KYON.name = "kyon_root"
def kpart(nm, op, m=SILM, **kw):
    op(**kw); o = bpy.context.object; o.name = nm; o.data.materials.append(m); o.parent = KYON; return o
kpart("kyon_body", bpy.ops.mesh.primitive_cylinder_add, vertices=16, radius=0.24, depth=1.0, location=(0, 0, 0.95)).scale = (1, 0.7, 1)
kpart("kyon_legs", bpy.ops.mesh.primitive_cylinder_add, vertices=12, radius=0.18, depth=0.45, location=(0, 0, 0.23))
kpart("kyon_head", bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=8, radius=0.15, location=(0, 0.02, 1.6))
kpart("kyon_hat", bpy.ops.mesh.primitive_cylinder_add, vertices=16, radius=0.17, depth=0.12, location=(0, 0, 1.76))
kpart("kyon_brim", bpy.ops.mesh.primitive_cylinder_add, vertices=16, radius=0.21, depth=0.02, location=(0, 0, 1.7))
for sx in (-1, 1):
    o = kpart("kyon_arm", bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=0.06, depth=0.6, location=(0.17 * sx, 0.32, 1.32)); o.rotation_euler = (math.radians(90), 0, 0)
kpart("kyon_ofuda", bpy.ops.mesh.primitive_cube_add, m=ST.cmat("ofuda", (0.95, 0.85, 0.3), shade=(0.7, 0.6, 0.15)), size=1, location=(0, 0.16, 1.55)).scale = (0.07, 0.01, 0.2)
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "kyon"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("neko_"): o.visible_shadow = False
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "neko_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "prop_bagcatface", "prop_ring"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "neko_")): return 0.0045
    if n.startswith(("prop_", "kyon")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
NEKO_FACE = {pn: bpy.data.materials["neko_%s_facemat" % pn] for pn in NEKO}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
NK_C = V((1.62, 1.8, 0))                                     # レジの前（猫又）
BAG_P = V((2.3, 2.42, 1.012))                               # K.O. のあと：カウンターの上の紙袋
D1 = POI + 1.0; D2 = PUNCH + 0.6                             # 技が当たる瞬間（make_reel_kb33 と同じ）
def neko_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("neko", t)
    pn = "idle"; p = NK_C.copy(); look = flat(NK_C, REI0); sc_ = 1.0
    e = "talk" if m_ else ("blink" if blink(t, 5) else "base")
    if t < FUKU - 0.1: pn = "push" if t > 0.9 else "idle"                          # 0秒目：缶をならべて、ちょいちょい
    if IRAN - 0.1 <= t < IRAN + 1.0: pn = "push"                                     # 見つめたまま、缶を落とす
    if POI - 0.1 <= t < OTOSA: pn = "push" if int(t * 6) % 2 else "idle"; e = "talk" if m_ else "base"
    if PUNCH - 0.1 <= t < GOYOU - 0.6:
        pn = "punchR" if int(t * 12) % 2 else "punchL"; e = "talk" if m_ else "shockc"
        if t >= PUNCH + 1.1: pn = "idle"; e = "base"
    if GOYOU - 0.1 <= t < KO:
        e = "shock" if t >= HIT1 else "base"
        if t >= HIT1: pn = "crouch"
        if t >= HIT2: e = "shockc"
        if t >= HIT3:                                                               # すっぽり：袋へとびこむ
            u = ramp(t, HIT3, KO - HIT3 - 0.05)
            bagw = REI0 + V((0, 0.44 - 0.02, 0))
            p = NK_C.lerp(V((bagw.x, bagw.y - 0.25, 0)), u); p.z = 0.9 * math.sin(math.pi * min(1, u * 0.9)) + 0.3 * u; sc_ = lerp(1.0, 0.35, u)
    vis = t < KO
    m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Diagonal((sc_, sc_, sc_, 1))
    return m, pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, NK_C)
    if D2 <= t < CHOICE: pn = "stagger"
    if GOYOU - 0.1 <= t < KO: pn = "bag"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, NK_C)
    fl = (OTOSA - 0.1 <= t < OTOSA + 1.3) or (D1 <= t < OTOSA - 0.1)
    if t >= KO: look = flat(SHIN0, BAG_P)
    pn = "flail" if fl else "idle"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def neko_head(t): return neko_state(twos(t))[0] @ V((0, 0, 1.57))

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
OPEN_CAM = (V((1.5, 2.95, 1.48)), V((1.66, 1.8, 1.25)), 24)                     # カウンターの中から：缶をならべる、二本足のねこ（しっぽ2本）
IRAN_CAM = (V((2.7, 2.45, 1.3)), V((1.62, 1.9, 1.42)), 22)                     # ななめから：見つめたまま、缶を落とす
SIDE_CAM = (V((-1.45, 2.35, 1.75)), V((1.85, 2.4, 1.25)), 22)                    # 横から：おとし技
PUNCH_CAM = (V((1.62, 2.9, 1.5)), V((1.62, 1.8, 1.3)), 22)                       # カウンターの中から：ねこパンチ
TRAY_CAM = (V((1.0, 1.55, 1.85)), V((1.6, 2.6, 1.15)), 28)                       # ねこの肩ごしに、袋を広げるレイ
BAG_CAM = (V((2.2, 1.3, 1.55)), V((2.3, 2.45, 1.3)), 28)                       # 客側から：カウンターの上の袋（しっぽ2本）
REC_CAM = (V((1.6, 0.25, 1.45)), V((1.85, 3.4, 1.85)), 24)                       # 客側から：レイとシン、袋
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.9)), 34)                        # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < FUKU - 0.1:
        u = ramp(t, 0.0, 1.4); c, l, lens = OPEN_CAM
        return c + V((0.0, 0.1, 0.03)) * u, l + V((0, 0, 0.08)) * u, lens, "open"
    if t < IRAN - 0.1:
        c = CU(rei_head(t), flat(REI0, NK_C), 1.1, 0.1, -0.05, 28); return c[0], c[1] + V((0, 0, 0.08)), c[2], "fuku"
    if t < POI - 0.1: return IRAN_CAM + ("iran",)
    if t < OTOSA - 0.1: return SIDE_CAM + ("poi",)
    if t < PUNCH - 0.1:
        c = CU(shin_head(t), flat(SHIN0, NK_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "otosa"
    if t < CHOICE - 0.1: return PUNCH_CAM + ("punch",)
    if t < HIT1 - 0.1:
        c = CU(rei_head(t), flat(REI0, NK_C), 1.25, 0.0, 0.0, 26); return c[0], c[1] + V((0, 0, -0.16)), c[2], "goyou"
    if t < KO - 0.05: return TRAY_CAM + ("hits",)
    if t < RECEIPT - 0.1: return BAG_CAM + ("ko",)
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(D1, 0.015, 0.4), (D2, 0.02, 0.5), (HIT1, 0.008, 0.2), (HIT2, 0.008, 0.2), (HIT3, 0.012, 0.3), (KO, 0.018, 0.4)]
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
    # 猫又
    nm_, npose, nvis, ne = neko_state(tc)
    for pn, r_ in NEKO.items():
        on = pn == npose and nvis; show(r_, on)
        if on:
            r_.matrix_world = nm_
            for o, k, side in NTAILS[pn]: o.location = tail_pos(k, side, t)
    set_face(NEKO_FACE[npose], A("face_neko_%s.png" % ne))
    # ねこ缶：0秒目はカウンターの上。「いらん」で1こ落とす。おとし技で、ぜんぶ落ちる
    for k, (o, p0, spin) in enumerate(CANS):
        if k == 11: t0 = IRAN + 0.5
        else: t0 = POI + 0.25 + 0.06 * k
        u = tc - t0; o.hide_render = tc >= GOYOU - 0.1
        if u <= 0: o.location = p0; o.rotation_euler = (0, 0, 0)
        else:
            z = p0.z - 4.9 * u * u
            if z <= 0.04: z = 0.04; o.rotation_euler = (math.pi / 2, 0, spin)
            else: o.rotation_euler = (spin * u, 0, 0)
            o.location = (p0.x - 0.6 * u, p0.y - 0.5 * u, z)
    # おとし技：店じゅうの物が落ちる
    for o, p0, d0, spin in SNACKS:
        u = tc - (POI + 0.2 + d0)
        on = POI <= tc < PUNCH - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # 紙袋：レイが両手で広げる → K.O. のあと、カウンターの上（しっぽ2本と耳が出ている）
    bag_hand = rpose == "bag" and rvis
    bag_ctr = tc >= KO and t < NEXT - 0.05
    for o in [BAG] + list(BAG.children): o.hide_render = not (bag_hand or bag_ctr)
    if bag_hand: BAG.matrix_world = rm @ Matrix.Translation(V((0, 0.44, 0.95))) @ Matrix.Rotation(math.radians(-25), 4, "X")
    elif bag_ctr:
        wob = 0.04 * math.sin(tc * 20) * max(0.0, 1 - (tc - KO) / 0.8)
        BAG.matrix_world = Matrix.Translation(BAG_P) @ Matrix.Rotation(wob, 4, "Y")
    cat_on = bag_ctr
    for o in [BAGCAT] + list(BAGCAT.children): o.hide_render = not cat_on
    BCFACE.hide_render = not (cat_on and tc >= RECEIPT - 0.1)
    if cat_on:
        rise = ramp(tc, RECEIPT - 0.1, 0.5)                                   # レシートのころ、顔を出す
        hz = lerp(BH - 0.02, BH + 0.06, rise)
        BAGCAT.matrix_world = Matrix.Translation(BAG_P + V((0, 0, hz))) @ rot_to(flat(BAG_P, V((1.75, 0.2, 0))))
        for o, k, side in BTAILS: o.location = tail_pos(k, side, t, base=V((0, -0.08, -0.22)), sc=1.35)
        hp = BAGCAT.matrix_world @ V((0, 0.128, 0.0))
        plane_at(BCFACE, hp, BAGCAT.matrix_world.to_3x3() @ PY, 0.2, 0.15)
    # 次の客：ドアの外の影（ぴょん、ぴょん）
    nb = t >= NEXT - 0.05
    for o in KYON.children: o.hide_render = not nb
    hop = abs(math.sin((t - NEXT) * 4.0)) * 0.25 if nb else 0.0
    KYON.matrix_world = Matrix.Translation(V((1.45, -5.45 + 0.15 * ramp(t, NEXT + 0.4, 1.6), hop))) @ rot_to(PY) @ Matrix.Diagonal((1.3, 1.3, 1.3, 1))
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

IMPS = [(0.2, 0.4), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
SPEED = [(POI, POI + 1.0), (PUNCH, PUNCH + 0.8), (NEXT, END)]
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
