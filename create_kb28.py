"""
create_kb28.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第28話「傘袋を、ご利用ください」（からかさお化け）
  python create_kb28.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項・感情の柱 L0。第27話の予告＝からかさお化け。雨の夜、ひとつ目・長い舌・一本足の傘がぴょんぴょん来店
  → レイ「濡れた傘は、傘袋へ」→「いやだね〜」→ 技：ぺろり（舌でレイのほお）・びしょびしょ回転（水しぶき）→ PINCH
  → レイ「傘袋を、ご利用ください」（接客技⑬）×3 → K.O. → 傘立てにさす → レシート（お忘れ物：傘 1本（一本足））
  → シン「傘立ての傘、増えてない？」→ 決め台詞：傘立てのビニール傘7本が、いっせいにひとつ目をひらく（§19 C6）
  → §19 F1：閉まった自動ドアの外を、灰色の大きな壁がふさぐ。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb28_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB28" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb28_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB28
    LINES = [list(l) for l in KB28]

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
    "bag": {"R": ((-0.2, 0.24, 1.28), (-0.1, 0.46, 1.45)), "L": ((0.2, 0.24, 1.28), (0.1, 0.46, 1.45))},       # 傘袋を、上からかぶせる
    "hold": {"R": ((-0.2, 0.2, 1.1), (-0.08, 0.36, 1.05)), "L": ((0.2, 0.12, 1.08), (0.14, 0.2, 0.92))},       # 傘袋の傘を持つ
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

# ---- からかさお化け：紫の和傘（かさ）・ひとつ目・長い赤い舌・一本足・げた。ローカル原点＝足もと、+Y が前
KASA_S = 1.0
CANM = ST.cmat("kasacanopy", (0.56, 0.24, 0.5), shade=(0.32, 0.12, 0.3), gloss=0.2)
RIBM = ST.cmat("kasarib", (0.35, 0.22, 0.14), shade=(0.2, 0.12, 0.08))
LEGM = ST.cmat("kasaleg", (0.62, 0.45, 0.28), shade=(0.4, 0.28, 0.16))
TONGM = ST.cmat("kasatongue", (0.9, 0.25, 0.3), shade=(0.6, 0.12, 0.18), gloss=0.5)
bpy.ops.object.empty_add(location=(0, 0, 0)); KASA = bpy.context.object; KASA.name = "kasa_root"
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.5, radius2=0.03, depth=0.5, location=(0, 0, 1.12)); CAN = bpy.context.object
CAN.name = "kasa_canopy"; CAN.data.materials.append(CANM); CAN.parent = KASA
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.03, depth=0.12, location=(0, 0, 1.42)); o = bpy.context.object
o.name = "kasa_tip"; o.data.materials.append(RIBM); o.parent = KASA
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.03, depth=0.86, location=(0, 0, 0.47)); o = bpy.context.object
o.name = "kasa_leg"; o.data.materials.append(LEGM); o.parent = KASA
GETA = ST.bx("kasa_geta", (0, 0.02, 0.03), (0.13, 0.24, 0.04), RIBM); GETA.parent = KASA
for dy in (-0.06, 0.08):
    o = ST.bx("kasa_geta_ha", (0, dy, 0.005), (0.12, 0.03, 0.03), RIBM); o.parent = KASA
TONG = ST.bx("kasa_tongue", (0, 0, 0), (1, 1, 1), TONGM, 0.0)              # 舌（毎コマ、のばす）
KEYE, _ = decal_plane("kasa_eyedecal", A("kasa_eye_base.png"))
KEYE_MAT = KEYE.data.materials[0]
# 傘袋（すきとおった長い袋）
BAGM = bpy.data.materials.new("kasabag"); BAGM.use_nodes = True; _nt = BAGM.node_tree   # すきとおったビニール：透明＋うすい水色
for _n in list(_nt.nodes):
    if _n.type != "OUTPUT_MATERIAL": _nt.nodes.remove(_n)
_tr = _nt.nodes.new("ShaderNodeBsdfTransparent"); _em = _nt.nodes.new("ShaderNodeEmission")
_em.inputs[0].default_value = (0.8, 0.92, 1.0, 1); _em.inputs["Strength"].default_value = 1.0
_lw = _nt.nodes.new("ShaderNodeLayerWeight"); _lw.inputs["Blend"].default_value = 0.35
_mr = _nt.nodes.new("ShaderNodeMath"); _mr.operation = "MULTIPLY_ADD"; _mr.inputs[1].default_value = 0.55; _mr.inputs[2].default_value = 0.12
_nt.links.new(_lw.outputs["Facing"], _mr.inputs[0])
_mx = _nt.nodes.new("ShaderNodeMixShader"); _nt.links.new(_mr.outputs[0], _mx.inputs[0])
_nt.links.new(_tr.outputs[0], _mx.inputs[1]); _nt.links.new(_em.outputs[0], _mx.inputs[2])
_nt.links.new(_mx.outputs[0], _nt.nodes["Material Output"].inputs[0])
for _a, _v in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
    try: setattr(BAGM, _a, _v)
    except Exception: pass
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=1.0, location=(0, 0, 0)); BAG = bpy.context.object
BAG.name = "prop_bag"; BAG.data.materials.append(BAGM); BAG.visible_shadow = False
# しずく・水しぶき
DROPM = emit_mat("dropm", (0.55, 0.75, 1.0), 1.2)
DROPS = []
rnd = random.Random(28)
for k in range(18):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.018, location=(0, 0, 0)); o = bpy.context.object
    o.name = "drop%d" % k; o.data.materials.append(DROPM); o.visible_shadow = False
    DROPS.append((o, rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 1.3), rnd.uniform(0, 1)))
# タオル（レイの頭に）
TOWEL = ST.bx("prop_towel", (0, 0, 0), (0.34, 0.3, 0.04), ST.cmat("towelm", (0.96, 0.96, 0.92), shade=(0.75, 0.75, 0.72)), 0.01)
# ---- 入口の傘立てと、ビニール傘7本（決め台詞で、いっせいにひとつ目をひらく）
STAND_P = V((0.45, -3.95, 0))
STM = ST.cmat("standm", (0.25, 0.27, 0.3), shade=(0.14, 0.15, 0.17), gloss=0.3)
ST.bx("stand_base", tuple(STAND_P + V((0, 0, 0.03))), (0.62, 0.3, 0.06), STM)
ST.bx("stand_rail", tuple(STAND_P + V((0, 0, 0.42))), (0.62, 0.3, 0.03), STM)
for sx in (-1, 1):
    for sy in (-1, 1): ST.bx("stand_post", tuple(STAND_P + V((0.3 * sx, 0.14 * sy, 0.22))), (0.025, 0.025, 0.44), STM)
VINM = ST.cmat("vinyl", (0.86, 0.9, 0.94), shade=(0.62, 0.66, 0.72), gloss=0.6)
HANM = ST.cmat("vinhandle", (0.95, 0.95, 0.95), shade=(0.7, 0.7, 0.7))
UMBS = []
for k in range(7):
    x = -0.26 + 0.087 * k; y = 0.05 * ((k % 2) * 2 - 1)
    tilt = math.radians(rnd.uniform(-7, 7))
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.055, radius2=0.012, depth=0.62, location=(0, 0, 0)); o = bpy.context.object
    o.name = "umb%d" % k; o.data.materials.append(VINM); o.rotation_euler = (math.radians(180) + tilt * 0.5, tilt, 0)
    o.location = STAND_P + V((x, y, 0.4))
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.012, depth=0.2, location=tuple(STAND_P + V((x, y, 0.8)))); h = bpy.context.object
    h.name = "umbh%d" % k; h.data.materials.append(HANM)
    ed, _ = decal_plane("umbeye%d" % k, A("kasa_eye_blink.png"))
    UMBS.append((o, ed, STAND_P + V((x, y + 0.06, 0.48 + 0.05 * (k % 3))), rnd.uniform(0, 0.6)))
# ---- 次の客の影（§19 F1）：自動ドアの外を、灰色の大きな壁がふさぐ（小さい目が2つ）
WALL = ST.bx("nuri_wall", (0, 0, 0), (2.9, 0.5, 2.7), ST.cmat("nurim", (0.5, 0.5, 0.47), shade=(0.3, 0.3, 0.28)), 0.02)
WEYES = []
for k in range(2):
    e, _ = decal_plane("nuri_eye%d" % k, A("kasa_eye_base.png")); WEYES.append(e)
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "kasa", "drop", "umb", "nuri", "stand"))]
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
BLOB_REI, BLOB_SHIN, BLOB_KASA = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_kasa", 0.3)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "kasa_eyedecal", "umbeye", "nuri_eye", "drop", "prop_bag"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "kasa", "umb", "stand", "nuri")): return 0.004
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
REI_ST = V((1.0, -3.4, 0))                                   # 傘立ての前（傘をさしてから、決め台詞まで）
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
KASA_IN = V((1.45, -4.3, 0)); KASA_MID = V((1.5, -1.0, 0)); KASA_C = V((1.6, 1.2, 0))     # 入口 → カウンターの前
CTR_Z = 1.01                                                 # カウンターの上の高さ
KASA_CTR = V((1.6, 2.5, CTR_Z))                              # カウンターの上（レイの前）
FACE_CAM = V((0.3, 1.5, 0))                                  # 傘袋のあと：カメラの方を向く（目が見えるように）
def hopz(t, f=2.6, h=0.22): return h * abs(math.sin(math.pi * f * t))
def kasa_state(t):
    """(行列, 見えるか, かさの開き 0〜1, 回転, 傘袋の状態)"""
    look = PY; open_ = 0.55; spin = 0.0; bag = None; tilt = 0.0
    if t < IRA:                                                          # ぴょんぴょん入ってくる
        u = min(1.0, t / IRA); p = KASA_IN.lerp(KASA_MID, u) + PZ * hopz(t); look = flat(KASA_IN, KASA_C)
    elif t < PERO - 0.1:                                                 # レイのアップの間に、カウンターの前まで
        u = ramp(t, IRA, PERO - 0.1 - IRA); p = KASA_MID.lerp(KASA_C, u) + PZ * hopz(t); look = flat(KASA_MID, KASA_C).lerp(flat(KASA_C, REI0), u).normalized()
    elif t < NAME - 0.4:
        p = KASA_C + PZ * (hopz(t, 1.2, 0.06)); look = flat(KASA_C, REI0)
    elif t < NAME + 1.6:                                                 # カウンターにとび乗る → ぺろり
        u = ramp(t, NAME - 0.4, 0.4); p = KASA_C.lerp(KASA_CTR, u) + PZ * (0.35 * math.sin(math.pi * u)); look = flat(KASA_CTR, REI0)
    elif t < KURU:                                                       # とびおりる
        u = ramp(t, NAME + 1.6, 0.4); p = KASA_CTR.lerp(KASA_C, u) + PZ * (0.3 * math.sin(math.pi * u)); look = flat(KASA_C, REI0)
    elif t < GORIYO + 1.0:                                               # 傘を開いて、くるくる回る
        p = KASA_C + PZ * 0.05 * abs(math.sin(t * 8)); look = flat(KASA_C, REI0)
        open_ = lerp(0.55, 0.8, ramp(t, KURU, 0.3)) * (1 - 0.45 * ramp(t, GORIYO - 0.2, 0.6))
        spin = (t - KURU) * 14.0 * (1 - ramp(t, GORIYO - 0.4, 0.8))
    elif t < HIT1:                                                       # ふらふら、カウンターへ
        u = ramp(t, GORIYO + 1.0, 0.45); p = KASA_C.lerp(KASA_CTR, u) + PZ * (0.3 * math.sin(math.pi * u)); look = flat(KASA_CTR, REI0)
    elif t < WASURE + 0.3:                                               # 傘袋
        p = KASA_CTR.copy(); look = flat(KASA_CTR, FACE_CAM)
        open_ = 0.55 if t < HIT2 else lerp(0.55, 0.15, ramp(t, HIT2, 0.25))
        bag = 1 if t < HIT2 else (2 if t < HIT3 else 3)
        if t >= KO: tilt = 22 * ramp(t, KO, 0.35)                         # 袋のまま、くたっと横にかたむく
        if t >= WASURE - 0.1:                                            # レイの手で、傘立てへ
            rm = rei_state(t)[0]; p = rm @ V((0.05, 0.35, 0.35)); tilt = 0.0
            if t >= WASURE + 0.1: p = STAND_P + V((0.3, 0.0, 0.08)); look = PY
    else:
        p = STAND_P + V((0.3, 0.0, 0.08)); look = PY; open_ = 0.15; bag = 3
    m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Rotation(spin, 4, "Z")
    vis = t < NEXT - 0.05
    return m, vis, open_, bag
def rei_state(t):
    pn = "idle"; p = REI0; look = flat(REI0, KASA_C)
    if HIT1 - 0.5 <= t < KO + 0.4: pn = "bag"; look = flat(REI0, KASA_CTR)
    if WASURE - 0.1 <= t < RECEIPT - 0.1:                                 # 傘立てにさす
        p = REI_ST; look = flat(REI_ST, STAND_P); pn = "hold" if t < WASURE + 0.4 else "idle"
    if t >= RECEIPT - 0.1: p = REI_ST; look = PY.lerp(PX, 0.15).normalized()    # 傘立ての前で、タオル
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_look(t):
    if t < FUETE - 0.2: return flat(SHIN0, KASA_C)
    return flat(SHIN0, REI_ST)
def shin_state(t):
    fl = (IRI - 0.1 <= t < IRI + 1.6) or (NAMERA - 0.1 <= t < NAMERA + 1.5)
    pn = "flail" if fl else "idle"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(shin_look(t)), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def kasa_eye_p(t): return kasa_state(twos(t))[0] @ V((0, 0.36, 1.05))
def kasa_eye_kind(t):
    if KO - 0.1 <= t < HAITTA: return "dizzy"
    if any(h <= t < h + 0.5 for h in (HIT1, HIT2, HIT3)): return "shock"
    if IYA - 0.2 <= t < GORIYO: return "smug"
    if t >= HAITTA: return "blink" if blink(t, 2) else "base"
    return "blink" if blink(t, 2) else "base"
def tongue_len(t):
    if PERO <= t < PERO + 1.3: return 0.2 + 0.4 * math.sin(math.pi * min(1, (t - PERO) / 1.3))
    if NAME <= t < NAME + 1.2: return 0.15 + 0.3 * math.sin(math.pi * min(1, (t - NAME) / 1.2))
    if KURU <= t < GORIYO: return 0.25
    if t >= HIT2: return 0.0
    return 0.14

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
OPEN_CAM = (V((2.3, 2.0, 1.4)), V((1.4, -3.0, 0.9)), 26)                     # レジの前から入口へ：ぴょんぴょん来る傘
NAME_CAM = (V((-0.5, 2.25, 1.85)), V((1.6, 2.95, 1.6)), 24)                      # 横から：カウンターの上の傘の舌が、レイへ
KURU_CAM = (V((2.9, 2.75, 2.45)), V((1.6, 1.15, 0.85)), 24)                       # ななめ上：くるくる回る
HITS_CAM = (V((0.25, 1.55, 1.95)), V((1.55, 2.6, 1.8)), 24)                     # 傘袋：カウンターの上の傘（上の袋まで入る）
WAS_CAM = (V((0.15, -4.65, 1.45)), V((0.95, -3.35, 1.0)), 24)                   # 傘立てにさすレイ
REC_CAM = (V((2.0, -1.4, 0.95)), V((0.8, -3.7, 1.7)), 24)                       # 店の中から：タオルのレイと傘立て
NEXT_CAM = (V((1.5, -3.0, 1.3)), V((1.5, -6.4, 1.35)), 24)                      # 閉まった自動ドアの外
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < IRA - 0.1: return OPEN_CAM + ("open",)
    if t < PERO - 0.1:
        c = CU(rei_head(t), flat(REI0, KASA_C), 1.1, 0.1, -0.03, 26); return c[0], c[1], c[2], "ira"
    if t < FUKURO - 0.1:
        e = kasa_eye_p(t); d = flat(KASA_C, REI0); return e + d * 0.85 + V((0.1, 0, 0.05)), e + V((0, 0, -0.2)), 24, "pero"
    if t < IYA - 0.1:
        c = CU(rei_head(t), flat(REI0, KASA_C), 1.0, -0.08, -0.03, 28); return c[0], c[1], c[2], "fukuro"
    if t < NAME - 0.1:
        e = kasa_eye_p(t); d = flat(KASA_C, REI0); return e + d * 0.75 + V((-0.12, 0, 0.04)), e + V((0, 0, -0.12)), 26, "iya"
    if t < NAMERA - 0.1: return NAME_CAM + ("name",)
    if t < KURU - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "namera"
    if t < GORIYO - 0.1: return KURU_CAM + ("kuru",)
    if t < HIT1 - 0.6:
        c = CU(rei_head(t), flat(REI0, KASA_C), 1.0, 0.0, -0.02, 28); return c[0], c[1] + V((0, 0, -0.06)), c[2], "goriyo"
    if t < MUGU - 0.1: return HITS_CAM + ("hits",)
    if t < HAITTA - 0.1:
        e = kasa_eye_p(t); d = flat(KASA_CTR, FACE_CAM); return e + d * 0.75 + V((0, 0, 0.08)), e + V((0, 0, -0.05)), 28, "mugu"
    if t < WASURE - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "haitta"
    if t < RECEIPT - 0.1: return WAS_CAM + ("wasure",)
    if t < FUETE - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:
        c = CU(shin_head(t), NY, 0.95, 0.08, -0.03, 28); return c[0], c[1], c[2], "fuete"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((-0.25, 1.4, -0.12)) * lerp(1.0, 0.93, u), h + V((-0.42, -0.35, -0.42)), 24, "tagline"   # 傘立て7本が全部見える
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
D1 = NAME + 0.5; D2 = KURU + 1.0
HITS = [(D1, 0.012, 0.3), (D2, 0.015, 0.3), (HIT1, 0.012, 0.25), (HIT2, 0.012, 0.25), (HIT3, 0.015, 0.3), (KO, 0.02, 0.4)]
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
    for k, (o, p0, d) in enumerate(DOORS):                                     # 自動ドア：傘が入ってくる時。予告では少し開いて止まる
        op = ramp(tc, -0.3, 0.2) * (1 - ramp(tc, 1.6, 0.5))
        if tc >= NEXT: op = 0.18 * ramp(tc, NEXT + 0.9, 0.25)
        o.location = p0 + V((0.85 * d * op, 0, 1.15))
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if NAME + 0.4 <= t < NAME + 1.0: e = "closed"                               # ぺろりと、なめられる
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    TOWEL.hide_render = not (rvis and t >= RECEIPT - 0.1)
    if not TOWEL.hide_render: TOWEL.matrix_world = rm @ Matrix.Translation(V((0, -0.02, 1.6))) @ Matrix.Diagonal((0.7, 0.72, 1.3, 1))
    sm, spose, svis = shin_state(tc)
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail" or FUETE <= t < TAG: se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # からかさお化け
    km, kvis, open_, bag = kasa_state(tc)
    KASA.matrix_world = km
    for o in [CAN] + list(KASA.children):
        if o.type == "MESH": o.hide_render = not kvis
    CAN.scale = (open_ / 0.55, open_ / 0.55, 1.0 if open_ > 0.3 else 1.25)
    tl = tongue_len(tc)
    TONG.hide_render = not kvis or tl <= 0.01
    if not TONG.hide_render:
        lick = (NAME <= tc < NAME + 1.2)
        ang = math.radians(-48 if lick else -72)                                 # ぺろり：前へのばす／ふだん：たれる（+Y を -Z へ）
        TONG.matrix_world = km @ Matrix.Translation(V((0, 0.37 * min(1.0, open_ / 0.55), 0.9))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Translation(V((0, tl / 2, 0))) @ Matrix.Diagonal((0.07, tl, 0.018, 1))
    eye_on = kvis
    KEYE.hide_render = not eye_on
    if eye_on:
        n = (km.to_3x3() @ V((0, 1, 0.9 * min(1.0, 0.55 / max(0.15, open_))))).normalized()
        sc_ = 0.3 * (open_ / 0.55) ** 0.3
        plane_at(KEYE, km @ V((0, 0.355 * (open_ / 0.55) + 0.012, 1.05)), n, sc_, sc_, km.to_3x3() @ PZ)
        face_node(KEYE_MAT).image = bpy.data.images.load(A("kasa_eye_%s.png" % kasa_eye_kind(t)), check_existing=True)
    # 傘袋：1 HIT 上に出す → 2 HIT かぶせる → 3 HIT シュッ（細く）
    BAG.hide_render = not (kvis and bag is not None)
    if not BAG.hide_render:
        if bag == 1: M = km @ Matrix.Translation(V((0, 0, 1.62))) @ Matrix.Diagonal((0.3, 0.3, 0.45, 1))
        elif bag == 2:
            u = ramp(tc, HIT2, 0.25); M = km @ Matrix.Translation(V((0, 0, lerp(1.62, 0.82, u)))) @ Matrix.Diagonal((0.3, 0.3, lerp(0.45, 1.4, u), 1))
        else: M = km @ Matrix.Translation(V((0, 0, 0.82))) @ Matrix.Diagonal((0.16, 0.16, 1.45, 1))
        BAG.matrix_world = M
    # しずく（入ってくる時・回る時）
    spray = KURU + 0.2 <= tc < GORIYO
    drip = tc < IRA + 1.5
    for k, (o, a, sp, ph) in enumerate(DROPS):
        o.hide_render = not (kvis and (spray or drip))
        if spray:
            u = ((tc - KURU) * 1.6 + ph) % 1.0
            o.location = km.to_translation() + V((math.cos(a + tc * 2), math.sin(a + tc * 2), 0)) * (0.5 + sp * u * 1.3) + V((0, 0, 1.0 + 0.3 * u - 1.2 * u * u))
        elif drip:
            u = ((tc * 1.3 + ph) % 1.0)
            o.location = km @ V((0.45 * math.cos(a), 0.45 * math.sin(a), 0.86 - u * 0.85))
    # 傘立てのビニール傘：決め台詞で、いっせいにひとつ目をひらく（7本）
    for k, (o, ed, ep, ph) in enumerate(UMBS):
        on = TAG + 0.35 + ph * 0.5 <= t
        ed.hide_render = not on
        if on:
            plane_at(ed, ep + V((0, 0.012, 0)), V((0.25, 1, 0.1)), 0.085, 0.085)
            kind = "blink" if (t - (TAG + 0.35 + ph * 0.5)) < 0.12 else ("red" if k % 3 == 1 else "base")
            face_node(ed.data.materials[0]).image = bpy.data.images.load(A("kasa_eye_%s.png" % kind), check_existing=True)
    # 次の客：灰色の壁が、右から自動ドアの前へ
    nb = t >= NEXT - 0.05
    WALL.hide_render = not nb
    wx = lerp(4.6, 1.5, ramp(t, NEXT + 0.1, 0.8))
    WALL.matrix_world = Matrix.Translation(V((wx, -5.75, 1.36)))
    for k, e in enumerate(WEYES):
        e.hide_render = not (nb and t >= NEXT + 1.3)
        plane_at(e, V((wx - 0.22 + 0.44 * k, -5.49, 2.2)), PY, 0.16, 0.16)
        kind = "blink" if blink(t, 1) else "base"
        face_node(e.data.materials[0]).image = bpy.data.images.load(A("kasa_eye_%s.png" % kind), check_existing=True)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    kp = km.to_translation(); BLOB_KASA.location = (kp.x, kp.y, 0.005); BLOB_KASA.hide_render = not kvis or kp.z > 0.5
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.7, 0.9, 1.0); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.4, 0.4), (D1, 0.5), (D2, 0.5), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.8), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(PERO, PERO + 1.2), (TAG, NEXT)]
SPEED = [(0.0, 0.5), (NAME - 0.4, NAME + 0.2), (KURU, KURU + 1.5), (NEXT, END)]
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
