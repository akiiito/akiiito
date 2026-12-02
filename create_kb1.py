"""
create_kb1.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第1話「首の長いお客様」
  三人称・格ゲー風。蛍光灯の深夜コンビニで、バイトのレイが ろくろ首 と戦う（技：スキャン／半額シール／トング連撃／レジ袋封印）
  python create_kb1.py [--samples 12] [--thr 0.06] [--res 0.667] [--test 24,100,...]
  アニメらしく「2コマ打ち」：偶数コマだけ描いて、奇数コマは前のコマを複製（メタは毎コマ計算＝衝撃線などは24fps）
"""
import os, sys, math, json, time, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler, Matrix, Quaternion
import s2_world as W, s3_toon as T, blk_hair as H
from kb1_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "12")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.667"))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB1" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.75
LINES = json.load(open(os.path.join(HERE, "kb1_lines.json"), encoding="utf-8"))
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
# 飛ぶ商品（なぎ払い）
FLY = []
for o in SHELF_ITEMS:
    v = V((rr.uniform(1.0, 3.2), rr.uniform(-1.2, 1.6), rr.uniform(1.0, 3.0))); w_ = V((rr.uniform(-9, 9), rr.uniform(-9, 9), rr.uniform(-9, 9)))
    FLY.append((o, o.location.copy(), o.rotation_euler.copy(), v, w_, rr.uniform(0.0, 0.25)))
def fly(t):
    for o, p0, r0, v, w_, dl in FLY:
        u = t - (WHIP + 0.1 + dl)
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 1.2); p = p0 + v * u2 + V((0, 0, -4.9 * u2 * u2))
        if p.z < 0.03: p.z = 0.03
        o.location = p; o.rotation_euler = Euler((r0.x + w_.x * min(u2, 0.7), r0.y + w_.y * min(u2, 0.7), r0.z + w_.z * min(u2, 0.7)))

# ---------------------------------------------------------------- 人物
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
# レイ：ポーズごとに作って切りかえる（アニメの作画と同じく「決めポーズ」でつなぐ）
REI_POSES = {
    "idle": None,
    "guard": {"R": ((-0.2, 0.2, 1.18), (-0.06, 0.36, 1.32)), "L": ((0.2, 0.2, 1.18), (0.06, 0.36, 1.32))},
    "stance": {"R": ((-0.22, 0.18, 1.08), (-0.14, 0.34, 1.18)), "L": ((0.2, 0.12, 1.12), (0.08, 0.22, 1.3))},
    "scan": {"R": ((-0.16, 0.26, 1.24), (-0.12, 0.5, 1.27)), "L": ((0.2, 0.06, 1.05), (0.18, 0.14, 0.88))},
    "slap": {"R": ((-0.16, 0.24, 1.36), (-0.1, 0.48, 1.52)), "L": ((0.21, -0.05, 1.08), (0.24, -0.12, 0.9))},
    "tongA": {"R": ((-0.18, 0.26, 1.2), (-0.08, 0.5, 1.28)), "L": ((0.2, 0.1, 1.08), (0.12, 0.2, 1.22))},
    "tongB": {"R": ((-0.08, 0.22, 1.2), (0.12, 0.42, 1.32)), "L": ((0.22, 0.0, 1.06), (0.26, -0.1, 0.9))},
    "bag": {"R": ((-0.2, 0.12, 1.48), (-0.16, 0.28, 1.72)), "L": ((0.2, 0.12, 1.48), (0.16, 0.28, 1.72))},
    "hold": {"R": ((-0.2, 0.14, 1.05), (-0.08, 0.28, 1.1)), "L": ((0.2, 0.14, 1.05), (0.08, 0.28, 1.1))},
}
REI = {}
for k, (pn, arms) in enumerate(REI_POSES.items()):
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.07, 0.07, 0.12), face="toki", ponytail=True, arms=arms)
    pbr(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = (r_, tx_)
SHIN = T.boy("shin", (0, 0, 0), hair=(0.35, 0.22, 0.14), face="yota"); pbr(SHIN[0], UNI)
# ろくろ首：トレンチコートの女。頭は首の支点からはずして自由に動かす
RK, RKTX = T.girl("roku", (0, 0, 0), hair=(0.02, 0.02, 0.025), face="mina", ponytail=False)
pbr(RK, {"blazer": (0.55, 0.45, 0.32), "skirt": (0.3, 0.24, 0.18), "ribbon": (0.4, 0.05, 0.08), "sock": (0.1, 0.08, 0.08)})
H.upgrade(RK, "roku", [m for o in RK.children if o.name.startswith("roku_hair") for m in o.data.materials][0], seed=41)
bpy.context.view_layer.update()
HEAD = bpy.data.objects.new("roku_head_piv", None); bpy.context.collection.objects.link(HEAD); HEAD.parent = RK; HEAD.location = (0, 0, 1.31)
HEAD.rotation_mode = "QUATERNION"
bpy.context.view_layer.update()
for o in list(RK.children):
    if o is HEAD or o.type not in ("MESH", "EMPTY", "CURVE") or o.name.startswith("roku_neck"): continue
    if o.type == "MESH":
        bb = [o.matrix_world @ V(c) for c in o.bound_box]; cz = sum(v.z for v in bb) / 8
    else: cz = o.matrix_world.translation.z
    if cz > 1.34 or "_face" in o.name or "_hair" in o.name:
        mw = o.matrix_world.copy(); o.parent = HEAD; o.matrix_world = mw
HEAD.parent = None; HEAD.location = (0, 0, 1.31)
nk = bpy.data.objects.get("roku_neck")
if nk: nk.hide_render = True
# 長い首（ポリライン曲線＋太さ）
SKIN_RK = [m for o in RK.children for m in o.data.materials if o.type == "MESH" and "skin" in m.name][0]
ncu = bpy.data.curves.new("neck", "CURVE"); ncu.dimensions = "3D"; ncu.bevel_depth = 0.03; ncu.bevel_resolution = 3; ncu.use_fill_caps = True
NP = 48
spl = ncu.splines.new("POLY"); spl.points.add(NP - 1)
NECK = bpy.data.objects.new("neck", ncu); bpy.context.collection.objects.link(NECK); NECK.data.materials.append(SKIN_RK)
T.link(NECK)
# 首の付け根のバーコード（弱点）
BAR = plane("barcode", (0, 0.135, 1.22), (0.12, 0.075), imat("barm", A("kb_barcode.png"), 0.6, emit=0.3), rot=(math.pi / 2, 0, math.pi), parent=RK)
BAR.rotation_euler = (math.pi / 2, 0, math.pi)
# 半額シール（おでこ）
STK = plane("sticker", (0, 0.122, 1.53), (0.09, 0.09), imat("stkm", A("kb_hangaku.png"), 0.5, emit=0.4), rot=(math.pi / 2, 0, 0))
mw = STK.matrix_world.copy(); STK.parent = HEAD; STK.matrix_world = Matrix.Translation(V((0, 0.122, 1.53)) - V((0, 0, 1.31))) @ Matrix.Rotation(math.pi / 2, 4, "X")
STK.matrix_parent_inverse = Matrix.Identity(4); STK.location = (0, 0.125, 0.2); STK.rotation_euler = (math.radians(78), 0, math.pi); STK.scale = (0.085, 0.085, 1)
STK.data.materials[0].blend_method = "CLIP" if hasattr(STK.data.materials[0], "blend_method") else None
# 道具：お盆・スキャナー・レーザー・トング・巨大レジ袋
tray = W.cyl("tray", (0, 0, 0), 0.2, 0.02, W.mat("traym", (0.45, 0.25, 0.12), 0.35), rot=(math.pi / 2, 0, 0), verts=32)
scanner = W.box("scanner", (0, 0, 0), (0.07, 0.16, 0.06), W.mat("scanm", (0.12, 0.12, 0.14), 0.4), bevel=0.01)
W.box("scanwin", (0, 0.081, 0), (0.05, 0.004, 0.03), emat("scanwin", (1.0, 0.05, 0.05), 6.0), parent=scanner).location = (0, 0.081, 0)
laser = W.cyl("laser", (0, 0, 0), 0.006, 1.0, emat("laserm", (1.0, 0.05, 0.05), 40.0), verts=8); laser.visible_shadow = False
laser2 = W.box("laserfan", (0, 0, 0), (0.002, 1.0, 0.12), emat("laserfan", (1.0, 0.1, 0.1), 4.0)); laser2.visible_shadow = False
tongm = W.mat("tongm", (0.8, 0.82, 0.85), 0.2, 1.0)
TONGS = bpy.data.objects.new("tongs", None); bpy.context.collection.objects.link(TONGS)
for s in (-1, 1):
    W.box("tong", (0.012 * s, 0.14, 0), (0.008, 0.3, 0.02), tongm, parent=TONGS).location = (0.014 * s, 0.14, 0)
bagm = bpy.data.materials.new("bag"); bagm.use_nodes = True; bb_ = bagm.node_tree.nodes["Principled BSDF"]
bb_.inputs["Base Color"].default_value = (0.95, 0.96, 0.97, 1); bb_.inputs["Roughness"].default_value = 0.35
bb_.inputs["Transmission Weight"].default_value = 0.35; bb_.inputs["Alpha"].default_value = 0.95; bb_.inputs["Coat Weight"].default_value = 0.6
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.0, location=(0, 0, 0), end_fill_type="NOTHING"); BAG_O = bpy.context.object; BAG_O.name = "bigbag"
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=6); bpy.ops.object.mode_set(mode="OBJECT")
rb = random.Random(9)
for v in BAG_O.data.vertices:
    z = v.co.z
    if z > 0.45: v.co.x *= 0.9; v.co.y *= 0.9
    if z < -0.45: v.co.x *= 0.0001; v.co.y *= 0.0001        # 底（閉じる）
    v.co.x *= 1 + 0.03 * math.sin(v.co.z * 9 + math.atan2(v.co.y, v.co.x) * 3)
BAG_O.modifiers.new("sol", "SOLIDIFY").thickness = 0.004; BAG_O.modifiers.new("sub", "SUBSURF").levels = 1
BAG_O.data.materials.append(bagm); bpy.ops.object.shade_smooth(); BAG_O.visible_shadow = False
nol = bpy.data.collections.new("nolines"); sc.collection.children.link(nol)
for c_ in list(BAG_O.users_collection): c_.objects.unlink(BAG_O)
nol.objects.link(BAG_O)
try:
    ls_.select_by_collection = True; ls_.collection = nol; ls_.collection_negation = "EXCLUSIVE"
except Exception as ex: print("nolines", ex)
BAG_O.rotation_mode = "QUATERNION"
for s in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.02, location=(0.2 * s, 0, 0.62), rotation=(math.pi / 2, 0, 0))
    h_ = bpy.context.object; h_.name = "baghandle"; h_.data.materials.append(bagm); h_.parent = BAG_O
    for c_ in list(h_.users_collection): c_.objects.unlink(h_)
    nol.objects.link(h_)
# 次の客（ドアの外のシルエット）
NEXT = bpy.data.objects.new("next", None); bpy.context.collection.objects.link(NEXT)
blk = W.mat("silh", (0.003, 0.003, 0.004), 0.9)
W.cyl("nb", (0, 0, 0.8), 0.2, 1.6, blk).parent = NEXT
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(0, 0, 1.75)); h_ = bpy.context.object; h_.data.materials.append(blk); h_.parent = NEXT
W.cyl("nhair", (0, -0.04, 1.4), 0.15, 0.8, blk).parent = NEXT
mk = W.box("mask", (0, 0.11, 1.7), (0.18, 0.04, 0.1), W.mat("maskm", (0.9, 0.9, 0.9), 0.6)); mk.parent = NEXT
NEXT.location = (1.5, Y0 - 1.1, 0)
# 異形の側の色光、レイの側の色光（格ゲー）
def spot(nm, col):
    l = bpy.data.lights.new(nm, "SPOT"); l.energy = 0; l.color = col; l.spot_size = 1.2; l.spot_blend = 0.6
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); return l, o
MAG, MAGO = spot("mag", (1.0, 0.15, 0.7)); GRN, GRNO = spot("grn", (0.2, 1.0, 0.5))
door_l = bpy.data.lights.new("doorback", "AREA"); door_l.size = 2.5; door_l.energy = 0; door_l.color = (0.6, 0.7, 1.0)
DLO = bpy.data.objects.new("doorback", door_l); bpy.context.collection.objects.link(DLO); DLO.location = (1.5, Y0 - 2.2, 1.6); W.aim(DLO, (1.5, Y0, 1.2))

# ---------------------------------------------------------------- 位置
SHIN0 = V((1.15, 3.2, 0)); SHIN1 = V((1.0, 3.75, 0))
REI0 = V((2.5, 3.25, 0)); REIG = V((1.3, 2.95, 0)); REIF = V((1.85, 1.15, 0))
RKP = V((1.15, 1.75, 0)); RKF = V((0.8, -0.1, 0))
CEIL_H = V((1.15, 2.2, 2.5))
def rk_root(t):
    if t < READ: return RKP
    return RKP.lerp(RKF, ramp(t, READ, 2.0))
def rei_pos(t):
    """(位置, 向き, ポーズ)"""
    if t < LUNGE - 0.2: return REI0, V((0, -1, 0)), "idle"
    if t < GUARD + 0.1: return REI0.lerp(REIG, ramp(t, LUNGE - 0.2, 0.45)), V((0, -1, 0)), "guard"
    if t < READ: return REIG, V((0, -1, 0)), "guard"
    if t < IRASSHAI: return REIG, V((0.45, -1, 0)).normalized() if t < NOREAD else (V((-0.3, 0.6, 0)).normalized() if t < NOREAD + 0.6 else V((0, -1, 0))), "idle"  # 振り返らずに言う
    if t < IRASSHAI + 0.8:                                         # カウンターを飛びこえる
        u = ramp(t, IRASSHAI + 0.1, 0.6); p = REIG.lerp(REIF, u); p.z = 1.15 * math.sin(math.pi * min(1, max(0, (t - IRASSHAI - 0.1) / 0.6)))
        return p, V((0, -1, 0)), "idle"
    hd = head_pos(t)
    tow = V((hd.x - REIF.x, hd.y - REIF.y, 0)).normalized() if t >= FIGHT else V((RKF.x - REIF.x, RKF.y - REIF.y, 0)).normalized()
    if t < SCAN: return REIF, V((RKF.x - REIF.x, RKF.y - REIF.y, 0)).normalized(), "stance"
    if t < WHIP - 0.3: return REIF, V((RKF.x - REIF.x, RKF.y - REIF.y, 0)).normalized(), "scan" if t < WHIP - 0.6 else "stance"
    if t < SEAL - 0.35:
        p = REIF.copy(); u = (t - (WHIP + 0.05)) / 0.6
        if 0 < u < 1: p.z = 0.95 * math.sin(math.pi * u)
        return p, tow, "stance"
    SP = V((1.48, 0.92, 0))
    if t < SEAL + 0.9: return REIF.lerp(SP, ramp(t, SEAL - 0.35, 0.4)), tow, "slap" if t >= SEAL - 0.1 else "stance"
    if t < COIL: return SP.lerp(REIF, ramp(t, SEAL + 0.9, 0.5)), tow, "stance"
    if t < TONG + 0.2: return REIF, tow, "hold"
    if t < RUSH:
        TP = V((1.58, 0.92, 0)); p = REIF.lerp(TP, ramp(t, TONG + 0.1, 0.25))
        k = int((t - (TONG + 0.35)) / 0.08)
        pose = ("tongA", "tongB")[k % 2] if TONG + 0.35 <= t < HITS_END + 0.1 else "stance"
        return p, tow, pose
    if t < BAG: return V((1.58, 0.92, 0)).lerp(REIF, ramp(t, RUSH, 0.4)), tow, "stance"
    if t < KO + 0.3: return REIF, tow, "bag"
    if t < RECEIPT: return REIF, tow, "idle"
    return V((1.6, 3.05, 0)), V((0, -1, 0)), "hold" if t < WHO else "idle"
HITS_END = TONG + 0.35 + 0.16 * 12

def head_pos(t):
    """ろくろ首の頭の位置（ワールド）"""
    base = rk_root(t) + V((0, 0, 1.31))
    if t < LUNGE - 0.3: return CEIL_H + V((0.02 * math.sin(t * 2.3), 0.02 * math.sin(t * 1.7), 0))
    if t < GUARD: return CEIL_H.lerp(V((1.25, 2.4, 1.38)), ease((t - (LUNGE - 0.3)) / (GUARD - LUNGE + 0.3)) ** 1.5)
    if t < READ: return V((1.25, 2.4, 1.38)).lerp(V((1.1, 2.0, 1.9)), ramp(t, GUARD + 0.1, 0.4))
    HV = rk_root(t) + V((-0.25, 0.35, 2.15))
    if t < READ + 2.0: return V((1.1, 2.0, 1.9)).lerp(HV, ramp(t, READ, 2.0)) + V((0, 0, 0.05 * math.sin(t * 2)))
    if t < WHIP - 0.6: return HV + V((0.1 * math.sin(t * 1.3), 0.08 * math.sin(t * 1.9), 0.06 * math.sin(t * 2.4)))
    if t < WHIP + 0.8:                                             # 棚の上を回ってなぎ払い（低く）
        u = (t - (WHIP - 0.6)) / 1.4
        a = lerp(math.radians(200), math.radians(-30), ease(u)); r = 2.0
        c = REIF + V((-0.6, -0.3, 0))
        return V((c.x + r * math.cos(a), c.y + r * math.sin(a), lerp(1.6, 0.45, min(1, u * 2.2)) if u < 0.8 else lerp(0.45, 1.6, (u - 0.8) / 0.2)))
    SPH = V((1.3, 0.55, 1.5))
    if t < SEAL + 0.15: return (HV if False else V((REIF.x + 2.0 * math.cos(math.radians(-30)) - 0.6, REIF.y + 2.0 * math.sin(math.radians(-30)) - 0.3, 1.6))).lerp(SPH, ramp(t, WHIP + 0.8, 0.7))
    if t < COIL: return SPH + V((0, -0.25 * ramp(t, SEAL + 0.15, 0.3), 0.1 * math.sin(t * 9) * (1 if t < YASUKU + 1.2 else 0)))
    CF = REIF + V((-0.05, -0.38, 1.48))
    if t < TONG + 0.2: return (SPH + V((0, -0.25, 0))).lerp(CF, ramp(t, COIL, 0.5)) + V((0.02 * math.sin(t * 7), 0, 0))
    TH = V((1.35, 0.52, 1.5))
    if t < HITS_END + 0.3:
        p = CF.lerp(TH, ramp(t, TONG + 0.2, 0.2))
        for h in HITS_TONG:
            if t >= h: p += V((-0.04, -0.05, 0.01)) * max(0.0, 1 - (t - h) / 0.12)
        return p + V((-0.15, -0.2, 0)) * ramp(t, TONG + 0.35, HITS_END - TONG)
    FAR = V((-0.4, -2.6, 1.9))
    if t < RUSH + 0.3: return (TH + V((-0.15, -0.2, 0))).lerp(FAR, ramp(t, HITS_END + 0.3, RUSH + 0.3 - HITS_END - 0.3))
    BP = V((1.35, 0.35, 1.6))
    if t < BAG + 0.75: return FAR.lerp(BP, ease((t - RUSH - 0.3) / (BAG + 0.75 - RUSH - 0.3)) ** 1.3)
    if t < KO: return BP + V((0.03 * math.sin(t * 40), 0, 0))
    return BP.lerp(V((1.3, 0.3, 0.42)), ramp(t, KO + 0.1, 0.6))
HITS_TONG = [TONG + 0.35 + 0.16 * k for k in range(12)]

def head_look(t, cam_loc):
    if t < LUNGE - 0.3: return CK(t)[0], True                              # 天井から逆さに、見上げた「こちら」を見る
    if t < READ: return SHIN0 + V((0, 0, 1.45)), False
    if t < READ + 2.0: return REIG + V((0, 0, 1.4)), False
    return (REI_NOW[0] + V((0, 0, 1.4))).lerp(CK(t)[0], 0.4), False          # 顔が見えるよう、少しカメラ寄りを向く（アニメのうそ）

def neck_path(t, base, head, q=None):
    """首の形：付け根→頭。巻きつきは らせん"""
    pts = []
    if COIL <= t < TONG + 0.25:
        c = REIF + V((0, 0, 0)); rad = 0.27 + 0.6 * ramp(t, TONG, 0.25); wr = ramp(t, COIL, 0.5)
        turns = 2.3 * wr
        for i in range(NP):
            u = i / (NP - 1)
            if u < 0.25:                                                     # 付け根からレイへ
                v = u / 0.25; a0 = math.atan2(base.y - c.y, base.x - c.x)
                p0 = base; p1 = V((c.x + rad * math.cos(a0), c.y + rad * math.sin(a0), 0.75))
                pts.append(p0.lerp(p1, v) + V((0, 0, 0.25 * math.sin(math.pi * v))))
            elif u < 0.88:
                v = (u - 0.25) / 0.63; a = math.atan2(base.y - c.y, base.x - c.x) + 2 * math.pi * turns * v
                straight = base.lerp(head, u)
                coil = V((c.x + rad * math.cos(a), c.y + rad * math.sin(a), lerp(0.75, 1.3, v)))
                pts.append(straight.lerp(coil, wr))
            else:
                v = (u - 0.88) / 0.12; pts.append(pts[-1].lerp(head, v) if v < 1 else head)
        pts[-1] = head
        return pts
    # ふつう：S字の曲線（ベジェ）。のびるほど たるむ
    d = (head - base); L = d.length
    up = V((0, 0, 1))
    c1 = base + up * min(0.8, 0.25 + 0.3 * L)
    sag = V((0.25 * math.sin(t * 1.7), 0.25 * math.cos(t * 1.3), 0)) * min(1.0, L / 2)
    under = (q @ V((0, 0, -1))) if q is not None else -d.normalized()
    c2 = head + under * min(0.8, 0.4 * L) + sag * 0.5
    if t >= KO:                                                              # K.O.：くたっと床へ
        k = ramp(t, KO, 0.6); c1 = c1.lerp(base + V((0, 0.3, -1.0)), k); c2 = c2.lerp(V(((base.x + head.x) / 2, (base.y + head.y) / 2, 0.05)), k)
    for i in range(NP):
        u = i / (NP - 1); a = (1 - u) ** 3; b = 3 * (1 - u) ** 2 * u; c = 3 * (1 - u) * u * u; e = u ** 3
        q_ = base * a + c1 * b + c2 * c + head * e; q_.z = min(q_.z, 2.72); pts.append(q_)
    return pts

# ---------------------------------------------------------------- カメラ
cam = W.camera((0, -2, 1.5), (0, 0, 1.4), lens=30, fstop=4.0)
cam.data.dof.use_dof = True
def CK(t):
    """(カメラ位置, 注視点, 焦点距離) をカットごとに"""
    hd = head_pos(t)
    if t < LOOKUP:
        u = ramp(t, 0, LOOKUP); return V((0.35, 0.15, 1.3)).lerp(V((0.45, 0.35, 1.32)), u), V((1.3, 3.0, 1.2)), 30
    if t < MITANE:
        u = ramp(t, LOOKUP, 1.2); return V((0.45, 0.35, 1.32)).lerp(V((0.75, 0.75, 1.25)), u), V((1.3, 3.0, 1.2)).lerp(CEIL_H, u), lerp(30, 24, u)
    if t < LUNGE - 0.3:
        u = ramp(t, MITANE, 1.0); return V((0.95, 1.1, 1.55)).lerp(V((1.0, 1.35, 1.7)), u), CEIL_H + V((0, 0, -0.12)), lerp(30, 40, u)
    if t < READ:
        u = ramp(t, LUNGE - 0.3, 1.0); return V((3.4, 1.6, 1.5)).lerp(V((3.2, 1.9, 1.45)), u), V((1.3, 2.8, 1.5)).lerp(V((1.3, 2.75, 1.42)), u), 28
    if t < NOREAD:
        u = ramp(t, READ, 1.8); return V((1.75, 1.95, 1.5)).lerp(V((1.7, 2.05, 1.48)), u), REIG + V((0, 0, 1.4)), 40
    if t < IRASSHAI:
        return V((0.6, 2.15, 1.5)), SHIN1 + V((0, 0, 1.45)), 40   # レイの頭で新人が隠れないよう横から
    if t < VS:
        u = ramp(t, IRASSHAI, 1.2); return V((3.4, -1.0, 0.8)).lerp(V((3.3, -1.3, 0.9)), u), V((1.6, 1.9, 1.2)).lerp(V((1.4, 1.2, 1.3)), u), 20
    if t < SCAN:
        u = ramp(t, VS, SCAN - VS); return V((3.45, -1.35, 1.0)).lerp(V((3.25, -1.05, 1.15)), u), V((1.33, 0.53, 1.35)), lerp(17, 19, u)
    if t < SCAN + 0.5:
        u = ramp(t, SCAN, 0.5); return V((2.45, 2.1, 1.6)).lerp(V((2.4, 1.95, 1.58)), u), V((0.8, -0.05, 1.22)), 28
    if t < WHIP - 0.6:
        u = ramp(t, SCAN + 0.5, 1.4); return V((1.05, 0.55, 1.3)).lerp(V((1.0, 0.65, 1.32)), u), RKF + V((0, 0.1, 1.24)), 45
    if t < SEAL - 0.35:
        u = ramp(t, WHIP - 0.6, 2.0); return V((3.6, -2.8, 1.3)).lerp(V((3.4, -2.2, 1.0)), u), V((0.6, 0.3, 0.9)).lerp(REIF + V((0, 0, 0.9)), u), 20
    if t < YASUKU:
        u = ramp(t, SEAL - 0.35, 1.2); return V((2.85, 0.05, 1.5)).lerp(V((2.7, 0.15, 1.52)), u), V((1.42, 0.58, 1.48)), 26
    if t < COIL:
        return V((2.05, 1.2, 1.58)), hd + V((0, 0, 0.1)), 36
    if t < SENPAI:
        u = ramp(t, COIL, 0.6); return V((2.8, 0.2, 1.2)).lerp(V((2.7, 0.6, 1.3)), u), REIF + V((0, 0, 1.05)), 26
    if t < SENPAI + 0.9:
        return V((1.35, 2.15, 1.55)), SHIN1 + V((0, 0, 1.5)), 38
    if t < TONG:
        u = ramp(t, SENPAI + 0.9, 0.7); return V((2.6, -0.3, 1.35)).lerp(V((2.45, -0.1, 1.4)), u), REIF + V((-0.1, -0.15, 1.12)), 26
    if t < RUSH:
        u = ramp(t, TONG, RUSH - TONG); return V((3.0, -0.55, 1.3)).lerp(V((2.8, -0.8, 1.5)), u), V((1.4, 0.62, 1.42)), 22
    if t < BAG:
        u = ramp(t, RUSH, 1.2); return V((2.55, 1.75, 1.75)).lerp(V((2.5, 1.6, 1.72)), u), V((0.6, -1.5, 1.65)).lerp(hd, 0.5 * u), 28
    if t < KO + 0.2:
        u = ramp(t, BAG, KO + 0.2 - BAG); return V((3.3, -0.7, 1.3)).lerp(V((3.0, -0.5, 1.35)), u), V((1.45, 0.55, 1.5)), 22
    if t < RECEIPT:
        u = ramp(t, KO + 0.2, 1.4); return V((3.0, -0.5, 1.35)).lerp(V((3.2, -0.9, 1.2)), u), V((1.45, 0.55, 1.5)).lerp(V((1.4, 0.6, 0.8)), u), 22
    if t < POINT:
        u = ramp(t, RECEIPT, 1.6); return V((1.6, 0.6, 1.4)).lerp(V((1.6, 0.85, 1.42)), u), V((1.6, 2.9, 1.25)), 30
    if t < WHO:
        u = ramp(t, POINT, WHO - POINT); return V((2.0, 1.75, 1.3)).lerp(V((1.95, 1.85, 1.3)), u), V((1.62, 2.75, 1.25)), 34
    if t < CHIME:
        u = ramp(t, WHO, CHIME - WHO); return V((1.3, 1.0, 1.85)).lerp(V((1.32, 1.15, 1.82)), u), V((1.3, 3.1, 1.3)), 28   # レジ越しに新人の顔が見える高さ
    u = ramp(t, CHIME, END - CHIME); return V((2.3, 4.0, 1.7)).lerp(V((2.1, 3.7, 1.6)), u), V((1.5, Y0, 1.25)), lerp(30, 34, u)

REI_NOW = [REIF]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
IMPS = [(MITANE + 0.9, 0.7), (GUARD, 1.0), (VS, 0.6), (VS + 0.45, 0.8), (FIGHT + 0.5, 0.9), (SCAN + 0.45, 0.5), (WHIP + 0.15, 0.9), (SEAL + 0.12, 1.0),
        (COIL + 0.3, 0.6)] + [(h, 0.75 if k < 11 else 1.0) for k, h in enumerate(HITS_TONG)] + [(BAG + 0.85, 0.8), (KO, 1.0), (CHIME + 0.6, 0.5)]
def meta(t):
    imp = 0.0
    for a_, g_ in IMPS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.4) * g_)
    dash = 0.0
    for a_ in (LUNGE - 0.2, IRASSHAI + 0.1, WHIP - 0.1, SEAL - 0.3, TONG + 0.1, RUSH + 0.4, BAG + 0.3):
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    white = max(0.6 * max(0.0, 1 - abs(t - KO) / 0.12), 0.4 * max(0.0, 1 - abs(t - SEAL - 0.12) / 0.08))
    red = 0.35 * ramp(t, COIL + 0.3, 0.4) * (1 - ramp(t, TONG, 0.3))
    creep = 0.0
    if LOOKUP + 0.2 <= t < IRASSHAI: creep = 0.45
    if RUSH <= t < BAG + 0.8: creep = 0.35
    g = max(spike(t, LOOKUP + 0.3, 0.5, 0.4), spike(t, MITANE, 0.6, 0.5), spike(t, YASUKU, 0.35, 0.4), spike(t, RUSH, 0.5, 0.5), spike(t, CHIME + 0.5, 0.5, 0.5))
    if talking("roku", t) and t < KO and random.Random(int(t * FPS)).random() < 0.4: g = max(g, 0.3)
    return dict(t=t, kind="", edit=0.0, pov=False, dash=dash, impact=imp, white=min(1.0, white), red=red, creep=creep, glitch=g, crack=0.0)

def place(t):
    jr = random.Random(int(t * FPS) * 7 + 3)
    # ---- レイ
    p, d, pose = rei_pos(t); REI_NOW[0] = p
    for pn, (r_, tx_) in REI.items():
        on = pn == pose; show(r_, on)
        if not on: continue
        face_dir(r_, p, d)
        lean = 0.0
        if pose in ("stance", "tongA", "tongB", "slap"): lean = 0.12
        if pose == "hold" and COIL <= t < TONG: lean = -0.05
        r_.rotation_euler.x = lean
        if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
        elif COIL <= t < TONG: e = "shockc" if t < SENPAI + 0.9 else "cold"
        elif blink(t, 3): e = "blink"
        else: e = "cold"
        if t >= WHO + 1.5 and not talking("rei", t): e = "cold"
        T.set_expr(tx_, "toki", e)
    # 手に持つ道具
    rr_, _ = REI[pose]; M_ = rr_.matrix_world
    bpy.context.view_layer.update(); M_ = rr_.matrix_world
    hand = {"guard": V((0.0, 0.42, 1.34)), "scan": V((-0.12, 0.52, 1.27)), "slap": V((-0.1, 0.5, 1.52)), "tongA": V((-0.08, 0.52, 1.28)),
            "tongB": V((0.12, 0.44, 1.32)), "bag": V((0, 0.3, 1.75)), "hold": V((0, 0.3, 1.1))}.get(pose)
    tray.hide_render = not (LUNGE - 0.2 <= t < READ)
    if not tray.hide_render: tray.location = M_ @ V((0.0, 0.42, 1.34)); tray.rotation_euler = (math.pi / 2, 0, rr_.rotation_euler.z)
    scanner.hide_render = not (SCAN <= t < WHIP - 0.6)
    for c in scanner.children: c.hide_render = scanner.hide_render
    if not scanner.hide_render:
        scanner.location = M_ @ V((-0.12, 0.55, 1.28)); scanner.rotation_euler = (0, 0, rr_.rotation_euler.z)
    lz = SCAN + 0.25 <= t < SCAN + 1.1 and not scanner.hide_render
    laser.hide_render = laser2.hide_render = not lz
    if lz:
        a_ = scanner.location + (M_.to_3x3() @ V((0, 0.08, 0))); b_ = BAR.matrix_world.translation
        mid = (a_ + b_) / 2; dv = b_ - a_
        laser.location = mid; laser.rotation_mode = "QUATERNION"; laser.rotation_quaternion = dv.to_track_quat("Z", "Y"); laser.scale = (1, 1, dv.length)
        laser2.location = b_ + V((0, 0.005, 0)); laser2.rotation_euler = (0, 0, 0); laser2.scale = (1, 0.14, 0.5 + 0.5 * math.sin(t * 40))
    TONGS.hide_render = True
    for c in TONGS.children: c.hide_render = not (TONG <= t < RUSH)
    if TONG <= t < RUSH and hand is not None:
        TONGS.location = M_ @ (hand if pose in ("tongA", "tongB") else V((-0.12, 0.34, 1.18))); TONGS.rotation_euler = (0.2, 0, rr_.rotation_euler.z)
        for k, c in enumerate(TONGS.children):
            snap = any(0 <= t - h < 0.06 for h in HITS_TONG)
            c.location.x = (0.004 if snap else 0.02) * (-1 if k == 0 else 1)
    # ---- 新人
    sr, stx = SHIN
    sp = SHIN0 if t < GUARD else SHIN0.lerp(SHIN1, ramp(t, GUARD, 0.25))
    if t >= RECEIPT: sp = V((1.0, 3.1, 0)) if t < WHO else V((0.95, 3.05, 0))
    face_dir(sr, sp, V((0, -1, 0)) if t < READ or t >= RECEIPT else V((0.3, -1, 0)).normalized())
    if t >= WHO: face_dir(sr, sp, V((0.6, -0.4, 0)).normalized())
    sr.rotation_euler.x = -0.12 if GUARD <= t < READ else 0.0
    show(sr, not (VS <= t < SENPAI) or t >= SENPAI)
    if talking("shin", t): e = "shock" if mouth("shin", t) else ("talk" if t < LOOKUP else "shockc")
    elif LOOKUP <= t < RECEIPT: e = "shock"
    elif blink(t, 5): e = "blink"
    else: e = "base" if t < LOOKUP else "smile"
    if WHO <= t and not talking("shin", t): e = "shockc"
    T.set_expr(stx, "yota", e)
    # ---- ろくろ首
    rp = rk_root(t); face_dir(RK, rp, V((0, 1, 0)) if t < READ else V((REIF.x - rp.x, REIF.y - rp.y, 0)).normalized())
    body_on = t < RECEIPT
    show(RK, body_on)
    if t >= KO + 0.3:                                    # K.O.：コートごと、くしゃっと崩れる
        k_ = ramp(t, KO + 0.3, 0.5); RK.scale = (1 + 0.3 * k_, 1 + 0.3 * k_, max(0.08, 1 - k_))
    else: RK.scale = (1, 1, 1)
    hd = head_pos(t)
    tgt, upside = head_look(t, cam.location)
    fwd = (tgt - hd).normalized()
    q = fwd.to_track_quat("Y", "Z")
    if upside: q = q @ Quaternion(V((0, 1, 0)), math.pi)
    if t < LOOKUP + 0.6: q = q @ Quaternion(V((0, 1, 0)), 0.15 * math.sin(t * 1.5))
    if SEAL + 0.1 <= t < SEAL + 0.5: q = q @ Quaternion(V((1, 0, 0)), 0.5 * (1 - (t - SEAL - 0.1) / 0.4))
    if TONG <= t < HITS_END:
        for h in HITS_TONG:
            if 0 <= t - h < 0.12: q = q @ Quaternion(V((0, 0, 1)), 0.35 * (1 if HITS_TONG.index(h) % 2 else -1))
    if t >= KO: q = q @ Quaternion(V((1, 0, 0)), -1.2 * ramp(t, KO, 0.5))
    sc_h = 1.0
    if RUSH + 0.3 <= t < KO: sc_h = 1.0 + 0.6 * ramp(t, RUSH + 0.3, 0.6)
    HEAD.location = hd - (q @ V((0, 0, 0)))
    HEAD.rotation_quaternion = q; HEAD.scale = (sc_h,) * 3
    head_vis = body_on or t < RECEIPT
    for o in HEAD.children_recursive:
        if o.type == "MESH": o.hide_render = not body_on
    # 顔
    if talking("roku", t): e = "creeptalk" if mouth("roku", t) else "creep"
    elif t < LOOKUP + 0.4: e = "smile"
    elif MITANE <= t < KO: e = "creep" if (t >= RUSH or t < IRASSHAI or SEAL <= t < COIL + 0.6) else "smile"
    else: e = "smile"
    T.set_expr(RKTX, "mina", e)
    STK.hide_render = not (SEAL + 0.12 <= t < RECEIPT)
    # 首
    base = RK.matrix_world @ V((0, 0, 1.31)) if body_on else rp + V((0, 0, 1.31))
    bpy.context.view_layer.update(); base = RK.matrix_world @ V((0, 0, 1.31))
    neck_end = HEAD.matrix_world @ V((0, 0, 0.0))
    pts = neck_path(t, base, neck_end, q)
    for i, pt in enumerate(pts): spl.points[i].co = (pt.x, pt.y, pt.z, 1)
    NECK.hide_render = not body_on
    ncu.bevel_depth = 0.03 * (1.25 if RUSH <= t < KO else 1.0)
    # ---- レジ袋
    if BAG <= t:
        BAG_O.hide_render = False
        for c in BAG_O.children: c.hide_render = False
        if t < RECEIPT:
            u = ramp(t, BAG + 0.1, 0.65)
            start = M_ @ V((0, 0.35, 1.9)); endp = hd + V((0, 0, 0.16))
            BAG_O.location = start.lerp(endp, u) + V((0, 0, 0.4 * math.sin(math.pi * u)))
            s_ = lerp(0.25, 0.62, u); cinch = ramp(t, BAG + 0.9, 0.2)
            BAG_O.scale = (s_ * (1 - 0.15 * cinch), s_ * (1 - 0.15 * cinch), s_ * 1.15)
            BAG_O.rotation_quaternion = Quaternion(V((1, 0, 0)), math.pi) @ Quaternion(V((0, 0, 1)), 0.5 * u)
            if t >= KO: BAG_O.location = hd + V((0, 0, 0.16))
        else:
            BAG_O.location = V((1.65, 2.55, 1.0 + 0.16)); BAG_O.rotation_quaternion = Quaternion(V((0, 0, 1)), 0.3)
            wig = 0.0
            if 33.0 <= t < 33.8: wig = math.sin(t * 40) * 0.12
            if POINT + 2.0 <= t < POINT + 2.5: wig = math.sin(t * 30) * 0.08
            BAG_O.rotation_quaternion = Quaternion(V((0, 0, 1)), 0.3) @ Quaternion(V((1, 0, 0)), wig)
            BAG_O.scale = (0.17, 0.17, 0.2)
    else:
        BAG_O.hide_render = True
        for c in BAG_O.children: c.hide_render = True
    # 袋の中の頭（レシート以降は袋の中にうっすら）
    fly(t)
    # ---- 自動ドアと次の客
    op = ramp(t, CHIME, 0.6)
    for o, p0, dd in DOORS: o.location = p0 + V((dd * 0.85 * op, 0, 1.15))
    NEXT.hide_render = t < CHIME - 0.2
    for c in NEXT.children: c.hide_render = t < CHIME - 0.2
    NEXT.location = V((1.5, Y0 - 1.1 + 0.4 * ramp(t, CHIME + 0.5, 1.5), 0))
    door_l.energy = 300 * ramp(t, CHIME - 0.2, 0.4)
    # ---- 光：見上げたら蛍光灯がちらつく。戦いは色光
    flick = 1.0
    if (LOOKUP + 0.2 <= t < IRASSHAI or RUSH <= t < BAG + 0.6 or CHIME + 0.3 <= t) and jr.random() < 0.22: flick = 0.25
    dim = 1.0 - 0.35 * ramp(t, LOOKUP, 0.5) * (1 - ramp(t, IRASSHAI, 0.5)) - 0.2 * ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.5, 0.8)) - 0.3 * ramp(t, CHIME, 0.5)
    for l in LIGHTS: l.energy = 150 * dim * flick
    tube.node_tree.nodes["Emission"].inputs[1].default_value = 4.0 * dim * flick
    fight = ramp(t, VS, 0.3) * (1 - ramp(t, KO + 0.3, 0.6))
    MAG.energy = 900 * fight; GRN.energy = 600 * fight
    hp_ = head_pos(t)
    MAGO.location = rp + V((-1.2, -1.5, 2.6)); W.aim(MAGO, hp_)
    GRNO.location = REIF + V((1.6, 1.0, 2.4)); W.aim(GRNO, REIF + V((0, 0, 1.1)))
    # ---- カメラ
    camp, look, lens = CK(t)
    sway = V((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    im = meta(t)["impact"]
    shake = V((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * 0.04 * im
    cam.location = camp + sway + shake; W.aim(cam, look); cam.data.lens = lens
    cam.data.dof.focus_distance = max(0.3, (look - cam.location).length); cam.data.dof.aperture_fstop = 4.0

frames = [f for f in (TEST or range(0, N)) if f < N]
t0 = time.time()
for f in frames:
    p = os.path.join(OUT, "%04d.png" % (f + 1))
    t = f / FPS
    if not TEST and f % 2 == 1:                     # 2コマ打ち：前のコマを複製（メタだけ毎コマ）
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
