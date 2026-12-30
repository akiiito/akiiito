"""
create_kb40.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第40話「横向きで、どうぞ」（塗り壁の再来店）
  python create_kb40.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項・感情の柱 L0。第39話の予告＝塗り壁（第29話に続く再来店）。深夜2時の20秒前、あんまん引換券（期限 2:00）を
  ドアのガラスに押しつける壁 → シンが自動ドアを手でこじあける（禁止）→ ガコン（止まる）→ 技：ぬりぬり（窓をぬりつぶす）・じだんだ → PINCH
  → レイ「…横向きで、どうぞ」（接客技㉕）：くるっ（横向き＝うすい）→ すいっ（ドアを通る）→ ぴっ（1:59:59）→ K.O.（あんまん・とろける目）
  → レシート（入口 横向きで ご来店）→ シン「最初から、横なら…」（時計 2:00:00）→ 決め台詞 → §19 F1：ドアの外に、ざるを持った小さな影。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb40_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB40" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb40_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB40
    LINES = [list(l) for l in KB40]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},  # 店ごと押されて、よろける
    "order": {"R": ((-0.2, 0.2, 1.05), (-0.07, 0.36, 1.13)), "L": ((0.2, 0.2, 1.05), (0.07, 0.36, 1.13))},       # ハンディ端末を両手で持つ
    "give": {"R": ((-0.15, 0.26, 1.22), (-0.04, 0.48, 1.4)), "L": ((0.15, 0.26, 1.22), (0.04, 0.48, 1.4))},       # あんまんを、高くさし出す
    "point": {"R": ((-0.26, 0.18, 1.3), (-0.3, 0.42, 1.38)), "L": ((0.2, 0.02, 1.0), (0.22, 0.04, 0.78))},                                             # 横向き、と手で示す
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "pull": {"R": ((-0.22, 0.25, 1.12), (-0.12, 0.45, 1.1)), "L": ((0.22, 0.25, 1.12), (0.12, 0.45, 1.1))}}   # ドアを手でこじあける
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

# ---- 店の外の顔（外から撮るので、文字のない帯で、天井より上をふさぐ）
ST.bx("facade", (0, -5.07, 3.2), (8.2, 0.06, 0.8), ST.cmat("facadem", (0.94, 0.94, 0.92), shade=(0.7, 0.7, 0.7)))
ST.bx("facade_g", (0, -5.11, 2.92), (8.2, 0.02, 0.14), ST.cmat("facadeg", (0.18, 0.6, 0.32)))
# ---- 塗り壁：大きな灰色の壁・目が2つ・小さい口・小さい足。ローカル原点＝足もと、+Y が顔
WALLM = ST.cmat("nurim", (0.62, 0.6, 0.56), shade=(0.38, 0.36, 0.33))
FOOTM = ST.cmat("nurifoot", (0.45, 0.42, 0.38), shade=(0.28, 0.26, 0.24))
bpy.ops.object.empty_add(location=(0, 0, 0)); NURIO = bpy.context.object; NURIO.name = "nuri_root"
WB = ST.bx("nuri_body", (0, 0, 0.18 + 1.35), (2.9, 0.5, 2.7), WALLM, 0.03); WB.parent = NURIO
for k in range(5):                                                        # ぬったあと（うすい横すじ）
    o = ST.bx("nuri_stripe", (0, 0.252, 0.5 + 0.5 * k), (2.6, 0.006, 0.03), ST.cmat("nuristr", (0.55, 0.53, 0.5))); o.parent = NURIO
FEET = []
for sx in (-0.7, 0.7):
    o = ST.bx("nuri_foot", (sx, 0.05, 0.09), (0.36, 0.42, 0.18), FOOTM, 0.03); o.parent = NURIO; FEET.append((o, sx))
NEYES = []
for k in range(2):
    e, _ = decal_plane("nuri_eye%d" % k, A("nuri_eye_base.png")); NEYES.append(e)
NMOUTH, _ = decal_plane("nuri_mouth", A("nuri_mouth_base.png"))
# ---- 小物：ハンディ端末・あんまん・引換券（文字は入れない。文字は画面の字幕で）
TERM = ST.bx("prop_term", (0, 0, 0), (0.09, 0.05, 0.17), ST.cmat("termm", (0.2, 0.22, 0.26), shade=(0.1, 0.1, 0.12)), 0.01)
TSCR = ST.bx("prop_termscr", (0, 0, 0), (0.07, 0.004, 0.08), emit_mat("termscr", (0.4, 0.8, 1.0), 2.0), 0.0)
BEAM = ST.bx("prop_beam", (0, 0, 0), (0.008, 1.0, 0.008), emit_mat("beamm", (1.0, 0.2, 0.15), 6.0), 0.0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.09, location=(0, 0, 0)); BUN = bpy.context.object
BUN.name = "prop_bun"; BUN.data.materials.append(ST.cmat("bunm", (0.98, 0.97, 0.93), shade=(0.82, 0.8, 0.75))); BUN.scale = (1, 1, 0.8)
COUPON = ST.bx("prop_coupon", (0, 0, 0), (0.62, 0.012, 0.32), ST.cmat("couponm", (0.99, 0.97, 0.88), shade=(0.85, 0.82, 0.72)), 0.01)
CSTRIPE = ST.bx("prop_cstripe", (0, 0, 0), (0.62, 0.014, 0.07), ST.cmat("cstripem", (0.95, 0.45, 0.2)), 0.0)
# ---- 技1「ぬりぬり」：窓ガラスの内側に、壁と同じ灰色が下からぬられていく
PAINTM = ST.cmat("paintm", (0.6, 0.58, 0.54), shade=(0.4, 0.38, 0.35))
PAINT = []
for xa, xb in ((-4.0, -2.0), (-2.0, 0.6), (2.4, 4.0)):
    o = ST.bx("prop_paint", ((xa + xb) / 2, ST.Y0 + 0.035, 0.5), (xb - xa - 0.08, 0.01, 1.0), PAINTM, 0.0); PAINT.append(o)
# ---- 次の客の影（§19 F1）：ドアの外に、ざるを持った小さな、背中を丸めた影（小豆洗い）。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); AZU = bpy.context.object; AZU.name = "azu_root"
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.32, radius2=0.14, depth=0.8, location=(0, 0, 0.4)); o = bpy.context.object
o.name = "azu_body"; o.data.materials.append(SILM); o.parent = AZU; o.rotation_euler = (math.radians(12), 0, 0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.16, location=(0, 0.1, 0.9)); o = bpy.context.object
o.name = "azu_head"; o.data.materials.append(SILM); o.parent = AZU
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.24, depth=0.08, location=(0, 0.3, 0.55)); o = bpy.context.object
o.name = "azu_zaru"; o.data.materials.append(SILM); o.parent = AZU
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.022, location=(0.06 * sx, 0.24, 0.93)); o = bpy.context.object
    o.name = "azu_eye%d" % sx; o.data.materials.append(emit_mat("azu_eye%d" % sx, (1.0, 0.85, 0.3), 8.0)); o.parent = AZU; o.scale = (1.3, 0.6, 0.8)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.95, 0.85, 0.65), 6.0)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "nuri", "azu", "facade"))]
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
     "nuri_eye", "nuri_mouth", "prop_termscr", "prop_beam", "azu_eye", "frglow"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "nuri", "azu", "facade")): return 0.004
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
DOOR_C = V((1.5, -5.0, 0))
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_IN = V((2.75, -3.05, 0))                                 # ドアの近く（K.O. から：横向きの壁の顔の前）
SHIN0 = V((1.55, -4.3, 0))                                   # ドアの前
SHIN_SIDE = V((-0.7, -3.7, 0))
SHIN_WAIT = V((2.75, -3.85, 0))                              # はじめ：ドアの右横                               # じだんだのあと、よける
NURI_P = V((1.5, -5.78, 0))                                  # ドアの外
NURI_IN = V((1.5, -3.15, 0))                                 # 横向きで、店の中へ
def nuri_state(t):
    """(行列, 見えるか, 目, 口, 横向き)"""
    p = NURI_P.copy(); yaw = 0.0; squash = 0.0; sq_z = 1.0; eye = "base"; mo = "base"
    if t < UAA:
        p.y += 0.2                                                          # ガラスに、顔を押しつける
        eye = "blink" if blink(t, 4) else "base"
        if IPPON <= t < ISSAI: eye = "shock"
        if COLD + 0.8 <= t < UAA: eye = "dizzy" if t < COLD + 1.3 else "base"   # ガコン
        squash = 0.04 + 0.02 * math.sin(t * 3)
    elif t < HIT1:
        p.y += 0.2 * (1 - ramp(t, UAA, 0.3)); eye = "shock" if t < UAA + 0.7 else "base"
        if HODEN <= t < LED + 0.4: p.z = 0.05 * abs(math.sin((t - HODEN) * 14)); eye = "shock" if int(t * 6) % 2 else "base"   # じだんだ
        if LED + 0.4 <= t: eye = "shy"
    else:
        yaw = -math.pi / 2 * ramp(t, HIT1, 0.35)                            # くるっ：顔が +X（レイの方）を向く。うすい横向き
        u = ramp(t, HIT2 - 0.1, 0.6); p = NURI_P.lerp(NURI_IN, u)
        if HIT2 - 0.1 <= t < HIT2 + 0.6: sq_z = 0.8                           # ドアの高さに、ちぢむ
        eye = "shock" if t < HIT1 + 0.3 else "base"
        if t >= HIT3: eye = "base"
        if t >= KO: eye = "happy"; mo = "bun"; squash = -0.05 * ramp(t, KO, 0.3) + 0.03 * math.sin((t - KO) * 9) * (1 - ramp(t, KO + 0.6, 0.6))
        if t >= ATTAKA + 1.5: eye = "blink" if blink(t, 5) else "happy"
    m = Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((1 + squash * 0.4, 1 - squash, (1 - squash * 0.5) * sq_z, 1))
    return m, t < NEXT - 0.05, eye, mo, yaw
def door_open(t):
    op = 0.0
    if ISSAI + 0.2 <= t < COLD + 0.8: op = 0.12 * ramp(t, ISSAI + 0.2, 0.4) + 0.03 * math.sin(t * 40)   # 手でこじあける
    if HIT1 - 0.2 <= t < HIT3 + 0.3: op = ramp(t, HIT1 - 0.2, 0.3)          # 全開
    if HIT3 + 0.3 <= t: op = 1.0 - ramp(t, HIT3 + 0.3, 0.5)
    return op
def rei_state(t):
    pn = "idle"; p = REI0; look = flat(REI0, DOOR_C)
    if HODEN + 0.3 <= t < HODEN + 1.0: pn = "stagger"
    if LED + 0.6 <= t < HIT1: pn = "point"
    if t >= HIT1 - 0.05:                                                  # ドアの近く（カット）
        p = REI_IN; look = NX_ = V((-1, 0, 0))
        if HIT2 + 0.2 <= t < KO: pn = "order"
        elif KO <= t < ATTAKA + 0.6: pn = "give"
        else: pn = "idle" if t < HIT2 + 0.2 else pn
        if t >= RECEIPT - 0.1: look = V((-0.6, 0.8, 0)).normalized()
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0.copy(); look = flat(SHIN0, DOOR_C); pn = "idle"
    if t < ISSAI: p = SHIN_WAIT.lerp(SHIN0, ramp(t, ISSAI - 0.5, 0.4)); look = flat(p, DOOR_C)   # はじめはドアの横（冒頭の絵をふさがない）
    if ISSAI <= t < COLD + 0.8: pn = "pull"; p.y -= 0.35 * ramp(t, ISSAI, 0.3)
    if COLD + 0.8 <= t < COLD + 1.6: pn = "flail"; p.y += 0.3 * ramp(t, COLD + 0.8, 0.2)   # ガコン：はじかれる
    if UAA <= t < HODEN + 0.4 and pn == "idle": pn = "flail" if SHIN2 - 0.1 <= t < SHIN2 + 1.0 else "idle"
    if t >= HODEN + 0.4:
        u = ramp(t, HODEN + 0.4, 0.5); p = SHIN0.lerp(SHIN_SIDE, u); look = flat(SHIN_SIDE, NURI_IN) if u > 0.9 else flat(SHIN0, SHIN_SIDE)
        if t < HODEN + 1.0: pn = "flail"
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def nuri_face_p(t, z=2.15): return nuri_state(twos(t))[0] @ V((0, 0.26, z))
def paint_h(t): return 0.0 if t < KAIRIKI + 0.1 else 1.8 * ramp(t, KAIRIKI + 0.1, 0.8)   # ぬりぬり（そのまま残る）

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
OPEN_CAM = (V((1.55, -3.3, 1.62)), V((1.5, -5.6, 1.62)), 22)                    # 店の中から：ガラスに顔と引換券を押しつける壁
ISSAI_CAM = (V((2.9, -3.1, 1.5)), V((1.4, -5.0, 1.2)), 24)                       # 横から：ドアをこじあけるシン
UAA_CAM = (V((1.2, -3.7, 2.0)), V((1.5, -5.6, 1.95)), 26)                        # ガラスごしに、壁の目
KAI_CAM = (V((0.4, -0.9, 1.6)), V((0.2, -5.0, 1.15)), 22)                        # 店の中から：窓が下から灰色にぬられる
HODEN_CAM = (V((1.85, 4.3, 1.9)), V((1.45, -5.0, 1.25)), 24)                     # レイのうしろから、ゆれる店とドア
HIT_CAM = (V((3.7, -1.2, 1.75)), V((1.4, -4.5, 1.35)), 22)                       # 店の中：横向きで、すいっと入る壁・端末のレイ
KO_CAM = (V((3.8, -2.3, 2.05)), V((1.75, -3.15, 1.8)), 20)                      # 横向きの壁の顔（+X）・あんまん
REC_CAM = (V((3.6, 0.4, 1.7)), V((1.6, -3.4, 1.5)), 24)                          # 店の中：横向きの壁・レイ・シン
NEXT_CAM = (V((1.5, -1.2, 1.3)), V((1.5, -6.0, 0.9)), 26)                        # ドアの外の、ざるを持った小さな影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1: return OPEN_CAM + ("open",)
    if t < IPPON - 0.1:
        c = CU(rei_head(t), flat(REI0, DOOR_C), 1.05, 0.1, -0.03, 26); return c[0], c[1], c[2], "nanbon"
    if t < ISSAI - 0.1:
        c = CU(shin_head(t), flat(SHIN_WAIT, DOOR_C), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "ippon"
    if t < COLD - 0.1: return ISSAI_CAM + ("issai",)
    if t < UAA - 0.1:
        c = CU(rei_head(t), flat(REI0, DOOR_C), 1.0, -0.08, -0.03, 28); return c[0], c[1], c[2], "cold"
    if t < KAIRIKI - 0.1: return UAA_CAM + ("uaa",)
    if t < SHIN2 - 0.1: return KAI_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, DOOR_C), 0.9, -0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return HODEN_CAM + ("hoden",)
    if t < HIT1 - 0.1:
        c = CU(head(rei_state(LED)[0]), flat(REI0, DOOR_C), 1.0, 0.0, -0.02, 28); return c[0], c[1], c[2], "led"
    if t < KO - 0.05: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1: return KO_CAM + ("ko",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN_SIDE, NURI_IN), 0.95, 0.08, -0.03, 28); return c[0], c[1], c[2], "tanjou"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG)
        c = CU(rei_head(t), V((-0.6, 0.8, 0)), lerp(1.0, 0.9, u), 0.1, -0.03, 26); return c[0], c[1], c[2], "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5; GAKON = COLD + 0.8
HITS = [(GAKON, 0.015, 0.35), (D1, 0.02, 0.5), (D2, 0.02, 0.5), (HIT1, 0.01, 0.25), (HIT2, 0.01, 0.25), (HIT3, 0.012, 0.3), (KO, 0.02, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if HODEN <= t < LED: s += 0.01                                               # じだんだ：店ごと、ゆれる
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    op = door_open(tc)
    for k, (o, p0, d) in enumerate(DOORS):
        o.location = p0 + V((0.85 * d * op, 0, 1.15))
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
    if spose == "flail" or (talking("shin", t) and t < TANJOU): se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 塗り壁
    nm, nvis, eye, mo, yaw = nuri_state(tc)
    NURIO.matrix_world = nm
    for o in NURIO.children:
        if o.type == "MESH": o.hide_render = not nvis
    for o, sx in FEET:                                                           # じだんだ・すいっ：足でちょこちょこ
        act = (HODEN <= tc < LED + 0.4) or (HIT2 - 0.1 <= tc < HIT2 + 0.6)
        lift = 0.07 * max(0.0, math.sin(tc * 18 + (0 if sx < 0 else math.pi))) if act else 0.0
        o.location = (sx, 0.05, 0.09 + lift)
    fwd = (nm.to_3x3() @ PY).normalized(); up = (nm.to_3x3() @ PZ).normalized()
    for k, e_ in enumerate(NEYES):
        e_.hide_render = not nvis
        if nvis:
            plane_at(e_, nm @ V((-0.42 + 0.84 * k, 0.262, 2.15)), fwd, 0.42, 0.42, up)
            face_node(e_.data.materials[0]).image = bpy.data.images.load(A("nuri_eye_%s.png" % eye), check_existing=True)
    NMOUTH.hide_render = not nvis
    if nvis:
        ms = 0.5 if mo == "bun" else 0.34; plane_at(NMOUTH, nm @ V((0, 0.262, 1.62)), fwd, ms, ms, up)
        face_node(NMOUTH.data.materials[0]).image = bpy.data.images.load(A("nuri_mouth_%s.png" % mo), check_existing=True)
    # 引換券：壁の顔の下にはりついている（K.O. で消える）
    con = nvis and tc < KO
    COUPON.hide_render = CSTRIPE.hide_render = not con
    if con:
        COUPON.matrix_world = nm @ Matrix.Translation(V((0, 0.262, 1.12)))
        CSTRIPE.matrix_world = nm @ Matrix.Translation(V((0, 0.266, 1.2)))
    # ハンディ端末・ぴっ・あんまん
    term_on = rvis and rpose == "order"
    TERM.hide_render = TSCR.hide_render = not term_on
    if term_on:
        TERM.matrix_world = rm @ Matrix.Translation(V((0, 0.38, 1.16))) @ Matrix.Rotation(math.radians(-60), 4, "X")
        TSCR.matrix_world = TERM.matrix_world @ Matrix.Translation(V((0, -0.028, 0.02)))
    bm = term_on and HIT3 <= tc < HIT3 + 0.35
    BEAM.hide_render = not bm
    if bm:
        a = rm @ V((0, 0.42, 1.18)); b = nm @ V((0, 0.27, 1.12)); d = b - a
        BEAM.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((1, d.length, 1, 1))
    bun_on = rvis and rpose == "give" and tc < KO + 0.3
    BUN.hide_render = not bun_on
    if bun_on:
        u = ramp(tc, KO, 0.3)
        BUN.matrix_world = Matrix.Translation((rm @ V((0, 0.5, 1.42))).lerp(nm @ V((0, 0.3, 1.62)), u)) @ Matrix.Diagonal((1, 1, 0.8, 1))
    # ぬりぬり
    ph = paint_h(tc)
    for o in PAINT:
        o.hide_render = ph < 0.02 or t >= NEXT - 0.05
        o.scale = (1, 1, max(ph, 0.02)); o.location.z = 0.5 + ph / 2
    # 次の客：ざるを持った小さな影
    nb = t >= NEXT - 0.05
    for o in [AZU] + list(AZU.children):
        if o.type == "MESH": o.hide_render = not nb
    FGLOW.hide_render = not nb
    AZU.matrix_world = Matrix.Translation(V((1.45, -5.75, 0))) @ Matrix.Rotation(0.06 * math.sin(t * 20) if nb else 0, 4, "Y")   # しょきしょき（ゆれる）
    for sx in (-1, 1):
        bpy.data.objects["azu_eye%d" % sx].scale = (1.3, 0.6, 0.12 if (nb and int((t - NEXT) * 3) % 4 == 3) else 0.8)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if t < HIT1 else 0
        DOORL.location = (1.5, -6.6, 2.4)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.7, 0.9, 1.0); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.4, 0.4), (GAKON, 0.5), (D1, 0.6), (D2, 0.6), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.8), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(FR1, NANBON), (TAG, NEXT)]
SPEED = [(0.0, 0.5), (KAIRIKI, KAIRIKI + 0.8), (HODEN, HODEN + 1.0), (NEXT, END)]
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
