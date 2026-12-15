"""
yt/render_ep3.py ― YouTube 長編 第3話「お釣りが、足りないんですけど？」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep3.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep3] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep3_shots.py の SHOTS に書く
  ・第2話の render_ep2.py から、客（化け狐・子だぬき）と小物を入れかえた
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
from ep3_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep3")); os.makedirs(OUT, exist_ok=True)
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

# ---- 化け狐（つり銭詐欺の客）：紫の着物・金色の髪・狐の耳。あわてると、大きなしっぽが出る（化けの皮がはがれる）
KC = {"blazer": (0.5, 0.18, 0.42), "skirt": (0.5, 0.18, 0.42), "shirt": (0.98, 0.92, 0.86), "ribbon": (0.95, 0.75, 0.3), "skin": (1.0, 0.9, 0.84)}
KIT_POSES = {"idle": None,
             "slam": {"R": ((-0.2, 0.26, 1.02), (-0.16, 0.46, 0.98)), "L": ((0.2, 0.26, 1.02), (0.16, 0.46, 0.98))},          # カウンターに手（レシートをたたく）
             "point": {"R": ((-0.22, 0.24, 1.2), (-0.18, 0.52, 1.3))},
             "money": {"R": ((-0.18, 0.26, 1.12), (-0.1, 0.48, 1.18))},                                                   # お札を差し出す
             "fan": {"R": ((-0.18, 0.2, 1.12), (-0.05, 0.22, 1.33))},                                                     # 扇子で口をかくす
             "panic": {"R": ((-0.26, 0.08, 1.35), (-0.14, 0.05, 1.58)), "L": ((0.26, 0.08, 1.35), (0.14, 0.05, 1.58))}}
KIT = {}
EARK = mat("kit_ear", (0.96, 0.62, 0.25)); EARIN = mat("kit_earin", (1.0, 0.93, 0.88)); TAILW = mat("kit_tailw", (1.0, 0.97, 0.93))
for pn, arms in KIT_POSES.items():
    nm = "kit_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.95, 0.68, 0.3), face="toki", ponytail=True, arms=arms); recolor(r_, KC)
    H.upgrade(r_, nm, [m for o in r_.children if o.name.startswith(nm + "_hair") for m in o.data.materials][0], seed=7)
    for o in list(r_.children):
        if o.name.startswith((nm + "_skirt", nm + "_sock", nm + "_leg")): o.hide_render = True; o.name = "hidden_" + o.name
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.25, radius2=0.15, depth=0.8, location=(0, 0, 0.44), end_fill_type="NOTHING")   # 着物のすそ（足首まで）
    o = bpy.context.object; o.name = nm + "_kimono"; o.scale = (1.0, 0.85, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    o = ST.bx(nm + "_obi", (0, 0, 0), (0.3, 0.26, 0.08), mat("kit_obi", (0.95, 0.75, 0.3))); o.parent = r_; o.location = (0, 0, 0.88)
    for sd in (-1, 1):                                                                 # 狐の耳
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.055, radius2=0.0, depth=0.15); o = bpy.context.object; o.name = nm + "_ear"
        o.data.materials.append(EARK); o.parent = r_; o.location = (0.085 * sd, -0.02, 1.6); o.rotation_euler = (0, math.radians(14 * sd), math.radians(45))
    tail = empty(nm + "_tailroot"); tail.parent = r_; tail.location = (0, -0.18, 0.82)   # しっぽ（化けの皮がはがれた時だけ見せる）
    o = sph(nm + "_tail", 0.12, EARK, (0.9, 1.0, 2.6)); o.parent = tail; o.location = (0, -0.18, 0.22); o.rotation_euler = (math.radians(-35), 0, 0)
    o = sph(nm + "_tailtip", 0.07, TAILW, (1.0, 1.0, 1.4)); o.parent = tail; o.location = (0, -0.34, 0.5)
    KIT[pn] = r_
# ---- 一つ目小僧（ひとつめこぞう）：2026-12-15 作り直し。子だぬきはショート第32話（化け狸）と被るので変えた（yt/shorts_overlap.md）
#      小さい・つるつるの頭・紺の着物・顔のまん中に大きな目がひとつ（顔の絵）
KC = {"blazer": (0.24, 0.32, 0.6), "pants": (0.2, 0.26, 0.48), "shirt": (0.98, 0.97, 0.92), "skin": (1.0, 0.88, 0.78)}
KOZO_POSES = {"idle": None,
             "hold": {"R": ((-0.16, 0.2, 1.1), (-0.04, 0.3, 1.2)), "L": ((0.16, 0.2, 1.1), (0.04, 0.3, 1.2))},             # 小銭を両手で
             "cry": {"R": ((-0.2, 0.2, 1.3), (-0.07, 0.17, 1.55)), "L": ((0.2, 0.2, 1.3), (0.07, 0.17, 1.55))},              # 目をこする・目をかくす
             "give": {"R": ((-0.2, 0.26, 1.25), (-0.12, 0.5, 1.35))},                                                    # 折りづるを差し出す
             "happy": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
KOZO = {}
SASH = mat("kozo_obi", (0.85, 0.75, 0.35))
for pn, arms in KOZO_POSES.items():
    nm = "kozo_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(1.0, 0.88, 0.78), face="yota", arms=arms)[0]; recolor(r_, KC, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_hair", nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name   # つるつるの頭
    o = cyl(nm + "_obi", 0.16, 0.06, SASH, 24); o.parent = r_; o.location = (0, 0.0, 1.0); o.scale = (1.0, 0.75, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.24, radius2=0.155, depth=0.75, location=(0, 0, 0.6), end_fill_type="NOTHING")   # 着物のすそ（足をかくす）
    o = bpy.context.object; o.name = nm + "_kimono"; o.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    KOZO[pn] = r_
# ---- 小物：いなり寿司・レシート・お札・木の葉のお札・カルトン（お金を置く皿）・10円玉・偽札チェックの光のペン・葉っぱ
def inari(name):
    e = empty(name)
    o = sph(name + "_body", 0.045, mat("inari_m", (0.72, 0.45, 0.18), gloss=0.3), (1.3, 0.8, 0.7)); o.parent = e; o.location = (0, 0, 0.03)
    return e
INARI = inari("prop_inari")
RECEIPT = ST.bx("prop_receipt", (0, 0, 0), (0.07, 0.16, 0.002), mat("receipt_m", (0.98, 0.98, 0.97)), 0.0005)
BILL = ST.bx("prop_bill", (0, 0, 0), (0.16, 0.076, 0.002), mat("bill_m", (0.86, 0.8, 0.62)), 0.0005)
o = ST.bx("prop_bill_mark", (0, 0, 0), (0.05, 0.05, 0.0025), mat("bill_mark", (0.7, 0.55, 0.35))); o.parent = BILL; o.location = (0.04, 0, 0.0)
COIN100 = cyl("prop_coin100", 0.0113, 0.0017, mat("c100_m", (0.85, 0.86, 0.88), gloss=0.8), 24)   # 100円玉（化け狐が子どもに「両替」してわたす。2026-12-15）
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
COINS = []
for k in range(12):
    o = cyl("prop_coin%d" % k, 0.0115, 0.0035, mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7), 20); COINS.append(o)
UVPEN = empty("prop_uvpen")
o = cyl("prop_uv_body", 0.012, 0.14, mat("uv_body", (0.25, 0.2, 0.35), gloss=0.5), 12); o.parent = UVPEN; o.location = (0, 0, 0.07)
o = cyl("prop_uv_tip", 0.013, 0.02, ST.emat("uv_tip", (0.6, 0.3, 1.0), 6.0), 12); o.parent = UVPEN; o.location = (0, 0, 0.15)
CRANE = empty("prop_crane")                                               # ありがとうの折りづる（赤い折り紙。2026-12-15：葉っぱから変えた）
CRM = mat("crane_m", (0.88, 0.2, 0.25))
o = ST.bx("prop_crane_body", (0, 0, 0), (0.035, 0.05, 0.025), CRM, 0.002); o.parent = CRANE; o.rotation_euler = (0, 0, math.radians(45))
for sd in (-1, 1):
    o = ST.bx("prop_crane_wing", (0, 0, 0), (0.06, 0.03, 0.003), CRM, 0.001); o.parent = CRANE; o.location = (0.035 * sd, 0, 0.012); o.rotation_euler = (0, math.radians(-25 * sd), 0)
o = ST.bx("prop_crane_neck", (0, 0, 0), (0.008, 0.045, 0.008), CRM, 0.001); o.parent = CRANE; o.location = (0, 0.045, 0.02); o.rotation_euler = (math.radians(35), 0, 0)
o = ST.bx("prop_crane_tail", (0, 0, 0), (0.008, 0.045, 0.008), CRM, 0.001); o.parent = CRANE; o.location = (0, -0.045, 0.02); o.rotation_euler = (math.radians(-35), 0, 0)
FAN = empty("prop_fan")                                                   # 扇子（化け狐が口をかくす）
for k in range(7):
    o = ST.bx("prop_fan_rib", (0, 0, 0), (0.025, 0.002, 0.16), mat("fan_m", (0.95, 0.88, 0.75) if k % 2 else (0.75, 0.2, 0.3)), 0.001); o.parent = FAN
    o.location = (0, 0, 0.08); o.rotation_euler = (0, math.radians(-45 + 15 * k), 0)
MANUAL = empty("prop_manual")
for sx in (-1, 1):
    o = ST.bx("prop_manual_c", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (0.062 * sx, 0, 0); o.rotation_euler = (0, math.radians(12 * sx), 0)
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
# ---- 防犯カメラ（天井のドーム）
DOME = empty("cam_dome")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, segments=24, ring_count=12); o = bpy.context.object; o.name = "cam_dome_glass"
o.scale = (1, 1, 0.7); o.data.materials.append(mat("dome_m", (0.08, 0.08, 0.1), gloss=0.9)); o.parent = DOME; bpy.ops.object.shade_smooth()
o = cyl("cam_dome_base", 0.11, 0.02, mat("dome_b", (0.92, 0.92, 0.92)), 24); o.parent = DOME; o.location = (0, 0, 0.06)
DOME.location = (0.9, 2.2, ST.ZC - 0.07)
# ---- 次回予告：長いぬれた髪の、着物の女の人。頭の上に小さな雨雲（雨女のシルエット。2026-12-15：唐傘から変えた）
TALL = empty("tall")
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.3, radius2=0.15, depth=1.3); o = bpy.context.object; o.name = "tall_body"; o.parent = TALL; o.location = (0, 0, 0.65)
o = sph("tall_head", 0.12, mat("sil_black", (0.02, 0.02, 0.03)), (1, 1, 1.1)); o.parent = TALL; o.location = (0, 0, 1.45)
o = sph("tall_hair", 0.13, mat("sil_black", (0.02, 0.02, 0.03)), (1.15, 0.6, 2.4)); o.parent = TALL; o.location = (0, -0.05, 1.18)
for k, (x, r) in enumerate(((-0.12, 0.11), (0.03, 0.14), (0.16, 0.1))):
    o = sph("tall_eye", r, mat("sil_cloud", (0.35, 0.38, 0.48)), (1.2, 1.0, 0.75)); o.parent = TALL; o.location = (x, 0, 1.95)
for o in objs(TALL):
    if o.name.startswith("tall_eye"): continue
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
BLOBS = {k: blob("blob_" + k, 0.45 if k != "kozo" else 0.3) for k in ("rei", "shin", "kit", "kozo")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "kit_", "kozo_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "cam_dome"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "kit_")): return 0.0045
    if n.startswith("kozo_"): return 0.006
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
KIT_FACE = {pn: bpy.data.materials["kit_%s_facemat" % pn] for pn in KIT}
KOZO_FACE = {pn: bpy.data.materials["kozo_%s_facemat" % pn] for pn in KOZO}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()

HEAD_Z = {"rei": 1.44, "shin": 1.57, "kit": 1.44, "kozo": 1.57, "tall": 1.44}   # モデルの中での頭の高さ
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
    c = STATE.get("kit")
    for pn, r_ in KIT.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            r_.matrix_world = char_M("kit", c); set_face(KIT_FACE[pn], AY("face_kitsune_%s.png" % c.get("face", "base")))
            for o in objs(bpy.data.objects["kit_%s_tailroot" % pn]):
                if o.type == "MESH": o.hide_render = not c.get("tail", False)
    c = STATE.get("kozo")
    for pn, r_ in KOZO.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.74)
            r_.matrix_world = char_M("kozo", c); set_face(KOZO_FACE[pn], AY("face_kozo_%s.png" % c.get("face", "base")))
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.33, 1.23)), "give": V((-0.12, 0.52, 1.35)), "book": V((0, 0.36, 1.24)),
                   "money": V((-0.1, 0.5, 1.18)), "fan": V((-0.05, 0.24, 1.35)), "slam": V((-0.12, 0.5, 0.99))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    place_prop(INARI, pr.get("inari"))
    place_prop(RECEIPT, pr.get("receipt"))
    place_prop(BILL, pr.get("bill"), -70 if isinstance(pr.get("bill"), str) else 0)
    place_prop(COIN100, pr.get("coin100"), -70 if isinstance(pr.get("coin100"), str) else 0)
    place_prop(TRAY, pr.get("tray"))
    place_prop(UVPEN, pr.get("uvpen"), -60)
    place_prop(CRANE, pr.get("crane"), 0)
    place_prop(MANUAL, pr.get("manual"), -50)
    place_prop(FAN, pr.get("fan"), 70)
    cn = pr.get("coins")
    for k, o in enumerate(COINS):
        o.hide_render = cn is None
        if cn is not None:
            if isinstance(cn, str):
                who, part = cn.split(":"); M = char_M(who, STATE[who])
                o.matrix_world = M @ Matrix.Translation(V((0.012 * (k % 3) - 0.012, 0.33, 1.2 + 0.004 * (k // 3))))
            else: o.location = (cn[0] + 0.03 * (k // 4 - 1), cn[1], cn[2] + 0.004 * (k % 4) + 0.002)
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
    bc = STATE.get("kit")
    if bc and mode in ("curse", "dark", "dim", "uv"):
        GLOW.location = char_M("kit", bc) @ V((0, 0.4, 1.3))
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
    for who in ("rei", "shin", "kit", "kozo", "tall"):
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
