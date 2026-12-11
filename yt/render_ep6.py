"""
yt/render_ep6.py ― YouTube 長編 第6話「食べかけを、返品させろ」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep6.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep6] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep6_shots.py の SHOTS に書く
  ・第5話の render_ep5.py から、客（猫又）と小物を入れかえ、第3話の子だぬきをもどした
  ・描いた絵の横に <名前>.json（人物の頭の画面上の位置）を書く → 吹き出しの位置合わせに使う
  ・EEVEE はときどき落ちるので、yt/run_stills.sh で「全部そろうまで再開」する
  ショート版のファイル（kb6_store.py・s3_toon.py・anime6.py・blk_hair.py・s3_assets）は読むだけで、書きかえない。
"""
import os, sys, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from ep6_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep6")); os.makedirs(OUT, exist_ok=True)
ONLY = [x for x in arg("--only", "").split(",") if x]
FORCE = "--force" in sys.argv
STAGE = "light"
sc = W.reset(4, res=(int(1920 * RS), int(1080 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(ROOT, "s3_assets", n)
AY = lambda n: os.path.join(HERE, "assets", n)

# ================================================================ 店（ショート版と同じ店）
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
    "give": HOLD,                                                                   # 両手で差し出す
    "point": {"R": ((-0.25, 0.16, 1.22), (-0.46, 0.4, 1.26))},                      # 右手で「あちらです」
    "stop": {"L": ((0.3, 0.12, 1.16), (0.52, 0.22, 1.02))},                         # 左手で、となりの肩を止める
    "manual": {"R": ((-0.17, 0.2, 1.08), (-0.07, 0.33, 1.2)), "L": ((0.17, 0.2, 1.08), (0.07, 0.33, 1.2))},   # マニュアルを開く
    "take": {"R": ((-0.2, 0.26, 1.3), (-0.12, 0.58, 1.32))},                        # すっと取り返す
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "wallet": {"R": ((-0.2, 0.22, 1.12), (-0.08, 0.38, 1.18)), "L": ((0.2, 0.22, 1.12), (0.08, 0.38, 1.18))},
              "fist": {"R": ((-0.24, 0.16, 1.2), (-0.12, 0.22, 1.4)), "L": ((0.24, 0.16, 1.2), (0.12, 0.22, 1.4))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]

def mat(name, col, **k): return ST.cmat(name, col, **k)
def cyl(name, r, h, m, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def sph(name, r, m, sc_=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12); o = bpy.context.object; o.name = name
    o.scale = sc_; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def empty(name):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); return e

def clear_mat(name, col, alpha, m=None):
    m = m or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = 0.9
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m

# ---- 猫又（ねこまた）：黒い着物に金の帯・銀色の髪・ねこの耳・しっぽが２本（いつも見えている）
NC = {"blazer": (0.12, 0.1, 0.14), "skirt": (0.12, 0.1, 0.14), "shirt": (0.95, 0.9, 0.85), "ribbon": (0.95, 0.75, 0.3), "skin": (1.0, 0.92, 0.88)}
NEKO_POSES = {"idle": None,
              "slam": {"R": ((-0.2, 0.26, 1.02), (-0.16, 0.46, 0.98)), "L": ((0.2, 0.26, 1.02), (0.16, 0.46, 0.98))},     # カウンターに手（弁当をたたきつける）
              "point": {"R": ((-0.22, 0.24, 1.2), (-0.18, 0.52, 1.3))},
              "paw": {"R": ((-0.22, 0.2, 1.35), (-0.16, 0.3, 1.52)), "L": ((0.22, 0.2, 1.35), (0.16, 0.3, 1.52))},       # ねこの手（ひっかくポーズ）
              "hold": {"R": ((-0.16, 0.24, 1.1), (-0.04, 0.36, 1.16)), "L": ((0.16, 0.24, 1.1), (0.04, 0.36, 1.16))},
              "cry": {"R": ((-0.2, 0.2, 1.3), (-0.07, 0.17, 1.55)), "L": ((0.2, 0.2, 1.3), (0.07, 0.17, 1.55))}}
NEKO = {}
EARN = mat("neko_ear", (0.85, 0.85, 0.9)); EARNI = mat("neko_earin", (1.0, 0.75, 0.8)); TAILN = mat("neko_tail", (0.82, 0.82, 0.88)); TAILT = mat("neko_tailtip", (0.2, 0.18, 0.22))
for pn, arms in NEKO_POSES.items():
    nm = "neko_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.82, 0.82, 0.88), face="toki", ponytail=False, arms=arms); recolor(r_, NC)
    H.upgrade(r_, nm, [m for o in r_.children if o.name.startswith(nm + "_hair") for m in o.data.materials][0], seed=11)
    for o in list(r_.children):
        if o.name.startswith((nm + "_skirt", nm + "_sock", nm + "_leg")): o.hide_render = True; o.name = "hidden_" + o.name
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.25, radius2=0.15, depth=0.8, location=(0, 0, 0.44), end_fill_type="NOTHING")   # 着物のすそ
    o = bpy.context.object; o.name = nm + "_kimono"; o.scale = (1.0, 0.85, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    o = cyl(nm + "_obi", 0.165, 0.08, mat("neko_obi", (0.95, 0.75, 0.3)), 24); o.parent = r_; o.location = (0, 0, 0.86); o.scale = (1.0, 0.85, 1.0)
    o = sph(nm + "_bell", 0.03, mat("neko_bell", (0.98, 0.82, 0.2), gloss=0.8)); o.parent = r_; o.location = (0, 0.12, 1.3)   # 首の鈴
    for sd in (-1, 1):                                                 # ねこの耳（丸みのある三角）
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.065, radius2=0.008, depth=0.13); o = bpy.context.object; o.name = nm + "_ear"
        o.data.materials.append(EARN); o.parent = r_; o.location = (0.1 * sd, -0.01, 1.6); o.rotation_euler = (math.radians(-8), math.radians(18 * sd), 0)
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.04, radius2=0.004, depth=0.09); o = bpy.context.object; o.name = nm + "_earin"
        o.data.materials.append(EARNI); o.parent = r_; o.location = (0.1 * sd, 0.012, 1.595); o.rotation_euler = (math.radians(-8), math.radians(18 * sd), 0)
        cu_ = bpy.data.curves.new(nm + "_tailc", "CURVE"); cu_.dimensions = "3D"; cu_.bevel_depth = 0.035; cu_.bevel_resolution = 3
        sp_ = cu_.splines.new("POLY"); sp_.points.add(11)                 # しっぽ（２本・体の後ろで、ゆるく曲がって上を向く）
        for k in range(12):
            a = k / 11; sp_.points[k].co = (sd * (0.06 + 0.16 * math.sin(a * 1.7)), -0.2 - 0.1 * math.sin(a * 2.6), 0.62 + 0.62 * a, 1)
            sp_.points[k].radius = 1.0 - 0.45 * a
        o = bpy.data.objects.new(nm + "_tail", cu_); bpy.context.collection.objects.link(o); cu_.materials.append(TAILN)
        bpy.context.view_layer.objects.active = o
        for x in bpy.context.selected_objects: x.select_set(False)
        o.select_set(True); bpy.ops.object.convert(target="MESH"); bpy.ops.object.shade_smooth(); o.parent = r_
    NEKO[pn] = r_
# ---- 子だぬき（第3話の再登場）：小さい・丸い耳・頭に葉っぱ・しましまのしっぽ
TC = {"blazer": (0.98, 0.78, 0.25), "pants": (0.35, 0.3, 0.45), "shirt": (0.98, 0.98, 0.98), "skin": (1.0, 0.9, 0.82)}
TAN_POSES = {"idle": None,
             "hold": {"R": ((-0.16, 0.2, 1.1), (-0.04, 0.3, 1.2)), "L": ((0.16, 0.2, 1.1), (0.04, 0.3, 1.2))},
             "cry": {"R": ((-0.2, 0.2, 1.3), (-0.07, 0.17, 1.55)), "L": ((0.2, 0.2, 1.3), (0.07, 0.17, 1.55))},
             "happy": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
TAN = {}
BROWN = mat("tan_brown", (0.55, 0.38, 0.22)); DARKB = mat("tan_dark", (0.25, 0.17, 0.1)); LEAFM = mat("leaf_m", (0.3, 0.7, 0.25))
for pn, arms in TAN_POSES.items():
    nm = "tan_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.45, 0.3, 0.18), face="yota", arms=arms)[0]; recolor(r_, TC, hair_gloss=False)
    for sd in (-1, 1):
        o = sph(nm + "_ear", 0.05, BROWN, (1.0, 0.6, 1.0)); o.parent = r_; o.location = (0.11 * sd, -0.02, 1.7)
    o = sph(nm + "_leaf", 0.07, LEAFM, (0.6, 1.2, 0.15)); o.parent = r_; o.location = (0, 0.02, 1.73); o.rotation_euler = (0.2, 0.3, 0.5)
    tail = empty(nm + "_tailroot"); tail.parent = r_; tail.location = (0, -0.15, 0.85)
    for k in range(4):
        o = sph(nm + "_tail", 0.085 - k * 0.006, BROWN if k % 2 == 0 else DARKB, (1, 1, 0.8)); o.parent = tail; o.location = (0, -0.06 - 0.07 * k, -0.05 + 0.08 * k)
    TAN[pn] = r_

# ---- 小物：焼き魚弁当（ふた・魚・ごはん）・半分食べた弁当・はかり・返品の伝票の束・いなり寿司・お箸・小皿・お金
def bento(name, half=False):
    e = empty(name)
    o = ST.bx(name + "_box", (0, 0, 0), (0.24, 0.17, 0.04), mat("bento_box", (0.15, 0.15, 0.17)), 0.006); o.parent = e; o.location = (0, 0, 0.02)
    o = ST.bx(name + "_rice", (0, 0, 0), (0.1 if not half else 0.05, 0.15, 0.02), mat("bento_rice", (0.98, 0.98, 0.95))); o.parent = e; o.location = (-0.055 if not half else -0.08, 0, 0.042)
    f = sph(name + "_fish", 0.04, mat("bento_fish", (0.85, 0.55, 0.3)), (1.3 if not half else 0.65, 0.7, 0.35)); f.parent = e; f.location = (0.06 if not half else 0.03, 0.02, 0.045)
    if half:
        b = ST.bx(name + "_bones", (0, 0, 0), (0.08, 0.006, 0.006), mat("bento_bone", (0.95, 0.93, 0.88))); b.parent = e; b.location = (0.08, -0.02, 0.046)
    return e
BENTO = bento("prop_bento"); HALF = bento("prop_half", True)
SCALE = empty("prop_scale")                                              # はかり（デジタル表示）
o = ST.bx("prop_scale_body", (0, 0, 0), (0.26, 0.22, 0.05), mat("scale_m", (0.85, 0.86, 0.88), gloss=0.4), 0.01); o.parent = SCALE; o.location = (0, 0, 0.025)
o = ST.bx("prop_scale_plate", (0, 0, 0), (0.24, 0.18, 0.01), mat("scale_pl", (0.75, 0.76, 0.8), gloss=0.7), 0.004); o.parent = SCALE; o.location = (0, 0.01, 0.055)
o = ST.bx("prop_scale_disp", (0, 0, 0), (0.12, 0.012, 0.035), ST.emat("scale_disp", (0.4, 1.0, 0.6), 2.0), 0.002); o.parent = SCALE; o.location = (0, -0.112, 0.03)
SLIPS = empty("prop_slips")                                              # 返品の伝票の束
for k in range(14):
    o = ST.bx("prop_slip", (0, 0, 0), (0.1, 0.15, 0.003), mat("slip_m", (1.0, 0.97, 0.9) if k % 2 else (1.0, 0.9, 0.9))); o.parent = SLIPS
    o.location = (0.004 * math.sin(k), 0.003 * math.cos(k * 1.7), 0.0035 * k); o.rotation_euler = (0, 0, math.radians(5 * math.sin(k * 2.3)))
def inari(name):
    e = empty(name)
    o = sph(name + "_body", 0.045, mat("inari_m", (0.72, 0.45, 0.18), gloss=0.3), (1.3, 0.8, 0.7)); o.parent = e; o.location = (0, 0, 0.03)
    return e
INARI = inari("prop_inari"); INARIH = empty("prop_inarih")                # 半分かじられたいなり寿司
o = sph("prop_inarih_body", 0.045, mat("inari_m", (0.72, 0.45, 0.18), gloss=0.3), (0.65, 0.8, 0.7)); o.parent = INARIH; o.location = (0.03, 0, 0.03)
HASHI = empty("prop_hashi")                                              # お箸２膳
for k in range(4):
    o = cyl("prop_hashi_s", 0.004, 0.2, mat("hashi_m", (0.9, 0.82, 0.62)), 6); o.parent = HASHI
    o.rotation_euler = (0, math.pi / 2, 0); o.location = (0, -0.03 + 0.02 * k + (0.02 if k > 1 else 0), 0.005)
PLATE = cyl("prop_plate", 0.07, 0.012, mat("plate_m", (0.97, 0.97, 0.95), gloss=0.5), 24)    # 小皿
CUP = empty("prop_cup")                                                  # お茶（紙コップ）
o = cyl("prop_cup_b", 0.035, 0.09, mat("cup_m", (0.98, 0.96, 0.92)), 16); o.parent = CUP; o.location = (0, 0, 0.045)
o = cyl("prop_cup_t", 0.032, 0.005, mat("tea_m", (0.55, 0.7, 0.3)), 16); o.parent = CUP; o.location = (0, 0, 0.085)
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
COINS = []
for k in range(12):
    o = cyl("prop_coin%d" % k, 0.0115, 0.0035, mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7), 20); COINS.append(o)
MANUAL = empty("prop_manual")
for sx in (-1, 1):
    o = ST.bx("prop_manual_c", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (0.062 * sx, 0, 0); o.rotation_euler = (0, math.radians(12 * sx), 0)
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
SCRATCH = empty("prop_scratch")                                          # カウンターのひっかき傷（３本）
for k in range(3):
    o = ST.bx("prop_scratch_l", (0, 0, 0), (0.012, 0.22, 0.002), mat("scratch_m", (0.4, 0.25, 0.15))); o.parent = SCRATCH; o.location = (0.035 * (k - 1), 0, 0); o.rotation_euler = (0, 0, math.radians(12))
CLOCK = empty("wallclock")
o = cyl("wallclock_face", 0.2, 0.03, mat("clock_face", (0.98, 0.98, 0.96)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0)
o = cyl("wallclock_rim", 0.215, 0.025, mat("clock_rim", (0.2, 0.2, 0.22)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0.008, 0)
o = ST.bx("wallclock_h", (0, 0, 0), (0.025, 0.01, 0.11), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0.035, -0.025, 0.03); o.rotation_euler = (0, math.radians(60), 0)
o = ST.bx("wallclock_m", (0, 0, 0), (0.018, 0.01, 0.16), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0, -0.03, 0.075)
CLOCK.location = (-0.9, 4.42, 2.1)
# ---- 次回予告：ざるを持った、背の低い老人（小豆洗いのシルエット）
TALL = empty("tall"); SIL = mat("sil_black", (0.02, 0.02, 0.03))
o = sph("tall_body", 0.3, SIL, (0.9, 0.8, 1.1)); o.parent = TALL; o.location = (0, 0, 0.45)
o = sph("tall_head", 0.2, SIL, (1, 1, 1.05)); o.parent = TALL; o.location = (0, 0.05, 0.92)
o = cyl("tall_zaru", 0.26, 0.08, SIL, 24); o.parent = TALL; o.location = (0, 0.35, 0.55); o.rotation_euler = (math.radians(20), 0, 0)
for sd in (-1, 1):
    o = sph("tall_eye", 0.03, mat("sil_eye", (0.95, 0.9, 0.6)), (1.3, 0.4, 0.8)); o.parent = TALL; o.location = (0.07 * sd, 0.24, 0.95)
for k in range(10):
    o = sph("tall_bean", 0.025, mat("sil_bean", (0.55, 0.12, 0.12)), (1, 1, 0.8)); o.parent = TALL; o.location = (0.15 * math.cos(k * 2.1), 0.35 + 0.12 * math.sin(k * 2.1), 0.62)

PROPS = [o for o in bpy.data.objects if o.name.startswith("prop_")]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False

# ================================================================ ライト（第23話と同じ組み方）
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
GLOW = light("POINT", "glow", (0, 0, 1), 0, (0.55, 0.4, 0.8), LIGHT_RIG); GLOW.data.use_shadow = False; GLOW.data.shadow_soft_size = 0.4
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
for o in SHADE_RIG: o.hide_render = True
BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOBS = {k: blob("blob_" + k, {"tan": 0.3}.get(k, 0.45)) for k in ("rei", "shin", "neko", "tan")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "neko_", "tan_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "prop_hashi", "prop_scratch"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith("neko_"): return 0.0045
    if n.startswith("tan_"): return 0.006
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
NEKO_FACE = {pn: bpy.data.materials["neko_%s_facemat" % pn] for pn in NEKO}
TAN_FACE = {pn: bpy.data.materials["tan_%s_facemat" % pn] for pn in TAN}
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()

HEAD_Z = {"rei": 1.44, "shin": 1.57, "neko": 1.44, "tan": 1.57, "tall": 0.95}   # モデルの中での頭の高さ
def vec2(p): return V((p[0], p[1], 0))
def char_M(who, c):
    p = vec2(c["p"]); lk = c.get("look", (p.x, p.y - 1))
    if isinstance(lk, str): lk = STATE[lk]["p"]
    d = vec2(lk) - p; d = d.normalized() if d.length > 1e-4 else V((0, -1, 0))
    if "turn" in c: d = Matrix.Rotation(math.radians(c["turn"]), 3, "Z") @ d
    z = c.get("z", 0.0); s_ = c.get("scale", 1.0)
    bow = math.radians(c.get("bow", 0.0)); hip = 0.95 * s_
    M = Matrix.Translation(p + V((0, 0, z))) @ rot_to(d) @ Matrix.Translation(V((0, 0, hip))) @ Matrix.Rotation(-bow, 4, "X") @ Matrix.Translation(V((0, 0, -hip)))
    if c.get("tilt"): M = M @ Matrix.Translation(V((0, 0, hip))) @ Matrix.Rotation(math.radians(c["tilt"]), 4, "Y") @ Matrix.Translation(V((0, 0, -hip)))
    return M @ Matrix.Diagonal(V((s_, s_, s_, 1)))
def head_world(who):
    c = STATE.get(who)
    if not c: return None
    M = char_M(who, c)
    hz = HEAD_Z[who]
    return M @ V((0, 0, hz))

STATE = {}
def stage(sp):
    global STATE
    STATE = sp.get("chars", {})
    for o, p0, d in DOORS: o.location = p0 + V((0, 0, 1.15))
    # レイ
    c = STATE.get("rei")
    for pn, r_ in REI.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on: r_.matrix_world = char_M("rei", c); set_face(REI_FACE[pn], A("face_toki_%s.png" % c.get("face", "cold")))
    c = STATE.get("shin")
    for pn, r_ in SHIN.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on: r_.matrix_world = char_M("shin", c); set_face(SHIN_FACE[pn], A("face_yota_%s.png" % c.get("face", "base")))
    for key, RIG, FACE, fname in (("neko", NEKO, NEKO_FACE, "nekomata"), ("tan", TAN, TAN_FACE, "tanuki")):
        c = STATE.get(key)
        for pn, r_ in RIG.items():
            on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
            if on:
                if key == "tan": c.setdefault("scale", 0.74)
                r_.matrix_world = char_M(key, c); set_face(FACE[pn], AY("face_%s_%s.png" % (fname, c.get("face", "base"))))
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.36, 1.18)), "give": V((0, 0.5, 1.3)), "book": V((0, 0.36, 1.24)),
                   "slam": V((-0.12, 0.5, 0.99)), "thold": V((0, 0.33, 1.23))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    for o, key in ((BENTO, "bento"), (HALF, "half"), (SCALE, "scale"), (SLIPS, "slips"), (INARI, "inari"), (INARIH, "inarih"), (HASHI, "hashi"),
                   (PLATE, "plate"), (TRAY, "tray"), (SCRATCH, "scratch"), (CUP, "cup")):
        place_prop(o, pr.get(key))
    place_prop(MANUAL, pr.get("manual"), -50)
    cn = pr.get("coins")
    for k, o in enumerate(COINS):
        o.hide_render = cn is None
        if cn is not None: o.location = (cn[0] + 0.03 * (k // 4 - 1), cn[1], cn[2] + 0.004 * (k % 4) + 0.002)
    c = STATE.get("tall")
    show(TALL, c is not None)
    if c: TALL.matrix_world = char_M("tall", c)
    # 丸影
    for k, o in BLOBS.items():
        cc = STATE.get(k); o.hide_render = cc is None or cc.get("z", 0) < -0.05
        if cc: o.location = (cc["p"][0], cc["p"][1], 0.003)
    # カメラ
    cm = sp["cam"]
    if cm[0] == "cu":                                     # ("cu", 人, 向き(人→カメラの方向の目標), 距離, 横, 上, レンズ, 注視点の上下)
        _, who, tgt, dist, side, up, lens = cm[:7]; dz = cm[7] if len(cm) > 7 else 0.0
        h = head_world(who)
        t_ = STATE[tgt]["p"] if isinstance(tgt, str) else tgt
        d = vec2(t_) - V((h.x, h.y, 0)); d = d.normalized(); pp = V((-d.y, d.x, 0))
        cp = h + d * dist + pp * side + V((0, 0, up)); look = h + V((0, 0, -0.03 + 0.3 * dz ))   # 横長なので、頭を切らないよう下げすぎない（透明人間は帽子の分）
        if len(cm) > 8: look = look + pp * cm[8]
    else:
        _, cp, look, lens = cm; cp, look = V(cp), V(look)
    aim(cam, cp, look); cam.data.lens = lens
    # 明かり
    mode = sp.get("light", "normal")
    lv = {"normal": 1.0, "dim": 0.35, "curse": 0.3, "dark": 0.08, "night": 0.6, "uv": 0.2}[mode]
    for o in CEIL: o.data.energy = 70 * lv
    for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * max(0.05, lv)
    HOT.data.energy = 40 * max(lv, 0.3)
    bc = STATE.get("neko")
    if bc and mode in ("curse", "dark", "dim", "uv"):
        GLOW.location = char_M("neko", bc) @ V((0, 0.4, 1.3))
        GLOW.data.color = (0.55, 0.42, 0.75); GLOW.data.energy = {"curse": 260, "dark": 200}.get(mode, 60)
    else: GLOW.data.energy = 0
    BG.inputs["Strength"].default_value = {"dark": 0.3, "curse": 0.5}.get(mode, 1.0)
    RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
    RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
    RIM.data.color = (0.7, 0.55, 1.0) if mode in ("curse", "dark", "uv") else (1.0, 0.8, 0.6)
    RIM.data.energy = 160 * (0.6 if mode in ("curse", "dark") else 1.0)
    KEY.data.energy = 2.2 * {"dim": 0.5, "curse": 0.35, "dark": 0.15}.get(mode, 1.0)
    KEY.data.color = (0.8, 0.7, 1.0) if mode in ("curse", "uv") else (0.92, 0.96, 1.0)
    dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else V((0, 1, 0))
    dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
    KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()

def meta(sp):
    out = {"chars": {}, "imp": 0.0, "focus": False, "speed": False}
    bpy.context.view_layer.update()
    for who in ("rei", "shin", "neko", "tan", "tall"):
        h = head_world(who)
        if h is None: continue
        v = world_to_camera_view(sc, cam, h)
        out["chars"][who] = {"x": round(v.x, 4), "y": round(1 - v.y, 4), "z": round(v.z, 3)}
    return out

names = ONLY or list(SHOTS)
for nm in names:
    path = os.path.join(OUT, nm + ".png")
    if os.path.exists(path) and not FORCE: continue
    sp = SHOTS[nm]
    stage(sp)
    json.dump(meta(sp), open(os.path.join(OUT, nm + ".json"), "w"))
    tmp = os.path.join(OUT, nm + "_tmp.png")
    sc.render.filepath = tmp
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    print("still %s %.1fs" % (nm, time.time() - t0), flush=True)
print("ALL_STILLS_DONE")
