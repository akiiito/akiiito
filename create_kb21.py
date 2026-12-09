"""
create_kb21.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第21話「温めますか？」（ターボババア）
  python create_kb21.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型C 接客一本。ターボババアが自動ドアをぶちぬいて来店「のり弁！ 急いでんだよ！」→ レイ「温めますか？」→「30秒も待てない！」
  → メタ：シン「てか、公開まで短すぎるでしょ」レイ「次は、ちゃんと待ちます」→ 画面が止まる（§19 C2：A 温める／B 温めない）→ レイ「温めます」「店内を3周してください」→ 時速100kmで3周 → あつあつ
  → レイ「…あつっ」（§19 F4：レイは猫舌）→ ババア「また来るよ！」→ 決め台詞。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb21_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB21" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb21_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB21
    LINES = [list(l) for l in KB21]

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

HOLD = {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))}
REI_POSES = {
    "idle": None,
    "give": HOLD,                                                                 # のり弁を差し出す
    "touch": {"R": ((-0.2, 0.25, 1.1), (-0.15, 0.47, 1.02))},                    # カウンターの弁当にさわる
    "fan": {"R": ((-0.22, 0.12, 1.15), (-0.05, 0.16, 1.34))},                    # 指先を口もとへ（ふーふー）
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
# ---- ターボババア（新キャラ）：白髪のおだんご・むらさきのカーディガン・白いスニーカー・赤く光る目。小さくて、前かがみ
BC = {"hair": (0.86, 0.86, 0.9), "skin": (0.96, 0.86, 0.8), "blazer": (0.46, 0.24, 0.52), "shirt": (0.92, 0.88, 0.78),
      "skirt": (0.3, 0.24, 0.22), "ribbon": (0.46, 0.24, 0.52), "sock": (0.85, 0.82, 0.78), "shoe": (0.97, 0.97, 0.97)}
BABA_S = 0.88
BABA_POSES = {"idle": {"R": ((-0.2, 0.06, 1.0), (-0.14, -0.02, 0.86)), "L": ((0.2, 0.06, 1.0), (0.14, -0.02, 0.86))},   # 腰に手
              "angry": {"R": ((-0.22, 0.12, 1.28), (-0.2, 0.2, 1.52))},                                                    # こぶしをふり上げる
              "run": {"R": ((-0.18, 0.22, 1.05), (-0.15, 0.36, 1.2)), "L": ((0.19, -0.18, 1.02), (0.17, -0.3, 0.86))},
              "hold": {"R": ((-0.17, 0.2, 1.08), (-0.06, 0.3, 1.12)), "L": ((0.17, 0.2, 1.08), (0.06, 0.3, 1.12))}}
HAIRM_B = ST.cmat("babahairbun", (0.86, 0.86, 0.9), shade=(0.6, 0.6, 0.68), gloss=0.4)
BABA = {}
for pn, arms in BABA_POSES.items():
    nm = "baba_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=BC["hair"], face="baba", ponytail=False, arms=arms); recolor(r_, BC)
    for o in list(r_.children):                                  # 前髪・横の髪はなし（ひっつめて、おだんご）
        if o.name.startswith((nm + "_side", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0, -0.07, 1.62)); o = bpy.context.object
    o.name = nm + "_bun"; o.data.materials.append(HAIRM_B); o.parent = r_; bpy.ops.object.shade_smooth()
    BABA[pn] = r_
# ---- 小道具：のり弁（箱＋ふたの絵）・湯気・走ったあとの帯
def decal_plane(name, path):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    m, tex = T.decal_mat(name + "_m", path); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    return o, tex
BOX = ST.bx("bento", (0, 0, 0), (0.2, 0.15, 0.05), ST.cmat("bentobox", (0.1, 0.1, 0.11), gloss=0.4), 0.008)
LID, _ = decal_plane("bentolid", A("kb21_bento.png")); LID.parent = BOX; LID.location = (0, 0, 0.027); LID.scale = (0.2, 0.15, 1)
STEAM, _ = decal_plane("steam", A("kb21_steam.png"))
STREAK, _ = decal_plane("streak", A("kb21_streak.png"))
BENTO_C = V((1.78, 2.72, 0.985))                              # カウンターの上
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
BLOB_REI, BLOB_SHIN, BLOB_BABA = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_baba", 0.45)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "baba_", "bento", "steam", "streak")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
NOLINE = {"bentolid", "steam", "streak"}
AN.NO_LINE.update(NOLINE); AN.DYN_SCALE.update({"bento", "bentolid", "steam", "streak"})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "steam", "streak", "bentolid")) and o.name not in NOLINE]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "baba_")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
BABA_FACE = {pn: bpy.data.materials["baba_%s_facemat" % pn] for pn in BABA}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
BABA0 = V((1.9, 1.95, 0))                                    # カウンターの前
BABA_IN = V((1.55, -2.5, 0))                                 # 最初の1コマ：もう店の中を走っている（カメラのすぐ前）
BABA_OUT = V((1.5, -6.0, 0))
LAP_C, LAP_RX, LAP_RY = V((1.6, -1.3, 0)), 1.1, 2.5         # 入口とレジのあいだ（ひらけた所）を3周
TAG_CAM = V((2.1, 1.45, 1.45))
def lap_pos(t):
    u = (t - LAP) / (LAP_END - LAP) * 3.0; a = 2 * math.pi * u - math.pi / 2
    p = LAP_C + V((LAP_RX * math.cos(a), LAP_RY * math.sin(a), 0))
    tg = V((-LAP_RX * math.sin(a), LAP_RY * math.cos(a), 0)).normalized()
    return p, tg
def rei_state(t):
    pn = "idle"
    if SHU3 <= t < SHU3 + 1.5: pn = "give"
    elif NEKO - 0.15 <= t < NEKO + 0.7: pn = "touch"
    elif NEKO + 0.7 <= t < HANNO + 0.2 or t >= TAG - 0.2: pn = "fan"
    look = NY.lerp(flat(REI0, BABA0), 0.6).normalized()
    if META - 0.05 <= t < DOU - 0.1: look = NY                                     # カメラ（視聴者）を見る
    if t >= TAG: look = NY.lerp(flat(REI0, TAG_CAM), 0.5).normalized()
    return Matrix.Translation(REI0) @ rot_to(look), pn, True
def shin_state(t):
    pn = "flail" if (DOU <= t < FREEZE_END or LAP - 0.2 <= t < LAP_END + 0.2 or HANNO <= t < HANNO + 1.4 or t < 1.0) else "idle"
    hop = 0.07 * abs(math.sin(10 * t)) if pn == "flail" and not (FREEZE <= t < FREEZE_END) else 0.0
    look = flat(SHIN0, BABA0)
    if META - 0.05 <= t < DOU - 0.1: look = NY                                     # カメラ（視聴者）を見る
    if LAP <= t < LAP_END: look = flat(SHIN0, lap_pos(t)[0])
    if t >= TAG: look = flat(SHIN0, REI0).lerp(NY, 0.5).normalized()
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def baba_M(p, look, lean=0.0):
    return Matrix.Translation(p) @ rot_to(look) @ Matrix.Rotation(-lean, 4, "X") @ Matrix.Scale(BABA_S, 4)
def baba_state(t):
    if t < 0.55:                                             # ぶちぬいて来店 → 急ブレーキ
        u = 1 - (1 - min(1.0, t / 0.55)) ** 3
        return baba_M(BABA_IN.lerp(BABA0, u), PY, math.radians(22 * (1 - u * 0.6))), "run", True
    if t < LAP - 0.1:
        pn = "angry" if (BENTO <= t < BENTO + 2.0 or MATENAI <= t < MATENAI + 2.0) else ("hold" if t >= SHU3 + 1.4 else "idle")
        return baba_M(BABA0, flat(BABA0, REI0)), pn, True
    if t < LAP_END:
        p, tg = lap_pos(t); return baba_M(p, tg, math.radians(25)), "run", True
    if t < EXIT:
        pn = "hold" if (t < NEKO - 0.4 or t >= MATA + 0.6) else ("angry" if t >= MATA else "idle")
        return baba_M(BABA0, flat(BABA0, REI0)), pn, True
    if t < EXIT + 0.65:
        u = ramp(t, EXIT, 0.65); return baba_M(BABA0.lerp(BABA_OUT, u), NY, math.radians(25)), "run", True
    return Matrix.Identity(4), "idle", False
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def baba_head(t): return head(baba_state(twos(t))[0], 1.44)

def plane_at(o, p, n, w, h, up0=None):
    """o を p に、法線 n（上は +Z）で、幅 w・高さ h に置く"""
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
BURST_CAM = (V((1.35, -3.7, 1.35)), V((1.85, 2.2, 1.05)), 26)                 # 入口の内側からレジへ：ババアがカメラの前を走りぬけてレジで止まる
LAP_CAM = (V((2.2, 2.9, 2.6)), V((1.6, -1.6, 0.3)), 16)                       # 店を高く見わたす
CHOICE_CAM = (V((3.0, 2.1, 1.4)), V((1.75, 2.62, 1.22)), 22)                  # ななめ前から：レイ 対 ババア（ここで画面を止める）
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < 0.75: return BURST_CAM + ("burst",)
    if t < ATAME - 0.1:
        c = CU(baba_head(t), flat(BABA0, REI0), 0.85, 0.1, -0.02, 28); return c[0], c[1], c[2], "bento"
    if t < MATENAI - 0.1:
        c = CU(rei_head(t), flat(REI0, BABA0), 0.8, 0.05, -0.04, 30); return c[0], c[1], c[2], "atame"
    if t < META - 0.05:
        c = CU(baba_head(t), flat(BABA0, REI0), 0.75, -0.1, -0.02, 27); return c[0], c[1], c[2], "matenai"
    if t < META2 - 0.1:                                                            # メタ：シンがカメラを見て、つっこむ
        u = ramp(t, META, META2 - META); c = CU(shin_head(t), NY, lerp(0.75, 0.62, u), 0.0, -0.02, 30); return c[0], c[1], c[2], "meta"
    if t < DOU - 0.1:                                                              # メタ：レイがカメラを見て、こたえる
        c = CU(rei_head(t), NY, 0.72, 0.0, -0.03, 30); return c[0], c[1], c[2], "meta2"
    if t < FREEZE - 0.4:
        c = CU(shin_head(t), flat(SHIN0, BABA0), 0.9, -0.12, -0.03, 28); return c[0], c[1], c[2], "dou"
    if t < ATATAME - 0.05:                                                        # ババアの肩ごしにレイ（ここで画面を止める）
        bh = baba_head(t); rh = rei_head(t); d = flat(bh, rh); sd = V((-d.y, d.x, 0))
        return bh - d * 0.75 + sd * 0.42 + V((0, 0, 0.06)), rh + V((0, 0, -0.12)), 27, "choice"
    if t < SHU3 - 0.1:
        c = CU(rei_head(t), flat(REI0, BABA0), 0.75, -0.05, -0.04, 30); return c[0], c[1], c[2], "atatame"
    if t < LAP - 0.1:                                                              # ババアの肩ごしに、のり弁を差し出すレイ
        bh = baba_head(t); rh = rei_head(t); d = flat(bh, rh); sd = V((-d.y, d.x, 0))
        return bh - d * 0.5 + sd * 0.38 + V((0, 0, 0.02)), rh.lerp(rh + V((0, 0, -0.3)), 0.5), 26, "shu3"
    if t < LAP_END + 0.1: return LAP_CAM + ("lap",)
    if t < NEKO - 0.1:
        c = CU(baba_head(t), flat(BABA0, REI0), 0.8, 0.1, -0.06, 27); return c[0], c[1] + V((0, 0, -0.08)), c[2], "atsu"
    if t < HANNO - 0.1:
        c = CU(rei_head(t), flat(REI0, BABA0), 0.85, 0.08, -0.06, 30); return c[0], c[1] + V((0, 0, -0.12)), c[2], "neko"
    if t < MATA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, REI0).lerp(NY, 0.6), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "hanno"
    if t < EXIT - 0.05:
        c = CU(baba_head(t), flat(BABA0, REI0), 0.8, -0.1, -0.04, 27); return c[0], c[1] + V((0, 0, -0.05)), c[2], "mata"
    if t < TAG - 0.1: return BURST_CAM + ("exit",)
    u = ramp(t, TAG, END - TAG); c = CU(rei_head(t), flat(REI0, BABA0).lerp(NY, 0.5), lerp(1.15, 1.0, u), -0.1, -0.05, 28)
    return c[0], c[1] + V((0, 0, -0.06)), c[2], "tagline"

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
HITSTOP = [(FREEZE, FREEZE_END - FREEZE), (0.55, 0.08)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((0.55, 0.035, 0.45), (LAP, 0.012, LAP_END - LAP), (NEKO + 0.1, 0.015, 0.3), (EXIT, 0.03, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def door_open(t): return max(1 - ramp(t, 1.2, 0.6), ramp(t, EXIT - 0.15, 0.15) * (1 - ramp(t, EXIT + 1.2, 0.6)))

# ================================================================ 1コマ
def baba_face(t):
    tk = mouth("baba", t)
    if t >= ATSU - 0.3: return ("happytalk" if tk else "happy") if talking("baba", t) else "happy"
    if talking("baba", t): return "talk" if tk else "base"
    if ATATAME <= t < LAP: return "grin"
    return "blink" if blink(t, 5) else "base"
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if NEKO - 0.05 <= t < NEKO + 0.9: e = "shock" if mouth("rei", t) else "shockc"
    elif talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # ババア
    bm, bpose, bvis = baba_state(tc)
    for pn, r_ in BABA.items():
        on = pn == bpose and bvis; show(r_, on)
        if on: r_.matrix_world = bm
    if bvis: set_face(BABA_FACE[bpose], A("face_baba_%s.png" % baba_face(t)))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if META - 0.05 <= t < DOU - 0.1: se = "coldtalk" if mouth("shin", t) else ("blink" if blink(t, 7) else "cold")   # メタ：しらけた半目
    elif spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # のり弁
    BOX.hide_render = False
    if t < 0.5: BOX.hide_render = True
    elif rpose == "give": BOX.matrix_world = rm @ Matrix.Translation(V((0, 0.42, 1.2))) @ Matrix.Rotation(math.radians(-50), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")   # ふたの文字を客（カメラ）側に向ける（第21話：上下逆だった）
    elif bpose == "hold" and bvis: BOX.matrix_world = bm @ Matrix.Translation(V((0, 0.33, 1.13))) @ Matrix.Rotation(math.pi, 4, "Z")   # ふたの文字をカメラ側へ
    elif bpose == "run" and LAP <= t < LAP_END: BOX.matrix_world = bm @ Matrix.Translation(V((-0.15, 0.38, 1.2)))
    elif bvis or t >= EXIT: BOX.matrix_world = Matrix.Translation(BENTO_C) @ Matrix.Rotation(math.radians(90 + 20), 4, "Z")
    else: BOX.hide_render = True
    if t >= EXIT and not (bvis and bpose == "hold"): BOX.hide_render = True
    for o in BOX.children: o.hide_render = BOX.hide_render
    # 湯気（3周したあと）
    STEAM.hide_render = not (LAP_END <= t < EXIT) or BOX.hide_render
    if not STEAM.hide_render:
        bp = BOX.matrix_world.to_translation(); dv = cp - bp; dv.z = 0
        sw = 1 + 0.08 * math.sin(t * 9)
        plane_at(STEAM, bp + V((0, 0, 0.13)), dv, 0.16 * sw, 0.2)
    # 走ったあとの帯
    STREAK.hide_render = True
    if bvis and bpose == "run":
        p = bm.to_translation()
        if LAP <= t < LAP_END: tg = lap_pos(t)[1]
        else: tg = (bm.to_3x3() @ PY); tg.z = 0; tg = tg.normalized()
        n = V((0, 0, 1)).cross(tg) * -1
        if n.dot(cp - p) < 0: n = -n
        x = V((0, 0, 1)).cross(n)
        if x.dot(tg) < 0: n = -n                                             # 濃い側（画像の右）を、ババアの側に
        plane_at(STREAK, p - tg * 0.9 + V((0, 0, 0.7)), n, 1.8, 0.9); STREAK.hide_render = False
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (rp.x, rp.y, 0.003)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004)
    bpp = bm.to_translation(); BLOB_BABA.location = (bpp.x, bpp.y, 0.005); BLOB_BABA.hide_render = not bvis
    if STAGE == "light":
        fl = 0.3 if (0.5 <= t < 0.9 and int(t * 14) % 2) else 1.0
        for o in CEIL: o.data.energy = 70 * fl
        for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * (0.4 if fl < 1 else 1.0)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (1.0, 0.55, 0.6) if t < SHU3 else (0.85, 0.9, 1.0)
        RIM.data.energy = 160
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(0.55, 1.0), (ATATAME, 0.4), (SHU3, 0.3), (LAP, 0.5), (NEKO + 0.1, 0.6), (EXIT, 0.6)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(ATATAME, ATATAME + 1.2), (NEKO, NEKO + 1.0)]
SPEED = [(0.0, 0.6), (LAP, LAP_END), (EXIT, EXIT + 0.5)]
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
