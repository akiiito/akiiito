"""
create_kb18.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第18話 本社編「店長、副業禁止です」（株式会社丑三ツ 社長＝この店の店長）
  python create_kb18.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ。招待状の本社（丑三ツ町1-1）は、この店の事務所だった。いすが回ると、ずっと「不在」だった店長。
  深夜バイトがだれも来ないので、異形の会社を作って送りこんでいた。レイ「店長、副業禁止です」（掲示カードの署名も店長）。
  「人手なら、もう、います」元幹部3人はもう店で働いている。「店長は、寝てください」→ 店長、泣く。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb18_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB18" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb18_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB18
    LINES = [list(l) for l in KB18]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12

# ================================================================ 事務所（＝本社）
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
X0, X1, Y0, Y1, ZC = -2.2, 2.2, -2.2, 2.4, 2.5
bx, cmat, emat = ST.bx, ST.cmat, ST.emat
ST.uvplane("of_floor", X0, X1, Y0, Y1, 0.0, ST.tmat("of_floor_m", A("kb6_floor.png"), base=(0.6, 0.62, 0.6), rim=0.0, t1=0.1), 1.0)
bx("of_ceil", (0, 0.1, ZC + 0.02), (X1 - X0, Y1 - Y0, 0.04), emat("of_ceil_m", (0.78, 0.79, 0.8), 0.55))
WALL = cmat("of_wall_m", (0.78, 0.8, 0.74), rim=0.0); BASE = cmat("of_base_m", (0.32, 0.34, 0.36), rim=0.0)
bx("of_wallB", (0, Y1, ZC / 2), (X1 - X0, 0.06, ZC), WALL)
bx("of_wallL", (X0, 0.1, ZC / 2), (0.06, Y1 - Y0, ZC), WALL)
bx("of_wallR", (X1, 0.1, ZC / 2), (0.06, Y1 - Y0, ZC), WALL)
bx("of_wallF", (0, Y0, ZC / 2), (X1 - X0, 0.06, ZC), WALL)
for nm, c_, s_ in (("of_baseB", (0, Y1 - 0.035, 0.05), (X1 - X0, 0.01, 0.1)), ("of_baseL", (X0 + 0.035, 0.1, 0.05), (0.01, Y1 - Y0, 0.1)),
                   ("of_baseR", (X1 - 0.035, 0.1, 0.05), (0.01, Y1 - Y0, 0.1))):
    bx(nm, c_, s_, BASE)
# 蛍光灯（1本だけ）
bx("of_lamp", (0, 0.6, ZC - 0.03), (0.3, 1.3, 0.05), cmat("of_lamp_m", (0.9, 0.9, 0.92), rim=0.0))
LAMP_E = emat("of_tube_m", (0.95, 0.98, 1.0), 3.0)
W.box("of_tube", (0, 0.6, ZC - 0.06), (0.24, 1.2, 0.01), LAMP_E).visible_shadow = False
# 社長の机（事務机）・いす
DESK = V((0, 1.3, 0))
GREY = cmat("of_desk_m", (0.62, 0.64, 0.66), gloss=0.2); TOP = cmat("of_top_m", (0.78, 0.8, 0.8), gloss=0.2)
bx("of_desk", (DESK.x, DESK.y, 0.37), (1.6, 0.72, 0.72), GREY, 0.01)
bx("of_desktop", (DESK.x, DESK.y, 0.74), (1.66, 0.78, 0.035), TOP, 0.008)
bx("of_drawer", (DESK.x + 0.5, DESK.y - 0.362, 0.5), (0.5, 0.01, 0.2), cmat("of_drw_m", (0.55, 0.57, 0.6)))
CH_P = V((0, 1.85, 0))
CHAIR = bpy.data.objects.new("of_chair", None); bpy.context.collection.objects.link(CHAIR); CHAIR.location = CH_P
CHM = cmat("of_chair_m", (0.1, 0.1, 0.12), gloss=0.35, gpos=0.6)
bx("of_seat", (0, 0, 0.5), (0.58, 0.54, 0.1), CHM, 0.03, parent=CHAIR)
bx("of_back", (0, 0.3, 1.02), (0.64, 0.1, 1.0), CHM, 0.05, parent=CHAIR)          # 背もたれ（座る人は -y を向く）
W.cyl("of_post", (0, 0, 0.25), 0.04, 0.45, cmat("of_post_m", (0.5, 0.5, 0.52), gloss=0.5)).parent = CHAIR
for k in range(5):
    a_ = k * 2 * math.pi / 5
    bx("of_leg", (0.17 * math.cos(a_), 0.17 * math.sin(a_), 0.04), (0.34, 0.05, 0.04), CHM, parent=CHAIR, rot=(0, 0, a_))
# 机の上：手書きの「社長」の札・マグカップ・書類・栄養ドリンク
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
def plane_at(o, p, n, w, h):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
    n = n.normalized(); up = V((0, 0, 1)) - n * n.z
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))
FUDA, _ = decal_plane("fuda", A("kb18_shacho_fuda.png")); plane_at(FUDA, V((0.0, DESK.y - 0.33, 0.84)), V((0, -1, 0.35)), 0.3, 0.12)
bx("of_fudaback", (0.0, DESK.y - 0.30, 0.82), (0.3, 0.03, 0.12), cmat("of_card_m", (0.6, 0.45, 0.3)), rot=(math.radians(-20), 0, 0))
W.cyl("of_mug", (-0.55, DESK.y - 0.05, 0.81), 0.045, 0.11, cmat("of_mug_m", (0.95, 0.95, 0.92)))
for k in range(6): W.cyl("of_drink", (0.42 + 0.07 * k, DESK.y + 0.18, 0.81), 0.022, 0.1, cmat("of_drink_m", (0.9, 0.6, 0.15), gloss=0.5))   # 栄養ドリンク
PAPER = cmat("of_paper_m", (0.97, 0.97, 0.95), rim=0.0)
for k in range(5): bx("of_paper", (-0.3 + 0.02 * k, DESK.y + 0.05, 0.765 + 0.012 * k), (0.32, 0.24, 0.01), PAPER, rot=(0, 0, 0.1 * k - 0.2))
# 奥の壁：手書きの「本社」の貼り紙
HONSHA_P, _ = decal_plane("honsha_sign", A("kb18_honsha.png")); plane_at(HONSHA_P, V((0.0, Y1 - 0.035, 1.78)), V((0, -1, 0)), 0.84, 0.6)
# 左の壁：シフト表、ロッカー
SHIFT_C = V((X0 + 0.035, 0.75, 1.45))
SHIFT, _ = decal_plane("shift", A("kb18_shift.png")); plane_at(SHIFT, SHIFT_C, V((1, 0, 0)), 0.9, 0.64)
LOCK = cmat("of_lock_m", (0.5, 0.56, 0.62), gloss=0.25)
for k in range(3): bx("of_locker", (X0 + 0.25, 1.75 + 0.36 * k - 0.36, 0.9), (0.44, 0.34, 1.8), LOCK, 0.008)
# 右の壁：防犯カメラのモニター（棚の上）
MON_C = V((X1 - 0.2, 1.05, 1.42))
bx("of_rack", (X1 - 0.25, 1.05, 0.55), (0.42, 0.9, 1.1), GREY, 0.01)
bx("of_monbody", (MON_C.x + 0.03, MON_C.y, MON_C.z), (0.06, 0.82, 0.62), cmat("of_mon_m", (0.08, 0.08, 0.09)), 0.01)
MON, _ = decal_plane("monitor", A("kb18_monitor.png")); plane_at(MON, MON_C + V((-0.005, 0, 0)), V((-1, 0, 0)), 0.76, 0.57)
# 段ボール（おにぎり）
BOXM = cmat("of_box_m", (0.72, 0.55, 0.36))
for (x, y, z, w_) in ((1.6, -1.6, 0.2, 0.45), (1.55, -1.55, 0.58, 0.38), (1.95, -1.1, 0.2, 0.4)): bx("of_box", (x, y, z), (w_, w_, 0.4), BOXM, 0.01)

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
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m)
    if parent: o.parent = parent
    return o
def hide_parts(r_, nm, parts):
    for o in list(r_.children):
        if o.name.startswith(tuple(nm + "_" + p for p in parts)): o.hide_render = True; o.name = "hidden_" + o.name

REI_POSES = {
    "idle": None,
    "card": {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))},          # 掲示カードをかかげる
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 店長（＝株式会社丑三ツ 社長）：つかれた中年。白髪まじり・目の下のくま・店の制服に名札。いすに座っている
TCC = {"hair": (0.42, 0.4, 0.4), "skin": (0.93, 0.8, 0.7), "blazer": UNI["blazer"], "shirt": (0.97, 0.97, 0.97), "pants": (0.2, 0.2, 0.24), "shoe": (0.1, 0.08, 0.07)}
TC_POSES = {"sit": {"R": ((-0.22, 0.2, 1.1), (-0.16, 0.42, 1.17)), "L": ((0.22, 0.2, 1.1), (0.16, 0.42, 1.17))},          # 机に手をつく
            "egg": {"R": ((-0.2, 0.22, 1.15), (-0.04, 0.38, 1.3)), "L": ((0.2, 0.22, 1.15), (0.04, 0.38, 1.3))},            # 手を組む（社長っぽく）
            "cry": {"R": ((-0.2, 0.16, 1.2), (-0.11, 0.16, 1.48)), "L": ((0.2, 0.16, 1.2), (0.11, 0.16, 1.48))},            # 涙をぬぐう
            "sleep": {"R": ((-0.24, 0.3, 1.12), (-0.06, 0.4, 1.16)), "L": ((0.24, 0.3, 1.12), (0.06, 0.4, 1.16))}}         # 机につっぷして寝る
TC = {}
for pn, arms in TC_POSES.items():
    nm = "tencho_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=TCC["hair"], face="tencho", expr="base", arms=arms); recolor(r_, TCC)
    hide_parts(r_, nm, ("bang",))                                                    # 前髪なし（おでこが広い）
    NF, _ = decal_plane(nm + "_nafuda", A("kb18_nafuda.png")); NF.matrix_world = Matrix.Identity(4)
    plane_at(NF, V((0.09, 0.155, 1.27)), V((0, 1, 0.1)), 0.09, 0.036); NF.parent = r_
    TC[pn] = r_
SEAT_DROP = 0.4
# ---- 元 営業部長・宵闇（いまは深夜バイト）
BCU = {"hair": (0.04, 0.04, 0.05), "skin": (0.13, 0.13, 0.18), "blazer": UNI["blazer"], "shirt": (0.97, 0.97, 0.98), "pants": (0.06, 0.06, 0.08), "shoe": (0.03, 0.03, 0.04)}
HAT = ST.cmat("silkhat", (0.04, 0.04, 0.05), shade=(0.02, 0.02, 0.03), gloss=0.5, gpos=0.6, rim=0.3)
BAND = ST.cmat("hatband", (0.6, 0.08, 0.1))
nm = "bucho_idle"
BU, _ = T.boy(nm, (0, 0, 0), hair=(0.04, 0.04, 0.05), face="bucho", expr="grin"); recolor(BU, BCU); hide_parts(BU, nm, ("tuft", "bang"))
W.cyl(nm + "_brim", (0, -0.01, 1.685), 0.2, 0.014, HAT).parent = BU
W.cyl(nm + "_crown", (0, -0.01, 1.81), 0.122, 0.24, HAT).parent = BU
W.cyl(nm + "_band", (0, -0.01, 1.715), 0.124, 0.04, BAND).parent = BU
# ---- 元 経理部長・鬼頭（いまはレジ締め：床で売上を数える）
KC = {"hair": (0.05, 0.04, 0.04), "skin": (0.78, 0.2, 0.15), "blazer": (0.36, 0.37, 0.4), "shirt": (0.95, 0.95, 0.92), "pants": (0.3, 0.31, 0.34), "shoe": (0.05, 0.04, 0.04)}
HORN = ST.cmat("horn", (0.95, 0.9, 0.72), shade=(0.7, 0.6, 0.45), gloss=0.3)
nm = "keiri_crouch"
KE, _ = T.boy(nm, (0, 0, 0), hair=(0.05, 0.04, 0.04), face="keiri", expr="count",
              arms={"R": ((-0.2, 0.25, 1.0), (-0.14, 0.48, 0.86)), "L": ((0.2, 0.25, 1.0), (0.14, 0.48, 0.86))}); recolor(KE, KC); hide_parts(KE, nm, ("tuft", "bang"))
for s_ in (-1, 1): cone(nm + "_horn", (0.07 * s_, -0.01, 1.76), 0.024, 0.003, 0.1, (0, math.radians(16 * s_), 0), HORN, KE, 12)
# ---- 元 人事部長・百目鬼（いまは防犯カメラ係：頭のうしろの目がこちらを見る）
JC = {"hair": (0.5, 0.5, 0.55), "skin": (0.74, 0.8, 0.72), "blazer": (0.2, 0.15, 0.3), "shirt": (0.95, 0.95, 0.97), "pants": (0.16, 0.12, 0.22), "shoe": (0.05, 0.04, 0.06)}
JEYE_M, JEYE_TEX = T.decal_mat("jeye_m", A("kb17_eye_open.png")); AN.set_spec(JEYE_M, flat=True)
JEYES = []
def eye_plane(name, loc, n, size, parent):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.data.materials.append(JEYE_M); o.visible_shadow = False
    n = V(n).normalized(); up = V((0, 0, 1)) - n * n.z; up = up.normalized() if up.length > 1e-4 else V((0, 1, 0)); x = up.cross(n)
    o.matrix_world = Matrix(((x.x, up.x, n.x, loc[0]), (x.y, up.y, n.y, loc[1]), (x.z, up.z, n.z, loc[2]), (0, 0, 0, 1))) @ Matrix.Diagonal((size, size, 1, 1))
    o.parent = parent; JEYES.append(o); return o
nm = "jinji_idle"
JJ, _ = T.boy(nm, (0, 0, 0), hair=JC["hair"], face="jinji", expr="base"); recolor(JJ, JC); hide_parts(JJ, nm, ("tuft", "bang", "hair"))
HEAD_EYES = [(0, 0.55, 0.83, 0.06), (-0.9, 0.3, 0.3, 0.055), (0.9, 0.3, 0.3, 0.055), (-0.55, -0.35, 0.75, 0.045), (0.55, -0.35, 0.75, 0.045), (0, -0.95, 0.3, 0.07),
             (-0.6, -0.8, 0.2, 0.055), (0.6, -0.8, 0.2, 0.055)]
hc = V((0, 0, 1.57))
for k, (dx, dy, dz, sz) in enumerate(HEAD_EYES):
    d = V((dx, dy, dz)).normalized(); d2 = V((d.x * 0.94, d.y * 0.97, d.z * 1.02)); eye_plane(nm + "_heye%d" % k, hc + d2 * 0.128, d, sz, JJ)
JSC = Matrix.Diagonal((1.02, 1.02, 1.1, 1))
# ---- 小道具：掲示カード（第17話の「副業を禁止します　店長」）、1円玉・そろばん
CARD, _ = decal_plane("card", A("kb17_fukugyo.png"))
SOROBAN, _ = decal_plane("soroban", A("kb16_soroban.png"))
COIN_M = ST.cmat("coin1", (0.82, 0.83, 0.86), shade=(0.55, 0.56, 0.6), gloss=0.7, gpos=0.5)
bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.022, depth=0.003); ONE = bpy.context.object; ONE.name = "coin_one"; ONE.data.materials.append(COIN_M)
ONE.hide_render = True
rng = random.Random(18)
KE_SIT = V((-1.15, -0.05, 0))
COINS = []
for i in range(40):
    o = bpy.data.objects.new("coin_%03d" % i, ONE.data); bpy.context.collection.objects.link(o)
    if i < 24:
        r = 0.32 * math.sqrt(rng.random()); a = rng.random() * 2 * math.pi
        o.location = (KE_SIT.x + r * math.cos(a), KE_SIT.y - 0.35 + 0.6 * r * math.sin(a), 0.002)
        o.rotation_euler = (rng.random() * 0.3, rng.random() * 0.3, rng.random() * 6.3)
    else:
        k = i - 24; o.location = (KE_SIT.x + 0.22 + 0.05 * (k % 3), KE_SIT.y - 0.2, 0.002 + 0.003 * (k // 3))
    COINS.append(o)
bx("of_tray", (KE_SIT.x - 0.25, KE_SIT.y - 0.3, 0.03), (0.3, 0.22, 0.06), cmat("of_tray_m", (0.2, 0.2, 0.22)), 0.01)   # レジのドロアー

# ================================================================ ライト
LIGHT_RIG, SHADE_RIG = [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
CEIL = light("AREA", "ceil", (0, 0.4, ZC - 0.1), 160, (0.9, 0.96, 1.0), LIGHT_RIG, 2.4); CEIL.data.use_shadow = False
DESKL = light("POINT", "desklamp", (0.6, DESK.y + 0.1, 1.15), 30, (1.0, 0.7, 0.4), LIGHT_RIG); DESKL.data.use_shadow = False
MONL = light("AREA", "monglow", (MON_C.x - 0.3, MON_C.y, MON_C.z), 25, (0.5, 0.8, 1.0), LIGHT_RIG, 0.8, rot=(0, math.radians(-90), 0)); MONL.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), 1.8, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(35), 0, math.radians(20))); KEY.data.angle = math.radians(0.6)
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
BLOB_REI, BLOB_BU, BLOB_SHIN, BLOB_KE, BLOB_JJ = blob("blob_rei", 0.5), blob("blob_bu", 0.55), blob("blob_shin", 0.5), blob("blob_ke", 0.6), blob("blob_jj", 0.55)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "bucho_", "keiri_", "jinji_", "tencho_", "card", "soroban", "coin", "fuda", "honsha_sign", "shift", "monitor")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("of_ceil", "of_tube", "of_wallF")): o.visible_shadow = False
NOLINE = {"card", "soroban", "coin_one", "fuda", "honsha_sign", "shift", "monitor"} | {o.name for o in COINS} | {o.name for o in JEYES} | \
         {o.name for o in bpy.data.objects if o.name.endswith("_nafuda")}
AN.NO_LINE.update(NOLINE); AN.DYN_SCALE.update({"card", "soroban", "coin_one"} | {o.name for o in COINS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("of_floor", "of_ceil", "of_wall", "of_tube", "of_base", "blob", "hidden_", "card", "soroban", "coin")) and o.name not in NOLINE]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "bucho_", "keiri_", "jinji_", "tencho_")): return 0.0045
    if n.startswith(("of_paper", "of_drink", "of_leg")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TC_FACE = {pn: bpy.data.materials["tencho_%s_facemat" % pn] for pn in TC}
BU_FACE = bpy.data.materials["bucho_idle_facemat"]
KE_FACE = bpy.data.materials["keiri_crouch_facemat"]

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((0.32, -0.25, 0))                                   # 事務所に入ったところ
SHIN0 = V((-0.42, -0.5, 0))
BU_P = V((-1.4, 1.62, 0))                                   # 宵闇：シフト表の前（深夜バイト）
JJ_P = V((1.45, 1.05, 0))                                    # 百目鬼：モニターの前（背中をこちらに）
BSC = Matrix.Diagonal((1.08, 1.08, 1.12, 1))
KSC = Matrix.Diagonal((1.16, 1.12, 1.06, 1))
KE_M = Matrix.Translation(KE_SIT + V((0, 0, -0.5))) @ Matrix.Rotation(math.atan2(-NY.x, NY.y), 4, "Z") @ Matrix.Rotation(-0.2, 4, "X") @ KSC
def chair_rot(t):                                            # π：背中をこちらに → 0：こちらを向く
    return math.pi * (1 - ramp(t, TURN, 0.55))
def tc_state(t):
    pn = "egg"
    if t >= BARE - 0.1: pn = "sit"
    if NETE + 1.2 <= t < TAG - 0.2: pn = "cry"
    if t >= TAG - 0.2: pn = "sleep"
    m = Matrix.Translation(CH_P + V((0, 0, -SEAT_DROP))) @ Matrix.Rotation(chair_rot(t) + math.pi, 4, "Z")
    lean = 0.0
    if JIBUN - 0.1 <= t < HITODE: lean = -0.18 * ramp(t, JIBUN - 0.1, 0.4)              # がっくり
    if t >= TAG - 0.2: lean = -0.55 * ramp(t, TAG - 0.2, 0.8)                              # 机につっぷす
    m = m @ Matrix.Translation(V((0, 0, 0.9))) @ Matrix.Rotation(lean, 4, "X") @ Matrix.Translation(V((0, 0, -0.9)))
    return m, pn, True
def rei_state(t):
    pn = "card" if OKOTOBA + 0.4 <= t < JIBUN + 0.4 else "idle"
    look = flat(REI0, CH_P)
    if HITODE <= t < HITODE + 1.6: look = flat(REI0, V((-1.0, 0.6, 0)))                  # 幹部たちのほうを見る
    if t >= TAG - 0.3: look = look.lerp(flat(REI0, V((0.95, -1.45, 0))), ramp(t, TAG - 0.3, 0.4)).normalized()            # 決め台詞はこちらを向く
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    if HONSHA <= t < HONSHA + 1.8 or NAZE <= t < NAZE + 1.8: pn = "flail"
    else: pn = "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, CH_P)), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def tc_head(t): return head(tc_state(twos(t))[0], False)

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < HONSHA:                                                                                         # いすの背中＋「本社」の貼り紙（ゆっくり寄る）
        u = ramp(t, 0.0, HONSHA); return V((0.08, lerp(0.15, 0.45, u), 1.36)), V((0.0, 1.95, 1.32)), 28, "hook"
    if t < TURN:
        c = CU(shin_head(t), flat(SHIN0, CH_P), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "honsha"
    if t < TENCHO:                                                                                         # いすが回る
        return V((0.08, -0.05, 1.3)), V((0.0, 1.85, 1.12)), 32, "turn"
    if t < BARE:
        c = CU(rei_head(t), flat(REI0, CH_P), 0.95, -0.12, -0.03, 28); return c[0], c[1], c[2], "tencho"
    if t < NAZE:
        c = CU(tc_head(t), NY, 0.85, 0.1, 0.02, 28); return c[0], c[1], c[2], "bare"
    if t < BAITO:
        c = CU(shin_head(t), flat(SHIN0, CH_P), 0.9, -0.12, -0.03, 28); return c[0], c[1], c[2], "naze"
    if t < BAITO + 0.9:
        c = CU(tc_head(t), NY, 0.85, -0.1, 0.02, 28); return c[0], c[1], c[2], "baito"
    if t < IGYO:                                                                                           # シフト表：深夜はぜんぶ店長
        return SHIFT_C + V((1.25, -0.05, 0.02)), SHIFT_C + V((0, 0, 0.02)), 30, "shift"
    if t < OKOTOBA:
        c = CU(tc_head(t), NY, 0.9, 0.12, 0.0, 28); return c[0], c[1], c[2], "igyo"
    if t < KINSHI:
        c = CU(rei_head(t), flat(REI0, CH_P), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "okotoba"
    if t < JIBUN:                                                                                          # 店長の肩ごしに：掲示カード
        cp = rei_state(twos(t))[0] @ V((0, 0.47, 1.3)); return cp + V((0.12, 0.9, 0.1)), cp + V((0, 0, 0.05)), 30, "kinshi"
    if t < HITODE:
        c = CU(tc_head(t), NY, 0.85, 0.12, 0.02, 28); return c[0], c[1], c[2], "jibun"
    if t < NETE:                                                                                           # 事務所の全景：元幹部3人が働いている
        u = ramp(t, HITODE, NETE - HITODE); return V((1.55, lerp(-1.95, -1.85, u), 2.15)), V((0.12, 0.6, 0.85)), 17, "hitode"
    if t < REISAN:
        c = CU(rei_head(t), flat(REI0, CH_P), 0.9, -0.08, -0.03, 28); return c[0], c[1], c[2], "nete"
    if t < TAG:
        c = CU(tc_head(t), NY, 0.8, 0.08, 0.02, 28); return c[0], c[1], c[2], "reisan"
    u = ramp(t, TAG, END - TAG)                                                                             # 寝ている店長の向こうにレイと新人
    return V((0.95, -1.45, 1.45)).lerp(V((0.92, -1.3, 1.42)), u), V((0.1, 0.9, 1.1)), 24, "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(KINSHI + 0.6, 0.08)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((TURN + 0.5, 0.025, 0.4), (KINSHI + 0.6, 0.03, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def tc_face(t):
    tk = mouth("tencho", t)
    if t < BARE:
        if talking("tencho", t): return "talk" if tk else "base"
        return "shock" if TURN + 0.5 <= t else "base"
    if t < NAZE: return "baretalk" if tk else "bare"
    if NAZE <= t < BAITO: return "shock"
    if BAITO <= t < OKOTOBA: return ("sadtalk" if tk else "sad")
    if OKOTOBA <= t < KINSHI + 0.6: return "base"
    if KINSHI + 0.6 <= t < JIBUN: return "shock"
    if JIBUN <= t < NETE + 0.6: return ("sadtalk" if tk else "sad")
    if NETE + 0.6 <= t < TAG - 0.2: return ("crytalk" if tk else "cry")
    if t >= TAG - 0.2: return "blink"
    return "blink" if blink(t, 5) else "base"
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    # いす
    CHAIR.rotation_euler = (0, 0, chair_rot(tc))
    # 店長
    tm, tpose, tvis = tc_state(tc)
    for pn, r_ in TC.items():
        on = pn == tpose and tvis; show(r_, on)
        if on: r_.matrix_world = tm
    set_face(TC_FACE[tpose], A("face_tencho_%s.png" % tc_face(t)))
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    tk = mouth("rei", t)
    if TENCHO <= t < BARE: e = ("talk" if tk else "base") if talking("rei", t) else "shock"
    elif NETE <= t < TAG: e = ("smiletalk" if tk else "smile")                                  # めずらしく、やさしく笑う
    elif TAG <= t: e = ("coldtalk" if tk else "cold") if talking("rei", t) else "cold"
    elif talking("rei", t): e = "coldtalk" if tk else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif t >= NETE: se = "sadblink" if blink(t, 7) else "sad"                                     # もらい泣き
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 宵闇（シフト表の前で、深夜バイトの制服）
    BU.matrix_world = Matrix.Translation(BU_P) @ rot_to(flat(BU_P, V((0.2, -0.3, 0)))) @ BSC
    if t >= HITODE: be = "smile" if not blink(t, 5) else "blink"
    elif t >= TURN + 0.5: be = "tired" if not blink(t, 5) else "blink"
    else: be = "grin"
    set_face(BU_FACE, A("face_bucho_%s.png" % be))
    # 鬼頭（床でレジの売上を数える）
    KE.matrix_world = Matrix.Translation(V((0, 0, 0.015 * math.sin(t * 40)))) @ KE_M
    set_face(KE_FACE, A("face_keiri_%s.png" % ("counttalk" if int(t * 10) % 2 == 0 else "count")))
    plane_at(SOROBAN, KE_M @ V((0.0, 0.52, 0.86)), (KE_M.to_3x3() @ PY).normalized().lerp(V((0, 0, 1)), 0.5), 0.3, 0.11)
    # 百目鬼（モニターの前。うしろ頭の目がこちらを見る）
    JJ.matrix_world = Matrix.Translation(JJ_P) @ rot_to(V((1, 0, 0))) @ JSC
    JEYE_TEX.image = bpy.data.images.load(A("kb17_eye_%s.png" % ("shut" if blink(t, 9) else "open")), check_existing=True)
    # 掲示カード
    if rpose == "card":
        u = ramp(t, OKOTOBA + 0.4, 0.3)
        plane_at(CARD, rm @ V((0, 0.47, lerp(1.08, 1.22, u))), (rm.to_3x3() @ PY).normalized(), 0.3, 0.21); CARD.hide_render = False
    else: CARD.hide_render = True
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    BLOB_BU.location = (BU_P.x, BU_P.y, 0.0035)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    BLOB_KE.location = (KE_SIT.x, KE_SIT.y, 0.0045)
    BLOB_JJ.location = (JJ_P.x, JJ_P.y, 0.005)
    if STAGE == "light":
        eerie = t < TURN + 0.5
        warm = t >= HITODE
        CEIL.data.energy = 35 if eerie else 160
        DESKL.data.energy = 60 if eerie else (45 if warm else 30)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.75, 0.35, 1.0) if eerie else ((1.0, 0.78, 0.5) if warm else (0.7, 0.85, 1.0))
        RIM.data.energy = 260 if eerie else 110
        # 終盤（寝てください〜決め台詞）は、顔の下半分がトゥーンの影（ピンク）にならないよう、キーライトを低く・正面寄りに
        KEY.rotation_euler = (math.radians(68), 0, math.radians(27)) if t >= NETE else (math.radians(35), 0, math.radians(20))
    return shot

IMPS = [(TURN + 0.5, 0.5), (KINSHI + 0.6, 0.7), (NAZE, 0.3)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(KINSHI + 0.5, JIBUN)]
SPEED = []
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
