"""
create_kb39.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第39話「2つ目、半額です」（一つ目小僧）
  python create_kb39.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ・L1。第38話の予告＝一つ目小僧。尺25.3秒・0秒目に一番おかしい絵（身近なコンビニの、異常がひとつ）
  0秒目：カウンターから頭だけ出た、背の低い小僧。顔のまん中の大きな目がひとつ、まばたきせずにレイを見る。目薬の箱を両手で差し出す「…目薬、ください」
  → レイ「…2つ目、半額です」→「…目、ひとつなので」→ シン「ひとつ！？」→ シン「2つ買うほうが、お得ですよ！」（新人の押し売り）
  →「…うぅ」→ 技：大つぶの涙・じーっ → PINCH → レイ「…1滴、おさしします」（接客技㉔）→ ぽたっ・ぱちっ・きらっ → K.O.
  →「…よく、見える」→ レシート＋シン「1滴で、足りるんだ…」→ 決め台詞 → §19 C6（まばたき、何回？＝3回）＋F1：ドアの外に、大きな壁の影（ぬりかべ）。
  まばたきは BLINKS の3回だけ（ほかの時は、まばたきしない）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb39_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB39" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb39_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB39
    LINES = [list(l) for l in KB39]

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
    "drop": {"R": ((-0.14, 0.32, 1.38), (-0.04, 0.58, 1.42)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},     # 右手の目薬を、小僧の目の上へ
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


# ---- 一つ目小僧：T.boy を小さく（0.78倍）。そり頭（髪の帽子を、青みのある肌色に）・茶色の着物・紺のはかま・ぞうり。顔は face_hitotsu_*
HS = 0.78
HTO_POSES = {"offer": {"R": ((-0.2, 0.2, 1.2), (-0.06, 0.4, 1.36)), "L": ((0.2, 0.2, 1.2), (0.06, 0.4, 1.36))},      # 目薬の箱を、両手で差し出す
             "idle": {"R": ((-0.22, 0.12, 1.12), (-0.14, 0.3, 1.04)), "L": ((0.22, 0.12, 1.12), (0.14, 0.3, 1.04))},
             "cry": {"R": ((-0.24, 0.15, 1.3), (-0.08, 0.2, 1.52)), "L": ((0.24, 0.15, 1.3), (0.08, 0.2, 1.52))},      # 目をこする
             "throw": {"R": ((-0.28, 0.05, 1.5), (-0.3, 0.12, 1.78)), "L": ((0.28, 0.05, 1.5), (0.3, 0.12, 1.78))},    # 両手をあげて、わーん
             "stare": {"R": ((-0.2, 0.0, 1.12), (-0.2, 0.02, 0.88)), "L": ((0.2, 0.0, 1.12), (0.2, 0.02, 0.88))},      # 気をつけ・じーっ
             "happy": {"R": ((-0.2, 0.15, 1.1), (-0.04, 0.3, 1.08)), "L": ((0.2, 0.15, 1.1), (0.04, 0.3, 1.08))}}     # 手を前で組む
HTO = {}
for pn, arms in HTO_POSES.items():
    r_ = T.boy("hto_" + pn, (0, 0, 0), hair=(0.78, 0.8, 0.88), face="hitotsu", arms=arms)[0]
    recolor(r_, {"blazer": (0.66, 0.46, 0.26), "pants": (0.2, 0.22, 0.36), "shirt": (0.96, 0.95, 0.9), "shoe": (0.55, 0.4, 0.24)}, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith(("hto_" + pn + "_tuft", "hto_" + pn + "_bang")): bpy.data.objects.remove(o)
    HTO[pn] = r_

# ---- 目薬（箱・びん）・涙・にらみの光・目薬の1滴・きらきら
BOXM = ST.cmat("dropbox", (0.95, 0.96, 0.98), shade=(0.75, 0.78, 0.84))
BOXB = ST.cmat("dropboxb", (0.25, 0.55, 0.95), shade=(0.15, 0.35, 0.7))
def dbox(nm):
    o = ST.bx(nm, (0, 0, 0), (0.07, 0.025, 0.11), BOXM, 0.004)
    b = ST.bx(nm + "b", (0, 0.0, 0.02), (0.072, 0.027, 0.035), BOXB, 0.002); b.parent = o; return o
BOX1 = dbox("prop_box1"); BOX2 = dbox("prop_box2")                                         # 1つ目（小僧）・2つ目（シンがすすめる）
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.014, depth=0.06); BOTTLE = bpy.context.object; BOTTLE.name = "prop_bottle"; BOTTLE.data.materials.append(BOXM)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.012, radius2=0.003, depth=0.025); NOZ = bpy.context.object; NOZ.name = "prop_noz"; NOZ.data.materials.append(BOXB)
TEARM = emit_mat("tear", (0.45, 0.72, 1.0), 0.9)
TEARS = []
for k in range(7):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=7, radius=0.05 + 0.012 * (k % 3)); o = bpy.context.object; o.name = "prop_tear%d" % k
    o.data.materials.append(TEARM); o.scale = (1, 1, 1.35); bpy.ops.object.shade_smooth(); TEARS.append(o)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.012); DROP = bpy.context.object; DROP.name = "prop_drop"; DROP.data.materials.append(TEARM); DROP.scale = (1, 1, 1.4)
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.3, depth=0.004); PUDDLE = bpy.context.object; PUDDLE.name = "prop_puddle"; PUDDLE.data.materials.append(ST.cmat("puddle", (0.62, 0.8, 0.95), shade=(0.45, 0.6, 0.78), gloss=0.6))
BEAMM = emit_mat("beam", (1.0, 0.3, 0.25), 3.0)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.015, radius2=0.07, depth=1.0); BEAM = bpy.context.object; BEAM.name = "prop_beam"; BEAM.data.materials.append(BEAMM)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.022, radius2=0.0, depth=0.004); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- じーっで、たなが揺れて物が落ちる
rnd = random.Random(39)
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：ドアの外を、ふさぐ大きな壁の影（ぬりかべ）。小さな目がふたつ。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
o = ST.bx("sk_wall", (0, 0, 1.0), (1.15, 0.45, 2.0), SILM, 0.05); o.parent = SKEL
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.06, location=(0.2 * sx, 0.24, 1.55)); o = bpy.context.object; o.name = "sk_eye%d" % sx
    o.data.materials.append(emit_mat("sk_eye%d" % sx, (1.0, 0.85, 0.3), 10.0)); o.scale = (1, 0.4, 0.7); o.parent = SKEL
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "hto_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_tear", "prop_drop", "prop_beam", "prop_star", "sk_eye"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "hto_")): return 0.0045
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
HTO_FACE = {pn: bpy.data.materials["hto_%s_facemat" % pn] for pn in HTO}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.62, 2.9, 0))                                    # 目薬をさす時：カウンターの奥のふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
F_C = V((1.62, 2.02, 0))                                     # レジの前（小僧。カウンターのすぐ前）
CAKE_P = V((1.5, 2.45, 1.01))                                # カウンターの上の目薬の箱
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb39 と同じ）
HSC = Matrix.Diagonal((HS, HS, HS, 1))
EYE_H = 1.6                                                  # 目の高さ（体の座標・倍率前）
def blinking(t): return any(b <= t < b + 0.2 for b in BLINKS)
def hto_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("hto", t); look = flat(F_C, REI0); pn = "idle"; tilt = 0.0
    if t < NANBON - 0.05: pn = "offer"
    cry = UAA - 0.05 <= t < KAIRIKI or SHIN2 - 0.1 <= t < HODEN - 0.1 or D2 + 0.4 <= t < HIT1 - 0.3
    if cry: pn = "cry"
    if KAIRIKI <= t < D1 + 0.4: pn = "throw"
    if HODEN - 0.1 <= t < D2 + 0.4: pn = "stare"
    if HIT1 - 0.3 <= t < HIT2 + 0.2: pn = "stare"; tilt = 0.12                 # 上を向いて、目薬を待つ
    if t >= HIT2 + 0.2: pn = "happy"
    if blinking(t): e = "blink"
    elif HODEN - 0.1 <= t < D2 + 0.4: e = "staretalk" if m_ else "stare"
    elif cry or KAIRIKI <= t < D1 + 0.4: e = "crytalk" if m_ else "cry"
    elif HIT3 <= t < KO + 0.5: e = "sparkle"
    elif t >= KO + 0.5: e = "happytalk" if m_ else "happy"
    else: e = "talk" if m_ else "base"
    bob = 0.0
    if pn in ("cry", "throw"): bob = 0.008 * math.sin(t * 50)
    vis = t < TAG - 0.1
    return Matrix.Translation(F_C + V((bob, 0, 0))) @ rot_to(look) @ HSC @ Matrix.Rotation(-tilt, 4, "X"), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C); p = REI0
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if LED + 1.2 <= t < HIT2 + 0.1:
        pn = "drop"; p = REI0.lerp(REI_D, ramp(t, LED + 1.2, 0.5))
    elif HIT2 + 0.1 <= t < HIT3 + 0.4: p = REI_D.lerp(REI0, ramp(t, HIT2 + 0.1, 0.5))
    if HIT3 + 0.4 <= t < TAG: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, F_C)
    if COLD - 0.2 <= t < UAA + 0.3: p = SHIN0 + V((-0.35, -0.05, 0))                 # となりから、2つ目の目薬をさし出す
    cv = ISSAI - 0.05 <= t < ISSAI + 0.75
    of = COLD - 0.2 <= t < UAA + 0.3
    fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1) or (UAA + 0.3 <= t < FIGHT0 + 0.3)
    pn = "cover" if cv else ("offer" if of else ("flail" if fl else "idle"))
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def hto_eye(t): return hto_state(twos(t))[0] @ V((0, 0.14, EYE_H))
def frk_head(t): return hto_state(twos(t))[0] @ V((0, 0, 1.57))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.67, 2.75, 1.32)), V((1.62, 2.02, 1.16)), 24)                       # レイの目の高さ：カウンターから頭だけ出た小僧と、大きな目
SIDE_CAM = (V((1.2, 1.1, 1.45)), V((1.62, 3.0, 1.35)), 20)                         # 小僧の肩ごしに：涙がレイへ
ZAP_CAM = (V((2.55, 1.6, 1.45)), V((1.7, 2.5, 1.32)), 18)                        # カウンターごしに見下ろす：じーっ（にらみ）
CAKE_FIRE = (V((1.5, 2.72, 1.28)), V((1.62, 2.02, 1.2)), 26)                         # ななめから：目、ひとつなので
CAKE_HIT = (V((1.8, 2.6, 1.22)), V((1.62, 2.02, 1.36)), 22)                         # 横から：レイの目薬と、上を向いた小僧の目
DRINK_CAM = (V((1.66, 2.75, 1.4)), V((1.62, 2.02, 1.2)), 30)                        # 上から：きらきらの目
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)                          # 客側から：小僧のうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
COLD_CAM = (V((1.05, 1.15, 1.45)), V((2.3, 3.1, 1.3)), 22)                          # 小僧の肩ごしに：シンが2つ目をさし出す
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:
        u = ramp(t, 0.0, 1.4); c, l, lens = OPEN_CAM
        return c + V((0.0, -0.12, -0.03)) * u, l, lens, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < ISSAI - 0.1: return CAKE_FIRE + ("ippon",)
    if t < COLD - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < UAA - 0.1: return COLD_CAM + ("cold",)
    if t < KAIRIKI - 0.1:
        e = hto_eye(t); return e + V((0.05, 0.75, 0.12)), e + V((0, 0, -0.08)), 26, "uaa"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return ZAP_CAM + ("hoden",)
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < HIT3 - 0.1: return CAKE_HIT + ("hits",)
    if t < ATTAKA - 0.1: return DRINK_CAM + ("drink",)
    if t < RECEIPT - 0.1:
        e = hto_eye(t); return e + V((0.05, 0.8, 0.15)), e + V((0, 0, -0.1)), 26, "ko"
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(UAA, 0.008, 0.4), (D1, 0.026, 0.6), (D2, 0.02, 0.5), (HIT1, 0.004, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.006, 0.3), (KO, 0.014, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if HODEN <= t < LED - 0.1: s += 0.006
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
    # 一つ目小僧（まばたきは BLINKS だけ：twos ではなく、その時刻で見る）
    hm, hpose, hvis, he = hto_state(tc)
    if blinking(t) and hvis: he = "blink"
    elif he == "blink": he = "base"
    for pn, r_ in HTO.items():
        on = pn == hpose and hvis; show(r_, on)
        if on: r_.matrix_world = hm
    set_face(HTO_FACE[hpose], A("face_hitotsu_%s.png" % he))
    hand = lambda side: hm @ V(HTO_POSES[hpose][side][1])
    # 目薬の箱：0秒目は小僧の両手 → カウンター。2つ目はシンの手
    BOX1.hide_render = not (t < NEXT - 0.05)
    if tc < NANBON - 0.05: BOX1.location = (hand("R") + hand("L")) / 2 + V((0, 0.03, 0.05)); BOX1.rotation_euler = hm.to_euler()
    else: BOX1.location = CAKE_P + V((0, 0, 0.055)); BOX1.rotation_euler = (0, 0, 0)
    b2 = COLD - 0.1 <= tc < UAA + 0.3 and svis
    BOX2.hide_render = not b2
    if b2: BOX2.location = sm @ V((-0.12, 0.56, 1.24)); BOX2.rotation_euler = sm.to_euler()
    # 目薬のびん：レイの右手
    bt = rpose == "drop" and rvis
    BOTTLE.hide_render = NOZ.hide_render = not bt
    tip = rm @ V((-0.04, 0.62, 1.4))
    if bt:
        BOTTLE.location = tip + V((0, 0, 0.05)); BOTTLE.rotation_euler = (0, 0, 0)
        NOZ.location = tip + V((0, 0, 0.008)); NOZ.rotation_euler = (math.pi, 0, 0)
    eye = hm @ V((0, 0.14, EYE_H))
    dr = HIT1 - 0.15 <= tc < HIT1 + 0.1 and hvis
    DROP.hide_render = not dr
    if dr: DROP.location = tip.lerp(eye, ramp(tc, HIT1 - 0.15, 0.25))
    # 大つぶの涙：目から、レイへ（ばしゃっ）→ カウンターに水たまり
    for k, o in enumerate(TEARS):
        u = (tc - KAIRIKI - 0.15 - 0.07 * k) / (D1 - KAIRIKI - 0.15)
        on = 0 <= u <= 1.05 and hvis
        o.hide_render = not on
        if on:
            tg = rei_head(tc) + V((0.12 * math.sin(k * 2.1), 0, -0.25 + 0.05 * (k % 3)))
            o.location = eye.lerp(tg, min(1, u)) + V((0, 0, 0.35 * math.sin(min(1, u) * math.pi)))
    pd = D1 <= tc < NEXT - 0.05
    PUDDLE.hide_render = not pd
    if pd: g = min(1.0, (tc - D1) / 0.5); PUDDLE.location = V((1.62, 2.75, 1.012)); PUDDLE.scale = (0.2 + 0.3 * g, 0.15 + 0.2 * g, 1)
    # じーっ：目から、レイへ赤い光
    bm = HODEN + 0.1 <= tc < LED - 0.1 and hvis
    BEAM.hide_render = not bm
    if bm:
        tg = rei_head(tc) + V((0, 0, -0.1)); dv = tg - eye
        BEAM.matrix_world = Matrix.Translation((eye + tg) / 2) @ dv.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1 + 0.15 * math.sin(t * 40), 1 + 0.15 * math.sin(t * 40), dv.length, 1))
    # きらっ：目のまわりに星
    for k, o in enumerate(STARS):
        on = HIT3 <= tc < KO + 0.6 and hvis
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - HIT3) * 3; o.location = eye + V((0.12 * math.cos(a), 0.05, 0.1 * math.sin(a) + 0.02))
            o.rotation_euler = (math.pi / 2, 0, a); s_ = 0.7 + 0.5 * abs(math.sin((tc - HIT3) * 9 + k)); o.scale = (s_, s_, 1)
    # じーっ：たなが揺れて物が落ちる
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
    # 次の客：ドアの外をふさぐ壁（ドアは開かない）。目がまばたき
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.75 + 0.06 * ramp(t, NEXT + 0.3, 1.5), 0)))
    for sx in (-1, 1):
        bpy.data.objects["sk_eye%d" % sx].scale = (1, 0.4, 0.12 if (nb and int((t - NEXT) * 3) % 4 == 3) else 0.7)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.location = eye + V((0, 0.2, 0.2)); CANDL.data.energy = 10 if (HIT3 <= tc < KO + 0.8) else 0   # きらきらの、あたたかいあかり
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("uaa", "kairiki", "cold") else ((1.0, 0.5, 0.45) if shot == "hoden" else ((1.0, 0.82, 0.55) if shot in ("hits", "drink", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0))); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (UAA, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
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
