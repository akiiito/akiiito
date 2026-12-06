"""
create_kb8.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第8話 出張編「のぼるコーヒー牛乳」（ろくろ首）
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb8.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...]
  社員旅行の温泉旅館（kb8_room）。仲居さん＝ろくろ首。首は「頭が通った道すじ」をそのまま首にする（のびる・巻く・はね回る・巻きもどる）
  キャラの動きは2コマ打ち（1/12秒）、カメラ・首・物の飛び方は1コマ打ち
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST, kb8_room as RM
from kb7_toilet import _uv_box_front, usph
from kb8_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB8" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb8_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB8
    LINES = [list(l) for l in KB8]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12
def night(t): return t < NIGERU or t >= TAG                  # 明かりが消えている（深夜2時）

# ================================================================ 部屋
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
RMS = RM.build(A)
FUSU = RMS["FUSUMA"]; FRDOOR = RMS["FRDOOR"]

# ================================================================ 人物（レイ・新人・仲居）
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
        if o.type in ("MESH", "CURVE"): o.hide_render = not on
def face_dir(o, p, d): o.location = p; o.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def robe(root, name, mat, r0=0.21, r1=0.15, z0=0.04, z1=0.88):
    """浴衣・着物のすそ（足首までの筒）"""
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r0, radius2=r1, depth=z1 - z0, location=(0, 0.0, (z0 + z1) / 2), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = name + "_robe"; o.scale = (1.0, 0.82, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = root; return o
def obi(root, name, mat, z, r=0.135, h=0.12):
    o = W.cyl(name + "_obi", (0, 0, z), r, h, mat); o.scale = (1.0, 0.8, 1.0); o.parent = root; return o

YU_REI = {"blazer": (0.22, 0.28, 0.56), "skirt": (0.22, 0.28, 0.56), "ribbon": (0.86, 0.3, 0.36), "sock": (0.95, 0.93, 0.9), "shoe": (0.62, 0.42, 0.26)}
YU_SHIN = {"blazer": (0.8, 0.86, 0.96), "pants": (0.8, 0.86, 0.96)}
REI_POSES = {
    "idle": None,
    "eat": {"R": ((-0.18, 0.2, 1.15), (-0.05, 0.2, 1.42)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "think": {"R": ((-0.18, 0.18, 1.12), (-0.06, 0.16, 1.36)), "L": ((0.18, 0.16, 1.08), (0.04, 0.2, 1.1))},
    "serve": {"R": ((-0.24, 0.1, 1.06), (-0.3, 0.26, 1.0)), "L": ((0.2, 0.16, 1.2), (0.12, 0.3, 1.38))},
    "swing": {"R": ((-0.3, 0.06, 1.38), (-0.4, 0.24, 1.6)), "L": ((0.2, 0.12, 1.06), (0.16, 0.22, 1.0))},
    "show": {"R": ((-0.16, 0.26, 1.27), (-0.1, 0.5, 1.3)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=arms)
    recolor(r_, YU_REI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    bm_ = bpy.data.materials["rei_" + pn + "_blazer"]; rb = bpy.data.materials["rei_" + pn + "_ribbon"]
    robe(r_, "rei_" + pn, bm_, 0.2, 0.17, 0.05, 0.86); obi(r_, "rei_" + pn, rb, 0.95, 0.125, 0.13)
    for o in list(r_.children):
        if o.name.startswith(("rei_" + pn + "_ribbonL", "rei_" + pn + "_ribbonR")): o.hide_render = True; o.name = "hidden_" + o.name
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "point": {"R": ((-0.2, 0.22, 1.3), (-0.2, 0.5, 1.36)), "L": None},
              "long": None}
SHIN = {}
NECK_UP = 0.2
for pn, arms in SHIN_POSES.items():
    arms = {k: v for k, v in (arms or {}).items() if v}
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms or None)[0]; recolor(SHIN[pn], YU_SHIN)
    navy = ST.cmat("shin_" + pn + "_obim", (0.2, 0.24, 0.45))
    obi(SHIN[pn], "shin_" + pn, navy, 0.98, 0.15, 0.1)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.2, radius2=0.16, depth=0.75, location=(0, 0, 0.55), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
    if pn == "long":                                         # 首がのびた新人：頭まわりを上へ、首の筒をのばす
        for o in list(SHIN[pn].children):
            n = o.name[len("shin_long_"):]
            if n.startswith(("head", "face", "hair", "tuft", "bang")): o.location.z += NECK_UP
            elif n.startswith("neck"):
                o.scale = (1.0, 1.0, (0.1 + NECK_UP) / 0.1); o.location.z += NECK_UP / 2
BUN_M = ST.cmat("bun8", (0.62, 0.38, 0.2), shade=(0.45, 0.24, 0.16), rim=0.3)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.045); BUN = bpy.context.object; BUN.name = "bun"; BUN.scale = (1, 1, 0.65)
BUN.data.materials.append(BUN_M); bpy.ops.object.shade_smooth(); AN.DYN_SCALE.add("bun")

# ---- 仲居さん（ろくろ首）：まとめ髪・えんじの着物・金の帯。頭は首の先（HPIV）にぶらさげる
KIMO = {"blazer": (0.56, 0.14, 0.26), "skirt": (0.56, 0.14, 0.26), "ribbon": (0.95, 0.8, 0.4), "sock": (0.97, 0.97, 0.97), "shoe": (0.5, 0.3, 0.2)}
ROKU_POSES = {"idle": {"R": ((-0.17, 0.12, 1.0), (-0.06, 0.2, 0.96)), "L": ((0.17, 0.12, 1.0), (0.06, 0.2, 0.96))},
              "tray": {"R": ((-0.18, 0.16, 1.02), (-0.13, 0.3, 1.02)), "L": ((0.18, 0.16, 1.02), (0.13, 0.3, 1.02))}}
ROKU, RHPIV = {}, {}
HEAD_BASE = 1.36
for pn, arms in ROKU_POSES.items():
    nm = "roku_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.06, 0.05, 0.08), face="roku", ponytail=False, arms=arms)
    recolor(r_, KIMO)
    hm = bpy.data.materials[nm + "_hair"]
    sph_ = T.sph(nm + "_bunh", (0, -0.08, 1.6), 0.085, (1.1, 0.9, 0.9), hm, r_, 24)
    kz = ST.cmat(nm + "_kanz", (0.95, 0.78, 0.3), gloss=0.7)
    W.cyl(nm + "_kanzashi", (0.05, -0.08, 1.62), 0.008, 0.26, kz, rot=(0, math.radians(70), 0)).parent = r_
    robe(r_, nm, bpy.data.materials[nm + "_blazer"], 0.2, 0.16, 0.03, 0.86); obi(r_, nm, bpy.data.materials[nm + "_ribbon"], 0.95, 0.13, 0.16)
    for o in list(r_.children):
        if o.name.startswith((nm + "_ribbonL", nm + "_ribbonR")): o.hide_render = True; o.name = "hidden_" + o.name
    piv = empty(nm + "_hpiv"); piv.matrix_world = Matrix.Translation(V((0, 0, HEAD_BASE)))
    for o in list(r_.children):
        n = o.name[len(nm) + 1:]
        if n.startswith(("head", "face", "hair", "bang", "side", "bunh", "kanzashi")) or o.name.startswith("hidden_") and False:
            mw = o.matrix_world.copy(); o.parent = piv; o.matrix_parent_inverse = piv.matrix_world.inverted(); o.matrix_world = mw
    ROKU[pn] = r_; RHPIV[pn] = piv
# 首（カーブ）：頭が通った道すじ
NECK_CU = bpy.data.curves.new("neck", "CURVE"); NECK_CU.dimensions = "3D"; NECK_CU.bevel_depth = 0.027; NECK_CU.bevel_resolution = 2
NECK_CU.materials.append(bpy.data.materials["roku_idle_skin"])
NECK = bpy.data.objects.new("neck", NECK_CU); bpy.context.collection.objects.link(NECK); NECK.visible_shadow = False
AN.NO_LINE.add("neck")
# お盆とコーヒー牛乳
def bottle(name):
    root = empty(name)
    gl = ST.cmat(name + "_gl", (0.66, 0.44, 0.26), shade=(0.46, 0.28, 0.18), gloss=0.8, gpos=0.45, rim=0.4)
    lab = ST.tmat(name + "_lab", A("kb8_label.png"), base=(0.95, 0.9, 0.8), rim=0.2)
    b = W.cyl(name + "_body", (0, 0, 0.055), 0.032, 0.11, gl); b.parent = root
    l_ = W.cyl(name + "_lb", (0, 0, 0.06), 0.0335, 0.05, lab); l_.parent = root; l_.rotation_euler = (0, 0, math.pi / 2)
    c = W.cyl(name + "_cap", (0, 0, 0.118), 0.029, 0.012, ST.cmat(name + "_capm", (0.97, 0.97, 0.95))); c.parent = root
    return root
FLY = bottle("flybottle")                                     # のぼっていく1本
TRAYB = bottle("traybottle")
GIFT = bottle("giftbottle")                                   # 最後に仲居が持つ
FRB = []
for k in range(10):                                           # 冷蔵庫の下2段（上の段は空っぽ）
    o = bottle("frb%d" % k); z = 0.025 if k < 5 else 0.31
    o.location = (RM.FR.x + 0.05, RM.FR.y - 0.17 + 0.085 * (k % 5), z + 0.012); FRB.append(o)
TRAY = ST.bx("tray", (0, 0, 0), (0.36, 0.26, 0.02), ST.cmat("traym", (0.35, 0.15, 0.1), gloss=0.6), 0.008)
TRAYB.parent = TRAY; TRAYB.location = (0.05, 0, 0.01)
# 卓球のラケットと球、ルームキー
PAD = empty("paddle")
W.cyl("paddle_face", (0, 0, 0.11), 0.075, 0.012, ST.cmat("padr", (0.85, 0.12, 0.12)), rot=(math.pi / 2, 0, 0)).parent = PAD
ST.bx("paddle_grip", (0, 0, 0.0), (0.03, 0.022, 0.1), ST.cmat("padg", (0.7, 0.5, 0.3))).parent = PAD
for o in PAD.children: o.rotation_euler = (math.pi / 2, 0, 0) if "face" in o.name else (0, 0, 0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.02); BALL = bpy.context.object; BALL.name = "ball"
BALL.data.materials.append(ST.cmat("ballm", (1.0, 0.62, 0.2), rim=0.4)); bpy.ops.object.shade_smooth()
KEY_ = empty("roomkey")
ST.bx("key_tag", (0, 0, 0), (0.07, 0.012, 0.16), ST.cmat("keytag", (0.6, 0.4, 0.22))).parent = KEY_
KT = ST.cmat("keytx", (0.98, 0.95, 0.85))
ST.bx("key_plate", (0, -0.008, 0.02), (0.05, 0.004, 0.05), KT).parent = KEY_
W.cyl("key_metal", (0, 0, 0.11), 0.008, 0.07, ST.cmat("keym", (0.85, 0.75, 0.4), gloss=0.7)).parent = KEY_
# らんまの長い髪（手がかり②）
HAIR_CU = bpy.data.curves.new("clue_hair", "CURVE"); HAIR_CU.dimensions = "3D"; HAIR_CU.bevel_depth = 0.007
for j, (dy, ln) in enumerate(((0.0, 0.85), (0.05, 0.7), (-0.04, 0.95))):
    sp = HAIR_CU.splines.new("POLY"); sp.points.add(19)
    for i in range(20):
        s_ = i / 19; sp.points[i].co = (RM.X0 + 0.06 + 0.03 * math.sin(7 * s_ + j), 0.15 + dy + 0.06 * math.sin(5 * s_ + j), 2.12 - ln * s_, 1)
HAIR_CU.materials.append(ST.cmat("cluehairm", (0.05, 0.05, 0.08)))
CLUE_HAIR = bpy.data.objects.new("clue_hair", HAIR_CU); bpy.context.collection.objects.link(CLUE_HAIR); AN.NO_LINE.add("clue_hair")
# 障子の影（手がかり③）：体・首・頭のシルエット（障子の内側に貼る）
SIL_M, _ = T.decal_mat("sil_body_m", A("kb8_sil_body.png")); AN.set_spec(SIL_M, flat=True)
SIH_M, _ = T.decal_mat("sil_head_m", A("kb8_sil_head.png")); AN.set_spec(SIH_M, flat=True)
SX = 0.35; SYW = RM.Y1 - 0.045
def plane(name, m, w, h):
    bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.pi / 2, 0, math.pi)); o = bpy.context.object; o.name = name
    o.scale = (w, h, 1); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); return o
SIL_B = plane("sil_body", SIL_M, 0.62, 0.9); SIL_B.location = (SX, SYW, 0.9)
SIL_H = plane("sil_head", SIH_M, 0.4, 0.4)
SIL_N = plane("sil_neck", ST.emat("silneck", (0.08, 0.09, 0.2), 1.0), 0.045, 1.0)

# ================================================================ ライト
LIGHT_RIG, SHADE_RIG = [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
LAMP_L = light("AREA", "lamp", RMS["LAMP"], float(arg("--lamp", "140")), (1.0, 0.86, 0.66), LIGHT_RIG, 1.0); LAMP_L.data.use_shadow = False
FILL_L = light("AREA", "fill", (0.0, -2.2, 2.2), 60, (0.95, 0.9, 0.85), LIGHT_RIG, 3.0); FILL_L.data.use_shadow = False
FILL_L.rotation_euler = (math.radians(35), 0, 0)
MOON_L = light("AREA", "moon", (0.0, RM.Y1 - 0.15, 1.3), 120, (0.55, 0.65, 1.0), LIGHT_RIG, 2.2); MOON_L.rotation_euler = (math.radians(-90), 0, 0)
MOON_L.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), 1.6, (1.0, 0.92, 0.82), LIGHT_RIG, rot=(math.radians(38), 0, math.radians(30))); KEY.data.angle = math.radians(0.6)
FR_L = light("POINT", "frlight", RM.FR + V((-0.35, 0, 0.5)), 30, (0.85, 0.92, 1.0), LIGHT_RIG); FR_L.data.use_shadow = False
HALL_L = light("POINT", "hall", RMS["HALL"] + V((-0.3, 0, 2.0)), 40, (1.0, 0.7, 0.4), LIGHT_RIG); HALL_L.data.use_shadow = False
NIGHT_L = light("SUN", "nightfill", (0, -8, 3), 0.5, (0.45, 0.55, 1.0), LIGHT_RIG, rot=(math.radians(70), 0, math.radians(180)))
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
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
BLOB_REI, BLOB_SHIN, BLOB_ROKU = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_roku", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "roku_", "bun", "tray", "paddle", "ball", "key", "flybottle", "traybottle", "giftbottle", "frb")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("w_floor", "w_ceilp", "w_wB", "w_wR", "w_wF", "w_wL", "w_shojip", "w_frinner", "w_lamp", "w_hall", "sil_", "blob", "hidden_"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "roku_", "tray", "paddle", "key")): return 0.0045
    if n.startswith(("flybottle", "traybottle", "giftbottle", "frb", "ball", "w_manju", "w_teacup")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
if STAGE in ("shade", "light"):                              # 首にも輪郭線
    md = NECK.modifiers.new("line", "SOLIDIFY"); md.thickness = -0.006; md.offset = 1.0; md.use_flip_normals = True; md.use_rim = False
    md.material_offset = 1; NECK_CU.materials.append(AN.line_mat())
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
ROKU_FACE = {pn: bpy.data.materials["roku_%s_facemat" % pn] for pn in ROKU}

# ================================================================ 位置
NY, PY, NX, PX = V((0, -1, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((1, 0, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
FUT = RMS["FUTONS"][0]
SHIN0 = V((FUT.x, FUT.y - 0.45, 0.12))                       # 布団の上に立つ新人
REI0 = V((1.0, -0.75, 0.0))                                  # 座卓の手前
R0 = V((RM.X0 + 0.55, -0.4, 0.0))                            # 部屋に入った仲居
RH = RMS["HALL"]
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")

# ---- 首の道すじ（頭が通る点の列）。長さ L(t) のところに頭がある
def seg(path, p, n=None):
    a = path[-1]; n = n or max(2, int((p - a).length / 0.04))
    for k in range(1, n + 1): path.append(a.lerp(p, k / n))
def arclen(path):
    L = [0.0]
    for a, b in zip(path, path[1:]): L.append(L[-1] + (b - a).length)
    return L
B0 = R0 + V((0, 0, HEAD_BASE))
PATH = [B0.copy()]
seg(PATH, B0 + V((0, 0, 0.75))); seg(PATH, V((R0.x + 0.15, R0.y, 2.2))); seg(PATH, V((R0.x + 0.55, R0.y + 0.05, 2.12)))
LA = arclen(PATH)[-1]
HC = V((SHIN0.x, SHIN0.y, 0)); HR = 0.22; TURNS = 3.0; HZ0, HZ1 = 1.38 + SHIN0.z, 0.8 + SHIN0.z
a0 = math.atan2(PATH[-1].y - HC.y, PATH[-1].x - HC.x)
seg(PATH, V((HC.x + HR * math.cos(a0), HC.y + HR * math.sin(a0), HZ0 + 0.25)))
seg(PATH, V((HC.x + HR * math.cos(a0), HC.y + HR * math.sin(a0), HZ0)))
LH0 = arclen(PATH)[-1]
NH = int(TURNS * 40)
for i in range(1, NH + 1):
    u = i / NH; a = a0 - 2 * math.pi * TURNS * u
    PATH.append(V((HC.x + HR * math.cos(a), HC.y + HR * math.sin(a), lerp(HZ0, HZ1, u))))
LH1 = arclen(PATH)[-1]
HD0 = V((SHIN0.x + 0.5, SHIN0.y - 0.45, 1.25 + SHIN0.z))
seg(PATH, HD0)
LB = arclen(PATH)[-1]
BOUNCE = [V((RM.X1 - 0.12, -0.9, 1.75)), V((1.2, RM.Y1 - 0.1, 2.15)), V((RM.X0 + 0.1, 1.4, 0.85)), V((-0.6, -2.0, 2.0)), V((0.3, -0.7, 1.55))]
LBK = []
for p in BOUNCE: seg(PATH, p); LBK.append(arclen(PATH)[-1])
LC = LBK[-1]
PL = arclen(PATH)
SMASH_HIT = SMASH + 0.15; PB_DUR = 1.35
def head_L(t):
    if t < NOBI: return 0.0
    if t < GURU: return LA * ease((t - NOBI) / 0.6) + 0.03 * math.sin(6 * (t - NOBI)) * ramp(t, NOBI + 0.6, 0.1)
    if t < SMASH_HIT: return LA + (LB - LA) * (lambda u: u * u * (3 - 2 * u))(clamp((t - GURU) / 1.3))
    if t < SNAP:
        u = clamp((t - SMASH_HIT) / PB_DUR); return LB + (LC - LB) * (1 - (1 - u) ** 1.6)
    u = clamp((t - SNAP) / (KO - SNAP)); return LC * (1 - u * u)
def path_at(L):
    if L <= 0: return PATH[0].copy(), 0
    for i in range(1, len(PL)):
        if PL[i] >= L:
            u = (L - PL[i - 1]) / max(1e-6, PL[i] - PL[i - 1]); return PATH[i - 1].lerp(PATH[i], u), i
    return PATH[-1].copy(), len(PATH) - 1

# ---- 仲居
def roku_body(t):
    """(行列, ポーズ, 見えるか)"""
    if t < FUSUMA or t >= TAG: return Matrix.Identity(4), "idle", False
    if t < OMATASE + 0.5:
        u = ease((t - FUSUMA - 0.1) / 0.6); p = RH.lerp(R0, u)
        return Matrix.Translation(p) @ rot_to(PX), "tray", True
    bow = math.radians(28) * math.sin(math.pi * clamp((t - OMATASE - 0.5) / 0.7))
    pn = "tray" if t < FIGHT else "idle"
    m = Matrix.Translation(R0) @ rot_to(PX) @ Matrix.Rotation(bow, 4, "X")
    if KO <= t < RECEIPT:                                    # 目がまわってクルクル
        m = Matrix.Translation(R0) @ Matrix.Rotation(math.atan2(-1, 0) + 14 * (1 - math.exp(-3 * (t - KO))), 4, "Z") @ Matrix.Rotation(0.08 * math.sin(9 * t), 4, "Y")
    if t >= RECEIPT: m = Matrix.Translation(R0) @ rot_to(V((1, -0.6, 0)))
    if t >= ARIGATO - 0.3: pn = "tray"
    return m, pn, True
def roku_head(t):
    """頭の行列（HPIV に入れる）。首がのびていないときは体についたまま"""
    bm, pn, vis = roku_body(t)
    if TAG <= t < TAG_IN:                                    # その夜：らんまから頭だけ
        u = ease((t - TAG - 0.2) / 0.6); p = V((RM.X0 - 0.25, -0.3, 2.05)).lerp(V((RM.X0 + 0.35, -0.3, 1.98)), u)
        return Matrix.Translation(p) @ rot_to(V((1, -0.7, 0))) @ Matrix.Rotation(0.25, 4, "Y"), True
    if not vis: return Matrix.Identity(4), False
    L = head_L(t)
    if L <= 1e-4: return bm @ Matrix.Translation(V((0, 0, HEAD_BASE))), True
    p, i = path_at(L)
    if t < GURU: d = V((1.0, -0.9, 0)); tilt = 0.45 * ramp(t, NOBI, 0.6)
    elif t < SMASH_HIT: d = V((0.6, -1, 0)); tilt = 0.1
    elif t < SNAP:
        spin = 9 * clamp((t - SMASH_HIT) / PB_DUR) * (1 - clamp((t - SMASH_HIT) / PB_DUR)) * 6
        d = V((math.sin(spin), -math.cos(spin), 0)) if t < SMASH_HIT + PB_DUR else V((0.25 * math.sin(7 * t), -1, 0))
        tilt = 0.2 * math.sin(5 * t)
    else: d = V((0.3, -1, 0)); tilt = 0.0
    return Matrix.Translation(p) @ rot_to(d.normalized()) @ Matrix.Rotation(tilt, 4, "X"), True
def neck_points(t, hm):
    if TAG <= t < TAG_IN:
        h = hm.to_translation(); a = V((RM.X0 - 1.2, -0.3, 1.95))
        return [a.lerp(h, k / 12) for k in range(13)]
    L = head_L(t)
    if L <= 0.02: return None
    p, i = path_at(L)
    pts = PATH[:i] + [p]
    if len(pts) > 260:                                       # 間引く（先頭と末尾は残す）
        step = len(pts) / 250.0; pts = [pts[int(k * step)] for k in range(250)] + [p]
    return pts

# ---- 新人
def shin_state(t):
    """(行列, ポーズ, 見えるか)"""
    face = rot_to(NY)
    if t >= TAG and t < TAG_IN: return Matrix.Identity(4), "idle", False
    if t < MANUAL or t >= TAG_IN:
        hop = 0.06 * abs(math.sin(14 * t)); return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ face, "flail", True
    if t < GURU + 0.35:
        pn = "point" if (CLUE1 <= t < CLUE2 or CLUE3 <= t < SUIRI) else "idle"
        d = NY if t < FUSUMA else flat(SHIN0, R0)
        return Matrix.Translation(SHIN0) @ rot_to(d), pn, True
    L = head_L(t)
    if t < SNAP:
        hop = 0.06 * abs(math.sin(10 * (t - MUGU))) if MUGU <= t < TAKKYU else 0.0
        return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ face, "idle", True
    # 巻きもどり：首がほどけるぶんだけコマのように回る → 頭がひっぱられて首がのびる
    un = clamp((LH1 - min(L, LH1)) / (LH1 - LH0)) if L < LH1 else 0.0
    ang = 2 * math.pi * TURNS * un + (8.0 * (1 - math.exp(-2.5 * (t - KO))) if t > KO else 0.0)
    pn = "long" if un >= 0.999 else "idle"
    wob = 0.1 * math.exp(-1.5 * max(0, t - KO)) * math.sin(10 * t) if t > KO else 0.0
    return Matrix.Translation(SHIN0) @ Matrix.Rotation(math.atan2(0, -1) + ang, 4, "Z") @ Matrix.Rotation(wob, 4, "Y"), pn, True
def shin_head(t):
    m, pn, _ = shin_state(twos(t)); return m @ V((0, 0.0, 1.57 + (NECK_UP if pn == "long" else 0)))

# ---- レイ
def rei_state(t):
    """(位置, 向き, ポーズ, 見えるか)"""
    if TAG <= t or t < NIGERU: return REI0, NY, "idle", False
    if t < MANUAL: return REI0, NY, "eat", True
    if t < CALL:
        pn = "eat" if t < CLUE1 else ("think" if SUIRI <= t < CALL else "idle")
        return REI0, NY, pn, True
    if t < TAKKYU: return REI0, flat(REI0, R0), "idle", True
    if t < HISSATSU:
        d = flat(REI0, HD0)
        pn = "serve" if t < SMASH - 0.12 else ("swing" if t < SMASH + 0.5 else "idle")
        return REI0, d, pn, True
    if t < RECEIPT: return REI0, flat(REI0, R0), "show" if t < KO + 0.4 else "idle", True
    return REI0, flat(REI0, (R0 + SHIN0) / 2), "idle", True
def rei_mat(t):
    p, d, pn, _ = rei_state(t); return Matrix.Translation(p) @ rot_to(d)
def rei_head(t): return rei_mat(twos(t)) @ V((0, 0, 1.44))
def ball_pos(t):
    if not (TAKKYU + 0.6 <= t < SMASH + 0.6): return None
    hand = rei_mat(t) @ V((0.12, 0.3, 1.38))
    if t < SMASH:                                            # 左手から上へトス
        u = (t - TAKKYU - 0.6) / (SMASH - TAKKYU - 0.6); return hand + V((0, 0, 0.55 * math.sin(math.pi * min(1, u * 1.1))))
    if t < SMASH_HIT:
        u = (t - SMASH) / (SMASH_HIT - SMASH); return (hand + V((0, 0, 0.05))).lerp(HD0, u)
    u = (t - SMASH_HIT) / 0.45; return HD0 + V((0.4 * u, -0.8 * u, -1.2 * u * u + 0.4 * u))

# ---- のぼるコーヒー牛乳（0秒目とループ）
def fly_pos(t):
    tt = t - END if t >= TAG_IN else t
    if TAG <= t < TAG_IN: return None
    if not (-1.2 <= tt < 1.0): return None
    top = RMS["FR_TOP"] + V((0, 0, 0.01)); u = clamp((tt + 0.6) / 1.6)
    p = top.lerp(V((RM.FR.x - 0.55, RM.FR.y - 0.1, 2.6)), u * u)
    p += V((0.04 * math.sin(9 * tt), 0.03 * math.cos(7 * tt), 0.0))
    return Matrix.Translation(p) @ Matrix.Rotation(0.3 * math.sin(5 * tt), 4, "X")
def fridge_open(t):
    tt = t - END if t >= TAG_IN else t
    if -1.4 <= tt < 1.6: return ramp(tt, -1.4, 0.3) * (1 - ramp(tt, 1.3, 0.3)) if t < TAG or t >= TAG_IN else 1.0
    if CLUE1 - 0.15 <= t < CLUE2: return ramp(t, CLUE1 - 0.15, 0.3)
    if TAG + 0.0 <= t: return ramp(t, TAG_IN - 0.4, 0.3)
    return 0.0

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
FRC = RM.FR
def CK(t):
    """(カメラ位置, 注視点, 焦点距離, ショット名)"""
    if t < NIGERU or t >= TAG_IN:                                       # 冷蔵庫からのぼる1本（ループの頭）
        fm_ = fly_pos(t); bp_ = fm_.to_translation() if fm_ is not None else RMS["FR_TOP"]
        look_ = bp_.lerp(V((FRC.x - 0.1, FRC.y, 0.75)), 0.35)
        return V((1.15, -0.7, 0.5)) + V((0, 0, 0.35 * clamp(bp_.z - 0.8))), look_, 24, "hook"
    if t < MANUAL: return V((-0.35, -1.75, 1.25)), SHIN0 + V((0.0, 0, 1.0)), 20, "nigeru"
    if t < CLUE1:
        c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "manual"
    if t < CLUE2: return V((FRC.x - 0.8, FRC.y - 0.15, 0.95)), V((FRC.x + 0.1, FRC.y, 0.55)), 20, "clue1"
    if t < CLUE3:
        k = ramp(t, CLUE2, 1.6); return V((RM.X0 + 1.05, -0.35, 1.75)).lerp(V((RM.X0 + 0.85, -0.2, 1.85)), k), V((RM.X0, 0.12, 1.85)), 24, "clue2"
    if t < SUIRI: return V((SX - 0.1, 0.35, 1.2)), V((SX, RM.Y1, 1.35)), 20, "clue3"
    if t < CALL:
        c = CU(rei_head(t), NY, 0.62, 0.05, -0.01, 40); return c[0], c[1], c[2], "suiri"
    if t < FUSUMA: return V((1.7, -2.35, 1.35)), V((-0.3, -0.2, 1.0)), 18, "call"
    if t < NOBI: return V((0.55, -1.55, 1.3)), V((R0.x - 0.1, R0.y, 1.05)), 20, "omatase"
    if t < VS:
        k = ramp(t, NOBI, 0.8); return V((-0.55, -1.75, 0.45)), V((R0.x, R0.y, 1.3)).lerp(V((R0.x + 0.4, R0.y, 1.95)), k), 15, "nobi"
    if t < FIGHT: return V((1.25, -2.5, 1.5)), V((-0.6, 0.0, 1.25)), 15, "vs"
    if t < MUGU: return V((0.35, -1.6, 1.4)), SHIN0 + V((0.1, 0, 1.05)), 18, "guru"
    if t < TAKKYU:
        h = shin_head(t); return h + V((0.22, -0.62, -0.05)), h + V((0, 0, -0.15)), 24, "mugu"
    if t < SMASH:
        c = CU(rei_head(t), rei_state(t)[1], 1.05, -0.2, -0.05, 24); return c[0], c[1] + V((0, 0, 0.05)), c[2], "takkyu"
    if t < KARAMA: return V((0.25, -2.6, 1.15)), V((0.0, 0.2, 1.3)), 14, "smash"
    if t < HISSATSU:
        h = roku_head(t)[0].to_translation(); return h + V((0.1, -0.72, 0.02)), h + V((0, 0, -0.02)), 28, "karama"
    if t < SNAP:
        c = CU(rei_head(t), rei_state(t)[1], 1.0, -0.12, -0.25, 24); return c[0], c[1] + V((0, 0, -0.08)), c[2], "hissatsu"
    if t < RECEIPT: return V((0.25, -2.6, 1.15)), V((-0.4, 0.0, 1.2)), 14, "snap"
    if t < ARIGATO: return V((1.2, -2.5, 1.5)), V((-0.5, -0.1, 1.0)), 16, "receipt"
    if t < SHUCCHO:
        b = roku_body(t)[0]; h = b @ V((0, 0, 1.44)); return h + V((0.55, -0.6, 0.02)), h + V((0, 0, -0.1)), 28, "arigato"
    if t < TAG:
        h = shin_head(t); return V((0.55, -2.75, 1.5)), h.lerp(rei_head(t), 0.45) + V((0, 0, -0.2)), 17, "shuccho"
    return V((RM.X0 + 1.3, -1.25, 1.5)), V((RM.X0 + 0.2, -0.3, 1.95)), 22, "tag"

def aim(o, p, look, up=None):
    o.location = p
    if up is None: o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler(); return
    f = (look - p).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
HITSTOP = [(SMASH_HIT, 0.1), (KO, 0.15), (SUIRI, WAKATTA - SUIRI)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((SMASH_HIT, 0.04, 0.4), (KO, 0.06, 0.45), (NOBI, 0.015, 0.6)) + tuple((SMASH_HIT + PB_DUR * k / 5, 0.02, 0.15) for k in range(1, 5)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def fusuma_open(t):
    if t < FUSUMA: return 0.0
    if t < TAG: return ramp(t, FUSUMA, 0.3)
    return 0.0
def sil(t):
    """障子の影：首の長さ（0〜0.75）、見えるか"""
    if not (CLUE3 - 0.2 <= t < SUIRI): return 0.0, False
    k = ramp(t, CLUE3 + 0.3, 0.6) * (1 - ramp(t, CLUE3 + 1.75, 0.12)); return 0.68 * k, True

def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    nt = night(t)
    # ふすま・冷蔵庫
    o, p0 = FUSU[1]; o.location = p0 + V((0.04, -0.78 * fusuma_open(t), 0))
    FRDOOR.rotation_euler = (0, 0, -math.radians(105) * fridge_open(t))
    if STAGE == "light":
        LAMP_L.hide_render = nt; FILL_L.data.energy = 18 if nt else 60; KEY.hide_render = nt
        FR_L.hide_render = fridge_open(t) < 0.05; FR_L.data.energy = 60 * fridge_open(t)
        HALL_L.hide_render = not (FUSUMA <= t < TAG + 2)
        try: [n for n in RMS["LAMP_MAT"].node_tree.nodes if n.type == "EMISSION"][0].inputs[1].default_value = 0.2 if nt else 1.2
        except Exception: pass
        BG.inputs["Strength"].default_value = 0.6 if nt else 1.0
    # レイ
    rp, rd, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: face_dir(r_, rp, rd)
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3) and not (SUIRI <= t < CALL): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    BUN.hide_render = not (rpose == "eat" and rvis)
    if rpose == "eat": BUN.location = rei_mat(tc) @ V((-0.06, 0.21, 1.36))
    rm_ = rei_mat(tc)
    pv = rvis and rpose in ("serve", "swing")
    show(PAD, pv)
    if pv:
        hand = rm_ @ (V((-0.3, 0.26, 0.98)) if rpose == "serve" else V((-0.4, 0.24, 1.58)))
        PAD.matrix_world = Matrix.Translation(hand) @ rm_.to_3x3().to_4x4() @ Matrix.Rotation(-0.6 if rpose == "swing" else 0.3, 4, "Y")
    bp = ball_pos(t); BALL.hide_render = bp is None
    if bp is not None: BALL.location = bp
    kv = rvis and rpose == "show"
    show(KEY_, kv)
    if kv: KEY_.matrix_world = rm_ @ Matrix.Translation(V((-0.1, 0.52, 1.22)))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if not svis: pass
    elif t < MANUAL or t >= TAG_IN or (GURU + 0.4 <= t < TAKKYU) or (SNAP <= t < RECEIPT): e = "shock" if mouth("shin", t) else "shockc"
    elif spose == "long": e = "sadtalk" if mouth("shin", t) else "sad"
    elif talking("shin", t): e = "talk" if mouth("shin", t) else "base"
    else: e = "blink" if blink(t, 7) else "base"
    if spose == "long" and not os.path.exists(A("face_yota_%s.png" % e)): e = "shockc"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % e))
    # 仲居（体と頭と首）
    bm, kpose, kvis = roku_body(tc)
    hmx, hvis = roku_head(t)
    for pn, r_ in ROKU.items():
        on = pn == kpose and kvis
        for o in objs(r_):
            if o.type in ("MESH", "CURVE") and not o.name.startswith("hidden_"): o.hide_render = not on
        for o in RHPIV[pn].children_recursive:
            if o.type in ("MESH", "CURVE"): o.hide_render = not (pn == kpose and hvis)
        if on or (pn == kpose and hvis):
            r_.matrix_world = bm; RHPIV[pn].matrix_world = hmx
    if t >= TAG and hvis:                                    # その夜：頭だけ（体は廊下）
        for o in objs(ROKU["idle"]): o.hide_render = True
        for o in RHPIV["idle"].children_recursive:
            if o.type in ("MESH", "CURVE"): o.hide_render = False
        RHPIV["idle"].matrix_world = hmx; kpose = "idle"
    pts = neck_points(t, hmx) if hvis else None
    NECK.hide_render = pts is None
    if pts is not None:
        NECK_CU.splines.clear(); s_ = NECK_CU.splines.new("POLY"); s_.points.add(len(pts) - 1)
        for i, p in enumerate(pts): s_.points[i].co = (p.x, p.y, p.z, 1)
    if talking("roku", t):
        ke = "blushtalk" if t >= ARIGATO else ("smiletalk" if t < VS or t >= TAG else "coldtalk")
        if not mouth("roku", t): ke = {"blushtalk": "blush", "smiletalk": "smile", "coldtalk": "cold"}[ke]
    else:
        if t >= TAG: ke = "blushsmile"
        elif t >= ARIGATO - 0.3: ke = "blush"
        elif KARAMA - 0.3 <= t < RECEIPT or SMASH_HIT <= t < SMASH_HIT + PB_DUR: ke = "shock"
        elif t >= NOBI: ke = "cold" if not blink(t, 2) else "blink"
        else: ke = "smile"
    set_face(ROKU_FACE[kpose], A("face_roku_%s.png" % ke))
    tv = kvis and kpose == "tray" and t < FIGHT
    TRAY.hide_render = not tv; show(TRAYB, tv)
    if tv: TRAY.matrix_world = bm @ Matrix.Translation(V((0, 0.3, 1.0)))
    gv = kvis and t >= ARIGATO - 0.3
    show(GIFT, gv)
    if gv: GIFT.matrix_world = bm @ Matrix.Translation(V((0, 0.3, 1.0)))
    # のぼる1本
    fm = fly_pos(t); show(FLY, fm is not None)
    if fm is not None: FLY.matrix_world = fm
    # 手がかり
    CLUE_HAIR.hide_render = not (CLUE2 - 0.3 <= t < FUSUMA)
    nl, sv = sil(t)
    for o in (SIL_B, SIL_H, SIL_N): o.hide_render = not sv
    if sv:
        top = 0.98
        SIL_N.location = (SX, SYW - 0.002, top + nl / 2); SIL_N.scale = (1, max(0.02, nl + 0.08), 1)
        SIL_H.location = (SX, SYW - 0.004, top + nl + 0.14)
    # 丸影
    BLOB_REI.location = (rp.x, rp.y, 0.003); BLOB_REI.hide_render = not rvis
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.125); BLOB_SHIN.hide_render = not svis
    kp = bm.to_translation(); BLOB_ROKU.location = (kp.x, kp.y, 0.004); BLOB_ROKU.hide_render = not kvis
    # ふちの光
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < RECEIPT
        RIM.data.color = (1.0, 0.4, 0.72) if fight else ((0.55, 0.7, 1.0) if nt else (1.0, 0.72, 0.45))
        RIM.data.energy = 220 if fight else 120
    return shot

IMPS = [(NOBI, 0.4), (VS, 0.6), (GURU, 0.4), (SMASH_HIT, 1.0), (KO, 1.0), (CLUE1, 0.3), (CLUE2, 0.3), (CLUE3 + 0.3, 0.4)] + [(SMASH_HIT + PB_DUR * k / 5, 0.4) for k in range(1, 5)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(SUIRI, CALL), (NOBI, NOBI + 0.8), (HISSATSU, SNAP), (KO, KO + 0.7)]
SPEED = [(GURU, GURU + 1.3), (SMASH, SMASH_HIT + PB_DUR), (SNAP, KO)]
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
