"""
create_kb24.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第24話「30名様、ご来店」（幽霊のなかま）
  python create_kb24.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型A 格闘。第23話の幽霊が、なかまを連れて閉まったドアをすりぬけて来る → 「なかまです」→ 隠れ異常の答え（たなの上の小さい幽霊）
  → うらめしや×30・ぐるぐる（幽霊の技）→ PINCH → 「最後尾は、こちらです」（接客技⑧）一瞬で一列 → 「お一人様、お茶1本まで」（接客技⑨）
  → 一人ずつお茶を受け取り、天井へ抜けて帰る → K.O. → 「また来ます」→ 「30名様。お茶は31本」「1人、多い」→ またたきの間だけ、シンの後ろに女
  → 決め台詞 → §19 C1＋F1：閉まったドアの外に、次の客の黒い影（頭にお皿・くちばし・こうら）。小物に文字は入れない。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb24_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB24" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb24_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB24 as KB21
    LINES = [list(l) for l in KB21]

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

HOLD = {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))}
REI_POSES = {
    "idle": None,
    "give": HOLD,                                                                 # お茶を差し出す
    "point": {"R": ((-0.24, 0.2, 1.3), (-0.36, 0.46, 1.42))},           # 最後尾は、こちらです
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
# ---- 幽霊（新キャラ）：白い着物・長い黒髪・額に三角の布（天冠）・足のかわりに、すそが細くなって消える。いつも少し浮いている
YC = {"blazer": (0.94, 0.95, 0.98), "shirt": (0.97, 0.97, 1.0), "skirt": (0.94, 0.95, 0.98), "ribbon": (0.94, 0.95, 0.98),
      "skin": (0.9, 0.93, 0.98)}
YUREI_POSES = {"idle": {"R": ((-0.17, 0.04, 1.0), (-0.15, 0.1, 0.84)), "L": ((0.17, 0.04, 1.0), (0.15, 0.1, 0.84))},
               "urami": {"R": ((-0.16, 0.2, 1.15), (-0.11, 0.38, 1.12)), "L": ((0.16, 0.2, 1.15), (0.11, 0.38, 1.12))},   # うらめしや（手首をたらす）
               "touch": {"R": ((-0.16, 0.24, 1.25), (-0.08, 0.47, 1.38)), "L": ((0.17, 0.04, 1.0), (0.15, 0.1, 0.84))},  # 右手を、レイのほおへ
               "hold": {"R": ((-0.17, 0.18, 1.04), (-0.045, 0.25, 1.1)), "L": ((0.17, 0.18, 1.04), (0.045, 0.25, 1.1))}}  # お茶を両手で
HAIRM_Y = ST.cmat("yureihair", (0.05, 0.05, 0.08), shade=(0.02, 0.02, 0.04), gloss=0.35)
KIMONO = ST.cmat("yureikimono", (0.94, 0.95, 0.98), shade=(0.7, 0.74, 0.86))
EDGE = ST.cmat("yureiedge", (0.6, 0.63, 0.75))
def build_yurei(nm, arms):
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.05, 0.05, 0.08), face="yurei", ponytail=False, arms=arms); recolor(r_, YC, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_leg", nm + "_sock", nm + "_shoe", nm + "_ribbon", nm + "_skirt")):
            o.hide_render = True; o.name = "hidden_" + o.name
    # 着物のすそ：腰から下へ細くなって、先は消える（足がない）
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.03, radius2=0.17, depth=0.66, location=(0, -0.04, 0.55), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = nm + "_hem"; o.data.materials.append(KIMONO); bpy.ops.object.shade_smooth(); o.parent = r_
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006
    for sd in (-1, 1):                                                 # 着物のえりの合わせ（V字の線）
        o = ST.bx(nm + "_eri", (0, 0, 0), (0.014, 0.006, 0.2), EDGE); o.parent = r_; o.location = (0.035 * sd, 0.118, 1.17)
        o.rotation_euler = (math.radians(-8), math.radians(22 * sd), 0)
    o = ST.bx(nm + "_obi", (0, 0, 0), (0.25, 0.22, 0.06), EDGE); o.parent = r_; o.location = (0, 0, 0.95)            # 細い帯
    # 長い黒髪（背中と、顔の横にまっすぐたれる）
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.1, 1.22)); o = bpy.context.object; o.name = nm + "_longhair"
    o.scale = (0.27, 0.07, 0.62); o.data.materials.append(HAIRM_Y); o.parent = r_
    bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.03; bv.segments = 3
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.118 * sd, 0.03, 1.24)); o = bpy.context.object; o.name = nm + "_sidehair"
        o.scale = (0.035, 0.09, 0.5); o.data.materials.append(HAIRM_Y); o.parent = r_
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.012; bv.segments = 2
    # 額の三角の布（天冠）
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.045, radius2=0.0, depth=0.008, location=(0, 0.118, 1.535), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object; o.name = nm + "_tenkan"; o.rotation_euler = (math.radians(90), math.radians(90), 0)
    o.data.materials.append(KIMONO); o.parent = r_
    return r_
YUREI = {pn: build_yurei("yurei_" + pn, arms) for pn, arms in YUREI_POSES.items()}
MINI = build_yurei("mini_yurei", YUREI_POSES["idle"])
def dup(root):
    """同じメッシュを使いまわした複製（幽霊のなかま・お茶）"""
    def cp(o, parent):
        n = o.copy(); bpy.context.collection.objects.link(n); n.parent = parent
        for c in o.children: cp(c, n)
        return n
    return cp(root, None)
NC = 15                                                     # 見える「なかま」（残りは、ドアの外の列）
CROWD = [{pn: dup(YUREI[pn]) for pn in ("idle", "urami", "hold")} for _ in range(NC)]
# ---- またたきの間だけ、シンの後ろに立つ女（髪で顔が見えない）＝31人目
HAIRM_K = ST.cmat("kamihair", (0.02, 0.02, 0.03), shade=(0.0, 0.0, 0.01), gloss=0.2)
ONNA = dup(YUREI["idle"])
bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = "onna_veil"; o.scale = (0.25, 0.06, 0.62)
o.data.materials.append(HAIRM_K); o.parent = ONNA; o.location = (0, 0.15, 1.27)
bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.03; bv.segments = 3
# ---- 小物：あったかいお茶（文字は入れない。緑の缶）
def mat(name, col, **k): return ST.cmat(name, col, **k)
def cyl(name, r, h, m, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
TEA = bpy.data.objects.new("prop_tea", None); bpy.context.collection.objects.link(TEA)
o = cyl("prop_tea_body", 0.033, 0.12, mat("tea_green", (0.2, 0.55, 0.3), gloss=0.5)); o.parent = TEA; o.location = (0, 0, 0.06)
o = cyl("prop_tea_band", 0.0335, 0.03, mat("tea_band", (0.93, 0.88, 0.7))); o.parent = TEA; o.location = (0, 0, 0.07)
o = cyl("prop_tea_top", 0.028, 0.008, mat("tea_top", (0.75, 0.75, 0.78), gloss=0.8)); o.parent = TEA; o.location = (0, 0, 0.124)
TEAS = [dup(TEA) for _ in range(NC)]
REITEA = dup(TEA)
for tt in TEAS:
    for c in tt.children: c.name = "prop_" + c.name
# ---- 次の客の影（§19 C1）：頭にお皿・くちばし・背中にこうら・水かき。真っ黒のシルエット
KAP = bpy.data.objects.new("kappa", None); bpy.context.collection.objects.link(KAP)
KM = ST.cmat("kappasil", (0.01, 0.012, 0.015), shade=(0.0, 0.0, 0.0), rim=0.0)
def kp(o, loc, sc=(1, 1, 1), rot=(0, 0, 0)):
    o.parent = KAP; o.location = loc; o.scale = sc; o.rotation_euler = rot; o.data.materials.append(KM); bpy.ops.object.shade_smooth(); return o
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.26, segments=24, ring_count=12); kp(bpy.context.object, (0, 0, 0.62), (1.0, 0.85, 1.25))       # 体
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, segments=24, ring_count=12); kp(bpy.context.object, (0, 0.02, 1.08))                       # 頭
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.17, depth=0.03); kp(bpy.context.object, (0, 0.0, 1.26), rot=(math.radians(-12), 0, 0))  # お皿
bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.022); kp(bpy.context.object, (0, 0.0, 1.27), rot=(math.radians(-12), 0, 0))   # お皿のふち（ぎざぎざの髪）
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.07, radius2=0.0, depth=0.16); kp(bpy.context.object, (0.0, 0.2, 1.04), rot=(math.radians(-80), 0, 0))  # くちばし
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.27, segments=24, ring_count=12); kp(bpy.context.object, (0.0, -0.16, 0.7), (1.0, 0.55, 1.2))      # こうら
for sd in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.045, depth=0.42); kp(bpy.context.object, (0.28 * sd, 0.05, 0.62), rot=(0, math.radians(-25 * sd), 0))   # 腕
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.08, radius2=0.0, depth=0.04); kp(bpy.context.object, (0.38 * sd, 0.06, 0.4), rot=(0, 0, math.radians(90)))  # 水かき
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.06, depth=0.34); kp(bpy.context.object, (0.11 * sd, 0, 0.17))                                       # 足
# 影が見えるよう、外のうしろを明るく（街灯の光の板）
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, -7.6, 1.3), rotation=(math.radians(90), 0, 0)); BACKLIT = bpy.context.object; BACKLIT.name = "backlit"
BACKLIT.scale = (3.2, 2.6, 1); em = bpy.data.materials.new("backlit_m"); em.use_nodes = True; nt = em.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (0.75, 0.82, 0.95, 1); e_.inputs["Strength"].default_value = 0.0
nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); BACKLIT.data.materials.append(em); BACKLIT.visible_shadow = False
BACK_EM = e_
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "kappa"))]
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
GLOW = light("POINT", "glow", (0, 0, 1), 25, (0.55, 0.7, 1.0), LIGHT_RIG); GLOW.data.use_shadow = False; GLOW.data.shadow_soft_size = 0.3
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "yurei_", "mini_", "onna_", "kappa")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_steam", "backlit"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "yurei_")): return 0.0045
    if n.startswith("mini_"): return 0.0012
    if n.startswith("prop_"): return 0.003
    if n.startswith("kappa"): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

YUREI_FACE = {pn: bpy.data.materials["yurei_%s_facemat" % pn] for pn in YUREI}
MINI_FACE = bpy.data.materials["mini_yurei_facemat"]
FIGHT_T = URA - 0.3

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
LEAD0 = V((1.7, 1.95, 0))                                    # 先頭の幽霊（第23話）：カウンターの前
LEAD_SIDE = V((0.45, 1.6, 0))                                # 列のあいだは、わきで見ている
MINI_P = V((0.95, 4.42, 2.3))                                # 前回の隠れ異常：レジ奥のたなの上（まだいる）
CTR = V((1.65, 2.75, 0))                                     # ぐるぐるの中心（レイのまわり）
rr = __import__("random").Random(24)
SPREAD = []                                                  # 入ってきて、店いっぱいに広がる位置
for k in range(NC):
    SPREAD.append(V((rr.uniform(-1.8, 3.4), rr.uniform(-3.6, 1.2), 0)))
SPREAD.sort(key=lambda p: -p.y)
ENTRY = [V((rr.uniform(0.7, 2.3), -5.6 - 0.35 * k, 0)) for k in range(NC)]   # ドアの外から
QSTEP = 0.52
def qpos(i): return V((1.68, 1.85 - QSTEP * i, 0))          # 列：カウンターの前から、ドアの外まで
def fz(t, k=0): return 0.22 + 0.03 * math.sin(t * 2.2 + k * 1.3)
SNAP = SAIKO + 1.0                                           # 一瞬で一列に並ぶ
GO = CHA + 0.7                                               # 列が進みはじめる（先頭がお茶を受け取って、天井へ）
GO_END = KO - 0.05
QSPEED = (NC - 1) * QSTEP / (GO_END - GO - 0.35)
def crowd_state(t, k):
    """なかま k の (位置, ポーズ, 向き, 見えるか, お茶を持つか)"""
    tin = IKKI + 0.17 * k
    if t < URA - 0.2:                                                            # 入ってくる → 広がる
        u = ramp(t, tin, 1.6); p = ENTRY[k].lerp(SPREAD[k], u)
        return p, "idle", flat(p, REI0) if u > 0.5 else PY, True, False
    if t < GURU:                                                                 # うらめしや（全員で）
        p = SPREAD[k].lerp(SPREAD[k].lerp(CTR, 0.25), ramp(t, URA - 0.2, 0.8))
        return p, "urami", flat(p, REI0), True, False
    if t < SNAP:                                                                 # ぐるぐる：レイのまわりを回る
        p0 = SPREAD[k].lerp(CTR, 0.25)
        a0 = math.atan2(p0.y - CTR.y, p0.x - CTR.x); rad = 0.75 + 0.35 * (k % 3)
        u = ramp(t, GURU, 0.6); ang = a0 + (t - GURU) * (3.2 + 0.25 * (k % 4))
        pc = CTR + V((math.cos(ang) * rad, math.sin(ang) * rad, 0))
        p = p0.lerp(pc, u); tang = V((-math.sin(ang), math.cos(ang), 0))
        return p, "urami", tang if u > 0.5 else flat(p, REI0), True, False
    s = qpos(k + 1)                                                              # 列（先頭の幽霊は、わきにいる）
    if t < SNAP + 0.22:
        g = crowd_state(SNAP - 0.001, k)[0]; p = g.lerp(s, ease((t - SNAP) / 0.22))
        return p, "idle", PY, True, False
    if t < GO: return s, "idle", PY, True, False
    y = s.y + QSPEED * (t - GO); front = qpos(0).y
    if y < front: return V((s.x, y, 0)), "idle", PY, True, False
    up = (t - GO) - (front - s.y) / QSPEED                                       # 先頭でお茶を受け取って、天井へぬける
    p = V((s.x, front, 0.0)) + V((0, 0.0, up * 3.2))
    return p, "hold", PY, up * 3.2 < 3.0, True
def lead_state(t):
    if t < NAKAMA - 0.3:
        u = ramp(t, 0.0, NAKAMA - 0.4); p = V((1.6, -5.3, 0)).lerp(LEAD0, ease(u) * 0.5 + 0.5 * u)
        return p, "idle", PY if u < 0.3 else flat(p, REI0), False
    if t < URA - 0.2: return LEAD0, "idle", flat(LEAD0, REI0), False
    if t < SNAP: return LEAD0, "urami", flat(LEAD0, REI0), False
    if t < MATA - 0.6:
        p = LEAD0.lerp(LEAD_SIDE, ramp(t, SNAP, 0.22)); return p, ("hold" if t > KO - 0.3 else "idle"), flat(p, REI0), t > KO - 0.3
    if t < MATA + 1.0:
        p = LEAD_SIDE.lerp(LEAD0, ramp(t, MATA - 0.6, 0.5)); return p, "hold", flat(p, REI0), True
    p = LEAD0.lerp(V((1.5, -5.9, 0)), ramp(t, MATA + 1.0, 3.2)); return p, "hold", flat(p, V((1.5, -5.9, 0))), True
def rei_state(t):
    if SAIKO + 0.2 <= t < SNAP + 0.6: pn = "point"
    elif CHA + 0.2 <= t < KO: pn = "give"
    else: pn = "idle"
    look = flat(REI0, LEAD0)
    if t >= TAG: look = flat(REI0, LEAD0).lerp(NY, 0.4).normalized()
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    fl = (IKKI <= t < NAKAMA) or (MIMI <= t < SAIKO) or (NARA <= t < NARA + 1.4)
    pn = "flail" if fl else "idle"
    hop = 0.05 * abs(math.sin(10 * t)) if fl else 0.0
    look = flat(SHIN0, LEAD0)
    if t >= TAG: look = flat(SHIN0, REI0).lerp(NY, 0.5).normalized()
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
STING = OOI + 0.7
def onna_on(t): return STING - 0.1 <= t < STING + 0.75 and math.floor(t * 12 + 1e-6) % 2 == 0   # 画面が暗い時だけ
ONNA_P = V((3.35, 3.85, 0))
def yurei_face(t):
    tk = mouth("yurei", t)
    if talking("yurei", t): return "talk" if tk else "base"
    if SNAP <= t < SNAP + 1.0: return "shock"
    return "blink" if blink(t, 5) else "base"
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def lead_head(t):
    p, _, _, _ = lead_state(twos(t)); return p + V((0, 0, fz(t) + 1.44))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.3, -1.2, 1.75)), V((1.4, -5.0, 1.3)), 24)                      # 入口の内側：閉まったドアから、ぞろぞろ
SHELF_CAM = (V((1.1, 3.72, 2.28)), MINI_P + V((0, 0, 0.13)), 38)                 # 前回の答え：たなの上の小さい幽霊
FIGHT_CAM = (V((3.5, 3.95, 2.3)), V((1.0, -0.6, 1.0)), 22)                      # レジの奥から、店いっぱいの幽霊
URA_CAM = (V((1.5, 4.15, 2.5)), V((1.3, -0.5, 0.95)), 22)                       # レイの頭ごし：うらめしや×30
GURU_CAM = (V((3.8, 0.2, 2.6)), V((1.65, 2.7, 1.1)), 24)                        # ななめ上：レイのまわりを回る
QUEUE_CAM = (V((3.3, 2.75, 2.45)), V((1.4, -2.6, 0.9)), 20)                     # レジのわきから：ドアの外まで一列
UP_CAM = (V((3.5, 0.8, 1.5)), V((1.6, 1.95, 1.75)), 22)                         # 列の先頭：お茶を受け取って、天井へ
OUT_CAM = (V((2.6, 2.9, 1.9)), V((1.5, -1.0, 1.1)), 22)
NEXT_CAM = (V((1.5, -3.0, 1.35)), V((1.5, -6.4, 1.05)), 26)                     # 閉まったドアの外の黒い影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NAKAMA - 0.1: return OPEN_CAM + ("open",)
    if t < ANS - 0.1:
        c = CU(lead_head(t), flat(LEAD0, REI0), 0.95, 0.12, -0.02, 28)                       # レイ側から、先頭の幽霊（うしろに、なかま）
        return c[0], c[1], c[2], "nakama"
    if t < URA - 0.9: return SHELF_CAM + ("shelf",)
    if t < URA + 0.05: return FIGHT_CAM + ("fight",)
    if t < MIMI - 0.1: return URA_CAM + ("ura",)
    if t < GURU - 0.1:
        c = CU(shin_head(t), flat(SHIN0, LEAD0), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "mimi"
    if t < SAIKO - 0.1: return GURU_CAM + ("guru",)
    if t < SNAP - 0.25:
        c = CU(rei_head(t), flat(REI0, LEAD0), 1.0, 0.12, -0.08, 28); return c[0], c[1] + V((0, 0, -0.12)), c[2], "saiko"
    if t < CHA - 0.1: return QUEUE_CAM + ("queue",)
    if t < GO + 0.1:
        c = CU(rei_head(t), flat(REI0, LEAD0), 1.0, -0.1, -0.1, 28); return c[0], c[1] + V((0, 0, -0.16)), c[2], "cha"
    if t < KO + 1.0: return UP_CAM + ("up",)
    if t < KAZU - 0.1:
        if t < MATA + 1.0:
            c = CU(lead_head(t), flat(LEAD0, REI0), 0.9, -0.1, -0.06, 28); return c[0], c[1] + V((0, 0, -0.08)), c[2], "mata"
        return OUT_CAM[0], lead_head(t).lerp(V((1.5, -5.0, 1.2)), 0.3) + V((0, 0, -0.2)), 24, "mata_out"
    if t < OOI - 0.1:
        c = CU(rei_head(t), flat(REI0, LEAD0), 1.0, 0.08, -0.05, 30); return c[0], c[1] + V((0, 0, -0.05)), c[2], "kazu"
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN0, LEAD0), 1.05, 0.05, -0.02, 30); return c[0], c[1] + V((0, 0, 0.02)), c[2], "ooi"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); c = CU(rei_head(t), flat(REI0, LEAD0).lerp(NY, 0.4), lerp(1.15, 1.0, u), -0.1, -0.05, 28)
        return c[0], c[1] + V((0, 0, -0.06)), c[2], "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
def shake(t):
    s = 0.0
    for a, g, d in ((URA + 1.2, 0.02, 0.4), (GURU + 0.6, 0.015, 0.3), (KO, 0.02, 0.4), (STING, 0.012, 0.3)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0, 0, 1.15))                     # ドアは開かない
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
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif OOI <= t < TAG: se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 先頭の幽霊（第23話）
    lp, lpose, llook, ltea = lead_state(tc)
    ym = Matrix.Translation(lp + V((0, 0, fz(t)))) @ rot_to(llook)
    lnear = (lp + V((0, 0, 1.2)) - cp).length < 0.75
    for pn, r_ in YUREI.items():
        on = pn == lpose and t < KAZU and not lnear; show(r_, on)
        if on: r_.matrix_world = ym
    set_face(YUREI_FACE[lpose], A("face_yurei_%s.png" % yurei_face(t)))
    ltea = ltea and t < KAZU
    for o in [TEA] + list(TEA.children): o.hide_render = not ltea
    rt = rpose == "give"                                                          # レイの手のお茶
    for o in [REITEA] + list(REITEA.children): o.hide_render = not rt
    if rt: REITEA.matrix_world = rm @ Matrix.Translation(V((0, 0.46, 1.2)))
    if ltea: TEA.matrix_world = ym @ Matrix.Translation(V((0, 0.27, 1.02)))
    # なかま
    for k, cr in enumerate(CROWD):
        p, pose, lk, vis, tea = crowd_state(tc, k)
        m_ = Matrix.Translation(p + V((0, 0, fz(t, k)))) @ rot_to(lk)
        near = (p + V((0, 0, 1.2)) - cp).length < 0.75                          # カメラの目の前を通る幽霊は消す
        for pn, r_ in cr.items():
            on = vis and pn == pose and t < MATA + 1.0 and not near; show(r_, on)
            if on: r_.matrix_world = m_
        tt = TEAS[k]
        for o in [tt] + list(tt.children): o.hide_render = not (vis and tea and t < MATA + 1.0)
        if vis and tea: tt.matrix_world = m_ @ Matrix.Translation(V((0, 0.27, 1.02)))
    show(ONNA, onna_on(t))
    ONNA.matrix_world = Matrix.Translation(ONNA_P + V((0, 0, 0.12))) @ rot_to(flat(ONNA_P, cp))
    MINI.matrix_world = Matrix.Translation(MINI_P + V((0, 0, 0.02 * math.sin(t * 2.6)))) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Diagonal(V((0.17, 0.17, 0.17, 1)))
    set_face(MINI_FACE, A("face_yurei_%s.png" % ("blink" if blink(t, 11) else "base")))
    show(KAP, t >= NEXT - 0.05)
    KAP.matrix_world = Matrix.Translation(V((1.45, -6.1, 0.0))) @ Matrix.Rotation(math.radians(-70), 4, "Z")
    BLOB_REI.location = (REI0.x, REI0.y, 0.003); BLOB_SHIN.location = (SHIN0.x, SHIN0.y, 0.004)
    if STAGE == "light":
        GLOW.location = ym @ V((0, 0.35, 1.2)); GLOW.data.color = (0.55, 0.7, 1.0); GLOW.data.energy = 30
        if GO <= t < KO + 0.6:                                                   # 列の先頭：天井へぬける光
            GLOW.location = qpos(0) + V((0, 0, 2.2)); GLOW.data.color = (1.0, 0.88, 0.65); GLOW.data.energy = 120
        BACKLIT.hide_render = t < NEXT - 0.05
        for nd in BACKLIT.active_material.node_tree.nodes:
            if nd.type == "EMISSION": nd.inputs["Strength"].default_value = 2.5
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.55, 0.7, 1.0); RIM.data.energy = 160
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(FIGHT_T, 0.5), (URA + 1.2, 0.5), (GURU + 0.6, 0.5), (SAIKO + 1.2, 0.6), (KO, 0.8)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(NAKAMA, NAKAMA + 1.4), (OOI + 0.5, OOI + 1.6)]
SPEED = [(GURU, SAIKO - 0.1), (SNAP - 0.1, SNAP + 0.4)]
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

