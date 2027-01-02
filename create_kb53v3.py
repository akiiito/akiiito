"""
create_kb53.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第53話「充電は、30分までです」（雷獣）
  python create_kb53.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens] [--redo a-b]
  型D 数字のタイムリミット（充電は 1回30分まで／停電まで 0:30）・L0。rules §22（伸びるリールの型）を初めて適用。第52話の予告＝雷獣（雷といっしょに、落ちてくる客／しっぽが光る／おへそに、かくれる）
  0.15秒：稲光 → 光るしっぽの獣が充電コーナーに落ちる → 1.6秒 ルール「充電は1回30分まで／停電まで 0:30」→ 5.0秒 獣がシンのおへそへ（新しい制約）
  → 9.0秒 大きくなって減りが倍速（経過1秒で2秒へる）→ レイ（電子レンジを指す）「…500ワット、どうぞ」→ ぴっ・ぶーん・チン → 数字が逆回転
  → レシート → 満腹の獣がレジの上で丸くなり、しっぽが光るたびにレジの画面がつく →「…非常用電源、です」→ 答えのカード → 決め台詞
  → §19 F1：ドアの外に、腕じゅうに目のある客の影＝百々目鬼。小物に文字は入れない（数字は UI で出す）。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb53_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB53v3" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb53_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB53
    LINES = [list(l) for l in KB53]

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
# v3：店内ルールの看板を、画像の色そのままで光る材質に（白く飛ばない・読める）
PMAT = ST.etex("poster_v3", A("kb6_poster.png"), 0.85)
for _nm in ("poster", "poster2"):
    _o = bpy.data.objects.get(_nm)
    if _o: _o.data.materials.clear(); _o.data.materials.append(PMAT)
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
    "sweep": {"R": ((-0.12, 0.28, 1.12), (-0.03, 0.46, 1.0)), "L": ((0.12, 0.26, 1.2), (0.03, 0.44, 1.12))},      # ほうき・ちりとり・袋
    "hand": {"R": ((-0.16, 0.3, 1.22), (-0.06, 0.55, 1.18)), "L": ((0.16, 0.3, 1.22), (0.06, 0.55, 1.18))},       # 袋をさし出す
    "bow": {"R": ((-0.16, 0.12, 1.1), (-0.04, 0.22, 0.95)), "L": ((0.16, 0.12, 1.1), (0.04, 0.22, 0.95))},         # 手を前で重ねる
    "point": {"R": ((-0.3, 0.2, 1.38), (-0.5, 0.45, 1.4))},
    "pointL": {"L": ((0.3, 0.2, 1.38), (0.5, 0.45, 1.4))},                                              # あたため、ますか（左手でレンジを指す）
    "press": {"L": ((0.2, 0.3, 1.2), (0.32, 0.5, 1.12))},                                               # レンジのボタン                                             # あちらです（右手で指す）
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "cover": {"R": ((-0.2, 0.15, 1.3), (-0.1, 0.2, 1.55)), "L": ((0.2, 0.15, 1.3), (0.1, 0.2, 1.55))},
              "carry": {"R": ((-0.18, 0.28, 1.15), (-0.12, 0.5, 1.05)), "L": ((0.18, 0.28, 1.15), (0.12, 0.5, 1.05))}}   # 看板をかかえる     # 口に手（あくび・小声）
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


# ---- 輪入道：火のついた木の車輪＋まん中の顔（両面）。店の中では半径0.6
WOODM = ST.cmat("woodw", (0.3, 0.18, 0.09), shade=(0.15, 0.08, 0.04))
FLM = emit_mat("flame", (1.0, 0.38, 0.05), 2.2)
def wheel(nm, r, flames=True, face=True):
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.object; root.name = nm
    bpy.ops.object.empty_add(location=(0, 0, 0)); spin = bpy.context.object; spin.name = nm + "_spin"; spin.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.1, location=(0, 0, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.name = nm + "_rim"; o.data.materials.append(WOODM); o.parent = spin
    for k in range(8):
        o = ST.bx(nm + "_spoke%d" % k, (0, 0, 0), (r * 0.06, r * 0.05, r * 1.9), WOODM, 0.0); o.parent = spin; o.rotation_euler = (0, math.radians(22.5 * k), 0)
    fl = []
    if flames:
        for k in range(14):
            a_ = 2 * math.pi * k / 14
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r * 0.16, depth=r * 0.5, location=(r * 1.1 * math.cos(a_), 0, r * 1.1 * math.sin(a_))); o = bpy.context.object
            o.name = nm + "_fl%d" % k; o.data.materials.append(FLM); o.parent = spin; o.rotation_euler = (0, math.pi / 2 - a_, 0); fl.append(o)




# ---- 充電コーナー（店の前の窓ぎわ）：小さな台＋充電ボックス（緑のランプ）
CH = V((-1.55, -4.45, 0.0))
TABLEM = ST.cmat("chtable", (0.85, 0.86, 0.88), shade=(0.6, 0.62, 0.66), gloss=0.3)
ST.bx("prop_chtable", (CH.x, CH.y, 0.72), (0.9, 0.5, 0.04), TABLEM, 0.01)
ST.bx("prop_chleg", (CH.x, CH.y, 0.36), (0.08, 0.08, 0.72), TABLEM, 0.0)
ST.bx("prop_chbase", (CH.x, CH.y, 0.02), (0.4, 0.4, 0.04), TABLEM, 0.0)
ST.bx("prop_chbox", (CH.x, CH.y - 0.12, 0.86), (0.5, 0.18, 0.24), ST.cmat("chbox", (0.2, 0.22, 0.26), gloss=0.3), 0.01)
LEDM = emit_mat("chled", (0.2, 1.0, 0.45), 3.0); LEDR = emit_mat("chledr", (1.0, 0.15, 0.1), 3.0)
CHLED = []
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=0.018, location=(CH.x - 0.18 + k * 0.12, CH.y - 0.02, 0.93)); o = bpy.context.object; o.name = "prop_chled%d" % k; o.data.materials.append(LEDM); CHLED.append(o)
CABLEM = ST.cmat("cable", (0.08, 0.08, 0.09))
CABLES = [strip("prop_cable%d" % k, CABLEM) for k in range(3)]
# ---- 電子レンジ（カウンターの左はし・扉はレイ側）
MW = V((0.5, 2.72, 1.01))
MWM = ST.cmat("mwbody", (0.9, 0.9, 0.88), shade=(0.62, 0.62, 0.62), gloss=0.35)
for nm, c, sz in (("prop_mwback", (0, -0.17, 0.16), (0.5, 0.04, 0.32)), ("prop_mwtop", (0, 0.02, 0.305), (0.5, 0.38, 0.03)), ("prop_mwbot", (0, 0.02, 0.015), (0.5, 0.38, 0.03)),
                 ("prop_mwleft", (-0.235, 0.02, 0.16), (0.03, 0.38, 0.32)), ("prop_mwright", (0.19, 0.02, 0.16), (0.12, 0.38, 0.32))):
    ST.bx(nm + "_body", (MW.x + c[0], MW.y + c[1], MW.z + c[2]), sz, MWM, 0.01)                   # 前（レイ側）があいた箱：扉をあけると中が見える
MWIN = emit_mat("mwin", (1.0, 0.72, 0.35), 0.0)
o = ST.bx("prop_mwin", (MW.x - 0.05, MW.y - 0.14, MW.z + 0.16), (0.36, 0.01, 0.24), MWIN, 0.0); MWIN_O = o
bpy.ops.object.empty_add(location=(MW.x - 0.25, MW.y + 0.215, MW.z + 0.16)); MWH = bpy.context.object; MWH.name = "prop_mwhinge"
MWDM = emit_mat("mwdoorm", (1.0, 0.6, 0.25), 0.0)
MWD = ST.bx("prop_mwdoor", (0, 0, 0), (0.42, 0.02, 0.3), ST.cmat("mwdoor", (0.18, 0.2, 0.22), gloss=0.6), 0.005)
o = ST.bx("prop_mwwin", (0, 0, 0), (0.3, 0.005, 0.2), MWDM, 0.0); o.parent = MWH; o.location = (0.17, 0.017, 0); MWD.parent = MWH; MWD.location = (0.19, 0.005, 0)
MWPANEL = emit_mat("mwpanel", (0.3, 0.95, 0.7), 1.5)
o = ST.bx("prop_mwpanel", (MW.x + 0.19, MW.y + 0.195, MW.z + 0.2), (0.08, 0.01, 0.12), MWPANEL, 0.0)
o = ST.bx("prop_mwbtn", (MW.x + 0.19, MW.y + 0.2, MW.z + 0.08), (0.05, 0.015, 0.04), ST.cmat("mwbtn", (0.85, 0.3, 0.2)), 0.004); MWBTN = o
# ---- レジの画面（1台目）を上からおおう光る板：しっぽが光るたびに明るく
REGGLOW = emit_mat("regglow", (0.55, 0.95, 1.0), 0.0)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.05, 2.79, 1.336), rotation=(math.radians(90 - 15), 0, 0)); o = bpy.context.object; o.name = "prop_regglow"; o.scale = (0.33, 0.23, 1); o.data.materials.append(REGGLOW)
# ---- 雷獣：黒い体・とがった耳・光るしっぽ（第52話の予告の影と同じ形）＋黄色い目
BEASTM = ST.cmat("raiju", (0.1, 0.1, 0.13), shade=(0.04, 0.04, 0.06))
bpy.ops.object.empty_add(location=(0, 0, 0)); BZ = bpy.context.object; BZ.name = "bz_root"
def part(nm, fn, **kw):
    fn(**kw); o = bpy.context.object; o.name = nm; o.parent = BZ; return o
o = part("bz_body", bpy.ops.mesh.primitive_uv_sphere_add, segments=20, ring_count=10, radius=0.3, location=(0, 0, 0.32)); o.scale = (0.8, 1.45, 0.75); o.data.materials.append(BEASTM)
o = part("bz_head", bpy.ops.mesh.primitive_uv_sphere_add, segments=20, ring_count=10, radius=0.2, location=(0, 0.42, 0.5)); o.data.materials.append(BEASTM)
for ex in (-0.09, 0.09):
    o = part("bz_ear", bpy.ops.mesh.primitive_cone_add, vertices=4, radius1=0.07, depth=0.2, location=(ex, 0.42, 0.74)); o.data.materials.append(BEASTM)
for lx in (-0.13, 0.13):
    for ly in (-0.22, 0.22):
        o = ST.bx("bz_leg", (lx, ly, 0.12), (0.07, 0.07, 0.24), BEASTM, 0.0); o.parent = BZ
EYEM = emit_mat("bz_eyem", (1.0, 0.7, 0.0), 2.2)
BZEYES = []
for ex in (-0.075, 0.075):
    o = part("bz_eye", bpy.ops.mesh.primitive_uv_sphere_add, segments=10, ring_count=5, radius=0.045, location=(ex, 0.6, 0.54)); o.data.materials.append(EYEM); BZEYES.append(o)
TAILM = emit_mat("sk_tailm", (1.0, 0.72, 0.05), 2.6)
BZTAIL = []
for k in range(6):
    o = part("sk_glowt%d" % k, bpy.ops.mesh.primitive_uv_sphere_add, segments=10, ring_count=5, radius=0.075 - k * 0.007, location=(0, -0.45 - k * 0.09, 0.42 + k * 0.1)); o.data.materials.append(TAILM); BZTAIL.append(o)
BOLTM = emit_mat("boltm", (1.0, 0.95, 0.5), 8.0)
BOLTS = [strip("prop_bolt%d" % k, BOLTM) for k in range(10)]          # 雷（窓の外）・ばちばち（獣 → レジ）
BELLY = emit_mat("prop_bellym", (1.0, 0.8, 0.2), 4.0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.06, location=(0, 0, 0)); BELLY_O = bpy.context.object; BELLY_O.name = "prop_belly"; BELLY_O.data.materials.append(BELLY)
# ---- 次の客の予告（§19 F1）：ドアの外に、腕じゅうに目のある客の影＝百々目鬼。顔は見せない
SILM = ST.cmat("silm", (0.06, 0.06, 0.08))
bpy.ops.object.empty_add(location=(0, 0, 0)); SIL = bpy.context.object; SIL.name = "sk_sil"
def spart(nm, fn, **kw):
    fn(**kw); o = bpy.context.object; o.name = nm; o.parent = SIL; return o
o = spart("sk_torso", bpy.ops.mesh.primitive_cylinder_add, vertices=16, radius=0.28, depth=1.1, location=(0, 0, 0.95)); o.data.materials.append(SILM)
o = spart("sk_shead", bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=8, radius=0.2, location=(0, 0, 1.7)); o.data.materials.append(SILM)
for sx in (-1, 1):
    o = ST.bx("sk_arm", (sx * 0.52, 0, 1.55), (0.12, 0.12, 0.8), SILM, 0.0); o.parent = SIL; o.rotation_euler = (0, sx * math.radians(35), 0)
o = ST.bx("sk_legs", (0, 0, 0.2), (0.4, 0.2, 0.4), SILM, 0.0); o.parent = SIL
SEYEM = emit_mat("sk_glowe", (1.0, 1.0, 0.95), 3.0)
SEYES = []
for sx in (-1, 1):
    for k in range(6):
        h = 1.25 + k * 0.11; o = spart("sk_glowe%d" % k, bpy.ops.mesh.primitive_uv_sphere_add, segments=8, ring_count=4, radius=0.028, location=(sx * (0.36 + (h - 1.2) * 0.62), -0.08, h)); o.data.materials.append(SEYEM); SEYES.append((k + (sx > 0) * 6, o))
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.45, -16.0, 3.0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object
o.name = "frglow"; o.scale = (30, 12, 1); FGLOWM = emit_mat("frglow", (0.45, 0.55, 0.75), 1.0); o.data.materials.append(FGLOWM); FGLOW = o
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "sk_", "bz_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = o.name.startswith(("bz_body", "bz_head", "prop_mwback", "prop_mwtop", "prop_chtable"))   # 接触影：獣・レンジ・台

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

def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})



# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit", "frglow",
     "prop_bolt", "prop_mist", "sk_glow", "outside_ground"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("prop_", "sk_", "bz_")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}



# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0)); SHIN0 = V((2.62, 3.3, 0))
HOVER = V((1.55, 1.75, 1.15))                                  # バトル：カウンターの前に浮かぶ
REG1 = V((1.05, 2.66, 1.13))                                   # オチ：レジ1台目の上
D1 = KAIRIKI + 0.8; D2 = HODEN + 0.5
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_state(t):
    pn = "idle"; look = flat(REI0, HOVER)
    if t < NAVEL: look = flat(REI0, V((-1.0, -4.0, 0)))
    if D2 <= t < LED - 0.25: pn = "stagger"
    if LED - 0.2 <= t < HIT1 - 0.3: pn = "pointL"
    if HIT1 - 0.3 <= t < HIT3 + 0.3: pn = "press"; look = flat(REI0, MW)
    if TANJOU <= t < TAG: look = flat(REI0, REG1)
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    look = flat(SHIN0, V((-1.0, -4.0, 0))); pn = "idle"
    if SHIN1 - 0.1 <= t < SHIN1 + 0.8: pn = "flail"
    if NAVEL + 0.25 <= t < KAIRIKI: pn = "cover"; look = flat(SHIN0, V((1.6, 1.0, 0)))
    if t >= KAIRIKI: look = flat(SHIN0, HOVER)
    if D2 <= t < D2 + 0.8: pn = "flail"
    if t >= KO: look = flat(SHIN0, MW)
    if t >= TANJOU: look = flat(SHIN0, REG1)
    hop = 0.04 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def belly(t): m = shin_state(twos(t))[0]; return m @ V((0, 0.17, 1.0))
def bz_state(t):
    """(位置, 向き, 大きさ, 見えるか, 目)"""
    land = CH + V((0.05, 0.14, 0.74))
    if t < BOLT: return land + V((0, 0, 3.0)), PY, 0.55, False, "open"
    if t < BOLT + 0.2: return land + V((0, 0, 3.0 * (1 - ramp(t, BOLT, 0.2)))), PY, 0.55, True, "open"
    if t < NAVEL: return land, flat(land, V((-0.95, -3.55, 0))), 0.55, True, ("half" if blink(t, 2) else "open")
    if t < NAVEL + 0.45:
        u = ramp(t, NAVEL, 0.45); b = belly(t)
        return land.lerp(b, u) + V((0, 0, 1.2 * math.sin(math.pi * u))), flat(land, b), 0.55 * (1 - 0.8 * u), True, "open"
    if t < KAIRIKI: return belly(t), PY, 0.1, False, "open"                           # 服の中（おへそが光る）
    if t < KAIRIKI + 0.4:
        u = ramp(t, KAIRIKI, 0.4); return belly(t).lerp(HOVER, u), flat(HOVER, V((1.2, -0.7, 0))), lerp(0.1, 0.9, u), True, "open"
    s = 0.9 + 0.8 * ramp(t, DOUBLE, 0.4)                                               # 難化：大きくなる
    bob = V((0, 0, 0.05 * math.sin(t * 5)))
    if t < HIT1: return HOVER + bob, flat(HOVER, V((1.2, -0.7, 0))), s, True, "open"
    if t < HIT1 + 0.35:
        u = ramp(t, HIT1 - 0.05, 0.35); p = HOVER.lerp(MW + V((-0.05, 0.02, 0.06)), u) + V((0, 0, 0.35 * math.sin(math.pi * u)))
        return p, flat(HOVER, MW), lerp(s, 0.32, u), True, "open"
    if t < KO: return MW + V((-0.05, 0.02, 0.06)), V((math.cos(t * 3), math.sin(t * 3), 0)), 0.32, True, "happy"   # レンジの中（ターンテーブルでゆっくり回る）
    if t < TANJOU:
        u = ramp(t, KO + 0.2, 0.5); return (MW + V((-0.05, 0.02, 0.06))).lerp(MW + V((0.05, -0.05, 0.33)), u), NY, 0.42, True, "happy"
    u = ramp(t, TANJOU, 0.4); p = (MW + V((0.05, -0.05, 0.33))).lerp(REG1, u) + V((0, 0, 0.25 * math.sin(math.pi * u)))
    return p, NY, 0.42, True, ("closed" if t >= TANJOU + 0.5 else "happy")
def rei_cu(t, dist=0.9, up=0.02, down=0.08, lens=26, side=0.0):
    m = rei_state(twos(t))[0]; h = head(m); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * dist + sd * side + V((0, 0, up)), h + V((0, 0, -down)), lens
def shin_cu(t, dist=1.0, up=0.05, down=0.0, lens=26, side=0.0, h_=1.5):
    m = shin_state(twos(t))[0]; h = head(m, h_); f = m.to_3x3() @ PY; f.z = 0; f.normalize(); sd = V((-f.y, f.x, 0))
    return h + f * dist + sd * side + V((0, 0, up)), h + V((0, 0, -down)), lens

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((-1.55, -0.9, 1.3)), V((-1.55, -4.6, 1.0)), 34)                          # 店の中から：窓の外の稲光・充電コーナーに落ちる獣
CH_CAM = (V((-0.95, -3.55, 1.05)), V((-1.55, -4.45, 0.85)), 30)                        # 寄り：充電コーナーの獣（数字）
BELLY_CAM = lambda t: shin_cu(t, 1.35, -0.1, 0.25, 26, 0.0)                            # シン（おなかが光る）
BIG_CAM = (V((1.5, -0.7, 1.35)), V((1.6, 2.4, 1.3)), 24)                              # 客側から：カウンターの前に浮かぶ獣・うしろにレイとシン
POV_CAM = (V((1.2, 3.4, 1.6)), V((0.45, 2.7, 1.15)), 28)                              # レジの手元（レイの目線）：電子レンジ
REC_CAM = (V((0.75, 0.75, 1.35)), V((2.0, 3.2, 1.35)), 22)
REG_CAM = (V((1.25, 1.6, 1.3)), V((1.05, 2.72, 1.62)), 30)                            # 寄り：レジの上で丸くなった獣と画面
NEXT_CAM = (V((1.5, -2.6, 1.2)), V((1.5, -9.0, 1.2)), 24)
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < 0.35: return shin_cu(t, 0.62, 0.0, 0.04, 28) + ("open",)   # v3（2027-01-02 本人指示）：0秒は顔の寄り（シン）
    if t < SHIN1 - 0.05: return OPEN_CAM + ("open",)
    if t < PROB - 0.05: return shin_cu(t, 0.95, 0.03, 0.02) + ("shin1",)
    if t < REI1 - 0.1: return CH_CAM + ("charge",)
    if t < NAVEL - 0.1: return rei_cu(t, 0.9, 0.02, 0.06) + ("rei1",)
    if t < FIGHT0 - 0.35: return BELLY_CAM(t) + ("belly",)
    if t < LED - 0.1: return BIG_CAM + ("big",)
    if t < HIT1 - 0.35: return rei_cu(t, 0.95, -0.02, 0.1, 26, -0.2) + ("led",)
    if t < RECEIPT - 0.1: return POV_CAM + ("pov",)
    if t < TANJOU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1: return REG_CAM + ("ochi",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); return rei_cu(t, lerp(1.25, 1.1, u), -0.1, 0.06, 26, 0.22) + ("tagline",)
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITS = [(BOLT, 0.02, 0.4), (KAIRIKI, 0.012, 0.3), (D1, 0.015, 0.5), (DOUBLE, 0.01, 0.3), (D2, 0.018, 0.5), (HIT1, 0.004, 0.2), (HIT3, 0.006, 0.3), (KO, 0.01, 0.4)]
HITS = [(a_, g_ * 2.5, d_) for a_, g_, d_ in HITS]   # v3：揺れを強く
SNAP = [a_ for a_, g_, d_ in HITS if g_ >= 0.02]
STOPS = SNAP
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive: c.hide_render = h
def flash_at(t):
    if BOLT <= t < BOLT + 0.12 or BOLT + 0.22 <= t < BOLT + 0.3: return True
    return t >= NEXT - 0.05 and ((t - NEXT) % 1.4) < 0.1
def place(t):
    tc = twos(t)
    for a_ in STOPS:
        if a_ <= t < a_ + 0.125: tc = twos(a_)                                             # v3：衝突の瞬間、3コマ止める
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    lens = lens * (1 + max([0.2 * max(0.0, 1 - (t - a_) / 0.25) for a_ in SNAP if t >= a_] + [0.0]))   # v3：スナップズーム
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc); rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc); svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose in ("flail", "cover"): se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "shock" if mouth("shin", t) else "base"
    elif DOUBLE <= tc < LED: se = "shockc"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 雷獣
    p, fwd, s_, bvis, be = bz_state(tc)
    bvis = bvis and t < NEXT - 0.05 and not (shot == "led")
    BZ.matrix_world = Matrix.Translation(p) @ rot_to(fwd) @ Matrix.Diagonal((s_, s_, s_, 1)); hide_tree(BZ, not bvis)
    for o in BZEYES: o.scale = (1, 1, {"half": 0.4, "happy": 0.3, "closed": 0.12}.get(be, 1.0))
    tailk = 1.0 + 0.5 * (DOUBLE <= tc < HIT1) + 0.3 * math.sin(tc * 20)
    pulse = TANJOU + 0.5 <= tc and ((tc - TANJOU) % 0.8) < 0.25                        # オチ：しっぽが光るたびに
    for k, o in enumerate(BZTAIL): sk = tailk * (1.6 if pulse else 1.0); o.scale = (sk, sk, sk)
    # おへそが光る（服の中）
    bo = NAVEL + 0.45 <= tc < KAIRIKI and svis; BELLY_O.hide_render = not bo
    if bo: BELLY_O.location = belly(tc) + (cp - belly(tc)).normalized() * 0.03
    # 充電コーナー：獣がいるあいだ、ランプが赤く・ケーブルが獣へ
    onch = BOLT + 0.2 <= tc < NAVEL
    for k, o in enumerate(CHLED): o.data.materials[0] = LEDR if (onch and (int(tc * 8) + k) % 2 == 0) else LEDM
    for k, o in enumerate(CABLES):
        on = onch; o.hide_render = not on
        if on: stretch(o, V((CH.x - 0.12 + k * 0.12, CH.y - 0.02, 0.86)), p + V((0, -0.12 * s_ / 0.55, 0.25 * s_ / 0.55)), 0.012, 0.012)
    # レンジ
    dang = math.radians(-100) * (ramp(tc, HIT1 - 0.3, 0.2) * (1 - ramp(tc, HIT1 + 0.3, 0.15)) + ramp(tc, KO, 0.2))
    MWH.rotation_euler = (0, 0, -dang)
    heat = HIT2 - 0.05 <= tc < HIT3 + 0.05
    MWIN.node_tree.nodes["Emission"].inputs["Strength"].default_value = 2.5 if heat else 0.3
    MWDM.node_tree.nodes["Emission"].inputs["Strength"].default_value = 2.2 if heat else 0.05
    MWBTN.scale = (1, 0.5 if HIT1 <= tc < HIT1 + 0.15 else 1.0, 1)
    REGGLOW.node_tree.nodes["Emission"].inputs["Strength"].default_value = 3.0 if pulse else 0.0
    bpy.data.objects["prop_regglow"].hide_render = not pulse                          # 光らないときは、もとのレジの画面を見せる（hold の確認で直し）
    # 雷（窓の外）・ばちばち（獣 → レジ）
    fl = flash_at(t); rr_ = random.Random(int(tc * 24))
    lp = [V((-1.2 + (0.5 if k % 2 else -0.3), -11.0, 7.5 - k * 1.2)) for k in range(7)] if tc < 1.0 else [V((2.6 + (0.4 if k % 2 else -0.2), -12.0, 7.0 - k * 1.15)) for k in range(7)]
    bb = HODEN <= tc < D2 + 0.4
    a_ = p + V((0, 0, 0.3 * s_)); b_ = V((2.1, 2.8, 1.35))
    pts = [a_.lerp(b_, k / 3) + (V((rr_.uniform(-1, 1), rr_.uniform(-1, 1), rr_.uniform(-1, 1))) * 0.1 if 0 < k < 3 else V((0, 0, 0))) for k in range(4)]
    for k, o in enumerate(BOLTS):
        if k < 6:
            o.hide_render = not fl
            if fl: stretch(o, lp[k], lp[k + 1], 0.14, 0.06)
        else:
            j = k - 6; on = bb and j < 3; o.hide_render = not on
            if on: stretch(o, pts[j], pts[j + 1], 0.04, 0.02)
    # 次の客：百々目鬼（ドアの外・腕の目がひとつずつひらく）
    nb = t >= NEXT - 0.05
    SIL.location = V((1.3, -6.4, 0.0)); hide_tree(SIL, not nb)
    for k, o in SEYES: o.hide_render = not (nb and t >= NEXT + 0.15 * k)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        for o in CEIL: o.data.color = (0.72, 0.95, 0.93); o.data.energy = 62            # 青緑の店内
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = (900 if fl else 40); DOORL.location = (0.0, -6.0, 2.5); DOORL.data.color = (0.8, 0.85, 1.0)
        CANDL.data.energy = 55; CANDL.data.color = (1.0, 0.66, 0.35); CANDL.location = V((1.5, 2.9, 1.9))   # 暖色のレジ
        if heat or pulse: CANDL.data.energy = 110
        HOT.data.energy = 45
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.85, 0.35) if shot in ("open", "charge", "big", "belly") else (1.0, 0.7, 0.4) if shot in ("pov", "ochi") else (1.0, 0.82, 0.55)
        RIM.data.energy = 1.3 * 220 if shot in ("open", "charge", "big", "ochi") else 150   # v3：輪郭の光を強く
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot


IMPS = [(BOLT, 0.7), (NAVEL + 0.45, 0.5), (D1, 0.6), (DOUBLE, 0.5), (D2, 0.6), (HIT1, 0.4), (HIT2, 0.4), (HIT3, 0.5), (KO, 0.6), (TANJOU + 0.5, 0.4), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(PROB, REI1), (OCHI, TAG), (TAG, NEXT)]
SPEED = [(BOLT, SHIN1), (KAIRIKI, KAIRIKI + 1.0), (DOUBLE, HODEN + 0.8), (NEXT, END)]
def meta(t, shot):
    return {"t": t, "shot": shot, "imp": max([spike(t, a, g, 0.3) for a, g in IMPS] + [0.0]),
            "focus": any(a <= t < b for a, b in FOCUS), "speed": any(a <= t < b for a, b in SPEED)}

REDO = [int(x) for x in arg("--redo", "").split("-") if x]   # 描きなおすコマの範囲（このフォルダの自分のコマだけ。一時ファイル → os.replace）
frames = TEST if TEST else list(range(1, N + 1, 2))
for f in frames:
    t = (f - 1) / FPS
    path = os.path.join(OUT, "%04d.png" % f)
    if not TEST and os.path.exists(path) and not (REDO and REDO[0] <= f <= REDO[1]):
        nx = os.path.join(OUT, "%04d.png" % (f + 1))
        if f + 1 <= N and not os.path.exists(nx):
            os.link(path, nx + ".cp"); os.replace(nx + ".cp", nx)   # v3：容量節約（同じ絵はハードリンク）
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
        nx = os.path.join(OUT, "%04d.png" % (f + 1)); os.link(path, nx + ".cp"); os.replace(nx + ".cp", nx)   # v3：容量節約（同じ絵はハードリンク）
    print("frame %s t=%.2f %.1fs" % (path, t, time.time() - t0), flush=True)

