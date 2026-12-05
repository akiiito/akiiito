"""
create_kb5.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第5話「背の高い客」（八尺様）
  第4話からの見直し：絵は 1080x1920 でそのまま描く（前は720で描いて引きのばし）／0秒目にいちばん強い絵／最後が最初につながる
  python create_kb5.py [--samples 12] [--thr 0.06] [--res 1.0] [--test 24,100,...]
  2コマ打ち：偶数コマだけ描いて、奇数コマは前のコマを複製（メタは毎コマ）
"""
import os, sys, math, json, time, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
import s2_world as W, s3_toon as T, blk_hair as H
from kb5_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "12")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "1.0"))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB5" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.75
LINES = json.load(open(os.path.join(HERE, "kb5_lines.json"), encoding="utf-8"))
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
floor_m = W.mat("tile", (0.42, 0.45, 0.48), 0.25, noise=(30.0, 0.05))
W.box("floor", (0, (Y0 + Y1) / 2, -0.01), (X1 - X0, Y1 - Y0, 0.02), floor_m)
# 床の目地（タイル）
grout = W.mat("grout", (0.55, 0.57, 0.58), 0.6)
for k in range(int(X0 * 2), int(X1 * 2) + 1): W.box("gx", (k / 2, (Y0 + Y1) / 2, 0.0005), (0.01, Y1 - Y0, 0.002), grout)
for k in range(int(Y0 * 2), int(Y1 * 2) + 1): W.box("gy", (0, k / 2, 0.0005), (X1 - X0, 0.01, 0.002), grout)
wallm = W.mat("wall", (0.42, 0.48, 0.52), 0.7)
W.box("ceil", (0, (Y0 + Y1) / 2, ZC + 0.02), (X1 - X0, Y1 - Y0, 0.04), W.mat("ceilm", (0.55, 0.57, 0.6), 0.8))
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
    "pull": {"R": ((-0.26, 0.05, 1.3), (-0.22, 0.12, 1.6)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))},
    "card": {"R": ((-0.2, 0.22, 1.12), (-0.12, 0.42, 1.12)), "L": ((0.2, 0.22, 1.12), (0.12, 0.42, 1.12))},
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

# 八尺様：白いワンピース、つば広の白い帽子、腰まである黒髪。身長 240cm（ふつうの女の子を1.5倍）
HS = 1.5
DRESS = {"blazer": (0.95, 0.95, 0.94), "skirt": (0.95, 0.95, 0.94), "ribbon": (0.95, 0.95, 0.94), "shirt": (0.97, 0.97, 0.96),
         "sock": (0.95, 0.95, 0.94), "shoe": (0.9, 0.9, 0.88), "hair": (0.03, 0.03, 0.04), "skin": (1.0, 0.95, 0.93)}
HA_POSES = {
    "stand": None,
    "reach": {"R": ((-0.2, 0.2, 1.15), (-0.14, 0.42, 1.22)), "L": ((0.2, 0.2, 1.15), (0.14, 0.42, 1.22))},
    "lift": {"R": ((-0.2, 0.22, 1.3), (-0.13, 0.42, 1.45)), "L": ((0.2, 0.22, 1.3), (0.13, 0.42, 1.45))},
    "head": {"R": ((-0.22, 0.08, 1.3), (-0.12, 0.02, 1.58)), "L": ((0.22, 0.08, 1.3), (0.12, 0.02, 1.58))},
    "wave": {"R": ((-0.3, 0.06, 1.42), (-0.36, 0.12, 1.7)), "L": ((0.17, 0.02, 1.0), (0.2, 0.05, 0.8))},
}
dress_m = W.mat("dressm", (0.9, 0.9, 0.88), 0.7, sss=0.1)
HA = {}
for pn, arms in HA_POSES.items():
    r_, tx_ = T.girl("ha_" + pn, (0, 0, 0), hair=(0.03, 0.03, 0.04), face="hachi", expr="base", ponytail=False, arms=arms)
    pbr(r_, DRESS); hm_ = [m for o in r_.children if o.name.startswith("ha_" + pn + "_hair") for m in o.data.materials][0]
    H.upgrade(r_, "ha_" + pn, hm_, seed=83)
    for o in list(r_.children):
        if "_ahoge" in o.name: bpy.data.objects.remove(o, do_unlink=True)
    bh = T.cone("ha_" + pn + "_back", (0, -0.08, 1.1), 0.15, 0.11, 0.78, (0, 0, 0), hm_, r_, 24); bh.scale = (1.0, 0.55, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.3, radius2=0.125, depth=0.78, location=(0, 0, 0.47), end_fill_type="NOTHING")
    dr = bpy.context.object; dr.name = "ha_" + pn + "_dress"
    for v in dr.data.vertices:
        a = math.atan2(v.co.y, v.co.x); k = 1.0 + 0.04 * math.sin(a * 9) * (0.5 - v.co.z / 0.78); v.co.x *= k; v.co.y *= k
    dr.modifiers.new("sol", "SOLIDIFY").thickness = 0.01; dr.data.materials.append(dress_m); bpy.ops.object.shade_smooth(); dr.parent = r_
    r_.scale = (HS, HS, HS)
    HA[pn] = (r_, tx_)
# 帽子（とぶので、体とは別）
hat_m = W.mat("hatm", (0.93, 0.92, 0.88), 0.75); band_m = W.mat("bandm", (0.08, 0.08, 0.1), 0.5)
HAT = bpy.data.objects.new("hat", None); bpy.context.collection.objects.link(HAT)
cylp("brim", (0, 0, 0), 0.24, 0.012, hat_m, parent=HAT)
cylp("crown", (0, 0, 0.055), 0.12, 0.11, hat_m, parent=HAT)
cylp("band", (0, 0, 0.025), 0.123, 0.03, band_m, parent=HAT)
HAT_ON = Matrix.Translation(V((0, -0.01, 1.565))) @ Matrix.Rotation(-0.08, 4, "X")
# 脚立
lad_m = W.mat("ladm", (0.75, 0.77, 0.8), 0.3, 0.9); step_m = W.mat("stepm", (0.9, 0.5, 0.1), 0.5)
LAD = bpy.data.objects.new("ladder", None); bpy.context.collection.objects.link(LAD)
def rod_between(o, a, b, r=None):
    d = b - a; o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    if r is not None: o.scale = (r, r, d.length)
    else: o.scale = (o.scale[0], o.scale[1], d.length)
def rod(name, a, b, r, m, parent=None):
    o = W.cyl(name, (0, 0, 0), 1.0, 1.0, m); o.parent = parent; rod_between(o, V(a), V(b), r); return o
for sx in (-1, 1):
    rod("lrf", (0.2 * sx, -0.28, 0), (0.17 * sx, -0.04, 0.9), 0.018, lad_m, LAD)
    rod("lrb", (0.2 * sx, 0.3, 0), (0.17 * sx, 0.06, 0.9), 0.018, lad_m, LAD)
for z_ in (0.3, 0.6):
    y_ = -0.28 + 0.24 * z_ / 0.9; W.box("lstep", (0, y_, z_), (0.4, 0.09, 0.025), step_m).parent = LAD
W.box("ltop", (0, 0.01, 0.905), (0.38, 0.2, 0.03), step_m).parent = LAD
# 高さ制限バー（天井からおりてくる）
stripe_m = imat("stripem", A("kb5_stripe.png"), 0.5); limit_m = imat("limitm", A("kb5_limit.png"), 0.5, emit=0.25)
BARO = bpy.data.objects.new("bar", None); bpy.context.collection.objects.link(BARO)
W.box("barb", (0, 0, 0), (1.9, 0.12, 0.2), stripe_m).parent = BARO
for sy in (1, -1):
    pf_ = plane("limit", (0, 0.062 * sy, 0), (0.54, 0.18), limit_m, rot=(math.pi / 2, 0, 0 if sy < 0 else math.pi)); pf_.parent = BARO; pf_.location = (0, 0.062 * sy, 0)
CHAINS = [W.cyl("chain", (0, 0, 0), 1.0, 1.0, W.mat("chainm", (0.5, 0.5, 0.52), 0.3, 1.0)) for _ in range(2)]
CORD = W.cyl("cord", (0, 0, 0), 1.0, 1.0, W.mat("cordm", (0.95, 0.95, 0.9), 0.5))
# ポイント8倍のボード
CARD = plane("card", (0, 0, 0), (0.46, 0.29), imat("cardm", A("kb5_point.png"), 0.5, emit=0.3), rot=(math.pi / 2, 0, 0))
bpy.context.view_layer.update()
def spot(nm, col):
    l = bpy.data.lights.new(nm, "SPOT"); l.energy = 0; l.color = col; l.spot_size = 1.2; l.spot_blend = 0.6
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); return l, o
MAG, MAGO = spot("mag", (0.75, 0.8, 1.0)); GRN, GRNO = spot("grn", (0.2, 1.0, 0.5))
# 肉まん
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0)); BUN = bpy.context.object; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(W.mat("bun", (0.97, 0.95, 0.9), 0.7, sss=0.2)); bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- 位置
SHIN0 = V((0.4, -0.3, 0)); REI0 = V((2.9, 3.3, 0))
H0 = V((0.4, -1.25, 0)); HF = V((0.4, -1.6, 0)); HB = V((1.5, -4.3, 0))
REIF = V((0.4, 0.45, 0)); LADP = V((0.4, 0.55, 0)); REIB = V((1.25, 0.35, 0))
SHELF = V((-0.75, -1.65, 1.64))                     # 寝かされた新人の足もと（頭は +y 側）
BARX0, BARX1, BARY, BARZ = 0.4, 0.4, -0.4, 2.15
HATFLOOR = V((0.8, -2.75, 0.012))
HITSTOP = [(HIT, 0.15), (KO, 0.17)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def door_open(t):
    o = 0.0
    for a, b in ((BYE + 1.0, BYE + 2.6),):
        if a <= t < b: o = max(o, min(1.0, (t - a) / 0.35, (b - t) / 0.35))
    return o
Z_ = V((0, 0, 1))
Y_ = V((0, 1, 0)); NY = V((0, -1, 0))
def flat(a, b):
    d = V((b.x - a.x, b.y - a.y, 0)); return d.normalized() if d.length > 1e-4 else Y_

def ha_state(t):
    """(位置, 向き, ポーズ, 前かがみ, 見える)"""
    if t < GRAB: return H0, Y_, "stand", lerp(0.2, 0.32, ramp(t, HOOK, 0.45)), True
    if t < GRAB + 0.5:
        u = ramp(t, GRAB, 0.5); return H0, Y_, ("reach" if u < 0.4 else "lift"), lerp(0.32, 0.05, u), True
    if t < VS: return H0, Y_, "lift", 0.05 + 0.02 * math.sin(t * 9), True
    if t < VS + 0.6: return H0.lerp(HF, ramp(t, VS, 0.6)), flat(H0, V((-0.75, -0.9, 0))).lerp(Y_, ramp(t, VS + 0.3, 0.3)).normalized(), "reach", 0.15, True
    if t < LOOM: return HF, Y_, "stand", 0.0, True
    if t < LADDER + 0.3: return HF, Y_, "stand", 0.5 * ramp(t, LOOM, 0.6), True
    if t < LUNGE:
        back = 0.15 * ramp(t, MESEN + 0.4, 0.4); return HF - V((0, back, 0)), Y_, "stand", lerp(0.5, 0.03, ramp(t, LADDER + 0.3, 0.5)), True
    if t < LUNGE + 0.5: return HF - V((0, 0.15, 0)), Y_, "stand", -0.08 * ramp(t, LUNGE, 0.3), True
    if t < HIT:
        u = ramp(t, LUNGE + 0.5, HIT - LUNGE - 0.5); return (HF - V((0, 0.15, 0))).lerp(V((0.4, -0.95, 0)), u), Y_, "reach", lerp(-0.08, 0.25, u), True
    if t < BOUSHI:
        u = ramp(t, HIT, 0.5); w = math.sin((t - HIT) * 16) * (1 - ramp(t, HIT, 0.9))
        return V((0.4, -0.95, 0)).lerp(HF, u) + V((0.04 * w, 0, 0)), Y_, "stand", lerp(0.25, -0.12, u) + 0.05 * w, True
    if t < POINT: return HF, Y_, "head", -0.05, True
    if t < KO: return HF, Y_, "stand", 0.04 * ramp(t, POINT + 0.7, 0.4), True
    if t < BYE:                                                                   # 板みたいに、うしろへバターン
        u = min(1.0, max(0.0, (t - KO - 0.05) / 0.5)); return HF, Y_, "stand", -1.5 * u * u, True
    if t < SHINYA: return HB, Y_, "wave", 0.0, True
    if t < TAG_IN: return H0, Y_, "stand", 0.0, False
    return H0, Y_, "stand", lerp(0.0, 0.32, ramp(t, TAG_IN + 0.2, 0.45)), True

def rei_state(t):
    """(位置, 向き, ポーズ, 前かがみ)"""
    if t < RULE5 - 0.3: return REI0, V((-0.25, -1, 0)).normalized(), "eat", 0.0
    if t < VS: return REI0, NY, "eat", 0.0
    if t < VS + 0.7:
        u = ramp(t, VS, 0.65); p = REI0.lerp(REIF, u); p.z = 1.25 * math.sin(math.pi * min(1.0, max(0.0, (t - VS) / 0.65)))
        return p, NY, "idle", 0.0
    if t < LADDER + 0.25: return REIF, NY, "stance", 0.1
    if t < LADDER + 0.75:                                                         # のぼる
        u = ramp(t, LADDER + 0.25, 0.5); p = REIF.lerp(LADP, u); p.z = 0.92 * u; return p, NY, "idle", 0.0
    if t < LUNGE + 0.1: return LADP + V((0, 0, 0.92)), NY, "stance", 0.0
    if t < BAR:                                                                   # とびおりて、よこへ
        u = ramp(t, LUNGE + 0.1, BAR - LUNGE - 0.1); p = (LADP + V((0, 0, 0.92))).lerp(REIB, u); p.z += 0.3 * math.sin(math.pi * u); return p, flat(REIB, HF), "idle", 0.0
    if t < BAR + 0.6: return REIB, flat(REIB, HF), "pull", 0.0
    if t < POINT: return REIB, flat(REIB, HF), "stance", 0.05
    if t < KO + 0.9: return REIB, flat(REIB, HF), "card", 0.0
    if t < SHINYA: return REIB, flat(REIB, HF) if t < RECEIPT + 1.0 else NY, "idle", 0.0
    return REI0, NY, "eat", 0.0

def shin_state(t):
    """(位置, 向き, ポーズ, おじぎ, 持ち上げ中)"""
    if t < GRAB: return SHIN0, NY, "idle", -0.06 - 0.3 * ramp(t, ANSWER - 0.3, 0.3), False
    if t < VS: return None, NY, "flail", 0.0, True                               # 位置は八尺様の手から
    if t < VS + 0.6: return None, NY, "flail", -math.pi / 2 * ramp(t, VS, 0.6), True
    if t < TAG: return SHELF, NY, "idle", -math.pi / 2, False
    return SHIN0, NY, "idle", -0.06, False

def head_of(root_pos, d, lean=0.0, hh=1.55):                       # 足もとを軸に lean だけ前へ傾く
    d = V((d.x, d.y, 0)).normalized(); return root_pos + V((0, 0, hh * math.cos(lean))) + d * (hh * math.sin(lean))
HH = 1.44 * HS
def ha_head(t):
    p, d, _, lean, _ = ha_state(t); return head_of(p, d, lean, HH)
def rei_head(t):
    p, d, _, lean = rei_state(t); return head_of(p, d, lean, 1.45)
LIFT_MID = V((0, 0.44, 1.45))
def shin_root(t):
    p, d, pose, bow, lifted = shin_state(t)
    if not lifted: return p
    hp_, hd_, hpose, hl, _ = ha_state(t)
    M = Matrix.Translation(hp_) @ Euler((-hl, 0, math.atan2(-hd_.x, hd_.y))).to_matrix().to_4x4() @ Matrix.Scale(HS, 4)
    held = M @ LIFT_MID - V((0, 0, 1.12)) + hd_ * 0.06
    if t < GRAB + 0.5: return SHIN0.lerp(held, ramp(t, GRAB, 0.5))
    if t >= VS: u = ramp(t, VS, 0.6); p_ = held.lerp(SHELF, u); p_.z += 0.4 * math.sin(math.pi * u); return p_
    return held
def shin_head(t):
    p, d, _, bow, _ = shin_state(t); return head_of(shin_root(t), d, bow)

# ---------------------------------------------------------------- カメラ
cam = W.camera((0, -2, 1.5), (0, 0, 1.4), lens=30, fstop=4.0)
cam.data.dof.use_dof = True
cam.data.clip_end = 300
MASTER = (V((2.75, -1.15, 1.45)), V((0.35, -0.55, 1.3)), 12)
HOOKCAM = V((0.02, 0.5, 1.3))
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    """顔のアップ：向いている方向の正面から"""
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
def CK(t):
    """(カメラ位置, 注視点, 焦点距離)"""
    hh = ha_head(t); sh = shin_head(t); rh = rei_head(t)
    rd = rei_state(t)[1]
    if t < ANSWER or t >= TAG:                                                    # 品出し中の新人のうしろ、低い位置から見上げる
        return HOOKCAM, V((0.45, -0.7, 1.9)), 17
    if t < POPOPO: return V((0.88, -0.9, 1.85)), sh, 28
    if t < GRAB: return V((0.55, 0.2, 1.6)), hh, 24
    if t < RULE5: return V((2.4, 0.9, 1.6)), V((0.4, -0.75, 1.75)), 12
    if t < VS: return V((2.98, 2.35, 1.5)).lerp(V((2.96, 2.45, 1.5)), ramp(t, RULE5, 1.6)), REI0 + V((0, 0, 1.42)), 36
    if t < LOOM:
        u = ramp(t, VS, FIGHT - VS); return MASTER[0] + V((0, 0, 0.3 * (1 - u))), MASTER[1] + V((0, 0, 0.3 * (1 - u))), lerp(11, 12, u)
    if t < LADDER: return V((1.3, 1.25, 1.0)), hh.lerp(rh, 0.3), 16
    if t < MESEN: return MASTER[0] + V((0, 0, 0.35)), MASTER[1] + V((0, 0, 0.45)), 12
    if t < LUNGE: return V((3.6, -0.55, 2.2)), V((0.4, -0.55, 2.1)), 12
    if t < HIT + 0.5: return V((0.05, 1.85, 1.75)), V((0.45, -0.9, 1.95)), 15
    if t < POINT: return CU(hh, Y_, 0.85, 0.12, -0.02, 26)
    if t < KO: c_ = CU(rh, rd, 1.35, 0.0, -0.2, 26); return c_[0], rh + V((0, 0, -0.26)), 26
    if t < KO + 0.8: return V((3.0, -2.5, 1.3)), V((0.4, -2.5, 0.9)), 12
    if t < KEIHI: return V((0.85, -3.25, 1.25)), hh, 22
    if t < OROSHITE: return CU(rh, rd, 0.95, -0.1, 0.02, 30)
    if t < BYE: return V((-0.5, -0.5, 2.42)), sh, 24
    if t < SHINYA: return V((1.25, -2.0, 1.65)), HB + V((0, 0, 1.85)), 17
    return CU(rh, rd, 0.95, -0.1, 0.02, 32)

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
IMPS = [(VIOL, 0.5), (GRAB, 0.4), (VS, 0.6), (VS + 0.35, 0.8), (FIGHT, 0.9), (LADDER, 0.3), (BAR + 0.35, 0.4), (HIT, 1.0), (KO, 1.0), (KO + 0.55, 0.8), (TAG, 0.2)]
def meta(t):
    imp = 0.0
    for a_, g_ in IMPS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.4) * g_)
    dash = 0.0
    for a_ in (GRAB, VS + 0.1, LUNGE + 0.5):
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    white = max(0.6 * max(0.0, 1 - abs(t - KO) / 0.12), 0.5 * max(0.0, 1 - abs(t - HIT) / 0.1))
    creep = 0.4 if (t < ANSWER or LOOM <= t < LADDER or t >= TAG_IN) else 0.0
    g = max(spike(t, VIOL, 0.5, 0.4), spike(t, TAG_IN + 0.2, 0.3, 0.3))
    return dict(t=t, kind="", edit=0.0, pov=False, dash=dash, impact=imp, white=min(1.0, white), red=0.0, creep=creep, glitch=g, crack=0.0)

REI_HAND = {"eat": V((-0.1, 0.24, 1.36)), "pull": V((-0.22, 0.12, 1.6))}
def place(tv):
    t = remap(tv)
    jr = random.Random(int(tv * FPS) * 7 + 3)
    # ---- 八尺様
    hp_, hd_, hpose, hlean, hvis = ha_state(t)
    for pn, (r_, tx_) in HA.items():
        on = hvis and pn == hpose; show(r_, on)
        if not on: continue
        face_dir(r_, hp_, hd_); r_.rotation_euler.x = -hlean
        tk = talking("hachi", t); m_ = mouth("hachi", t)
        if POPOPO <= t < GRAB or KO <= t < RECEIPT + 0.6: e = "hearttalk" if (tk and m_) else "heart"
        elif LUNGE <= t < HIT: e = "angrytalk" if (tk and m_) else "angry"
        elif HIT <= t < POINT: e = "shock" if (tk and m_) or t < HIT + 0.6 else "shockc"
        elif POINT + 0.7 <= t < KO or MESEN + 0.4 <= t < LUNGE or BYE <= t < SHINYA: e = "blushtalk" if (tk and m_) else "blush"
        elif tk: e = "talk" if m_ else "base"
        else: e = "blink" if blink(t, 4) else "base"
        T.set_expr(tx_, "hachi", e)
    hr = HA[hpose][0]; bpy.context.view_layer.update(); HM = hr.matrix_world
    # ---- 帽子
    if not hvis: hat_vis, hm = False, None
    elif HIT <= t < BYE:                                                          # とんで、床に落ちる
        u = min(1.0, (t - HIT) / 0.7)
        p0 = head_of(V((0.4, -0.95, 0)), Y_, 0.25, HH) + V((0, 0, 0.25)); p_ = p0.lerp(HATFLOOR, ease(u)); p_.z += 0.6 * math.sin(math.pi * u) * (1 - u * 0.3)
        hm = Matrix.Translation(p_) @ Euler((-1.2 * math.sin(math.pi * u), 0, 7.0 * u)).to_matrix().to_4x4(); hat_vis = True
        if u >= 1.0: hm = Matrix.Translation(HATFLOOR) @ Euler((0, 0, 7.0)).to_matrix().to_4x4()
    else: hm = HM @ HAT_ON; hat_vis = True
    for o in objs(HAT): o.hide_render = not hat_vis
    if hat_vis:
        if HIT <= t < BYE: HAT.matrix_world = hm @ Matrix.Scale(HS, 4)
        else: HAT.matrix_world = hm
    # ---- 新人
    sd_ = shin_state(t); sroot = shin_root(t); spose, bow = sd_[2], sd_[3]
    for pn, (r_, tx_) in SHIN.items():
        on = pn == spose; show(r_, on)
        if not on: continue
        face_dir(r_, sroot, sd_[1]); r_.rotation_euler.x = -bow
        tk = talking("shin", t); m_ = mouth("shin", t)
        if ANSWER <= t < POPOPO: e = "smiletalk" if (tk and m_) else "smile"
        elif OROSHITE <= t < TAG: e = ("sadtalk" if m_ else "sad") if tk else ("sadblink" if blink(t, 5) else "sad")
        elif TAG <= t < TAG_IN + 0.3: e = "blink" if blink(t, 5) else "smile"
        else: e = ("shock" if m_ else "shockc") if tk else "shockc"
        T.set_expr(tx_, "yota", e)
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
        BUN.location = RM @ REI_HAND["eat"]; b_ = 0.85 if t > RULE5 + 0.8 else 1.0; BUN.scale = (b_, b_, 0.75 * b_)
    cv = rpose == "card"
    CARD.hide_render = not cv
    if cv:
        CARD.matrix_world = RM @ (Matrix.Translation(V((0, 0.47, 1.17))) @ Euler((math.pi / 2, 0, math.pi)).to_matrix().to_4x4() @ Matrix.Diagonal((0.46, 0.29, 1, 1)))
    # ---- 脚立
    lv = LADDER - 0.05 <= t < TAG
    for o in objs(LAD): o.hide_render = not lv
    if lv:
        s_ = min(1.0, ease((t - LADDER + 0.05) / 0.2)) * (1 + 0.15 * math.sin(math.pi * min(1.0, (t - LADDER) / 0.3)))
        LAD.location = LADP; LAD.rotation_euler = (0, 0, 0); LAD.scale = (s_, s_, s_)
    # ---- 高さ制限バー
    bv = BAR - 0.1 <= t < RECEIPT
    if t < BAR: bz = ZC + 0.1
    elif t < BAR + 0.3: u = (t - BAR) / 0.3; bz = lerp(ZC + 0.1, BARZ, u * u)
    else: bz = BARZ + 0.04 * math.sin((t - BAR - 0.3) * 18) * math.exp(-(t - BAR - 0.3) * 5)
    sw = 0.25 * math.sin((t - HIT) * 9) * math.exp(-(t - HIT) * 2.5) if t >= HIT else 0.0
    for o in objs(BARO): o.hide_render = not bv
    for o in CHAINS: o.hide_render = not bv
    BARO.location = V((BARX0, BARY, bz)); BARO.rotation_euler = (sw, 0, 0)
    for k, sx in enumerate((-0.85, 0.85)):
        rod_between(CHAINS[k], V((BARX0 + sx, BARY, ZC)), V((BARX0 + sx, BARY + 0.12 * sw, bz + 0.1)), 0.008)
    CORD.hide_render = not (BAR - 0.1 <= t < BAR + 0.6 and rpose == "pull")
    if not CORD.hide_render: rod_between(CORD, RM @ REI_HAND["pull"], V((BARX0 + 0.95, BARY, bz)), 0.005)
    # ---- 衝撃波
    WAVE.hide_render = True
    for a_, dur, r1, ctr in ((HIT, 0.4, 0.9, head_of(V((0.4, -0.95, 0)), Y_, 0.25, HH) + V((0, 0.1, 0))), (KO + 0.55, 0.6, 2.0, HF + V((0, -1.1, 0.05)))):
        if a_ <= t < a_ + dur:
            u = (t - a_) / dur; WAVE.hide_render = False; WAVE.location = ctr; WAVE.scale = (0.2 + r1 * ease(u),) * 2 + (1.0,)
            WAVE.rotation_euler = (math.pi / 2, 0, 0) if a_ == HIT else (0, 0, 0)
            WAVE_A.inputs[1].default_value = 1.0 - u
    # ---- 自動ドア
    op_ = door_open(t)
    for o, p0, dd in DOORS: o.location = p0 + V((dd * 0.85 * op_, 0, 1.15))
    # ---- 光
    creepy = t < ANSWER or LOOM <= t < LADDER or t >= TAG_IN
    flick = 0.3 if (creepy and jr.random() < 0.14) else 1.0
    for l in LIGHTS: l.energy = 140 * flick
    tube.node_tree.nodes["Emission"].inputs[1].default_value = 4.0 * flick
    fight = ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.3, 0.6))
    MAG.energy = 500 * fight; GRN.energy = 450 * fight
    MAGO.location = hp_ + V((1.2, -1.4, 3.0)); W.aim(MAGO, hp_ + V((0, 0, 1.6)))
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
        for nm, q_ in (("hachi", ha_head(t)), ("shin", shin_head(t)), ("rei", rei_head(t))):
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
