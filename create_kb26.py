"""
create_kb26.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第26話「シフトに、入ってません」（ぬらりひょん）
  python create_kb26.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型F 日常の異常。第25話の予告＝ターボババアが自動ドアをぶちぬいて来店「のり弁！急いでんだよ！」→ レイ「…温めません。どうぞ」
  → ババア「レジに、知らないじいさん、いるよ」→ 1コマ目からレジの奥にいた、ぬらりひょん「…いらっしゃいませ」
  → 「わしが、店長じゃ」（技：いつの間にか店長）→「お茶、もらうよ」（技：勝手にお茶）→ PINCH
  → レイ「シフト表を、ご確認ください」（接客技⑪）×3 → K.O. →「ぬらり」とすべって帰る → レシート（次回シフト 3:00〜 ぬらりひょん）
  → 決め台詞（レイのうしろに、またいる）→ §19 F1：閉まったドアの外の夜空を、白い布がひらひら飛ぶ。小物に文字は入れない。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb26_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB26" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb26_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB26
    LINES = [list(l) for l in KB26]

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
def hide_parts(r_, prefixes):
    for o in list(r_.children):
        if o.name.startswith(prefixes): o.hide_render = True; o.name = "hidden_" + o.name

REI_POSES = {
    "idle": None,
    "give": {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))},    # のり弁を差し出す
    "clip": {"R": ((-0.2, 0.16, 1.12), (-0.08, 0.3, 1.24)), "L": ((0.2, 0.16, 1.12), (0.08, 0.3, 1.24))},   # シフト表（文字なしのボード）を胸の前に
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

# ---- ターボババア（第21話のモデル）：白髪のおだんご・むらさきのカーディガン・白いスニーカー
BC = {"hair": (0.86, 0.86, 0.9), "skin": (0.96, 0.86, 0.8), "blazer": (0.46, 0.24, 0.52), "shirt": (0.92, 0.88, 0.78),
      "skirt": (0.3, 0.24, 0.22), "ribbon": (0.46, 0.24, 0.52), "sock": (0.85, 0.82, 0.78), "shoe": (0.97, 0.97, 0.97)}
BABA_S = 0.88
BABA_POSES = {"idle": {"R": ((-0.2, 0.06, 1.0), (-0.14, -0.02, 0.86)), "L": ((0.2, 0.06, 1.0), (0.14, -0.02, 0.86))},
              "run": {"R": ((-0.18, 0.22, 1.05), (-0.15, 0.36, 1.2)), "L": ((0.19, -0.18, 1.02), (0.17, -0.3, 0.86))},
              "hold": {"R": ((-0.17, 0.2, 1.08), (-0.06, 0.3, 1.12)), "L": ((0.17, 0.2, 1.08), (0.06, 0.3, 1.12))},
              "point": {"R": ((-0.2, 0.25, 1.33), (-0.22, 0.52, 1.45)), "L": ((0.17, 0.2, 1.08), (0.06, 0.3, 1.12))}}   # 右手でレジの奥を指さす
HAIRM_B = ST.cmat("babahairbun", (0.86, 0.86, 0.9), shade=(0.6, 0.6, 0.68), gloss=0.4)
BABA = {}
for pn, arms in BABA_POSES.items():
    nm = "baba_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=BC["hair"], face="baba", ponytail=False, arms=arms); recolor(r_, BC)
    hide_parts(r_, (nm + "_side", nm + "_bang"))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0, -0.07, 1.62)); o = bpy.context.object
    o.name = nm + "_bun"; o.data.materials.append(HAIRM_B); o.parent = r_; bpy.ops.object.shade_smooth()
    BABA[pn] = r_

# ---- ぬらりひょん（新キャラ）：長くつき出た、はげ頭・白い眉と口ひげ（顔の絵）・こげ茶の羽織・灰色のはかま・湯のみ
NC = {"blazer": (0.34, 0.25, 0.17), "pants": (0.42, 0.42, 0.46), "shirt": (0.85, 0.82, 0.72), "shoe": (0.15, 0.12, 0.1), "skin": (0.98, 0.86, 0.76)}
NURA_POSES = {"idle": {"R": ((-0.19, 0.08, 1.12), (-0.08, 0.16, 0.98)), "L": ((0.19, 0.08, 1.12), (0.08, 0.16, 0.98))},   # おなかの前で手を組む
              "tea": {"R": ((-0.2, 0.12, 1.12), (-0.06, 0.24, 1.2)), "L": ((0.19, 0.12, 1.1), (0.05, 0.24, 1.15))},     # 湯のみを胸の前に
              "sip": {"R": ((-0.22, 0.14, 1.2), (-0.04, 0.2, 1.47)), "L": ((0.2, 0.14, 1.15), (0.04, 0.2, 1.4))}}       # すする
CUP_AT = {"idle": None, "tea": V((0.0, 0.27, 1.2)), "sip": V((0.0, 0.2, 1.5))}
NURA_S = 0.93
NSKIN = None
NURAM = {}
for pn, arms in NURA_POSES.items():
    nm = "nura_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.9, 0.9, 0.9), face="nura", arms=arms); recolor(r_, NC)
    hide_parts(r_, (nm + "_hair", nm + "_tuft", nm + "_bang"))
    sk = bpy.data.materials[nm + "_skin"]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=0.13, location=(0, -0.06, 1.69)); o = bpy.context.object
    o.name = nm + "_dome"; o.scale = (0.92, 1.18, 1.3); o.data.materials.append(sk); o.parent = r_; bpy.ops.object.shade_smooth()   # 長い頭
    for sd in (-1, 1):                                                             # 耳の上の白い毛
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0.115 * sd, -0.03, 1.58)); o = bpy.context.object
        o.name = nm + "_side"; o.scale = (0.7, 1.1, 1.0); o.data.materials.append(HAIRM_B); o.parent = r_; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.2, radius2=0.15, depth=0.5, location=(0, 0, 0.7), end_fill_type="NOTHING")  # はかま
    o = bpy.context.object; o.name = nm + "_hakama"; o.scale = (1.0, 0.85, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_pants"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    if CUP_AT[pn] is not None:                                                     # 湯のみ（緑・文字なし）
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.036, depth=0.075, location=tuple(CUP_AT[pn])); o = bpy.context.object
        o.name = nm + "_cup"; o.data.materials.append(ST.cmat("yunomi", (0.36, 0.5, 0.36), shade=(0.2, 0.3, 0.22), gloss=0.5)); o.parent = r_
        if pn == "sip": o.rotation_euler = (math.radians(-40), 0, 0)
        bpy.ops.object.shade_smooth()
    NURAM[pn] = r_

# ---- 小道具：のり弁（箱だけ・文字なし）・シフト表のボード（文字なし）・走ったあとの帯
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
BOX = ST.bx("prop_bento", (0, 0, 0), (0.2, 0.15, 0.05), ST.cmat("bentobox", (0.1, 0.1, 0.11), gloss=0.4), 0.008)
LIDM = ST.cmat("bentolid", (0.92, 0.9, 0.82), shade=(0.7, 0.68, 0.6))
bpy.ops.mesh.primitive_plane_add(size=1); LID = bpy.context.object; LID.name = "prop_bentolid"; LID.parent = BOX
LID.location = (0, 0, 0.027); LID.scale = (0.19, 0.14, 1); LID.data.materials.append(LIDM)
BOARD = ST.bx("prop_board", (0, 0, 0), (0.26, 0.02, 0.34), ST.cmat("boardm", (0.55, 0.4, 0.25), shade=(0.35, 0.25, 0.15)), 0.006)
PAPER = ST.bx("prop_paper", (0, 0, 0), (0.22, 0.004, 0.28), ST.cmat("paperm", (0.97, 0.97, 0.95)), 0.0)
STREAK, _ = decal_plane("streak", A("kb21_streak.png"))

# ---- 次の客の影（§19 F1）：夜空を、ひらひら飛ぶ長い白い布（目は黒い2本線）
CLOTH = bpy.data.materials.new("cloth_m"); CLOTH.use_nodes = True; nt = CLOTH.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (0.92, 0.94, 1.0, 1); e_.inputs["Strength"].default_value = 1.6
nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0])
NSEG = 18
SEGS = []
for k in range(NSEG):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = "ittan_seg%d" % k
    o.scale = (0.24, 0.01, 0.4 * (1.0 if k < NSEG - 3 else 0.8 - 0.15 * (k - NSEG + 3))); o.data.materials.append(CLOTH); o.visible_shadow = False
    SEGS.append(o)
EYEM = ST.cmat("ittaneye", (0.02, 0.02, 0.03))
EYES = []
for k in range(2):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = "ittan_eye%d" % k
    o.scale = (0.05, 0.015, 0.012); o.data.materials.append(EYEM); o.visible_shadow = False; EYES.append(o)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, -9.6, 1.3), rotation=(math.radians(90), 0, 0)); BACKLIT = bpy.context.object; BACKLIT.name = "backlit"
BACKLIT.scale = (4.2, 3.2, 1); em = bpy.data.materials.new("backlit_m"); em.use_nodes = True; nt = em.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (0.2, 0.25, 0.45, 1); e_.inputs["Strength"].default_value = 0.35
nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); BACKLIT.data.materials.append(em); BACKLIT.visible_shadow = False
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "ittan"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False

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
BLOB_REI, BLOB_SHIN, BLOB_BABA, BLOB_NURA = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_baba", 0.42), blob("blob_nura", 0.45)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "baba_", "nura_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "streak", "ittan"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "baba_", "nura_")): return 0.0045
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
BABA_FACE = {pn: bpy.data.materials["baba_%s_facemat" % pn] for pn in BABA}
NURA_FACE = {pn: bpy.data.materials["nura_%s_facemat" % pn] for pn in NURAM}

# ================================================================ 位置と動き
NY, PY, PX = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_PUSH = V((2.1, 3.38, 0))                                 # 「わしが店長じゃ」で横（シンの側）へ押し出される
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
NURA0 = V((0.5, 3.55, 0))                                    # レジ1の左の奥（1コマ目からいる。レジの画面にかくれない所）
BABA0 = V((1.9, 1.95, 0))                                    # カウンターの前
BABA_IN = V((1.55, -2.6, 0))
BABA_OUT = V((1.5, -6.0, 0))
NURA_DOOR = V((1.5, -5.6, 0))
GLIDE = (TEN + 0.7, TEN + 1.3)                               # すべるように、レイのレジへ
def baba_M(p, look, lean=0.0):
    return Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(-lean, 4, "X") @ Matrix.Scale(BABA_S, 4)
def baba_state(t):
    if t < 0.55:                                             # ぶちぬいて来店 → 急ブレーキ
        u = 1 - (1 - min(1.0, t / 0.55)) ** 3
        return baba_M(BABA_IN.lerp(BABA0, u), PY, math.radians(22 * (1 - u * 0.6))), "run", True
    ex = DARE - 0.1
    if t < ex:
        pn = "idle"
        if NORI + 0.9 <= t: pn = "hold"
        if SHIRA - 0.1 <= t < IRA + 0.8: pn = "point"
        look = flat(BABA0, REI0)
        if SHIRA - 0.1 <= t: look = flat(BABA0, NURA0)
        return baba_M(BABA0, look), pn, True
    if t < ex + 0.6:
        u = ramp(t, ex, 0.6); return baba_M(BABA0.lerp(BABA_OUT, u), NY, math.radians(25)), "run", True
    return Matrix.Identity(4), "idle", False
def nura_pos(t):
    if t < GLIDE[0]: return NURA0
    if t < GLIDE[1]: return NURA0.lerp(REI0, ease((t - GLIDE[0]) / (GLIDE[1] - GLIDE[0])))
    if t < NURA: return REI0
    if t < NURA + 1.8:                                       # 歩かずに、すべって出ていく（カウンターもすりぬける）
        u = ramp(t, NURA, 1.8)
        return REI0.lerp(NURA_DOOR, u)
    if t >= TAG - 0.05: return NURA_TAG
    return NURA0
NURA_TAG = V((1.88, 3.95, 0))                                 # 決め台詞：レイのすぐうしろ（レジの画面のあいだ）
def nura_state(t):
    """(行列, ポーズ, 見えるか, うしろへの傾き)"""
    p = nura_pos(t); pn = "idle"; look = NY; lean = 0.0; vis = True
    if t < IRA - 0.3: pn = "tea" if int(t * 0.7) % 3 != 2 else "sip"           # 1コマ目から、お茶を持って立っている
    elif t < TEN: pn = "tea"; look = NY
    elif t < CHA: pn = "idle"; look = NY.lerp(flat(p, BABA0), 0.3).normalized()
    elif t < SHIFT: pn = "sip" if (CHA + 1.0 <= t < CHA + 2.2) else "tea"; look = NY
    elif t < NURA:
        pn = "tea"; look = flat(p, REI_PUSH).lerp(NY, 0.5).normalized()
        for h in (HIT1, HIT2, HIT3):
            if h <= t < h + 0.45: lean = max(lean, 18 * (1 - (t - h) / 0.45))
        if t >= KO - 0.1: lean = 6 + 5 * math.sin(t * 6); pn = "idle"
    elif t < NURA + 1.8: pn = "idle"; look = flat(REI0, KAP_DUMMY)                # 前を向いたまま、横すべり
    else:
        vis = t >= TAG - 0.05; pn = "sip" if int((t - TAG) * 0.9) % 2 == 1 else "tea"; look = NY
    m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Translation(V((0, 0, 0.9))) @ Matrix.Rotation(math.radians(lean), 4, "X") @ Matrix.Translation(V((0, 0, -0.9))) @ Matrix.Scale(NURA_S, 4)
    return m, pn, vis
KAP_DUMMY = V((0.0, 3.25, 0))                                # 横すべり中に向く方向（店の奥＝横向き）
def rei_pos(t):
    if t < GLIDE[0]: return REI0
    if t < KO + 0.4: return REI0.lerp(REI_PUSH, ease((t - GLIDE[0]) / 0.4))
    if t < KO + 1.2: return REI_PUSH.lerp(REI0, ease((t - KO - 0.4) / 0.8))
    return REI0
def rei_state(t):
    p = rei_pos(t); pn = "idle"; look = flat(REI0, BABA0)
    if NORI - 0.1 <= t < NORI + 1.0: pn = "give"
    if GLIDE[0] <= t < KO + 0.4: look = flat(p, nura_pos(t))
    if SHIFT - 0.1 <= t < KO + 0.4: pn = "clip"
    if t >= NURA: look = flat(REI0, BABA0)
    if t >= TAG: look = NY
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_look(t):
    look = flat(SHIN0, BABA0)
    if IRA <= t < NURA + 1.0: look = flat(SHIN0, nura_pos(t))
    if KAO - 0.2 <= t < CHA: look = flat(SHIN0, BABA0).lerp(flat(SHIN0, nura_pos(t)), 0.35).normalized()   # 首をかしげて、客の方
    if t >= TAG: look = flat(SHIN0, REI0).lerp(NY, 0.5).normalized()
    return look
def shin_state(t):
    fl = (DARE - 0.2 <= t < DARE + 1.4) or (SANJI <= t < SANJI + 1.3)
    pn = "flail" if fl else "idle"
    hop = 0.05 * abs(math.sin(10 * t)) if fl else 0.0
    look = shin_look(t)
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def nura_face(t, pn):
    if KO - 0.1 <= t < NURA: return "dizzy"
    if any(h <= t < h + 0.6 for h in (HIT1, HIT2, HIT3)): return "shocktalk" if mouth("nura", t) else "shock"
    if pn == "sip": return "sip"
    if talking("nura", t): return ("smiletalk" if mouth("nura", t) else "smile") if t < SHIFT else ("talk" if mouth("nura", t) else "base")
    if TEN <= t < SHIFT or t >= TAG: return "smile"
    return "blink" if blink(t, 5) else "base"
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def baba_head(t): return head(baba_state(twos(t))[0], 1.44)
def nura_head(t): return head(nura_state(twos(t))[0], 1.6)

def plane_at(o, p, n, w, h, up0=None):
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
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
OPEN_CAM = (V((1.35, -1.6, 1.55)), V((1.95, 3.4, 1.05)), 22)                     # 入口の近くから：走りこむババア・奥にレジ（ぬらりひょん）
WIDE_CAM = (V((3.3, 0.55, 2.15)), V((1.7, 2.9, 1.0)), 22)                       # ななめ上
CUST_CAM = (V((1.85, 1.2, 1.45)), V((1.9, 3.6, 1.2)), 24)                       # 客側から：レジのうしろ全体
NEXT_CAM = (V((1.5, -3.0, 1.3)), V((1.5, -6.6, 1.75)), 24)                      # 閉まったドアの外の夜空
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NORI - 0.1: return OPEN_CAM + ("open",)
    if t < WAKA - 0.1:
        c = CU(rei_head(t), flat(REI0, BABA0), 1.2, -0.3, -0.04, 22); return c[0], c[1] + V((-0.42, 0, -0.06)), c[2], "nori"
    if t < SHIRA - 0.1:
        c = CU(baba_head(t), PY, 0.9, 0.08, 0.02, 28); return c[0], c[1], c[2], "waka"
    if t < IRA - 0.1:
        h = baba_head(t); return h + V((0.5, -0.95, 0.28)), head(nura_state(t)[0], 1.42), 30, "shira"
    if t < DARE - 0.1:
        c = CU(nura_head(t), NY, 1.0, 0.05, -0.04, 28); return c[0], c[1] + V((0, 0, -0.08)), c[2], "ira"
    if t < TEN - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, 0.08, -0.03, 28); return c[0], c[1], c[2], "dare"
    if t < KAO - 0.1: return WIDE_CAM + ("ten",)
    if t < CHA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, BABA0), 0.95, -0.12, -0.03, 28); return c[0], c[1], c[2], "kao"
    if t < SHIFT - 0.1:
        c = CU(nura_head(t), NY, 0.85, 0.0, -0.04, 28); return c[0], c[1] + V((0, 0, -0.06)), c[2], "cha"
    if t < HIT1 - 0.05:
        c = CU(rei_head(t), flat(REI_PUSH, REI0).lerp(NY, 0.6), 1.0, 0.0, -0.04, 28); return c[0], c[1] + V((0, 0, -0.08)), c[2], "shift"
    if t < NURA - 0.1:
        c = CU(nura_head(t), flat(REI0, REI_PUSH).lerp(NY, 0.6), 0.95, 0.0, 0.1, 28); return c[0], c[1] + V((0, 0, -0.06)), c[2], "hits"
    if t < KAE - 0.1: return WIDE_CAM + ("nura",)
    if t < RECEIPT - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, 0.08, -0.03, 28); return c[0], c[1], c[2], "kae"
    if t < TAG - 0.1: return CUST_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); c = CU(rei_head(t), NY, lerp(1.3, 1.15, u), 0.08, -0.05, 24)
        return c[0], c[1] + V((0.14, 0, -0.06)), c[2], "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(0.5, 0.02, 0.4), (GLIDE[1], 0.015, 0.3), (CHA + 1.3, 0.012, 0.3), (HIT1, 0.012, 0.25), (HIT2, 0.012, 0.25), (HIT3, 0.015, 0.3), (KO, 0.02, 0.4)]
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
    for k, (o, p0, d) in enumerate(DOORS):                                     # 自動ドア：ババアの出入り・ぬらりひょんが出ていく時
        op = max(ramp(tc, -0.2, 0.2) * (1 - ramp(tc, 1.0, 0.5)), ramp(tc, DARE - 0.3, 0.2) * (1 - ramp(tc, DARE + 0.8, 0.5)),
                 ramp(tc, NURA + 0.9, 0.3) * (1 - ramp(tc, NURA + 2.2, 0.5)))
        if tc >= NEXT: op = 0.0
        o.location = p0 + V((0.85 * d * op, 0, 1.15))
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail" or (IRA <= t < DARE): se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    bm, bpose, bvis = baba_state(tc)
    bvis = bvis and t < NEXT - 0.05
    for pn, r_ in BABA.items():
        on = pn == bpose and bvis; show(r_, on)
        if on: r_.matrix_world = bm
    if talking("baba", t): be = ("grintalk" if WAKA <= t < WAKA + 0.8 else "talk") if mouth("baba", t) else ("grin" if WAKA <= t < WAKA + 0.8 else "base")
    else: be = "blink" if blink(t, 4) else "base"
    set_face(BABA_FACE[bpose], A("face_baba_%s.png" % be))
    nm, npose, nvis = nura_state(tc)
    nvis = nvis and t < NEXT - 0.05
    for pn, r_ in NURAM.items():
        on = pn == npose and nvis; show(r_, on)
        if on: r_.matrix_world = nm
    set_face(NURA_FACE[npose], A("face_nura_%s.png" % nura_face(t, npose)))
    # のり弁：レイの手 → ババアの手 → 一緒に帰る
    bento_on = NORI - 0.1 <= tc and bvis
    for o in [BOX, LID]: o.hide_render = not bento_on
    if bento_on:
        if tc < NORI + 0.9: BOX.matrix_world = rm @ Matrix.Translation(V((0, 0.46, 1.27)))
        elif bpose in ("hold", "point"): BOX.matrix_world = bm @ Matrix.Translation(V((0, 0.33, 1.12)))
        else: BOX.matrix_world = bm @ Matrix.Translation(V((0.1, 0.3, 1.05)))
    # シフト表のボード（文字なし。文字は画面のカードで出す）
    board_on = SHIFT - 0.1 <= tc < KO + 0.4
    for o in (BOARD, PAPER): o.hide_render = not board_on
    if board_on:
        BOARD.matrix_world = rm @ Matrix.Translation(V((0, 0.33, 1.3))) @ Matrix.Rotation(math.radians(-15), 4, "X")
        PAPER.matrix_world = BOARD.matrix_world @ Matrix.Translation(V((0, 0.013, -0.01)))
    # 走ったあとの帯
    STREAK.hide_render = True
    if bvis and bpose == "run":
        p = bm.to_translation(); tg = (bm.to_3x3() @ PY); tg.z = 0; tg = tg.normalized()
        n = V((0, 0, 1)).cross(tg) * -1
        if n.dot(cp - p) < 0: n = -n
        x = V((0, 0, 1)).cross(n)
        if x.dot(tg) < 0: n = -n
        plane_at(STREAK, p - tg * 0.9 + V((0, 0, 0.7)), n, 1.8, 0.9); STREAK.hide_render = False
    # 次の客の影：白い布が、夜空を右から左へ、ひらひら
    nb = t >= NEXT - 0.05
    u = ramp(t, NEXT + 0.1, END - NEXT - 0.3)
    hx = lerp(3.6, -0.8, u)
    for k, o in enumerate(SEGS):
        o.hide_render = not nb
        x = hx + 0.23 * k; ph = k * 0.55 - t * 9.0
        z = 1.85 + 0.13 * math.sin(ph) + 0.12 * math.sin(t * 2.1)
        dz = 0.13 * 0.55 * math.cos(ph) / 0.19
        o.location = (x, -7.4, z); o.rotation_euler = (0, -math.atan(dz), 0)
    for k, o in enumerate(EYES):
        o.hide_render = not nb
        o.location = (hx - 0.02 + 0.09 * (k - 0.5) * 0 + (0.0 if k == 0 else 0.0), -7.41, SEGS[0].location.z + (0.06 if k == 0 else -0.02))
        o.location = (hx + (-0.04 if k == 0 else 0.04), -7.42, SEGS[0].location.z + 0.05)
        o.rotation_euler = (0, math.radians(-12 if k == 0 else 12), 0)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_SHIN.location = (SHIN0.x, SHIN0.y, 0.004)
    BLOB_BABA.location = (bm.translation.x, bm.translation.y, 0.005); BLOB_BABA.hide_render = not bvis
    BLOB_NURA.location = (nm.translation.x, nm.translation.y, 0.006); BLOB_NURA.hide_render = not nvis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        BACKLIT.hide_render = not nb
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.7, 0.9, 1.0); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.5, 0.6), (TEN - 0.2, 0.5), (GLIDE[1], 0.5), (CHA + 1.3, 0.5), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.8)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(IRA, IRA + 1.4), (TAG, NEXT)]
SPEED = [(0.0, 0.6), (DARE - 0.1, DARE + 0.5), (NURA, NURA + 1.8), (NEXT, END)]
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
