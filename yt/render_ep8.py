"""
yt/render_ep8.py ― YouTube 長編 第8話「おうむ返しは、ご遠慮ください」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep8.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep8] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep8_shots.py の SHOTS に書く
  ・第5話の render_ep5.py から、悪役（河太郎）を山彦に入れかえた。河童さん（第5話）はそのまま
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
from ep8_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep8")); os.makedirs(OUT, exist_ok=True)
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
    """すける素材：うすい光と透明をまぜる。AN.apply が全部の素材を作りかえるので、apply のあとにもう一度よぶ"""
    m = m or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = 0.9
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m

# ---- 河童さん（第5話の再登場）：緑の肌・頭のお皿（水が入っている）・背中のこうら。顔（目とくちばし）は顔の絵
PLATE = mat("kp_plate", (0.95, 0.95, 0.9), gloss=0.5); WATER = mat("kp_water", (0.35, 0.6, 0.95), gloss=0.9)
SHELLM = mat("kp_shell", (0.42, 0.45, 0.22)); SHELLE = mat("kp_shell_edge", (0.75, 0.7, 0.45))
def kappa_rig(nm, arms, cmap, hair, plate_r):
    r_ = T.boy(nm, (0, 0, 0), hair=hair, face="yota", arms=arms)[0]; recolor(r_, cmap, hair_gloss=False)
    o = cyl(nm + "_plate", plate_r, 0.025, PLATE, 24); o.parent = r_; o.location = (0, -0.015, 1.705)
    w = cyl(nm + "_water", plate_r * 0.85, 0.012, WATER, 24); w.parent = r_; w.location = (0, -0.015, 1.72)
    o = sph(nm + "_shell", 0.17, SHELLM, (0.95, 0.5, 1.1)); o.parent = r_; o.location = (0, -0.14, 1.15)
    o = sph(nm + "_shelledge", 0.175, SHELLE, (0.98, 0.45, 1.13)); o.parent = r_; o.location = (0, -0.125, 1.15)
    return r_, w
# ---- 山彦（やまびこ）：茶色い毛の、小さなけもの。大きな耳。声を返すので、口が大きい（顔の絵）
YC = {"blazer": (0.55, 0.38, 0.24), "pants": (0.45, 0.3, 0.18), "shirt": (0.85, 0.7, 0.5), "skin": (0.78, 0.56, 0.38)}
YAMA_POSES = {"idle": None,
              "cup": {"R": ((-0.22, 0.14, 1.38), (-0.12, 0.18, 1.55)), "L": ((0.22, 0.14, 1.38), (0.12, 0.18, 1.55))},     # 両手を口にあてて、さけぶ
              "point": {"R": ((-0.22, 0.24, 1.2), (-0.18, 0.52, 1.3))},
              "slam": {"R": ((-0.2, 0.26, 1.02), (-0.16, 0.46, 0.98)), "L": ((0.2, 0.26, 1.02), (0.16, 0.46, 0.98))},
              "ear": {"R": ((-0.26, 0.06, 1.42), (-0.2, 0.0, 1.62))},                                                  # 耳に手をあてる（聞こえんのう）
              "panic": {"R": ((-0.26, 0.08, 1.35), (-0.14, 0.05, 1.58)), "L": ((0.26, 0.08, 1.35), (0.14, 0.05, 1.58))}}
YAMA = {}
FUR = mat("yama_fur", (0.58, 0.4, 0.25)); FURIN = mat("yama_furin", (0.95, 0.75, 0.65))
for pn, arms in YAMA_POSES.items():
    nm = "yama_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.5, 0.34, 0.2), face="yota", arms=arms)[0]; recolor(r_, YC, hair_gloss=False)
    for sd in (-1, 1):                                                 # 大きな耳
        o = sph(nm + "_ear", 0.11, FUR, (0.35, 0.6, 1.0)); o.parent = r_; o.location = (0.2 * sd, -0.02, 1.62); o.rotation_euler = (0, math.radians(-25 * sd), 0)
        o = sph(nm + "_earin", 0.075, FURIN, (0.2, 0.45, 0.8)); o.parent = r_; o.location = (0.205 * sd, 0.012, 1.62); o.rotation_euler = (0, math.radians(-25 * sd), 0)
    o = sph(nm + "_tail", 0.09, FUR, (0.9, 1.0, 1.2)); o.parent = r_; o.location = (0, -0.18, 0.8)
    YAMA[pn] = r_
KAP_POSES = {"idle": None,
             "hold": {"R": ((-0.16, 0.2, 1.1), (-0.04, 0.3, 1.2)), "L": ((0.16, 0.2, 1.1), (0.04, 0.3, 1.2))},
             "happy": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
KAP, KAP_WATER = {}, {}
KP5 = {"blazer": (0.55, 0.78, 0.95), "pants": (0.3, 0.45, 0.7), "shirt": (0.98, 0.98, 0.98), "skin": (0.55, 0.8, 0.45)}     # 水色の甚平
for pn, arms in KAP_POSES.items():
    KAP[pn], KAP_WATER[pn] = kappa_rig("kap_" + pn, arms, KP5, (0.2, 0.4, 0.2), 0.1)

# ---- 小物：曲がったきゅうり・浅漬けのパック・お水（2L）・詫び証文（古い紙）・スマホ・ペンと紙（詫び状）・水たまり・水しぶき
GREEN = mat("cuke_m", (0.2, 0.5, 0.18), gloss=0.4)
def cuke(name, bend=0.5):
    e = empty(name)
    for k in range(6):
        a = (k - 2.5) * 0.18; o = sph(name + "_seg", 0.03, GREEN, (1, 1, 1)); o.parent = e
        o.location = (0.06 * (k - 2.5), 0, -bend * 0.12 * math.cos(a * 2.2));
    return e
CUKE = cuke("prop_cuke")
PACK = ST.bx("prop_pack", (0, 0, 0), (0.18, 0.1, 0.05), mat("pack_m", (0.85, 0.95, 0.85), gloss=0.6), 0.008)
o = ST.bx("prop_pack_label", (0, 0, 0), (0.1, 0.104, 0.03), mat("pack_label", (0.95, 0.4, 0.2))); o.parent = PACK
BOTTLE = empty("prop_bottle")
o = cyl("prop_bottle_body", 0.055, 0.3, mat("bottle_m", (0.7, 0.85, 1.0), gloss=0.9), 16); o.parent = BOTTLE; o.location = (0, 0, 0.15)
o = cyl("prop_bottle_cap", 0.018, 0.03, mat("bottle_cap", (0.2, 0.4, 0.85)), 10); o.parent = BOTTLE; o.location = (0, 0, 0.32)
o = cyl("prop_bottle_label", 0.057, 0.1, mat("bottle_label", (0.3, 0.6, 0.95)), 16); o.parent = BOTTLE; o.location = (0, 0, 0.14)
SCROLL = ST.bx("prop_scroll", (0, 0, 0), (0.22, 0.004, 0.3), mat("scroll_m", (0.88, 0.8, 0.6)), 0.002)    # 詫び証文（古い紙）
o = ST.bx("prop_scroll_hand", (0, 0, 0), (0.07, 0.006, 0.08), mat("scroll_hand", (0.35, 0.55, 0.3))); o.parent = SCROLL; o.location = (0.04, 0, -0.07)
PAPER = ST.bx("prop_paper", (0, 0, 0), (0.21, 0.3, 0.002), mat("paper_m", (0.98, 0.98, 0.97)), 0.0005)    # 詫び状（カウンターの上）
PEN = cyl("prop_pen", 0.006, 0.14, mat("pen_m", (0.1, 0.1, 0.12)), 8)
CARD = ST.bx("prop_card", (0, 0, 0), (0.3, 0.006, 0.21), mat("card_m", (0.99, 0.99, 0.98)), 0.003)       # 筆談のカード（白い板）
o = ST.bx("prop_card_fr", (0, 0, 0), (0.31, 0.004, 0.22), mat("card_fr", (0.15, 0.15, 0.18))); o.parent = CARD; o.location = (0, -0.003, 0)
NOTE = ST.bx("prop_note", (0, 0, 0), (0.1, 0.004, 0.14), mat("note_m", (1.0, 0.95, 0.75)), 0.002)      # 河童さんの練習のメモ
PHONE = ST.bx("prop_phone", (0, 0, 0), (0.07, 0.008, 0.14), mat("phone_m", (0.08, 0.08, 0.1), gloss=0.6), 0.008)
o = ST.bx("prop_phone_scr", (0, 0, 0), (0.06, 0.004, 0.12), ST.emat("phone_scr", (0.75, 0.85, 1.0), 1.2)); o.parent = PHONE; o.location = (0, 0.004, 0)
MANUAL = empty("prop_manual")
for sx in (-1, 1):
    o = ST.bx("prop_manual_c", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (0.062 * sx, 0, 0); o.rotation_euler = (0, math.radians(12 * sx), 0)
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
WATERFX = empty("prop_waterfx")                                          # お皿からこぼれる水
for k in range(14):
    a = k * 0.9; o = sph("prop_wdrop", 0.025, mat("wdrop_m", (0.5, 0.75, 1.0), gloss=0.9), (1, 1, 1.4)); o.parent = WATERFX
    o.location = (0.22 * math.cos(a) * (0.6 + 0.04 * k), 0.18 * math.sin(a) + 0.15, -0.05 * k)
PUDDLE = cyl("prop_puddle", 0.45, 0.004, mat("puddle_m", (0.55, 0.75, 0.98), gloss=0.9), 24); PUDDLE.scale = (1.0, 0.7, 1.0)
DROPS = empty("prop_drops")
for k in range(9):
    a = k * 0.7; o = sph("prop_drop", 0.022, mat("drop_m2", (0.55, 0.78, 1.0), gloss=0.9), (1, 1, 1.5)); o.parent = DROPS
    o.location = (0.2 * math.cos(a), 0.12 * math.sin(a) + 0.02, -0.1 - 0.05 * (k % 3))
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
COINS = []
for k in range(12):
    o = cyl("prop_coin%d" % k, 0.0115, 0.0035, mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7), 20); COINS.append(o)
CLOCK = empty("wallclock")                                               # かべの時計（ずっと 2時）
o = cyl("wallclock_face", 0.2, 0.03, mat("clock_face", (0.98, 0.98, 0.96)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0)
o = cyl("wallclock_rim", 0.215, 0.025, mat("clock_rim", (0.2, 0.2, 0.22)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0.008, 0)
o = ST.bx("wallclock_h", (0, 0, 0), (0.025, 0.01, 0.11), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0.035, -0.025, 0.03); o.rotation_euler = (0, math.radians(60), 0)
o = ST.bx("wallclock_m", (0, 0, 0), (0.018, 0.01, 0.16), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0, -0.03, 0.075)
CLOCK.location = (-0.9, 4.42, 2.1)
# ---- 次回予告：大きな提灯に、ひとつ目と長い舌（提灯お化けのシルエット）
TALL = empty("tall"); SIL = mat("sil_black", (0.02, 0.02, 0.03))
o = sph("tall_body", 0.32, ST.emat("sil_lamp", (1.0, 0.55, 0.2), 1.4), (1.0, 1.0, 1.35)); o.parent = TALL; o.location = (0, 0, 1.25)
for k in range(5):
    o = cyl("tall_rib", 0.33 - 0.02 * abs(k - 2), 0.012, SIL, 24); o.parent = TALL; o.location = (0, 0, 0.95 + 0.15 * k)
o = cyl("tall_top", 0.16, 0.08, SIL, 20); o.parent = TALL; o.location = (0, 0, 1.68)
o = cyl("tall_bot", 0.16, 0.08, SIL, 20); o.parent = TALL; o.location = (0, 0, 0.82)
o = sph("tall_eye", 0.07, SIL, (1, 0.4, 1)); o.parent = TALL; o.location = (0, 0.3, 1.35)
o = ST.bx("tall_tongue", (0, 0, 0), (0.06, 0.02, 0.22), mat("sil_tongue", (0.75, 0.1, 0.15))); o.parent = TALL; o.location = (0, 0.32, 1.05)
o = cyl("tall_pole", 0.015, 0.8, SIL, 8); o.parent = TALL; o.location = (0, 0, 2.05)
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
BLOBS = {k: blob("blob_" + k, {"kap": 0.35, "yama": 0.35}.get(k, 0.45)) for k in ("rei", "shin", "yama", "kap")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "yama_", "kap_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "prop_wdrop", "prop_drop"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("yama_", "kap_")): return 0.0045
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
YAMA_FACE = {pn: bpy.data.materials["yama_%s_facemat" % pn] for pn in YAMA}
KAP_FACE = {pn: bpy.data.materials["kap_%s_facemat" % pn] for pn in KAP}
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

HEAD_Z = {"rei": 1.44, "shin": 1.57, "yama": 1.57, "kap": 1.57, "tall": 1.3}   # モデルの中での頭の高さ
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
    c = STATE.get("yama")
    for pn, r_ in YAMA.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.88)
            r_.matrix_world = char_M("yama", c); set_face(YAMA_FACE[pn], AY("face_yama_%s.png" % c.get("face", "base")))
    c = STATE.get("kap")
    for pn, r_ in KAP.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.86)
            r_.matrix_world = char_M("kap", c); set_face(KAP_FACE[pn], AY("face_kappa_%s.png" % c.get("face", "base")))
            KAP_WATER[pn].hide_render = c.get("dry", False)
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.33, 1.23)), "give": V((0, 0.5, 1.3)), "book": V((0, 0.36, 1.24)),
                   "head": V((0, 0.0, 1.66)), "plate": V((0, 0.02, 1.62)), "phone": V((-0.07, 0.33, 1.33)), "slam": V((-0.12, 0.5, 0.99)), "pour": V((-0.05, 0.62, 1.42)), "show": V((0, 0.42, 1.38))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    place_prop(BOTTLE, pr.get("bottle"), -115 if pr.get("bottle") == "rei:pour" else 0)
    for o, key in ((CUKE, "cuke"), (PACK, "pack"), (SCROLL, "scroll"), (PAPER, "paper"), (PEN, "pen"), (PHONE, "phone"),
                   (WATERFX, "waterfx"), (PUDDLE, "puddle"), (DROPS, "drops"), (TRAY, "tray"), (CARD, "card"), (NOTE, "note")):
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
    bc = STATE.get("yama")
    if bc and mode in ("curse", "dark", "dim", "uv"):
        GLOW.location = char_M("yama", bc) @ V((0, 0.4, 1.3))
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
    for who in ("rei", "shin", "yama", "kap", "tall"):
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
