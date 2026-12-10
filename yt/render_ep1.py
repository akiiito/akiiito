"""
yt/render_ep1.py ― YouTube 長編 第1話「お客様は、神様ですか？」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep1.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep1] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep1_shots.py の SHOTS に書く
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
from ep1_shots import SHOTS, P

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep1")); os.makedirs(OUT, exist_ok=True)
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

# ---- 貧乏神（自称・神様）：ボロボロの着物（つぎはぎ）・白髪・白いまゆとひげ・やぶれたうちわ。少し猫背で小柄
BC = {"blazer": (0.5, 0.45, 0.38), "pants": (0.36, 0.33, 0.3), "shirt": (0.72, 0.68, 0.6), "skin": (0.86, 0.8, 0.72)}
BINBO_POSES = {"idle": None,
               "slam": {"R": ((-0.24, 0.24, 1.12), (-0.2, 0.46, 1.0)), "L": ((0.24, 0.24, 1.12), (0.2, 0.46, 1.0))},   # カウンターをたたく
               "point": {"R": ((-0.22, 0.26, 1.3), (-0.2, 0.56, 1.42))},                                              # 指さす
               "fan": {"R": ((-0.3, 0.1, 1.3), (-0.34, 0.16, 1.58))},                                                 # うちわをふり上げる
               "grab": {"R": ((-0.24, 0.2, 1.34), (-0.18, 0.3, 1.62))},                                               # 取ったものを高くかかげる
               "hold": {"R": ((-0.2, 0.22, 1.14), (-0.07, 0.3, 1.3)), "L": ((0.2, 0.22, 1.14), (0.07, 0.3, 1.3))},     # 両手で持つ（食べる）
               "phone": {"R": ((-0.22, 0.22, 1.2), (-0.1, 0.3, 1.42))}}                                               # ガラケー
BINBO = {}
PATCH = [mat("binbo_patch%d" % k, c) for k, c in enumerate(((0.36, 0.42, 0.5), (0.62, 0.5, 0.36), (0.42, 0.36, 0.44)))]
for pn, arms in BINBO_POSES.items():
    nm = "binbo_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.82, 0.81, 0.78), face="yota", arms=arms)[0]; recolor(r_, BC, hair_gloss=False)
    for o in list(r_.children):                                                       # 前髪は消す（おでこを出す）
        if o.name.startswith(nm + "_bang"): o.hide_render = True; o.name = "hidden_" + o.name
    # 着物のすそ（ひざ下まで）と、つぎはぎ
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.24, radius2=0.17, depth=0.56, location=(0, 0, 0.62), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = nm + "_hem"; o.scale = (1.0, 0.85, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    for k, (x, z, s_) in enumerate(((0.08, 1.2, 0.07), (-0.1, 1.02, 0.06), (0.06, 0.62, 0.08), (-0.12, 0.5, 0.06))):
        o = ST.bx(nm + "_patch", (0, 0, 0), (s_, 0.01, s_), PATCH[k % 3]); o.parent = r_; o.location = (x, 0.15 if z > 0.9 else 0.21, z)
        o.rotation_euler = (0, 0, 0)
    o = ST.bx(nm + "_obi", (0, 0, 0), (0.33, 0.3, 0.06), mat("binbo_obi", (0.28, 0.24, 0.22))); o.parent = r_; o.location = (0, 0, 0.93)
    # 白いまゆ毛が目立つよう、頭は少し大きめ
    BINBO[pn] = r_
FAN = empty("prop_fan")
o = cyl("prop_fan_face", 0.11, 0.006, mat("fan_m", (0.86, 0.8, 0.62)), 24); o.parent = FAN; o.location = (0, 0, 0.14); o.rotation_euler = (math.radians(90), 0, 0)
o = ST.bx("prop_fan_tear", (0, 0, 0), (0.05, 0.008, 0.07), mat("fan_tear", (0.5, 0.45, 0.38))); o.parent = FAN; o.location = (0.05, 0, 0.18)
o = cyl("prop_fan_handle", 0.008, 0.13, mat("fan_h", (0.45, 0.32, 0.2)), 10); o.parent = FAN; o.location = (0, 0, 0.03)
PHONE = ST.bx("prop_phone", (0, 0, 0), (0.05, 0.02, 0.1), mat("phone_m", (0.55, 0.15, 0.2), gloss=0.5), 0.005)

# ---- 透明人間：体は描かない。帽子・サングラス・マスク・なみだ・小銭だけ（第22話と同じ見せ方）
FACE = empty("prop_face")
hm = mat("hat_m", (0.12, 0.11, 0.13), gloss=0.2)
HAT = empty("prop_hat")
o = cyl("prop_hat_crown", 0.1, 0.12, hm); o.parent = HAT; o.location = (0, 0, 0.06)
o = cyl("prop_hat_brim", 0.17, 0.012, hm); o.parent = HAT; o.location = (0, 0, 0.0)
o = cyl("prop_hat_ribbon", 0.102, 0.025, mat("hat_rib", (0.5, 0.12, 0.12))); o.parent = HAT; o.location = (0, 0, 0.02)
GLS = empty("prop_glasses"); GLS.parent = FACE
gm = mat("gls_m", (0.03, 0.03, 0.04), gloss=0.9)
for sx in (-0.042, 0.042):
    o = sph("prop_gls_lens", 0.032, gm, (1.0, 0.35, 0.8)); o.parent = GLS; o.location = (sx, 0, 0)
o = ST.bx("prop_gls_bridge", (0, 0, 0), (0.03, 0.006, 0.006), gm); o.parent = GLS; o.location = (0, 0, 0.01)
MASK = empty("prop_mask"); MASK.parent = FACE
o = sph("prop_mask_body", 0.07, mat("mask_m", (0.97, 0.97, 0.98)), (1.15, 0.45, 0.75)); o.parent = MASK; o.location = (0, 0, 0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.026); SCARF = bpy.context.object; SCARF.name = "prop_scarf"
SCARF.data.materials.append(mat("scarf_m", (0.78, 0.25, 0.22))); bpy.ops.object.shade_smooth(); SCARF.parent = FACE   # 首のマフラー（顔の位置を分かりやすく）
GLOVES = [sph("prop_glove%d" % k, 0.045, mat("glove_m", (0.97, 0.97, 0.98)), (0.8, 1.1, 1.3)) for k in range(2)]   # 白い手ぶくろ（見えない手）
TEARM = mat("tear_m", (0.6, 0.85, 1.0), gloss=0.9)
TEARS = [sph("prop_tear%d" % k, 0.014, TEARM, (1, 1, 1.4)) for k in range(4)]
COINM = mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7)
COINS = []
for k in range(15):                                                    # 10円玉 15枚（5枚ずつ3つの山）
    o = cyl("prop_coin%d" % k, 0.0115, 0.0035, COINM, 20); COINS.append(o)
# ---- 肉まん・おにぎり・マニュアル
BUNM = mat("bunp_m", (0.98, 0.96, 0.9), rim=0.3)
def bun(name):
    e = empty(name)
    o = sph(name + "_body", 0.055, BUNM, (1, 1, 0.78)); o.parent = e
    o = cyl(name + "_paper", 0.05, 0.012, mat("bun_paper", (0.95, 0.93, 0.85)), 20); o.parent = e; o.location = (0, 0, -0.035)
    return e
BUN = bun("prop_bun")
BUNH = [bun("prop_bunhalf%d" % k) for k in range(2)]
ONI = empty("prop_onigiri")
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.06, radius2=0.0, depth=0.02); o = bpy.context.object; o.name = "prop_oni_rice"
o.data.materials.append(mat("rice_m", (0.97, 0.97, 0.95))); o.parent = ONI; o.rotation_euler = (math.radians(90), 0, 0)
bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.012; bv.segments = 3
o = ST.bx("prop_oni_nori", (0, 0, 0), (0.04, 0.024, 0.045), mat("nori_m", (0.08, 0.12, 0.1))); o.parent = ONI; o.location = (0, 0, -0.025)
MANUAL = empty("prop_manual")
o = ST.bx("prop_manual_l", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (-0.062, 0, 0); o.rotation_euler = (0, math.radians(-12), 0)
o = ST.bx("prop_manual_r", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (0.062, 0, 0); o.rotation_euler = (0, math.radians(12), 0)
for sx in (-1, 1):
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
WALLET = ST.bx("prop_wallet", (0, 0, 0), (0.11, 0.02, 0.08), mat("wallet_m", (0.35, 0.22, 0.14)), 0.006)
# ---- 次回予告：天井に頭がとどく、背の高い客（シルエット）
TALL = T.boy("tall", (0, 0, 0), hair=(0.02, 0.02, 0.02), face="yota")[0]
for o in list(TALL.children):
    if o.name.startswith(("tall_hair", "tall_tuft", "tall_bang")): o.hide_render = True; o.name = "hidden_" + o.name   # 坊主頭
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.26, radius2=0.18, depth=0.8, location=(0, 0, 0.5)); o = bpy.context.object; o.name = "tall_robe"; o.parent = TALL
for o in objs(TALL):
    if o.type == "MESH":
        o.data.materials.clear(); o.data.materials.append(mat("sil_black", (0.02, 0.02, 0.03)))
PROPS = [o for o in bpy.data.objects if o.name.startswith("prop_")]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
STORE_BUNS = [o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name == "bun6"]
for o in STORE_BUNS[1:]: o.hide_render = True; o.name = "hidden_bun"                 # ケースに残っているのは、最後の1つ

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
BLOBS = {k: blob("blob_" + k, 0.45) for k in ("rei", "shin", "binbo")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "binbo_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_tear", "prop_coin"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "binbo_")): return 0.0045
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
BINBO_FACE = {pn: bpy.data.materials["binbo_%s_facemat" % pn] for pn in BINBO}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()

HEAD_Z = {"rei": 1.44, "shin": 1.57, "binbo": 1.57, "tomei": 1.6, "tall": 1.44}   # モデルの中での頭の高さ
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
    if who == "tomei": return V((c["p"][0], c["p"][1], c.get("hz", 1.6)))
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
    c = STATE.get("binbo")
    for pn, r_ in BINBO.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.94); c.setdefault("bow", 10)
            r_.matrix_world = char_M("binbo", c); set_face(BINBO_FACE[pn], AY("face_binbo_%s.png" % c.get("face", "base")))
    # 貧乏神の小物
    bm = char_M("binbo", c) if c else None
    fan = c.get("fan", "hand") if c else None
    show(FAN, fan is not None)
    if fan == "hand":
        hand = {"fan": V((-0.34, 0.16, 1.58)), "slam": V((-0.2, 0.46, 1.0)), "point": V((-0.2, 0.56, 1.42))}.get(c.get("pose"), V((-0.22, 0.05, 0.86)))
        if c.get("pose") in ("grab", "hold", "phone"): fan = "belt"
        else: FAN.matrix_world = bm @ Matrix.Translation(hand) @ Matrix.Rotation(math.radians(-20), 4, "Y")
    if fan == "belt": FAN.matrix_world = bm @ Matrix.Translation(V((0.14, -0.12, 0.95))) @ Matrix.Rotation(math.radians(35), 4, "Y")
    if isinstance(fan, (tuple, list)): FAN.matrix_world = Matrix.Translation(V(fan)) @ Matrix.Rotation(math.radians(80), 4, "X")
    show(PHONE, bool(c and c.get("pose") == "phone"))
    if c and c.get("pose") == "phone": PHONE.matrix_world = bm @ Matrix.Translation(V((-0.1, 0.33, 1.46))) @ Matrix.Rotation(math.radians(-15), 4, "X")
    # 透明人間
    c = STATE.get("tomei")
    for o in [FACE, HAT] + list(FACE.children_recursive) + list(HAT.children_recursive) + TEARS + COINS + GLOVES: o.hide_render = True
    if c:
        hp = V((c["p"][0], c["p"][1], c.get("hz", 1.6)))
        lk = c.get("look", (c["p"][0], c["p"][1] - 1))
        if isinstance(lk, str): lk = STATE[lk]["p"]
        d = vec2(lk) - vec2(c["p"]); d = d.normalized() if d.length > 1e-4 else V((0, -1, 0))
        nod = math.radians(c.get("nod", 0))
        FM = Matrix.Translation(hp) @ rot_to(d) @ Matrix.Rotation(-nod, 4, "X")
        for o in [FACE] + list(FACE.children_recursive): o.hide_render = False
        FACE.matrix_world = FM
        GLS.location = (0, 0.1, 0.02); MASK.location = (0, 0.105, -0.07); SCARF.location = (0, 0.0, -0.19)
        gl = c.get("gloves", "down")
        for k, g in enumerate(GLOVES):
            sd = -1 if k == 0 else 1
            if gl == "down": g.hide_render = False; g.matrix_world = FM @ Matrix.Translation(V((0.22 * sd, 0.02, -0.72)))
            elif gl == "give" and k == 0: g.hide_render = False; g.matrix_world = FM @ Matrix.Translation(V((0.12, 0.46, -0.42)))
            elif gl == "give": g.hide_render = False; g.matrix_world = FM @ Matrix.Translation(V((0.22, 0.02, -0.72)))
            elif gl == "hand": g.hide_render = False; g.matrix_world = FM @ Matrix.Translation(V((0.05 * sd, 0.28, -0.46)))
        hat = c.get("hat", "on")
        if hat:
            for o in [HAT] + list(HAT.children_recursive): o.hide_render = False
            if hat == "on": HAT.matrix_world = FM @ Matrix.Translation(V((0, -0.01, 0.1)))
            else: HAT.matrix_world = Matrix.Translation(V((hat[0], hat[1], 0.012))) @ Matrix.Rotation(math.radians(hat[2] if len(hat) > 2 else 0), 4, "X")
        for k in range(c.get("tears", 0)):
            TEARS[k].hide_render = False
            TEARS[k].matrix_world = FM @ Matrix.Translation(V((0.045 * (1 if k % 2 else -1), 0.1, -0.06 - 0.09 * (k // 2) - 0.03 * k)))
    coins = sp.get("coins")
    if coins:
        for k, o in enumerate(COINS):
            o.hide_render = False
            o.location = (coins[0] + 0.03 * (k // 5 - 1), coins[1], coins[2] + 0.004 * (k % 5) + 0.002)
    # 肉まん・おにぎり・マニュアル・さいふ
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]
            if who == "tomei":
                base = Matrix.Translation(V((cc["p"][0], cc["p"][1], cc.get("hz", 1.6))))
                lk = cc.get("look", (cc["p"][0], cc["p"][1] - 1))
                if isinstance(lk, str): lk = STATE[lk]["p"]
                dd = vec2(lk) - vec2(cc["p"]); dd = dd.normalized()
                o.matrix_world = base @ rot_to(dd) @ Matrix.Translation(V({"hand": (0.0, 0.3, -0.42), "give": (0.12, 0.5, -0.38)}[part])); return
            M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)) if who == "rei" else V((-0.18, 0.32, 1.66)), "both": V((0, 0.38, 1.2)) if who != "binbo" else V((0, 0.33, 1.3)),
                   "take": V((-0.12, 0.62, 1.32))}[part]
            if who == "rei" and cc.get("pose") == "manual": loc = V((0, 0.36, 1.24))
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    place_prop(BUN, pr.get("bun"))
    for k, h in enumerate(BUNH): place_prop(h, pr.get("bunhalf%d" % k))
    place_prop(ONI, pr.get("onigiri"))
    place_prop(MANUAL, pr.get("manual"), -50)
    place_prop(WALLET, pr.get("wallet"), -70)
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
        cp = h + d * dist + pp * side + V((0, 0, up)); look = h + V((0, 0, -0.03 + 0.3 * dz + (0.07 if who == "tomei" else 0.0)))   # 横長なので、頭を切らないよう下げすぎない（透明人間は帽子の分）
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
    bc = STATE.get("binbo")
    if bc:
        GLOW.location = char_M("binbo", bc) @ V((0, 0.4, 1.3))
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
    for who in ("rei", "shin", "binbo", "tomei", "tall"):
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
