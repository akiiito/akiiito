"""
create_kb12.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第12話 来店編「鬼は、外」（四天王・鬼）
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb12.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...]
  冒頭0秒から「巨大な鬼が金棒でカウンターをドン」→ 0.7秒でレイ「…いらっしゃいませ」。店の中だけ・30秒以内
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb12_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB12" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb12_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB12
    LINES = [list(l) for l in KB12]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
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
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m)
    if parent: o.parent = parent
    return o

GIRL_L = ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))
REI_POSES = {
    "idle": None,
    "stop": {"R": ((-0.2, 0.2, 1.22), (-0.14, 0.42, 1.36)), "L": GIRL_L},                                     # 手のひらで「ストップ」
    "masu": {"R": ((-0.18, 0.16, 1.1), (-0.06, 0.3, 1.12)), "L": ((0.18, 0.16, 1.1), (0.06, 0.3, 1.12))},    # 升を両手で
    "throw": {"R": ((-0.2, 0.28, 1.3), (-0.16, 0.52, 1.42)), "L": ((0.18, 0.16, 1.1), (0.06, 0.3, 1.12))},   # 豆をまく
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "ouch": {"R": ((-0.2, 0.16, 1.4), (-0.06, 0.16, 1.64)), "L": None}}                                 # おでこに手
SHIN = {}
for pn, arms in SHIN_POSES.items():
    arms = {k: v for k, v in (arms or {}).items() if v}
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms or None)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 鬼：赤い肌、黄色い瞳、二本のツノ・キバ、トラ柄のパンツ（体は 1.45 倍：2m60）
ONI_S = 1.45
ONC = {"hair": (0.1, 0.08, 0.1), "skin": (0.9, 0.24, 0.18), "blazer": (0.9, 0.24, 0.18), "shirt": (0.9, 0.24, 0.18), "pants": (1.0, 0.76, 0.12), "shoe": (0.18, 0.12, 0.1)}
HAND_HOLD = V((-0.18, 0.42, 1.28))
ONI_POSES = {"hold": {"R": ((-0.22, 0.2, 1.2), tuple(HAND_HOLD + V((0, 0, 0.02))))},                                   # 金棒をにぎる
             "down": None,
             "flex": {"R": ((-0.42, 0.06, 1.38), (-0.36, 0.1, 1.64)), "L": ((0.42, 0.06, 1.38), (0.36, 0.1, 1.64))},  # 力こぶ
             "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
HORN = ST.cmat("horn", (0.98, 0.94, 0.8), shade=(0.8, 0.72, 0.55), rim=0.3)
STRIPE = ST.cmat("tigerstripe", (0.08, 0.06, 0.06))
ONI = {}
for pn, arms in ONI_POSES.items():
    nm = "oni_" + pn
    arms = {k: v for k, v in (arms or {}).items() if v}
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.12, 0.1, 0.12), face="oni", arms=arms or None); recolor(r_, ONC)
    for o in r_.children:
        if o.name.startswith(nm + "_legs"): o.scale = (1.25, 1.25, 1.0)
    for sx in (-1, 1):
        cone(nm + "_horn", (0.072 * sx, 0.0, 1.72), 0.03, 0.004, 0.14, (0, 0.3 * sx, 0), HORN, r_)
        cone(nm + "_tusk", (0.034 * sx, 0.12, 1.515), 0.011, 0.0, 0.035, (0, 0, 0), HORN, r_, 8)
        for z in (0.32, 0.5, 0.68):                                                                 # トラ柄
            W.cyl(nm + "_stripe", (0.085 * sx, 0, z), 0.0865, 0.035, STRIPE).parent = r_
    ONI[pn] = r_
# ---- 金棒（つけ根＝にぎり：+Z に 1.2m）
IRON = ST.cmat("iron", (0.3, 0.3, 0.34), shade=(0.12, 0.12, 0.16), gloss=0.45, gpos=0.6, rim=0.3)
CLUB = empty("club_piv")
o = W.cyl("club_grip", (0, 0, 0.14), 0.034, 0.36, ST.cmat("clubgrip", (0.35, 0.18, 0.12))); o.parent = CLUB
o = cone("club_body", (0, 0, 0.72), 0.055, 0.095, 0.96, (0, 0, 0), IRON, CLUB, 20)
o = usph("club_cap", (0, 0, 1.2), 0.095, (1, 1, 0.5), IRON, 16); o.parent = CLUB
for k in range(24):
    z = 0.4 + (k // 6) * 0.2; a = (k % 6) * math.pi / 3 + (k // 6) * 0.5; r = 0.055 + 0.04 * (z - 0.24) / 0.96
    cone("club_stud", (r * math.cos(a), r * math.sin(a), z), 0.018, 0.0, 0.05, (0, math.pi / 2, a), IRON, CLUB, 8).rotation_euler = Euler((0, math.pi / 2, a), "ZYX")
CLUB_L = 1.2
# ---- 傘立て
UMB = V((3.62, 1.55, 0))
W.cyl("umbstand", (UMB.x, UMB.y, 0.28), 0.15, 0.56, ST.cmat("umbm", (0.32, 0.42, 0.55), gloss=0.3))
W.cyl("umbstand_in", (UMB.x, UMB.y, 0.555), 0.13, 0.01, ST.cmat("umbin", (0.06, 0.06, 0.08)))
o = W.cyl("umbrella", (UMB.x + 0.06, UMB.y - 0.03, 0.62), 0.04, 0.95, ST.cmat("umbcloth", (0.85, 0.88, 0.92), gloss=0.4)); o.rotation_euler = (0.08, 0.1, 0)
# ---- 升（福豆）と豆
WOOD = ST.cmat("masuwood", (0.92, 0.78, 0.55), shade=(0.72, 0.55, 0.36))
MASU = empty("masu_piv")
for nm, loc, size in (("masu_b", (0, 0, 0.0), (0.13, 0.13, 0.012)), ("masu_w", (0, 0.06, 0.04), (0.13, 0.012, 0.08)), ("masu_w", (0, -0.06, 0.04), (0.13, 0.012, 0.08)),
                      ("masu_w", (0.06, 0, 0.04), (0.012, 0.13, 0.08)), ("masu_w", (-0.06, 0, 0.04), (0.012, 0.13, 0.08))):
    ST.bx(nm, loc, size, WOOD).parent = MASU
BEANM = ST.cmat("beanm", (0.95, 0.8, 0.5), shade=(0.75, 0.55, 0.3), rim=0.3)
ST.bx("masu_beans", (0, 0, 0.06), (0.11, 0.11, 0.01), BEANM).parent = MASU
BEANS = [usph("bean", (0, 0, 0), 0.016, (1.0, 0.9, 0.85), BEANM, 8) for _ in range(44)]
AN.NO_LINE.add("bean")

# 土ぼこり・湯気（カメラに向ける板）
PUFF_M, _ = T.decal_mat("puff_m", A("kb9_flake.png")); AN.set_spec(PUFF_M, base=(0.97, 0.95, 1.0), flat=True)
PUFFS = []
for k in range(24):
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
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        o = light("AREA", "ceil", (x, y, ST.ZC - 0.1), 70, (0.88, 0.95, 1.0), LIGHT_RIG, 2.2); o.data.use_shadow = False
o = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); o.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
L_OUT = light("AREA", "lout", (1.5, -6.6, 2.4), 80, (0.75, 0.8, 1.0), LIGHT_RIG, 2.0); L_OUT.rotation_euler = (math.radians(-70), 0, 0); L_OUT.data.use_shadow = False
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
BLOB_REI, BLOB_ONI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_oni", 0.75), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "oni_", "puff", "bean", "masu", "club")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "puff", "bean", "blob", "hidden_", "club_stud"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "masu")): return 0.0045
    if n.startswith(("oni_", "club")): return 0.006
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
ONI_FACE = {pn: bpy.data.materials["oni_%s_facemat" % pn] for pn in ONI}

# ================================================================ 位置
NY, PY, NX, PX = V((0, -1, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((1, 0, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
ONI0 = V((1.6, 1.5, 0))                                     # カウンターの前（金棒がとどく）
SHIN0 = V((0.75, 0.55, 0))                                   # カウンターの左はし
OUTP = V((1.5, -5.5, -0.55))                                 # 自動ドアの外（ひざをついて、ガラスに顔）
HIP = 0.85
def bow(p, d, ang): return Matrix.Translation(p) @ rot_to(d) @ Matrix.Translation(V((0, 0, HIP))) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(V((0, 0, -HIP)))
SC = Matrix.Diagonal((ONI_S * 1.25, ONI_S * 1.15, ONI_S, 1))

def rei_state(t):
    d = NY if t < FUKU else flat(REI0, SHIN0).lerp(NY, 0.4).normalized()
    if GOENRYO <= t < HAI: pn = "stop"
    elif SETSUBUN <= t < ONIWA: pn = "masu"
    elif ONIWA <= t < KO or FUKU <= t < BOKU: pn = "throw"
    else: pn = "idle"
    if t >= MATANO + 0.9:
        u = t - MATANO - 0.9; a = math.radians(40) * (ramp(u, 0, 0.4) - ramp(u, 1.3, 0.4))
        return bow(REI0, NY, a), "idle", True
    return Matrix.Translation(REI0) @ rot_to(d), pn, True
FLEE0, FLEE1 = ITAI - 0.1, KO - 0.15
def flee_pos(t):
    u = ease((t - FLEE0) / (FLEE1 - FLEE0))
    p = ONI0.lerp(V((1.5, -4.0, 0)), min(1.0, u / 0.8)) if u < 0.8 else V((1.5, -4.0, 0)).lerp(V((1.5, -6.3, 0)), (u - 0.8) / 0.2)
    return p + V((0, 0, 0.12 * abs(math.sin(14 * t))))
def oni_state(t):
    """(行列, ポーズ, 見えるか)"""
    if t < HAI: pn = "hold"
    elif t < HAI + 0.75: pn = "hold"
    elif t < SUDE: pn = "down"
    elif t < ONIWA + 0.3: pn = "flex"
    elif t < KO: pn = "flail"
    else: pn = "down"
    if t < HAI:
        return Matrix.Translation(ONI0) @ rot_to(PY) @ SC, pn, True
    if t < SUDE:                                                   # 傘立てのほうを向いて、しまう → もどる
        k = ramp(t, HAI + 0.1, 0.35) * (1 - ramp(t, HAI + 1.0, 0.4))
        d = PY.lerp(flat(ONI0, UMB), k).normalized()
        return Matrix.Translation(ONI0) @ rot_to(d) @ SC, pn, True
    if t < ONIWA + 0.3:                                            # 力こぶ（ぐっ、ぐっ）
        pump = 1.0 + 0.03 * max(0.0, math.sin(8 * (t - SUDE)))
        return Matrix.Translation(ONI0) @ rot_to(PY) @ Matrix.Diagonal((ONI_S * 1.25 * pump, ONI_S * 1.15 * pump, ONI_S, 1)), pn, True
    if t < FLEE0:                                                  # 豆が当たって、ぴょんぴょん
        return Matrix.Translation(ONI0 + V((0.02 * math.sin(60 * t), 0, 0.06 * abs(math.sin(16 * t))))) @ rot_to(PY) @ SC, pn, True
    if t < KO + 0.4:
        return Matrix.Translation(flee_pos(min(t, FLEE1))) @ rot_to(PY) @ SC, pn, t < FLEE1 + 0.05
    if t < KAESHITE - 0.6: return Matrix.Translation(OUTP) @ rot_to(PY) @ SC, "down", False
    return Matrix.Translation(OUTP) @ rot_to(PY) @ SC, "down", True
def shin_state(t):
    d = flat(SHIN0, ONI0) if t < KO else flat(SHIN0, REI0)
    if SHIN1 <= t < SHIN1 + 1.7 or SUDE <= t < SUDE + 1.4 or ITAI <= t < KO: pn = "flail"
    elif BOKU - 0.3 <= t < BOKU + 1.8: pn = "ouch"
    else: pn = "idle"
    hop = 0.1 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    if FUKU + 0.45 <= t < FUKU + 0.7: hop = -0.02
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(d), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def oni_head(t): return head(oni_state(twos(t))[0], False)

# ---- 金棒の角度（0°＝まっすぐ上、+で前へたおれる）
TH_SLAM = 133.6
def club_theta(t):
    if t < SLAM: return lerp(30.0, TH_SLAM, (t / SLAM) ** 2)
    if t < ONI1 + 0.6: return TH_SLAM - 6 * math.exp(-8 * (t - SLAM)) * abs(math.sin(25 * (t - SLAM)))
    if t < TSUBUSU: return lerp(TH_SLAM, -25.0, ramp(t, ONI1 + 0.6, 0.5))
    if t < SWING: return lerp(-25.0, -55.0, ramp(t, TSUBUSU, 0.8))
    if t < SWING + 0.12: return lerp(-55.0, 95.0, (t - SWING) / 0.12)
    return 95.0 + 1.5 * math.sin(40 * t)                           # 空中で、止まる（ぷるぷる）
def club_matrix(t, om):
    """金棒：鬼の手（または傘立て）"""
    hand = om @ HAND_HOLD
    d = V((om[0][1], om[1][1], 0)).normalized()                    # 鬼の前
    held = Matrix.Translation(hand) @ rot_to(d) @ Matrix.Rotation(math.radians(-club_theta(min(t, HAI))), 4, "X")
    stand = Matrix.Translation(V((UMB.x, UMB.y, 1.32))) @ Matrix.Rotation(math.pi, 4, "X") @ Matrix.Rotation(0.15, 4, "Y")
    if t < HAI + 0.2: return held
    u = ramp(t, HAI + 0.2, 0.55)
    if u >= 1: return stand
    loc = held.to_translation().lerp(stand.to_translation(), u) + V((0, 0, 0.25 * math.sin(math.pi * u)))
    q = held.to_quaternion().slerp(stand.to_quaternion(), u)
    return Matrix.Translation(loc) @ q.to_matrix().to_4x4()

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
SIDE = (V((-0.4, 2.4, 1.45)), V((1.6, 2.35, 1.5)), 15)
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < REI1:                                                    # レイの横から、見上げる（鬼と金棒が、どーん）
        return V((1.15, 4.0, 1.3)), V((1.55, 1.5, 1.85)), 20, "hook"
    if t < ONI1:
        c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "rei1"
    if t < SHIN1:
        c = CU(oni_head(t), PY, 1.5, -0.15, -0.55, 24); return c[0], c[1] + V((0, 0, -0.05)), c[2], "oni1"
    if t < VS:
        c = CU(shin_head(t), flat(SHIN0, ONI0), 0.9, 0.12, 0.0, 28); return c[0], c[1], c[2], "shin1"
    if t < TSUBUSU: return SIDE[0], SIDE[1], SIDE[2], "vs"
    if t < GOENRYO: return V((1.55, 3.0, 1.2)), V((1.5, 1.5, 2.0)), 18, "tsubusu"
    if t < GOENRYO + 1.3:
        c = CU(rei_head(t), NY, 1.05, 0.12, 0.0, 28); return c[0], c[1], c[2], "goenryo"
    if t < HAI: return SIDE[0], SIDE[1], SIDE[2], "freeze"
    if t < SUDE: return V((1.9, -1.2, 1.7)), V((2.7, 1.6, 1.3)), 17, "hai"
    if t < SETSUBUN:
        c = CU(oni_head(t), PY, 1.4, 0.2, -0.75, 20); return c[0], c[1] + V((0, 0, -0.2)), c[2], "sude"
    if t < ONIWA:
        c = CU(rei_head(t), NY, 1.15, 0.1, -0.05, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "setsubun"
    if t < ITAI: return REI0 + V((0.75, 0.75, 1.65)), V((1.5, 1.2, 1.55)), 20, "oniwa"
    if t < FUKU: return V((3.35, 2.3, 1.75)), V((1.45, -2.2, 1.25)), 18, "flee"
    if t < BOKU: return V((1.75, -0.3, 1.6)), V((0.65, 2.06, 1.3)), 15, "fuku"
    if t < KAESHITE:
        c = CU(shin_head(t), flat(SHIN0, REI0), 0.9, -0.1, 0.0, 28); return c[0], c[1], c[2], "boku"
    if t < MATANO: return V((1.5, -3.3, 1.55)), V((1.5, -5.4, 1.75)), 26, "kaeshite"
    if t < OWARI: return REI0 + V((0.15, -1.6, 1.35)), REI0 + V((0, 0, 1.15)), 28, "matano"
    return V((2.6, 2.0, 2.0)), V((1.5, -4.5, 1.2)), 20, "owari"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(SLAM, 0.12), (SWING + 0.12, 0.1), (KO, 0.12)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((SLAM, 0.07, 0.6), (SWING + 0.12, 0.02, 0.3), (SUDE, 0.03, 1.2), (KO, 0.04, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    if ITAI - 0.2 <= t < KO + 1.2: return ramp(t, ITAI - 0.2, 0.3) * (1 - ramp(t, KO + 0.6, 0.5))
    return 0.0
def billboard(o, cp): o.rotation_euler = (cp - o.location).to_track_quat("Z", "Y").to_euler()
def place_puffs(t, cp):
    srcs = []
    tip = V((1.27, 3.0, 1.05))
    if SLAM <= t < SLAM + 1.0: srcs.append(("dust", tip, SLAM, 14))
    k = 0
    for kind, p, t0, n in srcs:
        for j in range(n):
            if k >= len(PUFFS): break
            o = PUFFS[k]; k += 1; ph = j * 2.399; u = clamp((t - t0) / (0.9 if kind == "dust" else 1.1))
            if kind == "dust":
                o.location = p + V((math.cos(ph) * 0.6 * (0.3 + u), math.sin(ph) * 0.3 * (0.3 + u) - 0.15, 0.25 * u * (1 + (j % 3))))
                s_ = (0.22 + 0.22 * u) * (1 - u ** 2)
            else:
                o.location = p + V((0.25 * math.sin(ph) * u, (0.3 + 0.9 * u) * (0.6 + 0.4 * math.cos(ph)), 0.15 * math.cos(ph) * u))
                s_ = (0.15 + 0.2 * u) * (1 - u ** 2)
            o.scale = (max(0.001, s_), max(0.001, s_), 1); o.hide_render = s_ < 0.01; billboard(o, cp)
    for o in PUFFS[k:]: o.hide_render = True
def place_beans(t, rm, om, sm):
    hand = rm @ V((-0.16, 0.56, 1.42))
    k = 0
    if ONIWA + 0.15 <= t < KO + 0.2:                               # 豆の流れ（鬼の体へ）
        tgt = om.to_translation() + V((0, 0, 1.6))
        n = 36
        for j in range(n):
            u = ((t - ONIWA) * 2.4 + j / n) % 1.0
            if t - ONIWA < u / 2.4 + 0.15 or t > KO - 0.3 + u / 2.4: continue
            rr = random.Random(j); off = V((rr.uniform(-0.25, 0.25), 0, rr.uniform(-0.35, 0.35)))
            p = hand.lerp(tgt + off, u) + V((0, 0, 0.35 * math.sin(math.pi * u)))
            if k < len(BEANS): BEANS[k].location = p; BEANS[k].hide_render = False; k += 1
    if FUKU + 0.1 <= t < FUKU + 0.5:                               # 一粒、新人のおでこへ
        u = clamp((t - FUKU - 0.1) / 0.35); tgt = head(sm, False) + V((0, 0, 0.06)) + flat(SHIN0, REI0) * 0.12
        BEANS[k].location = hand.lerp(tgt, u) + V((0, 0, 0.3 * math.sin(math.pi * u))); BEANS[k].hide_render = False; k += 1
    if FUKU + 0.45 <= t < FUKU + 1.1:                              # はねて、落ちる
        u = clamp((t - FUKU - 0.45) / 0.6); tgt = head(sm, False) + V((0, 0, 0.06)) + flat(SHIN0, REI0) * 0.12
        BEANS[k].location = tgt + flat(SHIN0, REI0) * 0.3 * u + V((0, 0, 0.25 * math.sin(math.pi * u * 0.6) - 1.6 * u * u)); BEANS[k].hide_render = False; k += 1
    for b in BEANS[k:]: b.hide_render = True

SKY6 = bpy.data.objects["sky"]
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 升
    masu_on = rpose in ("masu", "throw")
    for o in objs(MASU):
        if o.type == "MESH": o.hide_render = not masu_on
    if masu_on: MASU.matrix_world = rm @ Matrix.Translation(V((0.03 if rpose == "throw" else 0.0, 0.32, 1.1)))
    # 鬼
    om, opose, ovis = oni_state(tc)
    for pn, r_ in ONI.items():
        on = pn == opose and ovis; show(r_, on)
        if on: r_.matrix_world = om
    if ITAI - 1.0 <= t < KO: oe = "shock" if mouth("oni", t) else "shockc"
    elif HAI <= t < SUDE: oe = "talk" if mouth("oni", t) else ("blink" if blink(t, 5) else "base")
    elif t >= KO: oe = "sadtalk" if mouth("oni", t) else ("sadblink" if blink(t, 5) else "sad")
    elif talking("oni", t): oe = "coldtalk" if mouth("oni", t) else "cold"
    else: oe = "cold"
    set_face(ONI_FACE[opose], A("face_oni_%s.png" % oe))
    # 金棒
    CLUB.matrix_world = club_matrix(t, oni_state(min(tc, HAI + 0.15))[0])
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if SHIN1 <= t < SHIN1 + 1.8 or SUDE <= t < SUDE + 1.4 or ITAI <= t < KO or FUKU + 0.45 <= t < BOKU + 1.8:
        se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    place_beans(t, rm, om, sm)
    place_puffs(t, cp)
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    op = om.to_translation(); BLOB_ONI.location = (op.x, op.y, 0.0035); BLOB_ONI.hide_render = not ovis or op.y < -5.0
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    # ふちの光
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < KO + 0.5
        RIM.data.color = (1.0, 0.3, 0.2) if (t < VS or fight) else (0.7, 0.85, 1.0)
        RIM.data.energy = 240 if (t < VS or fight) else 120
    return shot

IMPS = [(SLAM, 1.0), (VS, 0.6), (SWING + 0.12, 0.6), (SUDE, 0.6), (ONIWA, 0.5), (KO, 1.0)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(SLAM, REI1), (GOENRYO, GOENRYO + 1.3), (SUDE, SETSUBUN), (ONIWA, ITAI), (KO, KO + 0.7)]
SPEED = [(SWING, SWING + 0.3), (ITAI, KO)]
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
