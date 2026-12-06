"""
create_kb10.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第10話 出張編「飛んでいく肉まん」（四天王・天狗）
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb10.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...]
  店（原点）・山頂（x=60）・アジト（x=90）を同じシーンに建てて、カットで行き来する
  天狗は姿を見せる（赤い顔・長い鼻・黒い羽・一本歯の下駄・団扇）。アジトの首領たちは、まだ黒いシルエット
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST, kb9_sets as SS, kb10_sets as MS
from kb7_toilet import _uv_box_front, usph
from kb10_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB10" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb10_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB10
    LINES = [list(l) for l in KB10]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12
def where(t):
    if t < MAP: return "store"
    if t < ORG: return "snow"
    return "lair"

# ================================================================ 店・山頂・アジト
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
S = ST.build(A)
DOORS = S["DOORS"]
SN = MS.summit(A); LR = SS.lair(A)
O2, O3, KM = MS.O2, SS.O3, MS.K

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
def face_dir(o, p, d): o.location = p; o.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def robe(root, name, mat, r0=0.21, r1=0.15, z0=0.04, z1=0.88):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r0, radius2=r1, depth=z1 - z0, location=(0, 0.0, (z0 + z1) / 2), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = name + "_robe"; o.scale = (1.0, 0.82, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = root; return o

REI_POSES = {
    "idle": None,
    "think": {"R": ((-0.18, 0.18, 1.12), (-0.06, 0.16, 1.36)), "L": ((0.18, 0.16, 1.08), (0.04, 0.2, 1.1))},
    "ask": {"R": ((-0.2, 0.24, 1.18), (-0.14, 0.46, 1.22)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "show": {"R": ((-0.16, 0.26, 1.15), (-0.08, 0.5, 1.12)), "L": ((0.16, 0.26, 1.15), (0.08, 0.5, 1.12))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=arms)
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "point": {"R": ((-0.2, 0.22, 1.3), (-0.2, 0.5, 1.36)), "L": None},
              "hold": {"R": ((-0.2, 0.2, 1.1), (-0.14, 0.38, 1.25)), "L": None},
              "cold": {"R": ((-0.22, 0.2, 1.2), (0.1, 0.16, 1.32)), "L": ((0.22, 0.2, 1.2), (-0.1, 0.16, 1.32))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    arms = {k: v for k, v in (arms or {}).items() if v}
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms or None)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 天狗：赤い顔、白い山伏の服、黒い羽、一本歯の下駄、団扇
TG = {"blazer": (0.94, 0.92, 0.84), "pants": (0.9, 0.86, 0.76), "shirt": (0.95, 0.95, 0.92), "skin": (0.86, 0.22, 0.16), "shoe": (0.45, 0.3, 0.18)}
TENGU_POSES = {"idle": {"R": ((-0.24, 0.08, 1.12), (-0.14, 0.06, 0.98)), "L": ((0.24, 0.08, 1.12), (0.14, 0.06, 0.98))},     # 腰に手
               "fan": {"R": ((-0.26, 0.1, 1.42), (-0.24, 0.26, 1.66)), "L": ((0.24, 0.08, 1.12), (0.14, 0.06, 0.98))},       # 団扇をふりあげる
               "proud": {"R": ((-0.24, 0.2, 1.22), (-0.06, 0.24, 1.3)), "L": ((0.24, 0.2, 1.22), (0.06, 0.24, 1.3))},     # 腕組み
               "panic": {"R": ((-0.24, 0.16, 1.32), (-0.1, 0.24, 1.52)), "L": ((0.24, 0.16, 1.32), (0.1, 0.24, 1.52))},
               "sad": {"R": ((-0.2, 0.06, 1.1), (-0.2, 0.08, 0.86)), "L": ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))}}
FAN_HAND = {pn: (a["R"][1] if a else None) for pn, a in TENGU_POSES.items()}
TNG = {}
FANM = ST.cmat("fanm", (0.3, 0.6, 0.25), shade=(0.15, 0.32, 0.15), rim=0.3)
WINGM = ST.cmat("wingm", (0.08, 0.07, 0.1), shade=(0.03, 0.03, 0.05), rim=0.5)
POMM = ST.cmat("pomm", (0.92, 0.5, 0.75))
BLKM = ST.cmat("tokinm", (0.06, 0.05, 0.06), gloss=0.4)
WINGS = {}
def cone(name, loc, r1, r2, h, rot, m, parent):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m); o.parent = parent; return o
for pn, arms in TENGU_POSES.items():
    nm = "tengu_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.93, 0.93, 0.96), face="tengu", arms=arms); recolor(r_, TG)
    for o in r_.children:
        if o.name.startswith(nm + "_legs"): o.scale = (1.2, 1.2, 1.0)
    for k, (x, z) in enumerate(((-0.07, 1.3), (0.07, 1.3), (-0.07, 1.15), (0.07, 1.15))):          # 結袈裟のぼんぼん
        usph(nm + "_pom", (x, 0.13, z), 0.035, (1, 1, 1), POMM, 12).parent = r_
    ST.bx(nm + "_tokin", (0, 0.07, 1.72), (0.07, 0.07, 0.06), BLKM).parent = r_                     # 頭襟
    for sx in (-1, 1):
        ST.bx(nm + "_geta", (0.09 * sx, 0.04, -0.02), (0.11, 0.25, 0.03), ST.cmat("getam", (0.55, 0.38, 0.22))).parent = r_
        ST.bx(nm + "_ha", (0.09 * sx, 0.04, -0.09), (0.03, 0.2, 0.12), ST.cmat("getaha", (0.45, 0.3, 0.18))).parent = r_
        piv = empty(nm + "_wpiv", r_); piv.location = (0.1 * sx, -0.12, 1.3)
        w = ST.bx(nm + "_wing", (0.38 * sx, 0, -0.05), (0.62, 0.035, 0.5), WINGM, rot=(0, -0.45 * sx, 0)); w.parent = piv
        w2 = ST.bx(nm + "_wing", (0.6 * sx, 0, -0.35), (0.3, 0.03, 0.45), WINGM, rot=(0, -0.2 * sx, 0)); w2.parent = piv
        WINGS.setdefault(pn, []).append((piv, sx))
    if FAN_HAND[pn] and pn == "fan":                                                               # 団扇（八つ手の葉）
        h = V(FAN_HAND[pn])
        W.cyl(nm + "_fanst", tuple(h + V((0, 0, 0.1))), 0.012, 0.22, ST.cmat("fanstm", (0.5, 0.32, 0.16))).parent = r_
        for k in range(7):
            a = math.radians(-75 + k * 25)
            o = usph(nm + "_fan", tuple(h + V((0.16 * math.sin(a), 0.0, 0.26 + 0.16 * math.cos(a)))), 0.08, (0.8, 0.12, 1.4), FANM, 12)
            o.rotation_euler = (0, a, 0); o.parent = r_
    TNG[pn] = r_
# 長い鼻（のびる・折れる）：つけ根が原点、+Z にのびる 1m の円すい
def nose_mesh(name):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.032, radius2=0.012, depth=1.0, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.z += 0.5
    o.data.materials.append(bpy.data.materials["tengu_idle_skin"]); bpy.ops.object.shade_smooth(); return o
NOSE = nose_mesh("tengu_nose"); NOSEP = nose_mesh("tengu_nosep")          # NOSEP：折れて落ちる先っぽ
CHIP = nose_mesh("lair_nosechip")                                          # アジトの床に置かれた、折れた鼻
for n in ("tengu_nose", "tengu_nosep", "lair_nosechip"): AN.DYN_SCALE.add(n)

# ---- アジトのシルエット（黒塗り＋光る目）：首領・鬼・九尾（天狗の席は空いている）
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
# 首領の手のポイントカード（ほんのり光る）
PCARD_M = ST.etex("pcard_m", A("kb10_card.png"), 0.9)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.1, 0.47, 1.3), rotation=(math.radians(100), 0, math.pi)); PCARD = bpy.context.object; PCARD.name = "sil_pcard"
PCARD.scale = (0.16, 0.1, 1); PCARD.data.materials.append(PCARD_M); PCARD.parent = b_; PCARD.visible_shadow = False; AN.NO_LINE.add("sil_pcard")
b_, _ = T.boy("sil_oni", (0, 0, 0), face="yota"); blacken(b_)
for sx in (-1, 1): cone("sil_oni_horn", (0.08 * sx, 0, 1.72), 0.035, 0.0, 0.2, (0, 0.35 * sx, 0), SILM, b_)
cone("sil_oni_club", (0.3, 0.12, 1.15), 0.035, 0.07, 0.9, (0.35, -0.25, 0), SILM, b_)
eyes(b_, 1.575, 0.118, (1.0, 0.85, 0.2), name="oni_eye"); SIL["oni"] = b_
g_, _ = T.girl("sil_kyubi", (0, 0, 0), face="toki", ponytail=False); blacken(g_)
for sx in (-1, 1): cone("sil_kyubi_ear", (0.075 * sx, -0.01, 1.6), 0.045, 0.0, 0.14, (0, 0.3 * sx, 0), SILM, g_)
TAILS = []
for k in range(9):
    a = math.radians(-60 + k * 15)
    TAILS.append(cone("sil_kyubi_tail", (0.32 * math.sin(a), -0.28, 0.85 + 0.3 * math.cos(a)), 0.09, 0.01, 0.6, (math.radians(-20), a, 0), SILM, g_))
eyes(g_, 1.45, 0.108, (1.0, 0.85, 0.2), name="kyubi_eye"); SIL["kyubi"] = g_
SCALE = {"boss": 1.3, "oni": 1.25, "kyubi": 1.0}
for k, r_ in SIL.items():
    p = LR["SLOTS"][k]; r_.location = p; r_.scale = (SCALE[k],) * 3
    r_.rotation_euler = (0, 0, math.pi + {"oni": -0.35, "kyubi": 0.35, "boss": 0.0}[k])
bpy.context.view_layer.update()
CHIP.location = LR["SLOTS"]["tengu"] + V((0.1, 0, 0.03)); CHIP.rotation_euler = (math.pi / 2, 0, 0.6); CHIP.scale = (1, 1, 0.35)

# ================================================================ 小物
# 肉まん（スチーマーから飛んでいく）
BUNM = ST.cmat("bunm", (0.98, 0.96, 0.9), shade=(0.8, 0.76, 0.72), rim=0.3)
BUNS = []
for k in range(8):
    o = usph("bun", (0, 0, 0), 0.07, (1, 1, 0.78), BUNM, 16); BUNS.append(o)
STEAMER = V((3.05, 2.6, 1.15))
# 黒い羽根・果たし状（カウンターの上）
FEA_M, _ = T.decal_mat("fea_m", A("kb10_feather.png")); AN.set_spec(FEA_M, flat=True)
FEAP = V((2.05, 2.4, 1.013))
bpy.ops.mesh.primitive_plane_add(size=1, location=FEAP, rotation=(0, 0, -0.5)); FEA = bpy.context.object; FEA.name = "feather"
FEA.scale = (0.08, 0.24, 1); FEA.data.materials.append(FEA_M); FEA.visible_shadow = False
LET_M, _ = T.decal_mat("let_m", A("kb10_letter.png")); AN.set_spec(LET_M, flat=True)
CARDP = V((1.5, 2.38, 1.013))
bpy.ops.mesh.primitive_plane_add(size=1, location=CARDP, rotation=(0, 0, 0.1)); LET = bpy.context.object; LET.name = "letter"
LET.scale = (0.3, 0.2, 1); LET.data.materials.append(LET_M); LET.visible_shadow = False
for n in ("feather", "letter"): AN.NO_LINE.add(n); AN.DYN_SCALE.add(n)
# 天井の、一本歯の下駄のあと（自動ドアからカウンターへ）
GETA_M, _ = T.decal_mat("geta_m", A("kb10_geta.png")); AN.set_spec(GETA_M, flat=True)
G0, G1 = V((1.5, -4.4, 0)), V((2.2, 2.0, 0))
for k in range(12):
    u = k / 11; p = G0.lerp(G1, u) + V((0.12 * (1 if k % 2 else -1), 0, ST.ZC - 0.004)); d = (G1 - G0).normalized()
    bpy.ops.mesh.primitive_plane_add(size=1, location=p, rotation=(math.pi, 0, -math.atan2(-d.x, d.y))); o = bpy.context.object; o.name = "getaprint"
    o.scale = (0.2, 0.4, 1); o.data.materials.append(GETA_M); o.visible_shadow = False
AN.NO_LINE.add("getaprint"); AN.DYN_SCALE.add("getaprint")
# 木の葉・土ぼこり（カメラに向ける板）
LEAF_M, _ = T.decal_mat("leaf_m", A("kb10_leaf.png")); AN.set_spec(LEAF_M, flat=True)
NF = 90; LEAVES = []; rf = random.Random(77)
FL0 = [(rf.uniform(-1, 1), rf.uniform(-1, 1), rf.uniform(0, 1), rf.uniform(0.6, 1.4), rf.uniform(0, 6.28)) for _ in range(NF)]
for k in range(NF):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "leaf"; o.data.materials.append(LEAF_M); o.visible_shadow = False; LEAVES.append(o)
AN.NO_LINE.add("leaf"); AN.DYN_SCALE.add("leaf")
DUST_M, _ = T.decal_mat("dust_m", A("kb9_flake.png")); AN.set_spec(DUST_M, base=(0.75, 0.68, 0.58), flat=True)
DUSTS = []
for k in range(12):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "dust"; o.data.materials.append(DUST_M); o.visible_shadow = False; DUSTS.append(o)
AN.NO_LINE.add("dust"); AN.DYN_SCALE.add("dust")
# 新人が刺さった穴
HOLE_M = ST.cmat("holem", (0.3, 0.24, 0.18), shade=(0.18, 0.14, 0.12))
HOLE = W.cyl("hole", (0, 0, 0.01), 0.26, 0.02, HOLE_M)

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
MOON = light("SUN", "moon", (0, 0, 6), 2.6, (0.85, 0.88, 1.0), LIGHT_RIG, rot=(math.radians(50), 0, math.radians(200))); MOON.data.angle = math.radians(1.0)
SN_FILL = light("AREA", "snfill", O2 + V((0, -5, 3)), 260, (0.62, 0.68, 1.0), LIGHT_RIG, 6.0); SN_FILL.rotation_euler = (math.radians(55), 0, 0); SN_FILL.data.use_shadow = False
KM_L = light("POINT", "kmlight", KM + V((0, 2.5, 3.0)), 300, (1.0, 0.9, 0.65), LIGHT_RIG); KM_L.data.use_shadow = False   # 月の側からの光
L_RED = light("SPOT", "lred", O3 + V((0, 3.0, 5.0)), 2500, (1.0, 0.15, 0.2), LIGHT_RIG, rot=(math.radians(-35), 0, 0)); L_RED.data.spot_size = 1.6; L_RED.data.spot_blend = 0.6
L_RIMS = []
for k, p in LR["SLOTS"].items():
    if k == "tengu": continue
    o = light("SPOT", "lrim", p + V((0, 1.6, 2.6)), 500, (0.9, 0.2, 0.5) if k != "boss" else (1.0, 0.2, 0.15), LIGHT_RIG)
    o.rotation_euler = ((p + V((0, 0, 1.2)) - o.location).to_track_quat("-Z", "Y").to_euler()); o.data.spot_size = 0.9; o.data.use_shadow = False; L_RIMS.append(o)
L_EMPTY = light("SPOT", "lempty", LR["SLOTS"]["tengu"] + V((0, 0, 3.2)), 400, (1.0, 0.85, 0.6), LIGHT_RIG, rot=(0, 0, 0)); L_EMPTY.data.spot_size = 0.5; L_EMPTY.data.use_shadow = False
L_FILL = light("AREA", "lfill", O3 + V((0, -4, 1.0)), 40, (0.45, 0.3, 0.8), LIGHT_RIG, 6.0); L_FILL.rotation_euler = (math.radians(80), 0, 0); L_FILL.data.use_shadow = False
L_CARD = light("POINT", "lcard", (0, 0, 0), 0, (0.4, 1.0, 0.6), LIGHT_RIG); L_CARD.data.use_shadow = False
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
BLOB_REI, BLOB_SHIN, BLOB_TNG = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_tng", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "tengu_", "sil_", "bun", "leaf", "dust", "feather", "letter", "getaprint", "lair_nose")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "feather", "letter", "getaprint", "leaf", "dust",
     "m_ground", "m_sky", "m_cloud", "l_floor", "l_wall", "l_emblem", "l_puddle", "blob", "hidden_", "sil_pcard"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "tengu_", "bun")): return 0.0045
    if n.startswith(("sil_", "lair_nose")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TNG_FACE = {pn: bpy.data.materials["tengu_%s_facemat" % pn] for pn in TNG}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # 店：レジの中
SHIN_H = V((2.35, 1.5, 0))                                   # 店：カウンターの前
TOP = KM + V((0, 0, 1.0))                                    # 天狗岩のてっぺん
TGP = KM + V((0, -1.5, 0))                                   # 天狗が地面に降りてからの立ち位置
REIS = O2 + V((0.95, -0.85, 0)); SHINS = O2 + V((-0.8, -0.7, 0))
LAND = SHINS + V((0.5, 0.35, 0))                             # 新人が落ちてくる所
FLAG_R = Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")   # 旗みたいに横になる（顔は上、手は +y）

def nose_len(t):
    """鼻の長さ（m）と、折れたか"""
    if t < NOBI: return 0.2, False
    if t < POKI:
        u = ease((t - NOBI) / 1.6); boing = 0.06 * math.sin(14 * (t - NOBI)) * math.exp(-3 * max(0.0, t - NOBI - 1.6))
        return 0.2 + 1.4 * u + boing, False
    return 0.07, True

def shin_state(t):
    """(行列, ポーズ, 見えるか)"""
    w = where(t)
    if w == "lair": return Matrix.Identity(4), "idle", False
    if w == "store":
        if t < MANUAL + 0.6:                                     # 突風：カウンターにつかまって、旗みたいに横になる
            wave = 0.12 * math.sin(9 * t) + 0.06 * math.sin(23 * t)
            return Matrix.Translation(V((2.35, 0.55, 0.9))) @ Matrix.Rotation(wave, 4, "X") @ FLAG_R, "flail", True
        d = NY if t < CLUE3 else flat(SHIN_H, REI0)
        pn = "point" if CLUE1 <= t < CLUE2 or t >= CLUE3 else "idle"
        hop = 0.25 * max(0.0, math.sin(math.pi * clamp((t - MANUAL - 0.6) / 0.4))) if t < MANUAL + 1.0 else 0.0
        return Matrix.Translation(SHIN_H + V((0, 0, hop))) @ rot_to(d), pn, True
    d = flat(SHINS, TGP)
    if t < TOBU: return Matrix.Translation(SHINS) @ rot_to(d), ("flail" if t >= KAZE else "idle"), True
    if t < STAR + 0.3:                                           # 空へ飛ばされる（くるくる）
        u = (t - TOBU) / (STAR + 0.3 - TOBU)
        p = SHINS + V((-2.0 * u, -6.0 * u, 14.0 * u ** 1.4))
        return Matrix.Translation(p) @ rot_to(d) @ Matrix.Rotation(9 * u, 4, "Y") @ Matrix.Rotation(5 * u, 4, "X"), "flail", True
    if t < RAKKA: return Matrix.Identity(4), "flail", False
    u = clamp((t - RAKKA) / 0.35)
    if u < 1:                                                    # 頭から落ちてくる
        p = LAND + V((0, 0, 1.55 + 9.0 * (1 - u) ** 2))
        return Matrix.Translation(p) @ rot_to(d) @ Matrix.Rotation(math.pi, 4, "X"), "flail", True
    kick = 0.08 * math.sin(16 * t)
    return Matrix.Translation(LAND + V((0, 0, 1.55))) @ rot_to(d) @ Matrix.Rotation(math.pi + kick, 4, "X"), "flail", True
def shin_head(t): m, _, _ = shin_state(twos(t)); return m @ V((0, 0.0, 1.57))
def rei_state(t):
    """(位置, 向き, ポーズ, 見えるか)"""
    w = where(t)
    if w == "lair": return REI0, NY, "idle", False
    if w == "store": return REI0, NY, ("think" if CLUE2 <= t < MAP else "idle"), True
    d = flat(REIS, TGP)
    if HOMERU <= t < NOBI + 1.0 or HISSATSU <= t < KO: return REIS, d, "ask", True
    return REIS, d, "idle", True
def rei_mat(t):
    p, d, pn, _ = rei_state(t); return Matrix.Translation(p) @ rot_to(d)
def rei_head(t): return rei_mat(twos(t)) @ V((0, 0, 1.44))
def tengu_state(t):
    """(行列, ポーズ, 見えるか, はばたき)"""
    if where(t) != "snow" or t < YUKI: return Matrix.Identity(4), "idle", False, 0.0
    d = flat(TGP, (REIS + SHINS) / 2)
    if t < YUKI + 1.2:                                           # 空から、岩の上へ
        u = ease((t - YUKI) / 1.2); p = (TOP + V((1.5, 1.0, 6.0))).lerp(TOP, u)
        return Matrix.Translation(p) @ rot_to(NY), "proud", True, 1.0
    if t < VS:
        return Matrix.Translation(TOP) @ rot_to(NY), "proud", True, 0.15
    if t < FIGHT + 0.15:                                         # ひらりと地面へ
        u = ease((t - VS) / 0.95); p = TOP.lerp(TGP, u) + V((0, 0, 0.8 * math.sin(math.pi * u)))
        return Matrix.Translation(p) @ rot_to(d), "proud", True, 0.6
    if t < HOMERU: return Matrix.Translation(TGP) @ rot_to(d), ("fan" if KAZE <= t < STAR + 0.3 else "idle"), True, (0.5 if KAZE <= t < STAR else 0.1)
    if t < POKI: return Matrix.Translation(TGP) @ rot_to(d), "proud", True, 0.1
    if t < SAIJAKU: sh = 0.03 * math.sin(50 * t) * (1 - clamp((t - POKI) / 0.8)); return Matrix.Translation(TGP + V((sh, 0, 0))) @ rot_to(d), "panic", True, 0.0
    return Matrix.Translation(TGP) @ rot_to(d) @ Matrix.Diagonal((1, 1, 0.94, 1)), "sad", True, 0.0
def tengu_head(t):
    m, _, _, _ = tengu_state(twos(t)); return m @ V((0, 0, 1.57))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
SL = LR["SLOTS"]
def sil_head(k): return SL[k] + V((0, 0, (1.57 if k != "kyubi" else 1.44) * SCALE[k]))
def CK(t):
    if t < NIGERU: k = ramp(t, 0, 0.9); return V((1.3, -0.9, 1.35)) + V((0.15, 0.3, 0.0)) * k, V((2.3, 1.1, 1.0)), 20, "hook"
    if t < MANUAL: return V((3.6, 0.2, 1.35)), V((2.3, 1.3, 1.0)), 18, "nigeru"
    if t < CLUE1:
        c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "manual"
    if t < CLUE2: return FEAP + V((0.0, -0.02, 0.42 - 0.08 * ramp(t, CLUE1, 1.4))), FEAP, 30, "clue1"
    if t < CLUE3:
        k = ramp(t, CLUE2, 1.6); return V((1.9, 0.4, 1.0)), V((1.8, -1.2 + 1.5 * k, ST.ZC)), 16, "clue2"
    if t < CLUE3 + 0.9: return CARDP + V((0.0, -0.02, 0.5)), CARDP, 30, "clue3"
    if t < MAP:
        h = shin_head(t); return h + V((-0.35, -0.95, -0.05)), h + V((0, 0, -0.15)), 24, "clue3b"
    if t < YUKI:
        if t < SNOW + 0.3 + 1.0: k = ramp(t, SNOW, 1.6); return O2 + V((0.3, -4.6, 1.5)).lerp(V((0.2, -3.9, 1.4)), k), O2 + V((0, 0.8, 1.2)), 18, "snow"
        h = shin_head(t); return h + V((0.45, 0.75, -0.02)), h + V((0, 0, -0.12)), 26, "takai"
    if t < VS:
        if t < YUKI + 1.3: return O2 + V((0.5, -2.6, 1.0)), tengu_head(t).lerp(TOP + V((0, 0, 1.3)), 0.4), 18, "tengu"
        h = tengu_head(t); return h + V((0.3, -1.0, -0.15)), h + V((0, 0, -0.12)), 26, "tengu"
    if t < FIGHT: return O2 + V((1.7, -3.4, 1.55)), O2 + V((0, 0.3, 1.0)), 16, "vs"
    if t < TOBU + 0.3: return O2 + V((-3.2, -1.6, 1.3)), (SHINS + TGP) / 2 + V((0, 0, 1.0)), 18, "kaze"
    if t < STAR + 0.5:
        s = shin_head(min(t, STAR)); return SHINS + V((1.2, -2.0, 1.0)), s, 18, "tobu"
    if t < NOBI:
        c = CU(rei_head(t), flat(REIS, TGP), 1.0, -0.15, -0.05, 26); return c[0], c[1], c[2], "homeru"
    if t < HISSATSU:                                              # 横から：鼻がのびる
        h = tengu_head(t); L, _ = nose_len(t); f = flat(TGP, (REIS + SHINS) / 2); side = V((-f.y, f.x, 0))
        return h + side * (1.5 + 0.9 * L) + f * (0.2 + 0.3 * L) + V((0, 0, -0.1)), h + f * (0.3 * L) + V((0, 0, -0.3)), 22, "nobi"
    if t < POKI - 0.3:
        c = CU(rei_head(t), flat(REIS, TGP), 0.95, -0.12, -0.03, 28); return c[0], c[1], c[2], "hissatsu"
    if t < SAIJAKU:
        h = tengu_head(t); f = flat(TGP, (REIS + SHINS) / 2); side = V((-f.y, f.x, 0))
        return h + side * 2.2 + f * 0.9 + V((0, 0, -0.1)), h + f * 0.6 + V((0, 0, -0.35)), 20, "poki"
    if t < RAKKA:
        h = tengu_head(t); f = flat(TGP, (REIS + SHINS) / 2); return h + f * 1.0 + V((0.12, 0, 0.0)), h + V((0, 0, -0.08)), 28, "saijaku"
    if t < ORG: return O2 + V((1.6, -3.3, 1.2)), LAND + V((0, 0, 0.7)), 20, "rakka"
    if t < KYUBI:
        k = ramp(t, LAIR, 2.0); return O3 + V((0, -5.2, 1.5)).lerp(V((0, -4.0, 1.7)), k), O3 + V((0, 1.5, 1.6)), 20, "lair"
    if t < BOSS2:
        h = sil_head("kyubi"); return h + V((-0.35, -1.15, -0.05)), h + V((0, 0, -0.2)), 26, "kyubi"
    if t < CARD:
        h = sil_head("boss"); return h + V((0, -1.6, -0.15)), h + V((0, 0, -0.1)), 30, "boss"
    if t < TSUZUKU:
        c = PCARD.matrix_world.translation; k = ramp(t, CARD, 1.6)
        return c + V((0.15, -0.75, 0.25)).lerp(V((0.05, -0.45, 0.15)), k), c, 32, "card"
    h = sil_head("boss"); return h + V((0, -1.3, -0.12)), h + V((0, 0, -0.1)), 30, "boss2"

def aim(o, p, look, up=None):
    o.location = p
    if up is None: o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler(); return
    f = (look - p).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
TOPDOWN = ("clue1", "clue3")
HITSTOP = [(STAR, 0.12), (POKI, 0.12), (KO, 0.15)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((HOOK, 0.012, 2.6), (POKI, 0.05, 0.4), (KO, 0.04, 0.4), (KAZE, 0.02, 1.2), (RAKKA + 0.35, 0.05, 0.4), (TSUZUKU - 0.2, 0.01, 0.6)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    if t < MANUAL + 0.5: return 0.6 + 0.4 * abs(math.sin(5 * t))       # 突風でガタガタ
    return 0.0
def billboard(o, cp):
    o.rotation_euler = (cp - o.location).to_track_quat("Z", "Y").to_euler()
def place_leaves(t, w, cp, look):
    storm = (w == "store" and t < MANUAL + 0.5) or (w == "snow" and KAZE <= t < STAR + 0.4)
    calm_snow = w == "snow" and not storm
    if w == "lair" or not (storm or calm_snow):
        for o in LEAVES: o.hide_render = True
        return
    c = look.lerp(cp, 0.5); R_ = 2.4; Hh = 2.6
    for k, o in enumerate(LEAVES):
        if calm_snow and k % 4: o.hide_render = True; continue
        bx_, by_, bz, sz, ph = FL0[k]
        o.hide_render = False
        if storm:
            dirv = V((0.3, -1.0, 0.0)) if w == "store" else flat(TGP, SHINS)
            sp = 6.0 * sz; ax = (bx_ * R_ + sp * t) % (2 * R_) - R_
            q = c + dirv * ax + V((-dirv.y, dirv.x, 0)) * by_ * R_ * 0.6
            z = 0.2 + bz * 2.2 + 0.2 * math.sin(3 * t + ph)
        else:
            q = c + V((bx_ * R_ + 0.3 * math.sin(0.7 * t + ph), by_ * R_, 0)); z = ((bz * Hh - 0.3 * sz * t) % Hh)
        o.location = (q.x, q.y, z); billboard(o, cp); o.rotation_euler.z += 4 * t * sz + ph
        s_ = 0.05 * sz; o.scale = (s_, s_, 1)
def place_buns(t):
    for k, o in enumerate(BUNS):
        ph = k / len(BUNS); on = t < MANUAL + 0.8
        o.hide_render = not on
        if not on: continue
        u = (t * 0.7 + ph) % 1.0                                      # スチーマーから自動ドアへ、ふわっと飛んでいく
        p = STEAMER.lerp(V((1.2 + 0.6 * math.sin(k), -4.8, 1.4)), u) + V((0, 0, 0.5 * math.sin(math.pi * u) + 0.1 * math.sin(7 * t + k)))
        o.location = p; o.rotation_euler = (3 * t + k, 2 * t, 0)
def place_dust(t, cp):
    srcs = []
    if YUKI + 1.1 <= t < YUKI + 2.2: srcs.append((TOP, YUKI + 1.1, 0.5))
    if FIGHT - 0.1 <= t < FIGHT + 1.0: srcs.append((TGP, FIGHT - 0.1, 0.4))
    if RAKKA + 0.35 <= t < RAKKA + 1.6: srcs.append((LAND, RAKKA + 0.35, 0.5))
    k = 0
    for p, t0, spread in srcs:
        for j in range(12):
            if k >= len(DUSTS): break
            o = DUSTS[k]; k += 1
            u = clamp((t - t0) / 1.0); a = j * 2 * math.pi / 12
            o.location = p + V((math.cos(a) * spread * (0.4 + u), math.sin(a) * spread * (0.4 + u), 0.1 + 0.3 * u))
            s_ = (0.12 + 0.2 * u) * (1 - u); o.scale = (max(0.001, s_), max(0.001, s_), 1); o.hide_render = s_ < 0.01; billboard(o, cp)
    for o in DUSTS[k:]: o.hide_render = True

SKY6 = bpy.data.objects["sky"]; SKY9S = [o for o in bpy.data.objects if o.name.startswith("m_sky")]
def place(t_in):
    t = remap(t_in); tc = twos(t)
    w = where(t)
    if w == "lair": place_sil(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look, V((0, 1, 0)) if shot in TOPDOWN else None); cam.data.lens = lens
    SKY6.hide_render = w != "store"
    for o in SKY9S: o.hide_render = w != "snow"
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    if STAGE == "light":
        for o in STORE_L: o.hide_render = w != "store"
        KEY.hide_render = w != "store"
        MOON.hide_render = w != "snow"; SN_FILL.hide_render = w != "snow"; KM_L.hide_render = w != "snow"
        for o in [L_RED, L_FILL, L_EMPTY] + L_RIMS: o.hide_render = w != "lair"
        BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1) if w != "lair" else (0.01, 0.0, 0.01, 1)
        eb = 6.0 * (1 + 2.5 * ramp(t, TSUZUKU - 0.2, 0.4))
        try: [n for n in BOSS_EYE.node_tree.nodes if n.type == "EMISSION"][0].inputs[1].default_value = eb
        except Exception: pass
        L_CARD.hide_render = not (w == "lair" and t >= CARD - 0.5)
        L_CARD.location = PCARD.matrix_world.translation + V((0, -0.3, 0.1)); L_CARD.data.energy = 30 * ramp(t, CARD - 0.3, 0.5)
    PCARD.hide_render = t < CARD - 0.2
    # レイ
    rp, rd, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: face_dir(r_, rp, rd)
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if not svis: pass
    elif t < MANUAL + 1.0 or CLUE3 <= t < MAP or (w == "snow" and (t < YUKI + 1.3 or KAZE <= t)):
        e = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): e = "talk" if mouth("shin", t) else "base"
    else: e = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % e))
    hv = w == "snow" and t >= RAKKA + 0.3
    HOLE.hide_render = not hv
    if hv: HOLE.location = LAND + V((0, 0, 0.005))
    # 天狗
    tm, tpose, tvis, flap = tengu_state(tc)
    for pn, r_ in TNG.items():
        on = pn == tpose and tvis; show(r_, on)
        if on:
            r_.matrix_world = tm
            for piv, sx in WINGS[pn]:
                a = (0.25 + 0.55 * flap * math.sin(18 * t)) if flap > 0.2 else (0.15 + flap * 0.3 * math.sin(4 * t))
                piv.rotation_euler = (0, 0, -sx * a)
            fan = [o for o in r_.children if o.name.startswith("tengu_fan_fan")]
    if talking("tengu", t):
        te = "blushtalk" if NOBI <= t < POKI else ("sadtalk" if t >= POKI else "coldtalk")
        if not mouth("tengu", t): te = {"blushtalk": "blushsmile", "sadtalk": "sad", "coldtalk": "cold"}[te]
    else:
        if t >= SAIJAKU: te = "sad" if not blink(t, 2) else "sadblink"
        elif t >= POKI: te = "shock" if t < POKI + 0.8 else "shockc"
        elif NOBI <= t: te = "blushsmile"
        else: te = "cold" if not blink(t, 2) else "blink"
    set_face(TNG_FACE[tpose], A("face_tengu_%s.png" % te))
    L, broken = nose_len(t)
    NOSE.hide_render = not tvis; NOSEP.hide_render = not (tvis and broken)
    if tvis:
        base = tm @ Matrix.Translation(V((0, 0.125, 1.55))) @ Matrix.Rotation(math.radians(-90), 4, "X")
        NOSE.matrix_world = base @ Matrix.Diagonal((1, 1, L, 1))
        if broken:                                                    # 折れた先っぽが、くるくる落ちる
            u = clamp((t - POKI) / 0.7); tip = base @ V((0, 0, 0.12))
            f = flat(TGP, (REIS + SHINS) / 2)
            p = tip + f * (1.2 + 0.4 * u) + V((0, 0, 0.3 * math.sin(math.pi * u) - 1.45 * u * u))
            p.z = max(p.z, 0.03)
            NOSEP.matrix_world = Matrix.Translation(p) @ (base.to_3x3().to_4x4()) @ Matrix.Rotation(7 * u, 4, "X") @ Matrix.Translation(V((0, 0, -0.6))) @ Matrix.Diagonal((1, 1, 1.2, 1))
    # 店の小物・木の葉・土ぼこり
    place_buns(t); place_leaves(t, w, cp, look); place_dust(t, cp)
    # 丸影
    BLOB_REI.location = (rp.x, rp.y, 0.003); BLOB_REI.hide_render = not rvis
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004); BLOB_SHIN.hide_render = not svis or spos.z > 1.0 or (w == "store" and t < MANUAL + 0.6)
    tpos = tm.to_translation(); BLOB_TNG.location = (tpos.x, tpos.y, 0.005); BLOB_TNG.hide_render = not tvis or tpos.z > 0.5
    # ふちの光
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < KO + 0.5
        RIM.data.color = (1.0, 0.4, 0.72) if fight else ((0.95, 0.85, 0.6) if w == "snow" else ((1.0, 0.2, 0.25) if w == "lair" else (0.7, 0.85, 1.0)))
        RIM.data.energy = 220 if fight else (60 if w == "lair" else 120)
    return shot
def place_sil(t):
    for k, o in enumerate(TAILS):                                    # 九尾のしっぽが、ゆらゆら
        a = math.radians(-60 + k * 15) + 0.12 * math.sin(2.2 * t + k)
        o.rotation_euler = (math.radians(-20), a, 0)
        o.location = (0.32 * math.sin(a), -0.28, 0.85 + 0.3 * math.cos(a))

IMPS = [(STAR, 0.6), (VS, 0.6), (POKI, 1.0), (KO, 1.0), (CLUE1, 0.3), (CLUE2, 0.3), (CLUE3, 0.4), (YUKI + 1.1, 0.5), (RAKKA + 0.35, 0.7), (CARD, 0.5), (TSUZUKU, 0.5)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(STAR, STAR + 0.6), (HISSATSU, POKI), (KO, KO + 0.7), (CARD, TSUZUKU), (TSUZUKU, END)]
SPEED = [(KAZE, STAR), (NOBI, NOBI + 1.4)]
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
    if os.environ.get("RAYDBG"):
        from bpy_extras.object_utils import world_to_camera_view
        dg = bpy.context.evaluated_depsgraph_get(); fr = cam.data.view_frame(scene=sc); M = cam.matrix_world
        for (u, v) in ((0.1, 0.1), (0.3, 0.15), (0.5, 0.1), (0.9, 0.5), (0.5, 0.9), (0.3, 0.3)):
            # frame corners: 0 tr,1 br,2 bl,3 tl
            a = fr[2].lerp(fr[1], u); b = fr[3].lerp(fr[0], u); q = M @ a.lerp(b, v)
            d = (q - M.translation).normalized()
            hit, loc, nrm, idx, ob, mx = sc.ray_cast(dg, M.translation, d)
            print("RAY f=%d uv=%.1f,%.1f -> %s %s" % (f, u, v, ob.name if ob else None, tuple(round(x, 2) for x in loc) if hit else ""))
        continue
    tmp = os.path.join(OUT, "%04d_tmp.png" % f)
    sc.render.filepath = tmp
    import time; t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    if not TEST and f + 1 <= N:
        json.dump(meta(f / FPS, shot), open(os.path.join(OUT, "%04d.json" % (f + 1)), "w"))
        nx = os.path.join(OUT, "%04d.png" % (f + 1)); shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
    print("frame %s t=%.2f %.1fs" % (path, t, time.time() - t0), flush=True)
