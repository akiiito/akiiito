"""
create_gk5.py ― 学園デスゲーム『出席番号13番』第5話（最終話）「最後の投票」（「なんで来た」ルート）（主観・CG＋輪郭線・夕方の教室）
  python create_gk1.py [--samples 14] [--thr 0.06] [--res 0.75] [--start 0] [--end N] [--test 24,100,...]
"""
import os, sys, math, json, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import s2_world as W, s3_toon as T, blk_hair as H
from gk5_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", "14")); FPS = 24; N = int(END * FPS)
RS = float(arg("--res", "0.75"))
START = int(arg("--start", "0")); STOP = int(arg("--end", str(N)))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_GK5" + ("_test" if TEST else "")); os.makedirs(OUT, exist_ok=True)
sc = W.reset(SAMPLES, res=(int(1080 * RS), int(1920 * RS)))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(arg("--thr", "0.06"))
sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True
try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
except Exception: pass
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.3
LINES = json.load(open(os.path.join(HERE, "gk5_lines.json"), encoding="utf-8"))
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
bagm = W.mat("bag", (0.03, 0.035, 0.06), 0.5)
for x_, y_ in ((-1.35, -1.05), (1.15, 2.4), (-1.35, 0.1), (1.15, 0.1), (2.4, -1.05), (-2.6, -1.05), (2.4, 1.25), (-2.6, 1.25), (-0.1, 1.25)):
    W.box("bag", (x_ + 0.355, y_, 0.5), (0.07, 0.3, 0.26), bagm, bevel=0.015)
plane("nametag2", Vector((0.97, -2.33, 0.7355)), 0.18, 0.0675, img_mat("nametag2", os.path.join(A, "gk_nameplate_clean.png"), 0.15), rot=(0, 0, 0))
# ---------------------------------------------------------------- 今の教室（第3話の終わりのまま）
YUI_P2 = Vector((1.72, -2.6, 0))
REACH = {"L": ((0.2, 0.22, 1.08), (0.14, 0.45, 0.95))}
C["yuih"] = add_girl("yuih", "hana", YUI_P2, (0.12, 0.08, 0.07), False, arms=REACH, seed=11)
SAE_E = Vector((1.0, -1.6, 0))
C["sae2"] = add_girl("sae2", "sae", SAE_E, (0.05, 0.05, 0.07), True, seed=21)
EXTRA = {"g5": ("girl", "mina", Vector((2.45, -0.5, 0)), (0.1, 0.07, 0.05)),
         "b6": ("boy", "owner", Vector((-2.0, 0.75, 0)), (0.05, 0.05, 0.05))}
for k, (kind, face, p, hc) in EXTRA.items():
    C[k] = add_girl(k, face, p, hc, False, seed=len(k) * 7) if kind == "girl" else add_boy(k, face, p, hc)
PRESENT = ["yuih", "sae2", "g5", "b6"]

# ---------------------------------------------------------------- 廊下：「消えた」みんなが泣きながら帰っていく
WALK = {"w1": ("girl", "mio", (0.1, 0.08, 0.06)), "w2": ("girl", "mei", (0.05, 0.04, 0.05)), "kaih": ("boy", "yota", (0.07, 0.06, 0.06))}
for k, (kind, face, hc) in WALK.items():
    C[k] = add_girl(k, face, Vector((4.7, 2.0, 0)), hc, k == "w2", seed=len(k) * 5 + 1) if kind == "girl" else add_boy(k, face, Vector((4.7, 2.0, 0)), hc)
HX = 4.7; KSTOP = 4.6
hk = bpy.data.lights.new("hallkey", "AREA"); hk.size = 0.8; hk.energy = 45; hk.color = (1.0, 0.93, 0.85)
hko = bpy.data.objects.new("hallkey", hk); bpy.context.collection.objects.link(hko); hko.location = (4.25, 3.6, 2.0); W.aim(hko, (HX, KSTOP, 1.45))
def walker_y(k, t):
    if k == "w1": return 3.4 + 1.0 * (t - HALL)
    if k == "w2": return 3.3 + 0.9 * (t - HALL - 0.9)
    return min(KSTOP, 3.0 + 0.9 * (t - HALL - 0.6))
SUN = room["sun"].data; BG = bpy.context.scene.world.node_tree.nodes["Background"]
airm = bpy.data.materials.get("air"); PV = [n for n in airm.node_tree.nodes if n.type == "PRINCIPLED_VOLUME"][0]
# ---------------------------------------------------------------- カメラ
C0 = Vector((1.12, -2.98, 1.52))
cam = W.camera(tuple(C0), (3.96, 2.9, 1.05), lens=30, fstop=2.8)
cam.data.dof.use_dof = True
def vy(p, z): return Vector((p.x, p.y, z))
YH = vy(YUI_P2, 1.4); YF = vy(YUI_P2, 1.42)
CLOCKL = CLOCK + Vector((0, 0, -0.02)); SPKL = SPK + Vector((0, -0.1, -0.03)); HL = Vector((HX, KSTOP, 1.3))
def near(u): return C0.lerp(YH, u)
KEYS = [(0.0, C0, YH, 34), (0.3, C0, YF, 44), (CRACK, C0, YF, 46), (PA, C0, YF, 48),
        (SPKW + 0.12, C0, SPKL, 70), (SPKW + 0.42, C0, SPKL, 75), (SPKW + 0.56, C0, YF, 50), (5.6, C0, YF, 60),
        (6.05, C0, YH, 40), (HALL - 0.12, C0, YH, 44), (HALL + 0.12, C0, HL, 70), (HALLEND - 0.15, C0, HL, 80),
        (HALLEND + 0.1, C0, YH, 40), (OFFER, C0, YH, 46), (CLKGO - 0.12, C0, YF, 54),
        (CLKGO + 0.12, C0, CLOCKL, 95), (VOTE - 0.12, C0, CLOCKL, 110), (VOTE + 0.12, C0, YH, 40),
        (CARD, C0, YF, 48), (END + 1, C0, YF, 50)]
def camera(t):
    for (a, pa, la, na), (b, pb, lb, nb) in zip(KEYS, KEYS[1:]):
        if a <= t <= b:
            u = ease((t - a) / (b - a)); return pa.lerp(pb, u), la.lerp(lb, u), na + (nb - na) * u, 0.0
    return KEYS[-1][1], KEYS[-1][2], KEYS[-1][3], 0.0
# ---------------------------------------------------------------- 乱れ（バグ）の強さ
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
COUNTS = [COUNT0 + sum(0.95 * 0.9 ** j for j in range(k)) for k in range(8)]
def glitch(t):
    g = max(spike(t, CRACK, 1.0, 0.45), spike(t, COLD, 0.5, 0.25), spike(t, REVEAL, 0.85, 0.4), spike(t, HALL, 0.35, 0.25),
            spike(t, OFFER + 0.9, 0.8, 0.45), spike(t, CLKGO + 0.2, 0.6, 0.3), spike(t, CLKGO + 1.15, 0.5, 0.25), spike(t, CARD, 0.6, 0.35))
    f = int(t * FPS)
    if PA <= t < 5.6 and random.Random(f // 2 * 17 + 3).random() < 0.18: g = max(g, 0.35)          # 放送が乱れる
    if OFFER + 0.9 <= t < CLKGO and random.Random(f * 7 + 1).random() < 0.3: g = max(g, 0.4 + 0.3 * random.Random(f).random())
    for k, c_ in enumerate(COUNTS): g = max(g, spike(t, c_, 0.25 + 0.05 * k, 0.12))
    return min(1.0, g)
# ---------------------------------------------------------------- 表情
def ytalk(t):                     # 冒頭の放送は、ユイの口が動いている
    return mouth("yui", t) or (PA <= t < 5.8 and talking("ann", t) and int(t * 12) % 3 != 2)
def expr(who, t):
    if who == "yuih":
        tk = ytalk(t)
        if t < COLD: return "tearsadtalk" if tk else "tearsad"
        if t < HALL: return "coldtalk" if tk else "cold"
        if t < 19.3: return "sadtalk" if tk else "sad"
        if t < OFFER: return "tearsadtalk" if tk else "tearsad"
        return "tearsmiletalk" if tk else "tearsmile"
    if who == "kaih": return "sadtalk" if mouth("kaito", t) else "sad"
    return "sad"
def show_all(names, on):
    for n in names: show(C[n][0], on)
def place(t):
    show_all(PRESENT, True)
    door.location = DOOR_O + Vector((0, 0.86, 0)); gl.energy = 250
    # 時計：16:44 のまま → 動き出そうと震える
    a = 0.0
    if CLKGO + 0.2 <= t < VOTE: a = math.radians(1.2) * (1 if int((t - CLKGO) * 2) % 2 else -1)
    cf.rotation_euler = (math.pi / 2, a, math.pi)
    # 光：割れたあとは少し暗く
    d = ease((t - CRACK) / 0.6)
    PV.inputs["Density"].default_value = 0.003; PV.inputs["Color"].default_value = (1, 1, 1, 1)
    SUN.energy = 12.0 - 5.0 * d; SUN.color = (1.0, 0.55 - 0.1 * d, 0.28 - 0.06 * d); BG.inputs["Strength"].default_value = 2.5 - 0.9 * d
    kl.energy = 90 - 20 * d; kl.color = (1.0, 0.9, 0.8)
    g = glitch(t)
    jr = random.Random(int(t * FPS) * 7 + 3)
    yp = YUI_P2 + (Vector((jr.uniform(-0.12, 0.12), jr.uniform(-0.12, 0.12), 0)) if g > 0.45 and OFFER < t < CLKGO else Vector((0, 0, 0)))
    face_to(C["yuih"][0], yp, (C0.x, C0.y)); T.set_expr(C["yuih"][1], "hana", expr("yuih", t))
    face_to(C["sae2"][0], SAE_E, (VASE.x, VASE.y - 0.4)); C["sae2"][0].rotation_euler.x = -0.17; T.set_expr(C["sae2"][1], "sae", "tearsad" if False else "sad")
    for k, (kind, face, p_, hc) in EXTRA.items():
        if k == "g5": p_ = Vector((-0.9, 0.6, 0))                          # 扉の見通しをふさがない位置へ
        face_to(C[k][0], p_, (VASE.x, VASE.y)); T.set_expr(C[k][1], face, "sad")
    # 廊下を歩いて帰っていく（カイトだけ立ち止まって振り返る）
    inhall = HALL - 0.4 <= t < HALLEND + 0.3
    for k, (kind, face, hc) in WALK.items():
        show(C[k][0], inhall)
        y_ = walker_y(k, t); p_ = Vector((HX + (0.25 if k == "w2" else 0.0), y_, 0))
        r_ = C[k][0]
        if k == "kaih" and t >= 13.0:
            u = ease((t - 13.0) / 0.45); d0 = math.atan2(-0.0, 1.0); d1 = math.atan2(-(C0.x - HX), (C0.y - KSTOP))
            p_ = p_ + Vector((float(os.environ.get('KDX', '0')), float(os.environ.get('KDY', '-0.3')), 0)) * u
            r_.location = p_; r_.rotation_euler = (0, 0, d0 + (d1 - d0) * u)
        else:
            face_to(r_, p_, (p_.x, p_.y + 1.0))
            r_.location.z = 0.025 * abs(math.sin((t + len(k)) * 5.5))
        T.set_expr(C[k][1], face, expr(k, t))
    pos, look, lens, roll = camera(t)
    sway = Vector((0.006 * math.sin(t * 1.3), 0.004 * math.sin(t * 0.9), 0.005 * math.sin(t * 1.7)))
    yell = 0.03 * max(0.0, 1 - abs(t - 0.6) / 0.6) * math.sin(t * 60)
    tension = 0.006 * ease((t - COUNT0) / 6.0)
    shake = Vector((jr.uniform(-1, 1), jr.uniform(-1, 1), jr.uniform(-1, 1))) * (0.02 * g + abs(yell) + tension)
    cam.location = pos + sway + shake; W.aim(cam, look); cam.data.lens = lens
    cam.data.dof.focus_distance = max(0.3, (look - cam.location).length)
    imp = 0.0
    for a_, g_ in ((0.05, 0.5), (CRACK, 1.0), (REVEAL, 0.8), (REVEAL + 0.45, 0.6), (OFFER + 0.9, 0.6), (CLKGO + 0.2, 0.6), (CLKGO + 1.15, 0.4), (CARD, 0.5)):
        if t >= a_: imp = max(imp, max(0.0, 1 - (t - a_) / 0.5) * g_)
    for c_ in COUNTS:
        if t >= c_: imp = max(imp, max(0.0, 1 - (t - c_) / 0.25) * 0.3)
    white = 0.85 * max(0.0, 1 - abs(t - CRACK - 0.02) / 0.12)
    red = 0.0
    if t >= COUNT0: red = 0.15 + 0.35 * max([max(0.0, 1 - (t - c_) / 0.4) for c_ in COUNTS if t >= c_] + [0.0])
    crack = 0.0 if t < CRACK else (1.0 if t < 5.6 else max(0.0, 1 - (t - 5.6) / 1.2))
    return dict(t=t, kind="", edit=0.0, pov=True, dash=0.0, impact=imp, white=white, red=red, glitch=g, crack=crack)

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
