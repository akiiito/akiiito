"""
create_kb50.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第50話「足もとに、ご注意ください」（だいだらぼっち）
  python create_kb50.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型F 日常の異常・L2（あたたかい）。第49話の予告＝だいだらぼっち（ドアより、ずっと大きい客／足あとが、池になる／山を、かついで歩く）
  0.25秒：自動ドアの外に巨大な足がずしん → 水しぶき・ドアの下から水 →「わっ、池！」→ 1.6秒「店まで、あと2歩／ふまれる!?」
  → 2歩目 → レイ「…シン君、看板を」（床がぬれています の黄色い看板・字なし）→ 上から大きな声「…すまんのう。店が、小さくて見えんのじゃ」
  → 技：足があがる（影）・大波 → PINCH → レイ「…足もとに、ご注意ください」（接客技㉞）→ かちっ（看板）・ぴかっ（懐中電灯）・ぺこっ（おじぎ）
  → K.O.（足が止まり、店をまたいでいく）→ レシート → シンが水たまりでつるっ →「…シン君も、足もとに、ご注意ください」→ 答えのカード → 決め台詞
  → §19 F1：ドアの外を、火のついた車輪がころがってくる＝輪入道。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb50_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB50v3" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb50_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB50
    LINES = [list(l) for l in KB50]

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


# ---- 巨人の足（だいだらぼっち）：すね（上は画面の外）＋足。自動ドアの外。顔は出さない
GIANTM = ST.cmat("giantm", (0.55, 0.42, 0.34), shade=(0.32, 0.22, 0.18))
def giant_leg(nm):
    bpy.ops.object.empty_add(location=(0, 0, 0)); r_ = bpy.context.object; r_.name = "gl_" + nm
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.95, depth=9.0, location=(0, 0, 5.0)); o = bpy.context.object; o.name = "gl_%s_shin" % nm; o.data.materials.append(GIANTM); o.parent = r_; bpy.ops.object.shade_smooth()
    o = ST.bx("gl_%s_foot" % nm, (0, 0, 0), (2.2, 3.4, 0.9), GIANTM, 0.35); o.parent = r_; o.location = (0, 0.9, 0.45)
    for k in range(5):   # 足の指（客側＝店のほうを向く）
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.28 - 0.03 * abs(k - 1), location=(-0.8 + 0.4 * k, 2.55, 0.3)); t_ = bpy.context.object
        t_.name = "gl_%s_toe%d" % (nm, k); t_.data.materials.append(GIANTM); t_.parent = r_
    return r_
LEG1, LEG2 = giant_leg("a"), giant_leg("b")
ASPH = ST.cmat("asph", (0.16, 0.17, 0.2), shade=(0.09, 0.1, 0.12))
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, -12.0, -0.01)); o = bpy.context.object; o.name = "outside_ground"; o.scale = (24, 14, 1); o.data.materials.append(ASPH)
# ---- 水：店の中の水たまり（ドアの下から広がる）・外の足あとの池・しぶき
WATM = ST.cmat("watm", (0.55, 0.78, 0.95), shade=(0.35, 0.55, 0.8))
def disc(nm, r):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=0.01, location=(0, 0, 0)); o = bpy.context.object; o.name = nm; o.data.materials.append(WATM); return o
PUD = disc("prop_pud", 1.0); POND1 = disc("prop_pond1", 1.0); POND2 = disc("prop_pond2", 1.0)
SPL = []
for k in range(40):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.035); o = bpy.context.object; o.name = "prop_spl%d" % k; o.data.materials.append(WATM); SPL.append(o)
# ---- 「床がぬれています」の黄色い看板（字は入れない：黒いしまだけ）・懐中電灯と光
YELM = ST.cmat("yelm", (0.98, 0.82, 0.1), shade=(0.8, 0.55, 0.05)); BLKM = ST.cmat("blkm", (0.08, 0.08, 0.08), shade=(0.04, 0.04, 0.04))
bpy.ops.object.empty_add(location=(0, 0, 0)); SIGNP = bpy.context.object; SIGNP.name = "prop_signroot"
for sgn in (-1, 1):
    o = ST.bx("prop_signpanel%d" % (sgn + 1), (0, 0, 0), (0.42, 0.03, 0.62), YELM, 0.01); o.parent = SIGNP; o.location = (0, sgn * 0.1, 0.31); o.rotation_euler = (math.radians(-12 * sgn), 0, 0)
    for z in (0.18, 0.44):
        s_ = ST.bx("prop_signstripe%d%d" % (sgn + 1, int(z * 100)), (0, 0, 0), (0.36, 0.035, 0.05), BLKM, 0.0); s_.parent = SIGNP; s_.location = (0, sgn * (0.1 + 0.012) + sgn * 0.0, z); s_.rotation_euler = (math.radians(-12 * sgn), 0, 0)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.03, depth=0.2, location=(0, 0, 0)); TORCH = bpy.context.object; TORCH.name = "prop_torch"; TORCH.data.materials.append(BLKM)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.9, radius2=0.03, depth=3.0, location=(0, 0, 0)); BEAM = bpy.context.object; BEAM.name = "prop_beam"
BEAM.data.materials.append(emit_mat("beamm", (1.0, 0.95, 0.7), 0.6))
# ---- 次の客の予告（§19 F1）：ドアの外を、火のついた車輪がころがってくる＝輪入道。顔は見せない。小物に文字は入れない
bpy.ops.object.empty_add(location=(0, 0, 0)); WHEEL = bpy.context.object; WHEEL.name = "sk_wheel"
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.12, location=(0, 0, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.name = "sk_rim"; o.data.materials.append(ST.cmat("woodw", (0.25, 0.15, 0.08), shade=(0.12, 0.07, 0.04))); o.parent = WHEEL
for k in range(8):
    o = ST.bx("sk_spoke%d" % k, (0, 0, 0), (0.06, 0.06, 1.9), ST.cmat("woodw2", (0.25, 0.15, 0.08), shade=(0.12, 0.07, 0.04)), 0.0); o.parent = WHEEL; o.rotation_euler = (0, math.radians(22.5 * k), 0)
FLM = emit_mat("flame", (1.0, 0.45, 0.08), 6.0)
for k in range(14):
    a_ = 2 * math.pi * k / 14
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.16, depth=0.5, location=(1.1 * math.cos(a_), 0, 1.1 * math.sin(a_))); o = bpy.context.object; o.name = "sk_fl%d" % k; o.data.materials.append(FLM); o.parent = WHEEL
    o.rotation_euler = (0, math.pi / 2 - a_, 0)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.55, 0.6, 0.8), 1.2)); FGLOW = o
FGLOW.location = (1.45, -16.0, 3.0); FGLOW.scale = (30, 12, 1)
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "gl_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in LEG1.children_recursive + LEG2.children_recursive: o.visible_shadow = True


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
     "prop_spl", "prop_beam", "prop_pud", "prop_pond", "outside_ground"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "sk_", "gl_")): return 0.004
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
DOOR = V((1.5, -5.0, 0))
REI0 = V((0.85, -2.3, 0))                                    # 入口の近く（レジから出てきた）
SHIN0 = V((2.35, -3.0, 0))                                   # 入口の近くで品出し
REI_D = V((1.45, -4.45, 0))                                  # ドアの前（看板・懐中電灯）
SHIN_D = V((2.1, -4.5, 0))                                   # 看板をおいたあと
SIGN_P = V((1.3, -4.6, 0))                                   # 看板の位置（ドアの内側）
FOOT1 = V((1.0, -9.3, 0)); FOOT2 = V((2.75, -8.2, 0))         # 1歩目・2歩目（ドアのすぐ外）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb50 と同じ）
def stomp(t, at, p, h=6.0):
    """足がおりてくる：at で地面"""
    if t < at - 0.25: return p + V((0, 0, h))
    u = ramp(t, at - 0.25, 0.25); return p + V((0, 0, h * (1 - u) ** 2))
def legs(t):
    """(脚1の位置, 脚2の位置)"""
    l1 = stomp(t, STEP1, FOOT1); l2 = stomp(t, STEP2, FOOT2)
    if t >= KAIRIKI:                                          # 3歩目のかまえ：脚1が店の上へあがる
        u = ramp(t, KAIRIKI, 0.9); l1 = FOOT1.lerp(V((1.0, -7.6, 0)), u) + V((0, 0, lerp(0, 3.4, u)))
        if t >= KO:                                           # 止まる → 横へ、店をまたいでいく
            v = ramp(t, KO + 0.4, 1.4); l1 = V((1.0, -7.6, 3.4)).lerp(V((9.0, -6.0, 7.0)), v)
            l2 = FOOT2 + V((0, 0, 0)).lerp(V((7.0, 0, 5.0)), ramp(t, KO + 1.3, 1.2))
    return l1, l2
def dark(t):   # 足の影で店がくらくなる（0〜1）
    return 0.55 * ramp(t, KAIRIKI, 0.6) * (1 - ramp(t, KO + 0.5, 1.0))
def rei_state(t):
    pn = "idle"; p = REI0; look = flat(REI0, DOOR); m_extra = Matrix.Identity(4)
    if t < REI1 - 0.2: look = flat(REI0, SHIN0)
    if D2 <= t < LED - 0.25: pn = "stagger"
    if LED - 0.2 <= t < HIT3 - 0.1:
        pn = "hand"; u = ramp(t, LED + 1.6, 0.6); p = REI0.lerp(REI_D, u); look = flat(p, V((1.45, -9, 0)))
    if HIT3 - 0.1 <= t < KO + 0.6:
        pn = "bow"; p = REI_D; look = NY; m_extra = Matrix.Translation(V((0, 0, 0.95))) @ Matrix.Rotation(math.radians(-32) * min(1, ramp(t, HIT3 - 0.1, 0.25)), 4, "X") @ Matrix.Translation(V((0, 0, -0.95)))
    if t >= KO + 0.6:
        p = REI_D; look = flat(REI_D, SHIN_D) if t < TAG else flat(REI_D, V((1.3, 0.5, 0)))
    return Matrix.Translation(p) @ rot_to(look) @ m_extra, pn, True
def shin_state(t):
    pn = "idle"; p = SHIN0; look = flat(SHIN0, DOOR); m_extra = Matrix.Identity(4); hop = 0.0
    if STEP1 + 0.1 <= t < PROB: pn = "flail"
    if SIGN - 0.9 <= t < SIGN + 0.3:
        pn = "carry"; p = SHIN0.lerp(SHIN_D, ramp(t, SIGN - 0.9, 1.0)); look = flat(SHIN0, SHIN_D)
    elif t >= SIGN + 0.3: p = SHIN_D; look = flat(SHIN_D, V((1.5, -8, 0)))
    if SHIN2 - 0.1 <= t < SHIN2 + 1.0: pn = "flail"
    if t >= RECEIPT: look = flat(SHIN_D, REI_D)
    if TANJOU <= t < NEXT - 0.05:                             # つるっ：うしろへ、しりもち（決め台詞のあいだも、すわったまま）
        pn = "flail"; u = ramp(t, TANJOU, 0.3); p = SHIN_D + V((0.25 * u, 0.2 * u, 0)); look = flat(SHIN_D, REI_D)
        m_extra = Matrix.Translation(V((0, 0, -0.55 * u))) @ Matrix.Rotation(math.radians(-18) * u, 4, "X")
    if pn == "flail": hop = 0.04 * abs(math.sin(10 * t))
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look) @ m_extra, pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_cu(t, dist=0.9, up=0.02, down=0.08, lens=26, side=0.0):
    m = rei_state(twos(t))[0]; h = head(m); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * dist + sd * side + V((0, 0, up)), h + V((0, 0, -down)), lens
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((3.25, -1.5, 1.55)), V((1.3, -6.8, 1.0)), 20)                         # シンのうしろから、自動ドアと外の足
UP_CAM = (V((1.1, -3.2, 0.45)), V((1.7, -7.8, 2.2)), 18)                           # ドアのそばから見上げる：巨大なすね
HIT_CAM = (V((1.0, -2.6, 1.5)), V((1.6, -6.0, 1.0)), 22)                            # レイのうしろから：ドアの前の看板・懐中電灯
REC_CAM = (V((0.3, -1.0, 1.4)), V((1.8, -4.6, 1.0)), 22)                            # 店の中から：レイ・シン・水たまり
NEXT_CAM = (V((1.5, -2.6, 1.2)), V((1.5, -9.0, 1.2)), 24)                           # ドアの外：火の車輪
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if not CAMO and t < 0.38:   # v3（2027-01-02 本人指示）：0秒は顔の寄り（ドア側から、見上げるシンの顔）
        h = shin_head(t); return h + V((-0.05, -0.85, -0.05)), h + V((-0.03, 0, -0.08)), 28, "open"
    if t < REI1 - 0.1: return OPEN_CAM + ("open",)
    if t < SIGN - 0.9:
        return rei_cu(t, 0.9, 0.02, 0.06) + ("rei1",)
    if t < GIANT1 - 0.1: return OPEN_CAM + ("sign",)
    if t < FIGHT0 - 0.35: return UP_CAM + ("giant",)
    if t < SHIN2 - 0.1: return UP_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        h = shin_head(t); d = flat(SHIN_D, V((1.0, -2.0, 0))); return h + d * 0.85 + V((0, 0, -0.02)), h + V((0, 0, -0.05)), 28, "shin2"
    if t < LED - 0.1:
        return rei_cu(t, 0.95, 0.02, 0.08) + ("hoden",)
    if t < HIT1 - 0.6:
        return rei_cu(t, 0.9, -0.02, 0.12) + ("led",)
    if t < KO - 0.1: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1: return (V((0.55, -1.7, 1.35)), V((1.75, -6.2, 1.55)), 22) + ("ko",)   # v3 修正（2027-01-02 本人指示）：胸の高さ（下から見上げない）
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < OCHI + 0.2: return REC_CAM + ("tanjou",)
    if t < TAG - 0.1:   # オチ：レイの顔（画面の下半分）
        return rei_cu(t, 1.0, 0.3, -0.28, 26, 0.1) + ("ochi",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); return rei_cu(t, lerp(1.25, 1.1, u), -0.1, 0.06, 26, 0.22) + ("tagline",)
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(STEP1, 0.03, 0.5), (STEP2, 0.03, 0.5), (D1, 0.015, 0.5), (D2, 0.016, 0.5), (HIT1, 0.004, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.004, 0.3), (KO, 0.01, 0.4), (TANJOU + 0.3, 0.01, 0.3)]
HITS = [(a_, g_ * 2.5, d_) for a_, g_, d_ in HITS]   # v3：揺れを強く
SNAP = [a_ for a_, g_, d_ in HITS if g_ >= 0.02]
STOPS = SNAP
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
SPLASHES = [(STEP1, V((1.5, -5.4, 0.1)), 1.0), (STEP2, V((1.8, -5.3, 0.1)), 1.0), (HODEN + 0.3, REI0 + V((0, -0.5, 0.3)), 0.8), (TANJOU + 0.3, SHIN_D + V((0.2, 0.2, 0.05)), 0.6)]

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
BASE_E = {}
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
    if HODEN + 0.4 <= tc < LED - 0.25: e = "closed"                                     # 水をかぶって、目をとじたまま淡々
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc); svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "shock" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 巨人の脚
    l1, l2 = legs(tc); nb = t >= NEXT - 0.05
    LEG1.location = l1; LEG2.location = l2; hide_tree(LEG1, nb); hide_tree(LEG2, nb)
    # 水：外の池（足をあげたあとに見える）・店の中の水たまり
    POND1.location = FOOT1 + V((0, 0.9, 0.012)); s1 = 2.0 * ramp(tc, STEP1, 0.4); POND1.scale = (max(s1, 0.01) * 1.2, max(s1, 0.01) * 1.7, 1); POND1.hide_render = s1 < 0.02 or nb
    POND2.location = FOOT2 + V((0, 0.9, 0.012)); s2 = 2.0 * ramp(tc, STEP2, 0.4); POND2.scale = (max(s2, 0.01) * 1.2, max(s2, 0.01) * 1.7, 1); POND2.hide_render = s2 < 0.02 or nb
    g = 0.5 * ramp(tc, STEP1 + 0.2, 1.2) + 0.4 * ramp(tc, STEP2 + 0.2, 1.0) + 0.5 * ramp(tc, HODEN, 0.5)
    PUD.location = (1.5, -4.85 + 0.45 * g, 0.006); PUD.scale = (max(g, 0.01) * 0.9, max(g, 0.01) * 0.55, 1); PUD.hide_render = g < 0.02 or nb
    for o in SPL: o.hide_render = True
    k = 0
    for at, c, s in SPLASHES:
        if at <= tc < at + 0.6:
            u = (tc - at) / 0.6
            for j in range(int(18 * s)):
                if k >= len(SPL): break
                o = SPL[k]; k += 1; a_ = j * 2.39996
                o.location = c + V((math.cos(a_) * 0.9 * u * s, math.sin(a_) * 0.5 * u * s, (1.4 * s * u - 1.6 * u * u) + 0.05 * (j % 3))); o.hide_render = False
    # 看板：シンがかかえる → ドアの内側
    son = SIGN - 0.9 <= tc < NEXT - 0.05; hide_tree(SIGNP, not son)
    if son:
        if tc < SIGN + 0.3: SIGNP.matrix_world = sm @ Matrix.Translation(V((0, 0.42, 0.62))) @ Matrix.Rotation(math.radians(90), 4, "Z")
        elif HIT1 - 0.2 <= tc < HIT1 + 0.3:   # かちっ：レイがドアの前へ出す
            u = ramp(tc, HIT1 - 0.2, 0.3); SIGNP.matrix_world = Matrix.Translation(SIGN_P.lerp(V((1.4, -4.85, 0)), u)) @ Matrix.Rotation(math.radians(90), 4, "Z")
        elif tc >= HIT1 + 0.3: SIGNP.matrix_world = Matrix.Translation(V((1.4, -4.85, 0))) @ Matrix.Rotation(math.radians(90), 4, "Z")
        else: SIGNP.matrix_world = Matrix.Translation(SIGN_P) @ Matrix.Rotation(math.radians(90), 4, "Z")
    # 懐中電灯：LED から手に。ぴかっ（HIT2）で光がドアの外の足へ
    ton = LED - 0.2 <= tc < KO + 0.6; TORCH.hide_render = not ton
    if ton:
        hp = rm @ V((-0.1, 0.55, 1.2)); TORCH.location = hp; tgt = l1 + V((0, 0.8, 0.4)) if tc < KO else V((1.4, -8, 0.5))
        TORCH.rotation_euler = (tgt - hp).to_track_quat("Z", "Y").to_euler()
    bon = HIT2 <= tc < KO + 0.4; BEAM.hide_render = not bon
    if bon:
        hp = rm @ V((-0.1, 0.55, 1.2)); tgt = l1 + V((0, 0.8, 0.4)); d = tgt - hp
        BEAM.location = hp + d.normalized() * 1.5; BEAM.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler()
    # 次の客：火の車輪が、ころがってくる
    WHEEL.location = V((lerp(-3.0, 1.5, ramp(t, NEXT + 0.2, 1.0)), -8.0, 1.25)); WHEEL.rotation_euler = (0, t * 4.0, 0)
    hide_tree(WHEEL, not nb)
    FGLOW.hide_render = False
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        dk = 1 - dark(tc)
        for l in LIGHT_RIG:
            if l.name not in BASE_E: BASE_E[l.name] = l.data.energy
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25 * dk
        DOORL.data.energy = (160 if nb else 40); DOORL.location = (1.5, -6.8, 2.2)
        DOORL.data.color = (1.0, 0.55, 0.2) if nb else (0.8, 0.85, 1.0)
        for o in CEIL: o.data.color = (0.72, 0.95, 0.93); o.data.energy = 62            # v3：青緑の店内
        CANDL.data.energy = 55; CANDL.data.color = (1.0, 0.66, 0.35); CANDL.location = V((1.5, 2.9, 1.9))   # v3：暖色のレジ
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("giant", "kairiki", "ko") else (1.0, 0.82, 0.55)
        RIM.data.energy =  1.3 * (200 if shot in ("giant", "kairiki", "ko") else 140) * dk
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
        KEY.data.energy = BASE_E.get(KEY.name, KEY.data.energy) * dk
    return shot

IMPS = [(STEP1, 0.6), (STEP2, 0.6), (D1, 0.6), (D2, 0.6), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.5), (KO, 0.6), (TANJOU + 0.3, 0.4), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, REI1), (OCHI, TAG), (TAG, NEXT)]
SPEED = [(KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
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

