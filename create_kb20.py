"""
create_kb20.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第20話「当店に、終電はございません」（きさらぎ駅の駅員）
  python create_kb20.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型A 格闘。店の電話「こちら、きさらぎ駅。終電の、ご案内です」→ 自動ドアが勝手にひらき、外が駅のホームになる
  → 駅員がシンを指さす「終電です。お乗りください」→ レイ「当店に、終電はございません」（24時間営業）
  → 駅員「わたしも、帰れないんです」→ レイ「始発まで、こちらでどうぞ」（ホットコーヒー）→ K.O.
  → 決め台詞 → 自動ドアがまた開き、次の客のシルエット（§19 C1：正体は第21話）。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb20_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB20" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb20_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB20
    LINES = [list(l) for l in KB20]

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
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o

HOLD = {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))}
REI_POSES = {
    "idle": None,
    "tel": {"R": ((-0.22, 0.1, 1.17), (-0.14, 0.06, 1.38))},                     # 受話器を耳に
    "card": HOLD,                                                                # モバイルバッテリーをかかげる
    "sign": {"R": ((-0.2, 0.22, 1.08), (-0.15, 0.42, 1.1)), "L": ((0.2, 0.22, 1.08), (0.15, 0.42, 1.1))},   # 掲示カード：下の角を持つ（文字に手がかからない）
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
# ---- 駅員（新キャラ）：きさらぎ駅の駅員。紺の制服・制帽（金の帽章）・青白い顔・光る黄色い目
EC = {"hair": (0.06, 0.06, 0.08), "skin": (0.78, 0.82, 0.9), "blazer": (0.1, 0.12, 0.26), "shirt": (0.95, 0.95, 0.97),
      "pants": (0.08, 0.09, 0.18), "shoe": (0.03, 0.03, 0.04)}
CAPM = ST.cmat("ekicap", (0.08, 0.1, 0.22), shade=(0.04, 0.05, 0.12), gloss=0.3)
VISM = ST.cmat("ekivisor", (0.03, 0.03, 0.04), gloss=0.7, gpos=0.6)
GOLD = ST.cmat("ekigold", (0.95, 0.75, 0.25), shade=(0.7, 0.5, 0.15), gloss=0.6)
EKI_POSES = {"idle": None,
             "point": {"R": ((-0.22, 0.2, 1.34), (-0.26, 0.52, 1.42))},                               # 指さす
             "hold": {"R": ((-0.17, 0.2, 1.08), (-0.05, 0.32, 1.13)), "L": ((0.17, 0.2, 1.08), (0.05, 0.32, 1.13))}}   # コーヒーを両手で
def hide_parts(r_, nm, parts):
    for o in list(r_.children):
        if o.name.startswith(tuple(nm + "_" + p for p in parts)): o.hide_render = True; o.name = "hidden_" + o.name
EKI = {}
for pn, arms in EKI_POSES.items():
    nm = "eki_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=EC["hair"], face="eki", expr="base", arms=arms); recolor(r_, EC); hide_parts(r_, nm, ("tuft", "bang"))   # 前髪は帽子の下
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.145, depth=0.1, location=(0, -0.01, 1.70)); o = bpy.context.object
    o.name = nm + "_cap"; o.data.materials.append(CAPM); o.parent = r_; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.1, depth=0.012, location=(0, 0.1, 1.655)); o = bpy.context.object
    o.name = nm + "_visor"; o.scale = (1.25, 0.8, 1); o.rotation_euler = (math.radians(-12), 0, 0); o.data.materials.append(VISM); o.parent = r_
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.148, depth=0.025, location=(0, -0.01, 1.67)); o = bpy.context.object
    o.name = nm + "_capband"; o.data.materials.append(VISM); o.parent = r_
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.025, location=(0, 0.135, 1.72)); o = bpy.context.object
    o.name = nm + "_badge"; o.scale = (1, 0.4, 1); o.data.materials.append(GOLD); o.parent = r_
    EKI[pn] = r_
# ---- 小道具：店の電話（本体＋受話器）・掲示カード・ホットコーヒー・駅のホーム（ドアの外）・次の客のシルエット
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
CARD, _ = decal_plane("card", A("kb20_24h.png"))
PLAT, _ = decal_plane("platform", A("kb20_platform.png"))
NEXTO, _ = decal_plane("nextguest", A("kb20_next.png"))
TELM = ST.cmat("telbody", (0.86, 0.84, 0.78), shade=(0.6, 0.58, 0.55), gloss=0.2)
TEL_P = V((1.22, 2.9, 1.01))
TELBASE = ST.bx("telbase", (TEL_P.x, TEL_P.y, TEL_P.z + 0.04), (0.2, 0.22, 0.08), TELM, 0.015)
HANDSET = ST.bx("handset", (0, 0, 0), (0.05, 0.055, 0.21), TELM, 0.012)
CUPM = ST.cmat("cupwhite", (0.97, 0.96, 0.93), shade=(0.78, 0.76, 0.72), gloss=0.2)
SLEEVE = ST.cmat("cupsleeve", (0.55, 0.36, 0.2))
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.036, radius2=0.045, depth=0.12, location=(0, 0, 0)); CUP = bpy.context.object
CUP.name = "cup"; CUP.data.materials.append(CUPM); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.043, depth=0.045, location=(0, 0, 0.0)); o = bpy.context.object
o.name = "cupsleeve"; o.data.materials.append(SLEEVE); o.parent = CUP
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.048, depth=0.014, location=(0, 0, 0.066)); o = bpy.context.object
o.name = "cuplid"; o.data.materials.append(ST.cmat("cuplid", (0.25, 0.16, 0.1))); o.parent = CUP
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
BLOB_REI, BLOB_SHIN, BLOB_EKI = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_eki", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "eki_", "card", "handset", "cup", "platform", "nextguest")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
NOLINE = {"card", "platform", "nextguest"}
AN.NO_LINE.update(NOLINE); AN.DYN_SCALE.update({"card", "handset", "cup", "cupsleeve", "cuplid", "platform", "nextguest"})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "card", "platform", "nextguest")) and o.name not in NOLINE]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "eki_")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
EKI_FACE = {pn: bpy.data.materials["eki_%s_facemat" % pn] for pn in EKI}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
SHIN_PULL = V((2.5, 3.02, 0))                                # 引っぱられて、カウンターのふちへ
EKI_PLAT = V((1.5, -6.6, 0))                                 # ドアの外（ホーム）
EKI0 = V((2.05, 2.05, 0))                                    # カウンターの前（シンとレイのあいだを見る）
EKI_SIDE = V((0.9, 2.85, 0))                                # 最後：カウンターのはしで、コーヒーを持つ
TAG_CAM = V((1.25, 1.3, 1.42))                              # 最後の2ショットのカメラ
def rei_state(t):
    if t < OKYAKU - 0.6: pn = "tel"
    elif SHUDEN - 0.1 <= t < KAERE: pn = "sign"
    elif SHIHATSU - 0.1 <= t < KO + 0.3: pn = "card"
    else: pn = "idle"
    look = NY
    if NORI <= t < TAG: look = NY.lerp(flat(REI0, EKI0), 0.7 * ramp(t, NORI, 0.4)).normalized()
    if t >= TAG: look = NY.lerp(flat(REI0, EKI_SIDE), 0.25).normalized()
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    if SHU <= t < SHU + 2.6 or BOKU <= t < OKYAKU + 0.4: pn = "flail"
    else: pn = "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    pull = ramp(t, BOKU, 0.5) * (1 - ramp(t, SHUDEN + 0.9, 0.5))
    p = SHIN0.lerp(SHIN_PULL, pull)
    look = flat(SHIN0, REI0).lerp(NY, 0.6).normalized()
    if NORI <= t < TAG: look = flat(SHIN0, EKI0)
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def eki_state(t):
    if t < DOOR: return Matrix.Identity(4), "idle", False
    if t < NORI - 0.3:                                       # ホームに立っている（ドアの向こう）
        return Matrix.Translation(EKI_PLAT) @ rot_to(PY), "idle", True
    if t < TAG:
        look = flat(EKI0, SHIN0) if t < OKYAKU else flat(EKI0, REI0)
        if t < BOKU + 1.2: pn = "point"
        elif t >= KO + 0.3: pn = "hold"
        else: pn = "idle"
        sag = 0.04 * ramp(t, KAERE, 0.4)                         # 帰れない：少し肩を落とす
        return Matrix.Translation(EKI0 + V((0, 0, -sag))) @ rot_to(look), pn, True
    return Matrix.Translation(EKI_SIDE) @ rot_to(flat(EKI_SIDE, TAG_CAM).lerp(flat(EKI_SIDE, REI0), 0.25).normalized()), "hold", True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def eki_head(t): return head(eki_state(twos(t))[0], False)

def plane_at(o, p, n, w, h, up0=None):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))
def box_at(o, p, fwd, up=V((0, 0, 1))):
    fwd = fwd.normalized(); up = (up - fwd * fwd.dot(up)).normalized(); x = fwd.cross(up) * -1
    o.matrix_world = Matrix(((x.x, -fwd.x, up.x, p.x), (x.y, -fwd.y, up.y, p.y), (x.z, -fwd.z, up.z, p.z), (0, 0, 0, 1)))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
DOOR_CAM = lambda u: (V((1.5, -1.6, 1.5)).lerp(V((1.5, -2.6, 1.42)), u), V((1.5, -6.0, 1.15)), 24)
def EKI_POV(t):                                                               # 駅員の肩ごし：レイと、手元のカード／コーヒー
    rm = rei_state(twos(t))[0]; cp = rm @ V((0, 0.42, 1.22)); eh = eki_head(t)
    d = flat(eh, cp); sd = V((-d.y, d.x, 0))
    return eh + d * 0.5 + sd * 0.14 + V((0, 0, 0.0)), cp.lerp(rei_head(t), 0.45), 26
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < SHU:                                                                                      # 受話器を持つレイ（ゆっくり寄る）
        u = ramp(t, 0.0, SHU); c = CU(rei_head(t), NY, lerp(1.05, 0.8, u), 0.12, -0.03, 28); return c[0], c[1], c[2], "hook"
    if t < DOOR - 0.2:
        u = ramp(t, SHU2, 0.5); c = CU(shin_head(t), flat(SHIN0, REI0).lerp(NY, 0.6), lerp(0.85, 1.1, u), -0.12, -0.03, 28); return c[0], c[1], c[2], "shu"
    if t < NORI - 0.3:                                                                               # 入口：ドアがひらく → 外が駅
        c, l, ln = DOOR_CAM(ramp(t, DOOR - 0.2, NORI - 0.1 - DOOR)); return c, l, ln, "door"
    if t < BOKU:                                                                                     # 駅員：シンを指さす
        c = CU(eki_head(t), flat(EKI0, SHIN0), 0.95, 0.14, -0.05, 27); return c[0], c[1], c[2], "nori"
    if t < OKYAKU:
        c = CU(shin_head(t), flat(SHIN_PULL, EKI0), 0.9, -0.1, -0.03, 27); return c[0], c[1], c[2], "boku"
    if t < SHUDEN - 0.3:
        c = CU(rei_head(t), flat(REI0, EKI0), 0.8, 0.05, -0.04, 30); return c[0], c[1], c[2], "okyaku"
    if t < KAERE:
        c = EKI_POV(t); return c[0], c[1], c[2], "shuden"
    if t < SHIHATSU - 0.3:                                                                           # 駅員（帰れない）
        c = CU(eki_head(t), flat(EKI0, REI0), 0.85, -0.12, -0.04, 27); return c[0], c[1], c[2], "kaere"
    if t < ATTA:
        c = EKI_POV(t); return c[0], c[1], c[2], "shihatsu"
    if t < TASU:
        c = CU(eki_head(t), flat(EKI0, REI0), 0.75, 0.1, -0.1, 27); return c[0], c[1] + V((0, 0, -0.08)), c[2], "atta"
    if t < TAG:
        c = CU(shin_head(t), flat(SHIN0, REI0).lerp(NY, 0.6), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "tasu"
    if t < NEXT:                                                                                     # 最後：レイと、コーヒーを持つ駅員
        u = ramp(t, TAG, NEXT - TAG)
        return TAG_CAM.lerp(TAG_CAM + V((0, 0.15, -0.01)), u), V((1.24, 3.0, 1.34)), 31, "tagline"
    c, l, ln = DOOR_CAM(0.4 + 0.6 * ramp(t, NEXT, END - NEXT)); return c, l, ln, "next"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(SHUDEN + 0.9, 0.1), (KO - 0.25, 0.08)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((NORI + 0.8, 0.02, 0.35), (BOKU + 0.2, 0.025, 0.4), (SHUDEN + 0.9, 0.03, 0.45), (KO - 0.25, 0.025, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def door_open(t): return max(ramp(t, DOOR, 0.35) * (1 - ramp(t, NORI + 0.5, 0.5)), ramp(t, NEXT, 0.3))
RINGS = [(0.0, 0.5)]
def ringing(t): return any(a <= t < a + d for a, d in RINGS)
def flicker(t):
    if DOOR <= t < NORI + 0.3:
        k = int(t * 14); return 0.08 if k % 5 in (1, 3) or k % 7 == 0 else 0.5
    return 1.0

# ================================================================ 1コマ
def eki_face(t):
    tk = mouth("eki", t)
    if t < KAERE - 0.1: return ("creepytalk" if tk else "creepy") if talking("eki", t) else ("blink" if blink(t, 5) else "base")
    if t < KO: return ("tiredtalk" if tk else "tired")
    return ("warmtalk" if tk else "warm")
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    # 駅のホーム（ドアの外）：DOOR〜TAG
    PLAT.hide_render = not (DOOR - 0.3 <= t < TAG)
    plane_at(PLAT, V((1.5, -8.6, 1.35)), PY, 9.0, 4.5)
    # 次の客のシルエット：だんだん近づく
    NEXTO.hide_render = t < NEXT
    u = ramp(t, NEXT + 0.2, END - NEXT - 0.2)
    plane_at(NEXTO, V((1.5, lerp(-9.0, -6.3, u), 1.15)), PY, 1.6, 2.4)
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    if rpose == "tel":
        hp = rm @ V((-0.15, 0.06, 1.36)); box_at(HANDSET, hp, (rm.to_3x3() @ V((-1, 0.3, 0))).normalized(), (rm.to_3x3() @ V((0.0, 0.25, 1))).normalized())
    else:
        HANDSET.matrix_world = Matrix.Translation(TEL_P + V((0, 0, 0.11))) @ Matrix.Rotation(math.pi / 2, 4, "X")
    jit = V((0.004 * math.sin(t * 90), 0, 0.003 * abs(math.sin(t * 70)))) if ringing(t) else V((0, 0, 0))
    TELBASE.location = TEL_P + V((0, 0, 0.04)) + jit
    # 駅員
    em, epose, evis = eki_state(tc)
    for pn, r_ in EKI.items():
        on = pn == epose and evis; show(r_, on)
        if on: r_.matrix_world = em
    if evis: set_face(EKI_FACE[epose], A("face_eki_%s.png" % eki_face(t)))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    elif NORI <= t < SHUDEN: se = "shockc"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 掲示カード（24時間営業）／ホットコーヒー
    CARD.hide_render = True
    n = (rm.to_3x3() @ PY).normalized()
    if rpose == "sign":
        u = ramp(t, SHUDEN - 0.1, 0.3)
        plane_at(CARD, rm @ V((0, 0.45, lerp(1.1, 1.22, u))), n, 0.3, 0.21); CARD.hide_render = False
    CUP.hide_render = False
    if rpose == "card":
        u = ramp(t, SHIHATSU - 0.1, 0.3)
        CUP.matrix_world = Matrix.Translation(rm @ V((0, lerp(0.4, 0.46, u), 1.27)))
    elif epose == "hold" and evis:
        CUP.matrix_world = Matrix.Translation(em @ V((0, 0.36, 1.19)))
    else: CUP.hide_render = True
    for o in CUP.children: o.hide_render = CUP.hide_render
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    ep = em.to_translation(); BLOB_EKI.location = (ep.x, ep.y, 0.005); BLOB_EKI.hide_render = not evis
    if STAGE == "light":
        eerie = t < SHUDEN + 0.9
        fl = flicker(t)
        for o in CEIL: o.data.energy = 70 * (0.32 if eerie else 1.0) * (fl if fl < 1 else 1.0)
        for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * (0.35 if fl < 0.2 else 1.0)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.35, 0.55, 1.0) if eerie else (0.7, 0.85, 1.0)
        RIM.data.energy = 260 if eerie else 110
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(NORI + 0.8, 0.5), (BOKU + 0.2, 0.6), (SHUDEN + 0.9, 1.0), (KO - 0.25, 0.8), (DOOR, 0.3), (NEXT, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(NORI, BOKU + 1.0), (SHUDEN + 0.8, KAERE), (KO - 0.3, KO + 1.0)]
SPEED = [(NEXT, END)]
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
