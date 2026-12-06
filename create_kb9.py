"""
create_kb9.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第9話 出張編「凍るおでん」（雪女）＋ 秘密結社「百鬼夜行」
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb9.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...]
  店（原点）・雪山（x=60）・アジト（x=90）を同じシーンに建てて、カットで行き来する
  アジトの幹部とボスはまだ正体を見せないので、真っ黒なシルエット＋光る目だけ
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST, kb9_sets as SS
from kb7_toilet import _uv_box_front, usph
from kb9_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB9" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb9_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB9
    LINES = [list(l) for l in KB9]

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

# ================================================================ 店・雪山・アジト
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
S = ST.build(A)
DOORS = S["DOORS"]
SN = SS.snow(A); LR = SS.lair(A)
O2, O3, KM = SS.O2, SS.O3, SS.K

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
# ---- 雪女：白い着物、長い黒髪、青白い肌
YK = {"blazer": (0.92, 0.96, 1.0), "skirt": (0.92, 0.96, 1.0), "ribbon": (0.55, 0.75, 0.95), "sock": (0.95, 0.97, 1.0), "shoe": (0.85, 0.9, 0.95), "skin": (0.95, 0.97, 1.0)}
YUKI_POSES = {"idle": {"R": ((-0.17, 0.12, 1.0), (-0.06, 0.2, 0.96)), "L": ((0.17, 0.12, 1.0), (0.06, 0.2, 0.96))},
              "cast": {"R": ((-0.22, 0.24, 1.2), (-0.16, 0.48, 1.28)), "L": ((0.22, 0.24, 1.2), (0.16, 0.48, 1.28))},
              "panic": {"R": ((-0.24, 0.16, 1.32), (-0.12, 0.2, 1.5)), "L": ((0.24, 0.16, 1.32), (0.12, 0.2, 1.5))}}
YKR = {}
D_ = math.radians
for pn, arms in YUKI_POSES.items():
    nm = "yuki_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.04, 0.04, 0.07), face="yuki", ponytail=False, arms=arms)
    recolor(r_, YK)
    hm = bpy.data.materials[nm + "_hair"]
    for a in range(-150, 151, 12):                                    # 腰までの長い髪（うしろと横）
        if abs(a) < 40: continue
        H.lock(nm + "_long", hm, r_, D_(a * 0.2), D_(70), D_(a), D_(-40), w0=0.07, k0=1.12, k1=1.16, hang=0.45, out=0.04, thick=0.008)
    robe(r_, nm, bpy.data.materials[nm + "_blazer"], 0.22, 0.16, 0.02, 0.86)
    W.cyl(nm + "_obi", (0, 0, 0.95), 0.13, 0.13, bpy.data.materials[nm + "_ribbon"]).parent = r_
    for o in list(r_.children):
        if o.name.startswith((nm + "_ribbonL", nm + "_ribbonR")): o.hide_render = True; o.name = "hidden_" + o.name
    YKR[pn] = r_

# ---- アジトのシルエット（黒塗り＋光る目）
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
def cone(name, loc, r1, r2, h, rot, m, parent):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m); o.parent = parent; return o
SIL = {}
b_, _ = T.boy("sil_boss", (0, 0, 0), face="yota"); blacken(b_)
cone("sil_boss_cape", (0, -0.02, 0.75), 0.6, 0.2, 1.45, (0, 0, 0), SILM, b_)
for k in range(5): cone("sil_boss_crown", ((k - 2) * 0.055, 0.0, 1.73 + (0.05 if k == 2 else 0)), 0.03, 0.0, 0.18 + (0.08 if k == 2 else 0), (0, (k - 2) * 0.15, 0), SILM, b_)
BOSS_EYE = eyes(b_, 1.575, 0.118, (1.0, 0.1, 0.1), name="boss_eye"); SIL["boss"] = b_
b_, _ = T.boy("sil_oni", (0, 0, 0), face="yota"); blacken(b_)
for sx in (-1, 1): cone("sil_oni_horn", (0.08 * sx, 0, 1.72), 0.035, 0.0, 0.2, (0, 0.35 * sx, 0), SILM, b_)
cone("sil_oni_club", (0.3, 0.12, 1.15), 0.035, 0.07, 0.9, (0.35, -0.25, 0), SILM, b_)
eyes(b_, 1.575, 0.118, (1.0, 0.85, 0.2), name="oni_eye"); SIL["oni"] = b_
b_, _ = T.boy("sil_tengu", (0, 0, 0), face="yota"); blacken(b_)
cone("sil_tengu_nose", (0, 0.22, 1.55), 0.025, 0.004, 0.2, (math.pi / 2, 0, 0), SILM, b_)
for sx in (-1, 1):
    w = ST.bx("sil_tengu_wing", (0.42 * sx, -0.12, 1.25), (0.62, 0.03, 0.75), SILM, rot=(0, -0.5 * sx, 0.2 * sx)); w.parent = b_
ST.bx("sil_tengu_tokin", (0, 0.02, 1.73), (0.07, 0.07, 0.07), SILM).parent = b_
eyes(b_, 1.575, 0.118, (1.0, 0.85, 0.2), name="tengu_eye"); SIL["tengu"] = b_
g_, _ = T.girl("sil_kyubi", (0, 0, 0), face="toki", ponytail=False); blacken(g_)
for sx in (-1, 1): cone("sil_kyubi_ear", (0.075 * sx, -0.01, 1.6), 0.045, 0.0, 0.14, (0, 0.3 * sx, 0), SILM, g_)
for k in range(9):
    a = math.radians(-60 + k * 15)
    cone("sil_kyubi_tail", (0.32 * math.sin(a), -0.28, 0.85 + 0.3 * math.cos(a)), 0.09, 0.01, 0.6, (math.radians(-20), a, 0), SILM, g_)
eyes(g_, 1.45, 0.108, (1.0, 0.85, 0.2), name="kyubi_eye"); SIL["kyubi"] = g_
SCALE = {"boss": 1.3, "oni": 1.25, "tengu": 1.0, "kyubi": 1.0}
for k, r_ in SIL.items():
    p = LR["SLOTS"][k]; r_.location = p; r_.scale = (SCALE[k],) * 3
    r_.rotation_euler = (0, 0, math.pi + {"oni": -0.35, "tengu": -0.15, "kyubi": 0.35, "boss": 0.0}[k])

# ================================================================ 小物
# おでん鍋（カウンター）：上が氷でふさがっている
POT = V((2.6, 2.45, 1.01))
W.cyl("odenpot", POT + V((0, 0, 0.07)), 0.2, 0.14, ST.cmat("potm", (0.72, 0.74, 0.76), gloss=0.6))
ICE = W.glass()
usph("odenice", POT + V((0, 0, 0.14)), 0.2, (1.0, 1.0, 0.55), ICE, 24)
ODM = {"egg": ST.cmat("oden_egg", (0.86, 0.68, 0.4)), "kon": ST.cmat("oden_kon", (0.45, 0.4, 0.38)), "dai": ST.cmat("oden_dai", (0.96, 0.86, 0.62))}
for k, (kind, dx, dy) in enumerate((("egg", -0.08, 0.02), ("dai", 0.07, -0.04), ("kon", 0.0, 0.09), ("egg", 0.09, 0.08))):
    usph("odeni", POT + V((dx, dy, 0.15)), 0.045, (1, 1, 0.8), ODM[kind], 12)
ICIM = ST.cmat("icicle", (0.85, 0.95, 1.0), gloss=0.8, gpos=0.4, rim=0.5)
for k in range(14):
    x = 0.4 + 0.24 * k
    cone("icicle", (x, 2.215, 0.93 - 0.02 * (k % 3)), 0.025, 0.0, 0.12 + 0.05 * (k % 3), (math.pi, 0, 0), ICIM, None)
# 雪の山（床）
SNM = bpy.data.materials["s_snowm"]
for k, (x, y, r) in enumerate(((-1.5, -3.8, 0.5), (2.9, -2.5, 0.4), (-2.8, 1.0, 0.45), (0.3, -1.2, 0.35), (3.2, 0.6, 0.4), (-0.6, 3.3, 0.3))):
    usph("snowpile", (x, y, -0.05), r, (1.4, 1.0, 0.45), SNM, 16)
# 凍った足あと（カウンターの前から自動ドアへ）
FOOT_M, _ = T.decal_mat("foot_m", A("kb9_foot.png")); AN.set_spec(FOOT_M, flat=True)
F0, F1 = V((2.3, 1.9, 0)), V((1.5, -4.6, 0))
for k in range(14):
    u = k / 13; p = F0.lerp(F1, u) + V((0.1 * (1 if k % 2 else -1), 0, 0.004)); d = (F1 - F0).normalized()
    bpy.ops.mesh.primitive_plane_add(size=1, location=p, rotation=(0, 0, math.atan2(-d.x, d.y) + math.pi)); o = bpy.context.object; o.name = "foot"
    o.scale = (0.1, 0.2, 1); o.data.materials.append(FOOT_M); o.visible_shadow = False; AN.NO_LINE.add("foot"); AN.DYN_SCALE.add("foot")
# 氷の名刺（カウンターの上）
CARD_M, _ = T.decal_mat("card_m", A("kb9_card.png")); AN.set_spec(CARD_M, flat=True)
CARDP = V((1.55, 2.38, 1.013))
bpy.ops.mesh.primitive_plane_add(size=1, location=CARDP, rotation=(0, 0, 0.12)); CARD = bpy.context.object; CARD.name = "icecard"
CARD.scale = (0.2, 0.117, 1); CARD.data.materials.append(CARD_M); CARD.visible_shadow = False; AN.NO_LINE.add("icecard"); AN.DYN_SCALE.add("icecard")
# 凍ったおでん（新人が持つ）：くし＋具＋氷
FRO = empty("frozenoden")
W.cyl("fo_stick", (0, 0, 0.12), 0.006, 0.34, ST.cmat("stick", (0.85, 0.7, 0.45))).parent = FRO
for k, kind in enumerate(("kon", "egg", "dai")): usph("fo_gu", (0, 0, 0.16 + 0.07 * k), 0.035, (1, 1, 0.9), ODM[kind], 12).parent = FRO
ST.bx("fo_ice", (0, 0, 0.23), (0.11, 0.11, 0.24), ICE).parent = FRO
# 熱々のおでん（レイの必殺）：カップ＋湯気
HOT = empty("hotoden")
W.cyl("ho_cup", (0, 0, 0.05), 0.065, 0.1, ST.cmat("cupm", (0.97, 0.96, 0.92))).parent = HOT
W.cyl("ho_soup", (0, 0, 0.098), 0.06, 0.005, ST.cmat("soupm", (0.75, 0.55, 0.3), gloss=0.6)).parent = HOT
W.cyl("ho_stick", (0.02, 0, 0.2), 0.005, 0.25, ST.cmat("stick2", (0.85, 0.7, 0.45))).parent = HOT
for k, kind in enumerate(("egg", "dai")): usph("ho_gu", (0.02, 0, 0.14 + 0.06 * k), 0.032, (1, 1, 0.9), ODM[kind], 12).parent = HOT
# 氷のかたまり（新人）と水たまり
ICEBOX = ST.bx("icebox", (0, 0, 0), (0.72, 0.62, 1.95), ICE)
for v in ICEBOX.data.vertices: v.co.z += 0.975
PUD_M = ST.cmat("pudm", (0.55, 0.75, 0.95), gloss=0.9, gpos=0.5, rim=0.0)
PUD_SHIN = W.cyl("pud_shin", (0, 0, 0.004), 1.0, 0.006, PUD_M); PUD_YUKI = W.cyl("pud_yuki", (0, 0, 0.004), 1.0, 0.006, PUD_M)
for o in (PUD_SHIN, PUD_YUKI): AN.NO_LINE.add(o.name); AN.DYN_SCALE.add(o.name); o.visible_shadow = False
# 雪のつぶ（カメラに向ける板）と湯気
FLAKE_M, _ = T.decal_mat("flake_m", A("kb9_flake.png")); AN.set_spec(FLAKE_M, flat=True)
NF = 140; FLAKES = []; rf = random.Random(99)
FL0 = [(rf.uniform(-1, 1), rf.uniform(-1, 1), rf.uniform(0, 1), rf.uniform(0.6, 1.4), rf.uniform(0, 6.28)) for _ in range(NF)]
for k in range(NF):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "flake"; s_ = 0.035 * FL0[k][3]; o.scale = (s_, s_, 1)
    o.data.materials.append(FLAKE_M); o.visible_shadow = False; FLAKES.append(o)
AN.NO_LINE.add("flake"); AN.DYN_SCALE.add("flake")
STEAM_M, _ = T.decal_mat("steam_m", A("kb9_flake.png")); AN.set_spec(STEAM_M, flat=True)
STEAMS = []
for k in range(12):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "steam"; o.data.materials.append(STEAM_M); o.visible_shadow = False; STEAMS.append(o)
AN.NO_LINE.add("steam"); AN.DYN_SCALE.add("steam")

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
MOON = light("SUN", "moon", (0, 0, 6), 2.4, (0.75, 0.85, 1.0), LIGHT_RIG, rot=(math.radians(50), 0, math.radians(200))); MOON.data.angle = math.radians(1.0)
SN_FILL = light("AREA", "snfill", O2 + V((0, -5, 3)), 300, (0.7, 0.8, 1.0), LIGHT_RIG, 6.0); SN_FILL.rotation_euler = (math.radians(55), 0, 0); SN_FILL.data.use_shadow = False
KM_L = light("POINT", "kmlight", KM + V((0, -1.5, 0.6)), 120, (1.0, 0.6, 0.3), LIGHT_RIG); KM_L.data.use_shadow = False
L_RED = light("SPOT", "lred", O3 + V((0, 3.0, 5.0)), 2500, (1.0, 0.15, 0.2), LIGHT_RIG, rot=(math.radians(-35), 0, 0)); L_RED.data.spot_size = 1.6; L_RED.data.spot_blend = 0.6
L_RIMS = []
for k, p in LR["SLOTS"].items():
    o = light("SPOT", "lrim", p + V((0, 1.6, 2.6)), 500, (0.9, 0.2, 0.5) if k != "boss" else (1.0, 0.2, 0.15), LIGHT_RIG)
    o.rotation_euler = ((p + V((0, 0, 1.2)) - o.location).to_track_quat("-Z", "Y").to_euler()); o.data.spot_size = 0.9; o.data.use_shadow = False; L_RIMS.append(o)
L_FILL = light("AREA", "lfill", O3 + V((0, -4, 1.0)), 40, (0.45, 0.3, 0.8), LIGHT_RIG, 6.0); L_FILL.rotation_euler = (math.radians(80), 0, 0); L_FILL.data.use_shadow = False
HEAT = light("POINT", "heat", (0, 0, 0), 0, (1.0, 0.5, 0.15), LIGHT_RIG); HEAT.data.use_shadow = False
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
BLOB_REI, BLOB_SHIN, BLOB_YUKI = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_yuki", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "yuki_", "sil_", "frozen", "fo_", "hot", "ho_", "icebox", "flake", "steam", "odeni", "odenice")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "foot", "icecard", "flake", "steam", "pud_",
     "s_ground", "s_sky", "s_kentr", "l_floor", "l_wall", "l_emblem", "l_puddle", "blob", "hidden_"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "yuki_", "hot", "ho_", "frozen", "fo_")): return 0.0045
    if n.startswith(("sil_",)): return 0.004
    if n.startswith(("odeni", "icicle")): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
YUKI_FACE = {pn: bpy.data.materials["yuki_%s_facemat" % pn] for pn in YKR}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # 店：レジの中
SHIN_H = V((2.35, 1.5, 0))                                   # 店：カウンターの前（凍ったおでん）
YKP = KM + V((0, -1.45, 0))                                  # 雪女の立ち位置（かまくらの前）
REIS = O2 + V((0.95, -0.85, 0)); SHINS = O2 + V((-0.8, -0.7, 0))

def shin_state(t):
    """(行列, ポーズ, 見えるか)"""
    w = where(t)
    if w == "lair": return Matrix.Identity(4), "idle", False
    if w == "store":
        d = NY if t < CLUE3 else flat(SHIN_H, REI0)
        pn = "hold" if t < CLUE1 else ("point" if t < MAP else "idle")
        if CLUE3 <= t: pn = "point"
        hop = 0.06 * abs(math.sin(14 * t)) if t < MANUAL else 0.0
        return Matrix.Translation(SHIN_H + V((0, 0, hop))) @ rot_to(d), pn, True
    d = flat(SHINS, YKP)
    if t < FREEZE:
        sh = 0.02 * math.sin(60 * t)                              # ガタガタふるえる
        return Matrix.Translation(SHINS + V((sh, 0, 0))) @ rot_to(d), "cold", True
    if t < CHIN + 0.25: return Matrix.Translation(SHINS) @ rot_to(d), "flail", True
    if t < CHIN + 1.2:                                          # 氷からとび出す
        u = clamp((t - CHIN - 0.25) / 0.6); return Matrix.Translation(SHINS + V((0, 0, 0.5 * math.sin(math.pi * u)))) @ rot_to(d), "flail", True
    pn = "flail" if t < HISSATSU else ("point" if SHITENNO <= t else "idle")
    return Matrix.Translation(SHINS) @ rot_to(d), pn, True
def shin_head(t): m, _, _ = shin_state(twos(t)); return m @ V((0, 0.0, 1.57))
def rei_state(t):
    """(位置, 向き, ポーズ, 見えるか)"""
    w = where(t)
    if w == "lair": return REI0, NY, "idle", False
    if w == "store": return REI0, NY, ("think" if CLUE2 <= t < MAP else "idle"), True
    d = flat(REIS, YKP)
    if ATATAME <= t < CHIN + 0.3: return REIS, flat(REIS, SHINS), "ask", True
    if HISSATSU <= t < KO + 0.3: return REIS + V((-0.35, 0.35, 0)) * ramp(t, HISSATSU, 0.4), d, "show", True
    if t >= KO + 0.3: return REIS + V((-0.35, 0.35, 0)), d, "idle", True
    return REIS, d, "idle", True
def rei_mat(t):
    p, d, pn, _ = rei_state(t); return Matrix.Translation(p) @ rot_to(d)
def rei_head(t): return rei_mat(twos(t)) @ V((0, 0, 1.44))
def yuki_state(t):
    """(行列, ポーズ, 見えるか, 大きさ)"""
    if where(t) != "snow" or t < YUKI: return Matrix.Identity(4), "idle", False, 1.0
    d = flat(YKP, (REIS + SHINS) / 2)
    if t < YUKI + 0.7:
        u = ease((t - YUKI) / 0.7); p = (KM + V((0, -0.6, 0))).lerp(YKP, u)
        return Matrix.Translation(p) @ rot_to(NY), "idle", True, 1.0
    pn = "cast" if FUBUKI <= t < ATATAME else ("panic" if MELT - 0.4 <= t < KO else "idle")
    if t < MELT:
        float_ = 0.03 * math.sin(2.5 * t)
        return Matrix.Translation(YKP + V((0, 0, float_))) @ rot_to(d), pn, True, 1.0
    u = clamp((t - MELT) / (KO - MELT)); s = lerp(1.0, 0.48, ease(u))
    sq = 1 + 0.15 * math.sin(30 * (t - MELT)) * (1 - u)
    return Matrix.Translation(YKP) @ rot_to(d) @ Matrix.Diagonal((s * sq, s * sq, s / sq, 1)), pn, True, s
def yuki_head(t):
    m, _, _, s = yuki_state(twos(t)); return m @ V((0, 0, 1.44))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
SL = LR["SLOTS"]
def sil_head(k): return SL[k] + V((0, 0, (1.57 if k != "kyubi" else 1.44) * SCALE[k]))
def CK(t):
    if t < NIGERU: k = ramp(t, 0, 0.9); return V((1.75, -0.55, 1.2)) + V((0.1, 0.25, 0.05)) * k, SHIN_H + V((0.15, 0.6, 1.1)), 20, "hook"
    if t < MANUAL:
        h = shin_head(t); return h + V((0.25, -0.85, -0.05)), h + V((0, 0, -0.2)), 24, "nigeru"
    if t < CLUE1:
        c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "manual"
    if t < CLUE2: return V((2.5, 1.0, 1.55)), V((1.7, -3.0, 0.0)), 18, "clue1"
    if t < CLUE3: return CARDP + V((0.0, -0.02, 0.36 - 0.06 * ramp(t, CLUE2, 1.4))), CARDP, 30, "clue2"
    if t < MAP:
        h = shin_head(t); return h + V((-0.35, -0.95, -0.05)), h + V((0, 0, -0.15)), 24, "clue3"
    if t < YUKI:
        k = ramp(t, SNOW, 1.6); return O2 + V((0.3, -4.6, 1.5)).lerp(V((0.2, -3.9, 1.4)), k), O2 + V((0, 0.8, 1.0)), 18, "snow"
    if t < VS:
        if t < YUKI + 0.8: return O2 + V((0.3, -2.4, 1.3)), KM + V((0, -1.0, 0.9)), 20, "yuki"
        h = yuki_head(t); return h + V((0.18, -0.95, 0.0)), h + V((0, 0, -0.12)), 26, "yuki"
    if t < FIGHT: return O2 + V((1.7, -3.4, 1.55)), O2 + V((0, 0.3, 1.0)), 16, "vs"
    if t < FREEZE + 0.6: return O2 + V((-2.0, -2.9, 1.35)), SHINS + V((0.6, 0.6, 1.0)), 16, "fubuki"
    if t < ATATAME: return SHINS + V((1.0, 1.15, 1.2)), SHINS + V((0, 0, 1.0)), 22, "frozen"
    if t < CHIN:
        c = CU(rei_head(t), flat(REIS, SHINS), 1.0, -0.15, -0.05, 26); return c[0], c[1], c[2], "atatame"
    if t < HISSATSU: return SHINS + V((1.15, 1.35, 1.3)), SHINS + V((0, 0, 1.15)), 18, "chin"
    if t < MELT:
        r = rei_head(t); return r + V((1.0, -0.8, -0.1)), r.lerp(yuki_head(t), 0.5) + V((0, 0, -0.25)), 18, "hissatsu"
    if t < SAIJAKU: return YKP + V((0.3, -1.7, 1.05)), YKP + V((0, 0, 0.85 - 0.3 * ramp(t, MELT, 0.8))), 20, "melt"
    if t < SHITENNO: return YKP + V((0.12, -1.05, 0.55)), YKP + V((0, 0, 0.55)), 24, "saijaku"
    if t < ORG:
        h = shin_head(t); return h + V((0.45, 0.65, -0.02)), h + V((0, 0, -0.12)), 26, "shitenno"
    if t < TENGU:
        k = ramp(t, LAIR, 2.0); return O3 + V((0, -5.2, 1.5)).lerp(V((0, -4.0, 1.7)), k), O3 + V((0, 1.5, 1.6)), 20, "lair"
    if t < BOSS2:
        h = sil_head("tengu"); return h + V((0.45, -1.15, -0.05)), h + V((0, 0, -0.2)), 26, "tengu"
    h = sil_head("boss"); k = ramp(t, BOSS2, 2.5)
    return h + V((0, -1.9, -0.2)).lerp(V((0, -1.2, -0.12)), k), h + V((0, 0, -0.1)), 30, "boss"

def aim(o, p, look, up=None):
    o.location = p
    if up is None: o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler(); return
    f = (look - p).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
TOPDOWN = ("clue2",)
HITSTOP = [(FREEZE, 0.12), (CHIN, 0.1), (KO, 0.15)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((FREEZE, 0.04, 0.4), (CHIN, 0.03, 0.3), (KO, 0.05, 0.45), (FUBUKI, 0.012, 1.4), (BOSS2 + 1.2, 0.01, 0.6)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    if CLUE1 - 0.2 <= t < CLUE2: return ramp(t, CLUE1 - 0.2, 0.4)
    return 0.0
def billboard(o, cp):
    o.rotation_euler = (cp - o.location).to_track_quat("Z", "Y").to_euler()
def place_flakes(t, w, cp, look):
    if w == "lair":
        for o in FLAKES: o.hide_render = True
        return
    storm = w == "snow" and FUBUKI <= t < ATATAME
    c = look.lerp(cp, 0.55) if w == "snow" else V((1.0, 0.0, 1.4))
    R_ = 2.6 if w == "snow" else 3.4; Hh = 3.0
    for k, o in enumerate(FLAKES):
        bx_, by_, bz, sz, ph = FL0[k]
        if w == "store" and k % 2: o.hide_render = True; continue
        o.hide_render = False
        vz = 0.45 * sz; vx = (5.5 if storm else 0.3) * sz
        x = c.x + ((bx_ * R_ + vx * t + 0.15 * math.sin(1.3 * t + ph)) + R_) % (2 * R_) - R_
        y = c.y + by_ * R_
        z = ((bz * Hh - vz * t) % Hh) + (0.0 if w == "store" else max(0.0, c.z - 1.5))
        o.location = (x, y, z); billboard(o, cp)
        s_ = 0.035 * sz * (2.2 if storm else 1.0); o.scale = (s_ * (2.5 if storm else 1), s_, 1)
def place_steam(t, cp):
    srcs = []
    if CHIN <= t < CHIN + 1.6 and where(t) == "snow": srcs.append((SHINS + V((0, 0, 1.0)), CHIN, 0.5))
    if HISSATSU <= t < KO + 0.5: srcs.append((rei_mat(t) @ V((0, 0.5, 1.25)), HISSATSU, 0.18))
    if MELT <= t < SAIJAKU + 1.0: srcs.append((YKP + V((0, 0, 0.6)), MELT, 0.45))
    k = 0
    for p, t0, spread in srcs:
        for j in range(6 if len(srcs) > 1 else 12):
            if k >= len(STEAMS): break
            o = STEAMS[k]; k += 1
            ph = ((t - t0) * 0.9 + j / 6.0) % 1.0
            o.location = p + V((spread * math.sin(j * 2.3 + 3 * ph), spread * 0.5 * math.cos(j * 1.7), 0.9 * ph))
            s_ = (0.05 + 0.16 * ph * (1.6 if spread > 0.3 else 1)) * math.sin(math.pi * ph) ** 0.5; o.scale = (s_, s_, 1); o.hide_render = False; billboard(o, cp)
    for o in STEAMS[k:]: o.hide_render = True

SKY6 = bpy.data.objects["sky"]; SKY9 = bpy.data.objects["s_sky"]
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look, V((0, 1, 0)) if shot in TOPDOWN else None); cam.data.lens = lens
    w = where(t)
    SKY6.hide_render = w != "store"; SKY9.hide_render = w != "snow"
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    if STAGE == "light":
        for o in STORE_L: o.hide_render = w != "store"
        KEY.hide_render = w != "store"
        MOON.hide_render = w != "snow"; SN_FILL.hide_render = w != "snow"; KM_L.hide_render = w != "snow"
        for o in [L_RED, L_FILL] + L_RIMS: o.hide_render = w != "lair"
        BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1) if w != "lair" else (0.01, 0.0, 0.01, 1)
        BG.inputs["Strength"].default_value = 1.0
        eb = 6.0 * (1 + 2.5 * ramp(t, BOSS2 + 1.0, 0.4))
        try: [n for n in BOSS_EYE.node_tree.nodes if n.type == "EMISSION"][0].inputs[1].default_value = eb
        except Exception: pass
    # レイ
    rp, rd, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: face_dir(r_, rp, rd)
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    hv = rvis and rpose == "show"; show(HOT, hv)
    if hv: HOT.matrix_world = rei_mat(tc) @ Matrix.Translation(V((0, 0.5, 1.1)))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    frozen = FREEZE <= t < CHIN + 0.25
    if not svis: pass
    elif frozen: e = "shockc"
    elif t < MANUAL or (w == "snow" and t < FREEZE) or (CHIN <= t < HISSATSU) or SHITENNO <= t < ORG or CLUE3 <= t < MAP:
        e = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): e = "talk" if mouth("shin", t) else "base"
    else: e = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % e))
    fv = svis and spose == "hold"; show(FRO, fv)
    if fv: FRO.matrix_world = sm @ Matrix.Translation(V((-0.14, 0.38, 1.12))) @ Matrix.Rotation(0.25, 4, "X")
    # 氷づけ → とける
    iv = svis and FREEZE <= t < CHIN + 0.45
    ICEBOX.hide_render = not iv
    if iv:
        pop = 1 + 0.25 * math.exp(-10 * (t - FREEZE)) * math.sin(30 * (t - FREEZE))
        mz = 1 - ease((t - CHIN) / 0.45) if t >= CHIN else 1.0
        ICEBOX.matrix_world = Matrix.Translation(SHINS) @ rot_to(flat(SHINS, YKP)) @ Matrix.Diagonal((pop, pop, max(0.01, mz * pop), 1))
    pv = w == "snow" and t >= CHIN
    PUD_SHIN.hide_render = not pv
    if pv: s_ = 0.55 * ramp(t, CHIN, 0.5); PUD_SHIN.location = SHINS + V((0, 0, 0.004)); PUD_SHIN.scale = (max(0.01, s_), max(0.01, s_ * 0.8), 1)
    if STAGE == "light":
        hp = ramp(t, ATATAME + 0.6, 0.5) * (1 - ramp(t, CHIN + 0.4, 0.5)) if w == "snow" else 0.0
        HEAT.hide_render = hp < 0.01; HEAT.location = SHINS + V((0.3, -0.5, 1.0)); HEAT.data.energy = 400 * hp
    # 雪女
    ym, ypose, yvis, ys = yuki_state(tc)
    for pn, r_ in YKR.items():
        on = pn == ypose and yvis; show(r_, on)
        if on: r_.matrix_world = ym
    if talking("yuki", t):
        ye = "shock" if t >= MELT and t < KO else ("sadtalk" if t >= KO else "coldtalk")
        if not mouth("yuki", t): ye = {"shock": "shockc", "sadtalk": "sad", "coldtalk": "cold"}[ye]
    else:
        if t >= KO: ye = "sad" if not blink(t, 2) else "sadblink"
        elif t >= HISSATSU: ye = "shockc"
        elif t >= CHIN: ye = "shockc"
        else: ye = "cold" if not blink(t, 2) else "blink"
    set_face(YUKI_FACE[ypose], A("face_yuki_%s.png" % ye))
    yp = yvis and t >= MELT
    PUD_YUKI.hide_render = not yp
    if yp: s_ = 0.7 * ramp(t, MELT, 0.8); PUD_YUKI.location = YKP + V((0, 0, 0.005)); PUD_YUKI.scale = (max(0.01, s_), max(0.01, s_ * 0.75), 1)
    # 店の小物
    for o in bpy.data.objects:
        pass
    # 雪・湯気
    place_flakes(t, w, cp, look); place_steam(t, cp)
    # 丸影
    BLOB_REI.location = (rp.x, rp.y, 0.003); BLOB_REI.hide_render = not rvis
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004); BLOB_SHIN.hide_render = not svis
    ypos = ym.to_translation(); BLOB_YUKI.location = (ypos.x, ypos.y, 0.005); BLOB_YUKI.hide_render = not yvis
    BLOB_YUKI.scale = (0.5 * ys, 0.5 * ys, 1)
    # ふちの光
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < KO + 0.5
        RIM.data.color = (1.0, 0.4, 0.72) if fight else ((0.6, 0.8, 1.0) if w == "snow" else ((1.0, 0.2, 0.25) if w == "lair" else (0.7, 0.85, 1.0)))
        RIM.data.energy = 220 if fight else (60 if w == "lair" else 120)
    return shot

IMPS = [(FREEZE, 1.0), (VS, 0.6), (CHIN, 0.8), (KO, 1.0), (CLUE1, 0.3), (CLUE2, 0.3), (CLUE3, 0.4), (YUKI, 0.4), (BOSS2 + 1.2, 0.6), (SHITENNO, 0.5)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(FREEZE, FREEZE + 0.7), (HISSATSU, MELT), (KO, KO + 0.7), (SHITENNO, ORG), (BOSS2 + 1.0, TSUZUKU)]
SPEED = [(FUBUKI, ATATAME), (CHIN, CHIN + 0.6)]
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
