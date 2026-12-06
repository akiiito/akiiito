"""
create_kb11.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第11話 来店編「レイが、ふたり」（四天王・九尾）
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb11.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...]
  店（原点）・アジト（x=90）を同じシーンに建てて、カットで行き来する
  ニセのレイ（九尾が化けている）は、レイと同じモデル。ドロンで九尾（金の髪・きつね耳・九本のしっぽ）になる
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST, kb9_sets as SS
from kb7_toilet import _uv_box_front, usph
from kb11_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB11" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb11_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB11
    LINES = [list(l) for l in KB11]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12
def where(t): return "store" if t < ORG else "lair"

# ================================================================ 店・アジト
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
S = ST.build(A)
DOORS = S["DOORS"]
LR = SS.lair(A)
O3 = SS.O3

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
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def cone(name, loc, r1, r2, h, rot, m, parent):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m); o.parent = parent; return o

REI_POSES = {
    "idle": None,
    "think": {"R": ((-0.18, 0.12, 1.3), (-0.12, 0.04, 1.58)), "L": ((0.18, 0.16, 1.08), (0.04, 0.2, 1.1))},     # 頭に手（ピンチ）
    "ask": {"R": ((-0.2, 0.24, 1.18), (-0.14, 0.46, 1.22)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "scan": {"R": ((-0.2, 0.24, 1.22), (-0.1, 0.5, 1.3)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},       # スキャナーをかまえる
    "cheek": {"R": ((-0.18, 0.18, 1.12), (-0.09, 0.12, 1.36)), "L": ((0.18, 0.18, 1.12), (0.09, 0.12, 1.36))},  # ほっぺに手（ニセ）
}
def make_rei(prefix, poses):
    out = {}
    for pn in poses:
        r_, tx_ = T.girl(prefix + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
        recolor(r_, UNI); H.upgrade(r_, prefix + pn, [m for o in r_.children if o.name.startswith(prefix + pn + "_hair") for m in o.data.materials][0], seed=31)
        out[pn] = r_
    return out
REI = make_rei("rei_", ("idle", "think", "ask", "scan"))
FAKE = make_rei("frei_", ("idle", "ask", "cheek"))
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "point": {"R": ((-0.2, 0.22, 1.3), (-0.2, 0.5, 1.36)), "L": None}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    arms = {k: v for k, v in (arms or {}).items() if v}
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms or None)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 九尾：金の髪、きつね耳、白い着物（羽織）と赤いはかま、九本のしっぽ
KYC = {"blazer": (0.97, 0.95, 0.9), "skirt": (0.82, 0.14, 0.16), "ribbon": (0.85, 0.15, 0.2), "sock": (0.95, 0.95, 0.95), "shoe": (0.55, 0.3, 0.2)}
KY_POSES = {"proud": {"R": ((-0.2, 0.18, 1.2), (-0.06, 0.16, 1.38)), "L": ((0.22, 0.08, 1.1), (0.14, 0.06, 0.95))},   # 口に手（ホホホ）
            "down": {"R": ((-0.2, 0.06, 1.1), (-0.2, 0.08, 0.86)), "L": ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))}}
GOLD = ST.cmat("foxgold", (0.98, 0.78, 0.36), shade=(0.8, 0.5, 0.22), rim=0.4)
FOXW = ST.cmat("foxwhite", (1.0, 0.98, 0.94), shade=(0.8, 0.78, 0.86), rim=0.4)
KYU = {}; KTAILS = {}
for pn, arms in KY_POSES.items():
    nm = "kyubi_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.98, 0.8, 0.42), face="toki", ponytail=False, arms=arms); recolor(r_, KYC)
    for sx in (-1, 1):
        cone(nm + "_ear", (0.085 * sx, -0.01, 1.66), 0.05, 0.0, 0.16, (0, 0.32 * sx, 0), GOLD, r_)
        cone(nm + "_earin", (0.083 * sx, 0.012, 1.655), 0.03, 0.0, 0.11, (0, 0.32 * sx, 0), FOXW, r_)
    piv = empty(nm + "_tpiv", r_); piv.location = (0, -0.14, 0.78)
    tl = []
    for k in range(9):
        tp = empty(nm + "_tp", piv); a = math.radians(-64 + k * 16); tp.rotation_euler = (math.radians(-35), a, 0)
        o = usph(nm + "_tail", (0, 0, 0.3), 0.1, (1.0, 1.0, 3.2), GOLD, 16); o.parent = tp
        o2 = usph(nm + "_tailw", (0, 0, 0.6), 0.075, (1.0, 1.0, 1.4), FOXW, 12); o2.parent = tp
        tl.append((tp, a))
    KTAILS[pn] = tl; KYU[pn] = r_
# ニセのレイのしっぽ（一瞬だけ見える）
FTAIL = empty("ftail_piv")
o = usph("ftail", (0, 0, 0.18), 0.07, (1.0, 1.0, 2.8), GOLD, 14); o.parent = FTAIL
o = usph("ftailw", (0, 0, 0.38), 0.05, (1.0, 1.0, 1.4), FOXW, 10); o.parent = FTAIL
# ---- バーコードスキャナー（レイの手）と赤い光
SCANNER = empty("scanner_piv")
ST.bx("scanner_grip", (0, -0.02, -0.06), (0.04, 0.05, 0.13), ST.cmat("scanm", (0.15, 0.15, 0.17), gloss=0.3)).parent = SCANNER
ST.bx("scanner_head", (0, 0.04, 0.02), (0.07, 0.12, 0.06), ST.cmat("scanm2", (0.2, 0.2, 0.22), gloss=0.3)).parent = SCANNER
ST.bx("scanner_win", (0, 0.101, 0.02), (0.06, 0.004, 0.04), ST.emat("scanwin", (1.0, 0.15, 0.1), 6.0)).parent = SCANNER
LASER = W.cyl("laser", (0, 0, 0.5), 0.006, 1.0, ST.emat("laserm", (1.0, 0.1, 0.08), 12.0)); LASER.visible_shadow = False
LASER.location = (0, 0, 0)
for v in LASER.data.vertices: v.co.z += 0.5                  # つけ根が原点、+Z に 1m
AN.DYN_SCALE.add("laser"); AN.NO_LINE.add("laser")
# ---- 汗（レイ）
SWEAT = usph("sweat", (0, 0, 0), 0.03, (0.7, 0.5, 1.2), ST.cmat("sweatm", (0.62, 0.86, 1.0), gloss=0.8, gpos=0.5, rim=0.4), 12)

# ---- アジトのシルエット（黒塗り＋光る目）：首領・鬼（天狗と九尾の席は空いている）
SILM = ST.cmat("silhouette", (0.025, 0.02, 0.035), shade=(0.01, 0.01, 0.015), gloss=0.0, rim=0.6)
def blacken(root):
    for o in list(root.children_recursive):
        if o.type != "MESH": continue
        if o.name.endswith("_face") or "_face" in o.name and o.name.split("_")[-1].startswith("face"):
            bpy.data.objects.remove(o, do_unlink=True); continue
        o.data.materials.clear(); o.data.materials.append(SILM)
def eyes(root, z, y, col, s=1.0, name="eye"):
    m = ST.emat(name + "m", col, 6.0)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.018, location=(0.045 * sx, y, z)); e = bpy.context.object
        e.name = name; e.scale = (1.6, 0.6, 0.7); e.rotation_euler = (0, -0.35 * sx, 0); e.data.materials.append(m); e.parent = root; AN.NO_LINE.add(name)
    return m
SIL = {}
b_, _ = T.boy("sil_boss", (0, 0, 0), face="yota", arms={"R": ((-0.22, 0.2, 1.12), (-0.1, 0.42, 1.24))}); blacken(b_)
cone("sil_boss_cape", (0, -0.02, 0.75), 0.6, 0.2, 1.45, (0, 0, 0), SILM, b_)
for k in range(5): cone("sil_boss_crown", ((k - 2) * 0.055, 0.0, 1.73 + (0.05 if k == 2 else 0)), 0.03, 0.0, 0.18 + (0.08 if k == 2 else 0), (0, (k - 2) * 0.15, 0), SILM, b_)
BOSS_EYE = eyes(b_, 1.575, 0.118, (1.0, 0.1, 0.1), name="boss_eye"); SIL["boss"] = b_
PCARD_M = ST.etex("pcard_m", A("kb11_card.png"), 0.9)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.1, 0.47, 1.3), rotation=(math.radians(100), 0, math.pi)); PCARD = bpy.context.object; PCARD.name = "sil_pcard"
PCARD.scale = (0.16, 0.1, 1); PCARD.data.materials.append(PCARD_M); PCARD.parent = b_; PCARD.visible_shadow = False; AN.NO_LINE.add("sil_pcard")
b_, _ = T.boy("sil_oni", (0, 0, 0), face="yota"); blacken(b_)
for sx in (-1, 1): cone("sil_oni_horn", (0.08 * sx, 0, 1.72), 0.035, 0.0, 0.2, (0, 0.35 * sx, 0), SILM, b_)
cone("sil_oni_club", (0.3, 0.12, 1.15), 0.035, 0.07, 0.9, (0.35, -0.25, 0), SILM, b_)
ONI_EYE = eyes(b_, 1.575, 0.118, (1.0, 0.85, 0.2), name="oni_eye"); SIL["oni"] = b_
SCALE = {"boss": 1.3, "oni": 1.25}
SL = LR["SLOTS"]
for k, r_ in SIL.items():
    p = SL[k]; r_.location = p; r_.scale = (SCALE[k],) * 3
    r_.rotation_euler = (0, 0, math.pi + {"oni": -0.35, "boss": 0.0}[k])
bpy.context.view_layer.update()
ONI0 = SIL["oni"].location.copy()
# 天狗の席：折れた鼻（前回のつづき）
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.032, radius2=0.012, depth=1.0, location=(0, 0, 0)); CHIP = bpy.context.object; CHIP.name = "lair_nosechip"
for v in CHIP.data.vertices: v.co.z += 0.5
CHIP.data.materials.append(ST.cmat("chipm", (0.86, 0.22, 0.16))); AN.DYN_SCALE.add("lair_nosechip")
CHIP.location = SL["tengu"] + V((0.1, 0, 0.03)); CHIP.rotation_euler = (math.pi / 2, 0, 0.6); CHIP.scale = (1, 1, 0.35)
# 九尾の席：金の毛が一本
FUR = usph("lair_fur", SL["kyubi"] + V((0, 0, 0.03)), 0.04, (1.0, 5.0, 0.4), GOLD, 10); FUR.rotation_euler = (0, 0, 0.4)

# ================================================================ 小物
# 湯気・煙（カメラに向ける板）
PUFF_M, _ = T.decal_mat("puff_m", A("kb9_flake.png")); AN.set_spec(PUFF_M, base=(0.97, 0.95, 1.0), flat=True)
PUFFS = []
for k in range(30):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "puff"; o.data.materials.append(PUFF_M); o.visible_shadow = False; PUFFS.append(o)
AN.NO_LINE.add("puff"); AN.DYN_SCALE.add("puff")

# ================================================================ ライト
LIGHT_RIG, SHADE_RIG = [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
STORE_L = []
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        o = light("AREA", "ceil", (x, y, ST.ZC - 0.1), 70, (0.88, 0.95, 1.0), LIGHT_RIG, 2.2); o.data.use_shadow = False; STORE_L.append(o)
o = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); o.data.use_shadow = False; STORE_L.append(o)
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
L_RED = light("SPOT", "lred", O3 + V((0, 3.0, 5.0)), 2500, (1.0, 0.15, 0.2), LIGHT_RIG, rot=(math.radians(-35), 0, 0)); L_RED.data.spot_size = 1.6; L_RED.data.spot_blend = 0.6
L_RIMS = []
for k, p in SL.items():
    if k not in SIL: continue
    o = light("SPOT", "lrim", p + V((0, 1.6, 2.6)), 500, (0.9, 0.2, 0.5) if k != "boss" else (1.0, 0.2, 0.15), LIGHT_RIG)
    o.rotation_euler = ((p + V((0, 0, 1.2)) - o.location).to_track_quat("-Z", "Y").to_euler()); o.data.spot_size = 0.9; o.data.use_shadow = False; L_RIMS.append(o)
L_EMPTY = []
for k in ("tengu", "kyubi"):
    o = light("SPOT", "lempty", SL[k] + V((0, 0, 3.2)), 400, (1.0, 0.85, 0.6), LIGHT_RIG, rot=(0, 0, 0)); o.data.spot_size = 0.5; o.data.use_shadow = False; L_EMPTY.append(o)
L_FILL = light("AREA", "lfill", O3 + V((0, -4, 1.0)), 40, (0.45, 0.3, 0.8), LIGHT_RIG, 6.0); L_FILL.rotation_euler = (math.radians(80), 0, 0); L_FILL.data.use_shadow = False
L_CARD = light("POINT", "lcard", (0, 0, 0), 0, (0.4, 1.0, 0.6), LIGHT_RIG); L_CARD.data.use_shadow = False
L_ONI = light("POINT", "loni", (0, 0, 0), 0, (1.0, 0.75, 0.2), LIGHT_RIG); L_ONI.data.use_shadow = False
L_LASER = light("POINT", "llaser", (0, 0, 0), 0, (1.0, 0.15, 0.1), LIGHT_RIG); L_LASER.data.use_shadow = False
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
BLOB_REI, BLOB_FAKE, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_fake", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "frei_", "shin_", "kyubi_", "sil_", "puff", "ftail", "scanner", "laser", "sweat", "lair_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "puff", "laser", "scanner_win",
     "l_floor", "l_wall", "l_emblem", "l_puddle", "blob", "hidden_", "sil_pcard"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "frei_", "shin_", "kyubi_", "ftail", "scanner", "sweat")): return 0.0045
    if n.startswith(("sil_", "lair_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
FAKE_FACE = {pn: bpy.data.materials["frei_%s_facemat" % pn] for pn in FAKE}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
KYU_FACE = {pn: bpy.data.materials["kyubi_%s_facemat" % pn] for pn in KYU}

# ================================================================ 位置
NY, PY, NX, PX = V((0, -1, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((1, 0, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN_H = V((2.35, 1.5, 0))                                   # カウンターの前
FAKE_IN = V((1.5, -5.4, 0)); FAKEW = V((1.3, 1.6, 0))        # 自動ドアの外 → カウンターの前
REIF, FAKEF = V((1.8, 0.75, 0)), V((1.8, -0.3, 0))           # 店の通路で向かいあう
C0 = (REIF + FAKEF) / 2; RR = (REIF - FAKEF).length / 2
LPOS, RPOS = C0 + V((-RR, 0, 0)), C0 + V((RR, 0, 0))         # 横にならぶ（左＝ニセ、右＝本物）
SH2 = V((3.25, -1.25, 0)); SH3 = V((3.0, -0.45, 0))                                    # 新人（たたかいの横）
HIP = 0.85
def bow(p, d, ang): return Matrix.Translation(p) @ rot_to(d) @ Matrix.Translation(V((0, 0, HIP))) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(V((0, 0, -HIP)))
def bow_ang(t):
    if t < OJIGI + 0.9: return 0.0
    if t < GOCHIN: return math.radians(60) * ease((t - OJIGI - 0.9) / (GOCHIN - OJIGI - 0.9))
    u = t - GOCHIN
    if u < 0.25: return math.radians(60) - math.radians(78) * ease(u / 0.25)           # はねかえる
    return math.radians(-18) * math.exp(-4 * (u - 0.25)) * math.cos(9 * (u - 0.25))
def orbit(t, a0):
    """シャッフル：中心のまわりを回る（a0 から 990° 回って止まる）"""
    u = ease((t - SHUFFLE) / (SETTLE - SHUFFLE)); a = a0 + math.radians(990) * u
    p = C0 + V((RR * math.cos(a), RR * math.sin(a), 0.08 * abs(math.sin(math.pi * 6 * u))))
    spin = 0.0 if u >= 1 else 14 * u
    return Matrix.Translation(p) @ rot_to(NY) @ Matrix.Rotation(spin * math.pi * 2 / 14 * 7, 4, "Z")

def rei_state(t):
    """(行列, ポーズ, 見えるか)"""
    if where(t) == "lair": return Matrix.Identity(4), "idle", False
    if t < VS: return Matrix.Translation(REI0) @ rot_to(NY), "idle", True
    if t < SHUFFLE:
        d = flat(REIF, FAKEF)
        if OJIGI <= t < PINCH: return bow(REIF, d, bow_ang(t)), "idle", True
        if ATATAME <= t < MIRROR1 + 0.3: return Matrix.Translation(REIF) @ rot_to(d), "ask", True
        if CHIN <= t < OJIGI:                                      # あたたまって、ぷるぷる
            sh = 0.012 * math.sin(60 * t); return Matrix.Translation(REIF + V((sh, 0, 0))) @ rot_to(d), "idle", True
        if PINCH <= t: sw = 0.05 * math.sin(3 * t); return Matrix.Translation(REIF) @ rot_to(d) @ Matrix.Rotation(sw, 4, "Y"), "think", True
        return Matrix.Translation(REIF) @ rot_to(d), "idle", True
    if t < SETTLE: return orbit(t, math.radians(90)), "idle", True
    if SCAN <= t < DORON + 0.6: return Matrix.Translation(RPOS) @ rot_to(flat(RPOS, LPOS)), "scan", True
    if t >= ATO: return Matrix.Translation(RPOS) @ rot_to(flat(RPOS, SH3).lerp(NY, 0.5).normalized()), "idle", True
    return Matrix.Translation(RPOS) @ rot_to(NY), "idle", True
def fake_state(t):
    if where(t) == "lair" or t >= DORON + 0.12: return Matrix.Identity(4), "idle", False
    if t < 2.8:                                                    # 自動ドアから入ってくる（とことこ）
        u = clamp((t - 0.2) / 2.6); p = FAKE_IN.lerp(FAKEW, u) + V((0, 0, 0.03 * abs(math.sin(9 * t))))
        return Matrix.Translation(p) @ rot_to(PY), "idle", True
    if t < VS: return Matrix.Translation(FAKEW) @ rot_to(flat(FAKEW, REI0)), "idle", True
    if t < SHUFFLE:
        d = flat(FAKEF, REIF)
        if OJIGI <= t < PINCH: return bow(FAKEF, d, bow_ang(t)), "idle", True
        if MIRROR1 <= t < CHIN + 0.3: return Matrix.Translation(FAKEF) @ rot_to(d), "ask", True
        return Matrix.Translation(FAKEF) @ rot_to(d), "idle", True
    if t < SETTLE: return orbit(t, math.radians(-90)), "idle", True
    pn = "cheek" if EHEHE <= t < BARE else "idle"
    sh = V((0.02 * math.sin(70 * t), 0, 0)) if PI <= t else V((0, 0, 0))
    return Matrix.Translation(LPOS + sh) @ rot_to(NY), pn, True
def kyubi_state(t):
    if where(t) == "lair" or t < DORON + 0.12: return Matrix.Identity(4), "proud", False
    if t < KO + 0.3:                                               # ドロン：ぽんっと出る
        u = clamp((t - DORON - 0.12) / 0.25); s = 0.7 + 0.3 * u + 0.12 * math.sin(math.pi * u)
        return Matrix.Translation(LPOS) @ rot_to(NY) @ Matrix.Diagonal((s, s, s, 1)), "proud", True
    return Matrix.Translation(LPOS) @ rot_to(NY) @ Matrix.Diagonal((1, 1, 0.95, 1)), "down", True
def shin_state(t):
    if where(t) == "lair": return Matrix.Identity(4), "idle", False
    if t < VS:
        d = flat(SHIN_H, FAKEW if t >= 2.8 else V((1.5, -3.0, 0)))
        return Matrix.Translation(SHIN_H) @ rot_to(d), ("flail" if NIGERU <= t < 3.0 else "idle"), True
    if t < ATO:
        look = C0 if t < SETTLE else (LPOS if BARE <= t < SCAN + 0.5 else C0)
        pn = "flail" if (OSARE <= t < OSARE + 1.6 or DOCCHI <= t < DOCCHI + 1.5 or DORON <= t < DORON + 0.8) else ("point" if BARE <= t < SCAN + 0.5 else "idle")
        hop = 0.12 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
        return Matrix.Translation(SH2 + V((0, 0, hop))) @ rot_to(flat(SH2, look)), pn, True
    return Matrix.Translation(SH3) @ rot_to(flat(SH3, RPOS)), "idle", True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def fake_head(t): return head(fake_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def kyubi_head(t): return head(kyubi_state(twos(t))[0])

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
def sil_head(k): return SIL[k].location + V((0, 0, 1.57 * SCALE[k]))
FRONT = (C0 + V((0, -2.45, 1.3)), C0 + V((0, 0, 1.1)), 22)
SIDE = (C0 + V((1.75, -0.15, 1.25)), C0 + V((0, 0, 1.05)), 17)
def CK(t):
    if t < NIGERU:
        k = ramp(t, 0, 1.0); return V((0.75, 1.85, 1.6)), V((1.5, -3.4, 1.1)).lerp(V((1.45, -2.2, 1.1)), k), 20, "hook"
    if t < REI1:
        c = CU(shin_head(t), flat(SHIN_H, FAKEW), 0.9, 0.12, 0.0, 28); return c[0], c[1], c[2], "nigeru"
    if t < FAKE1:
        c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "rei1"
    if t < VS:
        c = CU(fake_head(t), flat(FAKEW, REI0), 0.95, -0.12, 0.0, 30); return c[0], c[1], c[2], "fake1"
    if t < FIGHT: return C0 + V((-1.3, -2.6, 1.6)), C0 + V((0, 0, 1.0)), 18, "vs"
    if t < ATATAME: return SIDE[0], SIDE[1], SIDE[2], "fight"
    if t < MIRROR1:
        c = CU(rei_head(t), flat(REIF, FAKEF), 0.95, 0.12, -0.02, 30); return c[0], c[1], c[2], "atatame"
    if t < CHIN:
        c = CU(fake_head(t), flat(FAKEF, REIF), 0.95, -0.12, -0.02, 30); return c[0], c[1], c[2], "mirror"
    if t < OJIGI:
        h = rei_head(t); d = flat(REIF, FAKEF); return h + d * 0.8 + V((0.45, 0, 0.0)), h + V((0, 0, 0.08)), 24, "chin"
    if t < PINCH: return SIDE[0], SIDE[1], SIDE[2], "ojigi"
    if t < OSARE + 0.7:
        c = CU(rei_head(t), flat(REIF, FAKEF), 0.85, 0.15, -0.03, 32); return c[0], c[1], c[2], "pinch"
    if t < SHUFFLE:
        c = CU(shin_head(t), flat(SH2, C0), 0.9, -0.12, 0.0, 28); return c[0], c[1], c[2], "osare"
    if t < SETTLE: return C0 + V((0, -2.7, 1.8)), C0 + V((0, 0, 0.95)), 22, "shuffle"
    if t < KAWAII: return FRONT[0], FRONT[1], FRONT[2], "docchi"
    if t < EHEHE:
        c = CU(shin_head(t), flat(SH2, C0), 0.9, -0.12, 0.0, 28); return c[0], c[1], c[2], "test"
    if t < JIKYU:
        c = CU(fake_head(t), NY, 0.95, 0.05, 0.0, 30); return c[0], c[1], c[2], "ehehe"
    if t < BARE:
        c = CU(rei_head(t), NY, 0.95, -0.05, 0.0, 30); return c[0], c[1], c[2], "jikyu"
    if t < SCAN: return C0 + V((1.3, -2.9, 1.4)), C0 + V((0.8, -0.7, 1.1)), 18, "bare"
    if t < PI:
        return RPOS + V((-0.25, -1.55, 1.35)), RPOS + V((-0.45, 0, 1.28)), 24, "scan"
    if t < DORON: return C0 + V((0.1, -2.0, 1.25)), C0 + V((0, 0, 1.2)), 22, "pi"
    if t < TSUYOI: return LPOS + V((0.2, -2.3, 1.2)), LPOS + V((0, 0, 1.0)), 22, "doron"
    if t < ATO:
        c = CU(kyubi_head(t), NY, 1.0, 0.1, -0.05, 28); return c[0], c[1], c[2], "tsuyoi"
    if t < PINCHJA:
        a, b = rei_head(t), shin_head(t); m = (a + b) / 2; d = V((b.x - a.x, b.y - a.y, 0)); pp = V((d.y, -d.x, 0)).normalized()
        if pp.y > 0: pp = -pp
        return m + pp * 2.0 + V((0, 0, -0.05)), m + V((0, 0, -0.12)), 22, "ato"
    if t < ORG:
        c = CU(rei_head(t), flat(RPOS, SH3).lerp(NY, 0.5), 0.9, 0.1, -0.02, 32); return c[0], c[1], c[2], "pinchja"
    if t < ONI:
        k = ramp(t, LAIR, 2.0); return O3 + V((0, -5.2, 1.5)).lerp(V((0, -4.0, 1.7)), k), O3 + V((0, 1.5, 1.6)), 20, "lair"
    if t < CARD:
        h = sil_head("oni"); return h + V((0.6, -2.2, -0.3)), h + V((0, 0, -0.25)), 26, "oni"
    if t < TSUZUKU:
        c = PCARD.matrix_world.translation; k = ramp(t, CARD, 1.6)
        return c + V((0.15, -0.75, 0.25)).lerp(V((0.05, -0.45, 0.15)), k), c, 32, "card"
    h = sil_head("boss"); return h + V((0, -1.3, -0.12)), h + V((0, 0, -0.1)), 30, "boss2"

def aim(o, p, look, up=None):
    o.location = p
    if up is None: o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler(); return
    f = (look - p).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
HITSTOP = [(GOCHIN, 0.15), (PI, 0.1), (KO, 0.15)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((GOCHIN, 0.05, 0.5), (CHIN, 0.02, 0.4), (DORON, 0.04, 0.5), (KO, 0.04, 0.4), (ONI + 0.5, 0.05, 0.6), (TSUZUKU - 0.2, 0.01, 0.6)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    if 0.0 <= t < 2.0: return ramp(t, 0.0, 0.3) * (1 - ramp(t, 1.5, 0.4))
    return 0.0
def billboard(o, cp): o.rotation_euler = (cp - o.location).to_track_quat("Z", "Y").to_euler()
def place_puffs(t, cp, rm, fm):
    srcs = []
    if CHIN <= t < OJIGI + 0.4: srcs.append(("steam", head(rm) + V((0, 0, 0.12)), CHIN, 10))
    if DORON <= t < DORON + 1.4: srcs.append(("smoke", LPOS + V((0, 0, 0.9)), DORON, 20))
    k = 0
    for kind, p, t0, n in srcs:
        for j in range(n):
            if k >= len(PUFFS): break
            o = PUFFS[k]; k += 1; ph = j * 2.399
            if kind == "steam":
                u = ((t - t0) * 0.9 + j / n) % 1.0
                o.location = p + V((0.12 * math.sin(ph + 3 * u), 0.12 * math.cos(ph), 0.45 * u)); s_ = 0.16 * math.sin(math.pi * u)
            else:
                u = clamp((t - t0) / 1.2); a = ph
                o.location = p + V((math.cos(a) * 0.65 * (0.3 + u), math.sin(a) * 0.35 * (0.3 + u) - 0.25, (j % 5 - 2) * 0.22 + 0.35 * u))
                s_ = (0.38 + 0.3 * u) * (1 - u ** 2)
            o.scale = (max(0.001, s_), max(0.001, s_), 1); o.hide_render = s_ < 0.01; billboard(o, cp)
    for o in PUFFS[k:]: o.hide_render = True

SKY6 = bpy.data.objects["sky"]
def place(t_in):
    t = remap(t_in); tc = twos(t)
    w = where(t)
    if w == "lair": place_sil(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    SKY6.hide_render = w != "store"
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    if STAGE == "light":
        for o in STORE_L: o.hide_render = w != "store"
        KEY.hide_render = w != "store"
        for o in [L_RED, L_FILL] + L_EMPTY + L_RIMS: o.hide_render = w != "lair"
        BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1) if w != "lair" else (0.01, 0.0, 0.01, 1)
        eb = 6.0 * (1 + 2.5 * ramp(t, TSUZUKU - 0.2, 0.4))
        try: [n for n in BOSS_EYE.node_tree.nodes if n.type == "EMISSION"][0].inputs[1].default_value = eb
        except Exception: pass
        try: [n for n in ONI_EYE.node_tree.nodes if n.type == "EMISSION"][0].inputs[1].default_value = 6.0 * (1 + 3.0 * ramp(t, ONI + 0.3, 0.3))
        except Exception: pass
        L_CARD.hide_render = not (w == "lair" and t >= CARD - 0.5)
        L_CARD.location = PCARD.matrix_world.translation + V((0, -0.3, 0.1)); L_CARD.data.energy = 30 * ramp(t, CARD - 0.3, 0.5)
        L_ONI.hide_render = not (w == "lair" and t >= ONI)
        L_ONI.location = sil_head("oni") + V((0, -0.8, 0.2)); L_ONI.data.energy = 60 * ramp(t, ONI + 0.3, 0.3)
    PCARD.hide_render = t < CARD - 0.2
    # 鬼が一歩、前へ
    if w == "lair":
        u = ramp(t, ONI + 0.2, 0.35); SIL["oni"].location = ONI0 + V((0.5, -0.8, 0)) * u + V((0, 0, 0.05 * math.sin(math.pi * u)))
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if GOCHIN <= t < PINCH: e = "shockc"
    elif CHIN <= t < CHIN + 0.8: e = "shock" if int(t * 12) % 2 else "shockc"
    elif talking("rei", t):
        e = ("blushtalk" if mouth("rei", t) else "blush") if t >= PINCHJA else ("coldtalk" if mouth("rei", t) else "cold")
    elif t >= PINCHJA and t < ORG: e = "blush"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # ニセ
    fm, fpose, fvis = fake_state(tc)
    for pn, r_ in FAKE.items():
        on = pn == fpose and fvis; show(r_, on)
        if on: r_.matrix_world = fm
    if GOCHIN <= t < PINCH: fe = "shockc"
    elif PI <= t: fe = "shock" if int(t * 12) % 2 else "shockc"
    elif EHEHE <= t < BARE: fe = "blushtalk" if mouth("fake", t) else "blushsmile"
    elif talking("fake", t): fe = ("smiletalk" if FAKE1 <= t < VS else "coldtalk") if mouth("fake", t) else ("smile" if FAKE1 <= t < VS else "cold")
    elif blink(t, 6): fe = "blink"
    else: fe = "cold"
    set_face(FAKE_FACE[fpose], A("face_toki_%s.png" % fe))
    # ニセのしっぽ（一瞬）
    tail_on = fvis and PEEK <= t < PEEK + 0.35
    for o in objs(FTAIL):
        if o.type == "MESH": o.hide_render = not tail_on
    if tail_on:
        wag = 0.5 * math.sin(20 * t); FTAIL.matrix_world = fm @ Matrix.Translation(V((0.0, -0.12, 0.62))) @ Matrix.Rotation(math.radians(-140), 4, "X") @ Matrix.Rotation(wag, 4, "Y")
    # 九尾
    km, kpose, kvis = kyubi_state(tc)
    for pn, r_ in KYU.items():
        on = pn == kpose and kvis; show(r_, on)
        if on:
            r_.matrix_world = km
            for k, (tp, a) in enumerate(KTAILS[pn]):
                tp.rotation_euler = (math.radians(-35 if pn == "proud" else -10), a * (1.0 if pn == "proud" else 0.6) + 0.1 * math.sin(2.4 * t + k), 0)
    if talking("kyubi", t): ke = "sadtalk" if mouth("kyubi", t) else "sad"
    elif t < KO + 0.6: ke = "shock" if int(t * 12) % 2 else "shockc"
    else: ke = "sadblink" if blink(t, 2) else "sad"
    set_face(KYU_FACE[kpose], A("face_kyubi_%s.png" % ke))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if NIGERU <= t < REI1 or OSARE <= t < OSARE + 1.8 or DOCCHI <= t < DOCCHI + 1.7 or DORON <= t < DORON + 1.0: se = "shock" if mouth("shin", t) else "shockc"
    elif KAWAII <= t < KAWAII + 2.0: se = "blushtalk" if mouth("shin", t) else "blush"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # スキャナー・赤い光
    scan_on = rvis and rpose == "scan"
    for o in objs(SCANNER):
        if o.type == "MESH": o.hide_render = not scan_on
    las = scan_on and PI <= t < DORON
    LASER.hide_render = not las
    if STAGE == "light": L_LASER.hide_render = not las
    if scan_on:
        hand = rm @ V((-0.1, 0.5, 1.3)); tgt = LPOS + V((0, 0, 1.0))
        q = (tgt - hand).to_track_quat("Y", "Z")
        SCANNER.matrix_world = Matrix.Translation(hand) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(-20), 4, "X")
        if las:
            src = hand + (tgt - hand).normalized() * 0.1; L_ = (tgt - src).length
            LASER.matrix_world = Matrix.Translation(src) @ (tgt - src).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, L_, 1))
            L_LASER.location = tgt + V((0, -0.25, 0)); L_LASER.data.energy = 40
    # 汗
    sw_on = rvis and (PINCH <= t < SHUFFLE or PINCHJA - 0.3 <= t < ORG)
    SWEAT.hide_render = not sw_on
    if sw_on:
        drip = 0.03 * ((t * 0.8) % 1.0)
        SWEAT.matrix_world = rm @ Matrix.Translation(V((-0.13, 0.05, 1.58 - drip)))
    # 湯気・煙
    place_puffs(t, cp, rm, fm)
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003); BLOB_REI.hide_render = not rvis
    fpos = (fm if fvis else km).to_translation(); BLOB_FAKE.location = (fpos.x, fpos.y, 0.0035); BLOB_FAKE.hide_render = not (fvis or kvis)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004); BLOB_SHIN.hide_render = not svis
    # ふちの光
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < KO + 0.5
        pinch = PINCH <= t < SHUFFLE
        RIM.data.color = (1.0, 0.25, 0.2) if pinch else ((1.0, 0.4, 0.72) if fight else ((1.0, 0.2, 0.25) if w == "lair" else (0.7, 0.85, 1.0)))
        RIM.data.energy = 260 if pinch else (220 if fight else (60 if w == "lair" else 120))
    return shot
def place_sil(t): pass

IMPS = [(VS, 0.6), (CHIN, 0.6), (GOCHIN, 1.0), (PINCH, 0.5), (SETTLE, 0.4), (PEEK, 0.3), (PI, 0.6), (DORON, 1.0), (KO, 1.0), (ONI + 0.5, 0.8), (CARD, 0.5), (TSUZUKU, 0.5)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(PINCH, OSARE + 0.7), (DOCCHI, KAWAII), (SCAN, PI + 0.4), (KO, KO + 0.7), (ONI + 0.3, CARD), (CARD, TSUZUKU), (TSUZUKU, END)]
SPEED = [(SHUFFLE, SETTLE), (OJIGI + 0.9, GOCHIN)]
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
