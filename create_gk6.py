"""
create_gk6.py ― 学園デスゲーム『出席番号13番』アフターストーリー「16時45分の怪物」（ユイに入れたルート）（主観・CG＋輪郭線・夕方の教室→バトル）
  python create_gk1.py [--samples 14] [--thr 0.06] [--res 0.75] [--start 0] [--end N] [--test 24,100,...]
"""
import os, sys, math, json, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import s2_world as W, s3_toon as T, blk_hair as H
from gk6_timing import *
import gk_monster as GM

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "14")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.75"))
START = int(arg("--start", "0")); STOP = int(arg("--end", str(N)))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_GK6" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.3
LINES = json.load(open(os.path.join(HERE, "gk6_lines.json"), encoding="utf-8"))
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2

# ---------------------------------------------------------------- 教室（夕方）
random.seed(5)
room = W.classroom(sun_elev=10.0, sun_az=-30.0, haze=0.003, sun_str=12.0, fill=8)
D = room["D"]
kl = bpy.data.lights.new("facefill", "AREA"); kl.size = 2.5; kl.energy = 90; kl.color = (1.0, 0.9, 0.8)
ko = bpy.data.objects.new("facefill", kl); bpy.context.collection.objects.link(ko); ko.location = (0.6, -3.2, 2.2); W.aim(ko, (0, 1.5, 1.3))
# 輪郭線
sc.render.use_freestyle = True
try: sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.3 * RS / 0.75
except Exception: pass
try:
    fs_ = bpy.context.view_layer.freestyle_settings; ls_ = fs_.linesets[0] if fs_.linesets else fs_.linesets.new("ls")
    ls_.select_by_visibility = True; ls_.select_silhouette = True; ls_.select_border = False; ls_.select_crease = False
    if ls_.linestyle is None: ls_.linestyle = bpy.data.linestyles.new("ls")
    ls_.linestyle.color = (0.05, 0.035, 0.03); ls_.linestyle.thickness = 1.5
except Exception as ex: print("freestyle", ex)

def img_mat(name, path, emit=0.0, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    if emit: nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if alpha: nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    return m
def plane(name, loc, sx, sy, m, rot=(math.pi / 2, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); p = bpy.context.object; p.name = name
    p.scale = (sx, sy, 1); p.rotation_euler = rot; p.data.materials.append(m); return p
A = os.path.join(HERE, "s3_assets")
# 16:44 で止まった時計（F1）と黒板の文字（F7）
CLOCK = Vector((0.2, D / 2 - 0.05, 2.55))
W.cyl("clock_rim", (CLOCK.x, CLOCK.y + 0.02, CLOCK.z), 0.2, 0.05, W.mat("clockrim", (0.08, 0.08, 0.09), 0.4), rot=(math.pi / 2, 0, 0), verts=40)
cf = plane("clock_face", (CLOCK.x, CLOCK.y - 0.006, CLOCK.z), -0.36, 0.36, img_mat("clockface", os.path.join(A, "gk_clock.png"), 0.6, alpha=True), rot=(math.pi / 2, 0, math.pi))
BOARDT = Vector((0.2, D / 2 - 0.045, 1.6))
plane("chalk", BOARDT, -4.3, 1.075, img_mat("chalk", os.path.join(A, "gk_board.png"), 0.25, alpha=True), rot=(math.pi / 2, 0, math.pi))
SPK = Vector((2.35, D / 2 - 0.12, 2.72))
W.box("speaker", SPK, (0.42, 0.16, 0.3), W.mat("spk", (0.75, 0.74, 0.7), 0.6), bevel=0.02)
W.box("grille", SPK + Vector((0, -0.085, 0)), (0.34, 0.01, 0.22), W.mat("grille", (0.15, 0.15, 0.16), 0.7))
# 前の扉：右の壁に穴を開け、引き戸と真っ白な廊下（教室を出た生徒は「消える」）
wi = bpy.data.objects.get("wall_in")
if wi: bpy.data.objects.remove(wi, do_unlink=True)
DY0, DY1, DZ = 2.45, 3.35, 2.0
wm = W.mat("wall2", (0.78, 0.76, 0.7), 0.85)
W.box("wall_in_a", (4.05, (-D / 2 + DY0) / 2, 1.5), (0.1, DY0 + D / 2, 3.0), wm)
W.box("wall_in_b", (4.05, (DY1 + D / 2) / 2, 1.5), (0.1, D / 2 - DY1, 3.0), wm)
W.box("wall_in_c", (4.05, (DY0 + DY1) / 2, (DZ + 3.0) / 2), (0.1, DY1 - DY0, 3.0 - DZ), wm)
W.box("door_frame", (3.99, (DY0 + DY1) / 2, DZ + 0.03), (0.06, DY1 - DY0 + 0.08, 0.06), W.mat("dframe", (0.45, 0.46, 0.48), 0.4, 0.6))
DOOR_O = Vector((3.96, (DY0 + DY1) / 2, DZ / 2))
door = W.box("door", tuple(DOOR_O), (0.05, DY1 - DY0, DZ), W.mat("doorm", (0.22, 0.15, 0.09), 0.7))
W.box("door_win", (-0.03, -0.15, 0.45), (0.01, 0.35, 0.5), W.mat("doorwin", (0.85, 0.88, 0.9), 0.1), parent=door)
hm = bpy.data.materials.new("hallglow"); hm.use_nodes = True; hb = hm.node_tree.nodes["Principled BSDF"]
hb.inputs["Base Color"].default_value = (1, 1, 1, 1); hb.inputs["Emission Color"].default_value = (1.0, 0.97, 0.92, 1); hb.inputs["Emission Strength"].default_value = 6.0
W.box("hall", (6.8, 4.5, 1.5), (0.1, 9.0, 3.2), hm)
W.box("hallfloor", (5.45, 4.5, -0.01), (2.7, 9.0, 0.02), W.mat("hallfl", (0.62, 0.62, 0.6), 0.5))
gl = bpy.data.lights.new("doorglow", "AREA"); gl.size = 0.9; gl.energy = 0; gl.color = (1.0, 0.96, 0.9)
glo = bpy.data.objects.new("doorglow", gl); bpy.context.collection.objects.link(glo); glo.location = (4.2, (DY0 + DY1) / 2, 1.1); W.aim(glo, (0, 0, 1.0))
# 後ろの席の白い菊（F6）
VASE = Vector((1.15, -2.2, 0.735))
_pre = set(bpy.data.objects.keys()); W.vase(tuple(VASE), seed=5); VASEOBJ = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - _pre]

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
P0 = Vector((-0.1, -1.55, 1.18))                      # 自分（席に座っている）
FRONT = Vector((0.2, 9.0, 0))
POINT = {"R": ((-0.2, 0.3, 1.3), (-0.12, 0.62, 1.33))}           # 指さし
CLING = {"L": ((0.2, 0.2, 1.08), (0.12, 0.42, 1.02)), "R": ((-0.2, 0.2, 1.08), (-0.1, 0.4, 1.02))}
BOOK = {"L": ((0.2, 0.15, 1.05), (0.08, 0.3, 1.15)), "R": ((-0.2, 0.15, 1.05), (-0.08, 0.3, 1.15))}
C = {}
def add_girl(nm, face, pos, hair, ponytail, arms=None, seed=3):
    r_, tx_ = T.girl(nm, (0, 0, 0), hair=hair, face=face, ponytail=ponytail, arms=arms)
    pbr(r_, {}); H.upgrade(r_, nm, [m for o in r_.children if o.name.startswith(nm + "_hair") for m in o.data.materials][0], seed=seed)
    return r_, tx_
def add_boy(nm, face, pos, hair, arms=None):
    r_, tx_ = T.boy(nm, (0, 0, 0), hair=hair, face=face, arms=arms); pbr(r_, {}); return r_, tx_
def objs(r_): return [r_] + list(r_.children_recursive)
def show(r_, on):
    for o in objs(r_):
        if o.type == "MESH": o.hide_render = not on
plane("nametag2", Vector((0.97, -2.33, 0.7355)), 0.18, 0.0675, img_mat("nametag2", os.path.join(A, "gk_nameplate_clean.png"), 0.15), rot=(0, 0, 0))

# ---------------------------------------------------------------- ユイ（はじめと終わり）と、化け物
YUI_P2 = Vector((1.72, -2.6, 0))
C["yuih"] = add_girl("yuih", "hana", YUI_P2, (0.12, 0.08, 0.07), False, seed=11)
YHEAD = [o for o in C["yuih"][0].children if o.name.startswith("yuih_head")][0]
crm = W.mat("facecrack", (0.4, 0.0, 0.0), 0.3, emit=(1.0, 0.12, 0.03), estr=14.0)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.128, 1.44)); FCR = bpy.context.object; FCR.name = "facecrack"
FCR.rotation_euler = (math.pi / 2, 0, 0); FCR.scale = (0.006, 0.04, 1); FCR.data.materials.append(crm); FCR.parent = C["yuih"][0]
MON = GM.Monster()
ml = bpy.data.lights.new("monglow", "AREA"); ml.size = 1.2; ml.energy = 0; ml.color = (1.0, 0.35, 0.08)
MLO = bpy.data.objects.new("monglow", ml); bpy.context.collection.objects.link(MLO)
rim = bpy.data.lights.new("monrim", "SPOT"); rim.energy = 0; rim.color = (1.0, 0.12, 0.05); rim.spot_size = 1.3
RIMO = bpy.data.objects.new("monrim", rim); bpy.context.collection.objects.link(RIMO)
# 飛ばされる机
DESKS = []
for tgt, v, w in (((-0.1, -2.2), Vector((-2.8, 1.2, 3.2)), Vector((4.0, 2.5, 6.0))), ((-0.1, -1.05), Vector((-3.4, 2.0, 2.6)), Vector((-3.0, 5.0, 2.0))),
                  ((1.15, -1.05), Vector((1.0, 3.2, 3.6)), Vector((6.0, -2.0, 3.0)))):
    best = min((o for o in bpy.data.objects if o.name.startswith("desk") and o.type == "EMPTY" and o.parent is None),
               key=lambda o: (o.location.x - tgt[0]) ** 2 + (o.location.y - tgt[1]) ** 2)
    DESKS.append((best, best.location.copy(), best.rotation_euler.copy(), v, w))
def desk_fly(t, t0=None):
    t0 = ATK1 + 0.18 if t0 is None else t0
    for o, p0, r0, v, w in DESKS:
        u = max(0.0, t - t0)
        if u <= 0: o.location = p0; o.rotation_euler = r0; continue
        u2 = min(u, 0.75)                                  # 0.75秒で床に落ちて止まる
        p = p0 + v * u2 + Vector((0, 0, -4.9 * u2 * u2))
        p.z = max(p.z, 0.0); p.x = min(max(p.x, -3.6), 3.6); p.y = min(max(p.y, -4.1), 4.1)
        o.location = p; o.rotation_euler = Euler((r0.x + w.x * u2, r0.y + w.y * u2, r0.z + w.z * u2))

# ---------------------------------------------------------------- カメラと、自分の腕（白い菊 → 白い刃）
from mathutils import Euler
C0 = Vector((1.12, -2.98, 1.52))
cam = W.camera(tuple(C0), (1.72, -2.6, 1.42), lens=40, fstop=2.8)
cam.data.dof.use_dof = True
sleeve = W.mat("mysleeve", (0.05, 0.055, 0.1), 0.95, spec=0.2)
skin = W.mat("myskin", (0.85, 0.62, 0.5), 0.5, sss=0.25)
HAND = _h = bpy.data.objects.new("myhand", None); bpy.context.collection.objects.link(_h); _h.parent = cam
ARM = W.cyl("myarm", (0, 0, 0.3), 0.034, 0.6, sleeve); ARM.parent = HAND; ARM.rotation_euler = (0, 0, 0)
W.box("myfist", (0, 0, -0.02), (0.07, 0.06, 0.09), skin, bevel=0.02, parent=HAND)
bladem = W.mat("blade", (0.9, 0.95, 1.0), 0.1, emit=(0.85, 0.92, 1.0), estr=0.0)
BLADE_O = W.box("blade", (0, 0, 0), (0.022, 0.07, 0.7), bladem, bevel=0.007, parent=HAND)
stemm = W.mat("stem", (0.12, 0.3, 0.08), 0.6)
STEM = W.cyl("stem", (0, 0, -0.16), 0.006, 0.3, stemm); STEM.parent = HAND
petm = W.mat("petal", (0.95, 0.95, 0.92), 0.5, emit=(0.9, 0.95, 1.0), estr=0.0)
PET = []
FHEAD = bpy.data.objects.new("flowerhead", None); bpy.context.collection.objects.link(FHEAD); FHEAD.parent = HAND; FHEAD.location = (0, 0, -0.32)
for k in range(22):
    a = k * 2.4; rr = 0.012 + 0.0018 * k
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.016, location=(rr * math.cos(a), rr * math.sin(a), -0.002 * (22 - k)))
    p_ = bpy.context.object; p_.scale = (0.45, 1.0, 0.25); p_.rotation_euler = (0, 0, a); p_.data.materials.append(petm); p_.parent = FHEAD; PET.append(p_)
bl_light = bpy.data.lights.new("bladelight", "POINT"); bl_light.energy = 0; bl_light.color = (0.8, 0.9, 1.0)
BLL = bpy.data.objects.new("bladelight", bl_light); bpy.context.collection.objects.link(BLL); BLL.parent = HAND; BLL.location = (0, 0, -0.4)
def arm_show(on, blade):
    for o in [ARM] + [c for c in HAND.children if c.type == "MESH"]:
        o.hide_render = not on
    BLADE_O.hide_render = not (on and blade > 0.01); STEM.hide_render = not on or blade > 0.6
    for p_ in PET: p_.hide_render = not on
# 手の位置：画面上の位置 (x 0..1, y 0..1, 奥行きm) と、刃の向き（カメラ座標：x 右, y 上, -z 前）
H_LOW = ((0.86, 0.06, 0.55), (0.0, 0.6, -1.0))
H_REACH = ((0.56, 0.22, 0.62), (0.0, -0.2, -1.0))
H_HOLD = ((0.7, 0.2, 0.46), (-0.15, 0.6, -0.8))
H_RAISE = ((0.7, 0.18, 0.55), (-0.1, 0.45, -0.9))
H_SL_A = ((0.78, 0.35, 0.55), (-0.35, 0.5, -0.8))        # 振りかぶり（右上）
H_SL_B = ((0.3, 0.25, 0.55), (0.35, -0.3, -0.9))         # 振り抜き（左下）
H_THRUST = ((0.58, 0.25, 0.6), (-0.05, 0.2, -1.0))
H_READY = ((0.9, 0.1, 0.55), (0.3, 0.75, -0.6))            # 胸の時計を見せるあいだ、刃は右下にかまえる     # 突き
def view_to_local(v, lens):
    cam.data.lens = lens
    fr = cam.data.view_frame(scene=sc); xs = [p.x for p in fr]; ys = [p.y for p in fr]; zc = -fr[0].z
    d = v[2]; x = min(xs) + (max(xs) - min(xs)) * v[0]; y = min(ys) + (max(ys) - min(ys)) * v[1]
    return Vector((x * d / zc, y * d / zc, -d))
def lerp_pose(a, b, u):
    u = ease(u); return (tuple(x + (y - x) * u for x, y in zip(a[0], b[0])), Vector(a[1]).normalized().lerp(Vector(b[1]).normalized(), u))
def hand_pose(t):
    if t < FLOWER + 0.3: return None
    if t < FLOWER + 0.9: return lerp_pose(H_LOW, H_REACH, (t - FLOWER - 0.3) / 0.6)
    if t < FLOWER + 1.5: return lerp_pose(H_REACH, H_HOLD, (t - FLOWER - 0.9) / 0.6)
    if t < BLADE: return lerp_pose(H_HOLD, H_RAISE, (t - FLOWER - 1.5) / 1.2)
    if t < SLASH[0] - 0.25: return lerp_pose(H_RAISE, H_SL_A, (t - BLADE) / 0.5)
    for k, s_ in enumerate(SLASH):
        a_, b_ = (H_SL_A, H_SL_B) if k % 2 == 0 else (H_SL_B, H_SL_A)
        if s_ - 0.25 <= t < s_ + 0.12: return lerp_pose(a_, b_, (t - (s_ - 0.25)) / 0.37)
        nx = SLASH[k + 1] if k + 1 < len(SLASH) else CORE
        if s_ + 0.12 <= t < nx - 0.25: return lerp_pose(b_, b_, 0)
    last = H_SL_B if len(SLASH) % 2 == 1 else H_SL_A
    if t < FINAL - 0.4: return lerp_pose(last, H_READY, (t - SLASH[-1] - 0.12) / 0.8)
    if t < FINAL + 0.25: return lerp_pose(H_READY, H_THRUST, (t - (FINAL - 0.4)) / 0.4)
    if t < BURN + 1.2: return lerp_pose(H_THRUST, H_THRUST, 0)
    return None

MON0 = Vector((1.72, -2.6, 0)); MON1 = Vector((1.2, -1.5, 0)); MON2 = Vector((0.3, -2.45, 0)); MON3 = Vector((0.15, -1.45, 0))
def mon_root(t):
    if t < GROWN: return MON0
    if t < ATK1 - 0.3: return MON0.lerp(MON1, ease((t - GROWN) / 1.2))
    if t < ATK1 + 0.4: return MON1.lerp(MON2, ease((t - (ATK1 - 0.3)) / 0.5))
    if t < ATK2 - 0.3: return MON2
    if t < ATK2 + 0.3: return MON2.lerp(MON2 + Vector((0.45, -0.25, 0)), ease((t - (ATK2 - 0.3)) / 0.3))
    if t < SLASH[0]: return (MON2 + Vector((0.45, -0.25, 0))).lerp(MON3, ease((t - ATK2 - 0.3) / 2.0))
    return MON3
CAMP = {
    "c0": C0, "back": Vector((0.2, -3.95, 1.45)), "duck": Vector((-0.75, -3.7, 0.95)), "low": Vector((-0.7, -3.75, 1.0)),
    "vase": Vector((1.45, -3.05, 1.0)), "up": Vector((1.3, -3.15, 1.55)), "s1": Vector((0.75, -2.75, 1.6)), "s2": Vector((0.45, -2.55, 1.55)),
    "s3": Vector((0.25, -2.6, 1.65)), "core": Vector((0.35, -3.05, 1.6)), "thrust": Vector((0.18, -2.15, 1.72)), "watch": Vector((0.55, -3.25, 1.45)),
    "yui": Vector((0.45, -2.7, 1.5)),
}
def MH(t, z=2.5): r = mon_root(t); return Vector((r.x, r.y, z))
VASEL = Vector((1.15, -2.2, 0.85)); YUIEND = MON3
NICHL = Vector((2.0, 4.45, 1.98))
KEYS = [(0.0, "c0", lambda t: Vector((1.72, -2.6, 1.42)), 52), (SPLIT - 0.1, "c0", lambda t: Vector((1.72, -2.6, 1.42)), 60),
        (SPLIT + 0.1, "c0", lambda t: Vector((1.72, -2.6, 1.44)), 75), (GROW, "c0", lambda t: Vector((1.72, -2.6, 1.6)), 40),
        (GROWN, "c0", lambda t: MH(t, 2.55), 22), (GROWN + 0.9, "back", lambda t: MH(t, 2.35), 26), (BATTLE, "back", lambda t: MH(t, 2.2), 30),
        (ATK1 - 0.1, "back", lambda t: MH(t, 2.1), 30), (ATK1 + 0.25, "duck", lambda t: MH(t, 1.5), 24), (RULE, "low", lambda t: MH(t, 2.4), 24),
        (ATK2 - 0.15, "low", lambda t: MH(t, 2.3), 28), (ATK2 + 0.3, "vase", lambda t: VASEL + Vector((0, 0, 0.3)), 30), (FLOWER + 0.2, "vase", lambda t: VASEL, 34),
        (FLOWER + 1.6, "vase", lambda t: VASEL + Vector((0, 0, 0.1)), 34), (BLADE - 0.4, "up", lambda t: MH(t, 2.0), 28), (BLADE + 0.6, "up", lambda t: MH(t, 2.1), 30),
        (SLASH[0] - 0.2, "s1", lambda t: MH(t, 2.0), 26), (SLASH[1] - 0.2, "s2", lambda t: MH(t, 2.2), 24), (SLASH[2] - 0.2, "s3", lambda t: MH(t, 2.0), 24),
        (CORE - 0.3, "core", lambda t: MH(t, 1.9), 30), (CORE + 0.4, "core", lambda t: MH(t, 1.8), 45), (FINAL - 0.4, "core", lambda t: MH(t, 1.8), 50),
        (FINAL + 0.1, "thrust", lambda t: MH(t, 1.78), 30), (BURN, "thrust", lambda t: MH(t, 1.8), 30), (BURN + 1.0, "watch", lambda t: MH(t, 1.9), 30),
        (YUIBACK - 0.2, "yui", lambda t: MH(t, 1.4), 40), (NICHOKU + 0.15, "yui", lambda t: MH(t, 1.42), 44), (NICHOKU + 0.45, "yui", lambda t: NICHL, 85),
        (NICHOKU + 1.6, "yui", lambda t: NICHL, 95), (NICHOKU + 1.95, "yui", lambda t: MH(t, 1.42), 44), (END + 1, "yui", lambda t: MH(t, 1.42), 52)]
def camera(t):
    for (a, pa, la, na), (b, pb, lb, nb) in zip(KEYS, KEYS[1:]):
        if a <= t <= b:
            u = ease((t - a) / (b - a)); return CAMP[pa].lerp(CAMP[pb], u), la(t).lerp(lb(t), u), na + (nb - na) * u
    return CAMP[KEYS[-1][1]], KEYS[-1][2](t), KEYS[-1][3]

# ---------------------------------------------------------------- 化け物の動き
def mon_arms(t):
    """(右腕, 左腕) それぞれ (肩, ひじ, 手首) のオイラー角"""
    idle = lambda s, ph: ((0.35 + 0.15 * math.sin(t * 1.6 + ph), -s * 0.3, 0.0), (0.45 + 0.15 * math.sin(t * 2.0 + ph), 0, 0), (0.3, 0, 0))
    R_, L_ = idle(1, 0.0), idle(-1, 1.7)
    def mix(a, b, u):
        u = ease(u); return tuple(tuple(x + (y - x) * u for x, y in zip(p, q)) for p, q in zip(a, b))
    up = ((1.3, -0.3, -1.1), (0.9, 0, 0), (0.4, 0, 0)); sweep = ((1.45, 0.0, 1.1), (0.15, 0, 0), (0.2, 0, 0))
    smash_up = ((2.7, 0.0, 0.0), (0.5, 0, 0), (0.0, 0, 0)); smash_dn = ((1.25, 0.0, 0.0), (0.1, 0, 0), (0.4, 0, 0))
    if GROW <= t < GROWN: R_ = mix(((0.0, 0.0, 0.0), (0, 0, 0), (0, 0, 0)), R_, (t - GROW) / 1.8); L_ = mix(((0.0, 0.0, 0.0), (0, 0, 0), (0, 0, 0)), L_, (t - GROW) / 1.8)
    if ATK1 - 0.6 <= t < ATK1: R_ = mix(R_, up, (t - (ATK1 - 0.6)) / 0.6)
    elif ATK1 <= t < ATK1 + 0.35: R_ = mix(up, sweep, (t - ATK1) / 0.35)
    elif ATK1 + 0.35 <= t < ATK1 + 1.2: R_ = mix(sweep, R_, (t - ATK1 - 0.35) / 0.85)
    if ATK2 - 0.6 <= t < ATK2: L_ = mix(L_, smash_up, (t - (ATK2 - 0.6)) / 0.6); R_ = mix(R_, smash_up, (t - (ATK2 - 0.6)) / 0.6)
    elif ATK2 <= t < ATK2 + 0.25: L_ = mix(smash_up, smash_dn, (t - ATK2) / 0.25); R_ = L_
    elif ATK2 + 0.25 <= t < ATK2 + 1.3: L_ = mix(smash_dn, L_, (t - ATK2 - 0.25) / 1.05); R_ = mix(smash_dn, R_, (t - ATK2 - 0.25) / 1.05)
    for k, s_ in enumerate(SLASH):                       # 斬られるたびにのけぞる／つかみかかる
        if s_ - 0.6 <= t < s_: R_ = mix(R_, up, (t - (s_ - 0.6)) / 0.6) if k != 1 else R_; L_ = mix(L_, up, (t - (s_ - 0.6)) / 0.6) if k == 1 else L_
    if CORE - 0.5 <= t < BURN:                           # 胸を開いて、両腕を広げて叫ぶ
        spread = ((0.5, -1.35, 0.0), (0.7, 0, 0), (0.3, 0, 0)); u = (t - (CORE - 0.5)) / 0.6
        R_ = mix(R_, spread, u); L_ = mix(L_, ((0.5, 1.35, 0.0), (0.7, 0, 0), (0.3, 0, 0)), u)
    return R_, L_
def mon_state(t):
    ember = 6.0; mouth = 0.35; core = 0.0; burn = 0.0; twitch = 1.0
    if t < GROWN: ember = 2.0 + 6.0 * ease((t - GROW) / 1.8); mouth = 0.9 * ease((t - GROW) / 1.0)
    if GROWN <= t < BATTLE + 0.8: mouth = 0.95                                  # 咆哮
    if RULE <= t < RULE + 1.4: mouth = 0.85
    if any(abs(t - s_) < 0.5 for s_ in SLASH): mouth = 1.0; ember = 12.0
    if talking("mon", t): mouth = 0.5 + 0.4 * (int(t * 12) % 2)
    if t >= CORE - 0.5: core = ease((t - (CORE - 0.5)) / 0.8); mouth = max(mouth, 0.8)
    if t >= FINAL: ember = 12 + 60 * ease((t - FINAL) / 1.6); burn = ease((t - FINAL) / 1.2)
    return dict(ember=ember, mouth=mouth, core=core, burn=burn, twitch=twitch)
CORECLOCK = plane("coreclock", Vector((0, 0.24, 1.78)), -0.2, 0.2, img_mat("coreclock", os.path.join(A, "gk_clock_core.png"), 3.0, alpha=True), rot=(math.pi / 2, 0, math.pi))
CORECLOCK.parent = MON.root
C1645 = img_mat("c1645", os.path.join(A, "gk_clock_1645.png"), 5.0, alpha=True)
DISSOLVE = {o.name: random.Random(hash(o.name) % 999).uniform(0.0, 1.6) for o in MON.all if o.type == "MESH"}

SUN = room["sun"].data; BG = bpy.context.scene.world.node_tree.nodes["Background"]
airm = bpy.data.materials.get("air"); PV = [n for n in airm.node_tree.nodes if n.type == "PRINCIPLED_VOLUME"][0]
door.location = DOOR_O + Vector((0, 0.86, 0)); gl.energy = 120

def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
HITS = [(SPLIT, 1.0), (GROW, 0.7), (GROWN, 0.6), (BATTLE, 0.8), (ATK1 + 0.15, 1.0), (ATK2 + 0.05, 1.0), (BLADE, 0.7)] + [(s_, 1.0) for s_ in SLASH] + [(CORE, 0.6), (FINAL, 1.0), (BURN + 0.6, 0.6)]
def place(t):
    jr = random.Random(int(t * FPS) * 7 + 3)
    yui_on = t < GROW or t >= BURN + 1.4
    show(C["yuih"][0], yui_on)
    # ---- ユイ
    if t < GROW:
        face_to(C["yuih"][0], YUI_P2, (C0.x, C0.y))
        tk = mouth("yui", t)
        T.set_expr(C["yuih"][1], "hana", ("smiletalk" if tk else "smile") if t < SPLIT else "cold")
        FCR.hide_render = t < SPLIT
        FCR.scale = (0.006 + 0.016 * ease((t - SPLIT) / 0.7), 0.04 + 0.26 * ease((t - SPLIT) / 0.3), 1)
        if t >= SPLIT: C["yuih"][0].location += Vector((jr.uniform(-0.02, 0.02), jr.uniform(-0.02, 0.02), 0))
    else:
        FCR.hide_render = True
        face_to(C["yuih"][0], YUIEND, (C0.x, C0.y)); C["yuih"][0].rotation_euler.z += 0.35
        if t < YUIBACK: e = "sad"
        elif t < 35.2: e = "tearsadtalk" if mouth("yui", t) else "tearsad"
        else: e = "tearsmiletalk" if mouth("yui", t) else "tearsmile"
        T.set_expr(C["yuih"][1], "hana", e)
    # ---- 化け物
    mon_on = GROW <= t < BURN + 1.8
    MON.show(mon_on)
    st = mon_state(t)
    r = mon_root(t)
    sc_ = 0.55 + 0.45 * ease((t - GROW) / 1.6) if t < GROWN else 1.0
    if GROW <= t < GROWN and jr.random() < 0.3: sc_ *= jr.uniform(0.92, 1.06)            # 骨がきしむように不規則に伸びる
    MON.root.location = r + Vector((0, 0, -0.08 if t >= BATTLE else 0))
    MON.root.scale = (sc_ * (1.0 + 0.05 * math.sin(t * 7)), sc_, sc_)
    camp, look, lens = camera(t)
    face_to(MON.root, r, (camp.x, camp.y)); MON.root.location.z = -0.08 if t >= BATTLE else 0
    MON.root.rotation_euler.x = 0.12 if ATK2 - 0.3 <= t < ATK2 + 0.6 else (0.06 if t >= BATTLE else 0.0)
    (rs, re, rw), (ls, le, lw) = mon_arms(t)
    MON.set_arm(1, rs, re, rw); MON.set_arm(-1, ls, le, lw)
    if mon_on:
        MON.cut_forearm(1, t >= SLASH[1] + 0.05)                                        # 2撃目で右腕を斬り落とす
        MON.pose(t, cam.location.copy(), **st)
        for o in MON.all:                                                               # 白く燃えて崩れる
            if o.type == "MESH" and t >= FINAL + 0.8: o.hide_render = o.hide_render or (t - FINAL - 0.8) > DISSOLVE.get(o.name, 0) + 0.6
    if not mon_on: MON.core_light.energy = 0
    CORECLOCK.hide_render = not mon_on or st["core"] < 0.05
    if t >= FINAL + 0.1: CORECLOCK.data.materials[0] = C1645
    MLO.location = r + Vector((0, 0.9, 1.6)); W.aim(MLO, r + Vector((0, 0, 1.4)))
    ml.energy = (45 + 25 * math.sin(t * 13)) * (1.0 if mon_on else 0.0) + 400 * st["burn"] * (1.0 if mon_on else 0.0)
    desk_fly(t)
    # ---- 光：化け物が出たら暗く赤く、終わったら白く
    d = ease((t - GROW) / 1.5) * (1 - ease((t - BURN - 1.0) / 2.0))
    PV.inputs["Density"].default_value = 0.003 + 0.006 * d; PV.inputs["Color"].default_value = (1.0, 0.75 - 0.45 * d, 0.6 - 0.45 * d, 1)
    SUN.energy = 12.0 - 11.0 * d; SUN.color = (1.0, 0.55 - 0.35 * d, 0.28 - 0.2 * d); BG.inputs["Strength"].default_value = 2.5 - 2.25 * d
    kl.energy = 90 - 82 * d; rim.energy = 260 * d * (1.0 if GROW <= t < BURN + 1.8 else 0.0); RIMO.location = mon_root(t) + Vector((0.6, 1.6, 2.6)); W.aim(RIMO, mon_root(t) + Vector((0, 0, 1.6)))
    # ---- 自分の腕と刃
    hp = hand_pose(t)
    blade = ease((t - BLADE) / 0.5) if t >= BLADE else 0.0
    arm_show(hp is not None, blade)
    bl_light.energy = 0; cam.data.dof.aperture_fstop = 2.8 if hp is None else 16.0
    if hp is not None:
        HAND.location = view_to_local(hp[0], lens); HAND.rotation_mode = "QUATERNION"; HAND.rotation_quaternion = hp[1].normalized().to_track_quat("-Z", "Y")
        BLADE_O.scale = (1, 1, max(0.01, blade)); BLADE_O.location = (0, 0, -0.12 - 0.35 * blade); FHEAD.location = (0, 0, -0.32 + 0.2 * blade)
        glow = blade * (1.0 + 0.6 * max([max(0.0, 1 - abs(t - s_) / 0.2) for s_ in SLASH] + [max(0.0, 1 - abs(t - FINAL) / 0.3)]))
        bladem.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 14.0 * glow
        petm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.6 + 4.0 * ease((t - (FLOWER + 1.4)) / 1.2) if t > FLOWER + 1.4 else 0.0
        bl_light.energy = 40 * glow + (25 * ease((t - (FLOWER + 1.4)) / 1.2) if t > FLOWER + 1.4 else 0.0)
    # ---- カメラ
    sway = Vector((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    imp = 0.0
    for a_, g_ in HITS:
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.45) * g_)
    rumble = 0.008 if GROW <= t < BURN + 1.0 else 0.0
    shake = Vector((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * (0.05 * imp + rumble)
    # 「礼」：おじぎ
    bow = 0.0
    if 32.25 <= t < 33.4: bow = math.sin(min(1.0, (t - 32.25) / 1.15) * math.pi)
    cam.location = camp + sway + shake + Vector((0, 0.05 * bow, -0.12 * bow))
    W.aim(cam, look + Vector((0, 0, -1.4 * bow))); cam.data.lens = lens
    cam.data.dof.focus_distance = max(0.3, (look - cam.location).length)
    if hp is not None: cam.data.dof.focus_distance = max(0.3, (look - cam.location).length)
    dash = 0.0
    for a_ in [GROWN + 0.2, ATK1 + 0.05, ATK2 + 0.1] + [s_ - 0.2 for s_ in SLASH] + [FINAL - 0.3]:
        dash = max(dash, max(0.0, 1 - abs(t - a_ - 0.15) / 0.3))
    white = max(0.9 * max(0.0, 1 - abs(t - SPLIT - 0.02) / 0.1), 0.8 * max(0.0, 1 - abs(t - FINAL - 0.05) / 0.25),
                0.6 * ease((t - BURN - 0.4) / 0.8) * (1 - ease((t - BURN - 1.4) / 0.6)), ease((t - WHITE) / 0.8))
    red = 0.35 * d if t < FINAL else 0.35 * d * (1 - ease((t - FINAL) / 1.0))
    creep = 0.0 if t < SPLIT else 0.6 * (1 - ease((t - GROWN) / 1.0))
    g = max(spike(t, SPLIT, 1.0, 0.35), spike(t, GROW, 0.7, 0.4), spike(t, GROWN, 0.4, 0.3), spike(t, CORE, 0.4, 0.3))
    if talking("mon", t) and jr.random() < 0.35: g = max(g, 0.35)
    return dict(t=t, kind="", edit=0.0, pov=True, dash=dash, impact=imp, white=min(1.0, white), red=red, creep=creep, glitch=g, crack=0.0)

frames = TEST or range(START, STOP)
t0 = time.time()
for f in frames:
    p = os.path.join(OUT, "%04d.png" % (f + 1))
    if os.path.exists(p) and not TEST: continue
    t = f / FPS; meta = place(t); bpy.context.view_layer.update()
    json.dump(meta, open(p[:-4] + ".json", "w"))
    tmp = p[:-4] + "_tmp.png"; sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp, p)
    print("frame %s t=%.2f %.1fs" % (p, t, time.time() - t0), flush=True); t0 = time.time()
