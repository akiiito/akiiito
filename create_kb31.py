"""
create_kb31.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第31話「お代は、いただいております」（座敷わらし）
  python create_kb31.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型F 日常の異常・L2。第30話の予告＝座敷わらし。毎晩おかしが1つ減る。正体が出る前に3回かくれている（§19 C6：何回見つけた？）
  → 「みつかった」→「お会計は、こちらです」→「やだ」→ 技：かくれんぼ・おかしの雨 → PINCH
  → レイ「お代は、いただいております」（接客技⑯）：古いクッキー缶に、毎晩1枚ずつの10円玉が30年分 → K.O.（うれし泣き）
  → 「しってたの？」→「毎晩、ありがとうございます」→ レシート（ご来店 30年目）→ シン「この店が、つぶれないわけだ」→ 決め台詞
  → §19 F1：レジのトレイに葉っぱ。ドアの外に、丸いおなかと太いしっぽの影。小物に文字は入れない。
"""
import os, sys, math, json, shutil, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb31_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB31" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb31_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB31
    LINES = [list(l) for l in KB31]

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
    "stagger": {"R": ((-0.32, 0.02, 1.25), (-0.45, 0.1, 1.45)), "L": ((0.32, 0.02, 1.25), (0.45, 0.1, 1.45))},  # おかしの雨に、よろける
    "tin": {"R": ((-0.16, 0.22, 1.02), (-0.1, 0.38, 1.06)), "L": ((0.16, 0.22, 1.02), (0.1, 0.38, 1.06))},        # 古いクッキー缶を、両手で持つ
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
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

# ---- 座敷わらし（おかっぱ・赤い着物・黄色い帯）。小さい子なので 0.62 倍
KIMO = {"blazer": (0.86, 0.16, 0.2), "skirt": (0.86, 0.16, 0.2), "ribbon": (0.98, 0.8, 0.3), "sock": (0.97, 0.97, 0.96), "shoe": (0.5, 0.32, 0.2)}
ZASHI_POSES = {"hold": {"R": ((-0.17, 0.16, 1.05), (-0.05, 0.22, 1.12)), "L": ((0.17, 0.16, 1.05), (0.05, 0.22, 1.12))},     # おかしを両手で持つ
               "up": {"R": ((-0.3, 0.06, 1.28), (-0.36, 0.1, 1.5)), "L": ((0.3, 0.06, 1.28), (0.36, 0.1, 1.5))}}             # えいっ（両手を上に）
def bob_hair(root, name, mat):
    """おかっぱ：まっすぐな前髪（眉の上で一直線）と、あごの高さで切りそろえた横・後ろ（第7話の花子と同じ作り方）"""
    for o in list(root.children):
        if o.name.startswith((name + "_bang", name + "_side")): bpy.data.objects.remove(o, do_unlink=True)
    D = math.radians
    for a in range(-56, 57, 8):
        H.lock(name + "_bangx", mat, root, D(a * 0.3), D(80), D(a), D(24), w0=0.05, k0=1.14, k1=1.1, thick=0.007)
    for a in list(range(64, 297, 12)):
        H.lock(name + "_bobx", mat, root, D(a * 0.15), D(82), D(a), D(-32), w0=0.075, k0=1.15, k1=1.18,
               hang=0.02, out=0.05, curl=0.025, thick=0.008)
ZASHI = {}
ZS = 0.62
for pn, arms in ZASHI_POSES.items():
    r_, _ = T.girl("zashi_" + pn, (0, 0, 0), hair=(0.04, 0.04, 0.06), face="zashi", ponytail=False, arms=arms)
    recolor(r_, KIMO)
    hm = [m for o in r_.children if o.name.startswith("zashi_" + pn + "_hair") for m in o.data.materials][0]
    bob_hair(r_, "zashi_" + pn, hm)
    km = bpy.data.materials["zashi_" + pn + "_blazer"]
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.21, radius2=0.14, depth=0.82, location=(0, 0, 0.47)); o = bpy.context.object   # 着物のすそ（足首まで）
    o.name = "zashi_" + pn + "_kimono"; o.data.materials.append(km); o.scale = (1, 0.85, 1); bpy.ops.object.shade_smooth(); o.parent = r_
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.128, depth=0.11, location=(0, 0, 0.97)); o = bpy.context.object             # 帯
    o.name = "zashi_" + pn + "_obi"; o.data.materials.append(bpy.data.materials["zashi_" + pn + "_ribbon"]); o.scale = (1, 0.85, 1); o.parent = r_
    ZASHI[pn] = r_
# ---- 小物：チョコのおかし・古いクッキー缶と10円玉・おかしの雨
CHOCO = ST.bx("prop_choco", (0, 0, 0), (0.1, 0.03, 0.14), ST.cmat("chocom", (0.45, 0.22, 0.12), shade=(0.28, 0.12, 0.06)), 0.006)
CHOCOB = ST.bx("prop_chocob", (0, 0, 0), (0.1, 0.032, 0.04), ST.cmat("chocob", (0.95, 0.85, 0.3), shade=(0.7, 0.55, 0.15)), 0.0)
TINM = ST.cmat("tinm", (0.3, 0.45, 0.66), shade=(0.18, 0.28, 0.45), gloss=0.4)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.12, depth=0.09, location=(0, 0, 0)); TIN = bpy.context.object; TIN.name = "prop_tin"; TIN.data.materials.append(TINM)
bpy.ops.object.empty_add(location=(0, 0, 0)); LIDH = bpy.context.object; LIDH.name = "prop_lidhinge"
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.124, depth=0.02, location=(0, 0.124, 0.01)); LID = bpy.context.object; LID.name = "prop_lid"; LID.data.materials.append(TINM); LID.parent = LIDH
LIDTOP, _ = decal_plane("prop_lidtop", A("kb31_tinlid.png")); LIDTOP.parent = LIDH; LIDTOP.location = (0, 0.124, 0.0205); LIDTOP.scale = (0.24, 0.24, 1)
COPM = ST.cmat("copperm", (0.78, 0.45, 0.25), shade=(0.5, 0.26, 0.12), gloss=0.6)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.112, depth=0.01, location=(0, 0, 0)); COINFILL = bpy.context.object; COINFILL.name = "prop_coinfill"; COINFILL.data.materials.append(COPM)
COINS = []
rnd = random.Random(31)
for k in range(30):
    o, _ = decal_plane("prop_coin%d" % k, A("kb31_coin.png"))
    r = 0.095 * math.sqrt(rnd.random()); a = rnd.uniform(0, 6.28)
    COINS.append((o, V((r * math.cos(a), r * math.sin(a), 0.006 + 0.004 * rnd.random())), rnd.uniform(0, 6.28), rnd.uniform(-0.4, 0.4)))
FLY = list(range(0, 30, 3))                                                       # 30年分：とび上がる10円玉
SNACKM = [ST.cmat("snack%d" % k, c, shade=tuple(x * 0.65 for x in c)) for k, c in enumerate(((0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.4, 0.8, 0.4), (0.95, 0.55, 0.8), (0.95, 0.6, 0.2)))]
SNACKS = []
for k in range(26):
    o = ST.bx("prop_snack%d" % k, (0, 0, 0), (rnd.choice((0.12, 0.16)), 0.05, rnd.choice((0.16, 0.2))), SNACKM[k % 6], 0.008)
    SNACKS.append((o, V((rnd.uniform(1.15, 3.0), rnd.uniform(2.35, 3.6), 0)), rnd.uniform(0, 0.9), V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))))
# ---- 次の客の予告（§19 F1）：レジのお金のトレイに葉っぱ。ドアの外に、丸いおなかと太いしっぽの影
TRAY_P = V((1.58, 2.42, 1.012))
ST.bx("prop_tray", tuple(TRAY_P + V((0, 0, 0.008))), (0.2, 0.13, 0.016), ST.cmat("traym2", (0.15, 0.4, 0.25), shade=(0.08, 0.24, 0.14)), 0.004)
LEAF, _ = decal_plane("prop_leaf", A("kb31_leaf.png"))
SILM = ST.cmat("silm", (0.03, 0.03, 0.04), shade=(0.01, 0.01, 0.02))
bpy.ops.object.empty_add(location=(0, 0, 0)); TANU = bpy.context.object; TANU.name = "tanu_root"
def tpart(nm, op, **kw):
    op(**kw); o = bpy.context.object; o.name = nm; o.data.materials.append(SILM); o.parent = TANU; return o
tpart("tanu_belly", bpy.ops.mesh.primitive_uv_sphere_add, segments=20, ring_count=12, radius=0.36, location=(0, 0, 0.46)).scale = (1, 0.9, 1.05)
tpart("tanu_head", bpy.ops.mesh.primitive_uv_sphere_add, segments=20, ring_count=12, radius=0.21, location=(0, 0, 1.0))
for sx in (-1, 1):
    tpart("tanu_ear", bpy.ops.mesh.primitive_cone_add, vertices=8, radius1=0.07, radius2=0.0, depth=0.12, location=(0.13 * sx, 0, 1.2))
o = tpart("tanu_tail", bpy.ops.mesh.primitive_uv_sphere_add, segments=16, ring_count=10, radius=0.2, location=(0.42, -0.1, 0.32)); o.scale = (1.7, 0.8, 0.8); o.rotation_euler = (0, math.radians(-30), 0)
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "tanu"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("zashi_"): o.visible_shadow = False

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
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "zashi_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "backlit",
     "prop_lidtop", "prop_coin", "prop_leaf"))]
AN.bake_scale([o for o in LINE_OBJS if o.name not in AN.DYN_SCALE])
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("zashi_",)): return 0.004
    if n.startswith(("prop_", "tanu")): return 0.004
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
ZASHI_FACE = {pn: bpy.data.materials["zashi_%s_facemat" % pn] for pn in ZASHI}

# ================================================================ 位置と動き
NY, PY, PX, PZ = V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
def flat(a, b): d = b - a; d.z = 0; return d.normalized() if d.length > 1e-5 else PY
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
SHIN_A = V((-1.2, -0.85, 0))                                 # 冒頭：おかし売り場（たなを見る）
ZW_C = V((1.55, 1.3, 0))                                    # レジの前（座敷わらし）
FLOAT = 0.38                                                 # バトルのあと：ふわっと浮く
PEEK1 = V((-2.16, -3.55, 0))                                  # かくれ①：奥のたなのはし
HOP = [V((2.9, 2.0, 0.3)), V((0.6, 1.9, 0.5)), V((3.35, 3.7, 0.4)), V((1.0, 3.75, 0.6))]   # かくれんぼ：消えては出る
def zashi_state(t):
    """(行列, ポーズ, 見えるか, 顔)"""
    talk = talking("zashi", t); m_ = mouth("zashi", t)
    e = "talk" if m_ else ("blink" if blink(t, 5) else "base")
    pn = "hold"; vis = True
    if t < IRA - 0.1:                                                     # かくれ①：たなのはしから、のぞく
        p = PEEK1 + V((0.04 * math.sin(t * 2.0), 0, 0)); look = PY; e = "smile" if not blink(t, 2) else "blink"
        m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(math.radians(14), 4, "Y")
    elif t < MITSU - 0.1:                                                 # かくれ②：レイのうしろの肩ごし
        p = REI0 + V((0.42, 0.3, 0.46)); look = NY; e = "smile" if not blink(t, 2) else "blink"
        m = Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(math.radians(16), 4, "Y")
    else:
        p = ZW_C.copy(); look = flat(ZW_C, REI0)
        if MITSU - 0.1 <= t < YADA: e = ("smiletalk" if m_ else "smile")
        if YADA <= t < KAKURE: e = "coldtalk" if m_ else "cold"
        if t >= YADA + 0.6: p.z = FLOAT * ramp(t, YADA + 0.6, 0.4) + 0.03 * math.sin(t * 3)
        if KAKURE <= t < DOKO - 0.1:                                      # かくれんぼ：消えては出る
            k = int((t - KAKURE - 0.3) / 0.3)
            if t < KAKURE + 0.3: pn = "up"; e = "smiletalk" if m_ else "smile"
            elif 0 <= k < len(HOP): p = HOP[k]; look = flat(p, REI0); e = "smile"
            else: vis = False
        if DOKO - 0.1 <= t < AME - 0.1:                                   # かくれ③：シンのうしろ
            p = SHIN0 + V((0.36, 0.32, 0.58)); look = NY; e = "smile" if not blink(t, 3) else "blink"
        if AME - 0.1 <= t < ODAI - 0.1:                                   # おかしの雨：カウンターの上で、えいっ
            p = V((1.95, 2.0, 0.72 + 0.04 * math.sin(t * 6))); look = flat(p, REI0); pn = "up"; e = "smiletalk" if m_ else "smile"
        if ODAI - 0.1 <= t < KO:
            p = ZW_C + V((0, 0, FLOAT)); look = flat(ZW_C, REI0); e = "base" if t < HIT1 else "shock"
        if t >= KO:
            p = ZW_C + V((0, 0, FLOAT + 0.03 * math.sin(t * 3))); look = flat(ZW_C, REI0)
            e = "crytalk" if m_ else "cry"
        if t >= RECEIPT - 0.1:                                            # となりに浮かんで、チョコを食べる
            p = V((1.98, 3.42, 0.72 + 0.03 * math.sin(t * 3))); look = flat(p, V((1.7, 0.3, 0))); e = "crysmile" if t < TAG else ("blushsmile" if not blink(t, 4) else "blink")
        m = Matrix.Translation(p) @ rot_to(look)
    if t >= NEXT - 0.05: vis = False
    return m @ Matrix.Diagonal((ZS, ZS, ZS, 1)), pn, vis, e
def rei_state(t):
    pn = "idle"; look = flat(REI0, ZW_C)
    if AME + 0.5 <= t < ODAI - 0.4: pn = "stagger"
    if ODAI - 0.1 <= t < KO + 1.0: pn = "tin"
    if t >= TAG: look = flat(REI0, V((1.75, 0.0, 0)))
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    if t < IRA - 0.1:
        p = SHIN_A; look = flat(SHIN_A, V((-0.75, -1.4, 0)))
        fl = IRI - 0.1 <= t < IRI + 1.7
    else:
        p = SHIN0; look = flat(SHIN0, ZW_C)
        fl = (DOKO - 0.1 <= t < DOKO + 1.6) or (AME + 0.4 <= t < ODAI - 0.3)
        if KAKURE <= t < DOKO: look = flat(SHIN0, V((1.0, 1.0, 0)))
        if TSUBU - 0.2 <= t < TAG: look = flat(SHIN0, V((1.9, 2.0, 0)))
    pn = "flail" if fl else "idle"
    hop = 0.04 * abs(math.sin(10 * t)) if fl else 0.0
    return Matrix.Translation(p + V((0, 0, hop))) @ rot_to(look), pn, True
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def zashi_head(t): return zashi_state(twos(t))[0] @ V((0, 0, 1.42))

def plane_at(o, p, n, w, h, up0=None):
    n = n.normalized(); up = (up0 or V((0, 0, 1))) - n * n.dot(up0 or V((0, 0, 1)))
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((-1.7, 0.9, 1.4)), V((-1.6, -3.4, 0.8)), 26)                    # おかし売り場の通路：シンと、奥のたなのはし
SIDE_CAM = (V((-1.45, 2.35, 1.75)), V((1.85, 2.4, 1.25)), 22)                    # 横から：かくれんぼ・おかしの雨
TIN_CAM = (V((1.48, 2.12, 1.52)), V((1.6, 2.85, 1.1)), 30)                       # 座敷わらしの肩ごしに、レイの缶
REC_CAM = (V((1.6, 0.35, 1.45)), V((1.7, 3.4, 1.9)), 24)                       # 客側から：レイとシン、浮かんだ座敷わらし
NEXT_CAM = (V((1.6, 3.1, 1.22)), V((1.5, -4.5, 0.8)), 28)                     # レジのうしろから：トレイの葉っぱと、ドアの外の影
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < IRA - 0.1: return OPEN_CAM + ("open",)
    if t < MITSU - 0.1:
        c = CU(rei_head(t), flat(REI0, ZW_C), 1.25, 0.12, -0.02, 26); return c[0], c[1] + V((0, 0, 0.02)), c[2], "ira"
    if t < KAIKEI - 0.1:
        c = CU(zashi_head(t), flat(ZW_C, REI0), 0.75, -0.06, 0.02, 28); return c[0], c[1] + V((0, 0, -0.08)), c[2], "mitsu"
    if t < YADA - 0.1:
        c = CU(rei_head(t), flat(REI0, ZW_C), 1.05, -0.08, -0.05, 28); return c[0], c[1], c[2], "kaikei"
    if t < KAKURE - 0.1:
        c = CU(zashi_head(YADA + 0.3), flat(ZW_C, REI0), 0.8, 0.06, 0.1, 28); return c[0], c[1] + V((0, 0, -0.15)), c[2], "yada"
    if t < DOKO - 0.1: return SIDE_CAM + ("kakure",)
    if t < AME - 0.1:
        c = CU(shin_head(t), flat(SHIN0, ZW_C), 1.05, 0.1, -0.03, 28); return c[0], c[1], c[2], "doko"
    if t < ODAI - 0.1: return SIDE_CAM + ("ame",)
    if t < HIT1 - 0.1:
        c = CU(rei_head(t), flat(REI0, ZW_C), 1.1, 0.0, 0.0, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "odai"
    if t < SHITTE - 0.1: return TIN_CAM + ("hits",)
    if t < ARIGA - 0.1:
        c = CU(zashi_head(t), flat(ZW_C, REI0), 0.7, 0.05, 0.0, 30); return c[0], c[1], c[2], "shitte"
    if t < RECEIPT - 0.1:
        c = CU(rei_head(t), flat(REI0, ZW_C), 1.0, 0.06, -0.04, 28); return c[0], c[1], c[2], "ariga"
    if t < TSUBU - 0.1: return REC_CAM + ("receipt",)
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN0, V((1.5, 1.4, 0))), 0.95, 0.0, -0.03, 28); return c[0], c[1], c[2], "tsubu"
    if t < NEXT - 0.05:
        u = ramp(t, TAG, NEXT - TAG); h = rei_head(t)
        return h + V((0.32, -1.25, -0.05)) * lerp(1.0, 0.92, u), h + V((0.22, 0.6, 0.02)), 26, "tagline"
    return NEXT_CAM + ("next",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
D1 = KAKURE + 0.8; D2 = AME + 0.6
HITS = [(YADA + 0.2, 0.008, 0.3), (D1, 0.015, 0.4), (D2, 0.02, 0.5), (HIT1, 0.01, 0.25), (HIT2, 0.01, 0.25), (HIT3, 0.012, 0.3), (KO, 0.018, 0.4)]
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
    elif ARIGA <= t < TAG: se = "blink" if blink(t, 7) else "smile"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 座敷わらし
    zm, zpose, zvis, ze = zashi_state(tc)
    for pn, r_ in ZASHI.items():
        on = pn == zpose and zvis; show(r_, on)
        if on: r_.matrix_world = zm
    set_face(ZASHI_FACE[zpose], A("face_zashi_%s.png" % ze))
    ch_on = zvis and zpose == "hold" and not (ODAI - 0.1 <= tc < RECEIPT - 0.1)
    CHOCO.hide_render = CHOCOB.hide_render = not ch_on
    if ch_on:
        CHOCO.matrix_world = zm @ Matrix.Translation(V((0, 0.27, 1.1))) @ Matrix.Diagonal((1 / ZS * 0.62, 1 / ZS * 0.62, 1 / ZS * 0.62, 1))
        CHOCOB.matrix_world = CHOCO.matrix_world @ Matrix.Translation(V((0, 0.002, 0.05)))
    # 缶と10円玉
    tin_on = rvis and rpose == "tin"
    tm = rm @ Matrix.Translation(V((0, 0.42, 1.08)))
    for o in (TIN, LIDH, LID, LIDTOP, COINFILL): o.hide_render = not tin_on
    op = ramp(tc, HIT1, 0.3)
    for k, (o, off, rz, tl) in enumerate(COINS):
        o.hide_render = not (tin_on and op > 0.3)
    if tin_on:
        TIN.matrix_world = tm
        LIDH.matrix_world = tm @ Matrix.Translation(V((0, -0.124, 0.045))) @ Matrix.Rotation(math.radians(-115) * op, 4, "X")
        COINFILL.matrix_world = tm @ Matrix.Translation(V((0, 0, 0.038)))
        for k, (o, off, rz, tl) in enumerate(COINS):
            p = tm @ (off + V((0, 0, 0.045)))
            if k in FLY and tc >= HIT3:                                         # 30年分：とび上がる
                u = tc - HIT3 - 0.02 * k
                if u > 0: p = p + V((0.25 * math.cos(rz), 0.08 * math.sin(rz), 0)) * u + V((0, 0, 1.6 * u - 2.5 * u * u))
            n = (tm.to_3x3() @ V((math.sin(tl) * 0.3, 0, 1))).normalized()
            if k in FLY and tc >= HIT3: n = V((math.cos(tc * 9 + rz), math.sin(tc * 9 + rz), 0.3)).normalized()
            plane_at(o, p, n, 0.042, 0.042, V((math.cos(rz), math.sin(rz), 0)))
    # おかしの雨
    for o, p0, d0, spin in SNACKS:
        u = tc - (AME + 0.15 + d0)
        on = AME <= tc < ODAI - 0.1 and u > 0
        o.hide_render = not on
        if on:
            z = 2.7 - 4.9 * u * u
            floor = 0.985 + 0.08 if (0.15 < p0.x < 3.65 and 2.2 < p0.y < 3.0) else 0.08
            if z <= floor: z = floor; rot = spin * 0.2
            else: rot = spin * u
            o.location = (p0.x, p0.y, z); o.rotation_euler = tuple(rot)
    # 次の客：トレイの葉っぱと、ドアの外の影
    nb = t >= NEXT - 0.05
    LEAF.hide_render = not nb
    plane_at(LEAF, TRAY_P + V((0, 0, 0.018)), PZ, 0.14, 0.14, V((0.6, 0.8, 0)))
    for o in TANU.children: o.hide_render = not nb
    TANU.matrix_world = Matrix.Translation(V((1.4 + 0.1 * ramp(t, NEXT + 0.4, 1.4), -5.75, 0))) @ rot_to(PY)
    BLOB_REI.location = (rm.translation.x, rm.translation.y, 0.003); BLOB_REI.hide_render = not rvis
    BLOB_SHIN.location = (sm.translation.x, sm.translation.y, 0.004); BLOB_SHIN.hide_render = not svis
    if STAGE == "light":
        GLOW.location = look + V((0, -0.4, 0.5)); GLOW.data.energy = 25
        DOORL.data.energy = 120 if nb else 0; DOORL.location = (1.5, -6.6, 2.2)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.85, 0.65) if shot in ("hits", "shitte", "ariga", "receipt", "tagline") else (0.75, 0.85, 1.0); RIM.data.energy = 140
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.4, 0.4), (YADA + 0.2, 0.4), (D1, 0.6), (D2, 0.7), (HIT1, 0.5), (HIT2, 0.5), (HIT3, 0.6), (KO, 0.7), (TAG + 0.4, 0.4)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(HIT2, KO + 0.4), (TAG, NEXT)]
SPEED = [(KAKURE, KAKURE + 1.0), (AME, AME + 0.8), (NEXT, END)]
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
