"""
create_kb2.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第2話「ワタシ、キレイ？」（とんでも物理回）
  口裂け女の巨大バサミで店ごと上下まっぷたつ → 夜空の下で格ゲー。ポマード（物理の文字）／おでん百連串／べっこう飴／レジ・アッパーで星に。
  python create_kb2.py [--samples 12] [--thr 0.06] [--res 0.667] [--test 24,100,...]
  2コマ打ち：偶数コマだけ描いて、奇数コマは前のコマを複製（メタは毎コマ）
"""
import os, sys, math, json, time, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
import s2_world as W, s3_toon as T, blk_hair as H
from kb2_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "12")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.667"))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB2" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.75
LINES = json.load(open(os.path.join(HERE, "kb2_lines.json"), encoding="utf-8"))
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def lerp(a, b, u): return a + (b - a) * u
V = Vector

# ---------------------------------------------------------------- 世界（夜）
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]; BG.inputs["Color"].default_value = (0.01, 0.015, 0.04, 1); BG.inputs["Strength"].default_value = 0.4
sc.render.use_freestyle = True
try: sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.3 * RS / 0.75
except Exception: pass
try:
    fs_ = bpy.context.view_layer.freestyle_settings; ls_ = fs_.linesets[0] if fs_.linesets else fs_.linesets.new("ls")
    ls_.select_by_visibility = True; ls_.select_silhouette = True; ls_.select_border = False; ls_.select_crease = False
    if ls_.linestyle is None: ls_.linestyle = bpy.data.linestyles.new("ls")
    ls_.linestyle.color = (0.03, 0.04, 0.05); ls_.linestyle.thickness = 1.5
except Exception as ex: print("freestyle", ex)

def emat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = s
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); return m
def imat(name, path, rough=0.5, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = rough
    if emit: nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m
def plane(name, loc, size, m, rot=(math.pi / 2, 0, 0), parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); p = bpy.context.object; p.name = name
    p.scale = (size[0], size[1], 1); p.data.materials.append(m)
    if parent: p.parent = parent
    return p
A = lambda n: os.path.join(HERE, "s3_assets", n)

# ---------------------------------------------------------------- 店（x -4〜4, y -5〜4.6, 天井 2.8）
X0, X1, Y0, Y1, ZC = -4.0, 4.0, -5.0, 4.6, 2.8
floor_m = W.mat("tile", (0.78, 0.8, 0.8), 0.25, noise=(30.0, 0.05))
W.box("floor", (0, (Y0 + Y1) / 2, -0.01), (X1 - X0, Y1 - Y0, 0.02), floor_m)
# 床の目地（タイル）
grout = W.mat("grout", (0.55, 0.57, 0.58), 0.6)
for k in range(int(X0 * 2), int(X1 * 2) + 1): W.box("gx", (k / 2, (Y0 + Y1) / 2, 0.0005), (0.01, Y1 - Y0, 0.002), grout)
for k in range(int(Y0 * 2), int(Y1 * 2) + 1): W.box("gy", (0, k / 2, 0.0005), (X1 - X0, 0.01, 0.002), grout)
wallm = W.mat("wall", (0.86, 0.88, 0.86), 0.7)
W.box("ceil", (0, (Y0 + Y1) / 2, ZC + 0.02), (X1 - X0, Y1 - Y0, 0.04), W.mat("ceilm", (0.9, 0.9, 0.9), 0.8))
W.box("wallL", (X0 - 0.05, (Y0 + Y1) / 2, ZC / 2), (0.1, Y1 - Y0, ZC), wallm)
W.box("wallR", (X1 + 0.05, (Y0 + Y1) / 2, ZC / 2), (0.1, Y1 - Y0, ZC), wallm)
W.box("wallB", (0, Y1 + 0.05, ZC / 2), (X1 - X0, 0.1, ZC), wallm)
# 正面：ガラス（外は夜）と自動ドア
gl = W.glass()
fr_m = W.mat("frame", (0.6, 0.62, 0.64), 0.3, 0.8)
W.box("frontlow", (0, Y0, 0.25), (X1 - X0, 0.12, 0.5), W.mat("frontlowm", (0.2, 0.55, 0.3), 0.5))
W.box("fronttop", (0, Y0, ZC - 0.2), (X1 - X0, 0.12, 0.4), fr_m)
for x in (-4.0, -2.0, 0.6, 2.4, 4.0): W.box("mull", (x, Y0, ZC / 2), (0.06, 0.12, ZC), fr_m)
for xa, xb in ((-4.0, -2.0), (-2.0, 0.6), (2.4, 4.0)):
    b_ = W.box("win", ((xa + xb) / 2, Y0, 1.4), (xb - xa, 0.02, 1.8), gl); b_.visible_shadow = False
DOORS = []
for k, (x, d) in enumerate(((1.05, -1), (1.95, 1))):
    o = W.box("door%d" % k, (x, Y0 + 0.02, 1.15), (0.9, 0.03, 2.3), gl); o.visible_shadow = False
    W.box("doorfr", (0, 0, 1.15), (0.9, 0.05, 0.05), fr_m, parent=o).location = (0, 0, 1.15)
    DOORS.append((o, V((x, Y0 + 0.02, 0.0)), d))
plane("sign", (1.5, Y0 + 0.07, ZC - 0.2), (2.2, 0.5), imat("signm", A("kb_sign.png"), emit=0.6), rot=(math.pi / 2, 0, math.pi))
plane("poster", (-3.0, Y0 + 0.05, 1.5), (0.5, 0.7), imat("posterm", A("kb_poster.png"), emit=0.15), rot=(math.pi / 2, 0, math.pi))
# 外（夜の駐車場と街灯）
W.box("outside", (0, Y0 - 3.0, -0.02), (14, 6, 0.02), W.mat("asphalt", (0.03, 0.03, 0.035), 0.6))
W.box("outwall", (0, Y0 - 6.0, 2), (14, 0.2, 4), emat("nightsky", (0.01, 0.02, 0.06), 1.0))
for x in (-3.0, 3.5):
    W.cyl("pole", (x, Y0 - 4.0, 1.8), 0.04, 3.6, fr_m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(x, Y0 - 4.0, 3.6)); s_ = bpy.context.object; s_.data.materials.append(emat("lamp", (1.0, 0.7, 0.4), 12))
# 天井の蛍光灯（光る板）と、実際の照明（面光源）
tube = emat("tube", (0.9, 0.96, 1.0), 4.0)
TUBES = []
for x in (-2.8, -1.0, 0.8, 2.6):
    for y in (-3.6, -1.6, 0.4, 2.4, 4.0):
        o = W.box("tube", (x, y, ZC - 0.02), (0.25, 1.2, 0.03), tube); o.visible_shadow = False; TUBES.append(o)
LIGHTS = []
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        l = bpy.data.lights.new("ceil", "AREA"); l.size = 2.2; l.energy = 150; l.color = (0.88, 0.94, 1.0)
        lo = bpy.data.objects.new("ceil", l); bpy.context.collection.objects.link(lo); lo.location = (x, y, ZC - 0.1); LIGHTS.append(l)
# ---- レジカウンター
ctr_m = W.mat("ctr", (0.92, 0.92, 0.9), 0.5); top_m = W.mat("ctrtop", (0.55, 0.42, 0.3), 0.35, noise=(8.0, 0.08))
green = W.mat("green", (0.12, 0.5, 0.22), 0.4)
W.box("counter", (1.9, 2.6, 0.48), (3.4, 0.7, 0.96), ctr_m)
W.box("ctrtop", (1.9, 2.6, 0.98), (3.5, 0.8, 0.05), top_m, bevel=0.01)
W.box("ctrstripe", (1.9, 2.245, 0.8), (3.4, 0.02, 0.12), green)
W.box("reg", (1.05, 2.75, 1.07), (0.42, 0.36, 0.14), W.mat("regm", (0.15, 0.16, 0.18), 0.4))
W.box("regscr", (1.05, 2.8, 1.28), (0.34, 0.03, 0.24), emat("regscr", (0.3, 0.7, 1.0), 1.2), rot=(math.radians(-15), 0, 0))
W.box("reg2", (2.1, 2.75, 1.07), (0.42, 0.36, 0.14), W.mat("regm2", (0.15, 0.16, 0.18), 0.4))
W.box("regscr2", (2.1, 2.8, 1.28), (0.34, 0.03, 0.24), emat("regscr2", (0.3, 0.7, 1.0), 1.2), rot=(math.radians(-15), 0, 0))
hs = W.box("hotcase", (3.05, 2.6, 1.2), (0.7, 0.5, 0.4), gl); hs.visible_shadow = False
W.box("hotin", (3.05, 2.6, 1.02), (0.66, 0.46, 0.02), emat("hotin", (1.0, 0.55, 0.15), 3.0))
fried = W.mat("fried", (0.75, 0.42, 0.12), 0.6, noise=(40.0, 0.25))
rr = random.Random(2)
for k in range(10):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.04, location=(2.8 + rr.uniform(0, 0.5), 2.45 + rr.uniform(0, 0.3), 1.06))
    bpy.context.object.data.materials.append(fried)
hl = bpy.data.lights.new("hot", "POINT"); hl.energy = 25; hl.color = (1.0, 0.6, 0.25); hlo = bpy.data.objects.new("hot", hl); bpy.context.collection.objects.link(hlo); hlo.location = (3.05, 2.6, 1.3)
# レジ奥のたな（たばこ風の小箱）
W.box("backshelf", (1.9, 4.45, 1.6), (3.6, 0.25, 1.4), W.mat("bsh", (0.3, 0.3, 0.32), 0.5))
PRODCOL = [(0.9, 0.15, 0.1), (0.1, 0.4, 0.85), (0.95, 0.8, 0.1), (0.1, 0.6, 0.3), (0.95, 0.95, 0.95), (0.9, 0.4, 0.1), (0.5, 0.2, 0.6), (0.2, 0.2, 0.2), (0.95, 0.5, 0.6)]
PM = [W.mat("prod%d" % i, c, 0.45) for i, c in enumerate(PRODCOL)]
for row in range(4):
    for k in range(24):
        W.box("cig", (0.25 + k * 0.14, 4.3, 1.05 + row * 0.33), (0.11, 0.05, 0.16), PM[rr.randrange(len(PM))])
# ---- 冷蔵ケース（左の壁）
fr_in = emat("fridgein", (0.85, 0.95, 1.0), 2.0)
W.box("fridgeback", (X0 + 0.15, -0.5, 1.15), (0.1, 6.0, 2.3), fr_in)
W.box("fridgebody", (X0 + 0.45, -0.5, 2.45), (0.7, 6.0, 0.3), ctr_m)
for k in range(5):
    for y in range(28):
        yy = -3.4 + y * 0.21
        W.cyl("bottle", (X0 + 0.4, yy, 0.25 + k * 0.45 + 0.12), 0.045, 0.24, PM[rr.randrange(len(PM))])
    W.box("fshelf", (X0 + 0.45, -0.5, 0.12 + k * 0.45), (0.6, 6.0, 0.02), W.mat("fsh", (0.8, 0.8, 0.82), 0.3, 0.6))
for y in range(7):
    o = W.box("fdoor", (X0 + 0.8, -3.5 + 0.43 + y * 0.857, 1.15), (0.03, 0.84, 2.2), gl); o.visible_shadow = False
# ---- ゴンドラ（商品だな）2列
SHELF_ITEMS = []
for gx in (-0.75, -2.35):
    W.box("gond", (gx, -1.2, 0.75), (0.5, 4.2, 1.5), W.mat("gondm", (0.85, 0.86, 0.85), 0.5))
    W.box("gondtop", (gx, -1.2, 1.51), (0.62, 4.3, 0.03), green)
    for side in (-1, 1):
        for tier in range(4):
            z = 0.12 + tier * 0.36
            W.box("gsh", (gx + side * 0.32, -1.2, z), (0.16, 4.2, 0.02), W.mat("gshm", (0.8, 0.8, 0.82), 0.3, 0.6))
            y = -3.2
            while y < 0.8:
                w = rr.choice([0.12, 0.16, 0.2]); h = rr.choice([0.14, 0.2, 0.26])
                cupn = rr.random() < 0.3
                if cupn: o = W.cyl("item", (gx + side * 0.33, y, z + 0.01 + h / 2), w * 0.45, h, PM[rr.randrange(len(PM))], verts=12)
                else: o = W.box("item", (gx + side * 0.33, y, z + 0.01 + h / 2), (0.12, w, h), PM[rr.randrange(len(PM))])
                if gx == -0.75 and side == 1 and -1.6 < y < 0.6 and tier >= 1: SHELF_ITEMS.append(o)
                y += w + 0.02

# ================================================================ 第2話の追加
STORE_END = set(bpy.data.objects)          # ここまでが「店」
# ---- おでん鍋（カウンターの左はし）
odm = W.mat("odenpot", (0.6, 0.62, 0.64), 0.25, 0.9)
W.box("odenpot", (0.45, 2.6, 1.07), (0.42, 0.34, 0.16), odm)
W.box("odensoup", (0.45, 2.6, 1.14), (0.38, 0.3, 0.01), emat("soup", (0.85, 0.6, 0.25), 0.8))
# ---- 夜空（屋根がなくなったら見える）：星のドームと月
bpy.ops.mesh.primitive_uv_sphere_add(radius=90, segments=48, ring_count=24, location=(0, 0, 0)); DOME = bpy.context.object; DOME.name = "stars"
sm = bpy.data.materials.new("starsm"); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(A("kb_stars.png"))
em_ = nt.nodes.new("ShaderNodeEmission"); em_.inputs[1].default_value = 1.6
mx_ = nt.nodes.new("ShaderNodeMixRGB"); mx_.blend_type = "ADD"; mx_.inputs[0].default_value = 1.0; mx_.inputs[2].default_value = (0.008, 0.015, 0.05, 1)
nt.links.new(tx.outputs[0], mx_.inputs[1]); nt.links.new(mx_.outputs[0], em_.inputs[0])
oo = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em_.outputs[0], oo.inputs[0]); DOME.data.materials.append(sm)
DOME.visible_shadow = False; DOME.visible_diffuse = False
bpy.ops.mesh.primitive_uv_sphere_add(radius=3.5, location=(-25, 45, 40)); MOON = bpy.context.object; MOON.data.materials.append(emat("moon", (1.0, 0.95, 0.82), 6.0))
MOON.visible_shadow = False
ml = bpy.data.lights.new("moonlight", "SUN"); ml.energy = 0; ml.color = (0.62, 0.72, 1.0); ml.angle = 0.05
MLO = bpy.data.objects.new("moonlight", ml); bpy.context.collection.objects.link(MLO); MLO.rotation_euler = (math.radians(35), math.radians(-20), math.radians(160))
fill = bpy.data.lights.new("fill", "AREA"); fill.size = 6; fill.energy = 0; fill.color = (0.75, 0.82, 1.0)
FLO = bpy.data.objects.new("fill", fill); bpy.context.collection.objects.link(FLO); FLO.location = (1.0, 0.0, 4.5)

# ---------------------------------------------------------------- 店を上下に切る（斜めの平面）
CUT_P = V((0, 0, 2.0)); CUT_N = V((0.12, -0.05, 1.0)).normalized()
def sd(p): return (p - CUT_P).dot(CUT_N)
SKIP = ("floor", "gx", "gy", "outside", "outwall", "pole", "door", "doorfr", "stars", "moon")
TOP = bpy.data.objects.new("store_top", None); bpy.context.collection.objects.link(TOP)
TOPS = []
def bisect(o, keep_above):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    mi = o.matrix_world.inverted(); co = mi @ CUT_P; no = (o.matrix_world.to_3x3().transposed() @ CUT_N).normalized()
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=keep_above, clear_outer=not keep_above)
    cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut:
        try: bmesh.ops.holes_fill(bm, edges=cut, sides=0)
        except Exception: pass
    bm.to_mesh(me); bm.free(); me.update()
for o in list(STORE_END):
    if o.type != "MESH" or o.parent is not None or any(o.name.startswith(s) for s in SKIP): continue
    ds = [sd(o.matrix_world @ V(c)) for c in o.bound_box]
    if min(ds) >= 0: TOPS.append(o)
    elif max(ds) > 0:
        o2 = o.copy(); o2.data = o.data.copy(); bpy.context.collection.objects.link(o2)
        bisect(o, False); bisect(o2, True); TOPS.append(o2)
for o in [o for o in STORE_END if o.type == "LIGHT" and o.name.startswith("ceil")]: TOPS.append(o)
for o in TOPS:
    mw = o.matrix_world.copy(); o.parent = TOP; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
TOP_MESH = [o for o in TOPS if o.type == "MESH"]
print("cut: upper", len(TOPS))

# ---------------------------------------------------------------- ゴンドラ（x=-0.75 はポマードで倒れる。x=-2.35 の商品は竜巻に吸われる）
GP = bpy.data.objects.new("gond_piv", None); bpy.context.collection.objects.link(GP); GP.location = (-1.05, -1.2, 0)
CRASH, SWIRL = [], []
for o in list(STORE_END):
    if o.type != "MESH" or o.parent is not None: continue
    if o.name.startswith("item"):
        if abs(o.location.x + 0.75) < 0.45: CRASH.append(o)
        elif abs(o.location.x - (-2.35 + 0.33)) < 0.1 and o.location.z > 0.4 and -2.6 < o.location.y < 0.6: SWIRL.append(o)
    elif o.name.startswith(("gond", "gsh")) and abs(o.location.x + 0.75) < 0.45:
        mw = o.matrix_world.copy(); o.parent = GP; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
rr2 = random.Random(77)
CRASH_D = [(o, o.location.copy(), o.rotation_euler.copy(), V((rr2.uniform(-3.5, -0.5), rr2.uniform(-1.5, 1.5), rr2.uniform(0.5, 3.0))),
            V((rr2.uniform(-12, 12), rr2.uniform(-12, 12), rr2.uniform(-12, 12))), rr2.uniform(0, 0.15)) for o in CRASH]
SWIRL = SWIRL[:28]
SWIRL_D = [(o, o.location.copy(), o.rotation_euler.copy(), rr2.uniform(0, 2 * math.pi), rr2.uniform(1.1, 2.3), rr2.uniform(0.4, 2.6),
            V((rr2.uniform(-1.5, 3.2), rr2.uniform(-2.0, 1.8), 0.0)), V((rr2.uniform(-9, 9), rr2.uniform(-9, 9), rr2.uniform(-9, 9)))) for o in SWIRL]
# 床タイルの破片（竜巻ダッシュでめくれる）
CHIPS = []
for k in range(22):
    a = 2 * math.pi * k / 22 + rr2.uniform(-0.1, 0.1)
    o = W.box("chip", (0, 0, 0), (0.5, 0.5, 0.025), floor_m); o.hide_render = True
    CHIPS.append((o, a, rr2.uniform(0.6, 2.2), V((rr2.uniform(-8, 8), rr2.uniform(-8, 8), rr2.uniform(-8, 8))), V((rr2.uniform(-1.2, 3.4), rr2.uniform(-2.5, 1.8), 0.012)), rr2.uniform(0, 3)))

nol = bpy.data.collections.new("nolines"); sc.collection.children.link(nol)
def to_nol(o):
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    nol.objects.link(o)
try:
    ls_.select_by_collection = True; ls_.collection = nol; ls_.collection_negation = "EXCLUSIVE"
except Exception as ex: print("nolines", ex)
def fxmat(name, col, strength, alpha):
    """透ける発光（竜巻・衝撃波）"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 2.0
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs[1].default_value = 0.45; cr.inputs[2].default_value = 0.7; cr.inputs[3].default_value = 0.0; cr.inputs[4].default_value = 1.0
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = alpha
    mx = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(nz.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m, mul
# 竜巻リング
bpy.ops.mesh.primitive_torus_add(major_radius=1.5, minor_radius=0.42, major_segments=64, minor_segments=16); RING = bpy.context.object; RING.name = "tornado"
RING_M, RING_A = fxmat("tornm", (1.0, 0.25, 0.3), 3.0, 0.55); RING.data.materials.append(RING_M); RING.scale = (1, 1, 1.6); RING.visible_shadow = False; to_nol(RING)
# 衝撃波リング（アッパー・着地）
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.06, major_segments=64, minor_segments=8); WAVE = bpy.context.object; WAVE.name = "wave"
WAVE_M, WAVE_A = fxmat("wavem", (0.7, 0.9, 1.0), 6.0, 1.0); WAVE.data.materials.append(WAVE_M); WAVE.visible_shadow = False; to_nol(WAVE)
WAVE_M.node_tree.nodes["Noise Texture"].inputs["Scale"].default_value = 2.0

# ---------------------------------------------------------------- 人物
def cylp(name, loc, r, h, m, rot=(0, 0, 0), parent=None):
    o = W.cyl(name, (0, 0, 0), r, h, m, rot=rot); o.parent = parent; o.location = loc; return o
def pbr(root, cmap):
    for o in [root] + list(root.children_recursive):
        if o.type != "MESH": continue
        for i, m in enumerate(o.data.materials):
            if not (m and m.node_tree) or "facemat" in m.name: continue
            rp = [n for n in m.node_tree.nodes if n.type == "VALTORGB"]
            if not rp: continue
            key = m.name.split("_")[-1]
            c = cmap.get(key) or tuple(x ** 0.4545 for x in rp[0].color_ramp.elements[1].color[:3])
            lin = tuple(x ** 2.2 for x in c); sk = "skin" in m.name; hr = "hair" in m.name
            nm = W.mat(m.name + "_pbr", lin, 0.5 if sk else (0.36 if hr else 0.8), sss=0.25 if sk else 0.0)
            b = nm.node_tree.nodes["Principled BSDF"]
            if hr: b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Sheen Weight"].default_value = 0.4
            o.data.materials[i] = nm
def objs(r_): return [r_] + list(r_.children_recursive)
def show(r_, on):
    for o in objs(r_):
        if o.type in ("MESH", "CURVE"): o.hide_render = not on
def face_dir(o, p, d):
    o.location = p; o.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
UNI = {"blazer": (0.22, 0.6, 0.36), "skirt": (0.12, 0.13, 0.16), "ribbon": (0.95, 0.95, 0.95)}
STANCE = {"R": ((-0.22, 0.18, 1.08), (-0.14, 0.34, 1.18)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))}
REI_POSES = {
    "idle": None,
    "stance": STANCE,
    "eat": {"R": ((-0.18, 0.2, 1.15), (-0.05, 0.2, 1.42)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "shout": {"R": ((-0.2, 0.18, 1.3), (-0.08, 0.2, 1.5)), "L": ((0.2, 0.18, 1.3), (0.08, 0.2, 1.5))},
    "tongA": {"R": ((-0.18, 0.26, 1.2), (-0.08, 0.5, 1.28)), "L": ((0.2, 0.1, 1.08), (0.12, 0.2, 1.22))},
    "tongB": {"R": ((-0.08, 0.22, 1.2), (0.12, 0.42, 1.32)), "L": ((0.22, 0.0, 1.06), (0.26, -0.1, 0.9))},
    "candy": {"R": ((-0.16, 0.26, 1.24), (-0.12, 0.5, 1.3)), "L": ((0.2, 0.06, 1.05), (0.18, 0.14, 0.88))},
    "wind": {"R": ((-0.26, -0.12, 1.0), (-0.2, 0.02, 0.8)), "L": ((0.2, 0.18, 1.1), (0.08, 0.3, 1.15))},
    "upper": {"R": ((-0.22, 0.06, 1.5), (-0.16, 0.14, 1.9)), "L": ((0.22, -0.05, 1.08), (0.25, -0.15, 0.9))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.07, 0.07, 0.12), face="toki", ponytail=True, arms=arms)
    pbr(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = (r_, tx_)
SHIN = T.boy("shin", (0, 0, 0), hair=(0.35, 0.22, 0.14), face="yota"); pbr(SHIN[0], UNI)
bpy.context.view_layer.update()
SHAIR = bpy.data.objects.new("shin_hairgrp", None); bpy.context.collection.objects.link(SHAIR)
for o in list(SHIN[0].children):
    if o.name.startswith(("shin_bang", "shin_hair", "shin_tuft")):
        mw = o.matrix_world.copy(); o.parent = SHAIR; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
# 口裂け女：赤いコート、長い黒髪、白いマスク、巨大バサミ
KQ_POSES = {
    "idle": None,
    "hold": {"R": ((-0.2, 0.15, 1.12), (-0.14, 0.36, 1.16)), "L": ((0.2, 0.08, 1.08), (0.18, 0.1, 0.88))},
    "raise": {"R": ((-0.22, 0.05, 1.5), (-0.18, 0.12, 1.86)), "L": ((0.2, 0.1, 1.1), (0.2, 0.24, 0.98))},
    "run": {"R": ((-0.2, -0.2, 1.12), (-0.17, -0.42, 1.06)), "L": ((0.2, -0.2, 1.12), (0.17, -0.42, 1.06))},
    "clasp": {"R": ((-0.15, 0.18, 1.06), (-0.02, 0.28, 1.22)), "L": ((0.15, 0.18, 1.06), (0.02, 0.28, 1.22))},
    "hurt": {"R": ((-0.26, 0.0, 1.45), (-0.36, 0.05, 1.75)), "L": ((0.26, 0.0, 1.45), (0.36, 0.05, 1.75))},
}
KQ = {}
for pn, arms in KQ_POSES.items():
    r_, tx_ = T.girl("kq_" + pn, (0, 0, 0), hair=(0.02, 0.02, 0.025), face="kuchi", ponytail=False, arms=arms)
    pbr(r_, {"blazer": (0.72, 0.06, 0.08), "skirt": (0.35, 0.03, 0.05), "ribbon": (0.1, 0.1, 0.1), "sock": (0.08, 0.06, 0.06)})
    H.upgrade(r_, "kq_" + pn, [m for o in r_.children if o.name.startswith("kq_" + pn + "_hair") for m in o.data.materials][0], seed=53)
    r_.scale = (1.06, 1.06, 1.06)
    KQ[pn] = (r_, tx_)
# マスク（口もと）
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, segments=24, ring_count=12); MASK_O = bpy.context.object; MASK_O.name = "mask"
MASK_O.scale = (1.0, 0.45, 0.62); MASK_O.data.materials.append(W.mat("maskw", (0.93, 0.94, 0.95), 0.6)); bpy.ops.object.shade_smooth()
# 巨大バサミ（支点＝原点、刃は +y 方向）
SCI = bpy.data.objects.new("scissors", None); bpy.context.collection.objects.link(SCI)
steel = W.mat("steel", (0.45, 0.47, 0.52), 0.3, 0.7); redh = W.mat("redh", (0.6, 0.03, 0.05), 0.4)
BLADES = []
for s in (-1, 1):
    half = bpy.data.objects.new("sci_half", None); bpy.context.collection.objects.link(half); half.parent = SCI
    bm = bmesh.new()
    pts = [(0.0, -0.02), (0.05 * s, 0.0), (0.016 * s, 0.36), (0.0, 0.37)]
    for z in (-0.006, 0.006): [bm.verts.new((x, y, z)) for x, y in pts]
    bm.verts.ensure_lookup_table(); v = bm.verts
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new("blade"); bm.to_mesh(me); bm.free()
    bl = bpy.data.objects.new("blade", me); bpy.context.collection.objects.link(bl); bl.parent = half; me.materials.append(steel)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.01, location=(-0.04 * s, -0.1, 0)); ring = bpy.context.object; ring.parent = half
    ring.data.materials.append(redh)
    W.box("sci_arm", (-0.022 * s, -0.06, 0), (0.016, 0.1, 0.012), steel, parent=half).location = (-0.022 * s, -0.06, 0)
    BLADES.append((half, s))
W.cyl("sci_pin", (0, 0, 0), 0.012, 0.03, redh).parent = SCI
def sci_set(loc, fwd, up, scale, opening):
    """fwd：刃の向き、up：刃の面の法線、opening：開き（ラジアン）"""
    m = Matrix((fwd.cross(up).normalized(), fwd.normalized(), up.normalized())).transposed()
    SCI.matrix_world = Matrix.Translation(loc) @ m.to_4x4() @ Matrix.Scale(scale, 4)
    for half, s in BLADES: half.rotation_euler = (0, 0, -s * opening / 2)
def sci_show(on):
    for o in SCI.children_recursive:
        if o.type == "MESH": o.hide_render = not on
# 肉まん・べっこう飴
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0)); BUN = bpy.context.object; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(W.mat("bun", (0.97, 0.95, 0.9), 0.7, sss=0.2)); bpy.ops.object.shade_smooth()
STEAM = []
for k in range(0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, segments=12, ring_count=6); s_ = bpy.context.object
    s_.data.materials.append(fxmat("steam%d" % k, (1, 1, 1), 1.2, 0.5)[0]); to_nol(s_); s_.visible_shadow = False; STEAM.append(s_)
CANDY_O = W.cyl("candy", (0, 0, 0), 0.065, 0.012, emat("ame", (1.0, 0.55, 0.08), 3.0), rot=(math.pi / 2, 0, 0), verts=32)
cylp("candystick", (0, 0, -0.1), 0.005, 0.16, W.mat("stick", (0.95, 0.93, 0.85), 0.6), parent=CANDY_O).location = (0, -0.1, 0)
cl_ = bpy.data.lights.new("candyl", "POINT"); cl_.energy = 0; cl_.color = (1.0, 0.6, 0.2); CL = bpy.data.objects.new("candyl", cl_); bpy.context.collection.objects.link(CL)
# 「ポマード」（物理の文字）
FONT = bpy.data.fonts.load("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf")
POM = []
pmm = W.mat("pomm", (1.0, 0.75, 0.05), 0.35); pmm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.6, 0.05, 1)
pmm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.2
for k in range(3):
    cu = bpy.data.curves.new("pom%d" % k, "FONT"); cu.body = "ポマード"; cu.font = FONT; cu.size = 0.42; cu.extrude = 0.07; cu.bevel_depth = 0.012
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    o = bpy.data.objects.new("pom%d" % k, cu); bpy.context.collection.objects.link(o); o.data.materials.append(pmm); o.rotation_mode = "QUATERNION"; o.hide_render = True
    POM.append(o)
# 増える腕（おでん百連串）：袖＋手＋串（こんにゃく・大根・たまご）
sleeve = W.mat("sleeve", (0.05, 0.4, 0.15), 0.6); skin = W.mat("skinp", (0.95, 0.8, 0.7), 0.5, sss=0.2)
konn = W.mat("konn", (0.35, 0.32, 0.3), 0.6, noise=(60.0, 0.3)); daik = W.mat("daik", (0.92, 0.82, 0.55), 0.5); egg = W.mat("egg", (0.62, 0.4, 0.18), 0.4)
ARMS = []
ra = random.Random(11)
for k in range(18):
    a_ = bpy.data.objects.new("parm", None); bpy.context.collection.objects.link(a_); a_.rotation_mode = "QUATERNION"
    cylp("psl", (0, 0.2, 0), 0.042, 0.4, sleeve, rot=(math.pi / 2, 0, 0), parent=a_).location = (0, 0.2, 0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0, 0.42, 0)); h_ = bpy.context.object; h_.data.materials.append(skin); h_.parent = a_
    cylp("pskw", (0, 0.6, 0), 0.005, 0.34, W.mat("skw", (0.85, 0.75, 0.55), 0.6), rot=(math.pi / 2, 0, 0), parent=a_).location = (0, 0.62, 0)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.05, depth=0.025, location=(0, 0.7, 0), rotation=(0, math.pi / 2, 0)); c_ = bpy.context.object; c_.data.materials.append(konn); c_.parent = a_
    cylp("pdk", (0, 0.62, 0), 0.04, 0.03, daik, rot=(math.pi / 2, 0, 0), parent=a_).location = (0, 0.62, 0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(0, 0.54, 0)); e_ = bpy.context.object; e_.scale = (1, 1.3, 1); e_.data.materials.append(egg); e_.parent = a_
    ARMS.append((a_, ra.uniform(-0.6, 0.6), ra.uniform(-0.45, 0.5), ra.uniform(0, 6.28), ra.uniform(16, 24), -1 if k % 2 else 1))
# 次の客（顔のないシルエット）
NEXT = bpy.data.objects.new("next", None); bpy.context.collection.objects.link(NEXT)
blk = W.mat("silh", (0.003, 0.003, 0.004), 0.9)
W.cyl("nb", (0, 0, 0.8), 0.2, 1.6, blk).parent = NEXT
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(0, 0, 1.75)); h_ = bpy.context.object; h_.data.materials.append(W.mat("nface", (0.75, 0.72, 0.7), 0.6)); h_.parent = NEXT
NEXT.location = (1.5, Y0 - 1.1, 0)
def spot(nm, col):
    l = bpy.data.lights.new(nm, "SPOT"); l.energy = 0; l.color = col; l.spot_size = 1.2; l.spot_blend = 0.6
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); return l, o
MAG, MAGO = spot("mag", (1.0, 0.15, 0.4)); GRN, GRNO = spot("grn", (0.2, 1.0, 0.5))
door_l = bpy.data.lights.new("doorback", "AREA"); door_l.size = 2.5; door_l.energy = 0; door_l.color = (0.6, 0.7, 1.0)
DLO = bpy.data.objects.new("doorback", door_l); bpy.context.collection.objects.link(DLO); DLO.location = (1.5, Y0 - 2.2, 1.6); W.aim(DLO, (1.5, Y0, 1.2))

# ---------------------------------------------------------------- 位置と動き
SHIN0 = V((1.2, 3.2, 0)); REI0 = V((2.9, 3.3, 0)); KQ0 = V((1.2, 1.8, 0))
REIF = V((1.9, 0.5, 0)); KQF = V((0.9, -0.6, 0)); C = REIF
BACKD = (KQF - C).normalized()
KQB = KQF - BACKD * 0.45                      # お手玉される位置（レイの腕がとどく）
KQC = C + BACKD * 0.85                        # べっこう飴でぴたっと止まる位置
GCR = V((-0.35, -0.95, 0))                    # ゴンドラに突っこんだ位置
RUN0 = DASH + 0.3; RUN1 = POMADE - 0.25
POM_S = [POMADE + 0.9 * k + 0.12 for k in range(3)]; POM_H = [s + 0.38 for s in POM_S]
CRASH_T = POM_H[2] + 0.22
HITS100 = [BARRAGE + 2.35 * k / 99 for k in range(100)]

def rei_pos(t):
    """(位置, 向き, ポーズ, 前かがみ)"""
    tok = (KQ_NOW[0] - C); tok.z = 0; tok = tok.normalized() if tok.length > 1e-3 else -BACKD * -1
    if t < RULE2 - 0.3: return REI0, V((-0.25, -1, 0)).normalized(), "idle", 0.0
    if t < SORRY: return REI0, V((0.15, -1, 0)).normalized(), "eat", 0.0
    if t < VS: return REI0, V((-1, -0.25, 0)).normalized(), "idle", 0.0
    if t < VS + 0.7:
        u = ramp(t, VS, 0.65); p = REI0.lerp(REIF, u); p.z = 1.25 * math.sin(math.pi * min(1.0, max(0.0, (t - VS) / 0.65)))
        return p, V((-0.4, -1, 0)).normalized(), "idle", 0.0
    if POMADE <= t < POMADE + 2.9:
        k = int((t - POMADE) / 0.9); return REIF, tok, "shout" if (t - POMADE - 0.9 * k) < 0.55 else "stance", 0.1
    if ODEN <= t < BARRAGE - 0.3: return REIF, tok, "tongA", 0.1
    if BARRAGE - 0.3 <= t < RUSH: return REIF, tok, ("tongA", "tongB")[int(t * 12) % 2], 0.15
    if t < CANDY + 0.15: return REIF, tok, "stance", 0.12
    if t < UPPER: return REIF, tok, "candy", 0.05
    if t < PUNCH:
        u = ramp(t, UPPER, 0.4); return REIF - V((0, 0, 0.12 * u)), tok, "wind", 0.3 * u
    if t < PUNCH + 1.4:
        u = t - PUNCH; p = REIF.copy(); p.z = max(0.0, 2.6 * u - 4.9 * u * u)
        return p, tok, "upper", -0.1
    if t < REPAIR: return REIF, tok, "idle", 0.0
    return REIF, V((0.15, -1, 0)).normalized(), "idle", 0.0

def kq_state(t):
    """(位置, 向き, ポーズ, 前後の傾き, ひねり, 見える)"""
    toR = lambda p: (V((C.x - p.x, C.y - p.y, 0))).normalized()
    if t < MASK: return KQ0, V((0, 1, 0)), "idle", 0.0, 0.0, True
    if t < VS:
        pose = "raise" if SNIP - 0.6 <= t < SNIP + 0.3 else ("hold" if t >= MASK + 0.2 else "idle")
        return KQ0, V((0, 1, 0)), pose, (-0.08 if t < SNIP else 0.0), 0.0, True
    if t < VS + 0.6:
        u = ramp(t, VS, 0.6); p = KQ0.lerp(KQF, u); return p, V((0, 1, 0)).lerp(toR(KQF), u).normalized(), "hold", 0.0, 0.0, True
    if t < RUN0: return KQF, toR(KQF), "hold", 0.25 * ramp(t, DASH, 0.25), 0.0, True
    if t < RUN1:                                                      # 竜巻ダッシュ：3周してもとの場所へ
        a0 = math.atan2(BACKD.y, BACKD.x); a = a0 + 2 * math.pi * 3 * ease((t - RUN0) / (RUN1 - RUN0)) ** 0.85
        p = C + V((1.5 * math.cos(a), 1.5 * math.sin(a), 0)); d = V((-math.sin(a), math.cos(a), 0))
        return p, d, "run", 0.45, 0.0, True
    if t < POM_H[0]: return KQF, toR(KQF), "hold", 0.0, 0.0, True
    if t < CRASH_T - 0.22:
        k = sum(1 for h in POM_H if t >= h); p = KQF + BACKD * (0.32 * k)
        return p, toR(KQF), "hurt", -0.25 * max(0.0, 1 - (t - POM_H[k - 1]) / 0.3), 0.0, True
    if t < CRASH_T:
        u = ramp(t, CRASH_T - 0.22, 0.22); p0 = KQF + BACKD * 0.64; p = p0.lerp(GCR, u); p.z = 0.35 * math.sin(math.pi * u)
        return p, toR(KQF), "hurt", -0.6 * u, 0.0, True
    if t < KIRAI: return GCR, toR(KQF), "hurt", -0.6 - 0.5 * ramp(t, CRASH_T, 0.3), 0.0, True
    if t < KIRAI + 0.6:
        u = ramp(t, KIRAI, 0.6); p = GCR.lerp(KQF, u); p.z = 1.1 * math.sin(math.pi * min(1.0, (t - KIRAI) / 0.6))
        return p, toR(KQF), "hurt" if u < 0.5 else "hold", lerp(-1.1, 0.0, u), 6.28 * u, True
    if t < BARRAGE - 0.2:
        pose = "raise" if UICUT - 0.25 <= t < UICUT + 0.25 else "hold"
        return KQF, toR(KQF), pose, 0.15 if pose == "raise" else 0.0, 0.0, True
    if t < RUSH:                                                       # お手玉
        u = ramp(t, BARRAGE - 0.2, 0.25); p = KQF.lerp(KQB, u); p.z = 0.2 + 0.55 * abs(math.sin((t - BARRAGE) * 7.0)) * min(1.0, (t - BARRAGE + 0.2) * 3)
        jr_ = random.Random(int(t * 12)); return p, toR(KQB), "hurt", -0.35, jr_.uniform(-0.6, 0.6), True
    if t < CANDY + 0.3:
        u = ramp(t, RUSH, 0.45); return KQB.lerp(KQC, u), toR(KQB), "raise", 0.3, 0.0, True
    if t < PUNCH: return KQC, toR(KQC), "clasp", -0.05 * math.sin(t * 6), 0.0, True
    u = t - PUNCH; p = KQC + V((0, 0, 9.0 * u + 7.0 * u * u))
    return p, toR(KQC), "hurt", -0.3 - 8.0 * u, 3.0 * u, t < STAR + 0.4

def top_mat(t):
    """店の上半分：(行列, 見える)"""
    if t < SNIP + 0.12: return Matrix.Identity(4), True
    if t < RETURN:
        u = t - SNIP - 0.12
        if u > 2.2: return Matrix.Identity(4), False
        d = 0.5 * u + 2.8 * u * u; off = V((0.97, -0.24, 0)) * d; off.z = -0.9 * max(0.0, d - 3.5)
        return Matrix.Translation(off) @ Matrix.Rotation(-0.06 * u - 0.12 * u * u, 4, "Y"), True
    u = t - RETURN
    if u < 0.55: z = 22.0 * (1 - (u / 0.55) ** 2); return Matrix.Translation(V((0.03 * math.sin(u * 20), 0, z))) @ Matrix.Rotation(0.05 * (1 - u / 0.55), 4, "X"), True
    b = 0.1 * math.sin(math.pi * min(1.0, (u - 0.55) / 0.25)) * (1 if u < 0.8 else 0)
    return Matrix.Translation(V((0, 0, b))), True

def shin_state(t):
    """(位置, 向き, おじぎ)"""
    if t < SORRY: return SHIN0, V((0, -1, 0)), (-0.15 if TSUKKOMI <= t < TSUKKOMI + 0.4 else 0.0)
    if t < VS + 0.5:
        bow = 1.42 * ramp(t, SORRY + 0.15, 0.15) * (1 - ramp(t, VS + 0.2, 0.25))
        return SHIN0, V((1, 0, 0)), bow
    return SHIN0, V((0, -1, 0)), (-0.12 if UISHOUT <= t < UISHOUT + 0.3 or BACK <= t < BACK + 0.3 else 0.0)

KQ_NOW = [KQ0]; REI_NOW = [REI0]
def kq_head(t):
    p = kq_state(t)[0]; return p + V((0, 0, 1.6))

# ---------------------------------------------------------------- カメラ
cam = W.camera((0, -2, 1.5), (0, 0, 1.4), lens=30, fstop=4.0)
cam.data.dof.use_dof = True
cam.data.clip_end = 300
def CK(t):
    """(カメラ位置, 注視点, 焦点距離)"""
    kh = kq_head(t); rh = REIF + V((0, 0, 1.45)); sh = SHIN0 + V((0, 0, 1.55))
    if t < ANSWER:
        u = ramp(t, 0, ANSWER); return V((1.34, 2.85, 1.56)).lerp(V((1.3, 2.7, 1.56)), u), KQ0 + V((0, 0, 1.58)), lerp(34, 40, u)
    if t < MASK:
        u = ramp(t, ANSWER, 1.6); return V((1.15, 2.35, 1.5)).lerp(V((1.15, 2.45, 1.52)), u), sh, 36
    if t < MASK + 0.45:
        look = (KQ0 + V((0, 0, 1.6))).lerp(V((1.28, 1.88, 2.5)), ramp(t, MASK + 0.05, 0.15) * (1 - ramp(t, MASK + 0.3, 0.15)))
        return V((1.55, 3.05, 1.45)), look, 26
    if t < SNIP - 0.7:
        u = ramp(t, MASK + 0.45, SNIP - 0.7 - MASK - 0.45); return V((1.32, 2.75, 1.58)).lerp(V((1.3, 2.62, 1.58)), u), KQ0 + V((0, 0, 1.55)), 32
    if t < SNIP:
        u = ramp(t, SNIP - 0.7, 0.7); return V((3.7, -1.6, 1.0)).lerp(V((3.9, -2.2, 0.9)), u), V((1.3, 1.6, 1.9)), 17
    if t < TSUKKOMI:
        u = ramp(t, SNIP, TSUKKOMI - SNIP); return V((4.2, -7.4, 2.0)).lerp(V((4.5, -7.9, 2.1)), u), V((0.8, 0.0, 2.1)), 19
    if t < RULE2:
        u = ramp(t, TSUKKOMI, RULE2 - TSUKKOMI); return V((1.27, 2.0, 1.3)).lerp(V((1.25, 2.15, 1.32)), u), sh + V((0, 0, 0.15)), 24
    if t < SORRY:
        u = ramp(t, RULE2, 1.8); return V((2.98, 2.35, 1.5)).lerp(V((2.96, 2.45, 1.5)), u), REI0 + V((0, 0, 1.42)), 36
    if t < VS:
        u = ramp(t, SORRY, 1.4); return V((0.35, 3.95, 1.55)).lerp(V((0.4, 3.9, 1.5)), u), V((2.6, 3.25, 0.85)), 20
    if t < FIGHT:
        u = ramp(t, VS, FIGHT - VS); return V((4.9, -2.6, 2.4)).lerp(V((4.8, -3.0, 2.3)), u), V((1.7, 1.2, 1.2)).lerp(V((1.4, -0.05, 1.0)), u), 16
    if t < DASH:
        u = ramp(t, FIGHT, DASH - FIGHT); return V((4.8, -3.0, 2.3)).lerp(V((4.7, -3.2, 2.3)), u), V((1.4, -0.05, 1.0)), 16
    if t < POMADE:
        u = ramp(t, DASH, POMADE - DASH); return V((2.2, -3.0, 4.6)).lerp(V((2.0, -2.6, 5.2)), u), V((1.8, 0.5, 0.5)), 17
    if t < CRASH_T - 0.3:
        u = ramp(t, POMADE, CRASH_T - 0.3 - POMADE); return V((4.6, -3.2, 2.0)).lerp(V((4.5, -3.35, 1.95)), u), V((1.3, -0.1, 1.15)), 16
    if t < KIRAI:
        u = ramp(t, CRASH_T - 0.3, 0.5); return V((4.5, -3.35, 1.95)).lerp(V((4.2, -3.9, 1.9)), u), V((1.2, -0.3, 1.15)).lerp(V((0.2, -0.8, 0.9)), u), lerp(20, 17, u)
    if t < UICUT - 0.3:
        return V((2.0, 0.15, 1.5)), kh + V((0, 0, -0.05)) if t > KIRAI + 0.6 else V((0.6, -0.6, 1.2)), 28
    if t < UISHOUT:
        return V((1.15, 0.55, 1.55)), KQF + V((0, 0, 1.7)), 22
    if t < ODEN:
        u = ramp(t, UISHOUT, ODEN - UISHOUT); return V((1.27, 2.1, 1.42)).lerp(V((1.25, 2.2, 1.45)), u), sh + V((0, 0, 0.05)), 30
    if t < BARRAGE:
        u = ramp(t, ODEN, BARRAGE - ODEN); return V((1.4, -0.15, 1.0)).lerp(V((1.45, -0.05, 1.05)), u), rh, 26
    if t < RUSH:
        u = ramp(t, BARRAGE, RUSH - BARRAGE); return V((3.9, -1.9, 1.35)).lerp(V((3.7, -2.1, 1.3)), u), V((1.5, -0.05, 1.15)), 19
    if t < CANDY + 0.3:
        return V((2.45, 1.15, 1.5)), V((1.2, -0.25, 1.4)), 24
    if t < WA:
        u = ramp(t, CANDY + 0.3, WA - CANDY - 0.3); return V((2.6, -0.25, 1.4)).lerp(V((2.5, -0.15, 1.42)), u), V((1.55, 0.05, 1.42)), 24
    if t < UPPER:
        return V((1.71, 1.12, 1.62)), KQC + V((0, 0, 1.6)), 36
    if t < PUNCH:
        u = ramp(t, UPPER, PUNCH - UPPER); return V((3.6, -1.47, 0.45)).lerp(V((3.5, -1.4, 0.4)), u), V((1.69, 0.27, 1.0)), 17
    if t < STAR + 0.6:
        tgt = KQ_NOW[0] + V((0, 0, 1.0)); tgt.z = min(tgt.z, 60.0)
        return V((3.5, -1.4, 0.45)), V((1.69, 0.27, 1.0)).lerp(tgt, ramp(t, PUNCH, 0.25)), lerp(17, 26, ramp(t, PUNCH + 0.6, 0.6))
    if t < KEIHI:
        u = ramp(t, STAR + 0.6, KEIHI - STAR - 0.6); return V((1.55, -0.9, 1.75)).lerp(V((1.6, -0.75, 1.7)), u), V((1.6, 2.0, 1.45)), 24
    if t < RETURN:
        u = ramp(t, KEIHI, 1.0); return V((1.95, -0.45, 1.5)).lerp(V((1.95, -0.35, 1.5)), u), rh, 40
    if t < BACK:
        u = ramp(t, RETURN, 1.0); return V((6.0, -8.5, 2.2)).lerp(V((5.6, -8.2, 2.0)), u), V((0.8, -1.0, 2.0)), 19
    if t < SHINYA:
        u = ramp(t, BACK, SHINYA - BACK); return V((1.27, 2.1, 1.42)).lerp(V((1.25, 2.2, 1.45)), u), sh + V((0, 0, 0.1)), 30
    if t < CHIME:
        u = ramp(t, SHINYA, CHIME - SHINYA); return V((2.25, -0.25, 1.5)).lerp(V((2.2, -0.15, 1.5)), u), rh, 36
    u = ramp(t, CHIME, END - CHIME); return V((0.6, 0.9, 1.55)).lerp(V((0.65, 0.6, 1.5)), u), V((1.5, Y0, 1.25)), lerp(26, 30, u)

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
IMPS = [(ANSWER + 0.5, 0.4), (MASK + 0.18, 0.7), (SNIP, 1.0), (SNIP + 0.35, 0.6), (SORRY + 0.3, 0.9), (VS, 0.6), (VS + 0.45, 0.8), (FIGHT + 0.5, 0.9),
        (POM_H[0], 0.7), (POM_H[1], 0.85), (POM_H[2], 1.0), (CRASH_T, 1.0), (KIRAI + 0.6, 0.5), (UICUT + 0.1, 0.8), (RUSH, 0.5),
        (PUNCH, 1.0), (KO, 1.0), (RETURN + 0.55, 1.0), (CHIME + 0.6, 0.4)] + [(h, 0.55) for h in HITS100[::4]] + [(HITS100[-1], 1.0)]
def meta(t):
    imp = 0.0
    for a_, g_ in IMPS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.4) * g_)
    dash = 0.0
    for a_ in (MASK, SNIP - 0.15, VS + 0.1, KIRAI + 0.1, UICUT - 0.1, RUSH, PUNCH) + tuple(POM_S):
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    if RUN0 <= t < RUN1: dash = 0.8
    if BARRAGE <= t < RUSH: dash = max(dash, 0.5)
    white = max(0.6 * max(0.0, 1 - abs(t - KO) / 0.12), 0.5 * max(0.0, 1 - abs(t - SNIP) / 0.1), 0.6 * max(0.0, 1 - abs(t - PUNCH) / 0.1))
    red = 0.3 * ramp(t, UICUT + 0.1, 0.3) * (1 - ramp(t, ODEN, 0.3))
    creep = 0.0
    if KIREI <= t < SNIP: creep = 0.4
    if RUSH <= t < CANDY + 0.3: creep = 0.3
    g = max(spike(t, KIREI, 0.25, 0.4), spike(t, MASK + 0.2, 0.6, 0.5), spike(t, UICUT + 0.1, 0.6, 0.5), spike(t, CHIME + 0.5, 0.5, 0.5))
    return dict(t=t, kind="", edit=0.0, pov=False, dash=dash, impact=imp, white=min(1.0, white), red=red, creep=creep, glitch=g, crack=0.0)

KQ_HAND = {"hold": V((-0.14, 0.38, 1.16)), "raise": V((-0.18, 0.14, 1.9)), "clasp": V((0.0, 0.3, 1.22)), "hurt": V((-0.36, 0.08, 1.75))}
REI_HAND = {"eat": V((-0.1, 0.24, 1.36)), "candy": V((-0.12, 0.55, 1.3)), "upper": V((-0.16, 0.16, 1.92))}
MASK_LOCAL = V((0.0, 0.13, 1.39)); MASK_STUCK = V((1.3, 1.85, 2.77))
def place(t):
    jr = random.Random(int(t * FPS) * 7 + 3)
    # ---- 口裂け女
    p, d, pose, tilt, twist, vis = kq_state(t); KQ_NOW[0] = p
    for pn, (r_, tx_) in KQ.items():
        on = pn == pose and vis; show(r_, on)
        if pn != pose: continue
        face_dir(r_, p, d); r_.rotation_euler = (-tilt, 0, r_.rotation_euler.z + twist)
        if t < MASK: e = "blink" if blink(t, 2) else "base"
        elif talking("kuchi", t): e = "slittalk" if mouth("kuchi", t) else "slitshock"
        elif CANDY + 0.3 <= t < PUNCH: e = "heart"
        elif t >= PUNCH or (POM_H[2] <= t < KIRAI) or (BARRAGE <= t < RUSH): e = "dizzy"
        elif POM_H[0] <= t < POM_H[2]: e = "slitshock"
        elif RUN0 <= t < RUN1 or RUSH <= t: e = "slitshock"
        else: e = "slitsmile" if t < VS else "slit"
        T.set_expr(tx_, "kuchi", e)
    kr = KQ[pose][0]; bpy.context.view_layer.update(); KM = kr.matrix_world
    # マスク
    MASK_O.hide_render = False
    if t < MASK:
        MASK_O.matrix_world = KM @ Matrix.Translation(MASK_LOCAL) @ Matrix.Diagonal((0.7, 0.35, 0.4, 1.0))
    else:
        if t < MASK + 0.18:
            u = (t - MASK) / 0.18; a_ = KM @ MASK_LOCAL; pp = a_.lerp(MASK_STUCK, u)
            MASK_O.matrix_world = Matrix.Translation(pp) @ Matrix.Rotation(u * 9, 4, "X") @ Matrix.Diagonal((1.0, 0.45, 0.62, 1.0))
        else:
            tm, tv = top_mat(t)
            MASK_O.matrix_world = tm @ Matrix.Translation(MASK_STUCK) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((1.15, 0.25, 0.72, 1.0))
            MASK_O.hide_render = not tv
    # ハサミ
    hand = KQ_HAND.get(pose)
    fwd = (KM.to_3x3() @ V((0, 1, 0))).normalized()
    if t < MASK + 0.2 or (RUN0 - 0.05 <= t < RUN1 + 0.05) or (KIRAI <= t < KIRAI + 0.6) or (BARRAGE - 0.2 <= t < RUSH):
        sci_show(False)
    elif t >= CANDY + 0.3:                                             # 落とす
        sci_show(True); u = ramp(t, CANDY + 0.3, 0.25)
        lp = KQC + V((0.35, -0.25, 0.02 + 1.0 * (1 - u)))
        sci_set(lp, V((1, 0.3, 0)).normalized(), V((0, 0, 1)), 1.6, 0.6)
    else:
        sci_show(True)
        if hand is None: hand = V((-0.14, 0.38, 1.16))
        hp_ = KM @ hand
        sc_ = 1.6; op = 0.8
        if t < VS:
            sc_ = lerp(1.0, 7.0, ramp(t, MASK + 0.5, SNIP - 0.4 - MASK - 0.5)) if t < SNIP + 0.3 else lerp(7.0, 1.6, ramp(t, SNIP + 0.3, 0.8))
            op = 0.55 + 0.4 * math.sin(t * 15) if t < SNIP - 0.4 else (0.95 if t < SNIP - 0.05 else (0.0 if t < SNIP + 0.25 else 0.8))
        elif UICUT - 0.4 <= t < UICUT + 0.6:
            sc_ = lerp(1.6, 2.8, ramp(t, UICUT - 0.4, 0.3)); op = 1.0 if t < UICUT + 0.05 else 0.0
        elif RUSH <= t: sc_ = 2.2; op = 1.2
        else: op = 0.5 + 0.35 * math.sin(t * 11)
        if pose == "raise":
            f2 = fwd if t >= VS else V((-1, 0.35, 0)).normalized(); sci_set(hp_, f2, V((0, 0, 1)), sc_, op)
        else:
            sci_set(hp_, (fwd + V((0, 0, 0.25))).normalized(), V((0, 0, 1)), sc_, op)
    # ---- レイ
    rp, rd, rpose, lean = rei_pos(t); REI_NOW[0] = rp
    for pn, (r_, tx_) in REI.items():
        on = pn == rpose; show(r_, on)
        if not on: continue
        face_dir(r_, rp, rd); r_.rotation_euler.x = -lean
        if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
        elif blink(t, 3): e = "blink"
        else: e = "cold"
        T.set_expr(tx_, "toki", e)
    rr_ = REI[rpose][0]; bpy.context.view_layer.update(); RM = rr_.matrix_world
    BUN.hide_render = rpose != "eat"
    if not BUN.hide_render:
        bp = RM @ REI_HAND["eat"]; BUN.location = bp; BUN.scale = (1, 1, 0.75)
        bite = 0.85 if t > RULE2 + 0.8 else 1.0; BUN.scale = (bite, bite, 0.75 * bite)
    for k, s_ in enumerate(STEAM):
        s_.hide_render = BUN.hide_render
        if not s_.hide_render:
            u = ((t * 0.8 + k / 3) % 1.0); s_.location = BUN.location + V((0.02 * math.sin(t * 3 + k), 0, 0.06 + 0.25 * u)); s_.scale = (1 + u,) * 3
    CANDY_O.hide_render = not (CANDY + 0.15 <= t < UPPER)
    for c in CANDY_O.children: c.hide_render = CANDY_O.hide_render
    cl_.energy = 0.0
    if not CANDY_O.hide_render:
        CANDY_O.location = RM @ REI_HAND["candy"] + V((0, 0, 0.08)); CANDY_O.rotation_euler = (math.pi / 2, 0, rr_.rotation_euler.z)
        cl_.energy = 40 * ramp(t, CANDY + 0.15, 0.3); CL.location = CANDY_O.location + V((0, 0, 0.05))
    # 増える腕
    n_on = int(18 * ramp(t, BARRAGE - 0.4, 0.6)) if BARRAGE - 0.4 <= t < RUSH else 0
    tgt = kq_head(t) + V((0, 0, -0.35))
    for k, (a_, yaw, pit, ph, w, side) in enumerate(ARMS):
        on = k < n_on
        for c in a_.children: c.hide_render = not on
        if not on: continue
        sh_ = RM @ V((0.17 * side, 0.05, 1.3))
        base = (tgt - sh_).normalized()
        dq = Quaternion(V((0, 0, 1)), yaw) @ Quaternion(V((1, 0, 0)), pit)
        dv = (dq @ base).normalized()
        ext = 0.5 + 0.5 * math.sin(w * t + ph)
        a_.location = sh_ + dv * (-0.25 + 0.45 * ext); a_.rotation_quaternion = dv.to_track_quat("Y", "Z")
    # ポマード
    for k, o in enumerate(POM):
        s, h = POM_S[k], POM_H[k]
        if t < s or t > RETURN: o.hide_render = True; continue
        o.hide_render = False
        mouth_ = REIF + V((0, 0, 1.48)); big = 1.0 if k < 2 else 1.5
        kp = kq_state(min(t, h))[0] + V((0, 0, 1.25))
        if t < h:
            u = (t - s) / (h - s); p_ = mouth_.lerp(kp, u) + V((0, 0, 0.25 * math.sin(math.pi * u))); scl = lerp(0.15, big, ease(u * 1.5)); spin = 0.0
        elif k == 2 and t < CRASH_T + 0.1:
            p_ = kq_state(t)[0] + V((0, 0, 1.15)) - BACKD * 0.15; scl = big; spin = 0.0
        else:
            t0_ = h if k < 2 else CRASH_T + 0.1; u = min(t - t0_, 0.9)
            st_ = (kq_state(h)[0] + V((0, 0, 1.25))) if k < 2 else (GCR + V((0, 0, 1.15)))
            p_ = st_ + (V((0.6, 0.2, 0)) if k == 0 else V((-0.2, 0.6, 0)) if k == 1 else V((0.4, 0.3, 0))) * u + V((0, 0, 1.8 * u - 4.9 * u * u))
            p_.z = max(p_.z, 0.06 if u > 0.5 else -9); scl = big; spin = min(u, 0.6) * 9
        o.location = p_; o.scale = (scl,) * 3
        q = (cam.location - p_).normalized().to_track_quat("Z", "Y")
        if spin: q = q @ Quaternion(V((0, 0, 1)), spin * (1 if k != 1 else -1)) @ Quaternion(V((1, 0, 0)), min(1.4, spin * 0.3))
        o.rotation_quaternion = q
    # ---- 新人
    sr, stx = SHIN
    sp, sd_, bow = shin_state(t)
    face_dir(sr, sp, sd_); sr.rotation_euler.x = -bow
    if TSUKKOMI <= t < RULE2: sr.location += V((0.015 * math.sin(t * 60), 0, 0))
    if talking("shin", t): e = "shock" if mouth("shin", t) else "shockc"
    if talking("shin", t) and t < SNIP: e = "smiletalk" if mouth("shin", t) else "smile"
    elif not talking("shin", t):
        e = "blink" if blink(t, 5) else ("smile" if t < MASK else "shockc")
        if SORRY + 0.3 <= t < VS + 0.4: e = "shockc"
    T.set_expr(stx, "yota", e)
    bpy.context.view_layer.update()
    # 新人の髪（チョキンで飛んで、店といっしょに戻ってくる）
    SM = sr.matrix_world.copy(); hv = True
    if t < SNIP + 0.02: SHAIR.matrix_world = SM
    elif t < SNIP + 1.6:
        u = t - SNIP - 0.02
        hd_ = SM.translation + V((0, 0, 1.6)); SHAIR.matrix_world = Matrix.Translation(V((1.0 * u, -0.5 * u, 2.6 * u - 1.2 * u * u)) + hd_) @ Matrix.Rotation(10 * u, 4, "Z") @ Matrix.Rotation(4 * u, 4, "X") @ Matrix.Translation(-hd_) @ SM
    elif t < RETURN + 0.62: hv = False
    else:
        u = ramp(t, RETURN + 0.62, 0.18)
        SHAIR.matrix_world = Matrix.Translation(V((0, 0, 1.0 * (1 - u)))) @ SM @ Matrix.Translation(V((0.03, 0, 0.01))) @ Matrix.Rotation(0.45, 4, "Z")
    for o in SHAIR.children: o.hide_render = not hv
    # ---- 店の上半分
    tm, tv = top_mat(t); TOP.matrix_world = tm
    for o in TOPS: o.hide_render = not tv
    # ---- ゴンドラが倒れる・商品が飛ぶ
    GP.rotation_euler = (0, -1.32 * ease((t - CRASH_T) / 0.35) + (0.06 * math.sin(math.pi * min(1, max(0, (t - CRASH_T - 0.35) / 0.2))) if t > CRASH_T + 0.35 else 0), 0)
    for o, p0, r0, v, w_, dl in CRASH_D:
        u = t - (CRASH_T + dl)
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 1.0); pp = p0 + v * u2 + V((0, 0, -4.9 * u2 * u2)); pp.z = max(pp.z, 0.04)
        o.location = pp; o.rotation_euler = Euler((r0.x + w_.x * min(u2, 0.6), r0.y + w_.y * min(u2, 0.6), r0.z + w_.z * min(u2, 0.6)))
    # ---- 竜巻：商品・床タイル
    for o, p0, r0, a0, rad, hz, rest, w_ in SWIRL_D:
        if t < RUN0 + 0.2: o.location = p0; o.rotation_euler = r0; continue
        ang = a0 + 7.5 * (t - RUN0); orb = C + V((rad * math.cos(ang), rad * math.sin(ang), hz + 0.3 * math.sin(t * 3 + a0)))
        if t < RUN1 + 0.1:
            u = ramp(t, RUN0 + 0.2 + a0 * 0.05, 0.5); o.location = p0.lerp(orb, u)
            o.rotation_euler = Euler((r0.x + w_.x * (t - RUN0) * 0.3, r0.y + w_.y * (t - RUN0) * 0.3, r0.z + w_.z * (t - RUN0) * 0.3))
        else:
            angE = a0 + 7.5 * (RUN1 + 0.1 - RUN0); oE = C + V((rad * math.cos(angE), rad * math.sin(angE), hz)); u = min(t - RUN1 - 0.1, 0.6) / 0.6
            pp = oE.lerp(rest + V((0, 0, 0.08)), u); pp.z = lerp(oE.z, 0.08, u * u); o.location = pp
            o.rotation_euler = Euler((w_.x * 0.4, w_.y * 0.4, w_.z * 0.4))
    for o, a0, hz, w_, rest, ph in CHIPS:
        if t < RUN0 + 0.1: o.hide_render = True; continue
        o.hide_render = False
        ang = a0 + 8.0 * (t - RUN0)
        if t < RUN1 + 0.1:
            u = ramp(t, RUN0 + 0.1 + ph * 0.1, 0.4); rad = 1.5 + 0.4 * u; pp = C + V((rad * math.cos(ang), rad * math.sin(ang), 0.012 + hz * u))
            o.location = pp; o.rotation_euler = Euler((w_.x * (t - RUN0) * 0.3 * u, w_.y * (t - RUN0) * 0.3 * u, ang))
        else:
            angE = a0 + 8.0 * (RUN1 + 0.1 - RUN0); oE = C + V((1.9 * math.cos(angE), 1.9 * math.sin(angE), hz)); u = min(t - RUN1 - 0.1, 0.6) / 0.6
            pp = oE.lerp(rest, u); pp.z = lerp(oE.z, 0.012, u * u); o.location = pp; o.rotation_euler = Euler((0, 0, angE * 0.3))
    RING.hide_render = not (RUN0 + 0.05 <= t < RUN1)
    RING.location = C + V((0, 0, 0.95)); RING.rotation_euler = (0, 0, -t * 25)
    RING_A.inputs[1].default_value = 0.6 * ramp(t, RUN0 + 0.05, 0.3) * (1 - ramp(t, RUN1 - 0.2, 0.2))
    # ---- 衝撃波
    WAVE.hide_render = True
    for a_, dur, r1, z_, ctr in ((SORRY + 0.3, 0.4, 1.2, 0.05, V((2.75, 3.2, 0))), (PUNCH, 0.6, 5.0, 0.05, REIF), (RETURN + 0.55, 0.7, 7.0, 0.1, V((0, 0, 0))), (CRASH_T, 0.4, 2.0, 0.05, GCR)):
        if a_ <= t < a_ + dur:
            u = (t - a_) / dur; WAVE.hide_render = False; WAVE.location = ctr + V((0, 0, z_)); WAVE.scale = (0.2 + r1 * ease(u),) * 2 + (1.0,)
            WAVE_A.inputs[1].default_value = 1.0 - u
    # ---- 自動ドアと次の客
    op_ = ramp(t, CHIME, 0.6)
    for o, p0, dd in DOORS: o.location = p0 + V((dd * 0.85 * op_, 0, 1.15))
    NEXT.hide_render = t < CHIME - 0.2
    for c in NEXT.children: c.hide_render = t < CHIME - 0.2
    NEXT.location = V((1.5, Y0 - 1.1 + 0.4 * ramp(t, CHIME + 0.5, 1.5), 0))
    door_l.energy = 300 * ramp(t, CHIME - 0.2, 0.4)
    # ---- 光：切れたら月明かり、戦いは色光
    cut = ramp(t, SNIP + 0.1, 0.5) * (1 - ramp(t, RETURN + 0.5, 0.15))
    flick = 0.3 if (KIREI <= t < SNIP and jr.random() < 0.15) else 1.0
    for l in LIGHTS: l.energy = 150 * flick
    tube.node_tree.nodes["Emission"].inputs[1].default_value = 4.0 * flick
    ml.energy = 2.6 * cut; fill.energy = 220 * cut
    BG.inputs["Strength"].default_value = 0.4 + 0.6 * cut
    sc.view_settings.exposure = -0.75 + 0.3 * cut
    fight = ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.3, 0.6))
    MAG.energy = 700 * fight; GRN.energy = 500 * fight
    MAGO.location = KQF + V((-1.5, -1.6, 2.8)); W.aim(MAGO, kq_head(t))
    GRNO.location = REIF + V((1.6, 1.0, 2.6)); W.aim(GRNO, REIF + V((0, 0, 1.1)))
    # ---- カメラ
    camp, look, lens = CK(t)
    sway = V((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    im = meta(t)["impact"]
    shake = V((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * 0.045 * im
    cam.location = camp + sway + shake; W.aim(cam, look); cam.data.lens = lens
    if TEST:
        import bpy_extras
        bpy.context.view_layer.update()
        for nm, q_ in (("kq", KQ_NOW[0] + V((0, 0, 1.0))), ("rei", REI_NOW[0] + V((0, 0, 1.0)))):
            print("PROJ t=%.2f %s %s" % (t, nm, tuple(round(x, 2) for x in bpy_extras.object_utils.world_to_camera_view(sc, cam, q_))))
    cam.data.dof.focus_distance = max(0.3, (look - cam.location).length); cam.data.dof.aperture_fstop = 4.0 if (look - cam.location).length < 20 else 16.0

frames = [f for f in (TEST or range(0, N)) if f < N]
t0 = time.time()
for f in frames:
    p = os.path.join(OUT, "%04d.png" % (f + 1))
    t = f / FPS
    if not TEST and f % 2 == 1:
        prev = os.path.join(OUT, "%04d.png" % f)
        if os.path.exists(prev) and not os.path.exists(p):
            json.dump(meta(t), open(p[:-4] + ".json", "w")); shutil.copy(prev, p + ".cp"); os.replace(p + ".cp", p)
        continue
    if os.path.exists(p) and not TEST: continue
    place(t)
    bpy.context.view_layer.update()
    json.dump(meta(t), open(p[:-4] + ".json", "w"))
    tmp = p[:-4] + "_tmp.png"; sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp, p)
    if not TEST and f + 1 < N:
        p2 = os.path.join(OUT, "%04d.png" % (f + 2))
        json.dump(meta((f + 1) / FPS), open(p2[:-4] + ".json", "w")); shutil.copy(p, p2 + ".cp"); os.replace(p2 + ".cp", p2)
    print("frame %s t=%.2f %.1fs" % (p, t, time.time() - t0), flush=True); t0 = time.time()
