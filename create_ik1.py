"""
create_ik1.py ― 『異形狩り ―影ナシ―』第1話「影のない生徒」（主観・CG＋輪郭線・夕方の教室→バトル→どんでん返し）
  python create_ik1.py [--samples 12] [--thr 0.06] [--res 0.667] [--start 0] [--end N] [--test 24,100,...]
  影のトリック：異形（ミサキ・化け物）と、主観のナギ（手・刀・足）は visible_shadow=False（影が落ちない）
"""
import os, sys, math, json, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
from ik1_timing import *
import gk_monster as GM

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "14")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.75"))
START = int(arg("--start", "0")); STOP = int(arg("--end", str(N)))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_IK1" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.3
LINES = json.load(open(os.path.join(HERE, "ik1_lines.json"), encoding="utf-8"))
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def noshadow(objs_):
    for o in objs_:
        if o.type in ("MESH", "CURVE"): o.visible_shadow = False

# ---------------------------------------------------------------- 教室（夕方。影が長く伸びる）
random.seed(5)
room = W.classroom(sun_elev=30.0, sun_az=-30.0, haze=0.003, sun_str=12.0, fill=8)
D = room["D"]
kl = bpy.data.lights.new("facefill", "AREA"); kl.size = 2.5; kl.energy = 70; kl.color = (1.0, 0.9, 0.8)
ko = bpy.data.objects.new("facefill", kl); bpy.context.collection.objects.link(ko); ko.location = (0.6, -3.2, 2.2); W.aim(ko, (0, 1.5, 1.3))
ko.data.use_shadow = True
# 窓から差しこむ夕日のビーム（床に、くっきり長い影を落とす）
bm = bpy.data.lights.new("beam", "SPOT"); bm.energy = 2600; bm.color = (1.0, 0.62, 0.36); bm.spot_size = math.radians(85); bm.spot_blend = 0.4
bm.shadow_soft_size = 0.06
BMO = bpy.data.objects.new("beam", bm); bpy.context.collection.objects.link(BMO); BMO.location = (-0.5, 4.0, 2.8); W.aim(BMO, (1.0, -4.0, 0.7))
sc.render.use_freestyle = True
try: sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.3 * RS / 0.75
except Exception: pass
try:
    fs_ = bpy.context.view_layer.freestyle_settings; ls_ = fs_.linesets[0] if fs_.linesets else fs_.linesets.new("ls")
    ls_.select_by_visibility = True; ls_.select_silhouette = True; ls_.select_border = False; ls_.select_crease = False
    if ls_.linestyle is None: ls_.linestyle = bpy.data.linestyles.new("ls")
    ls_.linestyle.color = (0.05, 0.035, 0.03); ls_.linestyle.thickness = 1.5
except Exception as ex: print("freestyle", ex)

# 前の扉（開いている）と白い廊下：最後にクラスメイトが逃げこむ
wi = bpy.data.objects.get("wall_in")
if wi: bpy.data.objects.remove(wi, do_unlink=True)
DY0, DY1, DZ = 2.45, 3.35, 2.0
wm = W.mat("wall2", (0.78, 0.76, 0.7), 0.85)
W.box("wall_in_a", (4.05, (-D / 2 + DY0) / 2, 1.5), (0.1, DY0 + D / 2, 3.0), wm)
W.box("wall_in_b", (4.05, (DY1 + D / 2) / 2, 1.5), (0.1, D / 2 - DY1, 3.0), wm)
W.box("wall_in_c", (4.05, (DY0 + DY1) / 2, (DZ + 3.0) / 2), (0.1, DY1 - DY0, 3.0 - DZ), wm)
W.box("door_frame", (3.99, (DY0 + DY1) / 2, DZ + 0.03), (0.06, DY1 - DY0 + 0.08, 0.06), W.mat("dframe", (0.45, 0.46, 0.48), 0.4, 0.6))
door = W.box("door", (3.96, (DY0 + DY1) / 2 + 0.86, DZ / 2), (0.05, DY1 - DY0, DZ), W.mat("doorm", (0.22, 0.15, 0.09), 0.7))
hm = bpy.data.materials.new("hallglow"); hm.use_nodes = True; hb = hm.node_tree.nodes["Principled BSDF"]
hb.inputs["Base Color"].default_value = (1, 1, 1, 1); hb.inputs["Emission Color"].default_value = (0.92, 0.95, 1.0, 1); hb.inputs["Emission Strength"].default_value = 3.0
W.box("hall", (6.8, 4.5, 1.5), (0.1, 9.0, 3.2), hm)
W.box("hallfloor", (5.45, 4.5, -0.01), (2.7, 9.0, 0.02), W.mat("hallfl", (0.62, 0.62, 0.6), 0.5))

# 机の上：筆箱とノート（夕日で長い影が落ちる。ナギの手と刀には落ちない＝冒頭の伏線）
DESK0 = min((o for o in bpy.data.objects if o.name.startswith("desk") and o.type == "EMPTY" and o.parent is None),
            key=lambda o: (o.location.x + 0.1) ** 2 + (o.location.y - 0.1) ** 2)
DTOP = 0.7325
def on_desk(dx, dy, dz=0.0): return DESK0.matrix_world @ Vector((dx, dy, DTOP + dz))
bpy.context.view_layer.update()
W.box("pencase", tuple(on_desk(-0.18, -0.08, 0.025)), (0.2, 0.06, 0.05), W.mat("pencase", (0.55, 0.08, 0.1), 0.5), bevel=0.01)
W.box("note", tuple(on_desk(0.14, -0.05, 0.004)), (0.18, 0.25, 0.008), W.mat("note", (0.85, 0.88, 0.95), 0.6))
W.cyl("pen", tuple(on_desk(-0.05, -0.15, 0.006)), 0.005, 0.15, W.mat("pen", (0.1, 0.2, 0.6), 0.4), rot=(0, math.pi / 2, 0.3))

# ---------------------------------------------------------------- 生徒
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
def face_to(o, p, tgt):
    o.location = (p[0], p[1], 0); d = Vector((tgt[0] - p[0], tgt[1] - p[1], 0)).normalized()
    o.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
def objs(r_): return [r_] + list(r_.children_recursive)
def show(r_, on):
    for o in objs(r_):
        if o.type == "MESH": o.hide_render = not on
C = {}
def add_girl(nm, face, hair, ponytail, seed=3):
    r_, tx_ = T.girl(nm, (0, 0, 0), hair=hair, face=face, ponytail=ponytail)
    pbr(r_, {}); H.upgrade(r_, nm, [m for o in r_.children if o.name.startswith(nm + "_hair") for m in o.data.materials][0], seed=seed)
    return r_, tx_
def add_boy(nm, face, hair):
    r_, tx_ = T.boy(nm, (0, 0, 0), hair=hair, face=face); pbr(r_, {}); return r_, tx_
C["misaki"] = add_girl("misaki", "mio", (0.3, 0.18, 0.12), False, seed=21)
C["aoi"] = add_girl("aoi", "sae", (0.08, 0.06, 0.07), True, seed=22)
C["riko"] = add_girl("riko", "mei", (0.45, 0.28, 0.16), True, seed=23)
C["souta"] = add_boy("souta", "yota", (0.12, 0.09, 0.07))
C["haru"] = add_boy("haru", "yota", (0.5, 0.34, 0.24))
FACE = {"misaki": "mio", "aoi": "sae", "riko": "mei", "souta": "yota", "haru": "yota"}
# ミサキ（異形）には影がない
noshadow(objs(C["misaki"][0]))
# ミサキの首：頭まわりを首の支点につけかえる（180度回すため）
bpy.context.view_layer.update()
MR = C["misaki"][0]
NECK = bpy.data.objects.new("misaki_neckpiv", None); bpy.context.collection.objects.link(NECK); NECK.parent = MR; NECK.location = (0, 0, 1.31)
bpy.context.view_layer.update()
for o in list(MR.children):
    if o is NECK or o.type not in ("MESH", "EMPTY", "CURVE"): continue
    if o.type == "MESH":
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; cz = sum(v.z for v in bb) / 8
    else: cz = o.matrix_world.translation.z
    if cz > 1.34 or "_face" in o.name or "_hair" in o.name:
        mw = o.matrix_world.copy(); o.parent = NECK; o.matrix_world = mw
# 立ち位置（3秒クイズ）と、最後に扉の前で固まる位置
MIS_P = Vector((1.72, -3.25, 0))
POS = {"aoi": (Vector((-0.3, -3.45, 0)), 8), "riko": (Vector((0.7, -3.2, 0)), -10), "souta": (Vector((-1.3, -3.2, 0)), 15), "haru": (Vector((2.8, -3.4, 0)), -20)}
DOOR = {"aoi": Vector((2.55, -3.75, 0)), "riko": Vector((3.25, -3.35, 0)), "souta": Vector((1.95, -4.05, 0)), "haru": Vector((3.45, -4.1, 0))}

# ---------------------------------------------------------------- 異形（青白い）と胸の黒い球（盗んだ影）
MON = GM.Monster(seed=29, palette="pale")
noshadow(MON.all + [e[0] for e in MON.embers])
ml = bpy.data.lights.new("monglow", "AREA"); ml.size = 1.2; ml.energy = 0; ml.color = (0.6, 0.3, 1.0)
MLO = bpy.data.objects.new("monglow", ml); bpy.context.collection.objects.link(MLO)
rim = bpy.data.lights.new("monrim", "SPOT"); rim.energy = 0; rim.color = (0.7, 0.2, 1.0); rim.spot_size = 1.3
RIMO = bpy.data.objects.new("monrim", rim); bpy.context.collection.objects.link(RIMO)
orbm = bpy.data.materials.new("orb"); orbm.use_nodes = True; _on = orbm.node_tree.nodes; _on.clear()
_oe = _on.new("ShaderNodeEmission"); _oe.inputs[0].default_value = (0.0, 0.0, 0.0, 1); _oe.inputs[1].default_value = 0.0
_oo = _on.new("ShaderNodeOutputMaterial"); orbm.node_tree.links.new(_oe.outputs[0], _oo.inputs[0])   # 光を返さない真っ黒（盗んだ影）
if True:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.11, location=(0, 0.45, 1.78)); ORB = bpy.context.object; ORB.name = "orb"
    ORB.data.materials.append(orbm); bpy.ops.object.shade_smooth()
ORB.parent = MON.root; ORB.visible_shadow = False
MON.core_light.volume_factor = 0.0; ml.volume_factor = 0.0   # 胸の光で霧が光ってコアが紫にかすまないように
halo = W.mat("orbhalo", (0.2, 0.0, 0.4), 0.3, emit=(0.55, 0.1, 1.0), estr=6.0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.008, location=(0, 0.47, 1.78), rotation=(math.pi / 2, 0, 0)); HALO = bpy.context.object
HALO.name = "orbhalo"; HALO.data.materials.append(halo); HALO.parent = MON.root; HALO.visible_shadow = False
DISSOLVE = {o.name: random.Random(hash(o.name) % 999).uniform(0.0, 1.6) for o in MON.all if o.type == "MESH"}
# 黒い煙（崩れるとき）
smokem = W.mat("smoke", (0.01, 0.0, 0.015), 0.9)
SMOKE = []
rs_ = random.Random(4)
for k in range(40):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, 0)); s_ = bpy.context.object; s_.name = "smoke"
    s_.data.materials.append(smokem); s_.visible_shadow = False; bpy.ops.object.shade_smooth()
    SMOKE.append((s_, Vector((rs_.uniform(-0.4, 0.4), rs_.uniform(-0.3, 0.3), rs_.uniform(0.3, 2.6))), rs_.uniform(0.6, 1.4), rs_.uniform(0, 1)))
# 飛ばされる机
DESKS = []
for tgt, v, w in (((1.15, -1.05), Vector((1.0, 3.2, 3.6)), Vector((6.0, -2.0, 3.0))), ((-0.1, -1.05), Vector((-3.4, 2.0, 2.6)), Vector((-3.0, 5.0, 2.0))),
                  ((1.15, 0.1), Vector((2.5, 2.0, 3.0)), Vector((4.0, 2.5, -5.0)))):
    best = min((o for o in bpy.data.objects if o.name.startswith("desk") and o.type == "EMPTY" and o.parent is None),
               key=lambda o: (o.location.x - tgt[0]) ** 2 + (o.location.y - tgt[1]) ** 2)
    DESKS.append((best, best.location.copy(), best.rotation_euler.copy(), v, w))
def desk_fly(t, t0):
    for o, p0, r0, v, w in DESKS:
        u = max(0.0, t - t0)
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 0.75)
        p = p0 + v * u2 + Vector((0, 0, -4.9 * u2 * u2))
        p.z = max(p.z, 0.0); p.x = min(max(p.x, -3.6), 3.6); p.y = min(max(p.y, -4.1), 4.1)
        o.location = p; o.rotation_euler = Euler((r0.x + w.x * u2, r0.y + w.y * u2, r0.z + w.z * u2))

# ---------------------------------------------------------------- カメラと、主観の腕・刀・足（どれも影が落ちない）
C0 = Vector((1.12, -2.98, 1.52))
cam = W.camera(tuple(C0), (1.72, -2.6, 1.42), lens=40, fstop=2.8)
cam.data.dof.use_dof = True
sleeve = W.mat("mysleeve", (0.05, 0.055, 0.1), 0.95, spec=0.2)
skin = W.mat("myskin", (0.85, 0.62, 0.5), 0.5, sss=0.25)
HAND = bpy.data.objects.new("myhand", None); bpy.context.collection.objects.link(HAND); HAND.parent = cam; HAND.rotation_mode = "QUATERNION"
ARM = W.cyl("myarm", (0, 0, 0.3), 0.034, 0.6, sleeve); ARM.parent = HAND
FIST = W.box("myfist", (0, 0, -0.02), (0.07, 0.06, 0.09), skin, bevel=0.02, parent=HAND)
FIST_L = bpy.data.objects["myfist"] if FIST is None else FIST
bladem = W.mat("blade", (0.85, 0.9, 1.0), 0.1, emit=(0.6, 0.8, 1.0), estr=0.0)
BLADE_O = W.box("blade", (0, 0, 0), (0.02, 0.06, 0.7), bladem, bevel=0.006, parent=HAND)
W.box("tsuba", (0, 0, -0.085), (0.075, 0.085, 0.012), W.mat("tsuba", (0.15, 0.13, 0.1), 0.3, 0.9), bevel=0.004, parent=HAND)
W.box("tsuka", (0, 0, 0.05), (0.03, 0.036, 0.24), W.mat("tsuka", (0.03, 0.02, 0.05), 0.7), bevel=0.006, parent=HAND)
SHEATH = W.box("saya", (0, 0, -0.47), (0.03, 0.05, 0.76), W.mat("saya", (0.012, 0.01, 0.012), 0.25, spec=0.6), bevel=0.01, parent=HAND)
bl_light = bpy.data.lights.new("bladelight", "POINT"); bl_light.energy = 0; bl_light.color = (0.6, 0.8, 1.0)
BLL = bpy.data.objects.new("bladelight", bl_light); bpy.context.collection.objects.link(BLL); BLL.parent = HAND; BLL.location = (0, 0, -0.4)
# 手の甲に開く目（どんでん返し）
eyew = W.mat("heyew", (0.72, 0.5, 0.42), 0.15, emit=(0.6, 0.25, 0.2), estr=0.12)
HEYE = []
for k, (dx, dz, r) in enumerate(((0.0, -0.025, 0.03), (0.026, 0.02, 0.015))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r, location=(dx, 0.025, dz)); b_ = bpy.context.object; b_.name = "heye"
    b_.data.materials.append(eyew); b_.parent = HAND; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r * 0.62, location=(0, 0, 0)); ir_ = bpy.context.object; ir_.name = "heyei"
    ir_.scale = (1, 1, 0.35); ir_.data.materials.append(MON.iris); ir_.parent = b_
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=r * 0.25, location=(0, 0, 0)); pu_ = bpy.context.object; pu_.name = "heyep"
    pu_.scale = (0.4, 1, 0.45); pu_.data.materials.append(MON.pupil); pu_.parent = b_
    HEYE.append((b_, ir_, pu_, r))
# 足（最後に見下ろす）
LEGS = bpy.data.objects.new("mylegs", None); bpy.context.collection.objects.link(LEGS)
skirtm = W.mat("myskirt", (0.035, 0.04, 0.09), 0.85); sockm = W.mat("mysock", (0.02, 0.02, 0.04), 0.85); shoem = W.mat("myshoe", (0.05, 0.03, 0.02), 0.4)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.3, radius2=0.18, depth=0.36, location=(0, 0, 0.78)); sk_ = bpy.context.object; sk_.name = "myskirt"
sk_.data.materials.append(skirtm); sk_.parent = LEGS
for s in (-1, 1):
    W.cyl("myleg", (0.09 * s, 0, 0.45), 0.05, 0.5, skin).parent = LEGS
    W.cyl("mysock", (0.09 * s, 0, 0.2), 0.054, 0.36, sockm).parent = LEGS
    W.box("myshoe", (0.09 * s, 0.04, 0.035), (0.09, 0.24, 0.07), shoem, bevel=0.02).parent = LEGS
MY = [ARM] + list(HAND.children_recursive) + list(LEGS.children_recursive)
noshadow(MY)
def arm_show(on, blade, sheath):
    for o in HAND.children:
        if o.type == "MESH": o.hide_render = not on
    BLADE_O.hide_render = not (on and blade > 0.01); SHEATH.hide_render = not (on and sheath)
def legs_show(on):
    for o in LEGS.children: o.hide_render = not on

H_LOW = ((0.86, 0.06, 0.55), (0.0, 0.6, -1.0))
H_RAISE = ((0.7, 0.18, 0.55), (-0.1, 0.45, -0.9))
H_SL_A = ((0.78, 0.35, 0.55), (-0.35, 0.5, -0.8))
H_SL_B = ((0.3, 0.25, 0.55), (0.35, -0.3, -0.9))
H_THRUST = ((0.58, 0.25, 0.6), (-0.05, 0.2, -1.0))
H_READY = ((0.9, 0.1, 0.55), (0.3, 0.75, -0.6))
H_HIP = ((0.93, 0.02, 0.5), (0.3, 0.35, -1.0))            # 右下に刀を下げた手
H_LOOK = ((0.5, 0.42, 0.4), (0.15, 0.95, -0.35))            # 手を顔の前に上げて見る（手の甲がこちら）
def view_to_local(v, lens):
    cam.data.lens = lens
    fr = cam.data.view_frame(scene=sc); xs = [p.x for p in fr]; ys = [p.y for p in fr]; zc = -fr[0].z
    d = v[2]; x = min(xs) + (max(xs) - min(xs)) * v[0]; y = min(ys) + (max(ys) - min(ys)) * v[1]
    return Vector((x * d / zc, y * d / zc, -d))
def lerp_pose(a, b, u):
    u = ease(u); return (tuple(x + (y - x) * u for x, y in zip(a[0], b[0])), Vector(a[1]).normalized().lerp(Vector(b[1]).normalized(), u))
def hand_pose(t):
    """None＝見えない、"desk"＝机の上に置いた手（ワールド固定）、それ以外は画面上の位置と向き"""
    if t < QUIZ: return "desk"
    if t < TURN: return None
    if t < BATTLE: return lerp_pose(H_HIP, H_HIP, 0)
    if t < BLADE + 0.3: return lerp_pose(H_HIP, H_RAISE, (t - BATTLE) / 0.6)
    seq = list(SLASH)
    if t < seq[0] - 0.25: return lerp_pose(H_RAISE, H_SL_A, (t - BLADE - 0.3) / 0.5)
    for k, s_ in enumerate(seq):
        a_, b_ = (H_SL_A, H_SL_B) if k % 2 == 0 else (H_SL_B, H_SL_A)
        if s_ - 0.25 <= t < s_ + 0.12: return lerp_pose(a_, b_, (t - (s_ - 0.25)) / 0.37)
        nx = seq[k + 1] if k + 1 < len(seq) else CORE
        if s_ + 0.12 <= t < nx - 0.25:
            if k == 1 and ATK2 - 0.6 <= t < ATK2 + 0.6: return lerp_pose(b_, H_RAISE, (t - (ATK2 - 0.6)) / 0.4)
            if k == 1 and t >= ATK2 + 0.6: return lerp_pose(H_RAISE, b_, (t - ATK2 - 0.6) / 0.4)
            return lerp_pose(b_, b_, 0)
    last = H_SL_B if len(seq) % 2 == 1 else H_SL_A
    if t < FINAL - 0.4: return lerp_pose(last, H_READY, (t - seq[-1] - 0.12) / 0.8)
    if t < FINAL + 0.25: return lerp_pose(H_READY, H_THRUST, (t - (FINAL - 0.4)) / 0.4)
    if t < BURN + 1.2: return lerp_pose(H_THRUST, H_THRUST, 0)
    if t < VEIN: return lerp_pose(H_THRUST, H_HIP, (t - BURN - 1.2) / 0.8)
    if t < BLACK: return lerp_pose(H_HIP, H_LOOK, (t - VEIN) / 0.6)
    return None
# 机の上の手（冒頭）：刀を机に寝かせて、柄を握っている
DESK_HAND_P = on_desk(0.0, 0.12, 0.05)
DESK_HAND_D = (DESK0.matrix_world.to_3x3() @ Vector((0.45, -0.89, 0.0))).normalized()

MON0 = MIS_P.copy(); MON1 = Vector((1.2, -1.5, 0)); MON3 = Vector((0.15, -1.45, 0))
def mon_root(t):
    if t < GROWN: return MON0
    if t < ATK1 - 0.3: return MON0.lerp(MON1, ease((t - GROWN) / 1.4))
    if t < SLASH[0] - 0.3: return MON1.lerp(MON3, ease((t - ATK1 - 0.2) / 0.9))
    if ATK2 - 0.3 <= t < ATK2 + 0.9:
        lunge = MON3 + Vector((0.15, -0.55, 0))
        return MON3.lerp(lunge, ease((t - (ATK2 - 0.3)) / 0.3)) if t < ATK2 + 0.3 else lunge.lerp(MON3, ease((t - ATK2 - 0.3) / 0.6))
    return MON3
CAMP = {
    "open": Vector((0.05, 1.25, 1.5)), "quiz": Vector((0.85, 1.9, 2.95)), "c0": Vector((0.95, -2.7, 1.5)),
    "back": Vector((0.2, -3.95, 1.45)), "duck": Vector((-0.75, -3.7, 0.95)), "low": Vector((-0.7, -3.75, 1.0)),
    "s1": Vector((0.75, -2.75, 1.6)), "s2": Vector((0.45, -2.55, 1.55)), "s3": Vector((0.25, -2.6, 1.65)), "core": Vector((0.35, -3.05, 1.6)),
    "thrust": Vector((0.18, -2.15, 1.72)), "watch": Vector((0.55, -3.25, 1.45)), "end": Vector((0.6, -1.9, 1.52)),
}
def MH(t, z=2.5): r = mon_root(t); return Vector((r.x, r.y, z))
L_OPEN = Vector((0.55, -3.3, 0.35)); L_QUIZ = Vector((0.8, -3.0, 0.55)); L_MISF = MIS_P + Vector((0.5, 0.25, 0.25))
L_MISH = MIS_P + Vector((0, 0, 1.4))
L_DOOR = Vector((2.8, -3.85, 1.15)); L_FEET = Vector((1.0, -2.55, 0.0))
KEYS = [(0.0, "open", lambda t: L_OPEN, 23), (QUIZ - 0.03, "open", lambda t: L_OPEN + Vector((0, 0, -0.08)), 25),
        (QUIZ - 0.01, "quiz", lambda t: L_QUIZ, 16), (ANSWER, "quiz", lambda t: L_QUIZ, 17), (ANSWER + 0.35, "quiz", lambda t: L_MISF, 34),
        (TURN - 0.06, "quiz", lambda t: L_MISF, 38),
        (TURN - 0.04, "c0", lambda t: L_MISH, 34), (GROW, "c0", lambda t: L_MISH + Vector((0, 0, 0.15)), 32),
        (GROWN, "c0", lambda t: MH(t, 2.55), 22), (GROWN + 0.35, "back", lambda t: MH(t, 2.35), 26), (BATTLE, "back", lambda t: MH(t, 2.2), 30),
        (ATK1 - 0.1, "back", lambda t: MH(t, 2.1), 30), (ATK1 + 0.25, "duck", lambda t: MH(t, 1.5), 24),
        (SLASH[0] - 0.2, "s1", lambda t: MH(t, 2.0), 26), (SLASH[1] - 0.2, "s2", lambda t: MH(t, 2.2), 24),
        (NAKAMA, "s2", lambda t: MH(t, 2.62), 34), (ATK2 - 0.2, "s2", lambda t: MH(t, 2.5), 32), (ATK2 + 0.3, "back", lambda t: MH(t, 2.1), 26),
        (SLASH[2] - 0.2, "s3", lambda t: MH(t, 2.0), 24), (SLASH[3] - 0.2, "s1", lambda t: MH(t, 2.1), 24),
        (CORE - 0.3, "core", lambda t: MH(t, 1.9), 30), (CORE + 0.4, "core", lambda t: MH(t, 1.8), 45), (FINAL - 0.4, "core", lambda t: MH(t, 1.8), 50),
        (FINAL + 0.1, "thrust", lambda t: MH(t, 1.78), 30), (BURN, "thrust", lambda t: MH(t, 1.8), 30), (BURN + 1.0, "watch", lambda t: MH(t, 1.9), 30),
        (QUIET + 0.5, "end", lambda t: MH(t, 1.5), 34), (STARE - 0.2, "end", lambda t: L_DOOR, 46), (LOOKDOWN - 0.15, "end", lambda t: L_DOOR, 54),
        (LOOKDOWN + 0.3, "end", lambda t: L_FEET, 24), (VEIN - 0.05, "end", lambda t: L_FEET + Vector((0, 0.05, 0)), 24),
        (VEIN + 0.6, "end", lambda t: L_FEET + Vector((0.1, 0.5, 0.9)), 30), (END + 1, "end", lambda t: L_FEET + Vector((0.1, 0.5, 0.9)), 30)]
def camera(t):
    for (a, pa, la, na), (b, pb, lb, nb) in zip(KEYS, KEYS[1:]):
        if a <= t <= b:
            u = ease((t - a) / (b - a)); return CAMP[pa].lerp(CAMP[pb], u), la(t).lerp(lb(t), u), na + (nb - na) * u
    return CAMP[KEYS[-1][1]], KEYS[-1][2](t), KEYS[-1][3]

# ---------------------------------------------------------------- 異形の動き
def mon_arms(t):
    idle = lambda s, ph: ((0.35 + 0.15 * math.sin(t * 1.6 + ph), -s * 0.3, 0.0), (0.45 + 0.15 * math.sin(t * 2.0 + ph), 0, 0), (0.3, 0, 0))
    R_, L_ = idle(1, 0.0), idle(-1, 1.7)
    def mix(a, b, u):
        u = ease(u); return tuple(tuple(x + (y - x) * u for x, y in zip(p, q)) for p, q in zip(a, b))
    up = ((1.3, -0.3, -1.1), (0.9, 0, 0), (0.4, 0, 0)); sweep = ((1.45, 0.0, 1.1), (0.15, 0, 0), (0.2, 0, 0))
    smash_up = ((2.7, 0.0, 0.0), (0.5, 0, 0), (0.0, 0, 0)); smash_dn = ((1.25, 0.0, 0.0), (0.1, 0, 0), (0.4, 0, 0))
    reach = ((1.2, -0.2, 0.0), (0.3, 0, 0), (0.2, 0, 0))
    if GROW <= t < GROWN: R_ = mix(((0.0, 0.0, 0.0), (0, 0, 0), (0, 0, 0)), R_, (t - GROW) / 1.6); L_ = mix(((0.0, 0.0, 0.0), (0, 0, 0), (0, 0, 0)), L_, (t - GROW) / 1.6)
    if ATK1 - 0.6 <= t < ATK1: R_ = mix(R_, up, (t - (ATK1 - 0.6)) / 0.6)
    elif ATK1 <= t < ATK1 + 0.35: R_ = mix(up, sweep, (t - ATK1) / 0.35)
    elif ATK1 + 0.35 <= t < ATK1 + 1.0: R_ = mix(sweep, R_, (t - ATK1 - 0.35) / 0.65)
    if NAKAMA <= t < ATK2 - 0.6: L_ = mix(L_, reach, (t - NAKAMA) / 0.6)                # 「ナカマ…」と手をのばす
    if ATK2 - 0.6 <= t < ATK2: L_ = mix(reach, smash_up, (t - (ATK2 - 0.6)) / 0.6); R_ = mix(R_, smash_up, (t - (ATK2 - 0.6)) / 0.6)
    elif ATK2 <= t < ATK2 + 0.25: L_ = mix(smash_up, smash_dn, (t - ATK2) / 0.25); R_ = L_
    elif ATK2 + 0.25 <= t < ATK2 + 1.2: L_ = mix(smash_dn, L_, (t - ATK2 - 0.25) / 0.95); R_ = mix(smash_dn, R_, (t - ATK2 - 0.25) / 0.95)
    for k, s_ in enumerate(SLASH):
        if s_ - 0.6 <= t < s_: R_ = mix(R_, up, (t - (s_ - 0.6)) / 0.6) if k % 2 == 0 else R_; L_ = mix(L_, up, (t - (s_ - 0.6)) / 0.6) if k % 2 == 1 else L_
    if CORE - 0.5 <= t < BURN:
        spread = ((0.5, -1.35, 0.0), (0.7, 0, 0), (0.3, 0, 0)); u = (t - (CORE - 0.5)) / 0.6
        R_ = mix(R_, spread, u); L_ = mix(L_, ((0.5, 1.35, 0.0), (0.7, 0, 0), (0.3, 0, 0)), u)
    return R_, L_
def mon_state(t):
    ember = 5.0; mouth = 0.35; core = 0.0; burn = 0.0; twitch = 1.0
    if t < GROWN: ember = 1.0 + 4.0 * ease((t - GROW) / 1.6); mouth = 0.9 * ease((t - GROW) / 1.0)
    if GROWN <= t < BATTLE + 0.8: mouth = 0.95
    if any(abs(t - s_) < 0.5 for s_ in SLASH): mouth = 1.0; ember = 10.0
    if talking("mon", t) and t < BURN: mouth = 0.5 + 0.4 * (int(t * 12) % 2)
    if t >= CORE - 0.5: core = ease((t - (CORE - 0.5)) / 0.8); mouth = max(mouth, 0.8)
    if t >= FINAL: ember = 10 + 30 * ease((t - FINAL) / 1.2); burn = ease((t - FINAL) / 1.2)
    return dict(ember=ember, mouth=mouth, core=core, burn=burn, twitch=twitch)

SUN = room["sun"].data; BG = bpy.context.scene.world.node_tree.nodes["Background"]
airm = bpy.data.materials.get("air"); PV = [n for n in airm.node_tree.nodes if n.type == "PRINCIPLED_VOLUME"][0]
SKIN0 = skin.node_tree.nodes["Principled BSDF"]

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
HITS = [(ANSWER, 0.6), (TURN + 0.3, 0.5), (GROW, 0.7), (GROWN, 0.6), (BATTLE, 0.8), (ATK1 + 0.15, 1.0), (ATK2 + 0.05, 1.0), (BLADE, 0.5)] + \
       [(s_, 1.0) for s_ in SLASH] + [(CORE, 0.6), (FINAL, 1.0), (BURN + 0.6, 0.5), (LOOKDOWN + 0.35, 0.7), (VEIN + 0.3, 0.5)]
def place(t, replay=0.0):
    jr = random.Random(int(t * FPS) * 7 + 3)
    # ---- カメラ（先に決める：机の上の手はカメラから見た位置で置く）
    camp, look, lens = camera(t)
    if replay > 0:                                       # リプレイ：机の上の手へゆっくり寄る
        hp_ = DESK_HAND_P + Vector((0.05, -0.12, 0))
        look = look.lerp(hp_, 0.75 * ease(replay / 1.2)); lens = lens + 22 * ease(replay / 1.6)
    sway = Vector((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    imp = 0.0
    for a_, g_ in HITS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.45) * g_)
    rumble = 0.008 if GROW <= t < BURN + 1.0 else 0.0
    shake = Vector((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * (0.05 * imp + rumble)
    cam.location = camp + sway + shake; W.aim(cam, look); cam.data.lens = lens
    cam.data.dof.focus_distance = max(0.3, (look - cam.location).length)
    bpy.context.view_layer.update()
    # ---- 生徒
    for k in ("aoi", "riko", "souta", "haru"):
        r_, tx_ = C[k]
        early = t < GROW + 0.3; late = t >= QUIET + 0.6
        show(r_, early or late)
        if early:
            p, rot = POS[k]; r_.location = p; r_.rotation_euler = (0, 0, math.radians(rot))
            T.set_expr(tx_, FACE[k], "blink" if blink(t, hash(k) % 7) else ("shock" if t >= TURN + 0.3 else "base"))
        elif late:
            face_to(r_, DOOR[k], (cam.location.x, cam.location.y))
            r_.location += Vector((jr.uniform(-0.006, 0.006), jr.uniform(-0.006, 0.006), 0))          # 震える
            e = "shock"
            if k == "aoi" and talking("aoi", t): e = "shock" if mouth("aoi", t) else "shockf"   # 閉じ口は への字
            T.set_expr(tx_, FACE[k], e)
    # ---- ミサキ
    mr, mtx = C["misaki"]
    show(mr, t < GROW + 0.2)
    if t < TURN:
        face_to(mr, MIS_P, (MIS_P.x - 1.0, MIS_P.y + 0.6)); NECK.rotation_euler = (0, 0, 0)
        T.set_expr(mtx, "mio", "blink" if blink(t, 3) else "smile")
    else:
        face_to(mr, MIS_P, MIS_P + (MIS_P - camp))                 # 体は向こうを向いたまま
        u = ease((t - TURN - 0.15) / 0.75)
        tw = jr.uniform(-0.12, 0.12) if TURN + 0.15 < t < TURN + 0.9 else 0.0
        NECK.rotation_euler = (0.0, 0.0, math.pi * u + tw)
        T.set_expr(mtx, "mio", "smiletalk" if mouth("mon", t) else "smile")
        if t >= GROW: mr.scale = (1 + 0.15 * ease((t - GROW) / 0.3),) * 3
        else: mr.scale = (1, 1, 1)
    # ---- 異形
    mon_on = GROW <= t < BURN + 1.8
    MON.show(mon_on)
    st = mon_state(t)
    r = mon_root(t)
    sc_ = 0.55 + 0.45 * ease((t - GROW) / 1.4) if t < GROWN else 1.0
    if GROW <= t < GROWN and jr.random() < 0.3: sc_ *= jr.uniform(0.92, 1.06)
    face_to(MON.root, r, (camp.x, camp.y)); MON.root.location.z = -0.08 if t >= BATTLE else 0
    MON.root.scale = (sc_ * (1.0 + 0.05 * math.sin(t * 7)), sc_, sc_)
    MON.root.rotation_euler.x = 0.12 if ATK2 - 0.3 <= t < ATK2 + 0.6 else (0.06 if t >= BATTLE else 0.0)
    (rs, re, rw), (ls, le, lw) = mon_arms(t)
    MON.set_arm(1, rs, re, rw); MON.set_arm(-1, ls, le, lw)
    if mon_on:
        MON.cut_forearm(1, t >= SLASH[1] + 0.05)
        MON.pose(t, cam.location.copy(), **st)
        MON.core_light.energy = 40 * st["core"] + 60 * st["burn"]
        for o in MON.all:
            if o.type == "MESH" and t >= FINAL + 0.6: o.hide_render = o.hide_render or (t - FINAL - 0.6) > DISSOLVE.get(o.name, 0) + 0.6
    else: MON.core_light.energy = 0
    ORB.hide_render = HALO.hide_render = not mon_on or st["core"] < 0.05 or t >= FINAL + 0.08
    ORB.scale = HALO.scale = (1 + 0.08 * math.sin(t * 9),) * 3
    halo.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4 + 4 * abs(math.sin(t * 5))
    for s_, off, sz, ph in SMOKE:
        u = (t - FINAL - 0.3) / 2.6
        s_.hide_render = not (0 < u < 1.0)
        if 0 < u < 1:
            s_.location = r + Vector((off.x * (1 + 2 * u), off.y * (1 + 2 * u), off.z + 1.2 * u * (0.5 + ph)))
            s_.scale = (0.12 * sz * (0.4 + 2.2 * u) * (1 - 0.6 * u),) * 3
    MLO.location = r + Vector((0, 0.9, 1.6)); W.aim(MLO, r + Vector((0, 0, 1.4)))
    ml.energy = (35 + 20 * math.sin(t * 13)) * (1.0 if mon_on else 0.0) + 120 * st["burn"] * (1.0 if mon_on else 0.0) * (1 - ease((t - BURN) / 1.0))
    desk_fly(t, ATK1 + 0.18)
    # ---- 光：異形が出たら暗く紫に、終わったら夕日に戻る
    d = ease((t - GROW) / 1.4) * (1 - ease((t - BURN - 0.6) / 2.0))
    PV.inputs["Density"].default_value = 0.003 + 0.006 * d; PV.inputs["Color"].default_value = (1.0 - 0.35 * d, 0.75 - 0.5 * d, 0.6 + 0.2 * d, 1)
    SUN.energy = 12.0 - 10.5 * d; SUN.color = (1.0 - 0.35 * d, 0.55 - 0.35 * d, 0.28 + 0.35 * d); BG.inputs["Strength"].default_value = 1.7 - 1.45 * d
    bm.energy = 3800 * (1 - d) ** 2; kl.energy = 35 - 30 * d; rim.energy = 240 * d * (1.0 if mon_on else 0.0)
    RIMO.location = r + Vector((0.6, 1.6, 2.6)); W.aim(RIMO, r + Vector((0, 0, 1.6)))
    # ---- 主観の手と刀
    hp = hand_pose(t)
    blade = ease((t - BLADE) / 0.4) if t >= BLADE else 0.0
    arm_show(hp is not None, blade, sheath=t < BLADE)
    bl_light.energy = 0; cam.data.dof.aperture_fstop = 2.8 if hp is None else 16.0
    vein = ease((t - VEIN - 0.2) / 0.6)
    for b_, ir_, pu_, r_ in HEYE:
        b_.hide_render = ir_.hide_render = pu_.hide_render = hp is None or vein <= 0.02
        b_.scale = (1, 1, max(0.08, ease((t - VEIN - 0.7) / 0.35)))
    if hp == "desk":
        q = DESK_HAND_D.to_track_quat("-Z", "Y")
        HAND.matrix_basis = cam.matrix_world.inverted() @ Matrix.LocRotScale(DESK_HAND_P, q, Vector((1, 1, 1)))
        cam.data.dof.aperture_fstop = 11.0
    elif hp is not None:
        HAND.matrix_basis = Matrix.LocRotScale(view_to_local(hp[0], lens), hp[1].normalized().to_track_quat("-Z", "Y"), Vector((1, 1, 1)))
        BLADE_O.scale = (1, 1, max(0.01, blade)); BLADE_O.location = (0, 0, -0.12 - 0.35 * blade)
        glow = blade * (1.0 + 0.6 * max([max(0.0, 1 - abs(t - s_) / 0.2) for s_ in SLASH] + [max(0.0, 1 - abs(t - FINAL) / 0.3)]))
        if t >= BURN + 1.2: glow *= 0.35
        bladem.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 12.0 * glow
        bl_light.energy = 35 * glow
    # 手が青白く、ひび割れる
    SKIN0.inputs["Base Color"].default_value = tuple(a + (b - a) * vein for a, b in zip((0.85, 0.62, 0.5), (0.36, 0.37, 0.43))) + (1,)
    SKIN0.inputs["Emission Color"].default_value = (0.55, 0.08, 1.0, 1); SKIN0.inputs["Emission Strength"].default_value = 0.6 * vein * (0.6 + 0.4 * math.sin(t * 9))
    FIST_L.data.materials[0] = MON.charred if vein > 0.5 else skin
    if vein > 0.5 and not mon_on: MON.charred.node_tree.nodes["EMB"].inputs[1].default_value = 6.0 * vein
    if vein > 0.02 and hp is not None and hp != "desk":
        bpy.context.view_layer.update()
        for b_, ir_, pu_, r_ in HEYE:
            loc = b_.matrix_world.inverted() @ cam.location; dd = loc.normalized()
            ir_.location = dd * r_ * 0.8; pu_.location = dd * r_ * 0.97
            ir_.rotation_euler = dd.to_track_quat("Z", "Y").to_euler(); pu_.rotation_euler = ir_.rotation_euler
    # ---- 足（最後に見下ろす）
    legs_show(t >= QUIET)
    fw = Vector(((look - camp).x, (look - camp).y, 0)).normalized()
    LEGS.location = Vector((camp.x, camp.y, 0)) + fw * 0.4; LEGS.rotation_euler = (0, 0, math.atan2(-fw.x, fw.y))
    sk_.hide_render = True
    # ---- メタ（post 用）
    dash = 0.0
    for a_ in [GROWN + 0.2, ATK1 + 0.05, ATK2 + 0.1] + [s_ - 0.2 for s_ in SLASH] + [FINAL - 0.3]:
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    white = max(0.6 * max(0.0, 1 - abs(t - ANSWER - 0.02) / 0.1), 0.7 * max(0.0, 1 - abs(t - FINAL - 0.05) / 0.25))
    red = 0.25 * d if t < FINAL else 0.25 * d * (1 - ease((t - FINAL) / 1.0))
    red = max(red, 0.3 * ease((t - LOOKDOWN - 0.3) / 0.4))
    creep = 0.0 if t < QUIZ else (0.35 if t < TURN else 0.6 * (1 - ease((t - GROWN) / 1.0)))
    if t >= STARE: creep = 0.5
    g = max(spike(t, TURN + 0.2, 0.6, 0.4), spike(t, GROW, 0.7, 0.4), spike(t, GROWN, 0.4, 0.3), spike(t, CORE, 0.4, 0.3),
            spike(t, LOOKDOWN + 0.35, 0.8, 0.5), spike(t, VEIN + 0.6, 0.7, 0.5))
    if (talking("mon", t) or t >= VEIN + 0.7) and jr.random() < 0.35: g = max(g, 0.35)
    return dict(t=t, kind="", edit=0.0, pov=True, dash=dash, impact=imp, white=min(1.0, white), red=red, creep=creep, glitch=g, crack=0.0)

def black_frame(p):
    w, h = sc.render.resolution_x, sc.render.resolution_y
    img = bpy.data.images.get("blackimg") or bpy.data.images.new("blackimg", w, h)
    img.pixels.foreach_set([0.0, 0.0, 0.0, 1.0] * (w * h)); img.filepath_raw = p; img.file_format = "PNG"; img.save()

frames = TEST or range(START, STOP)
t0 = time.time()
for f in frames:
    p = os.path.join(OUT, "%04d.png" % (f + 1))
    if os.path.exists(p) and not TEST: continue
    t = f / FPS
    if BLACK + 0.15 <= t < REPLAY:
        meta = dict(t=t, kind="", edit=0.0, pov=True, dash=0.0, impact=0.0, white=0.0, red=0.0, creep=0.0, glitch=0.0, crack=0.0)
        json.dump(meta, open(p[:-4] + ".json", "w")); black_frame(p); continue
    if t >= REPLAY:
        meta = place(0.9, replay=t - REPLAY); meta["t"] = t; meta["glitch"] = max(meta["glitch"], 0.5 * max(0.0, 1 - (t - REPLAY) / 0.3)); meta["creep"] = 0.4
    else:
        meta = place(t)
    bpy.context.view_layer.update()
    json.dump(meta, open(p[:-4] + ".json", "w"))
    tmp = p[:-4] + "_tmp.png"; sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp, p)
    print("frame %s t=%.2f %.1fs" % (p, t, time.time() - t0), flush=True); t0 = time.time()
