"""
create_kb27.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第27話「おたたみ、いたします」（一反木綿）
  python create_kb27.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型G 共感コメディ・感情の柱 L2。第26話の予告＝一反木綿。ゴミ出しから戻ったシンの顔に白い布が巻きついている「前が、見えない！」
  → 布がほどけて浮かぶ「…ご、ごめんなさい」→「ちがうの」→ 技：ぐるぐる巻き（レイがミイラに）・ふわっと目かくし → PINCH
  → レイ「…おたたみ、いたします」（接客技⑫）×3 → K.O. → たたまれた布「…さむそう、だったから」→ レイが無言でシンの首に巻く
  → シン「…あったかい」→ レシート（返品：できません（本人の希望））→ 決め台詞 → §19 F1：雨の中、一本足の傘の影がはねてくる。
  布は1枚のメッシュ（頂点を毎コマ動かす）。小物に文字は入れない。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb27_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB27" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb27_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB27
    LINES = [list(l) for l in KB27]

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
    "fold": {"R": ((-0.2, 0.22, 1.08), (-0.14, 0.46, 1.02)), "L": ((0.2, 0.22, 1.08), (0.14, 0.46, 1.02))},    # カウンターの上で、たたむ
    "give": {"R": ((-0.18, 0.26, 1.22), (-0.1, 0.5, 1.3)), "L": ((0.18, 0.26, 1.22), (0.1, 0.5, 1.3))},       # たたんだ布を差し出す
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "grab": {"R": ((-0.24, 0.1, 1.3), (-0.12, 0.12, 1.55)), "L": ((0.24, 0.1, 1.3), (0.12, 0.12, 1.55))}}   # 顔の布をつかむ
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]

# ---- 一反木綿：1枚の布のメッシュ（NS+1 列 × 2 頂点）。毎コマ頂点を動かす
NS = 40
CLOTHM = ST.cmat("ittancloth", (0.95, 0.96, 0.99), shade=(0.7, 0.74, 0.86), gloss=0.15)
me = bpy.data.meshes.new("ittan_cloth")
verts = [(i * 0.06, s * 0.15, 1.0) for i in range(NS + 1) for s in (-1, 1)]
faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(NS)]
me.from_pydata(verts, [], faces); me.update()
CLOTH_O = bpy.data.objects.new("ittan_cloth", me); bpy.context.collection.objects.link(CLOTH_O)
me.materials.append(CLOTHM)
for p in me.polygons: p.use_smooth = True
CLOTH_O.modifiers.new("sol", "SOLIDIFY").thickness = 0.012
CLOTH_O.visible_shadow = False
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
EYES, EYE_TEX = decal_plane("ittan_eyes", A("ittan_eyes_base.png"))
# たたんだ布（箱）：HIT ごとに小さく・厚くなる
FOLD = ST.bx("prop_fold", (0, 0, 0), (1, 1, 1), CLOTHM, 0.0)

# ---- 次の客の影（§19 F1）：雨の夜、ドアの外を一本足の傘がはねてくる（逆光のシルエット・目だけ光る）
DARKM = ST.cmat("kasadark", (0.16, 0.1, 0.2), shade=(0.06, 0.04, 0.08))
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.62, radius2=0.03, depth=0.55, location=(0, 0, 0)); KASA = bpy.context.object
KASA.name = "kasa_top"; KASA.data.materials.append(DARKM); KASA.visible_shadow = False
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.035, depth=0.75, location=(0, 0, -0.55)); o = bpy.context.object
o.name = "kasa_leg"; o.data.materials.append(DARKM); o.parent = KASA; o.visible_shadow = False
def emit_mat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (*col, 1); e_.inputs["Strength"].default_value = s
    nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); return m
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0, 0.42, 0.02)); o = bpy.context.object
o.name = "kasa_eye"; o.scale = (1.0, 0.5, 1.15); o.data.materials.append(emit_mat("kasaeye", (1.0, 0.92, 0.55), 3.0)); o.parent = KASA; o.visible_shadow = False
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.36, -0.16)); o = bpy.context.object
o.name = "kasa_tongue"; o.scale = (0.08, 0.02, 0.2); o.data.materials.append(emit_mat("kasatongue", (0.8, 0.12, 0.15), 1.2)); o.parent = KASA; o.visible_shadow = False
RAINM = emit_mat("rainm", (0.6, 0.7, 0.95), 0.9)
RAIN = []
import random
rnd = random.Random(27)
for k in range(36):
    bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=0.006, depth=0.35, location=(0, 0, 0)); o = bpy.context.object
    o.name = "rain%d" % k; o.data.materials.append(RAINM); o.visible_shadow = False
    RAIN.append((o, rnd.uniform(-0.8, 3.8), rnd.uniform(-6.0, -8.6), rnd.uniform(0, 3.2)))
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, -9.6, 1.3), rotation=(math.radians(90), 0, 0)); BACKLIT = bpy.context.object; BACKLIT.name = "backlit"
BACKLIT.scale = (4.2, 3.2, 1); BACKLIT.data.materials.append(emit_mat("backlit_m", (0.22, 0.28, 0.5), 0.45)); BACKLIT.visible_shadow = False
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "ittan", "kasa", "rain"))]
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
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "ittan_eyes", "kasa", "rain"))]
AN.bake_scale([o for o in LINE_OBJS if o.name != "ittan_cloth"])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "ittan")): return 0.0035
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
EYE_MAT = EYES.data.materials[0]

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ（レシートから）
SHIN_TAG = V((2.12, 3.8, 0))                                 # 決め台詞：レイのななめうしろ
SHIN_C = V((2.45, 1.65, 0))                                  # カウンターの前（ゴミ出しから戻って）
SHIN_IN = V((1.6, -2.7, 0)); SHIN_MID = V((1.95, -0.6, 0))
FLOAT_C = V((1.85, 2.0, 1.62))                               # 布が浮かぶ所（カウンターの手前の上）
FOLD_P = V((1.6, 2.42, 1.01))                                # たたむ所（カウンターの上・レイの前）
def shin_pos(t):
    if t < IRA - 0.1: return SHIN_IN.lerp(SHIN_MID, 1 - (1 - min(1.0, t / (IRA - 0.1))) ** 1.6)
    if t < GOME - 0.1: return SHIN_MID.lerp(SHIN_C, ramp(t, IRA - 0.1, GOME - IRA))
    if t < RECEIPT - 0.1: return SHIN_C
    if t < TAG - 0.05: return SHIN0
    return SHIN_TAG
def shin_look(t):
    p = shin_pos(t)
    if t < IRA - 0.1: return flat(SHIN_IN, SHIN_MID)
    if t < RECEIPT - 0.1:
        if OSO - 0.2 <= t < CHIGA - 0.1: return flat(p, V((3.3, 0.7, 0)))          # 客側（カメラ）へ向いて、うったえる
        if GOME - 0.3 <= t < MAKI: return flat(p, FLOAT_C)
        return flat(p, REI0)
    if t < TAG - 0.05: return flat(SHIN0, REI0).lerp(NY, 0.6).normalized()
    return NY.lerp(PX, 0.15).normalized()
def shin_state(t):
    pn = "idle"
    if t < GOME + 0.2: pn = "grab" if int(t * 3) % 2 == 0 else "flail"            # 顔の布をつかんで、もがく
    if OSO - 0.1 <= t < OSO + 1.5 or MIIRA - 0.1 <= t < MIIRA + 1.4: pn = "flail"
    sway = 0.06 * math.sin(t * 7) if t < GOME else 0.0                              # よろよろ
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" and t >= GOME else 0.0
    p = shin_pos(t) + V((sway, 0, hop))
    return Matrix.Translation(p) @ rot_to(shin_look(t)), pn, True
def rei_state(t):
    pn = "idle"; look = flat(REI0, SHIN_C)
    if HIT1 - 0.6 <= t < KO + 0.5: pn = "fold"; look = PY * -1
    if MAFU - 0.1 <= t < MAFU + 0.85: pn = "give"
    if t >= RECEIPT - 0.1: look = flat(REI0, V((1.9, 1.2, 0)))
    if t >= TAG: look = NY
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)

# ---- 布の形（点の列と、幅の向き）。s は 0（先＝目のある方）〜1
def frame_pts(m, pts, ws):
    R3 = m.to_3x3()
    return [m @ p for p in pts], [(R3 @ w).normalized() for w in ws]
def wrap_head(t, hz, r, turns_s, tail_dir, start_ang=-math.pi / 2):
    """頭（ローカル座標の高さ hz）に巻きつき、残りはしっぽになってひらひら"""
    pts, ws = [], []
    L = 2.4
    for i in range(NS + 1):
        s = i / NS * L
        if s < turns_s:
            a = start_ang + s / r
            pts.append(V((r * math.cos(a), r * math.sin(a), hz - 0.035 * s))); ws.append(PZ)
        else:
            a = start_ang + turns_s / r
            e = V((r * math.cos(a), r * math.sin(a), hz - 0.035 * turns_s)); u = s - turns_s
            side = V((-tail_dir.y, tail_dir.x, 0))
            pts.append(e + tail_dir * u + PZ * (0.1 * math.sin(3.2 * u - 9 * t) * min(1, u * 2) - 0.12 * u) + side * 0.06 * math.sin(2.5 * u - 7 * t))
            ws.append(PZ)
    return pts, ws
def float_shape(t, c):
    """カウンターの上で、横にのびて浮かぶ（先が少し上がる）"""
    pts, ws = [], []
    for i in range(NS + 1):
        s = i / NS * 2.4
        x = (s - 1.0) * 0.78
        z = 0.1 * math.sin(2.6 * s - 6 * t) * min(1, s * 1.5) + 0.22 * max(0.0, 1 - s / 0.45) ** 2 + 0.05 * math.sin(t * 2.2)
        pts.append(c + V((x, 0.06 * math.sin(1.7 * s - 4 * t), z))); ws.append(PZ)
    return pts, ws
def helix(t, ctr, z_top, r, start_ang, extra_head=None):
    """体にぐるぐる巻きつく（先は肩の上に出る）。extra_head=(hz, r2, len) なら、まず頭（目の高さ）に1周"""
    pts, ws = [], []
    L = 2.4; h0 = 0.0
    for i in range(NS + 1):
        s = i / NS * L
        if extra_head and s < extra_head[2]:
            hz, r2, ln = extra_head
            a = start_ang + s / r2
            pts.append(ctr + V((r2 * math.cos(a), r2 * math.sin(a), hz - 0.02 * s))); ws.append(PZ); continue
        u = s - (extra_head[2] if extra_head else 0.0)
        if not extra_head and u < 0.22:                                         # 先：肩の上に、ぴょこっと出る
            a = start_ang
            pts.append(ctr + V((r * math.cos(a), r * math.sin(a), z_top + 0.22 - u))); ws.append(V((-math.sin(a), math.cos(a), 0))); continue
        uu = u - (0.0 if extra_head else 0.22)
        a = start_ang + (math.pi if extra_head else 0.0) + uu / r
        pts.append(ctr + V((r * math.cos(a), r * math.sin(a), z_top - 0.19 * uu)))
        ws.append(PZ)
    return pts, ws
def flat_on_counter(t):
    pts, ws = [], []
    for i in range(NS + 1):
        s = i / NS * 2.4
        pts.append(FOLD_P + V((-1.15 + s * 0.95, 0, 0.012 + 0.01 * math.sin(s * 6)))); ws.append(PY)
    return pts, ws
def scarf(t, m, flap=False):
    """シンの首に1周（ローカル）。先（目）は胸の前にたれる"""
    pts, ws = [], []
    nz, r = 1.36, 0.12
    for i in range(NS + 1):
        s = i / NS
        if s < 0.28:                                                            # 先：胸の前にたれる（下から首へ）
            u = s / 0.28
            sw = 0.03 * math.sin(t * 9) if flap else 0.0
            pts.append(V((0.07 + sw * (1 - u), r + 0.025, lerp(1.0, nz - 0.02, u)))); ws.append(PX)
        elif s < 0.8:                                                           # 首に1周
            u = (s - 0.28) / 0.52; a = math.pi / 2 + u * 2 * math.pi
            pts.append(V((r * math.cos(a), r * math.sin(a), nz + 0.015 * math.sin(a * 2)))); ws.append(PZ)
        else:                                                                   # もう一方は背中へ
            u = (s - 0.8) / 0.2
            a = math.pi / 2 + 2 * math.pi + u * 0.6
            pts.append(V((r * math.cos(a), r * math.sin(a) + 0.04 * u, nz - 0.25 * u)))
            ws.append(PZ)
    return frame_pts(m, pts, ws)
def mix_shape(A_, B_, u):
    pa, wa = A_; pb, wb = B_
    return [a.lerp(b, u) for a, b in zip(pa, pb)], [a.lerp(b, u).normalized() if a.lerp(b, u).length > 1e-4 else b for a, b in zip(wa, wb)]
def cloth_shape(t):
    """(点, 幅の向き, 幅) または None（たたまれている／見えない）"""
    sm = shin_state(twos(t))[0]
    def on_shin(tt): return frame_pts(sm, *wrap_head(tt, 1.6, 0.15, 1.0, (NY + PX * 0.7).normalized(), math.pi / 2))
    def flo(tt): return float_shape(tt, FLOAT_C)
    def hel(tt): return helix(tt, REI0, 1.33, 0.27, -math.pi / 2 + 0.5)
    def eyesw(tt): return helix(tt, REI0, 1.22, 0.27, -math.pi / 2 + 0.3, extra_head=(1.45, 0.175, 1.1))
    if t < GOME: return on_shin(t) + (0.3,)
    if t < GOME + 0.6: return mix_shape(on_shin(t), flo(t), ease((t - GOME) / 0.6)) + (0.3,)
    if t < MAKI + 0.25: return flo(t) + (0.3,)
    if t < MAKI + 0.65: return mix_shape(flo(t), hel(t), ease((t - MAKI - 0.25) / 0.4)) + (0.3,)
    if t < MEKA + 0.55: return hel(t) + (0.26,)
    if t < MEKA + 0.95: return mix_shape(hel(t), eyesw(t), ease((t - MEKA - 0.55) / 0.4)) + (lerp(0.26, 0.13, ease((t - MEKA - 0.55) / 0.4)),)
    if t < HIT1 - 0.55: return eyesw(t) + (0.13,)
    if t < HIT1 - 0.12: return mix_shape(eyesw(t), flat_on_counter(t), ease((t - HIT1 + 0.55) / 0.43)) + (0.28,)
    if t < HIT1: return flat_on_counter(t) + (0.3,)
    if t < MAFU + 0.85: return None
    if t < NEXT - 0.05: return scarf(t, sm, flap=t >= TAG) + (0.15,)
    return None
def fold_state(t):
    """たたんだ布（箱）の行列と見えるか"""
    if t < HIT1 or t >= MAFU + 0.85: return None
    if t < HIT2: d = (1.2, 0.3, 0.025)
    elif t < HIT3: d = (0.6, 0.3, 0.05)
    else: d = (0.3, 0.3, 0.1)
    if t >= MAFU - 0.1:                                                      # レイの手に（差し出す）
        rm = rei_state(twos(t))[0]
        u = ramp(t, MAFU - 0.1, 0.3)
        p = FOLD_P.lerp(rm @ V((0, 0.5, 1.28)), u)
        return Matrix.Translation(p + V((0, 0, d[2] / 2))) @ Matrix.Diagonal((d[0], d[1], d[2], 1))
    return Matrix.Translation(FOLD_P + V((0, 0, d[2] / 2))) @ Matrix.Diagonal((d[0], d[1], d[2], 1))
def eye_kind(t):
    if t < GOME: return "blink" if blink(t, 2) else "base"
    if t < MAKI: return "sad" if not blink(t, 2) else "blink"
    if t < TATAMI: return "happy"
    if t < HIT1: return "shock"
    if t < KO: return "shock"
    if t < SAMU - 0.2: return "dizzy"
    if t < ATTA - 0.1: return "sadblink" if blink(t, 2) else "sad"
    return "blink" if blink(t, 6) and t < TAG else "happy"

def plane_at(o, p, n, w, h, up0=None):
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))

def set_cloth(shape, cp):
    if shape is None:
        CLOTH_O.hide_render = True; return None
    pts, ws, wid = shape
    CLOTH_O.hide_render = False
    co = []
    for i, (p, w) in enumerate(zip(pts, ws)):
        a = (pts[min(i + 1, NS)] - pts[max(i - 1, 0)]).normalized()
        w = (w - a * a.dot(w)).normalized() if (w - a * a.dot(w)).length > 1e-4 else a.orthogonal().normalized()
        taper = 1.0 if i < NS - 3 else 0.85 - 0.12 * (i - NS + 3)
        tipr = 0.82 if i == 0 else 1.0
        co += list(p - w * wid * 0.5 * taper * tipr) + list(p + w * wid * 0.5 * taper * tipr)
    me.vertices.foreach_set("co", co); me.update()
    # 目：先から 0.1 の所。面の向きはカメラ側
    i = 2
    p = pts[i]; a = (pts[i + 1] - pts[i - 1]).normalized(); w = ws[i]; w = (w - a * a.dot(w)).normalized()
    n = a.cross(w)
    if n.dot(cp - p) < 0: n = -n
    up = w if abs(w.z) >= abs(a.z) else a
    if up.z < 0: up = -up
    ew = wid * 1.5 if wid < 0.2 else max(0.3, wid * 1.4)
    plane_at(EYES, p + n * 0.016, n, ew, ew * 0.5, up)
    return True

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.2, 0.7, 1.6)), V((1.75, -2.4, 1.3)), 26)                       # レジの前から入口へ：よろよろ入ってくるシン
GOME_CAM = (V((0.55, -0.1, 1.9)), V((1.95, 2.3, 1.4)), 24)                     # 客側のななめ：ほどけて浮かぶ布・奥にレイ
MAKI_CAM = (V((0.75, 1.45, 1.95)), V((1.6, 3.25, 1.12)), 32)                     # 左ななめ上：レイがぐるぐる巻きに
HITS_CAM = (V((1.72, 1.15, 1.95)), V((1.6, 2.65, 1.02)), 28)                    # 上から：カウンターの上でたたむ・レイ
SAMU_CAM = (V((1.66, 1.7, 1.38)), V((1.6, 2.42, 1.0)), 30)                      # たたまれた布のアップ
CUST_CAM = (V((1.95, 1.2, 1.45)), V((2.0, 3.6, 1.2)), 24)                       # 客側から：レジのうしろ全体
NEXT_CAM = (V((1.5, -3.0, 1.3)), V((1.5, -6.6, 1.15)), 24)                      # 閉まったドアの外（雨）
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < IRA - 0.1: return OPEN_CAM + ("open",)
    if t < GOME - 0.1:
        c = CU(rei_head(t), flat(REI0, SHIN_C), 1.1, 0.1, -0.03, 26); return c[0], c[1], c[2], "ira"
    if t < OSO - 0.1: return GOME_CAM + ("gome",)
    if t < CHIGA - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "oso"
    if t < MAKI - 0.1:
        tip = cloth_shape(t)[0][2]; return tip + V((0.12, -0.95, 0.02)), tip + V((0.12, 0, -0.06)), 30, "chiga"
    if t < MIIRA - 0.1: return MAKI_CAM + ("maki",)
    if t < MEKA - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, -0.1, -0.03, 28); return c[0], c[1], c[2], "miira"
    if t < HIT1 - 0.6:
        c = CU(rei_head(t), flat(REI0, SHIN_C), 1.05, 0.0, -0.02, 28); return c[0], c[1] + V((0, 0, -0.06)), c[2], "meka"
    if t < SAMU - 0.1: return HITS_CAM + ("hits",)
    if t < BOKU - 0.1: return SAMU_CAM + ("samu",)
    if t < MAFU - 0.1:
        c = CU(shin_head(t), shin_look(t), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "boku"
    if t < ATTA - 0.2:
        h = shin_head(t); return h + V((0.62, -0.42, 0.16)), rei_head(t) + V((-0.1, -0.35, -0.16)), 26, "mafu"
    if t < RECEIPT - 0.1:
        c = CU(shin_head(t), shin_look(t), 1.0, 0.06, -0.08, 28); return c[0], c[1] + V((0, 0, -0.1)), c[2], "atta"
    if t < TAG - 0.1: return CUST_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); c = CU(rei_head(t), NY, lerp(1.35, 1.2, u), 0.06, -0.05, 24)
        return c[0], c[1] + V((0.16, 0, -0.08)), c[2], "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(0.4, 0.012, 0.4), (MAKI + 0.65, 0.015, 0.3), (MEKA + 0.95, 0.012, 0.3), (HIT1, 0.012, 0.25), (HIT2, 0.012, 0.25), (HIT3, 0.015, 0.3), (KO, 0.02, 0.4)]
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
    for k, (o, p0, d) in enumerate(DOORS):                                     # 自動ドア：シンが入ってくる時だけ開く
        op = ramp(tc, -0.3, 0.2) * (1 - ramp(tc, 2.0, 0.5))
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
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if t < GOME: se = "shockc"
    elif spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif ATTA - 0.2 <= t < RECEIPT + 2.0: se = ("blushtalk" if mouth("shin", t) else "blushsmile")
    elif t >= RECEIPT + 2.0 and t < NEXT: se = "smile" if not blink(t, 7) else "blink"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 布
    shp = cloth_shape(tc) if t < NEXT - 0.05 else None
    vis = set_cloth(shp, cp)
    fm = fold_state(tc)
    FOLD.hide_render = fm is None
    if fm is not None:
        FOLD.matrix_world = fm
        top = fm.to_translation() + V((0, 0, fm[2][2] / 2 + 0.004))
        n = V((0, -0.35, 1)).normalized()
        plane_at(EYES, top + V((0, -0.02, 0)), n, 0.26, 0.13, PY)
    EYES.hide_render = not (vis or fm is not None)
    k = eye_kind(t)
    k = {"sadblink": "blink"}.get(k, k)
    face_node(EYE_MAT).image = bpy.data.images.load(A("ittan_eyes_%s.png" % k), check_existing=True)
    # 次の客の影：雨の中、一本足の傘がはねてくる
    nb = t >= NEXT - 0.05
    u = ramp(t, NEXT + 0.1, END - NEXT - 0.4)
    hop = abs(math.sin((t - NEXT) * 5.2)) * 0.35
    KASA.hide_render = not nb
    for o in KASA.children: o.hide_render = not nb
    KASA.location = (lerp(3.3, 1.6, u), lerp(-7.2, -5.9, u), 1.05 + hop); KASA.scale = (1.25, 1.25, 1.25)
    KASA.rotation_euler = (0, math.radians(8 * math.sin((t - NEXT) * 5.2)), 0)
    for o, x, y, ph in RAIN:
        o.hide_render = not nb
        o.location = (x, y, 3.2 - ((t * 7.0 + ph) % 3.4)); o.rotation_euler = (math.radians(4), 0, 0)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003)
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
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

IMPS = [(0.4, 0.5), (CHIGA + 1.2, 0.5), (MAKI + 0.65, 0.5), (MEKA + 0.95, 0.5), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.8)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(SAMU, BOKU), (TAG, NEXT)]
SPEED = [(0.0, 0.5), (MAKI + 0.2, MAKI + 0.7), (NEXT, END)]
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
