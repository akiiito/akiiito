"""
create_kb13.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第13話「99万ポイントの客」（百鬼夜行の首領）
  python create_kb13.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  冒頭0秒：天井につかえる巨体の首領が、カウンター越しにポイントカードを突きだす。
  戦わない回（型C）：ご利用上限 → 有効期限 → 失効で K.O.。最後に壁の時計が 3:00 → 2:00 に戻る。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb7_toilet import usph
from kb13_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB13" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb13_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB13
    LINES = [list(l) for l in KB13]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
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
def cone(name, loc, r1, r2, h, rot, m, parent, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m)
    if parent: o.parent = parent
    return o

GIRL_L = ((0.2, 0.06, 1.1), (0.2, 0.08, 0.86))
REI_POSES = {
    "idle": None,
    "card": {"R": ((-0.2, 0.2, 1.15), (-0.1, 0.4, 1.24)), "L": GIRL_L},                                   # カードを相手に見せる
    "read": {"R": ((-0.18, 0.16, 1.2), (-0.07, 0.3, 1.34)), "L": ((0.18, 0.16, 1.2), (0.07, 0.3, 1.34))},   # カードを読む
    "offer": {"R": ((-0.18, 0.24, 1.12), (-0.07, 0.46, 1.14)), "L": ((0.18, 0.24, 1.12), (0.07, 0.46, 1.14))},  # 両手でさしだす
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
# ---- 首領：天井につかえる巨体（白髪・3本の金のツノ・黒い羽織・赤い瞳）
BS = 1.65
BOC = {"hair": (0.93, 0.93, 0.96), "skin": (0.36, 0.3, 0.42), "blazer": (0.07, 0.06, 0.08), "shirt": (0.55, 0.06, 0.08), "pants": (0.1, 0.09, 0.12), "shoe": (0.05, 0.05, 0.06)}
BOSS_POSES = {"idle": None,
              "thrust": {"R": ((-0.22, 0.22, 1.3), (-0.12, 0.46, 1.32))},                                   # カードを突きだす
              "point": {"L": ((0.24, 0.2, 1.32), (0.38, 0.44, 1.38))},                                      # 肉まんを指さす
              "take": {"R": ((-0.2, 0.2, 1.15), (-0.08, 0.4, 1.12)), "L": ((0.2, 0.2, 1.15), (0.08, 0.4, 1.12))},
              "eat": {"R": ((-0.2, 0.15, 1.2), (-0.06, 0.17, 1.46))}}
GOLD = ST.cmat("bossgold", (1.0, 0.8, 0.3), shade=(0.75, 0.5, 0.15), gloss=0.5, gpos=0.6, rim=0.35)
BOSS = {}
for pn, arms in BOSS_POSES.items():
    nm = "boss_" + pn
    r_, _ = T.boy(nm, (0, 0, 0), hair=(0.93, 0.93, 0.96), face="oni", arms=arms); recolor(r_, BOC)
    for o in r_.children:
        if o.name.startswith(nm + "_legs"): o.scale = (1.3, 1.3, 1.0)
    for sx, h in ((-1, 0.15), (0, 0.19), (1, 0.15)):
        cone(nm + "_horn", (0.07 * sx, 0.01 - 0.01 * abs(sx), 1.73 + (0.02 if sx == 0 else 0)), 0.03, 0.003, h, (0, 0.35 * sx, 0), GOLD, r_)
    BOSS[pn] = r_
# ---- ポイントカード・肉まん・壁の時計
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
CARD, CARD_TEX = decal_plane("pcard", A("kb13_card_front.png"))
CARD_IMG = {k: bpy.data.images.load(A("kb13_card_%s.png" % k), check_existing=True) for k in ("front", "shikkou", "new")}
BUN_M = ST.cmat("bun13", (0.98, 0.96, 0.9), rim=0.3)
BUN = usph("nikuman", (0, 0, 0), 0.075, (1.0, 1.0, 0.78), BUN_M, 16)
ST.bx("clockbox", (1.35, 4.37, 2.5), (0.56, 0.1, 0.25), ST.cmat("clockbody", (0.08, 0.08, 0.09)), 0.01)
CLOCK, CLOCK_TEX = decal_plane("clockface", A("kb13_clock_258.png"))
CLOCK.matrix_world = Matrix.Translation(V((1.35, 4.315, 2.5))) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Diagonal((0.5, 0.195, 1, 1))
CLOCK_IMG = {k: bpy.data.images.load(A("kb13_clock_%s.png" % k), check_existing=True) for k in ("258", "259", "300", "200")}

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
o = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); o.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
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
BLOB_REI, BLOB_BOSS, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_boss", 0.85), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "boss_", "pcard", "nikuman", "clockface")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.NO_LINE.update({"pcard", "clockface"}); AN.DYN_SCALE.update({"pcard", "nikuman"})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "pcard", "clockface", "nikuman"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith("boss_"): return 0.007
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
BOSS_FACE = {pn: bpy.data.materials["boss_%s_facemat" % pn] for pn in BOSS}

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
BOSS0 = V((1.72, 1.72, 0))                                   # カウンターの前（天井につかえる）
DOOR_IN, DOOR_OUT = V((1.5, -4.0, 0)), V((1.5, -6.6, 0))
HIPB = 0.85 * BS
def SCB(): return Matrix.Diagonal((BS * 1.2, BS * 1.1, BS, 1))
def boss_m(p, d, stoop, lift=0.0):
    return (Matrix.Translation(p + V((0, 0, lift))) @ rot_to(d) @ Matrix.Translation(V((0, 0, HIPB))) @ Matrix.Rotation(-stoop, 4, "X")
            @ Matrix.Translation(V((0, 0, -HIPB))) @ SCB())
D_BOSS = flat(BOSS0, REI0)
STEAM = V((3.05, 2.6, 1.2))

def rei_state(t):
    d = NY
    if REI1 - 0.2 <= t < NAO or HONJITSU + 0.6 <= t < NIKUMAN: pn = "card"
    elif NAO <= t < HONJITSU + 0.6: pn = "read"
    elif ATATAME - 0.4 <= t < TANOMU + 0.4 or CARD2 - 0.2 <= t < MATA + 0.5: pn = "offer"
    else: pn = "idle"
    lean = 0.18 if (pn == "offer" and t >= CARD2 - 0.2) else 0.0        # 床にすわる首領へ、身をのりだす
    return Matrix.Translation(REI0) @ rot_to(d) @ Matrix.Rotation(-lean, 4, "X"), pn, True

SIT = -0.72
def boss_state(t):
    """(行列, ポーズ, 見えるか)"""
    if t < REI1 - 0.1: pn = "thrust"
    elif NIKUMAN - 0.1 <= t < ATATAME: pn = "point"
    elif TANOMU - 0.2 <= t < SHIKKOU: pn = "take"
    elif SHIKKOU + 0.6 <= t < MATA: pn = "eat"
    elif MATA <= t < MATA + 0.6: pn = "take"
    else: pn = "idle"
    d = D_BOSS; p = BOSS0.copy(); stoop = math.radians(17); lift = 0.0
    if KAU + 0.3 <= t < REI1 - 0.3:                                    # 店内を見まわす
        a = 0.5 * math.sin(2.2 * (t - KAU - 0.3)); d = (Matrix.Rotation(a, 3, "Z") @ D_BOSS).normalized()
    if NANI <= t < NANI + 0.9: stoop -= math.radians(6) * math.sin(math.pi * (t - NANI) / 0.9)   # 咆哮でのけぞる
    if SHIN2 - 0.3 <= t < NIKUMAN - 0.1:                               # あわてて店内を見まわす（小走り）
        u = (t - SHIN2 + 0.3); a = 0.9 * math.sin(3.4 * u); d = (Matrix.Rotation(a, 3, "Z") @ D_BOSS).normalized()
        p = p + V((0.25 * math.sin(2.0 * u), 0, 0.04 * abs(math.sin(14 * u))))
    if NIKUMAN - 0.1 <= t < ATATAME: d = flat(BOSS0, STEAM).lerp(D_BOSS, 0.4).normalized()
    if t >= SHIKKOU + 0.3 and t < MATA:                                # 失効 → すわりこむ
        k = ramp(t, SHIKKOU + 0.3, 0.35); lift = SIT * k; stoop = lerp(stoop, math.radians(4), k)
    if MATA <= t:                                                      # 立ちあがって、出ていく
        up = ramp(t, MATA, 0.5); lift = SIT * (1 - up)
        u = clamp((t - MATA - 0.6) / (CLOCK2 - MATA - 0.6))
        if u > 0:
            q = BOSS0.lerp(DOOR_IN, ease(min(1.0, u / 0.75))) if u < 0.75 else DOOR_IN.lerp(DOOR_OUT, (u - 0.75) / 0.25)
            p = q + V((0, 0, 0.04 * abs(math.sin(7 * t)))); d = D_BOSS.lerp(NY, ramp(t, MATA + 0.5, 0.5)).normalized()
            stoop = math.radians(17) if p.y > -3.5 else math.radians(25)
    vis = t < CLOCK2 + 0.2
    return boss_m(p, d, stoop, lift), pn, vis
def shin_state(t):
    pn = "flail" if (SHIN1 <= t < SHIN1 + 1.9 or SHIN2 - 0.1 <= t < SHIN2 + 1.9 or SHIKKOU <= t < SHIKKOU + 1.0) else "idle"
    hop = 0.08 * abs(math.sin(10 * t)) if pn == "flail" else 0.0
    look = BOSS0 if t < MATA + 1.0 else REI0
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(flat(SHIN0, look)), pn, True
def head(m, girl=True): return m @ V((0, 0, 1.44 if girl else 1.57))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], False)
def boss_head(t): return head(boss_state(twos(t))[0], False)

def plane_at(o, p, n, w, h):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
    n = n.normalized(); up = V((0, 0, 1)) - n * n.z
    up = up.normalized() if up.length > 1e-4 else V((0, 1, 0))
    x = up.cross(n)
    M = Matrix(((x.x, up.x, n.x, p.x), (x.y, up.y, n.y, p.y), (x.z, up.z, n.z, p.z), (0, 0, 0, 1)))
    o.matrix_world = M @ Matrix.Diagonal((w, h, 1, 1))
CW, CH = 0.2, 0.125                                               # カード（見やすいよう実物の2倍）
CTR_CARD = V((1.62, 2.52, 0.995))                                 # カウンターに置いたカード

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
CLOCK_P = V((1.35, 4.31, 2.5))
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < BOSS1: return V((1.05, 3.95, 1.2)), V((1.72, 1.8, 2.05)), 18, "hook"              # レイの肩ごし、見あげる
    if t < SHIN1:
        c = CU(boss_head(t), -D_BOSS, 1.25, 0.1, -0.55, 22); return c[0], c[1], c[2], "boss1"
    if t < KAU:
        c = CU(shin_head(t), flat(SHIN0, BOSS0), 0.9, -0.12, 0.0, 28); return c[0], c[1], c[2], "shin1"
    if t < REI1: return V((-0.4, 0.1, 0.9)), V((1.6, 2.0, 1.9)), 16, "kau"                     # 下から：店に入りきらない
    if t < NANI:
        c = CU(rei_head(t), NY, 1.0, 0.12, -0.02, 28); return c[0], c[1] + V((0, 0, -0.08)), c[2], "rei1"
    if t < KAYOU:
        c = CU(boss_head(t), -D_BOSS, 1.35, -0.15, -0.65, 20); return c[0], c[1], c[2], "nani"
    if t < NAO:
        c = CU(boss_head(t), -D_BOSS, 1.2, 0.15, -0.45, 24); return c[0], c[1], c[2], "kayou"
    if t < HONJITSU:                                                                            # カードを読むレイ（肩ごしにカード）
        h = rei_head(t); return h + V((0.32, 0.25, 0.12)), h + V((-0.05, -0.32, -0.12)), 30, "nao"
    if t < HONJITSU + 1.0: return CLOCK_P + V((0.05, -0.75, -0.08)), CLOCK_P, 30, "clock258"
    if t < KYOU:
        c = CU(rei_head(t), NY, 0.95, -0.1, -0.02, 30); return c[0], c[1], c[2], "honjitsu"
    if t < SHIN2:
        c = CU(boss_head(t), -D_BOSS, 1.0, 0.05, -0.35, 26); return c[0], c[1], c[2], "kyou"
    if t < NIKUMAN: return V((-0.9, 0.6, 1.5)), V((1.9, 2.6, 1.55)), 15, "panic"
    if t < ATATAME: return V((3.6, 1.0, 1.6)), V((2.2, 2.1, 1.7)), 18, "point"
    if t < TANOMU:
        c = CU(rei_head(t), NY, 1.05, 0.1, -0.06, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "atatame"
    if t < SHIKKOU:
        c = CU(boss_head(t), -D_BOSS, 1.15, -0.1, -0.45, 24); return c[0], c[1], c[2], "tanomu"
    if t < SHIKKOU + 0.9: return CLOCK_P + V((-0.05, -0.65, -0.06)), CLOCK_P, 30, "clock300"
    if t < SHIKKOU + 1.8: return CTR_CARD + V((0.0, -0.32, 0.36)), CTR_CARD, 30, "shikkou"
    if t < UMAI: return V((3.2, 0.2, 1.3)), V((1.7, 1.9, 0.9)), 17, "collapse"
    if t < CARD2: return BOSS0 + V((0.9, -0.9, 0.85)), BOSS0 + V((0, 0, 1.25)), 22, "umai"
    if t < MATA:
        c = CU(rei_head(t), NY, 1.05, 0.12, 0.05, 24); return c[0], c[1] + V((0, 0, -0.2)), c[2], "card2"
    if t < CLOCK2: return V((2.4, 3.6, 1.7)), V((1.5, -3.0, 1.3)), 18, "mata"
    if t < TAG:                                                                                   # ゆっくり寄る：時計が戻る
        u = ramp(t, CLOCK2, TAG - CLOCK2)
        return V((1.45, 1.3, 1.25)).lerp(V((1.45, 1.75, 1.3)), u), V((1.45, 4.3, 1.95)), 22, "clock2"
    u = ramp(t, TAG, END - TAG)
    return V((1.5, 1.95, 1.3)).lerp(V((1.52, 2.15, 1.32)), u), V((1.48, 4.3, 1.92)), 24, "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(THRUST, 0.12), (SHIKKOU, 0.12)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((THRUST, 0.07, 0.6), (KAU + 0.4, 0.02, 1.2), (NANI, 0.035, 0.8), (SHIKKOU, 0.05, 0.5), (SHIKKOU + 1.3, 0.03, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    if MATA + 1.0 <= t < CLOCK2 + 0.4: return ramp(t, MATA + 1.0, 0.3) * (1 - ramp(t, CLOCK2, 0.3))
    return 0.0
def clock_img(t):
    if t >= CLOCK2 + 0.35: return "200"
    if t >= SHIKKOU: return "300"
    if t >= KYOU: return "259"
    return "258"
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    CLOCK_TEX.image = CLOCK_IMG[clock_img(t)]
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif CARD2 + 1.3 <= t < MATA + 0.8: e = "smile"                   # 新しいカードを渡して、ほんの少しだけ
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 首領
    bm, bpose, bvis = boss_state(tc)
    for pn, r_ in BOSS.items():
        on = pn == bpose and bvis; show(r_, on)
        if on: r_.matrix_world = bm
    if KYOU <= t < SHIN2 + 0.4 or SHIKKOU <= t < SHIKKOU + 1.0: be = "shockc"
    elif NANI <= t < NANI + 0.9: be = "shock"
    elif UMAI - 0.4 <= t < CARD2 + 1.2: be = "sadtalk" if mouth("boss", t) else ("sadblink" if blink(t, 5) else "sad")
    elif MATA - 0.2 <= t: be = "smiletalk" if mouth("boss", t) else "smile"
    elif talking("boss", t): be = "coldtalk" if mouth("boss", t) else "cold"
    elif blink(t, 5): be = "blink"
    else: be = "cold"
    set_face(BOSS_FACE[bpose], A("face_boss_%s.png" % be))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if SHIN1 <= t < SHIN1 + 2.0 or SHIN2 - 0.1 <= t < SHIN2 + 2.0 or SHIKKOU <= t < SHIKKOU + 1.2:
        se = "shock" if mouth("shin", t) or SHIKKOU <= t else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # ポイントカード
    card_on = True
    if t < REI1 - 0.1:                                                 # 首領の手（レイへ向けて）
        p = bm @ V((-0.11, 0.5, 1.36)); plane_at(CARD, p, -D_BOSS, CW, CH); CARD_TEX.image = CARD_IMG["front"]
    elif t < NAO or HONJITSU + 0.6 <= t < NIKUMAN:                     # レイが首領へ見せる
        p = rm @ V((-0.09, 0.46, 1.28)); plane_at(CARD, p, NY, CW, CH); CARD_TEX.image = CARD_IMG["front"]
    elif t < HONJITSU + 0.6:                                           # レイが読む（裏の小さな字）
        p = rm @ V((0.0, 0.33, 1.38)); plane_at(CARD, p, PY.lerp(V((0, 0, 1)), 0.2), CW, CH); CARD_TEX.image = CARD_IMG["front"]
    elif t < CARD2 - 0.2:                                              # カウンターの上（失効スタンプ）
        plane_at(CARD, CTR_CARD, V((0, -0.35, 1)), CW, CH); CARD_TEX.image = CARD_IMG["shikkou" if t >= SHIKKOU + 0.35 else "front"]
    elif t < MATA + 0.3:                                               # 新しいカード：レイが両手で
        p = rm @ V((0.0, 0.5, 1.18)); plane_at(CARD, p, NY, CW, CH); CARD_TEX.image = CARD_IMG["new"]
    elif bvis:                                                         # 首領が持って帰る
        p = bm @ V((-0.08, 0.4, 1.12)); plane_at(CARD, p, -flat(V((0, 0, 0)), V((bm[0][1], bm[1][1], 0))), CW * 0.8, CH * 0.8); CARD_TEX.image = CARD_IMG["new"]
    else: card_on = False
    CARD.hide_render = not card_on
    # 肉まん
    bun_on = True
    if ATATAME - 0.4 <= t < TANOMU + 0.4: BUN.location = rm @ V((0.0, 0.5, 1.16))
    elif TANOMU + 0.4 <= t < SHIKKOU + 0.6: BUN.location = bm @ V((0.0, 0.42, 1.14))
    elif SHIKKOU + 0.6 <= t < MATA: BUN.location = bm @ V((-0.06, 0.2, 1.47))
    else: bun_on = False
    BUN.hide_render = not bun_on
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    bp = bm @ V((0, 0, 0)); BLOB_BOSS.location = (bp.x, bp.y, 0.0035); BLOB_BOSS.hide_render = not bvis or bp.y < -5.0
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    if STAGE == "light":
        red = (KAU + 0.3 <= t < REI1) or (NANI <= t < NANI + 1.0)
        dim = 0.35 if red else (0.7 if KYOU <= t < SHIKKOU else 1.0)
        if CLOCK2 <= t < CLOCK2 + 0.25: dim = 0.6                     # 時計が戻る瞬間、蛍光灯がまたたく
        for o in CEIL: o.data.energy = 70 * dim
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.15, 0.12) if red else ((1.0, 0.35, 0.25) if t < SHIKKOU + 0.5 else (0.7, 0.85, 1.0))
        RIM.data.energy = 320 if red else (200 if t < SHIKKOU + 0.5 else 110)
    return shot

IMPS = [(THRUST, 1.0), (NANI, 0.6), (HONJITSU + 0.6, 0.5), (SHIKKOU, 1.0)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(THRUST, BOSS1), (NANI, NANI + 0.9), (KYOU, SHIN2), (SHIKKOU, SHIKKOU + 0.9)]
SPEED = [(SHIN2 - 0.3, NIKUMAN)]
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
