"""
create_kb36.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第36話「ご自宅用ですか」（ミイラ）
  python create_kb36.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型C 接客一本・L0。第35話の予告＝ミイラ。尺25.0秒・0秒目に一番おかしい絵（2026-12-13 ユーザー指示）
  0秒目：包帯がほどけて、ドアの外までのびているミイラが「…ラップ、ひとつ」→「…ご自宅用ですか」→「…自分用、です」
  → シンが包帯を引っぱる（くるくる回る）→「ウゥゥ…」→ 技：包帯ムチ・砂あらし → PINCH → レイ「…プレゼント用に、お包みします」（接客技㉑）
  → くるくる・きゅっ（リボン）・ぺたっ（シール）→ K.O.（プレゼントになる）→「…これは、いい」→ レシート＋シン「お客さまを、包んじゃった…」→ 決め台詞
  → §19 F1：ドアの外に、頭の平らな大きな影（首にボルト）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb36_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB36" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb36_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB36
    LINES = [list(l) for l in KB36]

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
    "wrap": {"R": ((-0.2, 0.22, 1.16), (-0.17, 0.44, 1.2)), "L": ((0.2, 0.22, 1.16), (0.17, 0.44, 1.2))},          # 両手で、包装紙のロール
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "pull": {"R": ((-0.2, 0.25, 1.12), (-0.06, 0.5, 1.08)), "L": ((0.2, 0.25, 1.12), (0.06, 0.5, 1.08))}}    # 包帯を引っぱる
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

# ---- ミイラ：体は T.boy を包帯の色にぬりかえ、輪（巻いた包帯）とたれた包帯を足す。髪は頭の包帯（うしろのかたまり）だけ残す
BANDC = (0.93, 0.89, 0.78)
BAND = ST.cmat("band", BANDC, shade=(0.72, 0.66, 0.55))
BAND2 = ST.cmat("band2", (0.86, 0.81, 0.69), shade=(0.66, 0.6, 0.5))
MUM_POSES = {"idle": {"R": ((-0.24, 0.1, 1.2), (-0.26, 0.28, 1.1)), "L": ((0.24, 0.1, 1.2), (0.26, 0.28, 1.1))},
             "reach": {"R": ((-0.2, 0.25, 1.32), (-0.17, 0.52, 1.33)), "L": ((0.2, 0.25, 1.32), (0.17, 0.52, 1.33))},     # 両手を前に
             "spin": {"R": ((-0.38, 0.0, 1.32), (-0.62, 0.0, 1.3)), "L": ((0.38, 0.0, 1.32), (0.62, 0.0, 1.3))},
             "storm": {"R": ((-0.3, 0.05, 1.55), (-0.38, 0.08, 1.8)), "L": ((0.3, 0.05, 1.55), (0.38, 0.08, 1.8))},
             "down": None}
def ring(nm, parent, loc, r, minor, sc=(1, 1, 1), rot=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=minor, major_segments=32, minor_segments=6, location=loc, rotation=rot)
    o = bpy.context.object; o.name = nm; o.scale = sc; o.data.materials.append(mat or BAND2); bpy.ops.object.shade_smooth(); o.parent = parent; return o
MUM = {}
for pn, arms in MUM_POSES.items():
    r_ = T.boy("mum_" + pn, (0, 0, 0), hair=BANDC, face="mummy", arms=arms)[0]
    recolor(r_, {"blazer": BANDC, "pants": BANDC, "shirt": BANDC, "shoe": (0.8, 0.74, 0.62), "skin": BANDC}, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith(("mum_" + pn + "_tuft", "mum_" + pn + "_bang", "mum_" + pn + "_collar")): bpy.data.objects.remove(o)
    for k, z in enumerate((0.98, 1.1, 1.22, 1.32)):                                   # 胴に巻いた包帯
        ring("mum_%s_wt%d" % (pn, k), r_, (0, 0, z), 0.155, 0.009, (1.0, 0.72, 1.0), (math.radians(4 * (-1) ** k), 0, 0))
    for sx in (-1, 1):
        for k, z in enumerate((0.18, 0.4, 0.62, 0.84)):                               # 足に巻いた包帯
            ring("mum_%s_wl%d" % (pn, k), r_, (0.085 * sx, 0, z), 0.074, 0.01, rot=(math.radians(6 * (-1) ** k), 0, 0))
    for k, z in enumerate((1.5, 1.63)):                                               # 頭に巻いた包帯
        ring("mum_%s_wh%d" % (pn, k), r_, (0, -0.01, z), 0.124 if k else 0.12, 0.009, rot=(math.radians(-8 + 14 * k), 0, 0))
    for k, (x, z, ln) in enumerate(((0.12, 0.95, 0.32), (-0.15, 0.9, 0.24), (0.04, 1.62, 0.3))):   # たれた包帯
        o = ST.bx("mum_%s_drape%d" % (pn, k), (x, -0.15 if k == 2 else 0.12, z - ln / 2), (0.05, 0.008, ln), BAND, 0.002); o.parent = r_
    MUM[pn] = r_
# ---- のびた包帯（0秒目：ドアの外まで／シンが引っぱる／包帯ムチ）：1x1x1 の箱を、2点のあいだにのばして使う
def strip(nm, mat=BAND):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = nm; o.data.materials.append(mat); return o
def stretch(o, a, b, w=0.06, th=0.006):
    d = b - a; L = max(d.length, 1e-4)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((w, L, th, 1))
TRAIL = []                                                                            # 床をうねって、ドアの外へ
pts = [V((1.62, 1.66, 0.9)), V((1.6, 1.52, 0.012))]
for k in range(1, 12):
    pts.append(V((1.55 + 0.18 * math.sin(k * 1.3), 1.52 - 0.62 * k, 0.012)))
for k in range(len(pts) - 1):
    o = strip("prop_trail%d" % k); TRAIL.append((o, pts[k], pts[k + 1]))
PILE = []                                                                             # ほどけて、足もとにたまった包帯
for k in range(7):
    a0 = k * 0.9; o = ring("prop_pile%d" % k, None, (0, 0, 0), 0.16 + 0.05 * (k % 3), 0.016, (1, 0.7, 0.35), mat=BAND); PILE.append((o, a0))
PULL = strip("prop_pull")                                                             # シンの手から、ミイラの腕へ
WHIP = [strip("prop_whipR"), strip("prop_whipL")]                                     # 包帯ムチ
# ---- 砂あらし：砂つぶがうずを巻く
SANDM = ST.cmat("sand", (0.86, 0.72, 0.45), shade=(0.62, 0.5, 0.3))
rnd = random.Random(36)
SAND = []
for k in range(110):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.012, 0.03)); o = bpy.context.object
    o.name = "prop_sand%d" % k; o.data.materials.append(SANDM)
    SAND.append((o, rnd.uniform(0, 6.28), rnd.uniform(0.1, 2.2), rnd.uniform(0.6, 1.0), rnd.uniform(2.5, 4.5)))
# ---- 包装紙（赤）・リボン（金）・シール（金）・包装紙のロール
PAPM = ST.cmat("giftpaper", (0.86, 0.14, 0.2), shade=(0.6, 0.08, 0.14), gloss=0.3)
RIBM = ST.cmat("ribbon", (0.98, 0.8, 0.25), shade=(0.78, 0.55, 0.12), gloss=0.5)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.3, depth=1.0, location=(0, 0, 0.5)); PAPER = bpy.context.object; PAPER.name = "prop_paper"
bpy.ops.object.transform_apply(location=True); PAPER.data.materials.append(PAPM); bpy.ops.object.shade_smooth()
RIB = []
for k, (sx, sy) in enumerate(((0.05, 0.62), (0.62, 0.05))):                           # たてのリボン（十字）
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5)); o = bpy.context.object; o.name = "prop_rib%d" % k
    bpy.ops.object.transform_apply(location=True); o.data.materials.append(RIBM); RIB.append((o, sx, sy))
BAND_R = ring("prop_ribring", None, (0, 0, 0), 0.305, 0.02, mat=RIBM)                 # よこのリボン
BOW = []
for k, sx in enumerate((-1, 1)):                                                      # 頭の上のちょうちょ結び
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.07); o = bpy.context.object; o.name = "prop_bow%d" % k
    o.data.materials.append(RIBM); bpy.ops.object.shade_smooth(); BOW.append((o, sx))
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.03); BOWC = bpy.context.object; BOWC.name = "prop_bowc"; BOWC.data.materials.append(RIBM)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.06, depth=0.012); SEAL = bpy.context.object; SEAL.name = "prop_seal"
SEAL.data.materials.append(ST.cmat("seal", (1.0, 0.86, 0.3), shade=(0.85, 0.65, 0.15), gloss=0.7))
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.045, depth=0.38); ROLL = bpy.context.object; ROLL.name = "prop_roll"; ROLL.data.materials.append(PAPM)
WRAPBOX = ST.bx("prop_wrapbox", (1.7, 2.45, 1.035), (0.32, 0.06, 0.055), ST.cmat("wrapbox", (0.3, 0.62, 0.45), shade=(0.2, 0.42, 0.3)), 0.006)   # レジの上のラップ（文字なし）
# ---- 砂あらしで落ちる物
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：ドアの外、頭の平らな大きな影（首にボルト・両手を前に）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); FRANK = bpy.context.object; FRANK.name = "fr_root"
def fpart(nm, loc, size):
    o = ST.bx(nm, loc, size, SILM, 0.01); o.parent = FRANK; return o
fpart("fr_body", (0, 0, 1.15), (0.6, 0.34, 0.8)); fpart("fr_head", (0, 0.02, 1.78), (0.32, 0.3, 0.36))
fpart("fr_neck", (0, 0, 1.58), (0.16, 0.14, 0.1))
for sx in (-1, 1):
    fpart("fr_bolt", (0.2 * sx, 0, 1.6), (0.24, 0.07, 0.07))                        # 首のボルト（横につき出る）
    fpart("fr_leg", (0.14 * sx, 0, 0.38), (0.2, 0.22, 0.76))
    fpart("fr_arm", (0.36 * sx, 0.3, 1.4), (0.13, 0.62, 0.13))                        # 前にのばした腕
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -8.5, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.95, 0.85, 0.65), 2.2)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "fr_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("mum_"): o.visible_shadow = False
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "mum_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "mum_")): return 0.0045
    if n.startswith(("prop_", "fr_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
MUM_FACE = {pn: bpy.data.materials["mum_%s_facemat" % pn] for pn in MUM}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
M_C = V((1.62, 1.8, 0))                                      # レジの前（ミイラ）
D1 = MAKI + 1.0; D2 = SUNA + 0.6                             # 技が当たる瞬間（make_reel_kb36 と同じ）
SPIN0, SPIN1 = HODOKE + 0.25, HODOKE + 1.15                  # シンが引っぱって、くるくる回る
def mum_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("mum", t); look = flat(M_C, REI0); ang = 0.0; pn = "idle"
    angry = UUU - 0.05 <= t < HIT1
    if angry: e = "angrytalk" if m_ else "angry"
    else: e = "talk" if m_ else ("blink" if blink(t, 5) else "base")
    if t < JITAKU: pn = "reach"
    if SPIN0 <= t < SPIN1: pn = "spin"; ang = 3 * 2 * math.pi * ease((t - SPIN0) / (SPIN1 - SPIN0))
    if MAKI - 0.1 <= t < MAKI + 1.4: pn = "reach"
    if SUNA - 0.1 <= t < SUNA + 1.3: pn = "storm"
    if t >= HIT1 - 0.05: pn = "down"
    if t >= HIT3: e = "happytalk" if m_ else "happy"
    vis = t < TAG - 0.1
    return Matrix.Translation(M_C) @ rot_to(look) @ Matrix.Rotation(ang, 4, "Z"), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, M_C)
    if D1 <= t < D1 + 0.7 or D2 <= t < HOUSOU - 0.1: pn = "stagger"
    if HOUSOU - 0.1 <= t < KO: pn = "wrap"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0; look = flat(SHIN0, M_C)
    pl = HODOKE - 0.1 <= t < SPIN1 + 0.15
    fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.2) or (D1 <= t < SHIN2 - 0.1)
    pn = "pull" if pl else ("flail" if fl else "idle")
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    lean = V((-0.12, -0.25, 0)) * ramp(t, HODOKE - 0.1, 0.3) if pl else V((0, 0, 0))   # 身を乗りだして引っぱる
    return Matrix.Translation(p + lean + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def mum_head(t): return mum_state(twos(t))[0] @ V((0, 0, 1.57))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.15, 3.0, 1.8)), V((1.5, 0.6, 0.85)), 22)                         # カウンターの中から：ミイラと、ドアの外までのびる包帯
PULL_CAM = (V((3.4, 1.0, 1.6)), V((1.9, 2.4, 1.15)), 22)                        # 客側の右ななめから：シンが引っぱって、ミイラが回る
SIDE_CAM = (V((-0.55, 2.45, 1.6)), V((1.75, 2.5, 1.3)), 24)                      # 横から：包帯ムチ
SUNA_CAM = (V((1.62, 2.9, 1.5)), V((1.62, 1.8, 1.35)), 20)                        # カウンターの中から：砂あらし
WRAP_CAM = (V((2.75, 0.85, 1.45)), V((1.62, 1.8, 0.95)), 24)                      # 客側のななめから：包装紙がのぼる
REC_CAM = (V((1.6, 0.25, 1.45)), V((1.85, 3.4, 1.85)), 24)                        # 客側から：レイとシン、プレゼントのうしろ姿
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.95)), 34)                        # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < JITAKU - 0.1:
        u = ramp(t, 0.0, 1.5); c, l, lens = OPEN_CAM
        return c + V((-0.06, -0.1, -0.03)) * u, l, lens, "open"
    if t < JIBUN - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "jitaku"
    if t < HODOKE - 0.1:
        c = CU(mum_head(t), flat(M_C, REI0), 1.0, 0.1, -0.02, 26); return c[0], c[1], c[2], "jibun"
    if t < UUU - 0.1: return PULL_CAM + ("hodoke",)
    if t < MAKI - 0.1:
        c = CU(V((1.62, 1.8, 1.57)), flat(M_C, REI0), 0.95, -0.08, -0.03, 26); return c[0], c[1], c[2], "uuu"
    if t < SHIN2 - 0.1: return SIDE_CAM + ("maki",)
    if t < SUNA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, M_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < HOUSOU - 0.1: return SUNA_CAM + ("suna",)
    if t < HIT1 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "housou"
    if t < HIT2 - 0.1: return WRAP_CAM + ("hits",)
    if t < KO - 0.05:
        c = CU(V((1.62, 1.8, 1.5)), flat(M_C, REI0), 1.25, -0.1, 0.0, 26); return c[0], c[1], c[2], "hits"   # リボン・シール
    if t < RECEIPT - 0.1:
        c = CU(V((1.62, 1.8, 1.45)), flat(M_C, REI0), 1.35, -0.12, 0.05, 26); return c[0], c[1], c[2], "ko"
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(UUU, 0.012, 0.5), (D1, 0.02, 0.6), (D2, 0.02, 0.5), (HIT1, 0.008, 0.2), (HIT2, 0.008, 0.2), (HIT3, 0.012, 0.3), (KO, 0.018, 0.4)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if SUNA <= t < SUNA + 1.4: s += 0.01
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
    # ミイラ
    mm, mpose, mvis, me = mum_state(tc)
    for pn, r_ in MUM.items():
        on = pn == mpose and mvis; show(r_, on)
        if on: r_.matrix_world = mm
    set_face(MUM_FACE[mpose], A("face_mummy_%s.png" % me))
    # 0秒目：ドアの外までのびた包帯（シンが引っぱるまで）。引っぱったあとは足もとにたまる
    tr = tc < SPIN0
    for o, a, b in TRAIL:
        o.hide_render = not tr
        if tr: stretch(o, a, b, 0.1, 0.006)
    pl = SPIN0 - 0.05 <= tc < HIT1 - 0.05
    for o, a0 in PILE:
        o.hide_render = not pl
        if pl:
            k = PILE.index((o, a0)); g = ramp(tc, SPIN0, SPIN1 - SPIN0)
            o.location = M_C + V((0.1 * math.cos(a0), 0.1 * math.sin(a0) - 0.05, 0.02 + 0.03 * k * g)); o.rotation_euler = (0.2 * math.sin(a0), 0.2 * math.cos(a0), a0)
    # シンの手から、ミイラの腕へ（引っぱる）
    pu = HODOKE - 0.05 <= tc < SPIN1 + 0.1 and spose == "pull"
    PULL.hide_render = not pu
    if pu: stretch(PULL, sm @ V((0, 0.52, 1.07)), mm @ V((0.2, 0.05, 1.25)), 0.06, 0.006)
    # 包帯ムチ：両手から、レイへ
    wh = MAKI + 0.2 <= tc < MAKI + 1.4
    for o, sx in zip(WHIP, (-1, 1)):
        o.hide_render = not wh
        if wh:
            a = mm @ V((0.17 * sx, 0.52, 1.33)); tgt = REI0 + V((0.12 * sx, 0, 1.2 + 0.08 * sx))
            u = ease((tc - MAKI - 0.2) / 0.6); b = a + (tgt - a) * u + V((0, 0, 0.15 * math.sin(u * math.pi)))
            stretch(o, a, b, 0.1, 0.006)
    # 砂あらし
    sd = SUNA <= tc < HOUSOU - 0.1
    for o, ph, h, r, w in SAND:
        o.hide_render = not sd
        if sd:
            u = tc - SUNA; rr = r * (0.4 + 1.3 * ease(u / 0.8)); a = ph + w * u
            o.location = M_C + V((rr * math.cos(a), rr * math.sin(a) + 0.4 * ease(u / 0.8), h * (0.5 + 0.5 * ease(u / 0.6))))
    for o, p0, d0, spin in SNACKS:
        u = tc - (SUNA + 0.3 + d0)
        on = SUNA <= tc < HOUSOU - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # レジの上のラップ（包むまで）・レイの手の、包装紙のロール
    WRAPBOX.hide_render = not (tc < HIT1 and t < NEXT - 0.05)
    ro = rpose == "wrap" and rvis and tc < HIT1
    ROLL.hide_render = not ro
    if ro: ROLL.matrix_world = rm @ Matrix.Translation(V((0, 0.45, 1.2))) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    # 包装紙：くるくる（のぼる）→ きゅっ（リボン）→ ぺたっ（シール）
    pv = tc >= HIT1 - 0.05 and mvis
    hgt = 1.36 * ease((tc - (HIT1 - 0.05)) / 0.35)
    PAPER.hide_render = not pv or hgt < 0.01
    MT = Matrix.Translation(M_C) @ rot_to(flat(M_C, REI0))
    if pv: PAPER.matrix_world = MT @ Matrix.Diagonal((1.0, 0.82, max(hgt, 0.01), 1))
    rv = tc >= HIT2 - 0.02 and mvis
    for o, sx, sy in RIB:
        o.hide_render = not rv
        if rv: o.matrix_world = MT @ Matrix.Diagonal((sx, sy * 0.82 + 0.02, 1.37, 1))
    BAND_R.hide_render = not rv
    if rv: BAND_R.matrix_world = MT @ Matrix.Translation(V((0, 0, 0.75))) @ Matrix.Diagonal((1.0, 0.82, 1.0, 1))
    bs = 1.0 + 0.25 * max(0.0, 1 - (tc - HIT2) / 0.25) if rv else 1.0
    for o, sx in BOW:
        o.hide_render = not rv
        if rv: o.matrix_world = MT @ Matrix.Translation(V((0.075 * sx, -0.02, 1.74))) @ Matrix.Rotation(0.5 * sx, 4, "Y") @ Matrix.Diagonal((1.2 * bs, 0.5 * bs, 0.7 * bs, 1))
    BOWC.hide_render = not rv
    if rv: BOWC.matrix_world = MT @ Matrix.Translation(V((0, -0.02, 1.73)))
    sv = tc >= HIT3 - 0.02 and mvis
    SEAL.hide_render = not sv
    if sv:
        ss = 1.0 + 0.4 * max(0.0, 1 - (tc - HIT3) / 0.2)
        SEAL.matrix_world = MT @ Matrix.Translation(V((0.1, 0.255, 0.95))) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((ss, ss, 1, 1))
    # 次の客：ドアの外、ゆっくり歩く頭の平らな影
    nb = t >= NEXT - 0.05
    for o in FRANK.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    sway = 0.05 * math.sin((t - NEXT) * 2.5)
    FRANK.matrix_world = Matrix.Translation(V((1.45, -5.5 + 0.12 * ramp(t, NEXT + 0.3, 2.0), 0))) @ rot_to(PY) @ Matrix.Rotation(sway, 4, "Y") @ Matrix.Diagonal((1.15, 1.15, 1.15, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.45, 0.35) if shot in ("uuu", "maki", "suna") else ((1.0, 0.85, 0.65) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0)); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (UUU, 0.8), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
SPEED = [(MAKI, MAKI + 1.0), (SUNA, SUNA + 0.8), (NEXT, END)]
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
