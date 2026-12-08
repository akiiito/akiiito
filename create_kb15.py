"""
create_kb15.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第15話「店長は、不在です」（株式会社丑三ツ 営業部長・宵闇）
  python create_kb15.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ（責任者不在・セールス・ノルマ）。一億で店を買いに来た営業部長に、レイは「店長は不在です」「3時です」。
  この店は3時にならない → 待ちつづける → ノルマに泣く → 深夜バイトとして採用。組織図の間は描かずに直前のコマを複製。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb15_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB15" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb15_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB15
    LINES = [list(l) for l in KB15]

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
def rot_to(d): return Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m)
    if parent: o.parent = parent
    return o

GIRL_L = ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))
REI_POSES = {
    "idle": None,
    "offer": {"R": ((-0.18, 0.24, 1.12), (-0.07, 0.46, 1.08)), "L": ((0.18, 0.24, 1.12), (0.07, 0.46, 1.08))},   # 応募用紙をさしだす
    "stamp": {"R": ((-0.18, 0.26, 1.12), (-0.1, 0.5, 1.06)), "L": GIRL_L},                                     # 採用の判を押す
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "pen": {"R": ((-0.2, 0.22, 1.12), (-0.1, 0.44, 1.1)), "L": ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))},       # ペンを受けとる
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- 丑三ツ 営業部長・宵闇（新キャラ）：シルクハットに燕尾服。顔は影で、青い目と白い歯だけ
BC = {"hair": (0.04, 0.04, 0.05), "skin": (0.13, 0.13, 0.18), "blazer": (0.05, 0.05, 0.07), "shirt": (0.97, 0.97, 0.98), "pants": (0.06, 0.06, 0.08), "shoe": (0.03, 0.03, 0.04)}
BCU = dict(BC, blazer=UNI["blazer"])                                  # 制服（燕尾服の上から）
BU_POSES = {"idle": (None, BC),
            "card": ({"R": ((-0.2, 0.24, 1.18), (-0.1, 0.48, 1.2))}, BC),                                       # 名刺をさしだす
            "slam": ({"R": ((-0.2, 0.24, 1.12), (-0.12, 0.47, 1.03))}, BC),                                     # 契約書をカウンターへ
            "pen": ({"R": ((-0.2, 0.24, 1.14), (-0.1, 0.47, 1.1))}, BC),                                        # ペンをさしだす／署名
            "kneel": ({"R": ((-0.2, 0.14, 1.12), (-0.16, 0.3, 0.92)), "L": ((0.2, 0.14, 1.12), (0.16, 0.3, 0.92))}, BC),
            "uni": (None, BCU)}
HAT = ST.cmat("silkhat", (0.04, 0.04, 0.05), shade=(0.02, 0.02, 0.03), gloss=0.5, gpos=0.6, rim=0.3)
BAND = ST.cmat("hatband", (0.6, 0.08, 0.1))
BOW = ST.cmat("bowtie", (0.65, 0.08, 0.1), shade=(0.4, 0.04, 0.06))
BU = {}
for pn, (arms, cm) in BU_POSES.items():
    nm = "bucho_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.04, 0.04, 0.05), face="bucho", expr="grin", arms=arms); recolor(r_, cm)
    for o in list(r_.children):
        if o.name.startswith((nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
    W.cyl(nm + "_brim", (0, -0.01, 1.685), 0.2, 0.014, HAT).parent = r_
    W.cyl(nm + "_crown", (0, -0.01, 1.81), 0.122, 0.24, HAT).parent = r_
    W.cyl(nm + "_band", (0, -0.01, 1.715), 0.124, 0.04, BAND).parent = r_
    for s_ in (-1, 1): cone(nm + "_bow", (0.03 * s_, 0.13, 1.37), 0.03, 0.004, 0.06, (0, math.radians(90 * s_), 0), BOW, r_, 8)
    BU[pn] = r_
# ---- 小道具：名刺・契約書・応募用紙・ペン・壁の時計
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
MEISHI, _ = decal_plane("meishi", A("kb15_meishi.png"))
KEIYAKU, _ = decal_plane("keiyaku", A("kb15_keiyaku.png"))
OUBO, _ = decal_plane("oubo", A("kb15_oubo_blank.png"))
OUBO_IMG = {k: bpy.data.images.load(A("kb15_oubo_%s.png" % k), check_existing=True) for k in ("blank", "signed", "saiyou")}
PEN_M = ST.cmat("pen15", (0.1, 0.1, 0.12), gloss=0.4)
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.007, depth=0.14); PEN = bpy.context.object; PEN.name = "pen15"; PEN.data.materials.append(PEN_M)
ST.bx("clockbox", (1.35, 4.37, 2.5), (0.56, 0.1, 0.25), ST.cmat("clockbody", (0.08, 0.08, 0.09)), 0.01)
CLOCK, _ = decal_plane("clockface", A("kb13_clock_200.png"))
CLOCK_IMG = {k: bpy.data.images.load(A("kb13_clock_%s.png" % k), check_existing=True) for k in ("200", "230", "259")}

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
o = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); o.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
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
BLOB_REI, BLOB_BU, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_bu", 0.55), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "bucho_", "meishi", "keiyaku", "oubo", "pen15", "clockface")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.NO_LINE.update({"meishi", "keiyaku", "oubo", "clockface"}); AN.DYN_SCALE.update({"meishi", "keiyaku", "oubo", "pen15"})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "meishi", "keiyaku", "oubo", "clockface"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "bucho_")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def set_img(o, img): face_node(o.data.materials[0]).image = img
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
BU_FACE = {pn: bpy.data.materials["bucho_%s_facemat" % pn] for pn in BU}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
BU0 = V((1.85, 2.0, 0))                                      # レイの前（カウンターの外）
BU_IN = V((2.11, 3.4, 0))                                    # 採用後：レイと新人のあいだ（カウンターの中）
CTR_K = V((1.85, 2.55, 1.022))                               # カウンターの上：契約書／応募用紙
CTR_S = V((2.4, 2.6, 1.022))                                 # 新人の前へすべらせた契約書
SIT = -0.5
BSC = Matrix.Diagonal((1.08, 1.08, 1.12, 1))                # 部長は背が高い
def bu_state(t):
    if t < IRASSHAI - 0.3:
        if t < ICHIOKU - 0.1: pn = "card"
        elif t < SHIN1: pn = "slam"
        elif SIGN - 0.1 <= t < SONOGO + 0.4: pn = "pen"
        elif MADA - 0.6 <= t < SIGN - 0.1 or NORUMA - 0.2 <= t < KOCHIRA + 0.8: pn = "kneel"
        elif JIKYU - 0.4 <= t < SAIYOU: pn = "pen"
        else: pn = "idle"
        p = BU0.copy(); look = REI0; lean = 0.0; lift = 0.0
        if t < ICHIOKU - 0.1: lean = 0.35 * math.sin(math.pi * clamp((t - 0.0) / 1.6))         # おじぎ（名刺）
        if SIGN - 0.4 <= t < SONOGO + 0.6: look = SHIN0; p = BU0.lerp(V((2.25, 2.0, 0)), ramp(t, SIGN - 0.4, 0.4))
        if MADA - 0.6 <= t < SIGN - 0.4:                                                             # カウンターにもたれて、床にすわりこむ
            lift = SIT * ramp(t, MADA - 0.6, 0.35); lean = -0.08; p = V((1.85, 2.15, 0)); look = V((1.85, 0.0, 0))
        if NORUMA - 0.2 <= t < KOCHIRA + 0.8: lift = -0.42 * ramp(t, NORUMA - 0.2, 0.3); lean = 0.04; p = V((2.0, 2.0, 0))  # ひざをつく
        if KOCHIRA + 0.8 <= t < IRASSHAI: p = V((2.0, 2.0, 0)); lean = 0.12
        m = Matrix.Translation(p + V((0, 0, lift))) @ rot_to(flat(p, look)) @ Matrix.Rotation(-lean, 4, "X")
        return m @ BSC, pn, t < ORG + 0.3
    return Matrix.Translation(BU_IN) @ rot_to(NY) @ BSC, "uni", t < ORG + 0.3 or t >= TAG - 0.3
def rei_state(t):
    if KOCHIRA - 0.3 <= t < JIKYU - 0.2: pn = "offer"
    elif SAIYOU - 0.3 <= t < SAIYOU + 0.6: pn = "stamp"
    else: pn = "idle"
    lean = 0.1 if SANJI <= t < SANJI + 1.2 else 0.0
    return Matrix.Translation(REI0) @ rot_to(NY) @ Matrix.Rotation(-lean, 4, "X"), pn, True
def shin_state(t):
    if HAI - 0.3 <= t < SHORUI + 0.6: pn = "pen"
    elif SHIN1 <= t < SHIN1 + 1.4 or KOUHAI <= t < KOUHAI + 1.4: pn = "flail"
    else: pn = "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    look = BU0 if t < IRASSHAI else (BU_IN if t < ORG else REI0)
    if KOUHAI - 0.2 <= t < ORG: look = BU_IN + V((0, -0.3, 0))
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, look)), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def bu_head(t): return head(bu_state(twos(t))[0], False)

def plane_at(o, p, n, w, h):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
    n = n.normalized(); up = V((0, 0, 1)) - n * n.z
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
SKIP = [(ORG + 0.3, TAG - 0.3)]                                       # 組織図が全面をおおう間は描かない
CLOCK_P = V((1.35, 4.31, 2.5))
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < ICHIOKU:
        return V((1.38, 2.95, 1.25)), bu_head(t) + V((0, 0, 0.05)), 22, "hook"                              # レイの肩の横から見あげる：影の紳士
    if t < SHIN1: return V((1.72, 3.05, 1.62)), V((1.86, 2.2, 1.5)), 22, "ichioku"                         # 契約書と部長
    if t < FUZAI:
        c = CU(shin_head(t), flat(SHIN0, BU0), 0.9, -0.12, -0.03, 28); return c[0], c[1], c[2], "shin1"
    if t < NANJI:
        c = CU(rei_head(t), NY, 1.0, 0.12, -0.02, 28); return c[0], c[1], c[2], "fuzai"
    if t < SANJI:
        c = CU(bu_head(t), flat(BU0, REI0), 0.85, -0.1, -0.15, 26); return c[0], c[1], c[2], "nanji"
    if t < LOOP:
        c = CU(rei_head(t), NY, 0.85, -0.05, -0.02, 30); return c[0], c[1], c[2], "sanji"
    if t < MADA: return CLOCK_P + V((0.05, -0.75, -0.08)), CLOCK_P, 30, "loop"
    if t < SIGN: return V((1.85, 1.3, 0.95)), V((1.85, 2.15, 1.18)), 28, "mada"                                 # 正面：カウンターにもたれてすわりこむ
    if t < HAI: return V((3.25, 3.6, 1.7)), V((2.25, 2.0, 1.5)), 26, "sign"                                  # 新人の横から：ペン
    if t < SONOGO:
        c = CU(shin_head(t), flat(SHIN0, V((2.25, 2.0, 0))), 0.85, 0.1, -0.05, 28); return c[0], c[1], c[2], "hai"
    if t < NORUMA:
        c = CU(rei_head(t), NY.lerp(flat(REI0, SHIN0), 0.3).normalized(), 1.0, 0.0, -0.02, 28); return c[0], c[1], c[2], "manual"
    if t < KOCHIRA: return V((2.0, 2.78, 1.4)), V((2.0, 2.0, 1.22)), 24, "noruma"                          # ひざをついて泣く
    if t < JIKYU:
        c = CU(rei_head(t), NY, 1.1, 0.08, -0.12, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "kochira"
    if t < SAIYOU: return V((2.3, 3.0, 1.58)), V((2.0, 2.1, 1.5)), 24, "jikyu"                             # 署名
    if t < IRASSHAI: return CTR_K + V((0.0, 0.3, 0.42)), CTR_K, 30, "saiyou"                                 # 採用の判
    if t < KOUHAI: return V((2.1, 1.65, 1.72)), V((2.1, 3.3, 1.42)), 18, "irasshai"                          # 正面：店員が3人
    if t < ORG + 0.3:
        c = CU(shin_head(t), flat(SHIN0, BU_IN + V((0, -0.3, 0))), 0.8, 0.12, -0.02, 28); return c[0], c[1], c[2], "kouhai"
    u = ramp(t, TAG, END - TAG)
    return V((1.5, 1.95, 1.3)).lerp(V((1.52, 2.15, 1.32)), u), V((1.48, 4.3, 1.92)), 24, "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(ICHIOKU + 0.15, 0.1), (SAIYOU, 0.12)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((ICHIOKU + 0.15, 0.04, 0.5), (SAIYOU, 0.05, 0.5)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def clock_img(t):
    if LOOP <= t < MADA:
        k = int((t - LOOP) / 0.3) % 3; return ("259", "200", "230")[k] if t < MADA - 0.3 else "200"
    return "259" if SANJI - 0.5 <= t < LOOP else "200"

# ================================================================ 1コマ
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    plane_at(CLOCK, V((1.35, 4.315, 2.5)), NY, 0.5, 0.195); set_img(CLOCK, CLOCK_IMG[clock_img(t)])
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif IRASSHAI <= t < ORG: e = "smile"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 営業部長
    bm, bpose, bvis = bu_state(tc)
    for pn, r_ in BU.items():
        on = pn == bpose and bvis; show(r_, on)
        if on: r_.matrix_world = bm
    tk = mouth("bucho", t)
    if SHIN1 <= t < FUZAI or SANJI + 0.3 <= t < LOOP: be = "shock"
    elif MADA - 0.6 <= t < SIGN - 0.3: be = "tiredtalk" if tk else "tired"
    elif NORUMA - 0.2 <= t < JIKYU - 0.4: be = "crytalk" if tk else "cry"
    elif t >= JIKYU - 0.4: be = "smiletalk" if tk else "smile"
    elif talking("bucho", t): be = "grintalk" if tk else "grin"
    elif blink(t, 5): be = "blink"
    else: be = "grin"
    set_face(BU_FACE[bpose], A("face_bucho_%s.png" % be))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if SHIN1 <= t < SHIN1 + 1.4 or KOUHAI <= t < KOUHAI + 1.6: se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 名刺（部長の手）
    MEISHI.hide_render = not (t < ICHIOKU - 0.1)
    if not MEISHI.hide_render: plane_at(MEISHI, bm @ V((-0.1, 0.5, 1.2)), flat(BU0, REI0), 0.11, 0.066)
    # 契約書：カウンターへ → 新人の前へすべらせる → （泣きだしたら）消える
    if ICHIOKU - 0.1 <= t < NORUMA:
        p = CTR_K if t < SIGN - 0.4 else CTR_K.lerp(CTR_S, ramp(t, SIGN - 0.4, 0.4))
        if t < ICHIOKU + 0.15: p = bm @ V((-0.12, 0.47, 1.05))
        plane_at(KEIYAKU, p, V((0, -0.25, 1)), 0.21, 0.24); KEIYAKU.hide_render = False
    else: KEIYAKU.hide_render = True
    # 応募用紙：レイの両手 → カウンター（署名 → 採用の判）
    if KOCHIRA - 0.3 <= t < IRASSHAI:
        if t < KOCHIRA + 1.2: plane_at(OUBO, rm @ V((0.0, 0.5, 1.12)), NY.lerp(V((0, 0, 1)), 0.3), 0.21, 0.24)
        else: plane_at(OUBO, CTR_K, V((0, -0.25, 1)), 0.21, 0.24)
        set_img(OUBO, OUBO_IMG["saiyou" if t >= SAIYOU else ("signed" if t >= JIKYU + 0.8 else "blank")]); OUBO.hide_render = False
    else: OUBO.hide_render = True
    # ペン：部長 → 新人 → 部長（署名）
    pen_on = True
    if SIGN <= t < HAI: PEN.location = bm @ V((-0.1, 0.5, 1.12)); PEN.rotation_euler = (0.3, 0.9, 0)
    elif HAI <= t < SHORUI + 0.6: PEN.location = sm @ V((-0.1, 0.47, 1.12)); PEN.rotation_euler = (0.3, 0.9, 0)
    elif JIKYU - 0.2 <= t < SAIYOU: PEN.location = CTR_K + V((0.03 * math.sin(t * 20), -0.02, 0.06)); PEN.rotation_euler = (0.5, 0.0, 0.4)
    else: pen_on = False
    PEN.hide_render = not pen_on
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    bp = bm.to_translation(); BLOB_BU.location = (bp.x, bp.y, 0.0035); BLOB_BU.hide_render = not bvis
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    if STAGE == "light":
        eerie = t < FUZAI
        dim = 0.6 if eerie else 1.0
        if LOOP <= t < MADA and int((t - LOOP) / 0.3) % 3 == 1: dim = 0.5                # 時計が戻るたびに、蛍光灯がまたたく
        for o in CEIL: o.data.energy = 70 * dim
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.45, 0.7, 1.0) if eerie else (0.7, 0.85, 1.0)
        RIM.data.energy = 260 if eerie else 110
    return shot

IMPS = [(ICHIOKU + 0.15, 0.8), (FUZAI + 0.4, 0.4), (SANJI + 0.3, 0.6), (SHORUI + 0.6, 0.5), (SAIYOU, 1.0)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(ICHIOKU + 0.15, SHIN1), (NORUMA, KOCHIRA), (SAIYOU, SAIYOU + 0.8)]
SPEED = [(LOOP, MADA)]
def meta(t, shot):
    return {"t": t, "shot": shot, "imp": max([spike(t, a, g, 0.3) for a, g in IMPS] + [0.0]),
            "focus": any(a <= t < b for a, b in FOCUS), "speed": any(a <= t < b for a, b in SPEED)}

def skipped(t): return any(a <= t < b for a, b in SKIP)
frames = TEST if TEST else list(range(1, N + 1, 2))
for f in frames:
    t = (f - 1) / FPS
    path = os.path.join(OUT, "%04d.png" % f)
    if not TEST and os.path.exists(path):
        nx = os.path.join(OUT, "%04d.png" % (f + 1))
        if f + 1 <= N and not os.path.exists(nx):
            shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
        continue
    if not TEST and skipped(t) and f > 2 and os.path.exists(os.path.join(OUT, "%04d.png" % (f - 1))):
        for g in (f, f + 1):                                         # 組織図の下：直前のコマを複製
            if g > N: continue
            json.dump(meta((g - 1) / FPS, "org"), open(os.path.join(OUT, "%04d.json" % g), "w"))
            shutil.copy(os.path.join(OUT, "%04d.png" % (f - 1)), os.path.join(OUT, "%04d.png.cp" % g)); os.replace(os.path.join(OUT, "%04d.png.cp" % g), os.path.join(OUT, "%04d.png" % g))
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
