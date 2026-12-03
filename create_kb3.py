"""
create_kb3.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第3話「床の客」（テケテケ）
  わかりやすさ重視：1カット1アクション、ため→当たり→結果を同じ画面で、戦いは「入口→レイ→レジ」の一直線（マスターショット）。
  python create_kb3.py [--samples 12] [--thr 0.06] [--res 0.667] [--test 24,100,...]
  2コマ打ち：偶数コマだけ描いて、奇数コマは前のコマを複製（メタは毎コマ）
"""
import os, sys, math, json, time, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
import s2_world as W, s3_toon as T, blk_hair as H
from kb3_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "12")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.667"))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB3" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.75
LINES = json.load(open(os.path.join(HERE, "kb3_lines.json"), encoding="utf-8"))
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
def sph(name, loc, r, m, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12); o = bpy.context.object; o.name = name
    o.parent = parent; o.location = loc; o.scale = scale; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
UNI = {"blazer": (0.22, 0.6, 0.36), "skirt": (0.12, 0.13, 0.16), "ribbon": (0.95, 0.95, 0.95)}
STANCE = {"R": ((-0.22, 0.18, 1.08), (-0.14, 0.34, 1.18)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))}
REI_POSES = {
    "idle": None,
    "stance": STANCE,
    "eat": {"R": ((-0.18, 0.2, 1.15), (-0.05, 0.2, 1.42)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "pour": {"R": ((-0.2, 0.22, 1.02), (-0.1, 0.42, 0.95)), "L": ((0.2, 0.22, 1.02), (0.1, 0.42, 0.95))},
    "push": {"R": ((-0.2, 0.25, 0.98), (-0.15, 0.5, 0.82)), "L": ((0.2, 0.25, 0.98), (0.15, 0.5, 0.82))},
    "wind": {"R": ((-0.26, -0.12, 1.0), (-0.2, 0.02, 0.8)), "L": ((0.2, 0.18, 1.1), (0.08, 0.3, 1.15))},
    "thrust": {"R": ((-0.17, 0.32, 1.2), (-0.13, 0.62, 1.2)), "L": ((0.17, 0.32, 1.2), (0.13, 0.62, 1.2))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.07, 0.07, 0.12), face="toki", ponytail=True, arms=arms)
    pbr(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = (r_, tx_)
SHIN = T.boy("shin", (0, 0, 0), hair=(0.35, 0.22, 0.14), face="yota", arms={"R": ((-0.22, 0.1, 1.1), (-0.2, 0.25, 1.0))}); pbr(SHIN[0], UNI)
mopm = W.mat("mopstick", (0.75, 0.75, 0.78), 0.3, 0.8)
MOP = bpy.data.objects.new("mop", None); bpy.context.collection.objects.link(MOP); MOP.parent = SHIN[0]
st_ = cylp("mopstick", (0, 0, 0), 0.015, 1.3, mopm, parent=MOP); st_.location = (0, 0, 0.65)
W.box("mophead", (0, 0, 0), (0.42, 0.1, 0.05), W.mat("mophead", (0.3, 0.45, 0.85), 0.9)).parent = MOP
MOP.location = (-0.22, 0.45, 0.02); MOP.rotation_euler = (-0.35, 0, 0)
MOP_FLOOR = W.box("mopf", (2.4, -3.0, 0.03), (1.3, 0.03, 0.03), mopm); MOP_FLOOR.rotation_euler = (0, 0, 0.6)
MOP_FLOOR_H = W.box("mopfh", (2.95, -3.38, 0.03), (0.42, 0.1, 0.05), W.mat("mophead2", (0.3, 0.45, 0.85), 0.9))
# テケテケ：上半身だけの女の子（白いセーラー服、長い黒髪）。腕で走る
TEKE_POSES = {
    "stand": {"R": ((-0.27, 0.1, 1.02), (-0.2, 0.28, 0.8)), "L": ((0.27, 0.1, 1.02), (0.2, 0.28, 0.8))},
    "crawlA": {"R": ((-0.28, 0.2, 1.08), (-0.2, 0.44, 0.8)), "L": ((0.3, -0.12, 1.1), (0.2, 0.0, 0.82))},
    "crawlB": {"R": ((-0.3, -0.12, 1.1), (-0.2, 0.0, 0.82)), "L": ((0.28, 0.2, 1.08), (0.2, 0.44, 0.8))},
    "hurt": {"R": ((-0.3, 0.05, 1.4), (-0.38, 0.1, 1.62)), "L": ((0.3, 0.05, 1.4), (0.38, 0.1, 1.62))},
    "cheek": {"R": ((-0.2, 0.15, 1.12), (-0.1, 0.16, 1.36)), "L": ((0.2, 0.15, 1.12), (0.1, 0.16, 1.36))},
}
TEKE = bpy.data.objects.new("teke", None); bpy.context.collection.objects.link(TEKE)
TK = {}
hem_m = W.mat("tekehem", (0.06, 0.07, 0.14), 0.8)
for pn, arms in TEKE_POSES.items():
    r_, tx_ = T.girl("teke_" + pn, (0, 0, 0), hair=(0.03, 0.03, 0.05), face="teke", expr="stare", ponytail=False, arms=arms)
    for o in list(r_.children):
        if any(k in o.name for k in ("_skirt", "_leg", "_sock", "_shoe")): bpy.data.objects.remove(o, do_unlink=True)
    pbr(r_, {"blazer": (0.9, 0.9, 0.94), "ribbon": (0.1, 0.12, 0.3), "skin": (0.94, 0.9, 0.92), "hair": (0.03, 0.03, 0.05)})
    hm_ = [m for o in r_.children if o.name.startswith("teke_" + pn + "_hair") for m in o.data.materials][0]
    T.cone("teke_" + pn + "_long", (0, -0.1, 1.17), 0.17, 0.12, 0.55, (0, 0, 0), hm_, r_, 24)          # 長い黒髪
    for sx in (-1, 1): T.cone("teke_" + pn + "_slong", (0.1 * sx, 0.02, 1.2), 0.035, 0.05, 0.5, (0, 0, 0), hm_, r_, 10)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.15, radius2=0.13, depth=0.12, location=(0, 0, 0.8), end_fill_type="NOTHING"); hem = bpy.context.object
    rh = random.Random(4)
    for v in hem.data.vertices:
        if v.co.z < 0: v.co.z -= rh.uniform(0, 0.06)
    hem.data.materials.append(hem_m); hem.parent = r_; hem.name = "teke_" + pn + "_hem"
    r_.parent = TEKE; r_.location = (0, 0, -0.74)
    TK[pn] = (r_, tx_)
bpy.context.view_layer.update()
# 台車
CART = bpy.data.objects.new("cart", None); bpy.context.collection.objects.link(CART)
cm = W.mat("cartm", (0.1, 0.35, 0.8), 0.45); pipe = W.mat("cartpipe", (0.7, 0.72, 0.75), 0.25, 0.9); tire = W.mat("tire", (0.05, 0.05, 0.05), 0.7)
W.box("cartbed", (0, 0, 0), (0.55, 0.75, 0.04), cm, bevel=0.01).parent = CART
CART.children[0].location = (0, 0, 0.11)
for sx in (-1, 1):
    for sy in (-1, 1):
        w_ = cylp("cartw", (0.2 * sx, 0.28 * sy, 0.045), 0.045, 0.035, tire, rot=(0, math.pi / 2, 0), parent=CART)
    cylp("cartpost", (0.22 * sx, -0.36, 0.5), 0.014, 0.8, pipe, parent=CART)
cylp("cartbar", (0, -0.36, 0.9), 0.016, 0.46, pipe, rot=(0, math.pi / 2, 0), parent=CART)
# ワックス：床のピカピカの道（入口→レイ）、バケツ、「床ぬれてます」札
waxm = W.mat("wax", (0.45, 0.6, 0.85), 0.02); wb = waxm.node_tree.nodes["Principled BSDF"]
wb.inputs["Emission Color"].default_value = (0.55, 0.75, 1.0, 1); wb.inputs["Emission Strength"].default_value = 0.08; wb.inputs["Coat Weight"].default_value = 1.0
WAXP = W.box("waxp", (0, 0, 0.004), (1.0, 1.0, 0.004), waxm); WAXP.visible_shadow = False; to_nol(WAXP)
WAX_X0, WAX_X1, WAX_Y0, WAX_Y1 = 1.2, 2.8, -3.4, -0.95
SPARK = []
spm = emat("spark", (1.0, 1.0, 1.0), 25.0)
rs = random.Random(9)
for k in range(12):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.03); o = bpy.context.object; o.data.materials.append(spm); o.scale = (0.4, 0.4, 2.2); to_nol(o)
    SPARK.append((o, V((rs.uniform(WAX_X0 + 0.1, WAX_X1 - 0.1), rs.uniform(WAX_Y0 + 0.2, WAX_Y1 - 0.2), 0.03)), rs.uniform(0, 6.28)))
BUCKET = W.cyl("bucket", (0, 0, 0), 0.11, 0.2, W.mat("bucketm", (0.95, 0.75, 0.1), 0.4), verts=24)
SIGN = bpy.data.objects.new("wetsign", None); bpy.context.collection.objects.link(SIGN)
wetm = imat("wetm", A("kb_wet.png"), 0.6)
for sx in (-1, 1):
    pl = plane("wetp", (0, 0.08 * sx, 0.33), (0.36, 0.56), wetm, rot=(math.pi / 2 - 0.2 * sx, 0, math.pi if sx < 0 else 0), parent=SIGN)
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
MAG, MAGO = spot("mag", (1.0, 0.15, 0.4)); GRN, GRNO = spot("grn", (0.2, 1.0, 0.5))
door_l = bpy.data.lights.new("doorback", "AREA"); door_l.size = 2.5; door_l.energy = 0; door_l.color = (0.6, 0.7, 1.0)
DLO = bpy.data.objects.new("doorback", door_l); bpy.context.collection.objects.link(DLO); DLO.location = (1.5, Y0 - 2.2, 1.6); W.aim(DLO, (1.5, Y0, 1.2))
# 肉まん
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0)); BUN = bpy.context.object; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(W.mat("bun", (0.97, 0.95, 0.9), 0.7, sss=0.2)); bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- こわれる物
rr2 = random.Random(77)
CIGS = [o for o in STORE_END if o.type == "MESH" and o.name.startswith("cig") and 1.6 < o.location.x < 3.6]
CIG_D = [(o, o.location.copy(), o.rotation_euler.copy(), V((rr2.uniform(-1.2, 1.0), rr2.uniform(-3.0, -1.0), rr2.uniform(1.0, 3.5))),
          V((rr2.uniform(-12, 12), rr2.uniform(-12, 12), rr2.uniform(-12, 12))), rr2.uniform(0, 0.2)) for o in CIGS[::2]]
FRIED = [o for o in STORE_END if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name == "fried"]
FRIED_D = [(o, o.location.copy(), V((rr2.uniform(-1.0, 1.0), rr2.uniform(-2.0, -0.5), rr2.uniform(2.0, 4.0)))) for o in FRIED]
GITEMS = [o for o in STORE_END if o.type == "MESH" and o.name.startswith("item") and o.location.y < -2.3 and o.location.z > 0.3]

# ---------------------------------------------------------------- 位置
SHIN0 = V((1.5, -2.6, 0)); SHINF = V((3.45, -1.2, 0)); REI0 = V((2.9, 3.3, 0)); REIB = V((2.1, 3.3, 0))
REIF = V((2.0, -0.6, 0)); TEKF = V((2.0, -3.75, 0)); TEK_AFTER = V((2.2, -3.3, 0)); CRASHP = V((2.75, 2.0, 0))
CEILP = V((2.0, -1.4, ZC)); CARTP = V((2.0, -1.4, 0)); CIRC = V((2.0, -2.1, 0)); LAUNCH = V((2.0, -1.25, 0)); STOPP = V((2.1, 1.6, 0))
HITSTOP = [(CRASH, 0.17), (LAND, 0.13), (PUNCH, 0.17)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t

# ---- 一周（入口前 y=-3.75 の縦の輪：床→右の壁→天井→左の壁→床）
LY = -3.75; RAD = 0.45; XR, XL = X1 - 0.05, X0 + 0.05; ZT = ZC - 0.02
def loop_pts():
    pts = []
    def seg(a, b, n, up):
        for k in range(n): pts.append((a.lerp(b, k / n), up))
    def arc(c, a0, a1, n):
        for k in range(n):
            a = a0 + (a1 - a0) * k / n; p = c + V((RAD * math.cos(a), 0, RAD * math.sin(a))); pts.append((p, (c - p).normalized()))
    seg(V((1.5, LY, 0)), V((XR - RAD, LY, 0)), 20, V((0, 0, 1)))
    arc(V((XR - RAD, LY, RAD)), -math.pi / 2, 0, 8)
    seg(V((XR, LY, RAD)), V((XR, LY, ZT - RAD)), 20, V((-1, 0, 0)))
    arc(V((XR - RAD, LY, ZT - RAD)), 0, math.pi / 2, 8)
    seg(V((XR - RAD, LY, ZT)), V((XL + RAD, LY, ZT)), 50, V((0, 0, -1)))
    arc(V((XL + RAD, LY, ZT - RAD)), math.pi / 2, math.pi, 8)
    seg(V((XL, LY, ZT - RAD)), V((XL, LY, RAD)), 20, V((1, 0, 0)))
    arc(V((XL + RAD, LY, RAD)), math.pi, 1.5 * math.pi, 8)
    seg(V((XL + RAD, LY, 0)), V((TEK_AFTER.x, LY, 0)), 40, V((0, 0, 1)))
    pts.append((V((TEK_AFTER.x, LY, 0)), V((0, 0, 1))))
    cum = [0.0]
    for k in range(1, len(pts)): cum.append(cum[-1] + (pts[k][0] - pts[k - 1][0]).length)
    return pts, cum
LOOP, LCUM = loop_pts()
def loop_at(s):
    s = min(max(s, 0.0), 1.0) * LCUM[-1]
    k = max(0, min(len(LCUM) - 2, next((i for i in range(len(LCUM) - 1) if LCUM[i + 1] >= s), len(LCUM) - 2)))
    u = (s - LCUM[k]) / max(1e-6, LCUM[k + 1] - LCUM[k])
    p = LOOP[k][0].lerp(LOOP[k + 1][0], u); up = LOOP[k][1].lerp(LOOP[k + 1][1], u).normalized()
    fw = (LOOP[k + 1][0] - LOOP[k][0]).normalized()
    return p, fw, up
GITEM_T = []
for o in GITEMS:                               # 天井を走るテケテケが真上を通った時刻に、商品が風圧で飛ぶ
    best = None
    for k in range(200):
        s = k / 199; p, _, up = loop_at(s)
        if up.z < -0.5 and abs(p.x - o.location.x) < 0.1: best = s; break
    if best is not None:
        GITEM_T.append((o, o.location.copy(), o.rotation_euler.copy(), LAP0 + (LAP1 - LAP0) * best, V((rr2.uniform(-0.4, 0.4), rr2.uniform(-1.0, -0.3), 0)),
                        V((rr2.uniform(-10, 10), rr2.uniform(-10, 10), rr2.uniform(-10, 10)))))

def door_open(t):
    o = 0.0
    for a, b in ((0.0, 2.6), (PUNCH - 0.18, STAR + 1.0), (RETURN - 0.3, STOP + 1.2), (CHIME, 99)):
        if a <= t < b + 0.6: o = max(o, ramp(t, a, 0.15 if a > 1 else 0.6) * (1 - ramp(t, b, 0.6)))
    return o

def cart_state(t):
    """(位置, 前, ひねり, 見える)"""
    if t < DAISHA - 0.15: return CARTP, V((0, -1, 0)), 0.0, False
    if t < DROP:
        u = ramp(t, DAISHA, 0.45); p = V((2.65, -0.55, 0)).lerp(CARTP, u); return p, V((0, -1, 0)), 0.0, True
    if t < IRANAI - 0.4:
        return CARTP + V((0, -0.08 * math.sin(math.pi * min(1, max(0, (t - LAND) / 0.4))), 0)), V((0, -1, 0)), 0.0, True
    if t < UPPER - 0.3:                                                         # くるくる（1周半）
        u = (t - IRANAI + 0.4) / (UPPER - 0.3 - IRANAI + 0.4); a = math.pi / 2 + 3 * math.pi * ease(u)
        p = CIRC + V((0.7 * math.cos(a), 0.7 * math.sin(a), 0)); d = V((-math.sin(a), math.cos(a), 0)); return p, d, 0.0, True
    if t < PUNCH:
        u = ramp(t, UPPER - 0.3, 0.35); a = math.pi / 2 + 3 * math.pi; p0 = CIRC + V((0.7 * math.cos(a), 0.7 * math.sin(a), 0))
        d0 = V((-math.sin(a), math.cos(a), 0)); return p0.lerp(LAUNCH, u), d0.lerp(V((0, -1, 0)), u).normalized(), 0.0, True
    if t < RETURN:                                                              # 発車：自動ドア → 駐車場 → 夜空
        u = t - PUNCH; y = LAUNCH.y - 28 * u - 6 * u * u; x = LAUNCH.x - 0.5 * min(u * 3, 1.0)
        z = max(0.0, -y - 5.5) * 0.08; return V((x, y, z)), V((0, -1, 0.3 if z > 0 else 0)).normalized(), 0.8 * u, t < STAR + 0.4
    if t < STOP:                                                                # 戻ってくる（ワックスでくるくる → ぴたっ）
        u = ease((t - RETURN) / (STOP - RETURN)) ** 0.7; p = V((1.5, -9.0, 0)).lerp(STOPP, u)
        return p, V((0, 1, 0)), 4 * math.pi * (1 - u), True
    return STOPP, V((0, 1, 0)), 0.0, True
def cart_mat(t):
    p, d, tw, vis = cart_state(t)
    yaw = math.atan2(-d.x, d.y) + tw; pit = math.asin(max(-1, min(1, d.z)))
    return Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pit, 4, "X"), vis

def basis(p, fw, up, lean=0.0, yaw=0.0):
    up = up.normalized(); fw = (fw - up * fw.dot(up)).normalized(); x = fw.cross(up)
    m = Matrix(((x.x, fw.x, up.x), (x.y, fw.y, up.y), (x.z, fw.z, up.z))).to_4x4()
    return Matrix.Translation(p) @ m @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-lean, 4, "X")
def crawl(t, rate=14): return "crawlA" if int(t * rate) % 2 == 0 else "crawlB"
Z_ = V((0, 0, 1))
def teke_state(t):
    """(行列, ポーズ, 見える, 速い)"""
    if t < TEKESND: return Matrix.Translation(V((1.5, -8, 0))), "stand", False, False
    if t < REVEAL:
        u = (t - TEKESND) / (REVEAL - TEKESND); p = V((1.5, -6.0, 0)).lerp(V((1.5, -3.3, 0)), u)
        return basis(p, V((0, 1, 0)), Z_, 0.25), crawl(t), True, False
    if t < LAP0:
        lean = -0.5 * ramp(t, REVEAL, 0.3) * (1 - ramp(t, ASHI - 0.25, 0.25)) + 0.12 * ramp(t, LAP, 0.3)
        return basis(V((1.5, -3.3, 0)), V((0, 1, 0)), Z_, lean), "stand", True, False
    if t < LAP1:
        s = (t - LAP0) / (LAP1 - LAP0); p, fw, up = loop_at(s)
        p = p + V((0, 0.45 * (1 - ramp(s, 0, 0.06)) + 0.45 * ramp(s, 0.94, 0.06), 0)); return basis(p, fw, up, 0.2), crawl(t, 18), True, True
    if t < VS:
        d = (SHIN0 - TEK_AFTER); d.z = 0; return basis(TEK_AFTER, d, Z_, 0.05), "stand", True, False
    if t < VS + 0.6:
        u = ramp(t, VS, 0.6); p = TEK_AFTER.lerp(TEKF, u); p.z = 0.8 * math.sin(math.pi * min(1.0, (t - VS) / 0.6))
        return basis(p, V((0, 1, 0)), Z_, 0.0), "hurt" if 0.1 < (t - VS) < 0.5 else "stand", True, False
    if t < RUN0:
        rev = DASH <= t
        return basis(TEKF + V((0.01 * math.sin(t * 60) if rev else 0, 0, 0)), V((0, 1, 0)), Z_, 0.4 if rev else 0.15), crawl(t, 22) if rev else "stand", True, False
    if t < SLIP:
        u = (t - RUN0) / (SLIP - RUN0); return basis(TEKF.lerp(V((2.0, -3.4, 0)), u), V((0, 1, 0)), Z_, 0.45), crawl(t, 24), True, True
    if t < CRASH:                                                                # ツルーーッ（回転しながら、レイの横をすべる）
        u = (t - SLIP) / (CRASH - SLIP); y = lerp(-3.4, CRASHP.y, u); x = 2.0 + (CRASHP.x - 2.0) * ease(min(1.0, u * 2.2))
        return basis(V((x, y, 0)), V((0, 1, 0)), Z_, -0.1, 2 * math.pi * 4 * u), "hurt", True, True
    if t < SUBERU:
        return basis(CRASHP + V((0, 0.05, 0)), V((0, -1, 0)), Z_, -0.55), "hurt", True, False
    if t < WALL:
        return basis(CRASHP + V((0, -0.15, 0)), V((0, -1, 0)), Z_, 0.1), "stand", True, False
    if t < WALL + 0.25:                                                          # カウンターに飛び乗る
        u = ramp(t, WALL, 0.25); p = (CRASHP + V((0, -0.15, 0))).lerp(V((CRASHP.x, 2.6, 0.98)), u); p.z += 0.4 * math.sin(math.pi * u)
        return basis(p, V((0, 1, 0)), Z_, 0.2), "hurt", True, True
    if t < WALL + 0.4:
        u = ramp(t, WALL + 0.25, 0.15); p = V((CRASHP.x, 2.6, 0.98)).lerp(V((CRASHP.x, 4.28, 1.3)), u)
        return basis(p, V((0, 0.3, 1)), V((0, -1, 0.2)), 0.1), crawl(t, 24), True, True
    if t < WALL + 0.6:                                                           # たなの壁を登る
        u = (t - WALL - 0.4) / 0.2; p = V((CRASHP.x, 4.28, lerp(1.3, ZT - 0.3, u)))
        return basis(p, Z_, V((0, -1, 0)), 0.2), crawl(t, 24), True, True
    if t < CEIL1:                                                                # 天井を走って、レイの真上へ
        u = (t - WALL - 0.6) / (CEIL1 - WALL - 0.6); a = min(1.0, u * 4)
        up = V((0, -1, 0)).lerp(V((0, 0, -1)), a).normalized()
        p = V((lerp(CRASHP.x, CEILP.x, u), lerp(4.28 - 0.3 * a, CEILP.y, u), ZT))
        return basis(p, V((0, -1, 0)) if a >= 1 else V((0, -a, 1 - a)).normalized() if a < 1 else V((0, -1, 0)), up, 0.2), crawl(t, 24), True, True
    if t < DROP:
        return basis(CEILP + V((0.01 * math.sin(t * 40), 0, -0.02)), V((0, -1, 0)), V((0, 0, -1)), 0.0), "stand", True, False
    if t < LAND:                                                                 # 落ちる：くるっと上下が戻る
        u = (t - DROP) / (LAND - DROP); z = lerp(ZT, 0.13, u * u)
        a = math.pi * ease(u); up = V((math.sin(a), 0, -math.cos(a)))
        return basis(V((CARTP.x, CARTP.y, z)), V((0, -1, 0)), up, 0.0), "hurt", True, False
    cm_, cv = cart_mat(t)
    if t < RETURN and not cv: return Matrix.Translation(V((0, 0, -50))), "stand", False, False
    pose = "stand"
    if LAND + 0.6 <= t < UPPER and IRANAI - 0.2 <= t: pose = "cheek"
    if PUNCH <= t < RETURN: pose = "hurt"
    fast = (PUNCH <= t < STAR) or (RETURN <= t < STOP)
    if LAND + 0.5 <= t < UPPER - 0.3:                                            # ハート目は、いつもカメラに顔を向ける
        cp_ = cm_.translation; d = V((0.8, -3.6, 0)) - cp_; d.z = 0
        return basis(cp_ + V((0, 0, 0.13)), d, Z_, 0.0), pose, True, fast
    return cm_ @ Matrix.Translation(V((0, 0, 0.13))), pose, True, fast

def rei_pos(t):
    """(位置, 向き, ポーズ, 前かがみ)"""
    if t < RULE3 - 0.3: return REI0, V((-0.25, -1, 0)).normalized(), "idle", 0.0
    if t < VS: return REI0, V((0.0, -1, 0)), "eat", 0.0
    if t < VS + 0.7:
        u = ramp(t, VS, 0.65); p = REI0.lerp(REIF, u); p.z = 1.25 * math.sin(math.pi * min(1.0, max(0.0, (t - VS) / 0.65)))
        return p, V((0, -1, 0)), "idle", 0.0
    if t < WAX: return REIF, V((0, -1, 0)), "stance", 0.1
    if t < WAX + 0.8: return REIF, V((0, -1, 0)), "pour", 0.15 + 0.15 * math.sin(math.pi * ramp(t, WAX, 0.6))
    if t < DAISHA - 0.15:
        tk = teke_state(t)[0].translation; d = V((tk.x - REIF.x, tk.y - REIF.y, 0))
        return REIF, d.normalized() if d.length > 0.3 else V((0, -1, 0)), "stance", 0.05
    if t < DAISHA + 0.6: return REIF, V((0, -1, 0)), "push", 0.25
    if t < UPPER: return REIF, V((0, -1, 0)), "idle", 0.0
    if t < PUNCH: return REIF + V((0, 0.12 * ramp(t, UPPER, 0.4), 0)), V((0, -1, 0)), "wind", 0.25 * ramp(t, UPPER, 0.4)
    if t < REPAIR - 0.1: return REIF + V((0, -0.25 * ramp(t, PUNCH, 0.1), 0)), V((0, -1, 0)), "thrust", 0.3 * (1 - ramp(t, PUNCH + 0.6, 0.4))
    return REIB, V((0, -1, 0)), "idle", 0.0

def shin_state(t):
    """(位置, 向き, おじぎ, 回転)"""
    if t < LAP0: return SHIN0, V((0, -1, 0)), (-0.15 if REVEAL <= t < REVEAL + 0.4 else 0.0), 0.0
    if t < LAP1 + 0.6: return SHIN0, V((0, -1, 0)), 0.0, 2 * math.pi * 5 * ease((t - LAP0) / (LAP1 + 0.6 - LAP0))
    if t < SORRY: return SHIN0, V((0, -1, 0)), (-0.12 if TENJO <= t < TENJO + 0.4 else 0.0), 0.0
    if t < VS + 0.4:
        return SHIN0, V((0, 1, 0)), 1.42 * ramp(t, SORRY + 0.15, 0.15) * (1 - ramp(t, VS + 0.1, 0.25)), 0.0
    if t < REPAIR: return SHINF, V((-1, 0.25, 0)).normalized(), (-0.12 if UE <= t < UE + 0.3 else 0.0), 0.0
    if t < BACK - 0.3: return SHINF, V((-0.3, -1, 0)).normalized(), (-0.12 if REPAIR <= t < REPAIR + 0.3 else 0.0), 0.0
    d = STOPP - SHINF; d.z = 0; return SHINF, d.normalized(), (-0.12 if BACK <= t < BACK + 0.3 else 0.0), 0.0

def teke_head(t):
    m, pose = teke_state(t)[:2]; return m @ V((0, 0.02, 0.72))

# ---------------------------------------------------------------- カメラ
cam = W.camera((0, -2, 1.5), (0, 0, 1.4), lens=30, fstop=4.0)
cam.data.dof.use_dof = True
cam.data.clip_end = 300
MASTER = (V((2.6, -4.85, 1.9)), V((2.0, -1.2, 0.45)), 15)
def CK(t):
    """(カメラ位置, 注視点, 焦点距離)"""
    th = teke_head(t); tp = teke_state(max(0.0, t - 0.06))[0].translation; rh = REIF + V((0, 0, 1.45))
    sp, _, _, _ = shin_state(t); sh = sp + V((0, 0, 1.55))
    if t < TEKESND:
        u = ramp(t, 0, TEKESND); return V((2.1, -1.3, 1.5)).lerp(V((2.05, -1.5, 1.5)), u), V((1.5, -5.0, 1.2)), 26
    if t < REVEAL:
        u = ramp(t, TEKESND, REVEAL - TEKESND); return V((2.05, -1.5, 1.5)), V((1.5, -5.0, 1.2)).lerp(tp + V((0, 0, 0.3)), u), lerp(26, 30, u)
    if t < ASHI:
        u = ramp(t, REVEAL, ASHI - REVEAL); return V((1.5, -2.72, 1.55)).lerp(V((1.5, -2.78, 1.5)), u), V((1.5, -3.3, 0.35)), lerp(30, 36, u)
    if t < LAP0:
        u = ramp(t, ASHI, LAP0 - ASHI); return V((1.58, -2.7, 0.55)).lerp(V((1.56, -2.8, 0.55)), u), th, 30
    if t < LAP1 + 0.2:
        u = ramp(t, LAP0 - 0.4, LAP1 - LAP0 + 0.6); return V((0.1, 0.2, 2.3)), V((0.1, -3.75, 1.4)).lerp(tp, 0.6), 11
    if t < RULE3:
        u = ramp(t, LAP1 + 0.2, RULE3 - LAP1); return V((1.3, -4.3, 1.35)).lerp(V((1.32, -4.2, 1.38)), u), sh, 30
    if t < SORRY:
        u = ramp(t, RULE3, 1.6); return V((2.98, 2.35, 1.5)).lerp(V((2.96, 2.45, 1.5)), u), REI0 + V((0, 0, 1.42)), 36
    if t < VS:
        return V((0.05, -1.85, 1.2)), V((1.5, -1.85, 0.25)), 16
    if t < DASH:
        u = ramp(t, VS, DASH - VS); return MASTER[0] + V((0.2 * (1 - u), -0.1 * (1 - u), 0.3 * (1 - u))), MASTER[1], MASTER[2]
    if t < WAX:
        u = ramp(t, DASH, WAX - DASH); return V((2.0, -2.7, 0.55)).lerp(V((2.0, -2.8, 0.55)), u), th, 30
    if t < RUN0:
        u = ramp(t, WAX, RUN0 - WAX); return V((1.2, -2.4, 1.0)).lerp(V((1.15, -2.5, 1.0)), u), V((2.0, -1.2, 0.7)), 22
    if t < CRASH:
        u = ramp(t, SLIP, CRASH - SLIP); return MASTER[0], MASTER[1].lerp(V((2.4, 0.8, 0.7)), u), MASTER[2]
    if t < SUBERU:
        return V((2.0, 0.6, 0.9)), V((2.75, 2.0, 0.5)), 24
    if t < WALL:
        u = ramp(t, SUBERU, WALL - SUBERU); return V((2.6, 0.95, 0.75)).lerp(V((2.62, 0.85, 0.75)), u), th, 30
    if t < WALL + 0.6:
        return V((2.6, 0.9, 1.0)), V((2.75, 3.6, 1.5)), 16
    if t < CEIL1:
        return V((2.3, -2.3, 0.9)), V((2.2, 1.0, 2.6)).lerp(V((2.0, -0.6, 2.4)), ramp(t, WALL + 0.6, CEIL1 - WALL - 0.6)), 15
    if t < DAISHA:
        return V((2.75, 0.1, 0.45)), V((2.0, -1.4, 2.4)), 18
    if t < LAND + 0.45:
        return V((0.45, -1.95, 1.35)), V((2.0, -1.3, 1.25)), 15
    if t < UPPER:
        return V((0.8, -3.6, 1.05)), (CIRC + V((0, 0, 0.6))).lerp(tp + V((0, 0, 0.5)), 0.5), 22
    if t < PUNCH:
        u = ramp(t, UPPER, PUNCH - UPPER); return V((0.95, -2.6, 1.1)).lerp(V((1.0, -2.5, 1.05)), u), V((2.0, -0.95, 0.9)), 22
    if t < REPAIR:
        tgt = cart_state(min(t, STAR + 0.3))[0] + V((0, 0, 0.6)); tgt.y = max(tgt.y, -60); return V((2.4, 1.0, 1.45)), V((1.9, -2.0, 0.8)).lerp(tgt, ramp(t, PUNCH, 0.15)), lerp(20, 32, ramp(t, PUNCH + 0.4, 0.8))
    if t < KEIHI:
        u = ramp(t, REPAIR, KEIHI - REPAIR); return V((3.15, -2.25, 1.5)).lerp(V((3.18, -2.15, 1.5)), u), sh, 30
    if t < RETURN:
        u = ramp(t, KEIHI, 1.0); return V((2.12, 2.35, 1.5)).lerp(V((2.12, 2.42, 1.5)), u), REIB + V((0, 0, 1.42)), 36
    if t < MOU:
        return V((0.9, 1.3, 1.6)), (V((1.6, -2.5, 0.4))).lerp(STOPP + V((0, 0, 0.5)), ramp(t, RETURN + 0.2, STOP - RETURN)), 18
    if t < BACK:
        u = ramp(t, MOU, BACK - MOU); return V((2.45, 2.58, 1.16)).lerp(V((2.44, 2.55, 1.15)), u), th, 28
    if t < SHINYA:
        u = ramp(t, BACK, SHINYA - BACK); return V((3.0, 0.1, 1.5)).lerp(V((3.05, 0.0, 1.5)), u), sh, 30
    if t < CHIME:
        u = ramp(t, SHINYA, CHIME - SHINYA); return V((2.12, 2.35, 1.5)).lerp(V((2.12, 2.42, 1.5)), u), REIB + V((0, 0, 1.42)), 36
    u = ramp(t, CHIME, END - CHIME); return V((0.6, 0.9, 1.55)).lerp(V((0.65, 0.6, 1.5)), u), V((1.5, Y0, 1.45)), lerp(24, 28, u)

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
IMPS = [(VIOL, 0.5), (LAP, 0.6), (SORRY + 0.3, 0.9), (VS, 0.6), (VS + 0.45, 0.8), (FIGHT + 0.5, 0.9), (RUN0, 0.5), (CRASH, 1.0), (LAND, 0.6),
        (PUNCH, 1.0), (KO, 1.0), (STOP, 0.5), (CHIME + 0.6, 0.4)]
def meta(t):
    imp = 0.0
    for a_, g_ in IMPS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.4) * g_)
    dash = 0.0
    for a_ in (VS + 0.1, RUN0, SLIP, WALL, PUNCH, RETURN):
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    if LAP0 <= t < LAP1: dash = 0.7
    white = max(0.6 * max(0.0, 1 - abs(t - KO) / 0.12), 0.5 * max(0.0, 1 - abs(t - CRASH) / 0.1), 0.6 * max(0.0, 1 - abs(t - PUNCH) / 0.1))
    creep = 0.4 if REVEAL <= t < LAP else 0.0
    g = max(spike(t, REVEAL, 0.25, 0.4), spike(t, VIOL, 0.5, 0.4), spike(t, CHIME + 0.5, 0.5, 0.5))
    return dict(t=t, kind="", edit=0.0, pov=False, dash=dash, impact=imp, white=min(1.0, white), red=0.0, creep=creep, glitch=g, crack=0.0)

REI_HAND = {"eat": V((-0.1, 0.24, 1.36)), "pour": V((0.0, 0.46, 0.92))}
TRAIL_T = []
def place(tv):
    t = remap(tv)
    jr = random.Random(int(tv * FPS) * 7 + 3)
    # ---- テケテケ
    mt, pose, vis, fast = teke_state(t)
    TEKE.matrix_world = mt
    for pn, (r_, tx_) in TK.items():
        on = vis and pn == pose; show(r_, on)
        if not on: continue
        tk = talking("teke", t); m_ = mouth("teke", t)
        if t < ASHI + 0.8: e = "staretalk" if (tk and m_) else "stare"
        elif SLIP <= t < CRASH or DROP <= t < LAND: e = "shock" if tk else "shockc"
        elif CRASH <= t < SUBERU or LAND <= t < LAND + 0.5: e = "dizzy"
        elif LAND + 0.5 <= t < RETURN: e = "hearttalk" if (tk and m_) else "heart"
        elif t >= RETURN: e = "smiletalk" if (tk and m_) else ("blink" if blink(t, 4) else "smile")
        else: e = "angrytalk" if (tk and m_) else "angry"
        T.set_expr(tx_, "teke", e)
    # 軌跡
    TRAIL.hide_render = True
    hist = [teke_state(max(0.0, t - 0.03 * k)) for k in range(TR_N)]
    if fast and vis:
        TRAIL.hide_render = False
        for k, (m_k, _, v_k, f_k) in enumerate(hist):
            q = m_k @ V((0, -0.05, 0.4)) if (v_k and f_k) else mt @ V((0, -0.05, 0.4))
            tsp.points[k].co = (q.x, q.y, q.z, 1.0); tsp.points[k].radius = 1.0 - k / TR_N
        TRAIL_A.inputs[1].default_value = 0.6
    # ---- 台車
    cmx, cv = cart_mat(t); CART.matrix_world = cmx
    for o in CART.children_recursive: o.hide_render = not cv
    # ---- レイ
    rp, rd, rpose, lean = rei_pos(t)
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
    BUCKET.hide_render = rpose != "pour"
    if not BUCKET.hide_render:
        BUCKET.location = RM @ REI_HAND["pour"]; BUCKET.rotation_euler = (-1.6 * math.sin(math.pi * ramp(t, WAX, 0.6)), 0, rr_.rotation_euler.z)
    # ---- ワックス
    wu = ramp(t, WAX + 0.1, 0.5) if t < CHIME else 1.0
    WAXP.hide_render = wu <= 0.001
    if not WAXP.hide_render:
        ylen = (WAX_Y1 - WAX_Y0) * wu; WAXP.location = ((WAX_X0 + WAX_X1) / 2, WAX_Y1 - ylen / 2, 0.004); WAXP.scale = (WAX_X1 - WAX_X0, max(ylen, 0.01), 1)
    for o, p0, ph in SPARK:
        sv = wu > 0.99 and t < SLIP + 0.3
        tw = max(0.0, math.sin(t * 9 + ph)); o.hide_render = not (sv and tw > 0.2)
        o.location = p0; o.scale = (0.4 * tw, 0.4 * tw, 2.2 * tw); o.rotation_euler = (0, 0, t * 3 + ph)
    sg = ramp(t, WAX + 0.15, 0.2)
    SIGN.location = V((1.05, -1.9, 0)); SIGN.scale = (sg, sg, sg) if sg > 0 else (0.001,) * 3; SIGN.rotation_euler = (0, 0, 0.5)
    for c in SIGN.children: c.hide_render = sg <= 0.001
    # ---- 新人
    sr, stx = SHIN
    sp, sd_, bow, spin = shin_state(t)
    face_dir(sr, sp, sd_); sr.rotation_euler.x = -bow; sr.rotation_euler.z += spin
    tk = talking("shin", t)
    if tk: e = ("smiletalk" if mouth("shin", t) else "smile") if t < REVEAL else ("shock" if mouth("shin", t) else "shockc")
    else:
        e = "blink" if blink(t, 5) else ("smile" if t < REVEAL else "shockc")
    T.set_expr(stx, "yota", e)
    mop_on = t < LAP0 + 0.3
    for o in [MOP] + list(MOP.children_recursive): o.hide_render = not mop_on
    MOP_FLOOR.hide_render = mop_on; MOP_FLOOR_H.hide_render = mop_on
    # ---- 一周で飛ぶ商品
    for o, p0, r0, ta, dv, w_ in GITEM_T:
        u = t - ta
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 0.9); pp = p0 + dv * u2 + V((0, 0, 2.2 * u2 - 4.9 * u2 * u2)); pp.z = max(pp.z, 0.04)
        o.location = pp; o.rotation_euler = Euler((r0.x + w_.x * min(u2, 0.5), r0.y + w_.y * min(u2, 0.5), r0.z + w_.z * min(u2, 0.5)))
    # ---- レジに激突：たばこの箱とからあげが飛ぶ
    for o, p0, r0, v, w_, dl in CIG_D:
        u = t - (CRASH + dl)
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 1.0); pp = p0 + v * u2 + V((0, 0, -4.9 * u2 * u2)); pp.z = max(pp.z, 0.03)
        o.location = pp; o.rotation_euler = Euler((r0.x + w_.x * min(u2, 0.6), r0.y + w_.y * min(u2, 0.6), r0.z + w_.z * min(u2, 0.6)))
    for o, p0, v in FRIED_D:
        u = t - CRASH
        if u <= 0: o.location = p0; continue
        u2 = min(u, 1.0); pp = p0 + v * u2 + V((0, 0, -4.9 * u2 * u2)); pp.z = max(pp.z, 0.04); o.location = pp
    # ---- 衝撃波
    WAVE.hide_render = True
    for a_, dur, r1, z_, ctr in ((SORRY + 0.3, 0.4, 1.2, 0.05, SHIN0), (CRASH, 0.5, 2.2, 0.3, CRASHP), (LAND, 0.4, 1.2, 0.05, CARTP), (PUNCH, 0.5, 2.5, 0.3, LAUNCH), (STOP, 0.4, 1.4, 0.05, STOPP)):
        if a_ <= t < a_ + dur:
            u = (t - a_) / dur; WAVE.hide_render = False; WAVE.location = ctr + V((0, 0, z_)); WAVE.scale = (0.2 + r1 * ease(u),) * 2 + (1.0,)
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
    flick = 0.3 if (REVEAL <= t < LAP and jr.random() < 0.12) else 1.0
    for l in LIGHTS: l.energy = 150 * flick
    tube.node_tree.nodes["Emission"].inputs[1].default_value = 4.0 * flick
    fight = ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.3, 0.6))
    MAG.energy = 600 * fight; GRN.energy = 450 * fight
    MAGO.location = mt.translation + V((-1.2, -1.2, 2.4)); W.aim(MAGO, mt.translation + V((0, 0, 0.4)))
    GRNO.location = REIF + V((1.6, 1.0, 2.6)); W.aim(GRNO, REIF + V((0, 0, 1.1)))
    # ---- カメラ
    camp, look, lens = CK(t)
    sway = V((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    im = meta(tv)["impact"]
    shake = V((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * 0.04 * im
    cam.location = camp + sway + shake; W.aim(cam, look); cam.data.lens = lens
    if TEST:
        import bpy_extras
        bpy.context.view_layer.update()
        for nm, q_ in (("teke", mt.translation + V((0, 0, 0.4))), ("rei", rp + V((0, 0, 1.0)))):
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
