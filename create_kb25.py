"""
create_kb25.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第25話「おじぎは、ていねいに」（河童）
  python create_kb25.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型C 接客一本。第24話の予告の影＝河童が、ずぶぬれで入ってくる →「きゅうり、ありますか」→「本日、売り切れです」
  →「すもう、とろう」（しこ）→ 張り手・尻子玉ぬき（河童の技）→ PINCH → 一時停止（C2：A 水をかける／B おじぎする）
  → 「いらっしゃいませ」の深いおじぎ（接客技⑩）に、河童もつられておじぎ → お皿の水がこぼれる ×3 → K.O.（ぺたん）
  → 「お冷、サービスです」お皿に水 → 感激して、またおじぎ → またこぼれる → レシート → 決め台詞
  → §19 F1＋F5：閉まったドアの外に、走る小さな老婆の影（赤く光る目）＝第21話のターボババア。小物に文字は入れない。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb25_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB25" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb25_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB25
    LINES = [list(l) for l in KB25]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12
def tw(t):
    """一時停止（C2）：STOP〜OJI1 は絵を止める"""
    return STOP if STOP <= t < OJI1 - 0.05 else t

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
    "polite": {"R": ((-0.16, 0.1, 1.0), (-0.05, 0.17, 0.88)), "L": ((0.16, 0.1, 1.0), (0.05, 0.17, 0.88))},   # おなかの前で手を重ねる（おじぎ）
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

# ---- 河童（新キャラ）：緑の体・黄色いおなか・茶色のこうら・頭にお皿（水）・黄色いくちばし・水かき。人より小さい（1.3m）
def mat(name, col, **k): return ST.cmat(name, col, **k)
KG = mat("kappa_skin", (0.36, 0.66, 0.34), shade=(0.18, 0.4, 0.24), gloss=0.35)
KB = mat("kappa_belly", (0.93, 0.9, 0.6), shade=(0.7, 0.66, 0.4))
KS = mat("kappa_shell", (0.48, 0.36, 0.16), shade=(0.28, 0.2, 0.1), gloss=0.3)
KSE = mat("kappa_shelledge", (0.72, 0.6, 0.3))
KY = mat("kappa_beak", (1.0, 0.78, 0.2), shade=(0.85, 0.5, 0.1), gloss=0.4)
KD = mat("kappa_dish", (0.93, 0.93, 0.88), gloss=0.5)
KH = mat("kappa_hair", (0.12, 0.3, 0.16), shade=(0.05, 0.15, 0.08))
KW = mat("kappa_water", (0.45, 0.75, 1.0), shade=(0.25, 0.5, 0.9), gloss=0.9)
def empty(name, parent, loc):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); e.parent = parent; e.location = loc; return e
def part(o, name, parent, loc, m, sc=(1, 1, 1), rot=(0, 0, 0), smooth=True):
    o.name = name; o.parent = parent; o.location = loc; o.scale = sc; o.rotation_euler = rot; o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def sphere(r, seg=24): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2); return bpy.context.object
def cylinder(r, h, v=24): bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h); return bpy.context.object
def torus(R_, r_): bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r_); return bpy.context.object
def cone(r1, r2, h, v=16): bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=h); return bpy.context.object
KAP = empty("kappa", None, (0, 0, 0))
HIP = 0.42
KUP = empty("kappa_up", KAP, (0, 0, HIP))                               # 上半身（おじぎの軸）
LEG = {}
for sd in (-1, 1):
    lp = empty("kappa_hipj", KAP, (0.11 * sd, 0, HIP))
    part(cylinder(0.065, 0.36, 16), "kappa_leg", lp, (0, 0, -0.2), KG)
    part(sphere(0.08, 16), "kappa_foot", lp, (0, 0.05, -0.39), KG, (0.9, 1.4, 0.4))
    LEG[sd] = lp
z = lambda v: v - HIP
part(sphere(0.27), "kappa_body", KUP, (0, 0, z(0.68)), KG, (1.0, 0.85, 1.15))
part(sphere(0.21), "kappa_belly", KUP, (0, 0.11, z(0.66)), KB, (0.88, 0.55, 1.0))
part(sphere(0.29), "kappa_shell", KUP, (0, -0.16, z(0.72)), KS, (1.05, 0.55, 1.2))
part(torus(0.27, 0.025), "kappa_shelledge", KUP, (0, -0.1, z(0.72)), KSE, (1.05, 1.2, 1.0), (math.radians(90), 0, 0))
HEADZ = 1.12
part(sphere(0.2), "kappa_head", KUP, (0, 0.02, z(HEADZ)), KG)
# 顔（目だけの絵。くちばしは立体）
bpy.ops.mesh.primitive_plane_add(size=1); FACE = bpy.context.object; FACE.name = "kappa_face"
FACE.parent = KUP; FACE.location = (0, 0.216, z(HEADZ + 0.03)); FACE.rotation_euler = (math.pi / 2, 0, math.pi); FACE.scale = (0.27, 0.2, 1)
FACE_M, _ = T.decal_mat("kappa_facemat", A("face_kappa_base.png")); AN.set_spec(FACE_M, flat=True); FACE.data.materials.append(FACE_M)
FACE.visible_shadow = False; AN.NO_LINE.add("kappa_face")
part(cone(0.075, 0.0, 0.15, 16), "kappa_beak", KUP, (0, 0.27, z(HEADZ - 0.06)), KY, (1.0, 0.55, 1.0), (math.radians(-90), 0, 0))
BEAKJ = empty("kappa_beakj", KUP, (0, 0.2, z(HEADZ - 0.085)))
part(cone(0.06, 0.0, 0.12, 16), "kappa_beaklo", BEAKJ, (0, 0.06, -0.01), KY, (1.0, 0.45, 1.0), (math.radians(-90), 0, 0))
DISHZ = HEADZ + 0.17
part(cylinder(0.15, 0.03, 32), "kappa_dish", KUP, (0, -0.02, z(DISHZ)), KD, rot=(math.radians(-8), 0, 0))
part(torus(0.165, 0.03), "kappa_rim", KUP, (0, -0.02, z(DISHZ - 0.01)), KH, rot=(math.radians(-8), 0, 0))
for k in range(14):                                                    # お皿のまわりの、ぎざぎざの髪
    a = k * 2 * math.pi / 14
    part(cone(0.04, 0.0, 0.11, 8), "kappa_spike", KUP, (0.19 * math.cos(a), -0.02 + 0.19 * math.sin(a), z(DISHZ - 0.06)), KH,
         rot=(math.radians(110) * math.sin(a) * -1, math.radians(110) * math.cos(a), 0))
WATER = part(cylinder(0.13, 0.014, 32), "kappa_water", KUP, (0, -0.02, z(DISHZ + 0.012)), KW, rot=(math.radians(-8), 0, 0))
ARM = {}
for sd in (-1, 1):
    sj = empty("kappa_shj", KUP, (0.25 * sd, 0.03, z(0.9)))
    part(cylinder(0.05, 0.36, 14), "kappa_arm", sj, (0, 0, -0.18), KG)
    part(sphere(0.07, 16), "kappa_hand", sj, (0, 0.02, -0.39), KG, (1.0, 0.6, 1.1))
    part(cone(0.09, 0.0, 0.03, 3), "kappa_web", sj, (0, 0.04, -0.43), KG, rot=(math.radians(90), 0, 0), smooth=False)
    ARM[sd] = sj
# ---- 水しぶき・水たまり・ぬれた足あと・水のペットボトル（お冷）
DROPS = [part(sphere(0.022, 10), "kappa_drop%d" % k, None, (0, 0, 0), KW) for k in range(10)]
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.0, depth=0.004); PUDDLE = part(bpy.context.object, "puddle", None, (0, 0, 0.004), KW)
STEPS = []
for k in range(9):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.07, depth=0.003)
    STEPS.append(part(bpy.context.object, "puddle_step%d" % k, None, (0, 0, 0.003), KW, (0.7, 1.1, 1)))
BOTTLE = empty("prop_bottle", None, (0, 0, 0))
part(cylinder(0.035, 0.2, 20), "prop_bottle_body", BOTTLE, (0, 0, 0.1), mat("bottle_m", (0.7, 0.88, 1.0), gloss=0.9))
part(cylinder(0.018, 0.04, 12), "prop_bottle_neck", BOTTLE, (0, 0, 0.22), mat("bottle_m2", (0.7, 0.88, 1.0), gloss=0.9))
part(cylinder(0.02, 0.025, 12), "prop_bottle_cap", BOTTLE, (0, 0, 0.25), mat("bottle_cap", (0.95, 0.95, 0.97)))
STREAM = part(cylinder(0.009, 1.0, 10), "prop_stream", None, (0, 0, 0), KW)

# ---- 次の客の影（§19 F1＋F5）：走る小さな老婆（白髪のおだんご）・赤く光る目。真っ黒のシルエット＝第21話のターボババア
SIL = ST.cmat("babasil", (0.01, 0.012, 0.015), shade=(0.0, 0.0, 0.0), rim=0.0)
BABA, _ = T.girl("babasil", (0, 0, 0), hair=(0.05, 0.05, 0.05), face="baba", ponytail=False,
                 arms={"R": ((-0.18, 0.22, 1.05), (-0.15, 0.36, 1.2)), "L": ((0.19, -0.18, 1.02), (0.17, -0.3, 0.86))})
for o in list(BABA.children):
    if o.name.startswith(("babasil_side", "babasil_bang")): o.hide_render = True; o.name = "hidden_" + o.name
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0, -0.07, 1.62)); o = bpy.context.object; o.name = "babasil_bun"; o.parent = BABA
o.data.materials.append(SIL)
for o in objs(BABA):
    if o.type == "MESH":
        for i in range(len(o.data.materials)): o.data.materials[i] = SIL
REDEYE = bpy.data.materials.new("babasil_eye"); REDEYE.use_nodes = True; nt = REDEYE.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (1.0, 0.08, 0.05, 1); e_.inputs["Strength"].default_value = 12.0
nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0])
for sd in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(0.05 * sd, 0.115, 1.47)); o = bpy.context.object; o.name = "babasil_eye"
    o.data.materials.append(REDEYE); o.parent = BABA; o.visible_shadow = False; AN.NO_LINE.add(o.name)
# 影が見えるよう、外のうしろを明るく（街灯の光の板）
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, -9.6, 1.3), rotation=(math.radians(90), 0, 0)); BACKLIT = bpy.context.object; BACKLIT.name = "backlit"
BACKLIT.scale = (4.2, 3.2, 1); em = bpy.data.materials.new("backlit_m"); em.use_nodes = True; nt = em.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (0.75, 0.82, 0.95, 1); e_.inputs["Strength"].default_value = 2.5
nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); BACKLIT.data.materials.append(em); BACKLIT.visible_shadow = False
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "kappa", "puddle", "babasil"))]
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
BLOB_REI, BLOB_SHIN, BLOB_KAP = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_kap", 0.42)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "kappa", "babasil")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "kappa_face", "kappa_drop", "kappa_water", "puddle", "prop_stream", "babasil_eye"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith("kappa_spike"): return 0.002
    if n.startswith("kappa"): return 0.004
    if n.startswith("prop_"): return 0.003
    if n.startswith("babasil"): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
FIGHT_T = SUMO - 0.2

# ================================================================ 位置と動き
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
KAP0 = V((1.65, 1.55, 0))                                    # 河童：カウンターの前
KAP_IN = V((1.5, -5.7, 0))                                   # ドアの外から
ARRIVE = URE + 0.3
SPILL = [OJI1 + 1.0, OJI2 + 1.0, OJI3 + 1.0, MATA - 0.25]   # お皿の水がこぼれる時刻
def bow_curve(t, t0, down, hold, up, ang):
    """t0 から down 秒でおじぎ、hold 秒とめて、up 秒で起きる"""
    if t < t0: return 0.0
    if t < t0 + down: return ang * ease((t - t0) / down)
    if t < t0 + down + hold: return ang
    return ang * (1 - ease((t - t0 - down - hold) / up)) if up > 0 else ang
def rei_bow(t):
    return max([bow_curve(t, o + 0.2, 0.35, 0.6, 0.35, 48) for o in (OJI1, OJI2, OJI3)] + [0.0])
def kap_bow(t):
    b = [bow_curve(t, o + 0.55, 0.38, 0.35, 0.4, 82) for o in (OJI1, OJI2)]
    b.append(bow_curve(t, OJI3 + 0.55, 0.38, 99, 0, 82) if t < KO - 0.3 else 0.0)   # 3回目は起き上がれない
    b.append(bow_curve(t, MATA - 0.7, 0.4, 0.5, 0.45, 85))                            # 感激して、またおじぎ
    if RECEIPT <= t < TAG - 0.2: b.append(18 * max(0.0, math.sin((t - RECEIPT) * 4.2)))  # ぺこぺこ
    return max(b + [0.0])
def water(t):
    """お皿の水の量（0〜1）"""
    w = 1.0
    for k, s in enumerate(SPILL[:3]): w -= 0.34 * ramp(t, s, 0.12)
    w = max(0.0, w)
    if t >= MIZU: w = max(w, ramp(t, MIZU + 0.35, 1.0))
    if t >= SPILL[3]: w = min(w, 1 - 0.8 * ramp(t, SPILL[3], 0.12))
    return w
def kap_state(t):
    """(行列, 上半身の傾き, 腕, 脚, 見えるか)"""
    if t < ARRIVE:                                                           # よちよち歩いて入ってくる
        u = ramp(t, 0.0, ARRIVE); p = KAP_IN.lerp(KAP0, 0.25 * u + 0.75 * ease(u))
        sway = 6 * math.sin(t * 11); bob = 0.025 * abs(math.sin(t * 11))
        m = Matrix.Translation(p + V((0, 0, bob))) @ rot_to(PY) @ Matrix.Rotation(math.radians(sway), 4, "Y")
        return m, 6.0, {"R": (-20 * math.sin(t * 11), 12), "L": (20 * math.sin(t * 11), 12)}, {"R": 25 * math.sin(t * 11), "L": -25 * math.sin(t * 11)}, {"R": 0, "L": 0}, True
    look = PY; arms = {"R": (0, 14), "L": (0, 14)}; legs = {"R": 0, "L": 0}; lift = 0.0; lean = 0.0; side = {"R": 0, "L": 0}
    if SUMO <= t < HARI - 1.0:                                               # しこ（カメラの方へ少し向く）
        look = PY.lerp(V((1, 0, 0)), 0.55).normalized()
        for k, sd in enumerate(("R", "L")):
            a = SUMO + 0.25 + 0.75 * k
            side[sd] = 55 * math.sin(math.pi * min(1, max(0, (t - a) / 0.6)))
        arms = {"R": (0, 40), "L": (0, 40)}; lean = 12
    if HARI - 1.0 <= t < SHIRI - 0.2:                                        # 張り手
        u = ramp(t, HARI - 0.75, 0.2) * (1 - ramp(t, HARI - 0.3, 0.3)); u2 = ramp(t, HARI + 0.2, 0.2) * (1 - ramp(t, HARI + 0.6, 0.3))
        arms = {"R": (-85 * u, 20), "L": (-85 * u2, 20)}; lean = 15 + 12 * max(u, u2)
    if SHIRI - 0.2 <= t < STOP:                                              # 尻子玉ぬき：シンの方へ両手をのばす
        look = flat(KAP0, SHIN0); u = ramp(t, SHIRI, 0.4)
        arms = {"R": (-75 * u, 6), "L": (-75 * u, 6)}; lean = 18 * u
        if t >= MAMO: lift = 0.0
    if STOP <= t < KO - 0.3:                                                 # レイと向き合う
        look = PY; arms = {"R": (-30, 30), "L": (-30, 30)} if t < OJI1 else {"R": (0, 8), "L": (0, 8)}
    lean = max(lean, kap_bow(t))
    m = Matrix.Translation(KAP0) @ rot_to(look)
    if KO - 0.3 <= t < MIZU - 0.4:                                           # K.O.：ぺたんとすわる
        u = ramp(t, KO - 0.3, 0.3)
        m = Matrix.Translation(KAP0 + V((0, 0, -0.3 * u))) @ rot_to(PY.lerp(KOD, u).normalized())
        lean = lerp(82, -8, u) + 4 * math.sin(t * 3); arms = {"R": (0, 35), "L": (0, 35)}; legs = {"R": 80 * u, "L": 80 * u}
    if t >= MIZU - 0.4 and t < MATA - 0.7: lean = 8; arms = {"R": (-10, 10), "L": (-10, 10)}
    if t >= TAG - 0.2: lean = 0
    return m, lean, arms, legs, side, True

def rei_state(t):
    pn = "polite" if (OJI1 <= t < KO + 0.4) else "idle"
    look = flat(REI0, KAP0)
    if t >= TAG: look = flat(REI0, KAP0).lerp(NY, 0.4).normalized()
    b = rei_bow(t)
    m = Matrix.Translation(REI0) @ rot_to(look) @ Matrix.Translation(V((0, 0, 0.95))) @ Matrix.Rotation(math.radians(-b), 4, "X") @ Matrix.Translation(V((0, 0, -0.95)))
    return m, pn, True
def shin_state(t):
    fl = (IRI <= t < KYU) or (HARI - 0.4 <= t < HARI + 1.6) or (MAMO <= t < STOP)
    pn = "flail" if fl else "idle"
    hop = 0.05 * abs(math.sin(10 * t)) if fl else 0.0
    look = flat(SHIN0, KAP0)
    if t >= TAG: look = flat(SHIN0, REI0).lerp(NY, 0.5).normalized()
    if MAMO <= t < STOP: look = SH_TURN                                       # おしりを守って、横を向く
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def kap_face(t):
    if KO - 0.3 <= t < MIZU + 0.3: return "dizzy"
    if MIZU + 1.2 <= t < MATA - 0.2: return "sparkle"
    if MATA - 0.2 <= t < RECEIPT: return "shock"
    if RECEIPT <= t: return "blink" if blink(t, 2) else "happy"
    if any(s <= t < s + 0.5 for s in SPILL[:3]): return "shock"
    if STOP <= t < OJI1: return "base"
    if SHIRI <= t < STOP: return "base"
    return "blink" if blink(t, 9) else "base"
def head(m, h=1.44): return m @ V((0, 0, h))
def kap_head(t):
    m, lean, *_ = kap_state(twos(tw(t)))
    return m @ (Matrix.Translation(V((0, 0, HIP))) @ Matrix.Rotation(math.radians(-lean), 4, "X") @ V((0, 0.05, HEADZ - HIP)))
def rei_head(t): return head(rei_state(twos(tw(t)))[0])
def shin_head(t): return head(shin_state(twos(tw(t)))[0], 1.57)

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.3, -1.4, 1.55)), V((1.5, -5.0, 0.75)), 24)                    # 入口の内側：ずぶぬれの河童が入ってくる
SUMO_CAM = (V((2.95, 2.1, 1.1)), V((1.6, 1.7, 0.62)), 22)                      # カウンターのわきから：しこ
WIDE_CAM = (V((3.3, 0.55, 2.15)), V((1.6, 2.45, 0.95)), 22)                     # ななめ上：向かい合い
KAP_POV = (V((3.0, 2.08, 1.05)), V((1.65, 1.62, 0.72)), 24)                    # レイの側から：河童のおじぎ（お皿がこちらを向く）
KOD = V((-1.0, -0.35, 0)).normalized()                                          # K.O. のあと、横を向いてすわる
SH_TURN = Matrix.Rotation(math.radians(75), 3, "Z") @ (V((1.65, 1.82, 0)) - V((2.62, 3.3, 0))).normalized()
SIDE_CAM = (V((-0.95, 2.5, 1.3)), V((1.65, 2.55, 1.02)), 26)                   # 真横：おじぎの向かい合い
NEXT_CAM = (V((1.5, -3.0, 1.3)), V((1.5, -6.6, 1.0)), 26)                       # 閉まったドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < KYU - 0.1: return OPEN_CAM + ("open",)
    if t < URE - 0.1:
        c = CU(kap_head(t), PY, 0.85, 0.1, 0.02, 28); return c[0], c[1], c[2], "kyu"
    if t < SUMO - 0.1:
        c = CU(rei_head(t), flat(REI0, KAP0), 1.0, 0.1, -0.05, 30); return c[0], c[1] + V((0, 0, -0.05)), c[2], "ure"
    if t < HARI - 1.0: return SUMO_CAM + ("sumo",)
    if t < SHIRI - 0.1: return WIDE_CAM + ("hari",)
    if t < MAMO - 0.1: return V((3.1, 3.65, 2.0)), V((1.7, 1.95, 0.85)), 24, "shiri"
    if t < STOP - 0.05:
        c = CU(shin_head(t), SH_TURN, 1.0, 0.0, -0.03, 28); return c[0], c[1], c[2], "mamo"
    if t < OJI1: return WIDE_CAM + ("stop",)
    if t < KO + 0.6:
        k0 = max(o for o in (OJI1, OJI2, OJI3) if o <= t)
        if t < k0 + 0.55: return KAP0 + V((0.3, -0.75, 1.42)), V((1.6, 3.25, 1.25)), 30, "oji_rei"
        return KAP_POV + ("oji_kap",)
    if t < MIZU - 0.1:
        c = CU(kap_head(t), KOD, 0.85, 0.1, 0.05, 28); return c[0], c[1] + V((0, 0, -0.04)), c[2], "chika"
    if t < MATA - 0.9:
        h = kap_head(t); return h + V((0.42, 0.55, 0.32)), h + V((0.0, 0.05, 0.12)), 28, "mizu"
    if t < TAG - 0.1: return KAP_POV + ("mata",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); c = CU(rei_head(t), flat(REI0, KAP0).lerp(NY, 0.4), lerp(1.15, 1.0, u), -0.1, -0.05, 28)
        return c[0], c[1] + V((0, 0, -0.06)), c[2], "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(HARI - 0.5, 0.02, 0.4), (HARI + 0.4, 0.012, 0.3), (SHIRI + 1.3, 0.012, 0.3), (KO, 0.02, 0.4)] + [(s, 0.008, 0.25) for s in SPILL]
def shake(t):
    s = 0.0
    if STOP <= t < OJI1: return V((0, 0, 0))
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def place(t):
    ta = tw(t); tc = twos(ta)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    for k, (o, p0, d) in enumerate(DOORS):                                     # 自動ドア：河童が入る時だけ開く
        op = ramp(tc, 0.0, 0.35) * (1 - ramp(tc, 1.6, 0.5)) if tc < NEXT else 0.0
        o.location = p0 + V((0.85 * d * op, 0, 1.15))
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3) and not (STOP <= t < OJI1): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif MATA - 0.3 <= t < TAG: se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) and not (STOP <= t < OJI1) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 河童
    km, lean, arms, legs, side, kvis = kap_state(tc)
    kvis = kvis and t < NEXT - 0.05
    show(KAP, kvis); KAP.matrix_world = km
    KUP.location = (0, 0, HIP); KUP.rotation_euler = (math.radians(-lean), 0, 0)
    for sd, nm in ((-1, "R"), (1, "L")):
        fwd, out = arms[nm]; ARM[sd].rotation_euler = (math.radians(-fwd), math.radians(-out * sd), 0)
        LEG[sd].rotation_euler = (math.radians(legs[nm]), math.radians(-side[nm] * sd), 0)
    BEAKJ.rotation_euler = (math.radians(22 if mouth("kappa", t) else 0), 0, 0)
    set_face(FACE_M, A("face_kappa_%s.png" % kap_face(ta)))
    w = water(ta); WATER.hide_render = not kvis or w < 0.04
    WATER.scale = (0.4 + 0.6 * w, 0.4 + 0.6 * w, 1.0)
    bpy.context.view_layer.update()
    dish = KUP.matrix_world @ V((0, -0.02, z(DISHZ) + 0.02))
    fwd = (KUP.matrix_world.to_3x3() @ V((0, 0, 1))).normalized()               # お皿の向き（おじぎすると前を向く）
    for k, dr in enumerate(DROPS):
        on = False
        for s in SPILL:
            dt = ta - s
            if 0 <= dt < 0.55:
                rng = __import__("random").Random(int(s * 100) + k)
                v = fwd * rng.uniform(1.2, 2.2) + V((rng.uniform(-0.6, 0.6), rng.uniform(-0.3, 0.3), rng.uniform(0.2, 1.0)))
                p = dish + v * dt + V((0, 0, -4.9 * dt * dt))
                if p.z > 0.02: dr.location = p; on = True
        dr.hide_render = not on or not kvis
    nsp = sum(1 for s in SPILL if ta >= s + 0.35)
    PUDDLE.hide_render = not kvis
    pr = 0.14 + 0.055 * nsp + 0.04 * ramp(ta, 0, ARRIVE)
    PUDDLE.location = (KAP0.x, KAP0.y + 0.15, 0.004); PUDDLE.scale = (pr * 1.3, pr, 1)
    if ta < ARRIVE * 0.6: PUDDLE.hide_render = True
    for k, st in enumerate(STEPS):                                               # ぬれた足あと（入口からカウンターまで）
        u = (k + 0.5) / len(STEPS); p = KAP_IN.lerp(KAP0, u)
        tk = ARRIVE * u
        st.location = (p.x + 0.09 * (1 if k % 2 else -1), p.y, 0.003)
        st.hide_render = ta < tk or t >= NEXT - 0.05
    # お冷（ペットボトル）：お皿の上から、そそぐ
    pour = MIZU - 0.1 <= ta < MIZU + 1.5
    for o in [BOTTLE] + list(BOTTLE.children): o.hide_render = not pour
    STREAM.hide_render = not (MIZU + 0.3 <= ta < MIZU + 1.35)
    if pour:
        tip = dish + V((0.0, 0.16, 0.36))
        BOTTLE.matrix_world = Matrix.Translation(tip) @ Matrix.Rotation(math.radians(135), 4, "X") @ Matrix.Translation(V((0, 0, -0.27)))
        mid = (tip + dish) / 2; ln = (tip - dish).length
        STREAM.matrix_world = Matrix.Translation(mid) @ (tip - dish).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal(V((1, 1, ln, 1)))
    # 次の客の影
    nb = t >= NEXT - 0.05
    show(BABA, nb)
    u = ramp(t, NEXT, 0.9); bp = V((-1.8, -6.8, 0)).lerp(V((1.4, -6.8, 0)), u)
    BABA.matrix_world = Matrix.Translation(bp + V((0, 0, 0.04 * abs(math.sin(t * 22))))) @ rot_to(V((1, 0.25, 0)).normalized()) @ Matrix.Rotation(math.radians(-28), 4, "X") @ Matrix.Scale(0.88, 4)
    BLOB_REI.location = (REI0.x, REI0.y, 0.003); BLOB_SHIN.location = (SHIN0.x, SHIN0.y, 0.004)
    BLOB_KAP.location = (km.translation.x, km.translation.y, 0.005); BLOB_KAP.hide_render = not kvis
    if STAGE == "light":
        GLOW.location = KUP.matrix_world @ V((0, 0.5, 0.7)); GLOW.data.energy = 25
        BACKLIT.hide_render = not nb
        for nd in BACKLIT.active_material.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Strength"].default_value = 2.5
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.7, 0.9, 1.0); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(FIGHT_T, 0.5), (HARI - 0.5, 0.6), (SHIRI + 1.3, 0.5)] + [(s, 0.5) for s in SPILL[:3]] + [(KO, 0.8)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(KYU, KYU + 1.4), (MIZU + 1.2, MATA - 0.7)]
SPEED = [(HARI - 0.8, HARI + 0.2), (NEXT, END)]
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
