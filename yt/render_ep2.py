"""
yt/render_ep2.py ― YouTube 長編 第2話「店内での撮影は、ご遠慮ください」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep2.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep2] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep2_shots.py の SHOTS に書く
  ・第1話の render_ep1.py から、店・レイ・シン・ライト・カメラの組み方をそのまま使い、客（大入道・天邪鬼）を入れかえた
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
from ep2_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep2")); os.makedirs(OUT, exist_ok=True)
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

# ---- 大入道：灰色の僧衣・つるつる頭・首に数珠。とても大きい（天井 2.8m に頭がとどく）。やさしい
NC = {"blazer": (0.45, 0.46, 0.52), "pants": (0.45, 0.46, 0.52), "shirt": (0.92, 0.92, 0.94), "skin": (0.96, 0.84, 0.76)}
NYUDO_POSES = {"idle": None,
               "hide": {"R": ((-0.2, 0.22, 1.3), (-0.06, 0.2, 1.55)), "L": ((0.2, 0.22, 1.3), (0.06, 0.2, 1.55))},       # 両手で顔をかくす
               "hold": {"R": ((-0.16, 0.2, 1.1), (-0.04, 0.3, 1.2)), "L": ((0.16, 0.2, 1.1), (0.04, 0.3, 1.2))},         # 小さいものを両手で
               "reach": {"R": ((-0.24, 0.05, 1.65), (-0.2, 0.15, 1.95))},                                              # 天井へ手をのばす
               "pick": {"R": ((-0.2, 0.3, 1.0), (-0.08, 0.5, 0.85)), "L": ((0.2, 0.3, 1.0), (0.08, 0.5, 0.85))},         # 床のものを拾う
               "wave": {"R": ((-0.3, 0.08, 1.4), (-0.35, 0.1, 1.65))}}                                                # 小さく手をふる
NYUDO = {}
BEADM = mat("nyudo_beads", (0.35, 0.18, 0.12), gloss=0.5)
for pn, arms in NYUDO_POSES.items():
    nm = "nyudo_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.9, 0.8, 0.72), face="yota", arms=arms)[0]; recolor(r_, NC, hair_gloss=False)
    for o in list(r_.children):                                                       # つるつる頭（髪を消す）
        if o.name.startswith((nm + "_hair", nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.26, radius2=0.17, depth=0.86, location=(0, 0, 0.47), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = nm + "_robe"; o.scale = (1.0, 0.85, 1.0); bpy.ops.object.shade_smooth()          # 僧衣のすそ（床まで）
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    for k in range(18):                                                                # 首の数珠
        a = 2 * math.pi * k / 18
        o = sph(nm + "_bead", 0.018, BEADM); o.parent = r_; o.location = (0.13 * math.cos(a), 0.11 * math.sin(a) + 0.02, 1.36 - 0.06 * max(0, math.sin(a)))
    NYUDO[pn] = r_
# ---- 天邪鬼（迷惑系配信者）：黒いパーカー・オレンジの内側・黒い帽子・帽子から小さな赤い角2本・自撮り棒とスマホ
AC = {"blazer": (0.14, 0.14, 0.17), "pants": (0.22, 0.22, 0.28), "shirt": (0.98, 0.55, 0.15), "skin": (0.96, 0.8, 0.74)}
AMA_POSES = {"idle": None,
             "film": {"R": ((-0.22, 0.25, 1.3), (-0.15, 0.45, 1.5))},                                               # 自撮り棒を前に
             "point": {"R": ((-0.22, 0.26, 1.3), (-0.2, 0.56, 1.42))},
             "push": {"R": ((-0.2, 0.3, 1.25), (-0.12, 0.6, 1.25)), "L": ((0.2, 0.3, 1.25), (0.12, 0.6, 1.25))},          # つきとばす
             "phone": {"R": ((-0.2, 0.22, 1.15), (-0.07, 0.32, 1.3))},                                             # スマホを見る
             "panic": {"R": ((-0.3, 0.08, 1.45), (-0.16, 0.05, 1.72)), "L": ((0.3, 0.08, 1.45), (0.16, 0.05, 1.72))}}      # 頭をかかえる
AMA = {}
CAPM = mat("ama_cap", (0.08, 0.08, 0.1)); CAPR = mat("ama_capr", (0.85, 0.15, 0.18)); HORNM = mat("ama_horn", (0.85, 0.2, 0.18), gloss=0.4)
for pn, arms in AMA_POSES.items():
    nm = "ama_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.2, 0.15, 0.12), face="yota", arms=arms)[0]; recolor(r_, AC, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith(nm + "_bang"): o.hide_render = True; o.name = "hidden_" + o.name
    o = sph(nm + "_cap", 0.142, CAPM, (1.0, 1.05, 0.62)); o.parent = r_; o.location = (0, -0.015, 1.66)                 # 野球帽（丸い頭の部分＋前のつば）
    o = ST.bx(nm + "_brim", (0, 0, 0), (0.2, 0.13, 0.014), CAPR, 0.004); o.parent = r_; o.location = (0, 0.15, 1.655); o.rotation_euler = (math.radians(-8), 0, 0)
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.022, radius2=0.0, depth=0.09); o = bpy.context.object; o.name = nm + "_horn"
        o.data.materials.append(HORNM); o.parent = r_; o.location = (0.08 * sd, -0.02, 1.74); o.rotation_euler = (0, math.radians(18 * sd), 0)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.17, radius2=0.15, depth=0.2, location=(0, 0, 0.9), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = nm + "_hem"; o.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()            # パーカーのすそ
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    AMA[pn] = r_
STICK = empty("prop_stick")
o = cyl("prop_stick_rod", 0.007, 0.5, mat("stick_m", (0.15, 0.15, 0.17), gloss=0.6), 10); o.parent = STICK; o.location = (0, 0, 0.25)
PHONE = ST.bx("prop_phone", (0, 0, 0), (0.075, 0.01, 0.15), mat("phone_m", (0.1, 0.1, 0.12), gloss=0.7), 0.006)
o = ST.bx("prop_phone_scr", (0, 0, 0), (0.065, 0.002, 0.135), ST.emat("phone_scr", (0.55, 0.75, 1.0), 1.5)); o.parent = PHONE; o.location = (0, -0.007, 0)
# ---- ミニプリン（カップ・黄色・茶色のカラメル・白い底）と、つぶれたプリン
def pudding(name):
    e = empty(name)
    o = cyl(name + "_body", 0.03, 0.04, mat("pud_y", (0.98, 0.82, 0.35)), 20); o.parent = e; o.location = (0, 0, 0.02)
    o = cyl(name + "_top", 0.025, 0.008, mat("pud_c", (0.45, 0.22, 0.08), gloss=0.6), 20); o.parent = e; o.location = (0, 0, 0.044)
    o = cyl(name + "_base", 0.033, 0.006, mat("pud_b", (0.97, 0.97, 0.97)), 20); o.parent = e; o.location = (0, 0, 0.003)
    return e
PUD = pudding("prop_pud")
SQUASH = empty("prop_squash")
o = cyl("prop_squash_y", 0.07, 0.006, mat("pud_y2", (0.98, 0.82, 0.35)), 24); o.parent = SQUASH; o.scale = (1.3, 0.9, 1)
o = cyl("prop_squash_c", 0.03, 0.008, mat("pud_c2", (0.45, 0.22, 0.08)), 16); o.parent = SQUASH; o.location = (0.02, 0.01, 0.002)
o = cyl("prop_squash_cup", 0.033, 0.03, mat("pud_b2", (0.97, 0.97, 0.97)), 20); o.parent = SQUASH; o.location = (-0.09, 0.05, 0.015); o.rotation_euler = (math.radians(90), 0, 0.6)
SPOON = ST.bx("prop_spoon", (0, 0, 0), (0.008, 0.002, 0.06), mat("spoon_m", (0.95, 0.95, 0.97), gloss=0.8), 0.002)
MANUAL = empty("prop_manual")                                           # マニュアル（文字は入れない。中身は差しこみのコマで見せる）
for sx in (-1, 1):
    o = ST.bx("prop_manual_c", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (0.062 * sx, 0, 0); o.rotation_euler = (0, math.radians(12 * sx), 0)
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
# ---- 防犯カメラ（天井のドーム）
DOME = empty("cam_dome")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, segments=24, ring_count=12); o = bpy.context.object; o.name = "cam_dome_glass"
o.scale = (1, 1, 0.7); o.data.materials.append(mat("dome_m", (0.08, 0.08, 0.1), gloss=0.9)); o.parent = DOME; bpy.ops.object.shade_smooth()
o = cyl("cam_dome_base", 0.11, 0.02, mat("dome_b", (0.92, 0.92, 0.92)), 24); o.parent = DOME; o.location = (0, 0, 0.06)
DOME.location = (0.9, 2.2, ST.ZC - 0.07)
# ---- 次回予告：狐の耳のシルエット
TALL, _ = T.girl("tall", (0, 0, 0), hair=(0.02, 0.02, 0.02), face="toki", ponytail=False)
for sd in (-1, 1):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.06, radius2=0.0, depth=0.16); o = bpy.context.object; o.name = "tall_ear"
    o.parent = TALL; o.location = (0.09 * sd, -0.02, 1.62); o.rotation_euler = (0, math.radians(16 * sd), 0)
for o in objs(TALL):
    if o.type == "MESH":
        o.data.materials.clear(); o.data.materials.append(mat("sil_black", (0.02, 0.02, 0.03)))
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
BLOBS = {k: blob("blob_" + k, 0.45 if k != "nyudo" else 0.75) for k in ("rei", "shin", "nyudo", "ama")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "nyudo_", "ama_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_squash", "cam_dome"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "ama_")): return 0.0045
    if n.startswith("nyudo_"): return 0.0035
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
NYUDO_FACE = {pn: bpy.data.materials["nyudo_%s_facemat" % pn] for pn in NYUDO}
AMA_FACE = {pn: bpy.data.materials["ama_%s_facemat" % pn] for pn in AMA}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()

HEAD_Z = {"rei": 1.44, "shin": 1.57, "nyudo": 1.57, "ama": 1.57, "tall": 1.44}   # モデルの中での頭の高さ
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
    return M @ V((0, 0, HEAD_Z[who]))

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
    c = STATE.get("nyudo")
    for pn, r_ in NYUDO.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 1.68); c.setdefault("bow", 16)
            r_.matrix_world = char_M("nyudo", c); set_face(NYUDO_FACE[pn], AY("face_nyudo_%s.png" % c.get("face", "base")))
    c = STATE.get("ama")
    for pn, r_ in AMA.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.92)
            r_.matrix_world = char_M("ama", c); set_face(AMA_FACE[pn], AY("face_ama_%s.png" % c.get("face", "base")))
    # 天邪鬼の自撮り棒とスマホ
    show(STICK, False); show(PHONE, False)
    if c:
        am = char_M("ama", c); pose = c.get("pose", "idle")
        if pose == "film":
            hand = V((-0.15, 0.45, 1.5)); tip = V((-0.05, 0.85, 1.72))
            d = tip - hand
            show(STICK, True); STICK.matrix_world = am @ Matrix.Translation(hand) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal(V((1, 1, d.length / 0.5, 1)))
            show(PHONE, True); PHONE.matrix_world = am @ Matrix.Translation(tip) @ Matrix.Rotation(math.pi, 4, "Z")
        elif pose in ("phone", "idle", "point", "panic") and c.get("phone", pose == "phone"):
            show(PHONE, True); PHONE.matrix_world = am @ Matrix.Translation(V((-0.07, 0.35, 1.32))) @ Matrix.Rotation(math.radians(-25), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.33, 1.23)), "give": V((-0.1, 0.44, 1.3)), "book": V((0, 0.36, 1.24))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "X")
    pr = sp.get("props", {})
    place_prop(PUD, pr.get("pud"))
    place_prop(SQUASH, pr.get("squash"))
    place_prop(SPOON, pr.get("spoon"), 30)
    place_prop(MANUAL, pr.get("manual"), -50)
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
    lv = {"normal": 1.0, "dim": 0.35, "curse": 0.3, "dark": 0.08, "night": 0.6}[mode]
    for o in CEIL: o.data.energy = 70 * lv
    for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * max(0.05, lv)
    HOT.data.energy = 40 * max(lv, 0.3)
    bc = STATE.get("ama")
    if bc and mode in ("curse", "dark", "dim"):
        GLOW.location = char_M("ama", bc) @ V((0, 0.4, 1.3))
        GLOW.data.color = (0.55, 0.42, 0.75); GLOW.data.energy = {"curse": 260, "dark": 200}.get(mode, 60)
    else: GLOW.data.energy = 0
    BG.inputs["Strength"].default_value = {"dark": 0.3, "curse": 0.5}.get(mode, 1.0)
    RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
    RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
    RIM.data.color = (0.7, 0.55, 1.0) if mode in ("curse", "dark") else (1.0, 0.8, 0.6)
    RIM.data.energy = 160 * (0.6 if mode in ("curse", "dark") else 1.0)
    KEY.data.energy = 2.2 * {"dim": 0.5, "curse": 0.35, "dark": 0.15}.get(mode, 1.0)
    KEY.data.color = (0.8, 0.7, 1.0) if mode == "curse" else (0.92, 0.96, 1.0)
    dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else V((0, 1, 0))
    dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
    KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()

def meta(sp):
    out = {"chars": {}, "imp": 0.0, "focus": False, "speed": False}
    bpy.context.view_layer.update()
    for who in ("rei", "shin", "nyudo", "ama", "tall"):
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
