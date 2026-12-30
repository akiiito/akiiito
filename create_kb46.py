"""
create_kb46.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第46話「お先に、どうぞ」（べとべとさん）
  python create_kb46.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ・L0・C1。第45話の予告＝べとべとさん。第41/43〜45話と同じ店の場面・解像度（客は見えない：丸い足あとの板だけ）
  0秒目：ワックスがけ直後の床。モップのシンのうしろに、だれもいない丸い足あとが1つずつ増える → レイ「…ワックス、乾燥中です」
  → 止まると、止まる → だれも、いない → 一気に増える → 技：べたべた包囲・ぴったり背後 → PINCH → レイ「…お先に、どうぞ」（接客技㉛）
  → すっ（道をあける）・ぺた ぺた（追いこしてドアへ）・ぺこり（ガラスの向こうの丸い影）→ K.O. → レシート → オチ：シン自身のくつの跡
  → §19 F1：ドアの外に、枕をかかえた小さな影（枕返し）。小物に文字は入れない（立て札「ワックス乾燥中」だけ）
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb46_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB46" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb46_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB46
    LINES = [list(l) for l in KB46]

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
    "guide": {"R": ((-0.26, 0.18, 1.2), (-0.5, 0.34, 1.12)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},       # 右手で、出口の方を示す（お先に、どうぞ）
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))},      # 口に手（指で！？）
              "mop": {"R": ((-0.16, 0.2, 1.12), (-0.05, 0.36, 1.08)), "L": ((0.16, 0.2, 1.05), (0.05, 0.36, 0.98))}}    # モップを両手で持つ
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



# ---- 足音だけの客（べとべとさん）：姿は見えない。丸い足あと（板）だけ。ドアのガラスの向こうの、ずんぐり丸い影（K.O. のおじぎ）
PRINTM, _t = T.decal_mat("printm", A("betobeto_print.png")); AN.set_spec(PRINTM, flat=True)
SPRINTM, _t = T.decal_mat("sprintm", A("shin_print.png")); AN.set_spec(SPRINTM, flat=True)
rnd = random.Random(46)
def P(x, y, z=0.0): return V((x, y, z))
CTR_Z = 1.013                                                                                  # カウンターの上
# 足あとの一覧：(位置, 向き(rad), 出る時刻, 消える時刻, 大きさ)
PR = []
SH_A, SH_B = P(0.15, 0.95), P(2.0, 1.15)                                                       # 冒頭：モップのシンが歩く（0〜2.4秒）
def shin_walk(t): return SH_A.lerp(SH_B, min(max(t / 2.4, 0.0), 1.0))
for k in range(9):                                                                             # シンのうしろに、1つずつ増える
    tk = 0.08 + 0.27 * k; q = shin_walk(max(tk - 0.6, 0.0)) + P(-0.05, 0.1 * (1 if k % 2 else -1))
    PR.append((q, -math.pi / 2, tk, NEXT, 0.25))
PR.append((SH_B + P(-0.45, -0.09), -math.pi / 2, IPPON + 0.75, NEXT, 0.2))                            # 止まると、止まる → べた（かかとのすぐうしろ）
PR.append((SH_B + P(-0.3, 0.09), -math.pi / 2, IPPON + 1.35, NEXT, 0.2))
for k in range(16):                                                                            # 一気に増える（シンのまわり）
    a = k / 16 * 2 * math.pi + rnd.uniform(-0.15, 0.15); r = rnd.uniform(0.45, 0.85)
    PR.append((SH_B + P(r * math.cos(a), r * math.sin(a)), a + math.pi / 2, UAA + 0.05 + 0.05 * k, NEXT, 0.2))
REI0 = V((1.6, 3.25, 0)); REI_SIDE = V((2.08, 3.3, 0))
for k in range(12):                                                                            # 技1：べたべた包囲（カウンターの上、レイの手もとをぐるり）
    a = k / 12 * 2 * math.pi
    PR.append((P(1.6 + 0.42 * math.cos(a), 2.62 + 0.24 * math.sin(a), CTR_Z), a + math.pi / 2, KAIRIKI + 0.12 + 0.055 * k, NEXT, 0.13))
for k in range(6):                                                                             # 技2：ぴったり背後（レイのかかとのうしろへ）
    u = k / 5
    PR.append((P(0.75, 4.15).lerp(P(1.55, 3.58), u) + P(0.08 * (1 if k % 2 else -1), 0), -0.9 * (1 - u), HODEN + 0.12 + 0.1 * k, NEXT, 0.18))
pts = [P(1.62, 3.5), P(1.62, 3.15), P(1.62, 2.85, CTR_Z), P(1.62, 2.5, CTR_Z), P(1.62, 2.0), P(1.6, 1.4), P(1.58, 0.6), P(1.55, -0.3),
       P(1.53, -1.2), P(1.52, -2.1), P(1.5, -3.0), P(1.5, -3.8), P(1.5, -4.55)]
for k, q in enumerate(pts):                                                                    # 2 HIT：ぺた ぺた（レイを追いこして、ドアへ）
    PR.append((q + P(0.08 * (1 if k % 2 else -1), 0), math.pi, HIT2 - 0.12 + 0.075 * k, NEXT, 0.18 if q.z < 0.5 else 0.13))
PRINTS = []
for k, (q, rz, t0, t1, s) in enumerate(PR):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "prop_print%02d" % k
    o.data.materials.append(PRINTM); o.visible_shadow = False
    o.matrix_world = Matrix.Translation(q + V((0, 0, 0.004 + 0.0004 * (k % 7)))) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s, s * 1.1, 1, 1))
    PRINTS.append((o, t0, t1))
SPRINTS = []
for k, q in enumerate((P(2.55, 3.3), P(2.7, 3.42), P(2.56, 3.56))):                            # オチ：シンのくつの跡（べた）
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "prop_sprint%d" % k
    o.data.materials.append(SPRINTM); o.visible_shadow = False
    o.matrix_world = Matrix.Translation(q + V((0, 0, 0.005))) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Diagonal((0.14, 0.3, 1, 1))
    SPRINTS.append((o, TANJOU + 0.35 + 0.45 * k))
# ---- モップ・立て札「ワックス乾燥中」
MOPM = ST.cmat("mopm", (0.3, 0.55, 0.85), shade=(0.15, 0.3, 0.55))
MOPS = strip("prop_mopstick", MOPM)
MOPH = strip("prop_mophead", ST.cmat("mophm", (0.92, 0.92, 0.88), shade=(0.7, 0.7, 0.68)))
SIGNM, _t = T.decal_mat("prop_sign_m", A("wax_sign.png")); AN.set_spec(SIGNM, flat=True)
SIGNS = []
for k, sgn in enumerate((-1, 1)):                                                              # A字の立て札（2枚の板）
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "prop_sign%d" % k; o.data.materials.append(SIGNM)
    o.matrix_world = Matrix.Translation(V((2.55, 0.55 + 0.09 * sgn, 0.3))) @ Matrix.Rotation(math.radians(-76 * sgn), 4, "X") @ Matrix.Rotation(math.pi if sgn > 0 else 0, 4, "Z") @ Matrix.Diagonal((0.32, 0.6, 1, 1))
    SIGNS.append(o)
# ---- ドアのガラスの向こう：ずんぐり丸い影（第45話の予告と同じ形）／次の客の予告：枕をかかえた小さな影（枕返し）
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.6, location=(0, 0, 0.55)); o = bpy.context.object; o.name = "sk_body"; o.scale = (1.15, 0.8, 0.95)
o.data.materials.append(SILM); o.parent = SKEL
for k, x in enumerate((-0.3, 0.3)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.09, depth=0.2, location=(x, 0, 0.06)); o = bpy.context.object; o.name = "sk_leg%d" % k; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.object.empty_add(location=(0, 0, 0)); MK = bpy.context.object; MK.name = "mk_root"
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.26, radius2=0.12, depth=0.6, location=(0, 0, 0.3)); o = bpy.context.object; o.name = "mk_body"; o.data.materials.append(SILM); o.parent = MK
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.17, location=(0, 0, 0.74)); o = bpy.context.object; o.name = "mk_head"; o.data.materials.append(SILM); o.parent = MK
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.07, location=(0, 0, 0.93)); o = bpy.context.object; o.name = "mk_knot"; o.data.materials.append(SILM); o.parent = MK   # ちょんまげ
o = ST.bx("mk_pillow", (0, 0, 1.12), (0.55, 0.3, 0.16), SILM, 0.06); o.parent = MK                                                                          # 頭の上の枕
for k, x in enumerate((-0.2, 0.2)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.04, depth=0.42, location=(x, 0, 0.88), rotation=(0, (1 if x > 0 else -1) * 0.3, 0)); o = bpy.context.object; o.name = "mk_arm%d" % k; o.data.materials.append(SILM); o.parent = MK
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.75, 0.85, 0.95), 5.0)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "mk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS if not o.name.startswith(("prop_print", "prop_sprint", "prop_sign"))})
AN.NO_LINE.update({o.name for o in PROPS if o.name.startswith(("prop_print", "prop_sprint"))})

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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "bb_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_print", "prop_sprint", "prop_sign"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "bb_")): return 0.0045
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
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
A_C = V((1.62, 1.6, 0.0))                                    # 客がいるはずの所（見えない）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb46 と同じ）
FRONT = KAIRIKI - 0.15                                       # ここまでシンは店の床（客の側）。そのあとレジの中
def rei_state(t):
    pn = "idle"; look = flat(REI0, A_C); p = REI0
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if LED + 0.2 <= t < HIT1 - 0.3: pn = "bow"
    if HIT1 - 0.3 <= t < KO + 0.5:                            # すっ：横によけて、出口を示す
        pn = "guide"; p = REI0.lerp(REI_SIDE, ramp(t, HIT1 - 0.3, 0.35))
    elif KO + 0.5 <= t: p = REI_SIDE.lerp(REI0, ramp(t, KO + 0.5, 0.5)); pn = "bow" if t < TAG else "idle"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    if t < FRONT:
        p = shin_walk(t); look = flat(SH_A, SH_B) if t < ISSAI - 0.05 else NY           # 歩いてくる → ふりむく
        if UAA - 0.05 <= t: look = flat(p, V((1.6, 3.2, 0)))
        pn = "mop" if t < UAA - 0.05 else "flail"
        if ISSAI - 0.05 <= t < UAA - 0.05: pn = "cover"
    else:
        p = SHIN0.copy(); look = flat(SHIN0, A_C)
        if TANJOU + 0.3 <= t: p = SHIN0.lerp(SHIN0 + V((0.02, 0.28, 0)), ramp(t, TANJOU + 0.3, 1.2)); look = flat(SHIN0, V((2.62, 1.0, 0)))   # 一歩ずつ、さがる
        fl = (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1)
        pn = "flail" if fl else ("cover" if ATTAKA - 0.05 <= t < ATTAKA + 0.8 else "idle")
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else (0.015 * abs(math.sin(7 * t)) if (pn == "mop" and t < 2.4) else 0.0)
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.8, -1.0, 1.25)), V((1.05, 1.0, 0.4)), 19)                       # 床の近く：歩いてくるシンと、うしろに増える足あと
HEEL_CAM = (V((0.75, 1.3, 0.38)), V((2.1, 1.12, 0.32)), 22)                       # シンのかかとのうしろ（止まると、止まる）
TOP_CAM = (V((2.35, 2.1, 2.45)), V((2.0, 1.0, 0.0)), 17)                            # 上から：一気に増える足あと
SIDE_CAM = (V((0.4, 2.45, 1.85)), V((1.62, 2.62, 1.0)), 18)                        # 横から：カウンターの上の足あと・レイ
BACK_CAM = (V((2.2, 2.6, 2.35)), V((1.35, 3.75, 0.0)), 18)                         # カウンターの上から：レイのかかとのうしろ
EXIT_CAM = (V((0.55, 3.65, 2.25)), V((1.6, -1.0, 0.25)), 18)                       # レイのうしろから：足あとが、ドアへ
DOOR_CAM = (V((1.55, -0.6, 1.35)), V((1.5, -5.6, 0.75)), 24)                        # ドアの方：ガラスの向こうの丸い影
REC_CAM = (V((0.75, 0.75, 1.45)), V((2.0, 3.2, 1.4)), 22)                           # 客側から：レジのレイとシン
FEET_CAM = (V((3.3, 3.0, 0.4)), V((2.62, 3.5, 0.1)), 22)                      # シンの足もと（横から）
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:   # ゆっくり寄る（緩）
        u = ramp(t, 0.0, 2.4); c, l, lens = OPEN_CAM
        return c, l, lens + 4 * u, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.6, 0.0)), h + V((0, 0, -0.05)), 22, "nanbon"
    if t < ISSAI - 0.1:
        u = ramp(t, IPPON - 0.1, 1.9); c, l, lens = HEEL_CAM; return c + V((0.25, 0, 0)) * u, l, lens, "ippon"
    if t < UAA - 0.1:
        h = shin_head(t); return h + V((0.08, -0.85, -0.02)), h + V((0, 0, -0.04)), 28, "issai"
    if t < KAIRIKI - 0.1: return TOP_CAM + ("uaa",)
    if t < SHIN2 - 0.1: return SIDE_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, A_C), 0.9, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return BACK_CAM + ("hoden",)
    if t < HIT1 - 0.4:
        h = rei_head(t); return h + V((0.03, -0.6, -0.02)), h + V((0, 0, -0.1)), 22, "led"
    if t < HIT3 - 0.05: return EXIT_CAM + ("hits",)
    if t < ATTAKA - 0.1: return DOOR_CAM + ("ko",)
    if t < RECEIPT - 0.1:
        c = CU(shin_head(t), flat(SHIN0, A_C), 0.9, 0.1, -0.03, 28); return c[0], c[1], c[2], "attaka"
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TANJOU + 1.7: return FEET_CAM + ("feet",)
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN0, V((2.62, 1.0, 0))), 0.85, 0.1, -0.03, 28); return c[0], c[1] + V((0, 0, -0.08)), c[2], "tanjou"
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
    scared = (IPPON <= t < FRONT) or (D1 <= t < LED) or (TANJOU + 0.3 <= t < TAG)
    if spose in ("flail", "cover") or scared: se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # モップ：シンの手から床へ
    mop_on = spose == "mop" and svis
    MOPS.hide_render = MOPH.hide_render = not mop_on
    if mop_on:
        a_ = sm @ V((0.0, 0.36, 1.06)); b_ = sm @ V((0.0, 0.62, 0.03))
        stretch(MOPS, a_, b_, 0.025, 0.025); MOPH.matrix_world = Matrix.Translation(b_) @ rot_to(flat(V((sm.translation.x, sm.translation.y, 0)), b_)) @ Matrix.Diagonal((0.34, 0.12, 0.05, 1))
    # 足あと：時刻が来たら出る（決め台詞の予告まで残る）
    for o, t0, t1 in PRINTS: o.hide_render = not (t0 <= tc < t1)
    for o, t0 in SPRINTS: o.hide_render = not (t0 <= tc < NEXT)
    for o in SIGNS: o.hide_render = t >= NEXT
    # K.O.：ドアのガラスの向こうで、丸い影がおじぎ
    bow_on = HIT3 - 0.2 <= t < ATTAKA - 0.1
    for o in SKEL.children: o.hide_render = not bow_on
    bw = math.radians(28) * math.sin(math.pi * ramp(t, HIT3, 0.7))
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.7, 0))) @ Matrix.Rotation(bw, 4, "X")
    # 次の客：枕をかかえた小さな影
    nb = t >= NEXT - 0.05
    for o in MK.children: o.hide_render = not nb
    FGLOW.hide_render = not (nb or bow_on)
    for n in FGLOW.active_material.node_tree.nodes:
        if "Strength" in n.inputs: n.inputs["Strength"].default_value = 5.0 if nb else 1.6
    MK.matrix_world = Matrix.Translation(V((1.5, -5.6 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0))) @ Matrix.Rotation(math.radians(10), 4, "Z")
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if (nb or bow_on) else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.data.energy = 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.55, 0.75, 1.0) if shot in ("open", "ippon", "issai", "uaa", "kairiki", "hoden", "feet") else ((1.0, 0.82, 0.55) if shot in ("hits", "receipt", "tagline") else (0.75, 0.85, 1.0))
        RIM.data.energy = 200 if shot in ("issai", "attaka", "tanjou", "led") else 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (UAA, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, NANBON), (IPPON, UAA), (TANJOU, TAG), (TAG, NEXT)]
SPEED = [(UAA, UAA + 0.9), (KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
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

