"""
create_kb3n.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第3話「顔のない客」（のっぺらぼう版）
  わかりやすさ重視：1カット1アクション、ため→当たり→結果を同じ画面で、戦いは「入口→レイ→レジ」の一直線（マスターショット）。
  python create_kb3n.py [--samples 12] [--thr 0.06] [--res 0.667] [--test 24,100,...]
  2コマ打ち：偶数コマだけ描いて、奇数コマは前のコマを複製（メタは毎コマ）
"""
import os, sys, math, json, time, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
import s2_world as W, s3_toon as T, blk_hair as H
from kb3n_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "12")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.667"))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB3N" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.75
LINES = json.load(open(os.path.join(HERE, "kb3n_lines.json"), encoding="utf-8"))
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
# のっぺらぼう：スーツのサラリーマン（顔はなにもない）。腕はのびる
NOP_POSES = {
    "stand": None,
    "swipe": {"R": ((-0.22, 0.32, 1.36), (-0.12, 0.62, 1.5))},
    "reach": {"R": ((-0.2, 0.5, 1.42), (-0.14, 1.18, 1.5))},
    "up": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.14, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.14, 1.72))},
}
tie_m = W.mat("tie", (0.55, 0.06, 0.08), 0.5); shirt_m = W.mat("nshirt", (0.95, 0.95, 0.95), 0.6)
def noppera(name, poses):
    out = {}
    for pn, arms in poses.items():
        r_, tx_ = T.boy(name + "_" + pn, (0, 0, 0), hair=(0.05, 0.05, 0.06), face="noppe", expr="blank", arms=arms); pbr(r_, SUIT)
        for o in list(r_.children):
            if "_bang" in o.name: bpy.data.objects.remove(o, do_unlink=True)          # 前髪なし（オールバック）
        W.box(name + "_tie", (0, 0.135, 1.2), (0.05, 0.012, 0.26), tie_m).parent = r_
        W.box(name + "_shirtv", (0, 0.128, 1.3), (0.09, 0.01, 0.1), shirt_m).parent = r_
        out[pn] = (r_, tx_)
    return out
NOP = noppera("nop", NOP_POSES)
FRIENDS = [noppera("fr%d" % k, {"stand": None})["stand"] for k in range(3)]
bpy.context.view_layer.update()
# とんでいく顔（シール）
fm_, FTEX = T.decal_mat("flyface", A("face_yota_smile.png"))
bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.pi / 2, 0, 0)); FLYFACE = bpy.context.object; FLYFACE.name = "flyface"
FLYFACE.scale = (0.205, 0.154, 1); bpy.ops.object.transform_apply(scale=True, location=False, rotation=True)
FLYFACE.data.materials.append(fm_); FLYFACE.visible_shadow = False; to_nol(FLYFACE)
# レジ袋
bagm = W.mat("bagm", (0.97, 0.97, 0.95), 0.45)
BAGO = bpy.data.objects.new("bag", None); bpy.context.collection.objects.link(BAGO)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, segments=24, ring_count=12); bb = bpy.context.object; bb.scale = (1.05, 1.0, 1.25); bb.data.materials.append(bagm)
rb = random.Random(3)
for v in bb.data.vertices: v.co += V((rb.uniform(-0.012, 0.012), rb.uniform(-0.012, 0.012), rb.uniform(-0.012, 0.012)))
bpy.ops.object.shade_smooth(); bb.parent = BAGO; bb.location = (0, 0, 0.02)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.008, location=(0.07 * sx, 0, 0.21), rotation=(0, math.pi / 2, 0))
    h_ = bpy.context.object; h_.data.materials.append(bagm); h_.parent = BAGO
W.box("baglogo", (0, 0.152, 0.0), (0.1, 0.005, 0.06), W.mat("baglogo", (0.2, 0.6, 0.3), 0.5)).parent = BAGO
# 油性ペン（特大）
PEN = bpy.data.objects.new("pen", None); bpy.context.collection.objects.link(PEN)
cylp("penbody", (0, 0, 0.18), 0.032, 0.36, W.mat("penbody", (0.95, 0.95, 0.95), 0.4), parent=PEN)
cylp("pencap", (0, 0, -0.06), 0.035, 0.13, W.mat("pencap", (0.03, 0.03, 0.03), 0.4), parent=PEN)
cylp("penband", (0, 0, 0.28), 0.034, 0.05, W.mat("penband", (0.03, 0.03, 0.03), 0.4), parent=PEN)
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
MAG, MAGO = spot("mag", (0.75, 0.3, 1.0)); GRN, GRNO = spot("grn", (0.2, 1.0, 0.5))
door_l = bpy.data.lights.new("doorback", "AREA"); door_l.size = 2.5; door_l.energy = 0; door_l.color = (0.6, 0.7, 1.0)
DLO = bpy.data.objects.new("doorback", door_l); bpy.context.collection.objects.link(DLO); DLO.location = (1.5, Y0 - 2.2, 1.6); W.aim(DLO, (1.5, Y0, 1.2))
# 肉まん
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0)); BUN = bpy.context.object; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(W.mat("bun", (0.97, 0.95, 0.9), 0.7, sss=0.2)); bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- こわれる物（たなに激突）
rr2 = random.Random(77)
GITEMS = [o for o in STORE_END if o.type == "MESH" and o.name.startswith("item") and abs(o.location.x - (-0.42)) < 0.1 and -2.6 < o.location.y < -0.8 and o.location.z > 0.3]
GIT_D = [(o, o.location.copy(), o.rotation_euler.copy(), V((rr2.uniform(0.6, 2.2), rr2.uniform(-1.2, 1.2), rr2.uniform(0.5, 2.5))),
          V((rr2.uniform(-12, 12), rr2.uniform(-12, 12), rr2.uniform(-12, 12))), rr2.uniform(0, 0.15)) for o in GITEMS[::2]]

# ---------------------------------------------------------------- 位置
SHIN0 = V((1.5, 3.3, 0)); REI0 = V((2.9, 3.3, 0)); REIB = V((2.6, 3.3, 0))
NOP0 = V((1.5, 1.75, 0)); NOPIN = V((1.5, -5.8, 0)); NOPF = V((2.0, -2.15, 0)); CRASHG = V((-0.12, -1.7, 0))
REIF = V((2.0, -0.75, 0)); SH2 = V((1.55, -2.35, 0)); FK2 = V((2.45, -2.35, 0)); REIP = V((2.95, -1.8, 0))
FR_P = [V((0.95, -4.3, 0)), V((2.05, -4.3, 0)), V((1.5, -4.9, 0))]; NOPRET = V((1.5, -3.7, 0))
HITSTOP = [(CRASH, 0.15), (SLAPAT, 0.15), (KO, 0.17)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def door_open(t):
    o = 0.0
    for a, b in ((0.2, 2.2), (RUNOUT - 0.1, RUNOUT + 1.4), (RETURN - 0.3, TOMODACHI + 0.5), (CHIME, 99)):
        if a <= t < b: o = max(o, min(1.0, (t - a) / 0.35, (b - t) / 0.35))
    return o
Z_ = V((0, 0, 1))
Y_ = V((0, 1, 0)); NY = V((0, -1, 0))

def nop_state(t):
    """(位置, 向き, ポーズ, 前かがみ, 見える)"""
    if t < 0.4: return NOPIN, Y_, "stand", 0.45, False
    if t < SMILE - 0.2:
        u = ease((t - 0.4) / (SMILE - 0.6)); p = NOPIN.lerp(NOP0, u); p.z = 0.02 * abs(math.sin(t * 12)); return p, Y_, "stand", 0.45, True
    if t < REVEAL: return NOP0, Y_, "stand", 0.45, True
    if t < SWIPE: return NOP0, Y_, "stand", 0.45 * (1 - ramp(t, REVEAL, 0.35)), True
    if t < SWIPE + 0.45: return NOP0, Y_, "swipe", 0.0, True
    if t < RULE3 + 0.3: return NOP0, Y_, "stand", 0.0, True
    if t < STRETCH0: return NOPF, Y_, "stand", 0.0, True
    if t < STRETCH1 + 0.45: return NOPF, Y_, "reach", 0.15, True
    if t < BAGON + 0.1: return NOPF, Y_, "stand", -0.1 * ramp(t, BAGON - 0.1, 0.2), True
    if t < CRASH:                                                               # 前が見えない：よろよろ → たなへ
        u = (t - BAGON - 0.1) / (CRASH - BAGON - 0.1); p = NOPF.lerp(CRASHG, ease(u) ** 1.4)
        p.y += 0.25 * math.sin(u * 9); d = (CRASHG - NOPF).normalized(); d = (d + V((0.5 * math.sin(t * 13), 0, 0))).normalized()
        return p, d, "up", 0.12 * math.sin(t * 15), True
    if t < NARI: return CRASHG + V((0.08, 0, 0)), V((1, 0.2, 0)).normalized(), "up", -0.25 * (1 - ramp(t, CRASH, 0.3)) - 0.1, True
    if t < NARI + 0.35:
        u = ease((t - NARI) / 0.35); return (CRASHG + V((0.08, 0, 0))).lerp(FK2, u), Y_, "stand", 0.2 * math.sin(math.pi * u), True
    if t < PEELAT: return FK2, Y_, "stand", 0.0, True
    if t < SLAPAT + 0.2: return FK2, Y_, "stand", -0.2 * math.sin(math.pi * ramp(t, PEELAT, 0.4)), True
    if t < KO: return FK2, Y_, "stand", (0.12 * ramp(t, HOSHII, 0.4) if t < UPPER else 0.0), True
    if t < RUNOUT: return FK2, Y_, "up", -0.1, True
    if t < RUNOUT + 0.9:                                                         # スキップで帰る
        u = ease((t - RUNOUT) / 0.9); p = FK2.lerp(V((1.5, -7.0, 0)), u); p.z = 0.15 * abs(math.sin(t * 14))
        return p, NY, "up", 0.0, True
    if t < RETURN + 0.25: return NOPIN, Y_, "stand", 0.0, False
    if t < CHIME - 0.2:
        u = ease((t - RETURN - 0.25) / 0.7); return V((1.5, -5.6, 0)).lerp(NOPRET, u), Y_, "stand", (0.35 * math.sin(math.pi * ramp(t, TOMODACHI + 1.0, 0.8))), True
    return NOPIN, Y_, "stand", 0.0, False

def friend_state(k, t):
    if not (RETURN + 0.25 <= t < CHIME - 0.2): return None
    u = ease((t - RETURN - 0.25 - 0.1 * k) / 0.8); p = (FR_P[k] - V((0, 1.4, 0))).lerp(FR_P[k], u)
    return p, Y_, (0.35 * math.sin(math.pi * ramp(t, TOMODACHI + 1.1 + 0.1 * k, 0.8)))

def rei_state(t):
    """(位置, 向き, ポーズ, 前かがみ)"""
    if t < RULE3 - 0.3: return REI0, V((-0.25, -1, 0)).normalized(), "eat", 0.0
    if t < VS: return REI0, NY, "eat", 0.0
    if t < VS + 0.7:
        u = ramp(t, VS, 0.65); p = REI0.lerp(REIF, u); p.z = 1.25 * math.sin(math.pi * min(1.0, max(0.0, (t - VS) / 0.65)))
        return p, NY, "idle", 0.0
    if t < BAG: return REIF, NY, "stance", 0.1
    if t < BAGON + 0.3: return REIF, NY, "bag", 0.15 * math.sin(math.pi * ramp(t, BAG + 0.2, 0.6))
    if t < PEELAT - 0.35:
        p_ = nop_state(t)[0]; d = V((p_.x - REIF.x, p_.y - REIF.y, 0))
        return REIF, d.normalized() if d.length > 0.3 else NY, "stance", 0.05
    if t < PEELAT - 0.1:
        u = ease((t - PEELAT + 0.35) / 0.25); return REIF.lerp(REIP, u), (FK2 - REIP).normalized(), "stance", 0.2
    tofk = (FK2 - REIP); tofk.z = 0; tofk.normalize()
    if t < SLAPAT + 0.3: return REIP, tofk, "peel", 0.1
    if t < UPPER: return REIP, tofk, "stance", 0.05
    if t < DRAW: return REIP, tofk, "pen", 0.0
    if t < KO + 0.1: return REIP + V((0.03 * math.sin(t * 60), 0.03 * math.cos(t * 47), 0)), tofk, "draw", 0.1
    if t < RUNOUT + 0.2: return REIP, tofk, "pen", 0.0
    return REIP, NY, ("pen" if t >= SHINYA else "idle"), 0.0

def shin_state(t):
    """(位置, 向き, ポーズ, おじぎ)"""
    if t < NARI - 0.2:
        pose = "flail" if MUMBLE <= t < RULE3 else "idle"
        return SHIN0, NY, pose, (-0.12 if REVEAL <= t < REVEAL + 0.4 else 0.0)
    if t < SLAPAT: return SH2, Y_, ("flail" if HONMONO + 1.4 <= t < PEEL else "idle"), 0.0
    if t < SLAPAT + 0.3: return SH2, Y_, "idle", -0.25 * math.sin(math.pi * ramp(t, SLAPAT, 0.3))
    if t < RUNOUT: return SH2, (Y_ if t < MODOTTA else V((0.5, 1, 0)).normalized()), ("flail" if MODOTTA <= t < MODOTTA + 1.3 else "idle"), 0.0
    return SH2, NY, ("flail" if DANTAI <= t < DANTAI + 1.3 else "idle"), (-0.12 if REPAIR <= t < REPAIR + 0.3 else 0.0)

def head_of(root_pos, d, lean=0.0): return root_pos + V((0, 0, 1.55 - 0.3 * abs(lean))) + d * (0.4 * max(0.0, lean))
def nop_head(t):
    p, d, _, lean, _ = nop_state(t); return head_of(p, d, lean)
def shin_head(t):
    p, d, _, bow = shin_state(t); return head_of(p, d, -bow)
def rei_head(t):
    p, _, _, _ = rei_state(t); return p + V((0, 0, 1.45))

# ---------------------------------------------------------------- カメラ
cam = W.camera((0, -2, 1.5), (0, 0, 1.4), lens=30, fstop=4.0)
cam.data.dof.use_dof = True
cam.data.clip_end = 300
MASTER = (V((3.9, -1.45, 1.35)), V((2.0, -1.45, 0.95)), 12)
DOORV = (V((0.4, -1.2, 1.45)), V((1.5, -4.3, 1.15)), 20)
def CK(t):
    """(カメラ位置, 注視点, 焦点距離)"""
    nh = nop_head(t); sh = shin_head(t); rh = rei_head(t)
    if t < SMILE:
        u = ramp(t, 0, SMILE); return V((1.0, 3.75, 1.75)).lerp(V((1.02, 3.7, 1.72)), u), V((1.5, -2.0, 1.1)).lerp(V((1.5, 0.5, 1.2)), u), 20
    if t < REVEAL:
        u = ramp(t, SMILE, REVEAL - SMILE); return V((1.05, 1.15, 1.62)).lerp(V((1.07, 1.25, 1.6)), u), sh, 30
    if t < SWIPE:
        u = ramp(t, REVEAL, SWIPE - REVEAL); return V((1.62, 2.95, 1.6)).lerp(V((1.6, 2.75, 1.58)), u), nh, lerp(32, 36, u)
    if t < MIMIC:
        return V((-1.0, 2.55, 1.5)), V((1.5, 2.55, 1.45)), 14
    if t < MUMBLE:
        u = ramp(t, MIMIC, MUMBLE - MIMIC); return V((1.62, 2.95, 1.6)).lerp(V((1.6, 2.85, 1.58)), u), nh, 32
    if t < RULE3:
        u = ramp(t, MUMBLE, RULE3 - MUMBLE); return V((1.45, 2.15, 1.5)).lerp(V((1.46, 2.22, 1.5)), u), sh, 30
    if t < VS:
        u = ramp(t, RULE3, 1.6); return V((2.98, 2.35, 1.5)).lerp(V((2.96, 2.45, 1.5)), u), REI0 + V((0, 0, 1.42)), 36
    if t < FIGHT:
        u = ramp(t, VS, FIGHT - VS); return MASTER[0] + V((0, 0, 0.3 * (1 - u))), MASTER[1] + V((0, 1.0 * (1 - u), 0.3 * (1 - u))), lerp(12, 14, u)
    if t < CRASH + 0.3:
        u = ramp(t, BAGON, CRASH - BAGON); return MASTER[0], MASTER[1].lerp(V((0.2, -1.6, 0.85)), u), MASTER[2]
    if t < NARI:
        u = ramp(t, CRASH + 0.3, NARI - CRASH); return V((0.75, -1.15, 0.95)).lerp(V((0.72, -1.2, 0.95)), u), nh, 26
    if t < MODOTTA:
        return V((1.1, 0.4, 1.75)), V((2.0, -2.35, 1.2)), 18          # レイの頭が真ん中をふさがないよう左寄りから
    if t < HOSHII:
        u = ramp(t, MODOTTA, HOSHII - MODOTTA); return V((1.5, -1.45, 1.5)).lerp(V((1.5, -1.52, 1.5)), u), sh, 30
    if t < UPPER:
        u = ramp(t, HOSHII, UPPER - HOSHII); return V((2.38, -1.4, 1.42)).lerp(V((2.4, -1.48, 1.42)), u), nh, 32
    if t < DRAW:
        return V((2.62, -2.5, 1.45)), rh, 30
    if t < RUNOUT:
        u = ramp(t, DRAW, RUNOUT - DRAW); return V((2.4, -1.5, 1.52)).lerp(V((2.4, -1.58, 1.52)), u), nh, 34
    if t < REPAIR:
        p_ = nop_state(t)[0]; return DOORV[0], DOORV[1].lerp(p_ + V((0, 0, 1.1)), 0.6), DOORV[2]
    if t < KEIHI:
        u = ramp(t, REPAIR, KEIHI - REPAIR); return V((1.52, -3.3, 1.5)).lerp(V((1.52, -3.2, 1.5)), u), sh, 30
    if t < RETURN:
        u = ramp(t, KEIHI, RETURN - KEIHI); return V((2.95, -2.85, 1.48)).lerp(V((2.95, -2.75, 1.48)), u), rh, 34
    if t < DANTAI:
        u = ramp(t, RETURN, DANTAI - RETURN); return DOORV[0], DOORV[1], lerp(20, 24, u)
    if t < SHINYA:
        u = ramp(t, DANTAI, SHINYA - DANTAI); return V((1.52, -3.0, 1.5)).lerp(V((1.52, -2.9, 1.5)), u), sh, 30
    if t < CHIME:
        u = ramp(t, SHINYA, CHIME - SHINYA); return V((2.95, -2.85, 1.48)).lerp(V((2.95, -2.75, 1.48)), u), rh, 34
    u = ramp(t, CHIME, END - CHIME); return V((0.4, -1.2, 1.55)).lerp(V((0.45, -1.35, 1.5)), u), V((1.5, Y0, 1.45)), lerp(22, 26, u)

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
IMPS = [(VIOL, 0.5), (SWIPE + 0.1, 0.5), (FACEFLY1, 0.6), (VS, 0.6), (VS + 0.45, 0.8), (FIGHT + 0.5, 0.9), (BAGON, 0.5), (CRASH, 1.0),
        (NARI, 0.5), (SLAPAT, 0.9), (KO, 1.0), (CHIME + 0.6, 0.4)]
def meta(t):
    imp = 0.0
    for a_, g_ in IMPS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.4) * g_)
    dash = 0.0
    for a_ in (VS + 0.1, STRETCH0, NARI, PEELAT - 0.3, RUNOUT):
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    if DRAW <= t < KO: dash = 0.7
    white = max(0.6 * max(0.0, 1 - abs(t - KO) / 0.12), 0.5 * max(0.0, 1 - abs(t - CRASH) / 0.1), 0.5 * max(0.0, 1 - abs(t - SLAPAT) / 0.1))
    creep = 0.4 if REVEAL <= t < SWIPE else 0.0
    g = max(spike(t, REVEAL, 0.25, 0.4), spike(t, VIOL, 0.5, 0.4), spike(t, CHIME + 0.5, 0.5, 0.5))
    return dict(t=t, kind="", edit=0.0, pov=False, dash=dash, impact=imp, white=min(1.0, white), red=0.0, creep=creep, glitch=g, crack=0.0)

REI_HAND = {"eat": V((-0.1, 0.24, 1.36)), "pen": V((-0.22, 0.12, 1.58)), "draw": V((-0.1, 0.6, 1.46)), "peel": V((-0.14, 0.62, 1.46)), "bag": V((0.0, 0.52, 1.62))}
def place(tv):
    t = remap(tv)
    jr = random.Random(int(tv * FPS) * 7 + 3)
    # ---- のっぺらぼう
    np_, nd, npose, nlean, nvis = nop_state(t)
    for pn, (r_, tx_) in NOP.items():
        on = nvis and pn == npose; show(r_, on)
        if not on: continue
        face_dir(r_, np_, nd); r_.rotation_euler.x = -nlean
        tk = talking("noppe", t) or talking("fake", t); m_ = mouth("noppe", t) or mouth("fake", t)
        if FACEFLY1 <= t < PEELAT: T.set_expr(tx_, "yota", ("smiletalk" if m_ else "smile") if tk else ("blink" if blink(t, 2) else "smile"))
        elif t >= KO: T.set_expr(tx_, "noppe", ("henotalk" if m_ else "heno") if tk else ("henoblink" if blink(t, 2) else "heno"))
        elif HOSHII - 0.2 <= t < DRAW: T.set_expr(tx_, "noppe", "sad")
        else: T.set_expr(tx_, "noppe", "blank")
    for k, (r_, tx_) in enumerate(FRIENDS):
        fs_ = friend_state(k, t); show(r_, fs_ is not None)
        if fs_: face_dir(r_, fs_[0], fs_[1]); r_.rotation_euler.x = -fs_[2]
    # ---- レジ袋
    bv = BAGON - 0.35 <= t < NARI
    for o in objs(BAGO): o.hide_render = not bv
    if bv:
        nm_ = NOP[npose][0]; bpy.context.view_layer.update()
        hp_ = nm_.matrix_world @ V((0, 0, 1.6))
        if t < BAGON:
            u = (t - BAGON + 0.35) / 0.35; s_ = REIF + V((0, -0.5, 1.65)); p = s_.lerp(hp_, u); p.z += 0.35 * math.sin(math.pi * u)
            BAGO.location = p; BAGO.rotation_euler = (0, 0, u * 6); BAGO.scale = (0.7 + 0.3 * u,) * 3
        else:
            BAGO.matrix_world = nm_.matrix_world @ Matrix.Translation(V((0, 0, 1.6))); BAGO.scale = (1, 1, 1)
    # ---- とんでいく顔
    fv = None
    if FACEFLY0 <= t < FACEFLY1:
        u = ease((t - FACEFLY0) / (FACEFLY1 - FACEFLY0)); a_ = shin_head(t) + V((0, -0.14, 0)); b_ = nop_head(t) + V((0, 0.14, 0))
        fv = (a_.lerp(b_, u) + V((0, 0, 0.45 * math.sin(math.pi * u))), u * 4 * math.pi, False)
    elif PEELAT <= t < SLAPAT:
        u = ease((t - PEELAT) / (SLAPAT - PEELAT)); a_ = nop_head(t) + V((0, 0.14, 0)); b_ = shin_head(t) + V((0, 0.14, 0))
        fv = (a_.lerp(b_, u) + V((0, 0, 0.3 * math.sin(math.pi * u))), u * 4 * math.pi, True)
    FLYFACE.hide_render = fv is None
    if fv:
        FLYFACE.location = fv[0]; FLYFACE.rotation_euler = (0.3 * math.sin(fv[1]), fv[1] * 0.5, 0 if fv[2] else math.pi)
        T.set_expr(FTEX, "yota", "smile" if not fv[2] else "shock")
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
        BUN.location = RM @ REI_HAND["eat"]; b_ = 0.85 if t > RULE3 + 0.8 else 1.0; BUN.scale = (b_, b_, 0.75 * b_)
    pv = rpose in ("pen", "draw")
    for o in objs(PEN): o.hide_render = not pv
    if pv:
        PEN.location = RM @ REI_HAND[rpose]
        PEN.rotation_euler = (0.2, 0, rr_.rotation_euler.z) if rpose == "pen" else (math.pi / 2 + 0.3 * math.sin(t * 50), 0.3 * math.cos(t * 41), rr_.rotation_euler.z)
    # ---- 新人
    sp, sd_, spose, bow = shin_state(t)
    for pn, (r_, tx_) in SHIN.items():
        on = pn == spose; show(r_, on)
        if not on: continue
        face_dir(r_, sp, sd_); r_.rotation_euler.x = -bow
        tk = talking("shin", t); m_ = mouth("shin", t)
        if t < REVEAL: T.set_expr(tx_, "yota", ("smiletalk" if m_ else "smile") if tk else ("blink" if blink(t, 5) else "smile"))
        elif t < FACEFLY0: T.set_expr(tx_, "yota", "shock" if (tk and m_) else "shockc")
        elif t < SLAPAT: T.set_expr(tx_, "noppe", ("mumbletalk" if m_ else "mumble") if tk else "sweat")
        elif t < HOSHII: T.set_expr(tx_, "yota", ("smiletalk" if m_ else "smile") if tk else "smile")
        else: T.set_expr(tx_, "yota", ("shock" if m_ else "shockc") if tk else ("blink" if blink(t, 5) else "shockc"))
    # ---- たなに激突：商品が飛ぶ
    for o, p0, r0, v, w_, dl in GIT_D:
        u = t - (CRASH + dl)
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 1.0); pp = p0 + v * u2 + V((0, 0, -4.9 * u2 * u2)); pp.z = max(pp.z, 0.03)
        o.location = pp; o.rotation_euler = Euler((r0.x + w_.x * min(u2, 0.6), r0.y + w_.y * min(u2, 0.6), r0.z + w_.z * min(u2, 0.6)))
    # ---- 衝撃波
    WAVE.hide_render = True
    for a_, dur, r1, z_, ctr in ((CRASH, 0.5, 2.0, 0.3, CRASHG), (SLAPAT, 0.4, 1.2, 1.5, SH2), (KO, 0.6, 2.2, 1.5, FK2)):
        if a_ <= t < a_ + dur:
            u = (t - a_) / dur; WAVE.hide_render = False; WAVE.location = ctr + V((0, 0, z_)); WAVE.scale = (0.2 + r1 * ease(u),) * 2 + (1.0,)
            WAVE.rotation_euler = (math.pi / 2, 0, 0) if z_ > 1.0 else (0, 0, 0)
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
    flick = 0.3 if (REVEAL <= t < SWIPE and jr.random() < 0.12) else 1.0
    for l in LIGHTS: l.energy = 150 * flick
    tube.node_tree.nodes["Emission"].inputs[1].default_value = 4.0 * flick
    fight = ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.3, 0.6))
    MAG.energy = 600 * fight; GRN.energy = 450 * fight
    MAGO.location = np_ + V((-1.2, -1.2, 2.4)); W.aim(MAGO, np_ + V((0, 0, 1.0)))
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
        for nm, q_ in (("nop", nop_head(t)), ("shin", shin_head(t)), ("rei", rei_head(t))):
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
