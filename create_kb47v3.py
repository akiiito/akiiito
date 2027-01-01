"""
create_kb47.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第47話「おやすみなさいませ」（枕返し）
  python create_kb47.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型F 日常の異常（うとうと）・L1 人情＋不思議。第46話の予告＝枕返し（夜中に、枕を動かす客／ヒント：起きたら、頭と足が、逆）。第43話の店と子どもの体の型を使う
  0秒目：レジでうとうとしたシンが、くるっと逆さまに →「…あれ？ 床が、上に…」→ 1.6秒「うとうとした新人が／起きたら、逆さま!?」
  → レイ「…シン君、頭と足が、逆です」→ もどる → あくび → また逆さ →（カウンターの前に、大きな枕をかかえた小さな子ども）
  → 「…ぼく、ねむれない。だから、かえす」→ 技：くるりん（レイが逆さま）・おおあくび → PINCH → レイ「…おやすみなさいませ」（接客技㉜）
  → ふかっ（ネックピロー）・ぽんぽん・すやぁ → K.O.（ねむる）→ シン「…ねた」→ レシート（赤：おやすみ 1名（はじめて））
  → ねごとで、レイがまた逆さま「…ねても、かえすんですね」→ 答えのカード（枕返し）→ 決め台詞
  → §19 F1：ドアの外に、みのを着た小さなおじいさん（つえ）の影＝子泣き爺。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb47_timing import *
# ---- v3（2027-01-02 本人の修正指示）：冒頭の逆さまを早く・看板を読めるように・青緑＋暖色レジ・リム強め・スナップズーム・衝突の一瞬停止と揺れ
FLIP1 = 0.15

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB47v3" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb47_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB47
    LINES = [list(l) for l in KB47]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12

# ================================================================ 店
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

REI_POSES = {
    "idle": None,
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},
    "drop": {"R": ((-0.14, 0.34, 1.3), (-0.04, 0.62, 1.22)), "L": ((0.14, 0.34, 1.3), (0.04, 0.62, 1.22))},       # 両手で、ネックピローを首にかける
    "bow": {"R": ((-0.16, 0.12, 1.1), (-0.04, 0.22, 0.95)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},         # 手を前で重ねる
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))}}     # 口に手（あくび・小声）
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]

def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
def emit_mat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (*col, 1); e_.inputs["Strength"].default_value = s
    nt.links.new(e_.outputs[0], nt.nodes["Material Output"].inputs[0]); return m

def strip(nm, mat):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = nm; o.data.materials.append(mat); return o
def stretch(o, a, b, w=0.06, th=0.006):
    d = b - a; L = max(d.length, 1e-4)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((w, L, th, 1))


# ---- 枕返し：T.boy を小さく（0.74倍）。こん色の着物・白いはかま・頭のてっぺんに、ちょんまげの玉。顔は face_maku_*。大きな白い枕をかかえる
HS = 0.74
MAKU_POSES = {"hug": {"R": ((-0.2, 0.2, 1.2), (-0.12, 0.36, 1.12)), "L": ((0.2, 0.2, 1.2), (0.12, 0.36, 1.12))},          # 枕を、両手でかかえる
              "scary": {"R": ((-0.28, 0.12, 1.42), (-0.3, 0.3, 1.66)), "L": ((0.28, 0.12, 1.42), (0.3, 0.3, 1.66))},      # 両手をあげて（枕ごと）
              "sleep": {"R": ((-0.18, 0.16, 1.12), (-0.1, 0.3, 1.0)), "L": ((0.18, 0.16, 1.12), (0.1, 0.3, 1.0))}}       # 枕にもたれて、ねむる
TOPM = ST.cmat("topknot", (0.08, 0.07, 0.08), shade=(0.03, 0.03, 0.04))
MAKU = {}
for pn, arms in MAKU_POSES.items():
    r_ = T.boy("maku_" + pn, (0, 0, 0), hair=(0.08, 0.07, 0.08), face="maku", arms=arms)[0]
    recolor(r_, {"blazer": (0.2, 0.26, 0.5), "pants": (0.92, 0.9, 0.84), "shirt": (0.95, 0.92, 0.86), "shoe": (0.5, 0.36, 0.22)}, hair_gloss=False)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.075, location=(0, -0.03, 1.8)); o = bpy.context.object   # ちょんまげの玉
    o.name = "maku_" + pn + "_topknot"; o.data.materials.append(TOPM); o.parent = r_; bpy.ops.object.shade_smooth()
    MAKU[pn] = r_

# ---- 大きな枕・ネックピロー・ねむりの泡・きらきら
PILM = ST.cmat("pillowm", (0.97, 0.96, 0.93), shade=(0.8, 0.79, 0.76))
PILLOW = ST.bx("prop_pillow", (0, 0, 0), (0.46, 0.13, 0.26), PILM, 0.05)
NECKM = ST.cmat("neckm", (1.0, 0.82, 0.35), shade=(0.85, 0.6, 0.2))
bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.045, major_segments=32, minor_segments=12); NECK = bpy.context.object
NECK.name = "prop_neckpillow"; NECK.data.materials.append(NECKM); bpy.ops.object.shade_smooth()
NECK_P = V((1.98, 2.62, 1.03))                               # ネックピロー（レイの手もと・カウンター）
BUBM = emit_mat("bubble", (0.7, 0.85, 1.0), 1.5)
BUBS = []
for k in range(3):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.03 + 0.015 * k); o = bpy.context.object; o.name = "prop_bub%d" % k
    o.data.materials.append(BUBM); BUBS.append(o)
STARM = emit_mat("star", (1.0, 0.85, 0.3), 4.0)
STARS = []
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018); o = bpy.context.object; o.name = "prop_star%d" % k
    o.data.materials.append(STARM); STARS.append(o)
# ---- 次の客の予告（§19 F1）：ドアの外に、みのを着た小さなおじいさん（つえ）の影＝子泣き爺。小物に文字は入れない
SILM = ST.cmat("silm", (0.05, 0.05, 0.06), shade=(0.02, 0.02, 0.03))
bpy.ops.object.empty_add(location=(0, 0, 0)); SKEL = bpy.context.object; SKEL.name = "sk_root"
bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.34, radius2=0.12, depth=0.72, location=(0, 0, 0.42)); o = bpy.context.object; o.name = "sk_mino"; o.data.materials.append(SILM); o.parent = SKEL   # みの（ぎざぎざ）
for k in range(10):
    a = k * math.tau / 10
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.06, radius2=0.0, depth=0.16, location=(0.33 * math.cos(a), 0.33 * math.sin(a), 0.04), rotation=(math.pi, 0, 0)); o = bpy.context.object
    o.name = "sk_fringe%d" % k; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.17, location=(0, 0, 0.94)); o = bpy.context.object; o.name = "sk_head"; o.data.materials.append(SILM); o.parent = SKEL
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.018, depth=1.0, location=(0.36, 0.05, 0.5), rotation=(0, math.radians(-6), 0)); o = bpy.context.object; o.name = "sk_cane"; o.data.materials.append(SILM); o.parent = SKEL   # つえ
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -6.4, 1.4), rotation=(math.radians(90), 0, 0)); o = bpy.context.object   # 影のうしろの、街灯のあかり
o.name = "frglow"; o.scale = (3.0, 2.6, 1); o.data.materials.append(emit_mat("frglow", (0.55, 0.6, 0.8), 1.2)); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ ライト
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
GLOW = light("POINT", "glow", (0, 0, 1), 25, (0.7, 0.9, 1.0), LIGHT_RIG); GLOW.data.use_shadow = False; GLOW.data.shadow_soft_size = 0.3
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
CANDL = light("POINT", "candlelight", (0, 0, 1), 0, (1.0, 0.7, 0.35), LIGHT_RIG); CANDL.data.use_shadow = False; CANDL.data.shadow_soft_size = 0.2
DOORL = light("POINT", "doorlight", (1.5, -5.3, 2.2), 0, (0.8, 0.85, 1.0), LIGHT_RIG); DOORL.data.use_shadow = False
light("SUN", "key", (0, 0, 5), 3.0, (1.0, 1.0, 1.0), SHADE_RIG, rot=(math.radians(40), 0, math.radians(-30)))
if STAGE in ("model", "shade", "base", "tex"):
    for o in LIGHT_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.3, 0.3, 0.32, 1); BG.inputs["Strength"].default_value = 0.6
else:
    for o in SHADE_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

# v3：店内ルールの看板（当店の物理法則）。元は光らない画像＋弱い発光で、明るい照明の下で白く飛んでいた → 画像の色そのままで光る材質に
PMAT = ST.etex("poster_v3", A("kb6_poster.png"), 0.85)
for _nm in ("poster", "poster2"):
    _o = bpy.data.objects.get(_nm)
    if _o: _o.data.materials.clear(); _o.data.materials.append(PMAT)
def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "maku_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_star", "prop_bub"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "maku_")): return 0.0045
    if n.startswith(("prop_", "sk_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
MAKU_FACE = {pn: bpy.data.materials["maku_%s_facemat" % pn] for pn in MAKU}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
REI_D = V((1.62, 2.88, 0))                                   # ネックピロー：カウンターの奥のふちまで出る
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ（うとうと）
F_C = V((1.62, 2.0, 0))                                      # レジの前（枕返し）
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5                         # 技が当たる瞬間（make_reel_kb47 と同じ）
HSC = Matrix.Diagonal((HS, HS, HS, 1))
EYE_H = 1.6
def flipm(u, c):
    """逆さま（u=0 ふつう → 1 逆さま）：体のまん中（高さ c）で、くるっとまわる"""
    return Matrix.Translation(V((0, 0, c))) @ Matrix.Rotation(math.pi * u, 4, "Y") @ Matrix.Translation(V((0, 0, -c)))
def shin_flip(t): return ramp(t, FLIP1, 0.2) * (1 - ramp(t, IPPON, 0.2)) + ramp(t, FLIP2, 0.2) * (1 - ramp(t, FIGHT0 - 0.45, 0.2))
def rei_flip(t): return ramp(t, D1 - 0.1, 0.2) * (1 - ramp(t, LED - 0.25, 0.2)) + ramp(t, FLIP3, 0.2) * (1 - ramp(t, TAG - 0.2, 0.15))
def maku_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("maku", t); look = flat(F_C, REI0); pn = "hug"
    sc_ = UAA - 0.05 <= t < D1 + 0.4
    yawn = HODEN - 0.05 <= t < D2 + 0.4
    if sc_: pn = "scary"
    if t >= HIT3: pn = "sleep"
    if sc_: e = "scarytalk" if m_ else "scary"
    elif yawn: e = "yawn"
    elif t >= HIT3: e = "sleeptalk" if (TANJOU <= t < FLIP3 + 0.25 and int(t * 8) % 2) else "sleep"
    elif LED <= t < HIT1: e = "shock"
    elif blink(t, 5): e = "blink"
    else: e = "talk" if m_ else "base"
    lean = 0.08 if pn == "scary" else (0.16 + 0.03 * math.sin(t * 2.0) if pn == "sleep" else 0.0)
    sway = 0.05 * math.sin(t * 1.4) if pn == "sleep" else 0.0
    vis = COLD - 0.05 <= t < TAG - 0.1
    fl_ = V((0, 0, 0.24 + 0.02 * math.sin(t * 2.6)))                                   # ふわっと浮いている（不思議）
    return Matrix.Translation(F_C + fl_) @ rot_to(look) @ Matrix.Rotation(sway, 4, "Y") @ HSC @ Matrix.Rotation(lean, 4, "X"), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, F_C); p = REI0
    if D2 <= t < LED - 0.25: pn = "stagger"
    if HIT1 - 0.6 <= t < HIT2 + 0.2:
        pn = "drop"; p = REI0.lerp(REI_D, ramp(t, HIT1 - 0.6, 0.4))
    elif HIT2 + 0.2 <= t < KO + 0.4: p = REI_D.lerp(REI0, ramp(t, HIT2 + 0.2, 0.5))
    if KO + 0.4 <= t < TAG and rei_flip(t) < 0.01: pn = "bow"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    u = rei_flip(t)
    return Matrix.Translation(p + V((0, 0.3 * u, 0))) @ rot_to(look) @ flipm(u, 0.8), pn, True
def shin_state(t):
    p = SHIN0.copy(); look = flat(SHIN0, F_C)
    if t < FLIP1: look = flat(SHIN0, V((2.5, 0.0, 0)))
    cv = (5.1 <= t < 5.85) or (ATTAKA - 0.1 <= t < ATTAKA + 0.8)
    fl = (ISSAI - 0.05 <= t < ISSAI + 1.0) or (SHIN2 - 0.1 <= t < SHIN2 + 1.0)
    pn = "cover" if cv else ("flail" if fl else "idle")
    nod = 0.12 * max(0.0, math.sin(t * 4.0)) if t < FLIP1 else 0.0                  # うとうと（こっくり）
    hop = 0.04 * abs(math.sin(10 * t)) if (pn == "flail" and shin_flip(t) < 0.01) else 0.0
    u = shin_flip(t)
    return Matrix.Translation(p + V((0, 0.3 * u, hop))) @ rot_to(look) @ flipm(u, 0.85) @ Matrix.Rotation(nod, 4, "X"), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def maku_eye(t): return maku_state(twos(t))[0] @ V((0, 0.14, EYE_H))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((2.48, 2.84, 1.5)), V((2.62, 3.3, 1.4)), 28)                         # レジの中：うとうとするシンの顔 → 逆さまで床へ（カメラも床へ）                       # レジの中（横から）：うとうと → くるっと逆さま
UPS_CAM = (V((2.52, 3.12, 0.26)), V((2.62, 3.6, 0.2)), 26)                         # 床の高さ：逆さまのシンの顔
KID_CAM = (V((1.67, 2.95, 1.4)), V((1.62, 2.0, 1.15)), 24)                        # レイの目の高さ：大きな枕をかかえた、小さな子ども
REIFLIP_CAM = (V((0.6, 2.9, 1.3)), V((1.6, 3.3, 0.9)), 22)                       # レジの中（横から）：レイが、くるっと逆さま
REIUPS_CAM = (V((1.45, 3.05, 0.26)), V((1.6, 3.55, 0.18)), 22)                        # 床の高さ：逆さまのレイの顔
HIT_CAM = (V((2.15, 2.85, 1.5)), V((1.62, 2.0, 1.12)), 30)   # v3：レイの肩ごし（レジの手元のPOV）                       # レジの中から：ネックピロー・ぽんぽん・すやぁ
KO_CAM = (V((1.66, 2.7, 1.35)), V((1.62, 2.02, 1.15)), 26)                         # 正面から：ねむった顔
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)                         # 客側から：子どものうしろ姿と、レイ・シン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 1.0)), 30)                          # レジのうしろから：ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NANBON - 0.1:   # 顔 → くるっ → 床の高さ（逆さまの顔）
        u = ramp(t, FLIP1 + 0.05, 0.15)
        return OPEN_CAM[0].lerp(UPS_CAM[0], u), OPEN_CAM[1].lerp(UPS_CAM[1], u), lerp(OPEN_CAM[2], UPS_CAM[2], u), "open"
    if t < IPPON - 0.1:
        h = rei_head(t); return h + V((0.03, -0.85, 0.0)), h + V((0, 0, -0.05)), 26, "nanbon"
    if t < COLD - 0.05:   # もどった顔（あくび）→ また、くるっ
        u = ramp(t, FLIP2 + 0.05, 0.15)
        return OPEN_CAM[0].lerp(UPS_CAM[0], u), OPEN_CAM[1].lerp(UPS_CAM[1], u), lerp(OPEN_CAM[2], UPS_CAM[2], u), ("ippon" if t < ISSAI - 0.1 else "issai")
    if t < UAA - 0.1: return KID_CAM + ("cold",)
    if t < FIGHT0 - 0.35:   # 急に寄る（目が白く光る）
        e = maku_eye(t); d = lerp(0.85, 0.6, ramp(t, UAA - 0.1, 0.25)); return e + V((0.04, d, 0.04)), e + V((0, 0, -0.1)), 26, "uaa"
    if t < SHIN2 - 0.1: return REIFLIP_CAM + ("kairiki",)
    if t < HODEN - 0.1:
        c = CU(shin_head(t), flat(SHIN0, F_C), 0.85, 0.1, -0.03, 28); return c[0], c[1], c[2], "shin2"
    if t < LED - 0.1:   # おおあくび（子どもの顔）
        e = maku_eye(t); return e + V((0.04, 0.7, 0.0)), e + V((0, 0, -0.12)), 26, "hoden"
    if t < HIT1 - 0.6:
        h = rei_head(t); return h + V((0.03, -0.9, -0.02)), h + V((0, 0, -0.12)), 26, "led"
    if t < HIT3 + 0.35: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1: return KO_CAM + ("ko",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < OCHI - 0.05: return REIFLIP_CAM + ("tanjou",)
    if t < TAG - 0.1: return REIUPS_CAM + ("ochi",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(FLIP1 + 0.2, 0.016, 0.3), (FLIP2 + 0.2, 0.016, 0.3), (UAA, 0.014, 0.4), (D1 + 0.1, 0.03, 0.5), (D2, 0.024, 0.5), (HIT1, 0.008, 0.2), (HIT2, 0.008, 0.2), (HIT3, 0.008, 0.3), (KO, 0.018, 0.4), (FLIP3 + 0.2, 0.014, 0.3)]
SNAP = [FLIP1 + 0.2, FLIP2 + 0.2, D1 + 0.1, D2, UAA, HIT1, HIT2, HIT3, KO, FLIP3 + 0.2]          # v3：スナップズーム（一瞬ぐっと寄って戻る）
STOPS = [FLIP1 + 0.2, FLIP2 + 0.2, D1 + 0.1, D2, HIT1, HIT2, HIT3, KO]                      # v3：衝突の瞬間、動きを3コマ止める
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
def place(t):
    tc = twos(t)
    for a_ in STOPS:
        if a_ <= t < a_ + 0.125: tc = twos(a_)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    lens = lens * (1 + max([0.22 * max(0.0, 1 - (t - a_) / 0.25) for a_ in SNAP if t >= a_] + [0.0]))
    if shot == "led": lens = lens * (1 + 0.25 * ramp(t, LED - 0.1, 0.3))
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if HODEN + 0.3 <= tc < LED - 0.25: e = "blink"                                      # あくびが、うつる（ねむい）
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if tc < FLIP1 or 5.1 <= tc < 5.85: se = "blink"                                      # うとうと・あくび（目をとじる）
    elif spose in ("flail",) or (shin_flip(tc) > 0.5): se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 枕返し
    am, apose, avis, ae = maku_state(tc)
    for pn, r_ in MAKU.items():
        on = pn == apose and avis; show(r_, on)
        if on: r_.matrix_world = am
    set_face(MAKU_FACE[apose], A("face_maku_%s.png" % ae))
    hand = lambda side: am @ V(MAKU_POSES["hug" if apose == "scary" else apose][side][1])   # こわい時も、枕はむねの前
    PILLOW.location = (hand("R") + hand("L")) / 2 + am.to_3x3() @ V((0, 0.09, -0.04)); PILLOW.rotation_euler = am.to_euler(); hide_tree(PILLOW, not avis)
    # ネックピロー：レイの手もと → ふかっ で首へ（そのまま）
    neck = am @ V((0, 0.0, 1.42))
    if tc < HIT1 - 0.45: npp = NECK_P; nr = (0, 0, 0)
    elif tc < HIT1: npp = NECK_P.lerp(neck, ramp(tc, HIT1 - 0.45, 0.4)); nr = (0, 0, 0)
    else: npp = neck; nr = am.to_euler()
    NECK.location = npp; NECK.rotation_euler = nr
    NECK.hide_render = not (LED - 0.5 <= tc < TAG - 0.1 and avis)
    pp = 1 + 0.12 * math.sin((tc - HIT2) * 30) if HIT2 <= tc < HIT2 + 0.35 else 1.0           # ぽんぽん（枕がはずむ）
    PILLOW.scale = (1, 1, pp)
    # ねむりの泡：すやぁ のあと、ふわふわ上へ
    for k, o in enumerate(BUBS):
        u = ((tc - HIT3 - 0.2 - 0.35 * k) % 1.4) / 1.4
        on = HIT3 + 0.2 + 0.35 * k <= tc < TAG - 0.1 and avis
        o.hide_render = not on
        if on: o.location = am @ V((0.18 + 0.05 * k, 0.12, 1.75)) + V((0.05 * math.sin(tc * 3 + k), 0, 0.35 * u)); o.scale = (0.6 + 0.6 * u,) * 3
    # きらっ：K.O. で、子どものまわりに光の粒
    for k, o in enumerate(STARS):
        on = KO <= tc < ATTAKA + 0.8 and avis
        o.hide_render = not on
        if on:
            a = k * math.pi / 2 + (tc - KO) * 3; o.location = am @ V((0.35 * math.cos(a), 0.1, 1.2 + 0.25 * math.sin(a)))
    # 次の客：みのを着た小さなおじいさん（つえ）
    nb = t >= NEXT - 0.05
    for o in SKEL.children: o.hide_render = not nb
    FGLOW.hide_render = not nb
    SKEL.matrix_world = Matrix.Translation(V((1.5, -5.4 + 0.08 * ramp(t, NEXT + 0.3, 1.5), 0))) @ Matrix.Rotation(math.radians(20), 4, "Z") @ Matrix.Diagonal((1.25, 1.25, 1.25, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        for o in CEIL: o.data.color = (0.72, 0.95, 0.93); o.data.energy = 62            # v3：青緑の店内
        CANDL.data.energy = 55; CANDL.data.color = (1.0, 0.66, 0.35); CANDL.location = V((1.5, 2.9, 1.9))   # v3：暖色のレジ
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.8, 1.0) if shot in ("open", "uaa", "kairiki", "issai") else ((0.8, 0.7, 1.0) if shot in ("hoden", "tanjou", "ochi") else ((1.0, 0.82, 0.55) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0)))
        RIM.data.energy = 260 if shot in ("open", "uaa", "ko", "shin2", "hoden") else 190
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(FLIP1, 0.5), (FLIP2, 0.4), (UAA, 0.6), (D1, 0.6), (D2, 0.6), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.5), (KO, 0.6), (FLIP3, 0.5), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(0.0, NANBON), (OCHI, TAG), (TAG, NEXT)]
SPEED = [(KAIRIKI, KAIRIKI + 1.0), (HODEN, HODEN + 0.8), (NEXT, END)]
def meta(t, shot):
    return {"t": t, "shot": shot, "imp": max([spike(t, a, g, 0.3) for a, g in IMPS] + [0.0]),
            "focus": any(a <= t < b for a, b in FOCUS), "speed": any(a <= t < b for a, b in SPEED)}

frames = TEST if TEST else list(range(1, N + 1, 2))
for f in frames:
    t = (f - 1) / FPS
    path = os.path.join(OUT, "%04d.png" % f)
    if not TEST and os.path.exists(path):
        nx = os.path.join(OUT, "%04d.png" % (f + 1))
        if f + 1 <= N and not os.path.exists(nx):
            shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
        continue
    shot = place(t)
    json.dump(meta(t, shot), open(os.path.join(OUT, "%04d.json" % f), "w"))
    if TEST: print("PROJ t=%.2f shot=%s" % (t, shot))
    tmp = os.path.join(OUT, "%04d_tmp.png" % f)
    sc.render.filepath = tmp
    import time; t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    if not TEST and f + 1 <= N:
        json.dump(meta(f / FPS, shot), open(os.path.join(OUT, "%04d.json" % (f + 1)), "w"))
        nx = os.path.join(OUT, "%04d.png" % (f + 1)); shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
    print("frame %s t=%.2f %.1fs" % (path, t, time.time() - t0), flush=True)

