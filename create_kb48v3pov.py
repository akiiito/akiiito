"""
create_kb48.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第48話「半分、お持ちします」（子泣き爺）
  python create_kb48.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  実験回：バトルUIなしの人情・共感／不思議（2026-12-31 ユーザー指示）。第47話の予告＝子泣き爺（みのを着た、小さなおじいさん／泣き声は、赤ちゃん／だっこすると、石の重さ）
  0秒目：泣く子をだっこしたシンが、ずしっと床にめりこむ（重さの表示 12kg）→ 1.6秒「だっこ2秒で／30kg!?」→ レイ「…シン君、それ、おじいさんです」
  → 「でも、はなれない！」（55kg）→ 子泣き爺「…50年ぶりの、だっこじゃ」→ シン「…じゃあ、もうちょっとだけ」（80kg・ひざまで）
  → レイが横に来て手をそえる「…半分、お持ちします」（40kg＋40kg）→ 泣きやんで 0.5kg（ふわっ）「かるっ！」→「…ええ、だっこじゃった」→ ちからの光がシンへ
  → レシート（赤：シン　ちからもちに（朝まで））→ シンが飲み物のケースを3つ、ひょい → レイ「…では、品出し、10ケースで」→ 答えのカード（子泣き爺）→ 決め台詞
  → §19 F1：ドアの外に、こしの曲がった小さなおばあさん（ふくろ）と、上からぱらぱら落ちる砂＝砂かけ婆。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb48_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB48v3pov" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb48_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB48
    LINES = [list(l) for l in KB48]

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

REI_POSES = {
    "idle": None,
    "drop": {"R": ((-0.12, 0.24, 1.02), (-0.05, 0.42, 0.82)), "L": ((0.12, 0.24, 1.02), (0.05, 0.42, 0.82))},       # 両手を、子泣き爺の下にそえる
    "bow": {"R": ((-0.16, 0.12, 1.1), (-0.04, 0.22, 0.95)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},         # 手を前で重ねる
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "carry": {"R": ((-0.2, 0.16, 1.14), (-0.08, 0.32, 1.02)), "L": ((0.2, 0.16, 1.14), (0.1, 0.32, 1.0))},   # だっこ
              "lift": {"R": ((-0.24, 0.06, 1.62), (-0.2, 0.1, 1.86)), "L": ((0.24, 0.06, 1.62), (0.2, 0.1, 1.86))}}    # ケースを頭の上に、ひょい
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]

def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
def emit_mat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (*col, 1); e_.inputs["Strength"].default_value = s
    nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); return m

def strip(nm, mat):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = nm; o.data.materials.append(mat); return o
def stretch(o, a, b, w=0.06, th=0.006):
    d = b - a; L = max(d.length, 1e-4)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((w, L, th, 1))


# ---- 子泣き爺：T.boy を小さく（0.55倍）。白い髪・茶色の着物。みの（わら色の円すい＋ぎざぎざのすそ）。顔は face_konaki_*
HS = 0.55
KONA_POSES = {"held": {"R": ((-0.2, 0.1, 1.2), (-0.22, 0.24, 1.04)), "L": ((0.2, 0.1, 1.2), (0.22, 0.24, 1.04))},          # だっこされて、手はだらり
              "cry": {"R": ((-0.22, 0.15, 1.35), (-0.12, 0.2, 1.56)), "L": ((0.22, 0.15, 1.35), (0.12, 0.2, 1.56))},       # こぶしを目に（大泣き）
              "float": {"R": ((-0.3, 0.05, 1.36), (-0.46, 0.1, 1.52)), "L": ((0.3, 0.05, 1.36), (0.46, 0.1, 1.52))}}      # ふわっ（両手をひろげる）
STRAW = ST.cmat("straw", (0.78, 0.64, 0.34), shade=(0.5, 0.38, 0.18))
KONA = {}
for pn, arms in KONA_POSES.items():
    r_ = T.boy("kona_" + pn, (0, 0, 0), hair=(0.93, 0.93, 0.9), face="konaki", arms=arms)[0]
    recolor(r_, {"blazer": (0.55, 0.36, 0.22), "pants": (0.42, 0.3, 0.2), "shirt": (0.9, 0.3, 0.25), "shoe": (0.35, 0.25, 0.16)}, hair_gloss=False)
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.25, radius2=0.13, depth=0.5, location=(0, -0.02, 1.13), end_fill_type="NOTHING"); o = bpy.context.object   # みの
    o.name = "kona_" + pn + "_mino"; o.data.materials.append(STRAW); o.parent = r_; o.modifiers.new("sol", "SOLIDIFY").thickness = 0.01
    for k in range(14):
        a = k * math.tau / 14
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.05, radius2=0.0, depth=0.16, location=(0.24 * math.cos(a), 0.24 * math.sin(a) - 0.02, 0.84), rotation=(math.pi, 0, 0)); o = bpy.context.object
        o.name = "kona_" + pn + "_fringe%d" % k; o.data.materials.append(STRAW); o.parent = r_
    KONA[pn] = r_

# ---- 飲み物のケース（3つ）・ちからの光・ずしっの床のひび
CASES = []
for k, col in enumerate(((0.2, 0.45, 0.85), (0.95, 0.75, 0.15), (0.85, 0.22, 0.2))):
    o = ST.bx("prop_case%d" % k, (0, 0, 0), (0.44, 0.32, 0.22), ST.cmat("casem%d" % k, col, shade=tuple(c * 0.6 for c in col)), 0.02); CASES.append(o)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.02); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
CRACK, _ = decal_plane("prop_crack", A("kb48_crack.png"))
AN.NO_LINE.add("prop_crack")
# ---- 次の客の予告（§19 F1）：ドアの外に、こしの曲がった小さなおばあさん（ふくろ）＋上からぱらぱら落ちる砂＝砂かけ婆。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.3, radius2=0.1, depth=0.8, location=(0, 0.08, 0.4), rotation=(math.radians(-18), 0, 0)); o = bpy.context.object; o.name = "sk_body"; o.data.materials.append(SILM); o.parent = SKEL   # こしの曲がった体
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.14, location=(0, -0.12, 0.86)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.07, location=(0, -0.04, 1.0)); o = bpy.context.object; o.name = "sk_bun"; o.data.materials.append(SILM); o.parent = SKEL     # まげ
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.11, location=(0.3, -0.12, 0.5)); o = bpy.context.object; o.name = "sk_pouch"; o.data.materials.append(SILM); o.parent = SKEL   # ふくろ
SANDM = emit_mat("sand", (0.95, 0.85, 0.6), 2.0)
SAND = []
for k in range(16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=3, radius=0.012); o = bpy.context.object; o.name = "prop_sand%d" % k; o.data.materials.append(SANDM); SAND.append(o)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.55, 0.6, 0.8), 1.2)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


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
CANDL = light("POINT", "candlelight", (0, 0, 1), 0, (1.0, 0.7, 0.35), LIGHT_RIG); CANDL.data.use_shadow = False; CANDL.data.shadow_soft_size = 0.2
DOORL = light("POINT", "doorlight", (1.5, -5.3, 2.2), 0, (0.8, 0.85, 1.0), LIGHT_RIG); DOORL.data.use_shadow = False
light("SUN", "key", (0, 0, 5), 3.0, (1.0, 1.0, 1.0), SHADE_RIG, rot=(math.radians(40), 0, math.radians(-30)))
if STAGE in ("model", "shade", "base", "tex"):
    for o in LIGHT_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.3, 0.3, 0.32, 1); BG.inputs["Strength"].default_value = 0.6
else:
    for o in SHADE_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

# v3：店内ルールの看板を、画像の色そのままで光る材質に（白く飛ばない）
PMAT = ST.etex("poster_v3", A("kb6_poster.png"), 0.85)
for _nm in ("poster", "poster2"):
    _o = bpy.data.objects.get(_nm)
    if _o: _o.data.materials.clear(); _o.data.materials.append(PMAT)
def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "kona_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_star", "prop_sand", "prop_crack"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "kona_")): return 0.0045
    if n.startswith(("prop_", "sk_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
KONA_FACE = {pn: bpy.data.materials["kona_%s_facemat" % pn] for pn in KONA}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SH_P = V((2.3, 2.1, 0))                                      # カウンターの前（客側）：泣く子をだっこしたシン（ドアのほうを向く）
REI_S = V((2.95, 1.72, 0))                                   # 「半分、お持ちします」：シンの横に来て、手をそえる
DOOR = V((2.3, -3.0, 0))
HSC = Matrix.Diagonal((HS, HS, HS, 1))
def sink(t):
    """めりこむ深さ（マイナス）：ずしっ ごとに深く → 半分で少しもどる → かるっ で0"""
    s = 0.26 * ramp(t, ZUSHI1, 0.1) + 0.18 * ramp(t, ZUSHI2, 0.1) + 0.14 * ramp(t, ZUSHI3, 0.1) + 0.14 * ramp(t, ZUSHI4, 0.12)
    s -= 0.36 * ramp(t, HALF, 0.3)
    s -= (s if t >= KARU else 0) * 1.0
    return -s
def shake_body(t):
    """だっこしている間の、ぷるぷる"""
    if t >= KARU: return 0.0
    a = 0.004 + 0.01 * ramp(t, ZUSHI3, 0.2) - 0.007 * ramp(t, HALF, 0.3)
    return a * math.sin(t * 61)
def shin_state(t):
    look = flat(SH_P, DOOR); p = SH_P.copy()
    pn = "carry" if t < KARU + 0.15 else ("lift" if t >= CHIKARA - 0.1 else "idle")
    hop = 0.12 * math.sin(math.pi * min(1, (t - KARU) / 0.35)) if KARU <= t < KARU + 0.35 else 0.0
    if CHIKARA - 0.1 <= t < CHIKARA + 0.3: hop = 0.05 * math.sin(math.pi * (t - CHIKARA + 0.1) / 0.4)
    m = Matrix.Translation(p + V((shake_body(t), 0, sink(t) + hop))) @ rot_to(look)
    return m, pn, True
def kona_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    sm = shin_state(t)[0]
    mt = mouth("kona", t) or mouth("baby", t)
    held = sm @ V((-0.18, 0.3, 0.6))                         # シンの胸の前（少し右）
    if t < KARU:
        p = held; pn = "cry" if (t < KONA1 - 0.05 or (SHIN2 <= t < KONA1)) else "held"; look = flat(SH_P, DOOR)
    else:
        u = ramp(t, KARU, 0.5); p = held.lerp(held + V((0, -0.05, 0.22)), u) + V((0, 0, 0.03 * math.sin(t * 2.5)))
        pn = "float"; look = flat(SH_P, DOOR)
    if t < KONA1 - 0.05: e = "crytalk" if mt else ("cry" if int(t * 6) % 2 else "crytalk")
    elif t < SHIN3 + 0.6: e = "sadtalk" if mt else "sad"
    elif t < KARU: e = "blink" if blink(t, 2) else "base"
    else: e = "happytalk" if mt else "happy"
    vis = t < TAG - 0.1
    return Matrix.Translation(p) @ rot_to(look) @ HSC, pn, vis, e
def rei_state(t):
    pn = "idle"; p = REI0; look = flat(REI0, SH_P)
    if t >= REI2 - 0.1:
        p = REI_S; look = flat(REI_S, kona_state(t)[0].translation)
        if t < KARU + 0.2: pn = "drop"
        if t >= OCHI - 0.1: look = flat(REI_S, V((2.6, -1.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def kona_head(t): return kona_state(twos(t))[0] @ V((0, 0, 1.58))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.42, 0.62, 1.15)), V((2.32, 2.1, 0.72)), 22)                       # 客側の正面：だっこしたシンの全身と、足もとのひび
HALF_CAM = (V((2.62, 0.45, 1.25)), V((2.55, 2.0, 0.95)), 22)                        # レイも入る（シンの横）
LIFT_CAM = (V((2.6, -1.5, 2.5)), V((2.6, 2.0, 2.5)), 24)                         # ケースを頭の上に＋レイ（全身を画面の下半分に：上のレシートにかけない）
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def kcu(t, d=0.72, lens=32):
    h = kona_head(t); return h + V((0.06, -d, 0.02)), h + V((0, 0, -0.06)), lens
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < ZUSHI1 + 0.02:   # v3：0秒目は、泣く子をだっこしたシンの顔の寄り
        h = shin_head(t); return h + V((0.08, -0.8, -0.12)), h + V((0.1, 0, -0.22)), 28, "open"
    if t < 1.3:             # v3：ずしっ → 足もとの寄り（床にめりこむ・ひび）
        f_ = shin_state(twos(t))[0].translation; return V((f_.x + 0.2, f_.y - 1.3, 0.55)), V((f_.x, f_.y, 0.42)), 24, "open"
    if t < REI1 - 0.1:
        u = ramp(t, 0.0, REI1); c = OPEN_CAM
        return c[0] + V((0, 0.12 * u, -0.03 * u)), c[1], c[2], "open"
    if t < REI1 + 0.9: return kcu(t) + ("reveal",)                                        # 正体：しわくちゃのおじいさんが大泣き
    if t < SHIN2 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, -0.02)), h + V((0, 0, -0.06)), 26, "rei1"
    if t < KONA1 - 0.1: return OPEN_CAM + ("shin2",)
    if t < SHIN3 - 0.1: return kcu(t, 0.66) + ("kona1",)
    if t < REI2 - 0.1:
        h = shin_head(t); return h + V((0.32, -0.78, 0.02)), h + V((0.02, 0, -0.08)), 28, "shin3"
    if REI2 - 0.1 <= t < KARU - 0.05:   # v3 POV（2027-01-02 本人指示）：レイの肩ごし、手をそえる瞬間のレジの手元
        h = rei_head(t); k = kona_head(t); d_ = (h - k); d_.z = 0; d_ = d_.normalized()
        sd = V((-d_.y, d_.x, 0)); return h + d_ * 0.3 + sd * 0.32 + V((0, 0, -0.3)), k + V((0, 0, 0.08)), 28, "half"
    if t < KONA2 - 0.1: return HALF_CAM + (("half" if t < KARU - 0.05 else "karu"),)
    if t < RECEIPT - 0.1: return kcu(t, 0.75) + ("kona2",)
    if t < CHIKARA - 0.1: return HALF_CAM + ("receipt",)
    if t < OCHI - 0.05: return LIFT_CAM + ("lift",)
    if t < TAG - 0.1: return LIFT_CAM + ("ochi",)                                       # オチ：ケース3つのシン＋レイ（レシートの下）
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.3, -1.2, -0.12)) * lerp(1.0, 0.92, u), h + V((0.2, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(ZUSHI1, 0.014, 0.35), (ZUSHI2, 0.016, 0.35), (ZUSHI3, 0.02, 0.4), (ZUSHI4, 0.024, 0.45), (KARU, 0.006, 0.3), (CHIKARA, 0.01, 0.3)]
HITS = [(a_, g_ * 2.5, d_) for a_, g_, d_ in HITS]   # v3：揺れを強く
SNAP = [a_ for a_, g_, d_ in HITS if g_ >= 0.02]
STOPS = SNAP
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
def place(t):
    tc = twos(t)
    for a_ in STOPS:
        if a_ <= t < a_ + 0.125: tc = twos(a_)                                             # v3：衝突の瞬間、3コマ止める
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    lens = lens * (1 + max([0.2 * max(0.0, 1 - (t - a_) / 0.25) for a_ in SNAP if t >= a_] + [0.0]))   # v3：スナップズーム
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t):
        e = ("talk" if mouth("rei", t) else "base") if REI2 <= t < KARU else ("coldtalk" if mouth("rei", t) else "cold")
    elif KARU + 0.3 <= tc < RECEIPT: e = "smile"                                          # ほんの少し、ほほえむ
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if SHIN3 - 0.1 <= tc < REI2: se = "smiletalk" if mouth("shin", t) else "smile"           # …じゃあ、もうちょっとだけ
    elif tc < KARU: se = "shock" if mouth("shin", t) else "shockc"
    elif tc < KARU + 0.9: se = "shock" if mouth("shin", t) else "smile"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else ("smile" if tc >= CHIKARA else "base")
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 子泣き爺
    km, kpose, kvis, ke = kona_state(tc)
    for pn, r_ in KONA.items():
        on = pn == kpose and kvis; show(r_, on)
        if on: r_.matrix_world = km
    set_face(KONA_FACE[kpose], A("face_konaki_%s.png" % ke))
    # 床のひび：ずしっ ごとに大きく（かるっ のあとも残る）
    cs = 0.7 * ramp(tc, ZUSHI1, 0.1) + 0.25 * ramp(tc, ZUSHI2, 0.1) + 0.3 * ramp(tc, ZUSHI3, 0.1) + 0.35 * ramp(tc, ZUSHI4, 0.1)
    CRACK.hide_render = cs < 0.01 or t >= NEXT - 0.05
    CRACK.location = (SH_P.x, SH_P.y, 0.004); CRACK.scale = (max(cs, 0.01),) * 3
    # ちからの光：子泣き爺の手 → シンの胸へ
    for k, o in enumerate(STARS):
        u = ramp(tc, GIFT + 0.06 * k, 0.5)
        on = GIFT + 0.06 * k <= tc < GIFT + 0.9 + 0.06 * k
        o.hide_render = not on
        if on:
            a = km @ V((0, 0.2, 1.1)); b = sm @ V((0, 0.12, 1.2))
            o.location = a.lerp(b, u) + V((0.06 * math.cos(k * 1.7 + tc * 9), 0, 0.06 * math.sin(k * 1.3 + tc * 9)))
    # 飲み物のケース：ひょい（頭の上に3つ）
    for k, o in enumerate(CASES):
        on = CHIKARA - 0.1 <= tc < NEXT - 0.05
        hide_tree(o, not on)
        if on:
            o.location = sm @ V((0, 0.08, 1.98 + 0.235 * k)); o.rotation_euler = sm.to_euler()
    # 次の客：こしの曲がった、小さなおばあさん（ふくろ）＋上から砂
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    sp = V((1.5, -5.4 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0))
    SKEL.matrix_world = Matrix.Translation(sp) @ Matrix.Rotation(math.radians(-20), 4, "Z") @ Matrix.Diagonal((1.25, 1.25, 1.25, 1))
    for k, o in enumerate(SAND):
        o.hide_render = not nb
        if nb:
            u = ((t - NEXT) * 0.9 + k * 0.137) % 1.0
            o.location = sp + V((-0.5 + 0.07 * k, 0.3 + 0.05 * (k % 3), 2.6 - 2.5 * u))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.005); BLOB_SHIN.hide_render = not svis or sink(tc) < -0.01
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        for o in CEIL: o.data.color = (0.72, 0.95, 0.93); o.data.energy = 62            # v3：青緑の店内
        CANDL.data.energy = 55; CANDL.data.color = (1.0, 0.66, 0.35); CANDL.location = V((1.5, 2.9, 1.9))   # v3：暖色のレジ
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("open", "reveal", "shin2") else ((0.8, 0.7, 1.0) if shot in ("kona1",) else (1.0, 0.82, 0.55))
        RIM.data.energy =  1.3 * 200 if shot in ("open", "reveal", "kona1", "kona2") else 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(ZUSHI1, 0.6), (ZUSHI2, 0.6), (ZUSHI3, 0.6), (ZUSHI4, 0.7), (KARU, 0.4), (GIFT, 0.4), (CHIKARA, 0.5), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, REI1), (KONA1, SHIN3), (TAG, NEXT)]
SPEED = [(ZUSHI1, ZUSHI1 + 0.5), (ZUSHI4, ZUSHI4 + 0.5), (NEXT, END)]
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

