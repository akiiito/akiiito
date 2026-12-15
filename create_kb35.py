"""
create_kb35.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第33話「袋は、ご利用ですか」（猫又）
  python create_kb35.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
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
from kb35_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB35" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb35_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB35
    LINES = [list(l) for l in KB35]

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
    "show": {"R": ((-0.2, 0.2, 1.22), (-0.12, 0.46, 1.36)), "L": ((0.2, 0.02, 1.15), (0.22, 0.05, 0.9))},          # 肉まんを、見せる
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},
    "split": {"R": ((-0.2, 0.22, 1.16), (-0.14, 0.44, 1.22)), "L": ((0.2, 0.22, 1.16), (0.14, 0.44, 1.22))},       # 両手で、半分に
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

# ---- 狼男：人のすがた（パーカー・耳・しっぽ）とオオカミのすがた（毛・鼻づら・大きい耳）。体は T.boy をぬりかえる
FUR = (0.52, 0.47, 0.42); HOOD = (0.4, 0.42, 0.5); JEANS = (0.24, 0.3, 0.46)
FURM = ST.cmat("wolffur", FUR, shade=tuple(c * 0.6 for c in FUR))
FURIN = ST.cmat("wolfin", (0.85, 0.75, 0.7), shade=(0.6, 0.5, 0.45))
NOSEM = ST.cmat("wolfnose", (0.06, 0.05, 0.05), shade=(0.02, 0.02, 0.02), gloss=0.6)
HUM_POSES = {"idle": None,
             "shy": {"R": ((-0.18, 0.15, 1.2), (-0.06, 0.25, 1.42)), "L": ((0.2, 0.02, 1.15), (0.22, 0.05, 0.9))}}     # 頭をかく
BEAST_POSES = {"idle": {"R": ((-0.3, 0.12, 1.3), (-0.34, 0.3, 1.5)), "L": ((0.3, 0.12, 1.3), (0.34, 0.3, 1.5))},     # つめを立てて、かまえる
               "howl": {"R": ((-0.32, 0.0, 1.2), (-0.42, 0.05, 0.98)), "L": ((0.32, 0.0, 1.2), (0.42, 0.05, 0.98))},
               "stand": {"R": ((-0.3, 0.06, 1.18), (-0.36, 0.14, 0.95)), "L": ((0.3, 0.06, 1.18), (0.36, 0.14, 0.95))},      # 半分の肉まんを見つめる
               "clawR": {"R": ((-0.2, 0.32, 1.45), (-0.05, 0.66, 1.55)), "L": ((0.3, 0.12, 1.3), (0.34, 0.3, 1.5))},
               "clawL": {"L": ((0.2, 0.32, 1.45), (0.05, 0.66, 1.55)), "R": ((-0.3, 0.12, 1.3), (-0.34, 0.3, 1.5))}}
def ears(nm, parent, big=1.0, z=1.69):
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.055 * big, radius2=0.0, depth=0.15 * big, location=(0.08 * sx, -0.01, z)); o = bpy.context.object
        o.name = nm + "_ear"; o.rotation_euler = (math.radians(-8), math.radians(-12 * sx), math.radians(45)); o.data.materials.append(FURM); o.parent = parent
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.03 * big, radius2=0.0, depth=0.09 * big, location=(0.08 * sx, 0.012, z - 0.005)); o = bpy.context.object
        o.name = nm + "_earin"; o.rotation_euler = (math.radians(-8), math.radians(-12 * sx), math.radians(45)); o.data.materials.append(FURIN); o.parent = parent
def tail_chain(nm, parent, n=11):
    out = []
    for k in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.05 + 0.025 * math.sin(math.pi * k / (n - 1))); o = bpy.context.object
        o.name = "%s_tail%d" % (nm, k); o.data.materials.append(FURM if k < n - 1 else FURIN); bpy.ops.object.shade_smooth(); o.parent = parent
        out.append((o, k))
    return out
def tail_pos(k, t, base=V((0, -0.14, 0.95)), wag=1.0):
    """しっぽ：うしろ・ななめ下へのびて、先が少し上がる。ゆらゆら"""
    u = k / 10.0; sw = 0.08 * wag * math.sin(t * 5.0 + u * 2.0)
    return base + V((0.26 * u + sw * u, -0.05 - 0.3 * u, -0.18 * u + 0.14 * u * u))
HUM = {}; BEAST = {}; TAILS = {}
for pn, arms in HUM_POSES.items():
    r_ = T.boy("hum_" + pn, (0, 0, 0), hair=(0.32, 0.31, 0.34), face="ookami", arms=arms)[0]
    recolor(r_, {"blazer": HOOD, "pants": JEANS, "shirt": (0.85, 0.85, 0.88), "shoe": (0.9, 0.9, 0.92)})
    ears("hum_" + pn, r_); TAILS["hum_" + pn] = tail_chain("hum_" + pn, r_)
    HUM[pn] = r_
for pn, arms in BEAST_POSES.items():
    r_ = T.boy("beast_" + pn, (0, 0, 0), hair=FUR, face="wolf", arms=arms)[0]
    recolor(r_, {"blazer": HOOD, "pants": JEANS, "shirt": (0.85, 0.85, 0.88), "shoe": FUR, "skin": FUR}, hair_gloss=False)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.085, location=(0, 0.14, 1.5)); o = bpy.context.object   # 鼻づら
    o.name = "beast_" + pn + "_snout"; o.scale = (0.62, 1.35, 0.55); o.data.materials.append(FURM); bpy.ops.object.shade_smooth(); o.parent = r_
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.017, location=(0, 0.252, 1.52)); o = bpy.context.object
    o.name = "beast_" + pn + "_nose"; o.data.materials.append(NOSEM); bpy.ops.object.shade_smooth(); o.parent = r_
    for sx in (-1, 1):                                                                                                 # きば
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.01, radius2=0.0, depth=0.035, location=(0.03 * sx, 0.2, 1.455), rotation=(math.pi, 0, 0)); o = bpy.context.object
        o.name = "beast_" + pn + "_fang"; o.data.materials.append(ST.cmat("fang", (0.98, 0.98, 0.95), shade=(0.8, 0.8, 0.8))); o.parent = r_
    ears("beast_" + pn, r_, 1.35, 1.7); TAILS["beast_" + pn] = tail_chain("beast_" + pn, r_)
    BEAST[pn] = r_
# ---- 肉まん：まるい（満月）→ 半分（半月）
NIKUM = ST.cmat("niku", (0.98, 0.96, 0.92), shade=(0.8, 0.76, 0.72))
NIKUIN = ST.cmat("nikuin", (0.7, 0.45, 0.35), shade=(0.5, 0.3, 0.2))
def bun(nm, half=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.06); o = bpy.context.object; o.name = nm
    o.scale = (1.0, 1.0, 0.78); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(NIKUM); o.data.materials.append(NIKUIN)
    if half:
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(half, 0, 0), clear_inner=True, use_fill=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        for p in o.data.polygons:
            if abs(p.normal.x) > 0.99: p.material_index = 1                                                            # 切り口（あん）
    bpy.ops.object.shade_smooth(); return o
BUN = bun("prop_bun"); BUNL = bun("prop_bunL", -1); BUNR = bun("prop_bunR", 1)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.022, radius2=0.004, depth=0.022, location=(0, 0, 0.05)); o = bpy.context.object   # 肉まんの、上のひだ
o.name = "prop_bun_top"; o.data.materials.append(ST.cmat("nikutop", (0.92, 0.88, 0.82), shade=(0.72, 0.66, 0.6))); o.parent = BUN
# ---- 遠ぼえで落ちる物
rnd = random.Random(35)
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：ドアの外、包帯をたらした、ふらふら歩く影（ミイラ）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); MUMMY = bpy.context.object; MUMMY.name = "mum_root"
def mpart(nm, op, **kw):
    op(**kw); o = bpy.context.object; o.name = nm; o.data.materials.append(SILM); o.parent = MUMMY; return o
mpart("mum_body", bpy.ops.mesh.primitive_cylinder_add, vertices=16, radius=0.2, depth=0.85, location=(0, 0, 1.05)).scale = (1, 0.7, 1)
mpart("mum_head", bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=8, radius=0.14, location=(0, 0.02, 1.62))
for sx in (-1, 1):
    mpart("mum_leg", bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=0.08, depth=0.65, location=(0.1 * sx, 0, 0.33))
    o = mpart("mum_arm", bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=0.055, depth=0.6, location=(0.25 * sx, 0.18, 1.25)); o.rotation_euler = (math.radians(-60), 0, 0)
MSTRIPS = []
for k, (x, z, ln) in enumerate(((0.28, 1.0, 0.5), (-0.27, 1.05, 0.42), (0.05, 1.5, 0.55), (-0.1, 0.7, 0.35), (0.14, 0.55, 0.3))):   # たれた包帯
    o = mpart("mum_strip%d" % k, bpy.ops.mesh.primitive_cube_add, size=1, location=(x * 1.25, -0.16, z - ln / 2)); o.scale = (0.08, 0.01, ln * 1.3); MSTRIPS.append((o, x, z, ln))
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -8.5, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "mumglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("mumglow", (0.95, 0.85, 0.65), 2.2)); MGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "mum"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("hum_", "beast_")): o.visible_shadow = False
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "hum_", "beast_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "mumglow"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "hum_", "beast_")): return 0.0045
    if n.startswith(("prop_", "mum")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
HUM_FACE = {pn: bpy.data.materials["hum_%s_facemat" % pn] for pn in HUM}
BEAST_FACE = {pn: bpy.data.materials["beast_%s_facemat" % pn] for pn in BEAST}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
W_C = V((1.62, 1.8, 0))                                      # レジの前（狼男）
BUNS_P = V((1.75, 2.45, 1.035))                              # K.O. のあと：カウンターの上の、半分の肉まん
D1 = HOWL + 1.0; D2 = CLAW + 0.6                             # 技が当たる瞬間（make_reel_kb35 と同じ）
def wolf_state(t):
    """(行列, 'hum'/'beast', ポーズ, 見えるか, 顔, しっぽのふり)"""
    m_ = mouth("wolf", t); look = flat(W_C, REI0); p = W_C.copy(); sc_ = 1.0; wag = 0.6
    if HENSHIN - 0.05 <= t < HIT3:                                                       # オオカミのすがた
        kind = "beast"; pn = "idle"; e = "angrytalk" if m_ else "angry"; wag = 1.5
        pop = ramp(t, HENSHIN - 0.05, 0.25); sc_ = lerp(1.0, 1.12, pop) + 0.05 * math.sin(min(1, pop) * math.pi)
        if t < HENSHIN + 1.0: pn = "howl"; look = Matrix.Rotation(0, 3, "Z") @ look
        if HOWL - 0.1 <= t < HOWL + 1.3: pn = "howl"
        if CLAW - 0.1 <= t < CLAW + 1.1: pn = "clawR" if int(t * 8) % 2 else "clawL"
        if t >= CHOICE - 0.1 and not (CLAW - 0.1 <= t < CLAW + 1.1): pn = "stand"
        if t >= HIT2: e = "dizzy"
        elif t >= HIT1: e = "base"
    else:
        kind = "hum"; pn = "idle"; e = "talk" if m_ else ("blink" if blink(t, 5) else "base")
        if t >= HIT3:
            e = "shytalk" if m_ else "shy"; pn = "shy" if t >= KO else "idle"; sc_ = lerp(1.12, 1.0, ramp(t, HIT3, 0.3))
        elif NIKU + 0.6 <= t < HENSHIN - 0.05: e = "shockc"                              # 肉まんを見てしまう
    vis = t < TAG - 0.1
    tilt = Matrix.Rotation(math.radians(-14), 4, "X") if (kind == "beast" and pn == "howl") else Matrix.Identity(4)   # 上を向いて遠ぼえ
    return Matrix.Translation(p) @ rot_to(look) @ tilt @ Matrix.Diagonal((sc_, sc_, sc_, 1)), kind, pn, vis, e, wag
def rei_state(t):
    pn = "idle"; look = flat(REI0, W_C)
    if NIKU + 0.2 <= t < FIGHT0: pn = "show"
    if D2 <= t < CHOICE: pn = "stagger"
    if HANBUN - 0.1 <= t < KO: pn = "split"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, W_C)
    fl = (MISE - 0.1 <= t < MISE + 1.3) or (D1 <= t < MISE - 0.1)
    pn = "flail" if fl else "idle"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def wolf_head(t): return wolf_state(twos(t))[0] @ V((0, 0, 1.57))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.85, 2.95, 1.6)), V((1.6, 1.68, 1.28)), 24)                       # カウンターの中、ななめから：耳としっぽの出た青年
SIDE_CAM = (V((-1.45, 2.35, 1.75)), V((1.85, 2.4, 1.3)), 22)                    # 横から：遠ぼえ
CLAW_CAM = (V((1.62, 2.9, 1.5)), V((1.62, 1.8, 1.4)), 22)                       # カウンターの中から：三日月ひっかき
TRAY_CAM = (V((2.9, 1.6, 1.85)), V((1.6, 2.7, 1.2)), 28)                        # 狼男の肩ごしに、肉まんを半分にするレイ
REC_CAM = (V((1.6, 0.25, 1.45)), V((1.85, 3.4, 1.85)), 24)                      # 客側から：レイとシン、狼男のしっぽ
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.95)), 34)                      # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NIKU - 0.1:
        u = ramp(t, 0.0, 1.4); c, l, lens = OPEN_CAM
        return c + V((-0.05, 0.08, 0.02)) * u, l + V((0, 0, 0.06)) * u, lens, "open"
    if t < HENSHIN - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "niku"
    if t < HOWL - 0.1:
        c = CU(wolf_head(t), flat(W_C, REI0), 1.05, 0.1, -0.02, 26); return c[0], c[1] + V((0, 0, 0.05)), c[2], "henshin"
    if t < MISE - 0.1: return SIDE_CAM + ("howl",)
    if t < CLAW - 0.1:
        c = CU(shin_head(t), flat(SHIN0, W_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "mise"
    if t < CHOICE - 0.1: return CLAW_CAM + ("claw",)
    if t < HIT1 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "hanbun"
    if t < HIT2 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.75, -0.08)), h + V((0, 0, -0.18)), 26, "hits"   # ぱかっ：半分にする手もと
    if t < KO - 0.05:
        c = CU(wolf_head(t), flat(W_C, REI0), 1.0, -0.1, 0.0, 28); return c[0], c[1], c[2], "hits"   # 半月 → しゅるる（もどる）
    if t < RECEIPT - 0.1:
        c = CU(wolf_head(t), flat(W_C, REI0), 0.95, -0.1, 0.0, 28); return c[0], c[1], c[2], "ko"
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(HENSHIN, 0.015, 0.5), (D1, 0.02, 0.6), (D2, 0.02, 0.5), (HIT1, 0.008, 0.2), (HIT2, 0.008, 0.2), (HIT3, 0.012, 0.3), (KO, 0.018, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if HOWL <= t < HOWL + 1.4: s += 0.01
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
    # 狼男
    wm, kind, wpose, wvis, we, wag = wolf_state(tc)
    for nm_, d_ in (("hum", HUM), ("beast", BEAST)):
        for pn, r_ in d_.items():
            on = kind == nm_ and pn == wpose and wvis; show(r_, on)
            if on:
                r_.matrix_world = wm
                for o, k in TAILS[nm_ + "_" + pn]: o.location = tail_pos(k, t, wag=wag)
    (HUM_FACE if kind == "hum" else BEAST_FACE)[wpose] and set_face((HUM_FACE if kind == "hum" else BEAST_FACE)[wpose], A("face_%s_%s.png" % ("ookami" if kind == "hum" else "wolf", we)))
    # 肉まん：レイの手（見せる）→ 半分に → カウンターの上
    hand = None
    if rpose == "show" and rvis: hand = rm @ V((-0.12, 0.5, 1.4))
    BUN.hide_render = hand is None
    if hand is not None: BUN.location = hand; BUN.rotation_euler = (0, 0, 0)
    sp = rpose == "split" and rvis; ctr = tc >= KO and t < NEXT - 0.05
    for o, sx in ((BUNL, -1), (BUNR, 1)):
        o.hide_render = not (sp or ctr)
        if sp:
            gap = 0.004 + 0.09 * ramp(tc, HIT1 - 0.05, 0.25)
            o.location = rm @ V((0, 0.47, 1.25)) + (rm.to_3x3() @ V((-sx * gap, 0, 0)))
            o.rotation_euler = (0, sx * 0.3 * ramp(tc, HIT1, 0.3), rm.to_euler().z)
        elif ctr: o.location = BUNS_P + V((0.07 * sx, 0, 0)); o.rotation_euler = (0, 0, 0.3 * sx)
    # 遠ぼえ：店じゅうの物が落ちる
    for o, p0, d0, spin in SNACKS:
        u = tc - (HOWL + 0.3 + d0)
        on = HOWL <= tc < CLAW - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # 次の客：ドアの外、ふらふら歩くミイラの影（包帯がゆれる）
    nb = t >= NEXT - 0.05
    for o in MUMMY.children: o.hide_render = not nb
    MGLOW.hide_render = not nb
    for o, x, z, ln in MSTRIPS: o.rotation_euler = (0.25 * math.sin((t - NEXT) * 3 + x * 9), 0, 0)
    sway = 0.06 * math.sin((t - NEXT) * 3.0)
    MUMMY.matrix_world = Matrix.Translation(V((1.45 + sway, -5.5 + 0.12 * ramp(t, NEXT + 0.3, 2.0), 0))) @ rot_to(PY) @ Matrix.Rotation(sway, 4, "Y") @ Matrix.Diagonal((1.2, 1.2, 1.2, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.8, 0.4) if shot in ("henshin", "howl", "claw") else ((1.0, 0.85, 0.65) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0)); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (HENSHIN, 0.8), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
SPEED = [(HOWL, HOWL + 1.0), (CLAW, CLAW + 0.8), (NEXT, END)]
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
