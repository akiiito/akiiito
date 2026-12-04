"""
create_kb4.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第4話「マスクの客」（口裂け女）
  わかりやすさ重視：1カット1アクション、ため→当たり→結果を同じ画面で、戦いは「入口→レイ→レジ」の一直線（マスターショット）。
  python create_kb4.py [--samples 12] [--thr 0.06] [--res 0.667] [--test 24,100,...]
  2コマ打ち：偶数コマだけ描いて、奇数コマは前のコマを複製（メタは毎コマ）
"""
import os, sys, math, json, time, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
import s2_world as W, s3_toon as T, blk_hair as H
from kb4_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "12")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.667"))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB4" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.75
LINES = json.load(open(os.path.join(HERE, "kb4_lines.json"), encoding="utf-8"))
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

# ================================================================ 第3話の追加
STORE_END = set(bpy.data.objects)
# ---- 夜空（ドアの外：台車が飛んでいく先）
bpy.ops.mesh.primitive_uv_sphere_add(radius=90, segments=48, ring_count=24, location=(0, 0, 0)); DOME = bpy.context.object; DOME.name = "stars"
sm = bpy.data.materials.new("starsm"); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(A("kb_stars.png"))
em_ = nt.nodes.new("ShaderNodeEmission"); em_.inputs[1].default_value = 1.6
mx_ = nt.nodes.new("ShaderNodeMixRGB"); mx_.blend_type = "ADD"; mx_.inputs[0].default_value = 1.0; mx_.inputs[2].default_value = (0.008, 0.015, 0.05, 1)
nt.links.new(tx.outputs[0], mx_.inputs[1]); nt.links.new(mx_.outputs[0], em_.inputs[0])
oo = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em_.outputs[0], oo.inputs[0]); DOME.data.materials.append(sm)
DOME.visible_shadow = False; DOME.visible_diffuse = False
bpy.ops.mesh.primitive_uv_sphere_add(radius=3.5, location=(14, -70, 26)); MOON = bpy.context.object; MOON.data.materials.append(emat("moon", (1.0, 0.95, 0.82), 6.0))
MOON.visible_shadow = False

nol = bpy.data.collections.new("nolines"); sc.collection.children.link(nol)
def to_nol(o):
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    nol.objects.link(o)
try:
    ls_.select_by_collection = True; ls_.collection = nol; ls_.collection_negation = "EXCLUSIVE"
except Exception as ex: print("nolines", ex)
def fxmat(name, col, strength, alpha, noise=True):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = alpha
    if noise:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; nz.inputs["Detail"].default_value = 2.0
        cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs[1].default_value = 0.45; cr.inputs[2].default_value = 0.7; cr.inputs[3].default_value = 0.0; cr.inputs[4].default_value = 1.0
        nt.links.new(nz.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], mul.inputs[0])
    else: mul.inputs[0].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    return m, mul
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.06, major_segments=64, minor_segments=8); WAVE = bpy.context.object; WAVE.name = "wave"
WAVE_M, WAVE_A = fxmat("wavem", (0.7, 0.9, 1.0), 6.0, 1.0); WAVE.data.materials.append(WAVE_M); WAVE.visible_shadow = False; to_nol(WAVE)
# 速さの軌跡（赤いリボン）：何がどこを通ったか一目でわかるように
TR_N = 16
tcu = bpy.data.curves.new("trail", "CURVE"); tcu.dimensions = "3D"; tcu.bevel_depth = 0.07; tcu.bevel_resolution = 2
tsp = tcu.splines.new("POLY"); tsp.points.add(TR_N - 1)
TRAIL = bpy.data.objects.new("trail", tcu); bpy.context.collection.objects.link(TRAIL)
TRAIL_M, TRAIL_A = fxmat("trailm", (1.0, 0.15, 0.3), 5.0, 0.6, noise=False); tcu.materials.append(TRAIL_M); TRAIL.visible_shadow = False; to_nol(TRAIL)
tcu.bevel_factor_mapping_start = "SPLINE"
try:
    tcu.taper_radius_mode = "MULTIPLY"
except Exception: pass

# ---------------------------------------------------------------- 人物
TRAIL.hide_render = True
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
SUIT = {"blazer": (0.2, 0.21, 0.24), "pants": (0.2, 0.21, 0.24), "skin": (0.95, 0.9, 0.86), "hair": (0.05, 0.05, 0.06)}
STANCE = {"R": ((-0.22, 0.18, 1.08), (-0.14, 0.34, 1.18)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))}
REI_POSES = {
    "idle": None,
    "stance": STANCE,
    "eat": {"R": ((-0.18, 0.2, 1.15), (-0.05, 0.2, 1.42)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "bag": {"R": ((-0.2, 0.25, 1.3), (-0.12, 0.5, 1.62)), "L": ((0.2, 0.25, 1.3), (0.12, 0.5, 1.62))},
    "peel": {"R": ((-0.22, 0.3, 1.32), (-0.14, 0.6, 1.48)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))},
    "pen": {"R": ((-0.26, 0.05, 1.3), (-0.22, 0.12, 1.6)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))},
    "draw": {"R": ((-0.2, 0.3, 1.32), (-0.1, 0.58, 1.48)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))},
    "jar": {"R": ((-0.22, 0.28, 1.32), (-0.12, 0.5, 1.5)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))},
    "windup": {"R": ((-0.28, -0.05, 1.36), (-0.3, -0.12, 1.62)), "L": ((0.22, 0.2, 1.2), (0.14, 0.38, 1.3))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.07, 0.07, 0.12), face="toki", ponytail=True, arms=arms)
    pbr(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = (r_, tx_)
SHIN_POSES = {"idle": None, "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.35, 0.22, 0.14), face="yota", arms=arms); pbr(SHIN[pn][0], UNI)
SHIN_BANGS = [o for pn in SHIN for o in objs(SHIN[pn][0]) if "_bang" in o.name]
# 口裂け女：ベージュのトレンチコート、長い黒髪、白いマスク、赤いヒール
COAT = {"blazer": (0.8, 0.68, 0.5), "skirt": (0.76, 0.64, 0.46), "ribbon": (0.45, 0.32, 0.2), "shirt": (0.95, 0.93, 0.9),
        "sock": (0.93, 0.86, 0.82), "shoe": (0.7, 0.06, 0.1), "hair": (0.03, 0.03, 0.04), "skin": (1.0, 0.93, 0.9)}
KU_POSES = {
    "stand": None,
    "hold": {"R": ((-0.22, 0.2, 1.06), (-0.18, 0.4, 1.16))},
    "raise": {"R": ((-0.26, 0.06, 1.46), (-0.2, 0.16, 1.74)), "L": ((0.2, 0.12, 1.12), (0.1, 0.22, 1.22))},
    "lunge": {"R": ((-0.2, 0.36, 1.38), (-0.12, 0.64, 1.52)), "L": ((0.2, 0.12, 1.12), (0.1, 0.22, 1.22))},
    "ears": {"R": ((-0.22, 0.08, 1.24), (-0.15, 0.03, 1.45)), "L": ((0.22, 0.08, 1.24), (0.15, 0.03, 1.45))},
    "mask": {"R": ((-0.2, 0.2, 1.18), (-0.07, 0.17, 1.38)), "L": ((0.2, 0.2, 1.18), (0.07, 0.17, 1.38))},
    "up": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.14, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.14, 1.72))},
}
KU = {}
for pn, arms in KU_POSES.items():
    r_, tx_ = T.girl("ku_" + pn, (0, 0, 0), hair=(0.03, 0.03, 0.04), face="kuchi", expr="base", ponytail=False, arms=arms)
    pbr(r_, COAT); hm_ = [m for o in r_.children if o.name.startswith("ku_" + pn + "_hair") for m in o.data.materials][0]
    H.upgrade(r_, "ku_" + pn, hm_, seed=57)
    for o in list(r_.children):
        if "_ahoge" in o.name: bpy.data.objects.remove(o, do_unlink=True)
    bh = T.cone("ku_" + pn + "_back", (0, -0.075, 1.17), 0.15, 0.1, 0.62, (0, 0, 0), hm_, r_, 24)          # 腰まである後ろ髪
    bh.scale = (1.0, 0.55, 1.0)
    W.box("ku_" + pn + "_belt", (0, 0, 0.98), (0.25, 0.23, 0.04), W.mat("kubelt", (0.4, 0.28, 0.17), 0.5)).parent = r_
    r_.scale = (1.06, 1.06, 1.06)
    KU[pn] = (r_, tx_)
# マスク（白い、ふっくら）
mask_m = W.mat("maskm", (0.97, 0.97, 0.97), 0.7)
MASK = bpy.data.objects.new("mask", None); bpy.context.collection.objects.link(MASK)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16); mk = bpy.context.object; mk.scale = (0.075, 0.035, 0.045)
mk.data.materials.append(mask_m); bpy.ops.object.shade_smooth(); mk.parent = MASK
for sx in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.004, location=(0.08 * sx, -0.04, 0.02), rotation=(0, math.pi / 2, 0))
    bpy.context.object.data.materials.append(mask_m); bpy.context.object.parent = MASK
MASK_ON = Matrix.Translation(V((0, 0.128, 1.385)))
MASK_CHIN = Matrix.Translation(V((0, 0.098, 1.30))) @ Matrix.Rotation(-0.5, 4, "X")
# 巨大ハサミ（刃2枚、ピンでとめる）
blade_m = W.mat("blade", (0.86, 0.88, 0.9), 0.15, 1.0); grip_m = W.mat("grip", (0.75, 0.08, 0.12), 0.4)
SCI = bpy.data.objects.new("sci", None); bpy.context.collection.objects.link(SCI)
BLADES = []
for sd in (-1, 1):
    bl = bpy.data.objects.new("blade%d" % sd, None); bpy.context.collection.objects.link(bl); bl.parent = SCI
    b_ = W.box("bl", (0, 0, 0), (0.08, 0.016, 0.78), blade_m); b_.parent = bl; b_.location = (0.02 * sd, 0, 0.39)
    bm_ = bmesh.new(); bm_.from_mesh(b_.data)
    for v in bm_.verts:
        if v.co.z > 0: v.co.x *= 0.15                              # 先がとがる
    bm_.to_mesh(b_.data); bm_.free()
    g_ = cylp("grip", (0.05 * sd, 0, -0.12), 0.045, 0.02, grip_m, rot=(math.pi / 2, 0, 0), parent=bl)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.055, minor_radius=0.014, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object; ring.data.materials.append(grip_m); ring.parent = bl; ring.location = (0.05 * sd, 0, -0.13)
    BLADES.append((bl, sd))
cylp("pin", (0, 0, 0), 0.018, 0.04, W.mat("pin", (0.3, 0.3, 0.32), 0.3, 1.0), rot=(math.pi / 2, 0, 0), parent=SCI)
# 新人の前髪（切られて落ちる）
HAIRBITS = []
for k in range(7):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.012, radius2=0.002, depth=0.07)
    o = bpy.context.object; o.data.materials.append(W.mat("hbit", (0.35, 0.22, 0.14), 0.6)); HAIRBITS.append(o)
# つり看板（深夜セール）
pop_png = A("kb4_pop.png")                                            # make_kb4_assets.py で作る
POPSIGN = bpy.data.objects.new("popsign", None); bpy.context.collection.objects.link(POPSIGN)
pb_ = W.box("popb", (0, 0, 0), (0.04, 0.8, 0.3), W.mat("popside", (0.9, 0.16, 0.2), 0.5)); pb_.parent = POPSIGN
for sx in (1, -1):
    pf_ = plane("popf", (0.021 * sx, 0, 0), (0.8, 0.3), imat("popm", pop_png, emit=0.3), rot=(math.pi / 2, 0, math.pi / 2 * sx)); pf_.parent = POPSIGN; pf_.location = (0.021 * sx, 0, 0)
SIGN0 = V((2.0, -1.55, 2.12))
STRINGS = [W.cyl("popstr", (2.0, -1.55 + dy, (2.27 + ZC) / 2), 0.004, ZC - 2.27, W.mat("str", (0.9, 0.9, 0.9), 0.5)) for dy in (-0.32, 0.32)]
# べっこうあめ
CANDYO = bpy.data.objects.new("candy", None); bpy.context.collection.objects.link(CANDYO)
cylp("candyd", (0, 0, 0.05), 0.05, 0.012, W.mat("amber", (0.95, 0.55, 0.08), 0.15), rot=(math.pi / 2, 0, 0), parent=CANDYO)
cylp("candys", (0, 0, -0.04), 0.004, 0.14, W.mat("stick", (0.95, 0.92, 0.85), 0.6), parent=CANDYO)
# ポマード（びん）
JAR = bpy.data.objects.new("jar", None); bpy.context.collection.objects.link(JAR)
cylp("jarb", (0, 0, 0.0), 0.045, 0.07, W.mat("jarb", (0.15, 0.25, 0.6), 0.3), parent=JAR)
cylp("jarl", (0, 0, 0.045), 0.047, 0.025, W.mat("jarl", (0.95, 0.8, 0.2), 0.3, 1.0), parent=JAR)
bpy.context.view_layer.update()
# 次の客（八尺様のシルエット：背が高くて、つば広の帽子）
NEXT = bpy.data.objects.new("next", None); bpy.context.collection.objects.link(NEXT)
wd_ = W.mat("nwhite", (0.85, 0.85, 0.88), 0.8)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.42, radius2=0.16, depth=2.2, location=(0, 0, 1.1)); o = bpy.context.object; o.data.materials.append(wd_); o.parent = NEXT
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(0, 0, 2.38)); o = bpy.context.object; o.data.materials.append(W.mat("nface", (0.02, 0.02, 0.02), 0.6)); o.parent = NEXT
W.cyl("nhat", (0, 0, 2.5), 0.42, 0.03, wd_).parent = NEXT
W.cyl("nhat2", (0, 0, 2.58), 0.16, 0.16, wd_).parent = NEXT
NEXT.location = (1.5, Y0 - 1.1, 0)
def spot(nm, col):
    l = bpy.data.lights.new(nm, "SPOT"); l.energy = 0; l.color = col; l.spot_size = 1.2; l.spot_blend = 0.6
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); return l, o
MAG, MAGO = spot("mag", (1.0, 0.25, 0.45)); GRN, GRNO = spot("grn", (0.2, 1.0, 0.5))
door_l = bpy.data.lights.new("doorback", "AREA"); door_l.size = 2.5; door_l.energy = 0; door_l.color = (0.6, 0.7, 1.0)
DLO = bpy.data.objects.new("doorback", door_l); bpy.context.collection.objects.link(DLO); DLO.location = (1.5, Y0 - 2.2, 1.6); W.aim(DLO, (1.5, Y0, 1.2))
# 肉まん
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0)); BUN = bpy.context.object; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(W.mat("bun", (0.97, 0.95, 0.9), 0.7, sss=0.2)); bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- 位置
SHIN0 = V((1.5, 3.3, 0)); REI0 = V((2.9, 3.3, 0))
KU0 = V((1.5, 1.75, 0)); KUIN = V((1.5, -5.8, 0)); KUF = V((2.0, -2.15, 0)); KUL = V((2.0, -1.75, 0))
REIF = V((2.0, -0.75, 0)); CANDYP = V((1.0, -2.45, 0)); KUA = V((2.0, -1.95, 0))
HITSTOP = [(HIT, 0.15), (KO, 0.17)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def door_open(t):
    o = 0.0
    for a, b in ((0.2, 2.2), (RUNOUT - 0.1, RUNOUT + 1.4), (RETURN - 0.3, RETURN + 1.2), (CHIME, 99)):
        if a <= t < b: o = max(o, min(1.0, (t - a) / 0.35, (b - t) / 0.35))
    return o
Z_ = V((0, 0, 1))
Y_ = V((0, 1, 0)); NY = V((0, -1, 0))
def flat(a, b):
    d = V((b.x - a.x, b.y - a.y, 0)); return d.normalized() if d.length > 1e-4 else Y_

def ku_state(t):
    """(位置, 向き, ポーズ, 前かがみ, 見える, マスク: on/chin)"""
    if t < 0.4: return KUIN, Y_, "stand", 0.1, False, "on"
    if t < ASK - 0.2:
        u = ease((t - 0.4) / (ASK - 0.6)); p = KUIN.lerp(KU0, u); p.z = 0.02 * abs(math.sin(t * 12)); return p, Y_, "stand", 0.1, True, "on"
    if t < UNMASK: return KU0, Y_, "stand", 0.1 + 0.25 * ramp(t, ASK - 0.2, 0.5), True, "on"
    if t < UNMASK + 0.45: return KU0, Y_, "mask", 0.35 - 0.2 * ramp(t, UNMASK, 0.4), True, ("on" if t < UNMASK + 0.2 else "chin")
    if t < SCISSORS: return KU0, Y_, "stand", 0.15 + 0.15 * ramp(t, KOREDEMO, 0.5), True, "chin"
    if t < SNIP - 0.15: return KU0, Y_, "raise", 0.0, True, "chin"
    if t < SNIP + 0.35: return KU0, Y_, "lunge", 0.35 * math.sin(math.pi * ramp(t, SNIP - 0.15, 0.5)), True, "chin"
    if t < RULE4 + 0.3: return KU0, Y_, "hold", 0.0, True, "chin"
    if t < CHOKKIN: return KUF, Y_, "hold", 0.0, True, "chin"
    if t < CUT - 0.15:                                                           # ふりかぶって前へ
        u = ramp(t, CHOKKIN, 0.4); return KUF.lerp(KUL, u), Y_, "raise", -0.1 * u, True, "chin"
    if t < HIT: return KUL, Y_, "lunge", 0.25, True, "chin"
    if t < POMADE:                                                               # 看板が頭に：ふらふら
        w = math.sin((t - HIT) * 14) * (1 - ramp(t, HIT, 1.0)); return KUL + V((0.05 * w, 0, 0)), Y_, "stand", -0.15 * (1 - ramp(t, HIT + 0.2, 0.6)) + 0.08 * w, True, "chin"
    if t < ASK2:                                                                  # ポマード：耳をふさいで、あとずさり
        k = sum(1 for j in range(3) if t >= POMADE + 0.25 + 0.6 * j); p = KUL.lerp(KUF + V((0, -0.2, 0)), k / 3.0)
        jolt = max(0.0, 1 - min(abs(t - (POMADE + 0.25 + 0.6 * j)) for j in range(3)) / 0.2) if t < KIRAI else 0.0
        return p + V((0.03 * math.sin(t * 40) * (t >= KIRAI), 0, 0)), Y_, ("ears" if t >= POMADE + 0.2 else "stand"), -0.2 * jolt - 0.05, True, "chin"
    pf = KUF + V((0, -0.2, 0))
    if t < ASK2 + 0.35:                                                          # 新人の目の前へワープ
        u = ease((t - ASK2) / 0.35); p = pf.lerp(KU0, u); return p, flat(pf, KU0), "hold", 0.2, True, "chin"
    if t < THROW + 0.1: return KU0, Y_, "hold", 0.2 * ramp(t, ASK2 + 0.35, 0.3), True, "chin"
    if t < CATCH:                                                                 # あめに飛びつく
        u = ease((t - THROW - 0.1) / (CATCH - THROW - 0.1)); p = KU0.lerp(CANDYP, u); p.z = 0.25 * math.sin(math.pi * u)
        return p, flat(KU0, CANDYP), "up", 0.3, True, "chin"
    if t < AGAIN: return CANDYP, flat(CANDYP, REIF), "mask", 0.0, True, "chin"
    if t < AGAIN + 0.5:
        u = ease((t - AGAIN) / 0.5); return CANDYP.lerp(KUA, u), flat(KUA, REIF), "hold", 0.0, True, "chin"
    if t < KO: return KUA, flat(KUA, REIF), "hold", 0.3 * ramp(t, AGAIN + 0.5, 0.4), True, "chin"
    if t < HAJIME: return KUA, flat(KUA, REIF), "stand", -0.25 * (1 - ramp(t, KO + 0.2, 0.6)), True, "chin"
    if t < RUNOUT: return KUA, flat(KUA, REIF), "mask", 0.05, True, ("chin" if t < HAJIME + 0.3 else "on")
    if t < RUNOUT + 0.9:                                                          # スキップで帰る
        u = ease((t - RUNOUT) / 0.9); p = KUA.lerp(V((1.5, -7.0, 0)), u); p.z = 0.15 * abs(math.sin(t * 14))
        return p, flat(KUA, V((1.5, -7.0, 0))), "up", 0.0, True, "on"
    if t < RETURN + 0.2: return KUIN, Y_, "stand", 0.0, False, "on"
    if t < CHIME - 0.2:
        u = ease((t - RETURN - 0.2) / 0.8); return V((1.5, -5.6, 0)).lerp(KU0, u), Y_, ("hold" if t > RETURN + 0.6 else "stand"), 0.3 * ramp(t, SOROE, 0.4), True, "on"
    return KUIN, Y_, "stand", 0.0, False, "on"

def sci_state(t):
    """(見える, ひらき角度)"""
    if t < SCISSORS or RUNOUT - 0.2 <= t < RETURN + 0.6 or t >= CHIME - 0.2: return False, 0.0
    if t < SCISSORS + 0.3: return True, 0.5 * ramp(t, SCISSORS, 0.2)
    if t < SNIP: return True, 0.5
    if t < SNIP + 0.12: return True, 0.5 * (1 - (t - SNIP) / 0.12)
    if t < CHOKKIN: return True, 0.08
    if t < CUT: return True, 0.55 * ramp(t, CHOKKIN, 0.3)
    if t < CUT + 0.12: return True, 0.55 * (1 - (t - CUT) / 0.12)
    if THROW + 0.1 <= t < AGAIN: return False, 0.0
    if SOROE <= t < KEKKOU: return True, 0.25 + 0.25 * math.sin((t - SOROE) * 25)
    return True, 0.08

def rei_state(t):
    """(位置, 向き, ポーズ, 前かがみ)"""
    kp = ku_state(t)[0]
    if t < RULE4 - 0.3: return REI0, V((-0.25, -1, 0)).normalized(), "eat", 0.0
    if t < VS: return REI0, NY, "eat", 0.0
    if t < VS + 0.7:
        u = ramp(t, VS, 0.65); p = REI0.lerp(REIF, u); p.z = 1.25 * math.sin(math.pi * min(1.0, max(0.0, (t - VS) / 0.65)))
        return p, NY, "idle", 0.0
    if t < CUT - 0.35: return REIF, NY, "stance", 0.1
    if t < HIT + 0.4: return REIF, NY, "stance", 0.1 + 0.6 * ramp(t, CUT - 0.35, 0.2) * (1 - ramp(t, HIT, 0.35))      # しゃがんでよける
    if t < POMADE: return REIF, NY, "stance", 0.1
    if t < KIRAI + 0.6: return REIF, NY, "jar", 0.05
    if t < THROW - 0.3: return REIF, flat(REIF, kp), "stance", 0.05
    if t < THROW: return REIF, flat(REIF, CANDYP), "windup", -0.05
    if t < THROW + 0.4: return REIF, flat(REIF, CANDYP), "jar", 0.15
    if t < KEIHI + 0.8: return REIF, flat(REIF, kp) if t < RUNOUT else NY, ("stance" if t < FUTSU else "idle"), 0.0
    return REIF, NY, "eat", 0.0

def shin_state(t):
    """(位置, 向き, ポーズ, おじぎ)"""
    pose = "flail" if (MAEGAMI <= t < RULE4 or KIKI <= t < CANDY or KEKKOU <= t < KEKKOU + 1.3) else "idle"
    bow = 0.0
    if KIREI <= t < KIREI + 0.5: bow = -0.15 * math.sin(math.pi * ramp(t, KIREI, 0.5))
    if UNMASK + 0.2 <= t < UNMASK + 0.6 or ASK2 + 0.3 <= t < ASK2 + 0.7: bow = 0.15
    return SHIN0, NY, pose, bow

def head_of(root_pos, d, lean=0.0, hh=1.55):                       # 足もとを軸に lean だけ前へ傾く
    d = V((d.x, d.y, 0)).normalized(); return root_pos + V((0, 0, hh * math.cos(lean))) + d * (hh * math.sin(lean))
def ku_head(t):
    p, d, _, lean, _, _ = ku_state(t); return head_of(p, d, lean, 1.53)
def shin_head(t):
    p, d, _, bow = shin_state(t); return head_of(p, d, bow)
def rei_head(t):
    p, d, _, lean = rei_state(t); return head_of(p, d, lean, 1.45)

# ---------------------------------------------------------------- カメラ
cam = W.camera((0, -2, 1.5), (0, 0, 1.4), lens=30, fstop=4.0)
cam.data.dof.use_dof = True
cam.data.clip_end = 300
MASTER = (V((3.9, -1.45, 1.35)), V((2.0, -1.45, 0.95)), 12)
DOORV = (V((0.4, -1.2, 1.45)), V((1.5, -4.3, 1.15)), 20)
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    """顔のアップ：向いている方向の正面から"""
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
def CK(t):
    """(カメラ位置, 注視点, 焦点距離)"""
    kh = ku_head(t); sh = shin_head(t); rh = rei_head(t)
    kd = ku_state(t)[1]; rd = rei_state(t)[1]
    if t < ASK:
        u = ramp(t, 0, ASK); return V((0.3, 3.1, 1.7)).lerp(V((0.32, 3.05, 1.68)), u), V((1.5, -2.0, 1.1)).lerp(V((1.5, 0.5, 1.25)), u), 20
    if t < KIREI: return CU(kh, kd, lerp(1.1, 0.95, ramp(t, ASK, KIREI - ASK)), 0.12, 0.0, 30)
    if t < UNMASK: return CU(sh, NY, 0.95, -0.1, 0.02, 30)
    if t < SCISSORS: return CU(kh, kd, lerp(0.95, 0.8, ramp(t, UNMASK, SCISSORS - UNMASK)), 0.08, 0.0, 30)
    if t < SNIP + 0.5:
        return V((-1.0, 2.55, 1.55)), V((1.5, 2.55, 1.5)), 14
    if t < RULE4: return CU(sh, NY, 0.9, -0.1, 0.06, 28)
    if t < VS:
        u = ramp(t, RULE4, 1.6); return V((2.98, 2.35, 1.5)).lerp(V((2.96, 2.45, 1.5)), u), REI0 + V((0, 0, 1.42)), 36
    if t < FIGHT:
        u = ramp(t, VS, FIGHT - VS); return MASTER[0] + V((0, 0, 0.3 * (1 - u))), MASTER[1] + V((0, 1.0 * (1 - u), 0.3 * (1 - u))), lerp(12, 14, u)
    if t < POMADE:
        return MASTER[0] + V((0, 0, 0.15)), MASTER[1] + V((0, 0, 0.25)), 12
    if t < KIRAI: return MASTER[0] + V((0, -0.2, 0)), MASTER[1] + V((0, -0.2, 0.1)), 13
    if t < ASK2: return CU(kh, kd, 0.95, 0.1, 0.0, 28)
    if t < ASK2 + 0.35: return MASTER[0], MASTER[1].lerp(V((1.6, 0.6, 1.1)), ramp(t, ASK2, 0.3)), 12
    if t < KIKI: return CU(kh, kd, 0.75, 0.08, -0.04, 26)
    if t < CANDY: return CU(sh, NY, 0.9, -0.1, 0.04, 28)
    if t < OISHII: return MASTER[0], MASTER[1], 12
    if t < AGAIN: return CU(kh, kd, 0.8, 0.1, 0.0, 30)
    if t < AGAIN + 0.6: return MASTER[0], MASTER[1], 13
    if t < FUTSU: return CU(kh, kd, lerp(0.75, 0.62, ramp(t, AGAIN + 0.6, FUTSU - AGAIN - 0.6)), 0.12, 0.0, 26)
    if t < KO: return CU(rh, rd, 0.65, -0.18, 0.02, 26)
    if t < HAJIME: return MASTER[0], MASTER[1], 12
    if t < RUNOUT: return CU(kh, kd, 0.68, 0.12, 0.0, 26)
    if t < REPAIR:
        p_ = ku_state(t)[0]; return DOORV[0], DOORV[1].lerp(p_ + V((0, 0, 1.1)), 0.6), DOORV[2]
    if t < KEIHI: return CU(sh, NY, 0.95, -0.1, 0.02, 30)
    if t < RETURN: return CU(rh, rd, 0.95, -0.1, 0.02, 32)
    if t < SOROE:
        u = ramp(t, RETURN, SOROE - RETURN); return V((0.3, 3.1, 1.7)), V((1.5, -3.0, 1.1)).lerp(V((1.5, 0.5, 1.25)), u), 20
    if t < KEKKOU: return CU(kh, kd, 0.95, 0.12, 0.0, 30)
    if t < SHINYA: return CU(sh, NY, 0.95, -0.1, 0.02, 30)
    if t < CHIME: return CU(rh, rd, 0.95, -0.1, 0.02, 32)
    u = ramp(t, CHIME, END - CHIME); return V((0.4, -1.2, 1.55)).lerp(V((0.45, -1.35, 1.5)), u), V((1.5, Y0, 1.45)), lerp(22, 26, u)

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
IMPS = [(VIOL, 0.5), (SNIP, 0.5), (VS, 0.6), (VS + 0.45, 0.8), (FIGHT + 0.5, 0.9), (CUT, 0.4), (HIT, 1.0),
        (POMADE + 0.25, 0.4), (POMADE + 0.85, 0.4), (POMADE + 1.45, 0.5), (ASK2 + 0.35, 0.5), (CATCH, 0.4), (KO, 1.0), (CHIME + 0.6, 0.4)]
def meta(t):
    imp = 0.0
    for a_, g_ in IMPS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.4) * g_)
    dash = 0.0
    for a_ in (VS + 0.1, CHOKKIN, ASK2, THROW + 0.1, RUNOUT):
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    white = max(0.6 * max(0.0, 1 - abs(t - KO) / 0.12), 0.5 * max(0.0, 1 - abs(t - HIT) / 0.1))
    creep = 0.4 if (UNMASK <= t < SCISSORS or ASK2 + 0.35 <= t < KIKI) else 0.0
    g = max(spike(t, UNMASK + 0.2, 0.3, 0.4), spike(t, VIOL, 0.5, 0.4), spike(t, CHIME + 0.5, 0.5, 0.5))
    return dict(t=t, kind="", edit=0.0, pov=False, dash=dash, impact=imp, white=min(1.0, white), red=0.0, creep=creep, glitch=g, crack=0.0)

REI_HAND = {"eat": V((-0.1, 0.24, 1.36)), "jar": V((-0.12, 0.5, 1.5)), "windup": V((-0.3, -0.12, 1.62))}
KU_HAND = {"hold": V((-0.18, 0.42, 1.16)), "raise": V((-0.2, 0.17, 1.76)), "lunge": V((-0.12, 0.67, 1.52)), "stand": V((-0.2, 0.05, 0.8)),
           "mask": V((-0.07, 0.19, 1.38)), "ears": V((-0.15, 0.03, 1.45)), "up": V((-0.38, 0.14, 1.74))}
def place(tv):
    t = remap(tv)
    jr = random.Random(int(tv * FPS) * 7 + 3)
    # ---- 口裂け女
    kp, kd, kpose, klean, kvis, kmask = ku_state(t)
    for pn, (r_, tx_) in KU.items():
        on = kvis and pn == kpose; show(r_, on)
        if not on: continue
        face_dir(r_, kp, kd); r_.rotation_euler.x = -klean
        tk = talking("kuchi", t); m_ = mouth("kuchi", t); bl = blink(t, 2)
        if kmask == "on":
            if t >= HAJIME: e = "blushtalk" if (tk and m_) else ("blushsmile" if t >= RUNOUT else "blush")
            elif t >= RETURN: e = ("smiletalk" if m_ else "smile") if tk else "smile"
            else: e = ("talk" if m_ else "base") if tk else ("blink" if bl else "base")
        else:
            if HIT <= t < POMADE: e = "dizzy"
            elif CATCH <= t < AGAIN: e = "heart"
            elif KO <= t < HAJIME + 0.3: e = "slitshock" if t < KO + 0.4 else "blush"
            elif POMADE + 0.2 <= t < ASK2: e = "slittalk" if (tk and m_) else "slitshock"
            else: e = ("slittalk" if m_ else "slitshock") if tk else "slitshock"
        T.set_expr(tx_, "kuchi", e)
    kr = KU[kpose][0]; bpy.context.view_layer.update(); KM = kr.matrix_world
    for o in objs(MASK): o.hide_render = not kvis
    if kvis:
        mm = MASK_ON if kmask == "on" else MASK_CHIN
        if kpose == "mask" and UNMASK <= t < UNMASK + 0.45:
            u = ramp(t, UNMASK + 0.05, 0.3); mm = MASK_ON.lerp(MASK_CHIN, u) if hasattr(MASK_ON, "lerp") else (MASK_ON if u < 0.5 else MASK_CHIN)
        if kpose == "mask" and HAJIME <= t < HAJIME + 0.45:
            u = ramp(t, HAJIME + 0.05, 0.3); mm = MASK_CHIN if u < 0.5 else MASK_ON
        MASK.matrix_world = KM @ mm
    sv, sa = sci_state(t)
    sv = sv and kvis and kpose != "mask"
    for o in objs(SCI): o.hide_render = not sv
    if sv:
        hp_ = KM @ KU_HAND.get(kpose, KU_HAND["hold"])
        q = kr.matrix_world.to_quaternion()
        if kpose == "raise": tilt = Euler((-0.3, 0, 0)).to_quaternion()
        elif kpose == "lunge": tilt = Euler((-1.4, 0, 0)).to_quaternion()
        else: tilt = Euler((-1.2, 0, 0)).to_quaternion()
        SCI.matrix_world = Matrix.Translation(hp_) @ (q @ tilt).to_matrix().to_4x4() @ Matrix.Translation(V((0, 0, 0.13)))
        for bl_, sd in BLADES: bl_.rotation_euler = (0, sd * sa * 0.5, 0)
    # ---- 新人
    sp, sd_, spose, bow = shin_state(t)
    for pn, (r_, tx_) in SHIN.items():
        on = pn == spose; show(r_, on)
        if not on: continue
        face_dir(r_, sp, sd_); r_.rotation_euler.x = -bow
        tk = talking("shin", t); m_ = mouth("shin", t)
        if t < UNMASK: e = ("smiletalk" if m_ else "smile") if tk else ("blink" if blink(t, 5) else "smile")
        elif REPAIR <= t < RETURN: e = ("sadtalk" if m_ else "sad") if tk else ("sadblink" if blink(t, 5) else "sad")
        else: e = ("shock" if m_ else "shockc") if tk else ("blink" if blink(t, 5) and t > RULE4 else "shockc")
        T.set_expr(tx_, "yota", e)
    for o in SHIN_BANGS: o.hide_render = True if t >= SNIP else o.hide_render
    for k, o in enumerate(HAIRBITS):
        u = t - SNIP
        o.hide_render = not (0 <= u < 0.9)
        if not o.hide_render:
            p0 = shin_head(SNIP) + V((-0.07 + 0.024 * k, -0.12, 0.08))
            o.location = p0 + V((0.08 * math.sin(k * 2.1) * u, -0.15 * u, -2.2 * u * u)); o.rotation_euler = (2.0 + k + 6 * u, 0.5 * k, 3 * u)
    # ---- レイ
    rp, rd, rpose, lean = rei_state(t)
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
        BUN.location = RM @ REI_HAND["eat"]; b_ = 0.85 if t > RULE4 + 0.8 else 1.0; BUN.scale = (b_, b_, 0.75 * b_)
    jv = rpose == "jar" and t < KIRAI + 0.6
    for o in objs(JAR): o.hide_render = not jv
    if jv: JAR.location = RM @ REI_HAND["jar"]; JAR.rotation_euler = (0, 0, rr_.rotation_euler.z + 0.2 * math.sin(t * 9))
    # ---- べっこうあめ
    cv = None
    if THROW - 0.3 <= t < THROW: cv = RM @ REI_HAND["windup"]
    elif THROW <= t < CATCH:
        u = (t - THROW) / (CATCH - THROW); a_ = rei_head(THROW) + V((0, 0, 0.2)); b_ = CANDYP + V((0, 0, 1.3))
        cv = a_.lerp(b_, u) + V((0, 0, 0.7 * math.sin(math.pi * u)))
    elif CATCH <= t < AGAIN: cv = KM @ KU_HAND["mask"]
    for o in objs(CANDYO): o.hide_render = cv is None
    if cv is not None: CANDYO.location = cv; CANDYO.rotation_euler = (0.3, t * (14 if THROW <= t < CATCH else 0.5), 0)
    # ---- つり看板
    if t < CUT: sp_ = SIGN0.copy(); sr = (0.04 * math.sin(t * 1.3), 0, 0)
    elif t < HIT:
        u = (t - CUT) / (HIT - CUT); top = ku_head(HIT) + V((0, 0, 0.3)); sp_ = SIGN0.lerp(top, u * u); sr = (0.3 * u, 0, 0)
    else:
        u = min(1.0, (t - HIT) / 0.5); top = ku_head(HIT) + V((0, 0, 0.3)); sp_ = top.lerp(KUL + V((0.45, 0.25, 0.16)), ease(u)); sp_.z += 0.25 * math.sin(math.pi * u)
        sr = (lerp(0.3, math.pi / 2, ease(u)), 0, 0.8 * ease(u))
    POPSIGN.location = sp_; POPSIGN.rotation_euler = sr
    for o in STRINGS: o.hide_render = t >= CUT
    # ---- 衝撃波
    WAVE.hide_render = True
    for a_, dur, r1, z_, ctr in ((HIT, 0.4, 1.0, 1.7, KUL), (KO, 0.6, 2.2, 1.5, KUA)):
        if a_ <= t < a_ + dur:
            u = (t - a_) / dur; WAVE.hide_render = False; WAVE.location = ctr + V((0, 0, z_)); WAVE.scale = (0.2 + r1 * ease(u),) * 2 + (1.0,)
            WAVE.rotation_euler = (math.pi / 2, 0, 0)
            WAVE_A.inputs[1].default_value = 1.0 - u
    # ---- 自動ドアと次の客
    op_ = door_open(t)
    for o, p0, dd in DOORS: o.location = p0 + V((dd * 0.85 * op_, 0, 1.15))
    nv = t >= CHIME - 0.2
    NEXT.hide_render = not nv
    for c in NEXT.children: c.hide_render = not nv
    NEXT.location = V((1.5, Y0 - 1.1 + 0.4 * ramp(t, CHIME + 0.5, 1.5), 0)); NEXT.rotation_euler = (0.08 * ramp(t, CHIME + 1.2, 0.4), 0, 0)
    door_l.energy = 300 * ramp(t, CHIME - 0.2, 0.4)
    # ---- 光
    flick = 0.3 if ((UNMASK <= t < SCISSORS or ASK2 + 0.35 <= t < KIKI) and jr.random() < 0.12) else 1.0
    for l in LIGHTS: l.energy = 150 * flick
    tube.node_tree.nodes["Emission"].inputs[1].default_value = 4.0 * flick
    fight = ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.3, 0.6))
    MAG.energy = 600 * fight; GRN.energy = 450 * fight
    MAGO.location = kp + V((-1.2, -1.2, 2.4)); W.aim(MAGO, kp + V((0, 0, 1.0)))
    GRNO.location = rp + V((1.6, 1.0, 2.6)); W.aim(GRNO, rp + V((0, 0, 1.1)))
    # ---- カメラ
    camp, look, lens = CK(t)
    sway = V((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    im = meta(tv)["impact"]
    shake = V((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * 0.04 * im
    cam.location = camp + sway + shake; W.aim(cam, look); cam.data.lens = lens
    if TEST:
        import bpy_extras
        bpy.context.view_layer.update()
        for nm, q_ in (("kuchi", ku_head(t)), ("shin", shin_head(t)), ("rei", rei_head(t))):
            print("PROJ t=%.2f %s %s" % (tv, nm, tuple(round(x, 2) for x in bpy_extras.object_utils.world_to_camera_view(sc, cam, q_))))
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
