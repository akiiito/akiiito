"""
create_kb34.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第33話「袋は、ご利用ですか」（猫又）
  python create_kb34.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型A 格闘・L1。第32話の予告＝猫又。尺25.0秒・0秒目に一番おかしい絵（2026-12-13 ユーザー指示）
  0秒目：二本足で立つ、しっぽ2本のねこが、レジにねこ缶を12こ「…ねこ缶、12こ」→「…袋は、ご利用ですか」→「いらん」（見つめたまま缶を落とす）
  → 技：おとし技・ねこパンチ百連 → PINCH → §19 C2（A ねこじゃらし／B 紙袋）→ レイ「…袋、ご用意しました」（接客技⑱）
  → がさっ・じーっ・すっぽり → K.O.（袋にとびこむ。しっぽ2本だけ出ている）→「…いる」→ レシート＋シン「袋に、負けた…」→ 決め台詞
  → §19 F1：ドアの外に、両手を前にのばして跳ぶ影（おふだ・ぼうし）。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb34_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB34" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb34_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB34
    LINES = [list(l) for l in KB34]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},   # のびる腕に、よろける
    "receipt": {"R": ((-0.2, 0.28, 1.32), (-0.12, 0.62, 1.5)), "L": ((0.2, 0.02, 1.15), (0.22, 0.05, 0.9))},     # レシートを、おでこへ
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "reach": {"R": ((-0.2, 0.3, 1.42), (-0.12, 0.66, 1.55)), "L": ((0.22, 0.02, 1.15), (0.24, 0.05, 0.9))}}   # おでこのお札に、手をのばす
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

# ---- キョンシー：青白い顔・紺の長い服・黒いぼうし（赤い玉）・両手を前にのばす。体は T.boy をぬりかえる
SKIN = (0.8, 0.88, 0.8); ROBE = (0.16, 0.2, 0.45)
KYON_POSES = {"out": {"R": ((-0.17, 0.3, 1.4), (-0.17, 0.62, 1.4)), "L": ((0.17, 0.3, 1.4), (0.17, 0.62, 1.4))},          # 両手を前へ、まっすぐ
              "stretch": {"R": ((-0.17, 0.62, 1.42), (-0.15, 1.15, 1.42)), "L": ((0.17, 0.62, 1.42), (0.15, 1.15, 1.42))}}  # のびる両腕
HATM = ST.cmat("kyonhat", (0.08, 0.08, 0.1), shade=(0.03, 0.03, 0.05))
REDM = ST.cmat("kyonred", (0.85, 0.12, 0.12), shade=(0.5, 0.05, 0.05))
GOLDM = ST.cmat("kyongold", (0.95, 0.78, 0.3), shade=(0.65, 0.5, 0.15))
def hat(nm, parent):
    for k, (r, dz, z, m) in enumerate(((0.145, 0.11, 1.73, HATM), (0.175, 0.02, 1.68, HATM))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=dz, location=(0, -0.01, z)); o = bpy.context.object
        o.name = "%s_hat%d" % (nm, k); o.data.materials.append(m); o.parent = parent
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.032, location=(0, -0.01, 1.81)); o = bpy.context.object
    o.name = nm + "_hatball"; o.data.materials.append(REDM); bpy.ops.object.shade_smooth(); o.parent = parent
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.03, depth=0.01, location=(0, 0.135, 1.73), rotation=(math.radians(90), 0, 0)); o = bpy.context.object
    o.name = nm + "_hatbadge"; o.data.materials.append(GOLDM); o.parent = parent
def kyon_body(nm, arms):
    r_ = T.boy(nm, (0, 0, 0), hair=(0.06, 0.06, 0.08), face="kyon", arms=arms)[0]
    recolor(r_, {"blazer": ROBE, "pants": (0.08, 0.08, 0.12), "skin": SKIN, "shoe": (0.05, 0.05, 0.06), "shirt": (0.9, 0.75, 0.3)}, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_bang",)): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.24, radius2=0.17, depth=0.62, location=(0, 0, 0.62), end_fill_type="NOTHING")   # 長い服のすそ
    o = bpy.context.object; o.name = nm + "_robe"; o.scale = (1.0, 0.85, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.008; o.parent = r_
    hat(nm, r_)
    return r_
KYON = {pn: kyon_body("kyon_" + pn, arms) for pn, arms in KYON_POSES.items()}
KYONB = kyon_body("kyonb_out", KYON_POSES["out"])                                   # §19 C3：店のおくの、小さいキョンシー（ずっと動かない）
OFUDA, _ = decal_plane("prop_ofuda", A("kb34_ofuda.png"))
OFUDAB, _ = decal_plane("prop_ofudab", A("kb34_ofuda.png"))
RSTRIP, _ = decal_plane("prop_receipt", A("kb34_receipt.png"))
# ---- 小物：ぴょんぴょん地震で落ちる物
rnd = random.Random(34)
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(24):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(0.4, 3.4), rnd.uniform(1.4, 3.7), 0)), rnd.uniform(0, 1.0), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：ドアの外、満月を見上げる、耳のとがった毛深い影（横向き）。小物に文字は入れない
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); WOLF = bpy.context.object; WOLF.name = "wolf_root"
def wpart(nm, op, m=SILM, **kw):
    op(**kw); o = bpy.context.object; o.name = nm; o.data.materials.append(m); o.parent = WOLF; return o
wpart("wolf_body", bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=8, radius=0.3, location=(0, 0.05, 1.15)).scale = (0.9, 0.75, 1.5)   # 背中を丸めた体
for sx in (-1, 1):
    wpart("wolf_leg", bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=0.09, depth=0.75, location=(0.12 * sx, 0, 0.37))
    o = wpart("wolf_arm", bpy.ops.mesh.primitive_cylinder_add, vertices=10, radius=0.07, depth=0.7, location=(0.3 * sx, 0.12, 1.05)); o.rotation_euler = (math.radians(-15), math.radians(10 * sx), 0)
    o = wpart("wolf_ear", bpy.ops.mesh.primitive_cone_add, vertices=4, radius1=0.07, radius2=0.0, depth=0.2, location=(0.08 * sx, 0.12, 1.98)); o.rotation_euler = (math.radians(-25), math.radians(-12 * sx), 0)
wpart("wolf_head", bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=8, radius=0.17, location=(0, 0.16, 1.8))
o = wpart("wolf_snout", bpy.ops.mesh.primitive_cone_add, vertices=12, radius1=0.09, radius2=0.04, depth=0.24, location=(0, 0.34, 1.86)); o.rotation_euler = (math.radians(-70), 0, 0)   # 上を向いた鼻づら
o = wpart("wolf_tail", bpy.ops.mesh.primitive_cone_add, vertices=10, radius1=0.09, radius2=0.01, depth=0.55, location=(0, -0.3, 0.8)); o.rotation_euler = (math.radians(-130), 0, 0)
MOONM = emit_mat("moon", (1.0, 0.95, 0.75), 6.0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.9, location=(1.3, -13.0, 2.4)); MOON = bpy.context.object; MOON.name = "moon"; MOON.data.materials.append(MOONM)
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "wolf", "moon"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("kyon",)): o.visible_shadow = False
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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "kyon")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})


# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "prop_ofuda", "prop_receipt", "moon"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "kyon")): return 0.0045
    if n.startswith(("prop_", "wolf")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
KYON_FACE = {pn: bpy.data.materials["kyon_%s_facemat" % pn] for pn in KYON}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
SHIN_P = V((2.0, 3.05, 0))                                   # お札をはがしに、レイのとなりへ
K_C = V((1.62, 1.78, 0))                                      # レジの前（キョンシー）
KB_P = V((0.3, -2.0, 0))                                    # §19 C3：店のおくの、小さいキョンシー
PEEL = AZUKA + 0.85                                          # お札がはがれる瞬間
D1 = JUMP + 0.9; D2 = ARMS + 0.6                             # 技が当たる瞬間（make_reel_kb34 と同じ）
def kyon_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    m_ = mouth("kyon", t)
    pn = "out"; p = K_C.copy(); look = flat(K_C, REI0)
    e = "talk" if m_ else "base"
    if t < 1.1:                                                                        # 0秒目：ぴょん、ぴょんと跳んでくる
        u = ramp(t, 0.0, 1.1); p = V((K_C.x, lerp(1.15, K_C.y, u), 0.16 * abs(math.sin(math.pi * t * 2.8))))
    if WAKE - 0.05 <= t: e = "wildtalk" if m_ else "wild"
    if WAKE <= t < JUMP: p = p + V((0.012 * math.sin(t * 60), 0, 0))                    # ぶるぶる
    if JUMP <= t < ARMS:                                                               # ぴょんぴょん地震
        u = t - JUMP; p = p + V((0.12 * math.sin(u * 3.1), 0, 0.42 * abs(math.sin(math.pi * u * 1.6))))
    if ARMS <= t < OKAESHI - 0.2: pn = "stretch"
    if t >= HIT2: e = "stoptalk" if m_ else "stop"                                    # ペタッ → 止まる
    vis = t < TAG - 0.1                                                                # 決め台詞の前に、ぴょんぴょん帰る（レイのアップに腕がかからない）
    return Matrix.Translation(p) @ rot_to(look), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, K_C); p = REI0
    if D2 <= t < OKAESHI - 0.1: pn = "stagger"
    if OKAESHI + 0.3 <= t < KO: pn = "receipt"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(p) @ rot_to(look), pn, True
def shin_state(t):
    u = ramp(t, AZUKA - 0.4, 0.35) * (1 - ramp(t, WAKE + 0.5, 0.4))
    p = SHIN0.lerp(SHIN_P, u); look = flat(p, K_C)
    pn = "reach" if AZUKA + 0.2 <= t < PEEL + 0.4 else "idle"
    fl = (GOMEN - 0.1 <= t < GOMEN + 1.2) or (PEEL + 0.4 <= t < WAKE + 0.6)
    if t >= KO: look = flat(SHIN0, K_C)
    if fl: pn = "flail"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def kyon_head(t): return kyon_state(twos(t))[0] @ V((0, 0, 1.57))

def plane_at(o, p, n, w, h, up0=None):
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))
def on_forehead(o, m, w=0.075, h=0.2, flap=0.0):
    """おでこ（ぼうしのつばの下）にたれる紙"""
    R3 = m.to_3x3(); c = m @ V((0, 0.142, 1.575)); n = R3 @ V((0, 1, math.sin(flap) * 0.6))
    plane_at(o, c, n, w, h, R3 @ PZ)

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.55, 3.05, 1.5)), V((1.64, 1.6, 1.3)), 24)                       # カウンターの中から：跳んでくるキョンシー（店のおくに、小さいキョンシー）
AZU_CAM = (V((2.2, 2.85, 1.72)), V((1.68, 1.85, 1.55)), 26)                     # 横から：お札をはがすシン
JUMP_CAM = (V((-1.45, 2.35, 1.75)), V((1.85, 2.4, 1.3)), 22)                     # 横から：ぴょんぴょん地震
ARMS_CAM = (V((-0.4, 2.55, 1.6)), V((1.6, 2.6, 1.4)), 26)                       # カウンターの中から：のびる両腕
HIT_CAM = (V((2.05, 3.5, 1.85)), V((1.62, 2.0, 1.5)), 30)                       # レイの肩ごしに：レシートを、おでこへ
REC_CAM = (V((1.42, 2.95, 1.55)), V((1.62, 1.78, 2.0)), 26)                          # 客側ななめから：止まったキョンシーと、レイとシン
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.95)), 34)                       # レジのうしろから：ドアの外の影と満月
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < NEDAN - 0.1:
        u = ramp(t, 0.0, 1.4); c, l, lens = OPEN_CAM
        return c + V((0.0, 0.08, 0.02)) * u, l + V((0, 0, 0.06)) * u, lens, "open"
    if t < OSATSU - 0.1:
        h = rei_head(t); return h + V((0.03, -0.78, 0.0)), h + V((0, 0, 0.02)), 26, "nedan"          # 正面（キョンシーの手より、こちら側）
    if t < AZUKA - 0.1:
        c = CU(kyon_head(t), flat(K_C, REI0), 0.95, 0.12, 0.0, 30); return c[0], c[1] + V((0, 0, 0.02)), c[2], "osatsu"
    if t < WAKE - 0.05: return AZU_CAM + ("azuka",)
    if t < JUMP - 0.1:
        c = CU(kyon_head(t), flat(K_C, REI0), 0.8, 0.0, -0.02, 30); return c[0], c[1], c[2], "wake"
    if t < GOMEN - 0.1: return JUMP_CAM + ("jump",)
    if t < ARMS - 0.1:
        c = CU(shin_head(t), flat(shin_state(t)[0].translation, K_C), 1.0, 0.1, -0.03, 28); return c[0], c[1], c[2], "gomen"
    if t < OKAESHI - 0.1: return ARMS_CAM + ("arms",)
    if t < HIT1 - 0.1:
        h = rei_head(t); return h + V((0.03, -0.8, -0.02)), h + V((0, 0, -0.1)), 24, "okaeshi"
    if t < KO - 0.05: return HIT_CAM + ("hits",)
    if t < RECEIPT - 0.1:
        c = CU(kyon_head(t), flat(K_C, REI0), 0.85, -0.1, 0.0, 30); return c[0], c[1], c[2], "ko"
    if t < TAG - 0.1: return REC_CAM + ("receipt",)
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.12)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, -0.08)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
LANDS = [JUMP + (k + 1) / 1.6 for k in range(3)]                                  # ぴょんぴょん地震の着地
HITS = [(PEEL, 0.008, 0.2), (D1, 0.02, 0.5), (D2, 0.02, 0.5), (HIT1, 0.006, 0.2), (HIT2, 0.01, 0.25), (HIT3, 0.014, 0.3), (KO, 0.018, 0.4)] + [(a, 0.02, 0.35) for a in LANDS]
def shake(t):
    s = 0.0
    for a, g, d in HITS:
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    rm, rpose, rvis = rei_state(tc)
    rvis = rvis and t < NEXT - 0.05
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    sm, spose, svis = shin_state(tc)
    svis = svis and t < NEXT - 0.05
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    elif t >= KO: se = "blink" if blink(t, 7) else "shockc"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # キョンシー
    km, kpose, kvis, ke = kyon_state(tc)
    for pn, r_ in KYON.items():
        on = pn == kpose and kvis; show(r_, on)
        if on: r_.matrix_world = km
    set_face(KYON_FACE[kpose], A("face_kyon_%s.png" % ke))
    # おふだ：はがすまでは、おでこ。はがれると、くるくる飛んで消える
    if tc < PEEL:
        OFUDA.hide_render = not kvis; on_forehead(OFUDA, km, flap=0.25 * math.sin(t * 7) if t < 1.1 else 0.05 * math.sin(t * 3))
    elif tc < PEEL + 0.6:
        OFUDA.hide_render = False; u = (tc - PEEL) / 0.6
        p0 = km @ V((0, 0.142, 1.575)); p1 = sm @ V((-0.12, 0.66, 1.75))
        p = p0.lerp(p1, u) + V((0, 0, 0.35 * math.sin(math.pi * u)))
        plane_at(OFUDA, p, Matrix.Rotation(u * 9, 3, "Z") @ V((0.3, -1, 0.2)), 0.075, 0.2)
    else: OFUDA.hide_render = True
    # レシート：レイの手で印字されてのびる → ペタッ（おでこ）
    if OKAESHI + 0.4 <= tc < HIT2 and rpose == "receipt":
        RSTRIP.hide_render = False; ln = lerp(0.05, 0.2, ramp(tc, OKAESHI + 0.4, HIT1 + 0.3 - OKAESHI - 0.4))
        hp = rm @ V((-0.12, 0.66, 1.5 - ln / 2)); plane_at(RSTRIP, hp, rm.to_3x3() @ NY, 0.07, ln)
    elif tc >= HIT2 and kvis:
        RSTRIP.hide_render = False; on_forehead(RSTRIP, km, 0.075, 0.2, flap=0.08 * math.sin(t * 5) * max(0.0, 1 - (tc - HIT2) / 0.6))
    else: RSTRIP.hide_render = True
    # §19 C3：店のおくの、小さいキョンシー（ずっと同じ場所で、動かない）
    bm = Matrix.Translation(KB_P) @ rot_to(PY) @ Matrix.Diagonal((0.72, 0.72, 0.72, 1))
    show(KYONB, t < NEXT - 0.05 or True); KYONB.matrix_world = bm; OFUDAB.hide_render = False; on_forehead(OFUDAB, bm)
    # ぴょんぴょん地震：店じゅうの物が落ちる
    for o, p0, d0, spin in SNACKS:
        u = tc - (JUMP + 0.4 + d0)
        on = JUMP <= tc < OKAESHI - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # 次の客：ドアの外、満月を見上げる影
    nb = t >= NEXT - 0.05
    for o in WOLF.children: o.hide_render = not nb
    MOON.hide_render = not nb
    sway = 0.03 * math.sin((t - NEXT) * 2.0)
    WOLF.matrix_world = Matrix.Translation(V((1.35, -5.55, 0))) @ Matrix.Rotation(math.radians(-90) + sway, 4, "Z") @ Matrix.Diagonal((1.15, 1.15, 1.15, 1))
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.45, 0.4) if shot in ("wake", "jump", "arms") else ((1.0, 0.85, 0.65) if shot in ("hits", "ko", "receipt", "tagline") else (0.75, 0.85, 1.0)); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.2, 0.4), (PEEL, 0.4), (WAKE, 0.6), (D1, 0.6), (D2, 0.7), (HIT1, 0.4), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
SPEED = [(JUMP, JUMP + 1.2), (ARMS, ARMS + 0.8), (NEXT, END)]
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
