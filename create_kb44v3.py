"""
create_kb44v3.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第44話 v3「舌は、商品では、ございません」（提灯お化けの再来店）
  python create_kb44v3.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  2026-12-31 ドミール指示：長編 第9話（火が消えそう→新しい明かりを売る）と別の話。火・明かり・ろうそく・火気厳禁は出さない。元の create_kb44.py はそのまま
  0秒目：ひとつ目のちょうちんの長い舌が、レジのスキャナーに当たって「ピッ」→ 1.6秒「舌が、商品として読まれる!?」
  → レイ「…舌が、読まれてます」→「…しまえない。長すぎて」（ピッ、ピッ）→ シン「また、ピッて！」→「…じゃあ、ぜんぶ、買う」（目が赤く光る）
  → 技：べろべろスキャン・じゃばら伸び → PINCH → レイ「…舌は、商品では、ございません」（接客技㉙）→ とりけし・とりけし（連打）・しゅるっ → K.O.
  → 「…はずかしい」→ レシート（赤：取消 41回（ぜんぶ、舌））→ おじぎで舌がぺろん → ピッ → レイ「…42点目、です」→ 答えのカード → 決め台詞
  → §19 F1：ドアの外に、長い髪・くちばし・3本の尾びれの影（アマビエ。元の第44話と同じ）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb44v3_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB44V3" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb44v3_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB44V3
    LINES = [list(l) for l in KB44V3]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},
    "drop": {"R": ((-0.14, 0.32, 1.32), (-0.04, 0.56, 1.3)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},      # 右手：豆腐の取り替え・ぴっ
    "up": {"R": ((-0.14, 0.3, 1.45), (-0.04, 0.52, 1.6)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},          # 右手を上に：ちょうちんの上へ、LEDのろうそくを入れる
    "press": {"R": ((-0.14, 0.28, 1.2), (-0.06, 0.5, 1.07)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},        # 右手で取消キーを押す（v3）
    "bow": {"R": ((-0.16, 0.12, 1.1), (-0.04, 0.22, 0.95)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},         # 手を前で重ねる
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))},      # 口に手（指で！？）
              "offer": {"R": ((-0.2, 0.25, 1.22), (-0.12, 0.5, 1.2))}}                                               # 右手で、豆腐のかどをつまむ（味見）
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


# ---- 提灯お化け：宙に浮かぶ紙のちょうちん（体の型を使わない軽い作り）。紙は光る材質（中の火の強さで明るさが変わる）。顔は前に貼る板 face_chochin_*
bpy.ops.object.empty_add(location=(0, 0, 0)); CHO = bpy.context.object; CHO.name = "cho_root"
PAPERM = emit_mat("cho_paper", (1.0, 0.55, 0.22), 1.0)
PAPER_E = [n for n in PAPERM.node_tree.nodes if n.type == "EMISSION"][0]
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.3, location=(0, 0, 0)); o = bpy.context.object; o.name = "cho_body"
o.scale = (1, 1, 1.25); o.data.materials.append(PAPERM); o.parent = CHO; bpy.ops.object.shade_smooth(); CHO_BODY = o
RIBM = ST.cmat("cho_rib", (0.12, 0.06, 0.05), shade=(0.05, 0.02, 0.02))
for k, z in enumerate((-0.27, -0.14, 0.0, 0.14, 0.27)):
    r = 0.3 * math.sqrt(max(0.0, 1 - (z / 0.375) ** 2)) + 0.003
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.007, major_segments=40, minor_segments=6, location=(0, 0, z)); o = bpy.context.object
    o.name = "cho_rib%d" % k; o.data.materials.append(RIBM); o.parent = CHO
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.16, depth=0.06, location=(0, 0, -0.39)); o = bpy.context.object; o.name = "cho_capb"; o.data.materials.append(RIBM); o.parent = CHO
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.16, depth=0.06, location=(0, 0, 0.39)); CAPT = bpy.context.object; CAPT.name = "cho_capt"; CAPT.data.materials.append(RIBM); CAPT.parent = CHO   # ぱかっ で上にあく
FACEM, FACE_TEX = T.decal_mat("cho_face_m", A("face_chochin_base.png")); AN.set_spec(FACEM, flat=True)
bpy.ops.mesh.primitive_plane_add(size=1); CFACE = bpy.context.object; CFACE.name = "cho_face"; CFACE.data.materials.append(FACEM); CFACE.visible_shadow = False
FACE_M = Matrix(((-0.5, 0, 0, 0), (0, 0, 1.0, 0.302), (0, 0.62, 0, 0.02), (0, 0, 0, 1)))   # 板の右→-X・上→+Z・表→+Y（ちょうちんの前）
CHOL = bpy.data.lights.new("cho_light", "POINT"); CHOL.color = (1.0, 0.6, 0.3); CHOL.shadow_soft_size = 0.2; CHOL.use_shadow = False
o = bpy.data.objects.new("cho_light", CHOL); bpy.context.collection.objects.link(o); CHOLO = o


# ---- スキャナー（カウンターの手前のふち・ちょうちんの口の真下）・取消キー（赤いボタン。文字は入れない）・ちょうちん舌・きらきら
SCAN_P = V((1.62, 2.43, 1.012))
SCANM = ST.cmat("scanm", (0.16, 0.17, 0.2), shade=(0.08, 0.08, 0.1))
SCAN = ST.bx("prop_scan", (SCAN_P.x, SCAN_P.y, 1.012 - 0.002), (0.26, 0.17, 0.03), SCANM, 0.006)
SCANGM = emit_mat("scanglass", (1.0, 0.12, 0.1), 0.6)
bpy.ops.mesh.primitive_plane_add(size=1, location=(SCAN_P.x, SCAN_P.y, 1.0262)); SCANG = bpy.context.object; SCANG.name = "prop_scanglass"
SCANG.scale = (0.2, 0.12, 1); SCANG.data.materials.append(SCANGM)
KEYM = emit_mat("cancelkey", (1.0, 0.18, 0.15), 0.4)
KEYB = ST.bx("prop_key", (1.4, 2.48, 1.025), (0.07, 0.07, 0.03), KEYM, 0.004)
TONGM = ST.cmat("tongm", (0.92, 0.3, 0.38), shade=(0.7, 0.15, 0.22))
TONGUE = strip("prop_tongue", TONGM)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- 次の客の予告（§19 F1）：ドアの外に、長い髪・くちばし・3本の尾びれの影（アマビエ）。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.26, radius2=0.14, depth=0.8, location=(0, 0, 0.65)); o = bpy.context.object; o.name = "sk_body"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.15, location=(0, 0, 1.18)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(SILM); o.parent = SKEL
o = ST.bx("sk_hair", (0, -0.08, 0.85), (0.36, 0.1, 0.85), SILM, 0.04); o.parent = SKEL                                   # 長い髪
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.05, radius2=0.0, depth=0.16, location=(0, 0.18, 1.15), rotation=(math.radians(-90), 0, 0)); o = bpy.context.object
o.name = "sk_beak"; o.data.materials.append(SILM); o.parent = SKEL                                                              # くちばし
for k, (x, rz) in enumerate(((-0.22, 0.5), (0.0, 0.0), (0.22, -0.5))):                                                           # 3本の尾びれ
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.12, radius2=0.0, depth=0.35, location=(x, 0, 0.12), rotation=(0, math.pi + rz, 0)); o = bpy.context.object
    o.name = "sk_fin%d" % k; o.scale = (1, 0.25, 1); o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.75, 0.85, 0.95), 5.0)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "cho_"))]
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

def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "cho_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_star", "prop_scanglass", "cho_body", "cho_face", "cho_light"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "cho_")): return 0.0045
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



# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.34, 2.98, 0))                                   # 取消キー：カウンターのふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
F_C = V((1.62, 2.12, 1.42))                                  # レジの前に浮かぶ（ちょうちんのまん中）。口の真下にスキャナー
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb44v3 と同じ）
PI_T = list(LICK) + list(LICK2) + [KAIRIKI + 0.12 + 0.09 * k for k in range(7)] + [OCHI_PI]   # ピッ（スキャナーが赤く光る）
def glow(t):
    """紙の明るさ（中の灯り。火の話はしない＝いつも同じくらい）"""
    if UAA <= t < LED: return 1.3 + 0.25 * math.sin(t * 11)
    return 1.0 + 0.08 * math.sin(t * 3.1)
def bow_amt(t): return ramp(t, TANJOU, 0.35) * (1 - ramp(t, TAG - 0.6, 0.4))
def stretch_amt(t): return ramp(t, HODEN + 0.1, 0.3) * (1 - ramp(t, LED - 0.2, 0.35))
def cho_state(t):
    """(行列, 見えるか, 顔)"""
    m_ = mouth("cho", t)
    sc_ = UAA - 0.05 <= t < D1 + 0.4 or HODEN - 0.1 <= t < D2 + 0.5
    if sc_: e = "scarytalk" if m_ else "scary"
    elif TANJOU <= t: e = "happytalk" if m_ else ("blink" if blink(t, 5) else "happy")
    elif HIT3 <= t < TANJOU: e = "weaktalk" if m_ else "weak"          # はずかしい
    elif LED <= t < HIT3: e = "shock"
    elif IPPON - 0.05 <= t < UAA: e = "weaktalk" if m_ else "weak"     # しまえない（こまり顔）
    elif blink(t, 5): e = "blink"
    else: e = "talk" if m_ else "base"
    s = stretch_amt(t)
    p = F_C + V((0.015 * math.sin(t * 1.7), 0, 0.03 * math.sin(t * 2.3) - 0.18 * s - 0.1 * bow_amt(t)))
    sway = 0.04 * math.sin(t * 1.9) + (0.12 * math.sin(t * 9) if sc_ else 0.0)
    look = flat(p, REI0)
    vis = t < TAG - 0.1
    m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(sway, 4, "Y") @ Matrix.Rotation(math.radians(-16) * bow_amt(t), 4, "X")
    return m @ Matrix.Diagonal((1 + 0.15 * s, 1 + 0.15 * s, 1 + 0.75 * s, 1)), vis, e
def press(t):   # 取消キーを押す（手が下がる）
    d = 0.0
    if HIT1 <= t < HIT1 + 0.2: d = math.sin((t - HIT1) / 0.2 * math.pi)
    if HIT2 <= t < HIT3 - 0.05: d = abs(math.sin((t - HIT2) * 26))
    return 0.05 * d
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C); p = REI0
    if D1 <= t < D1 + 0.7 or D2 <= t < LED - 0.1: pn = "stagger"
    if HIT1 - 0.6 <= t < HIT3 + 0.3:
        pn = "press"; p = REI0.lerp(REI_D, ramp(t, HIT1 - 0.6, 0.4)) + V((0, 0, -press(t)))
    elif HIT3 + 0.3 <= t < KO + 0.6: p = REI_D.lerp(REI0, ramp(t, HIT3 + 0.3, 0.5))
    if KO + 0.6 <= t < TAG: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    p = SHIN0.copy(); look = flat(SHIN0, F_C)
    cv = OCHI_PI - 0.05 <= t < OCHI_PI + 0.7
    fl = (ISSAI - 0.05 <= t < UAA - 0.05) or (SHIN2 - 0.1 <= t < SHIN2 + 1.0) or (D1 <= t < SHIN2 - 0.1) or (D2 <= t < LED - 0.1)
    pn = "cover" if cv else ("flail" if fl else "idle")
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def cho_c(t): return cho_state(twos(t))[0] @ V((0, 0, 0))
def tongue_end(t, cm):
    """舌の先（None＝しまっている）。いつもはスキャナーの上（ぺろっ→ピッ）"""
    out_ = 0.25 <= t < HIT3 + 0.25 or TANJOU + 0.25 <= t < TAG - 0.1
    if not out_: return None
    a = cm @ V((0, 0.31, -0.13))
    sp = SCAN_P + V((0, 0, 0.03))
    bump = sum(max(0.0, 1 - abs(t - (p_ - 0.08)) / 0.12) for p_ in PI_T)          # ピッの直前に、ぺろっと持ち上げて当てる
    e = sp + V((0, 0, 0.09 * (1 - min(1.0, bump)))) + V((0.02 * math.sin(t * 5), 0, 0))
    if t < 0.55: e = a.lerp(e, ramp(t, 0.25, 0.25))                                    # 0秒目：口から、べろん
    if TANJOU + 0.25 <= t:                                                               # おじぎで、ぺろん（口の前から、スキャナーの手前へ）
        a = cm @ V((0, 0.36, -0.18)); e = a.lerp(sp + V((0, 0.05, 0.09 * (1 - min(1.0, bump)))), ramp(t, TANJOU + 0.25, 0.4))
    if D1 - 0.25 <= t < D1 + 0.45:                                                       # べろべろスキャン：最後にレイへ、びしっ
        u = ramp(t, D1 - 0.25, 0.25) * (1 - ramp(t, D1 + 0.1, 0.3)); e = e.lerp(rei_head(t) + V((0, 0, -0.2)), u)
    if HIT3 <= t: e = e.lerp(a, ramp(t, HIT3, 0.22))                                   # しゅるっ（しまう）
    return a, e

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.67, 3.05, 1.42)), V((1.62, 2.12, 1.38)), 22)                       # レイの目の高さ：宙に浮かぶ、ひとつ目のちょうちん（火がゆれる）
SIDE_CAM = (V((1.2, 1.1, 1.5)), V((1.62, 3.0, 1.4)), 20)                            # 肩ごしに：火の粉がレイへ
TONG_CAM = (V((0.45, 2.7, 1.55)), V((1.62, 2.68, 1.42)), 21)                          # 横から：長い舌がしなって、レイへ
HIT_CAM = (V((1.95, 3.15, 1.85)), V((1.45, 2.35, 1.08)), 22)                          # レジの中から：レイの手（取消キー）・スキャナー・舌・ちょうちんの顔
KAI_CAM = (V((1.3, 3.75, 1.7)), V((1.62, 2.2, 1.2)), 22)                             # レイの肩ごし：舌がスキャナーを、べろべろ → レイへ
HOD_CAM = (V((1.3, 3.75, 1.7)), V((1.62, 2.2, 1.25)), 20)                            # レイの肩ごし：ちょうちんが、たてにのびる
REC_CAM = (V((0.75, 0.75, 1.45)), V((2.0, 3.2, 1.4)), 22)                           # 客側から：明るいちょうちんのうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:   # ゆっくり寄る（緩）：ちょうちんの顔と、舌の先のスキャナー
        u = ramp(t, 0.0, 2.3); c, l, lens = OPEN_CAM
        return c + V((0.0, -0.2, 0.0)) * u, l + V((0, 0, -0.12)), lens + 3 * u, "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.6, 0.0)), h + V((0, 0, -0.05)), 22, "nanbon"
    if t < ISSAI - 0.1:   # ちょうちんの顔のアップ（舌がスキャナーまで、とどいている）
        c = cho_c(t); return c + V((0.08, 1.0, -0.05)), c + V((0, 0, -0.2)), 26, "ippon"
    if t < UAA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "issai"
    if t < KAIRIKI - 0.1:   # 急に寄る（目が赤く光る）
        c = cho_c(t); d = lerp(1.0, 0.7, ramp(t, UAA - 0.1, 0.25)); return c + V((0.04, d, 0.03)), c, 26, "uaa"
    if t < SHIN2 - 0.1: return KAI_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 0.9, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1: return HOD_CAM + ("hoden",)
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.6, -0.02)), h + V((0, 0, -0.1)), 22, "led"
    if t < HIT3 + 0.35: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1:   # はずかしい顔のアップ
        c = cho_c(t); return c + V((0.08, 0.6, 0.02)), c, 22, "ko"
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < OCHI - 0.05:   # おじぎ（顔の前から）：舌がぺろん → スキャナーにピッ
        return V((1.67, 2.95, 1.38)), V((1.62, 2.12, 1.12)), 24, "bow"
    if t < TAG - 0.1:   # レイ「…42点目、です」（淡々）
        h = rei_head(t); u = ramp(t, OCHI, 1.8); return h + V((0.03, lerp(-0.62, -0.52, u), -0.02)), h + V((0, 0, -0.06)), 24, "ochi"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(UAA, 0.01, 0.4), (D1, 0.026, 0.6), (D2, 0.02, 0.5), (HIT1, 0.004, 0.2), (HIT2, 0.004, 0.2), (HIT3, 0.006, 0.3), (KO, 0.014, 0.4), (OCHI_PI, 0.004, 0.2)]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    if KAIRIKI <= t < D1: s += 0.006
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose in ("flail", "cover"): se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 提灯お化け
    cm, cvis, ce = cho_state(tc)
    CHO.matrix_world = cm
    for o in CHO.children_recursive:
        if o.type == "MESH": o.hide_render = not cvis
    g = glow(tc)
    pm = CHO_BODY.active_material
    em = [n for n in pm.node_tree.nodes if "Strength" in n.inputs]
    if not em: print("PAPER NODES", pm.name, [(n.type, [i.name for i in n.inputs]) for n in pm.node_tree.nodes]); raise SystemExit
    em[0].inputs["Strength"].default_value = g
    em[0].inputs[0].default_value = (1.0, 0.25, 0.08, 1) if UAA <= tc < LED else (1.0, 0.55, 0.22, 1)
    CFACE.matrix_world = cm @ FACE_M; CFACE.hide_render = not cvis
    set_face(CFACE.active_material, A("face_chochin_%s.png" % ce))
    CHOLO.location = cm @ V((0, 0.0, 0.0)) + V((0, 0.35, 0)); CHOL.energy = (18 * g) if cvis else 0
    CHOL.color = (1.0, 0.6, 0.3)
    # 舌：口から、スキャナーへ
    te = tongue_end(tc, cm) if cvis else None
    TONGUE.hide_render = te is None
    if te: stretch(TONGUE, te[0], te[1] + V((0, 0, 0.0001)), w=0.13, th=0.05)
    # スキャナー：ピッで赤く光る／取消キー：押すと光る
    pi_ = max([max(0.0, 1 - (tc - p_) / 0.18) for p_ in PI_T if tc >= p_] + [0.0])
    for n in SCANG.active_material.node_tree.nodes:
        if "Strength" in n.inputs: n.inputs["Strength"].default_value = 0.6 + 7.0 * pi_
    kp = 1.0 if (HIT1 <= tc < HIT1 + 0.2 or (HIT2 <= tc < HIT3 - 0.05 and int((tc - HIT2) * 16) % 2 == 0)) else 0.0
    for n in KEYB.active_material.node_tree.nodes:
        if "Strength" in n.inputs: n.inputs["Strength"].default_value = 0.4 + 5.0 * kp
    cc = cm @ V((0, 0.2, 0))
    # きらっ：K.O. で、ちょうちんのまわりに光の粒
    for k, o in enumerate(STARS):
        on = KO <= tc < ATTAKA + 0.8 and cvis
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - KO) * 3; o.location = cm @ V((0.42 * math.cos(a), 0.1, 0.3 * math.sin(a)))
    # 次の客：長い髪・くちばし・尾びれの影
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.6 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0))) @ Matrix.Rotation(math.radians(25), 4, "Z")
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        CANDL.data.energy = 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("open", "ippon") else ((1.0, 0.45, 0.3) if shot in ("uaa", "kairiki", "hoden") else ((1.0, 0.82, 0.55) if shot in ("hits", "ko", "receipt", "bow", "ochi", "tagline") else (0.75, 0.85, 1.0)))
        RIM.data.energy = 200 if shot in ("open", "ippon", "uaa", "ko") else 140                     # 顔のアップは、ふちの光を強く（③）
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.55, 0.4), (UAA, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.6), (KO, 0.7), (OCHI_PI, 0.5), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, NANBON), (OCHI, TAG), (TAG, NEXT)]
SPEED = [(KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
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
