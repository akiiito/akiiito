"""
create_kb14.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第14話「見れば、わかるだろう」（のっぺらぼう）
  python create_kb14.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項（マニュアル其の四：顔のない客に、顔を見せてはいけない）。新人が顔をとられ、レイは目を閉じたまま
  年齢確認 → マニュアル → 返品 で取りもどす。組織図が全面に出る間（冒頭・終盤）は描かずに直前のコマを複製する。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb14_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB14" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb14_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB14
    LINES = [list(l) for l in KB14]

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
    "manual": {"R": ((-0.2, 0.24, 1.2), (-0.14, 0.45, 1.28)), "L": GIRL_L},                                  # マニュアルを顔の横にかざす
    "throw": {"R": ((-0.18, 0.3, 1.3), (-0.1, 0.58, 1.38)), "L": GIRL_L},                                    # 返品シールを投げる
    "offer": {"R": ((-0.18, 0.24, 1.12), (-0.07, 0.46, 1.14)), "L": ((0.18, 0.24, 1.12), (0.07, 0.46, 1.14))},  # 両手でさしだす
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "peek": {"R": ((-0.2, 0.2, 1.1), (-0.15, 0.4, 1.02)), "L": ((0.2, 0.2, 1.1), (0.15, 0.4, 1.02))},      # カウンターに手をついて、のぞきこむ
              "face": {"R": ((-0.22, 0.16, 1.3), (-0.09, 0.15, 1.55)), "L": ((0.22, 0.16, 1.3), (0.09, 0.15, 1.55))}}  # 顔をおさえる
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
# ---- のっぺらぼう（新キャラ）：七三分けの会社員。グレーのスーツ、赤いネクタイ、つるんとした卵の顔
NOC = {"hair": (0.06, 0.06, 0.07), "skin": (0.97, 0.93, 0.88), "blazer": (0.33, 0.34, 0.37), "shirt": (0.97, 0.97, 0.98), "pants": (0.3, 0.31, 0.34), "shoe": (0.05, 0.05, 0.06)}
NOPP_POSES = {"idle": None,
              "can": {"R": ((-0.2, 0.2, 1.12), (-0.1, 0.42, 1.08))},                                               # 缶をカウンターに置く
              "reach": {"R": ((-0.18, 0.28, 1.35), (-0.1, 0.55, 1.47)), "L": ((0.18, 0.28, 1.35), (0.1, 0.55, 1.47))}}  # 顔へ手をのばす
TIE = ST.cmat("nopptie", (0.75, 0.1, 0.12), shade=(0.45, 0.05, 0.08))
NOPP = {}
for pn, arms in NOPP_POSES.items():
    nm = "nopp_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.06, 0.06, 0.07), face="nopp", expr="blank", arms=arms); recolor(r_, NOC)
    for o in list(r_.children):
        if o.name.startswith(nm + "_tuft"): o.scale = (0.6, 0.6, 0.5)                    # ぼさ髪 → きっちり
    ST.bx(nm + "_tie", (0, 0.128, 1.22), (0.045, 0.012, 0.2), TIE, 0.004).parent = r_
    NOPP[pn] = r_
# ---- 小道具：缶ビール・マニュアル・返品シール・マスク・とんでいく顔・壁の時計
CAN_M = ST.cmat("beercan", (0.95, 0.78, 0.25), shade=(0.7, 0.5, 0.15), gloss=0.5, gpos=0.6, rim=0.3)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.033, depth=0.122); CAN = bpy.context.object; CAN.name = "beercan"; CAN.data.materials.append(CAN_M)
bpy.ops.object.shade_smooth()
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
MANU, _ = decal_plane("manual", A("kb14_manual.png"))
STK, _ = decal_plane("henpin", A("kb14_henpin.png"))
MASKP, _ = decal_plane("maskp", A("kb14_mask.png"))
FLY, _ = decal_plane("flyface", A("face_yota_shockc.png"))
FLY_IMG = {k: bpy.data.images.load(A("face_yota_%s.png" % k), check_existing=True) for k in ("shockc", "shock")}
ST.bx("clockbox", (1.35, 4.37, 2.5), (0.56, 0.1, 0.25), ST.cmat("clockbody", (0.08, 0.08, 0.09)), 0.01)
CLOCK, _ = decal_plane("clockface", A("kb13_clock_200.png"))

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
BLOB_REI, BLOB_NOPP, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_nopp", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "nopp_", "manual", "henpin", "maskp", "flyface", "clockface")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.NO_LINE.update({"manual", "henpin", "maskp", "flyface", "clockface"}); AN.DYN_SCALE.update({"manual", "henpin", "maskp", "flyface", "beercan"})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "manual", "henpin", "maskp", "flyface", "clockface"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "nopp_")): return 0.0045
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
NOPP_FACE = {pn: bpy.data.materials["nopp_%s_facemat" % pn] for pn in NOPP}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ（のっぺらぼうの担当）
NOPP0 = V((2.55, 2.0, 0))                                    # 新人のレジの前
NOPP1 = V((1.78, 2.0, 0))                                    # レイの前へ（ナラバ、オマエノ顔ヲ）
def nopp_pos(t):
    u = ramp(t, NARABA, 0.6); return NOPP0.lerp(NOPP1, u)
def nopp_dir(t):
    p = nopp_pos(t)
    return flat(p, SHIN0).lerp(flat(p, REI0), ramp(t, NARABA, 0.5)).normalized()

def rei_state(t):
    if MANUAL - 0.1 <= t < HENPIN: pn = "manual"
    elif HENPIN <= t < HENPIN + 0.6: pn = "throw"
    elif MASK - 0.3 <= t < IIKAO - 0.4: pn = "offer"
    else: pn = "idle"
    d = NY if t < TAG else NY
    lean = 0.12 if pn == "throw" else 0.0
    return Matrix.Translation(REI0) @ rot_to(d) @ Matrix.Rotation(-lean, 4, "X"), pn, True
def nopp_state(t):
    if t < BUTTON: pn = "can"
    elif NARABA + 0.3 <= t < HENPIN + 0.5: pn = "reach"
    else: pn = "idle"
    p = nopp_pos(t); d = nopp_dir(t); lean = 0.0
    if MIREBA <= t < MIREBA + 1.4: lean = 0.1 * math.sin(math.pi * (t - MIREBA) / 1.4)      # ずいっと前へ
    if NARABA + 0.3 <= t < HENPIN + 0.5: lean = 0.14
    if HENPIN + 0.35 <= t < KO + 0.4: lean = -0.18 * math.sin(math.pi * min(1.0, (t - HENPIN - 0.35) / 1.2))   # のけぞる
    return Matrix.Translation(p) @ rot_to(d) @ Matrix.Rotation(-lean, 4, "X"), pn, t < ORG2 + 0.3
def shin_state(t):
    if HAIKEN - 0.2 <= t < STEAL + 0.25: pn = "peek"
    elif STEAL + 0.25 <= t < KOREDE + 1.2 or BOKU <= t < BOKU + 1.6: pn = "face"
    else: pn = "idle"
    lean = 0.2 * ramp(t, HAIKEN - 0.2, 0.5) if pn == "peek" else 0.0
    hop = 0.05 * abs(math.sin(9 * t)) if (NNN <= t < KOREDE + 1.2) else 0.0
    look = nopp_pos(t) if t < ORG2 else REI0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, look)) @ Matrix.Rotation(-lean, 4, "X"), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def nopp_head(t): return head(nopp_state(twos(t))[0], False)
def face_front(m, girl=False): return m @ V((0, 0.135, 1.555 if not girl else 1.43))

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
SKIP = [(ORG1 + 0.25, BUTTON - 0.25), (ORG2 + 0.3, TAG - 0.3)]       # 組織図が全面をおおう間は描かない（直前のコマを複製）
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < BUTTON: return V((2.5, 2.9, 1.3)), V((2.55, 2.0, 1.45)), 22, "hook"                   # 新人の目線：顔のない客と缶
    if t < MIREBA:
        c = CU(shin_head(t), flat(SHIN0, NOPP0), 0.9, -0.12, -0.05, 28); return c[0], c[1], c[2], "shin1"
    if t < MITEMO:
        c = CU(nopp_head(t), nopp_dir(t), 0.62, 0.08, -0.08, 28); return c[0], c[1], c[2], "mireba"
    if t < HAIKEN:
        c = CU(rei_head(t), NY, 1.0, 0.12, -0.02, 28); return c[0], c[1], c[2], "mitemo"
    if t < NNN: return V((2.95, 1.35, 1.78)), V((2.6, 3.05, 1.5)), 34, "side"                    # 客の肩ごし：のぞきこむ新人 → 顔がとぶ
    if t < KOREDE:
        c = CU(shin_head(t), flat(SHIN0, NOPP0), 0.85, 0.1, 0.0, 28); return c[0], c[1], c[2], "nnn"
    if t < SAI18:
        c = CU(nopp_head(t), nopp_dir(t), 0.6, 0.0, -0.05, 30); return c[0], c[1], c[2], "korede"
    if t < URE:
        c = CU(rei_head(t), NY, 1.0, -0.1, -0.02, 28); return c[0], c[1], c[2], "sai18"
    if t < NARABA: return NOPP0 + V((-0.35, -0.7, 1.8)), V((1.7, 3.25, 1.35)), 24, "ure"         # 客の肩ごしに、レイ
    if t < MANUAL:
        c = CU(nopp_head(t), flat(NOPP1, REI0), 0.8, 0.22, -0.2, 22); return c[0], c[1], c[2], "naraba"
    if t < HENPIN:
        return NOPP1 + V((0.6, -0.35, 1.68)), rei_head(t) + V((0, 0, -0.12)), 26, "manual"          # 客の肩ごし：目を閉じたレイ
    if t < HENPIN + 0.6: return V((1.95, 3.9, 1.65)), V((1.72, 2.0, 1.45)), 22, "henpin"        # レイの肩ごし：返品シール
    if t < BOKU: return V((2.25, 0.85, 1.6)), V((2.2, 2.8, 1.4)), 18, "flyback"                   # 正面から：顔が新人へもどる → K.O.
    if t < MASK:
        c = CU(shin_head(t), flat(SHIN0, REI0).lerp(NY, 0.5).normalized(), 0.85, 0.1, -0.02, 28); return c[0], c[1], c[2], "boku"
    if t < IIKAO:
        c = CU(rei_head(t), NY, 1.1, 0.1, -0.12, 26); return c[0], c[1] + V((0, 0, -0.1)), c[2], "mask"
    if t < ORG2 + 0.3:
        c = CU(nopp_head(t), nopp_dir(t), 0.7, 0.08, -0.05, 28); return c[0], c[1], c[2], "iikao"
    u = ramp(t, TAG, END - TAG)
    return V((1.5, 1.95, 1.3)).lerp(V((1.52, 2.15, 1.32)), u), V((1.48, 4.3, 1.92)), 24, "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(STEAL + 0.35, 0.1), (KO, 0.12)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((SAKE, 0.03, 0.4), (STEAL + 0.35, 0.04, 0.5), (HENPIN + 0.35, 0.03, 0.4), (KO, 0.05, 0.5)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def arc(a, b, u, h=0.12): return a.lerp(b, u) + V((0, 0, h * 4 * u * (1 - u)))

# ================================================================ 1コマ
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    plane_at(CLOCK, V((1.35, 4.315, 2.5)), NY, 0.5, 0.195)
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    closed = MANUAL <= t < HENPIN                                  # マニュアル其の四：目を閉じたまま
    if closed: e = "closedtalk" if mouth("rei", t) else "closed"
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif MASK + 1.6 <= t < ORG2: e = "smile"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # のっぺらぼう（顔：はじめは無し → 新人の顔 → 無し → マスク）
    nm_, npose, nvis = nopp_state(tc)
    for pn, r_ in NOPP.items():
        on = pn == npose and nvis; show(r_, on)
        if on: r_.matrix_world = nm_
    if STEAL + 0.35 <= t < HENPIN + 0.6:
        if HENPIN + 0.35 <= t: ne = "shock"
        elif URE + 0.6 <= t < NARABA or MISE + 0.6 <= t < HENPIN: ne = "shockc"
        elif talking("nopp", t): ne = "coldtalk" if mouth("nopp", t) else "cold"
        else: ne = "cold"
        set_face(NOPP_FACE[npose], A("face_yota_%s.png" % ne))
    else: set_face(NOPP_FACE[npose], A("face_nopp_blank.png"))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if STEAL <= t < HENPIN + 0.95: se = None
    elif BOKU - 0.4 <= t < MASK: se = "shock" if mouth("shin", t) else "smile"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_nopp_sweat.png") if se is None else A("face_yota_%s.png" % se))
    # 缶ビール
    if t < SAKE: CAN.location = nm_ @ V((-0.1, 0.44, 1.06))
    else: CAN.location = V((nopp_pos(0).x - 0.08, 2.55, 1.075))
    CAN.hide_render = t >= ORG2 + 0.3
    # マニュアル（レイの顔の横）
    MANU.hide_render = not (MANUAL - 0.1 <= t < HENPIN)
    if not MANU.hide_render: plane_at(MANU, rm @ V((-0.17, 0.49, 1.32)), NY, 0.16, 0.22)
    # 返品シール：レイの手 → おでこ
    if HENPIN + 0.05 <= t < KO + 0.8:
        nd = nopp_dir(t); fh = nm_ @ V((0, 0.13, 1.64))
        u = ramp(t, HENPIN + 0.05, 0.3); p = arc(rm @ V((-0.1, 0.6, 1.38)), fh, u)
        plane_at(STK, p, nd, 0.1, 0.06); STK.hide_render = False
    else: STK.hide_render = True
    # とんでいく顔（新人 → のっぺらぼう、のっぺらぼう → 新人）
    fly = None
    if STEAL <= t < STEAL + 0.35: fly = (face_front(sm), face_front(nm_), ramp(t, STEAL, 0.35), "shockc")
    elif HENPIN + 0.6 <= t < HENPIN + 0.95: fly = (face_front(nm_), face_front(sm), ramp(t, HENPIN + 0.6, 0.35), "shock")
    if fly:
        p = arc(fly[0], fly[1], fly[2], 0.2); n = (cam.location - p).normalized()
        plane_at(FLY, p, n, 0.24, 0.18); set_img(FLY, FLY_IMG[fly[3]]); FLY.hide_render = False
    else: FLY.hide_render = True
    # マスク：レイの両手 → のっぺらぼうの顔
    if MASK - 0.3 <= t < IIKAO - 0.4:
        plane_at(MASKP, rm @ V((0.0, 0.5, 1.18)), NY, 0.17, 0.11); MASKP.hide_render = False
    elif IIKAO - 0.4 <= t < ORG2 + 0.3:
        plane_at(MASKP, nm_ @ V((0, 0.14, 1.53)), nopp_dir(t), 0.17, 0.11); MASKP.hide_render = False
    else: MASKP.hide_render = True
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    np_ = nm_.to_translation(); BLOB_NOPP.location = (np_.x, np_.y, 0.0035); BLOB_NOPP.hide_render = not nvis
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    if STAGE == "light":
        eerie = (0.0 <= t < ORG1) or (STEAL <= t < SAI18) or (NARABA <= t < MANUAL)
        dim = 0.55 if eerie else 1.0
        for o in CEIL: o.data.energy = 70 * dim
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.45, 0.7, 1.0) if eerie else (0.7, 0.85, 1.0)
        RIM.data.energy = 260 if eerie else 110
    return shot

IMPS = [(SAKE, 0.6), (STEAL + 0.35, 1.0), (URE + 0.6, 0.5), (MISE + 0.6, 0.5), (HENPIN + 0.35, 0.8), (KO, 1.0)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(STEAL, NNN + 0.6), (NARABA + 0.3, MANUAL), (KO, KO + 0.8)]
SPEED = []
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
