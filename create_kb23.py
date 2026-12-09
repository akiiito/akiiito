"""
create_kb23.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第23話「この店、こわすぎる」（幽霊・逆視点）
  python create_kb23.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型D 逆視点。幽霊が閉まった自動ドアをすりぬけて来店 → レイ「いらっしゃいませ」→ 幽霊（心の声）「見えてる！？」
  → うらめしや（MISS）→ レイ「おにぎりなら、こちらです」（接客技⑥）→ 停電・つめたい手（幽霊の技）→ PINCH
  → 「お手が、冷たいですね」→ 「温めますか」（接客技⑦）→ あったかいお茶 → K.O.（成仏しかける）→ 「また来ます」→ 決め台詞
  → §19 C3：隠れ異常（レジ奥のたなの上に、小さい幽霊がもう1人）。POV のカットは幽霊の目の高さ＋目の前の両手。小物に文字は入れない。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb23_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB23" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb23_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB23 as KB21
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
    "give": HOLD,                                                                 # ポイントカードを差し出す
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
# ---- 幽霊（新キャラ）：白い着物・長い黒髪・額に三角の布（天冠）・足のかわりに、すそが細くなって消える。いつも少し浮いている
YC = {"blazer": (0.94, 0.95, 0.98), "shirt": (0.97, 0.97, 1.0), "skirt": (0.94, 0.95, 0.98), "ribbon": (0.94, 0.95, 0.98),
      "skin": (0.9, 0.93, 0.98)}
YUREI_POSES = {"idle": {"R": ((-0.17, 0.04, 1.0), (-0.15, 0.1, 0.84)), "L": ((0.17, 0.04, 1.0), (0.15, 0.1, 0.84))},
               "urami": {"R": ((-0.16, 0.2, 1.15), (-0.11, 0.38, 1.12)), "L": ((0.16, 0.2, 1.15), (0.11, 0.38, 1.12))},   # うらめしや（手首をたらす）
               "touch": {"R": ((-0.16, 0.24, 1.25), (-0.08, 0.47, 1.38)), "L": ((0.17, 0.04, 1.0), (0.15, 0.1, 0.84))},  # 右手を、レイのほおへ
               "hold": {"R": ((-0.17, 0.18, 1.04), (-0.045, 0.25, 1.1)), "L": ((0.17, 0.18, 1.04), (0.045, 0.25, 1.1))}}  # お茶を両手で
HAIRM_Y = ST.cmat("yureihair", (0.05, 0.05, 0.08), shade=(0.02, 0.02, 0.04), gloss=0.35)
KIMONO = ST.cmat("yureikimono", (0.94, 0.95, 0.98), shade=(0.7, 0.74, 0.86))
EDGE = ST.cmat("yureiedge", (0.6, 0.63, 0.75))
def build_yurei(nm, arms):
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.05, 0.05, 0.08), face="yurei", ponytail=False, arms=arms); recolor(r_, YC, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_leg", nm + "_sock", nm + "_shoe", nm + "_ribbon", nm + "_skirt")):
            o.hide_render = True; o.name = "hidden_" + o.name
    # 着物のすそ：腰から下へ細くなって、先は消える（足がない）
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.03, radius2=0.17, depth=0.66, location=(0, -0.04, 0.55), end_fill_type="NOTHING")
    o = bpy.context.object; o.name = nm + "_hem"; o.data.materials.append(KIMONO); bpy.ops.object.shade_smooth(); o.parent = r_
    o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006
    for sd in (-1, 1):                                                 # 着物のえりの合わせ（V字の線）
        o = ST.bx(nm + "_eri", (0, 0, 0), (0.014, 0.006, 0.2), EDGE); o.parent = r_; o.location = (0.035 * sd, 0.118, 1.17)
        o.rotation_euler = (math.radians(-8), math.radians(22 * sd), 0)
    o = ST.bx(nm + "_obi", (0, 0, 0), (0.25, 0.22, 0.06), EDGE); o.parent = r_; o.location = (0, 0, 0.95)            # 細い帯
    # 長い黒髪（背中と、顔の横にまっすぐたれる）
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.1, 1.22)); o = bpy.context.object; o.name = nm + "_longhair"
    o.scale = (0.27, 0.07, 0.62); o.data.materials.append(HAIRM_Y); o.parent = r_
    bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.03; bv.segments = 3
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.118 * sd, 0.03, 1.24)); o = bpy.context.object; o.name = nm + "_sidehair"
        o.scale = (0.035, 0.09, 0.5); o.data.materials.append(HAIRM_Y); o.parent = r_
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.012; bv.segments = 2
    # 額の三角の布（天冠）
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.045, radius2=0.0, depth=0.008, location=(0, 0.118, 1.535), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object; o.name = nm + "_tenkan"; o.rotation_euler = (math.radians(90), math.radians(90), 0)
    o.data.materials.append(KIMONO); o.parent = r_
    return r_
YUREI = {pn: build_yurei("yurei_" + pn, arms) for pn, arms in YUREI_POSES.items()}
MINI = build_yurei("mini_yurei", YUREI_POSES["idle"])
def dup(root):
    """幽霊のなかま：同じメッシュを使いまわした複製（§19 F1 の予告）"""
    def cp(o, parent):
        n = o.copy(); bpy.context.collection.objects.link(n); n.parent = parent
        for c in o.children: cp(c, n)
        return n
    return cp(root, None)
CROWD = [dup(YUREI["idle"]) for _ in range(9)]
CROWD_P = [V((x, y, 0)) for x, y in ((0.55, -5.7), (2.45, -5.75), (-0.35, -6.2), (3.2, -6.25), (1.0, -6.6), (2.0, -6.7),
                                     (-1.2, -6.9), (3.9, -7.0), (1.5, -7.4))]               # §19 C3：隠れ異常（レジ奥のたなの上に、小さい幽霊がもう1人）
# ---- 小物：あったかいお茶（文字は入れない。緑の缶）
def mat(name, col, **k): return ST.cmat(name, col, **k)
def cyl(name, r, h, m, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
TEA = bpy.data.objects.new("prop_tea", None); bpy.context.collection.objects.link(TEA)
o = cyl("prop_tea_body", 0.033, 0.12, mat("tea_green", (0.2, 0.55, 0.3), gloss=0.5)); o.parent = TEA; o.location = (0, 0, 0.06)
o = cyl("prop_tea_band", 0.0335, 0.03, mat("tea_band", (0.93, 0.88, 0.7))); o.parent = TEA; o.location = (0, 0, 0.07)
o = cyl("prop_tea_top", 0.028, 0.008, mat("tea_top", (0.75, 0.75, 0.78), gloss=0.8)); o.parent = TEA; o.location = (0, 0, 0.124)
STEAMS = []
for k in range(3):
    o = cyl("prop_steam%d" % k, 0.012, 0.09, ST.cmat("steam_m%d" % k, (1, 1, 1)), 12); o.parent = TEA; o.location = (0.02 * (k - 1), 0, 0.18 + 0.02 * k)
    STEAMS.append(o)
# ---- 幽霊の目線（POV）で見える両手（白いそで＋青白い手）
POVH = []
for sd in (-1, 1):
    sl = cyl("pov_sleeve", 0.055, 0.3, KIMONO, 24); hd = bpy.data.objects.new("pov_hand_root", None); bpy.context.collection.objects.link(hd)
    hn = bpy.data.materials["yurei_idle_skin"]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, segments=20, ring_count=10); h_ = bpy.context.object; h_.name = "pov_hand"
    h_.scale = (0.8, 1.3, 0.5); h_.data.materials.append(hn); bpy.ops.object.shade_smooth()
    POVH.append((sl, h_, sd))
PROPS = [o for o in bpy.data.objects if o.name.startswith(("prop_", "pov_"))]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False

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
GLOW = light("POINT", "glow", (0, 0, 1), 25, (0.55, 0.7, 1.0), LIGHT_RIG); GLOW.data.use_shadow = False; GLOW.data.shadow_soft_size = 0.3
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
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "yurei_", "mini_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_steam", "pov_"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "yurei_")): return 0.0045
    if n.startswith("mini_"): return 0.0012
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
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

YUREI_FACE = {pn: bpy.data.materials["yurei_%s_facemat" % pn] for pn in YUREI}
MINI_FACE = bpy.data.materials["mini_yurei_facemat"]
FIGHT_T = MIE + 0.9

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
YUREI0 = V((1.7, 2.0, 0))                                    # 幽霊（カウンターの前）
YUREI_T = V((1.64, 2.5, 0))                                  # つめたい手：カウンターの上へ、すーっと出てくる
Y_IN0, Y_IN1 = V((1.5, -5.35, 0)), V((1.5, -3.9, 0))         # 閉まったドアをすりぬけて入る
Y_OUT = V((1.5, -5.9, 0))
MINI_P = V((0.95, 4.42, 2.3))                                # 隠れ異常：レジ奥のたなの上
def fz(t): return 0.22 + 0.03 * math.sin(t * 2.2)           # いつも浮いている
def bow_amt(t): return ramp(t, IRA, 0.25) * (1 - ramp(t, IRA + 1.0, 0.35))
def rei_state(t):
    pn = "give" if (ATA + 0.4 <= t < ATTA - 0.15) else "idle"
    look = flat(REI0, YUREI0)
    if t >= TAG: look = flat(REI0, YUREI0).lerp(NY, 0.4).normalized()
    b = bow_amt(t) * math.radians(38)
    M = Matrix.Translation(REI0) @ rot_to(look) @ Matrix.Translation(V((0, 0, 0.95))) @ Matrix.Rotation(-b, 4, "X") @ Matrix.Translation(V((0, 0, -0.95)))
    return M, pn, True
def shin_state(t):
    fl = (TEIDEN <= t < TSUME + 0.8) or (JOBU <= t < JOBU + 1.9) or (KONAI <= t < KONAI + 1.4)
    pn = "flail" if fl else "idle"
    hop = 0.05 * abs(math.sin(10 * t)) if fl else 0.0
    look = flat(SHIN0, yurei_pos(t)) if t >= IRA else NY
    if t >= TAG: look = flat(SHIN0, REI0).lerp(NY, 0.5).normalized()
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def yurei_pos(t):
    if t < IRA - 0.1: return Y_IN0.lerp(Y_IN1, ease(t / (IRA - 0.1)) * 0.6 + 0.4 * t / (IRA - 0.1))
    if t < TSUME - 0.3: return YUREI0
    if t < ATA - 0.2: return YUREI0.lerp(YUREI_T, ramp(t, TSUME - 0.3, 0.5))
    if t < MATA + 0.9: return YUREI_T.lerp(YUREI0, ramp(t, ATA - 0.2, 0.5))
    return YUREI0.lerp(Y_OUT, ramp(t, MATA + 0.9, 3.4))
def yurei_state(t):
    if t >= YOKOKU - 0.05: return Matrix.Translation(V((1.5, -5.4, fz(t)))) @ rot_to(PY), "hold", True     # 予告：先頭で、お茶を持って
    p = yurei_pos(t); up = fz(t) + 0.28 * ramp(t, KO, 0.8) * (1 - ramp(t, MATA, 0.8))            # 成仏しかけて、浮き上がる
    look = flat(p, REI0)
    if t < IRA - 0.1: look = PY
    if t >= MATA + 0.9: look = flat(p, Y_OUT).lerp(flat(p, REI0), 0.0 if t > MATA + 1.6 else 0.6).normalized()
    if URA <= t < ONI: pn = "urami"
    elif TSUME - 0.1 <= t < ATA - 0.2: pn = "touch"
    elif ATTA - 0.2 <= t < MATA + 0.9: pn = "hold"
    else: pn = "urami" if t < IRA else "idle"
    return Matrix.Translation(p + V((0, 0, up))) @ rot_to(look), pn, True
def yurei_face(t):
    tk = mouth("yurei", t)
    if t >= ATTA - 0.1: return "happytalk" if tk else "happy"
    if talking("yurei", t): return "talk" if tk else "base"
    if (MIE <= t < URA) or (KOWA <= t < TEIDEN) or (OTE + 0.6 <= t < ATTA - 0.1): return "shock"
    return "blink" if blink(t, 5) else "base"
def tea_M(t, rm, ym):
    if t >= YOKOKU - 0.05: return ym @ Matrix.Translation(V((0, 0.27, 1.02)))
    if t < ATA + 0.4 or t >= MATA + 0.9: return None
    if t < ATTA - 0.15: return rm @ Matrix.Translation(V((0, 0.46, 1.2)))
    return ym @ Matrix.Translation(V((0, 0.27, 1.02)))
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)
def yurei_head(t): return head(yurei_state(twos(t))[0], 1.44)
def dark(t): return 1.0 if TEIDEN <= t < ATA + 0.4 else 0.0

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.45, -2.75, 1.6)), V((1.5, -5.0, 1.5)), 30)                   # 入口の内側：幽霊が、閉まったドアをすりぬけてくる
SIDE_CAM = (V((1.12, 3.6, 1.62)), V((1.66, 2.6, 1.5)), 26)                      # レイの肩ごし：のびてくる、つめたい手
OUT_CAM = (V((2.2, 3.0, 1.9)), V((1.5, -1.0, 1.1)), 22)                     # レジの前から入口：ドアをすりぬけて帰る
HINT_CAM = (V((1.15, 0.75, 2.05)), V((1.7, 3.6, 1.45)), 20)                     # 客の側・高め：店全体（隠れ異常をさがす）
YOKOKU_CAM = (V((1.45, -3.3, 1.5)), V((1.5, -6.2, 1.45)), 24)                  # 入口の内側：閉まったドアの外に、幽霊がずらり
def POV(t):
    """幽霊の目線（逆視点）：幽霊の目の高さから、レイを見る"""
    yh = yurei_head(t); rh = rei_head(t)
    return yh + flat(yh, rh) * 0.05 + V((0, 0, 0.02)), rh + V((0, 0, -0.06)), 30
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < IRA - 0.1: return OPEN_CAM + ("open",)
    if t < MIE - 0.1: return POV(t) + ("pov_ira",)
    if t < URA - 0.1:
        c = CU(yurei_head(t), flat(YUREI0, REI0), 0.8, 0.1, -0.02, 28); return c[0], c[1], c[2], "mie"
    if t < ONI - 0.1:
        return V((1.05, 3.05, 1.6)), yurei_head(t) + V((0, 0, -0.25)), 26, "ura"                          # レイの左肩ごし
    if t < KOWA - 0.1: return POV(t) + ("pov_oni",)
    if t < TEIDEN - 0.1:
        c = CU(yurei_head(t), flat(YUREI0, REI0), 0.75, -0.08, -0.02, 28); return c[0], c[1], c[2], "kowa"
    if t < TSUME - 0.1:
        c = CU(shin_head(t), flat(SHIN0, YUREI0), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "teiden"
    if t < OTE - 0.1: return SIDE_CAM + ("tsume",)
    if t < ATA - 0.1: return POV(t) + ("pov_ote",)
    if t < ATTA - 0.1:
        c = CU(rei_head(t), flat(REI0, YUREI0), 1.0, -0.06, -0.1, 28); return c[0], c[1] + V((0, 0, -0.14)), c[2], "ata"
    if t < JOBU - 0.1:
        c = CU(yurei_head(t), flat(YUREI0, REI0), 0.95, 0.1, -0.08, 28); return c[0], c[1] + V((0, 0, -0.1)), c[2], "atta"
    if t < MATA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, YUREI0).lerp(NY, 0.4), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "jobu"
    if t < KONAI - 0.1: return OUT_CAM[0], yurei_head(t).lerp(V((1.5, -5.0, 1.2)), 0.3) + V((0, 0, -0.15)), 24, "mata"
    if t < TAG - 0.1:
        c = CU(shin_head(t), flat(SHIN0, YUREI0).lerp(NY, 0.5), 0.9, -0.1, -0.03, 28); return c[0], c[1], c[2], "konai"
    if t < HINT - 0.05:
        u = ramp(t, TAG, HINT - TAG); c = CU(rei_head(t), flat(REI0, YUREI0).lerp(NY, 0.4), lerp(1.15, 1.0, u), -0.1, -0.05, 28)
        return c[0], c[1] + V((0, 0, -0.06)), c[2], "tagline"
    if t < YOKOKU - 0.05: return HINT_CAM + ("hint",)
    return YOKOKU_CAM + ("yokoku",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
def shake(t):
    s = 0.0
    for a, g, d in ((TEIDEN, 0.02, 0.4), (TSUME + 0.4, 0.015, 0.3), (KO, 0.02, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def pov_hands(t, cp, look, pose):
    f = (look - cp).normalized(); r = f.cross(V((0, 0, 1))).normalized(); u = r.cross(f)
    for sl, h_, sd in POVH:
        if pose == "touch" and sd < 0:                                               # 右手：レイのほおへのびる
            a = cp + f * 0.2 + r * 0.2 - u * 0.32; b = rei_head(t) + flat(rei_head(t), cp) * 0.12 + r * 0.085 - V((0, 0, 0.05))
        else:                                                                        # うらめしやの手（手首をたらす）
            a = cp + f * 0.12 + r * (0.16 * sd) - u * 0.3; b = cp + f * 0.42 + r * (0.12 * sd) - u * 0.2
        d = b - a; ln = d.length
        th = 0.5 if (pose == "touch" and sd < 0) else 1.0
        sl.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal(V((th, th, ln / 0.3, 1)))
        h_.matrix_world = Matrix.Translation(b + d.normalized() * 0.03 - u * 0.02) @ (d.to_track_quat("Y", "Z").to_matrix().to_4x4())
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0, 0, 1.15))                     # ドアは開かない
    # レイ
    rm, rpose, rvis = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose and rvis; show(r_, on)
        if on: r_.matrix_world = rm
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3) or bow_amt(t) > 0.5: e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if spose == "flail": se = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): se = "talk" if mouth("shin", t) else "base"
    else: se = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % se))
    # 幽霊（POV のカットでは体を消し、目の前の両手だけ見せる）
    ym, ypose, yvis = yurei_state(tc)
    pov = shot.startswith("pov")
    for pn, r_ in YUREI.items():
        on = pn == ypose and yvis and not pov; show(r_, on)
        if on: r_.matrix_world = ym
    set_face(YUREI_FACE[ypose], A("face_yurei_%s.png" % yurei_face(t)))
    for sl, h_, sd in POVH: sl.hide_render = h_.hide_render = not pov
    if pov: pov_hands(tc, cp, look, ypose)
    for k, (r_, p) in enumerate(zip(CROWD, CROWD_P)):
        on = t >= YOKOKU - 0.05; show(r_, on)
        if on: r_.matrix_world = Matrix.Translation(p + V((0, 0, 0.22 + 0.04 * math.sin(t * 2.0 + k)))) @ rot_to(PY)
    MINI.matrix_world = Matrix.Translation(MINI_P + V((0, 0, 0.02 * math.sin(t * 2.6)))) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Diagonal(V((0.17, 0.17, 0.17, 1)))
    set_face(MINI_FACE, A("face_yurei_%s.png" % ("blink" if blink(t, 11) else "base")))
    tm = tea_M(tc, rm, ym)
    for o in [TEA] + list(TEA.children): o.hide_render = tm is None
    if tm is not None:
        TEA.matrix_world = tm
        for k, o in enumerate(STEAMS): o.scale = (1, 1, 0.6 + 0.4 * math.sin(t * 6 + k * 2))
    # 丸影
    BLOB_REI.location = (REI0.x, REI0.y, 0.003); BLOB_SHIN.location = (SHIN0.x, SHIN0.y, 0.004)
    if STAGE == "light":
        dk = dark(t)
        fl = 1.0
        if TEIDEN <= t < TEIDEN + 0.35: fl = 0.3 if int(t * 14) % 2 else 1.0            # 消える前に、またたく
        if ATA + 0.1 <= t < ATA + 0.4: fl = 0.3 if int(t * 14) % 2 else 1.0             # もどる前に、またたく
        lv = fl * (1 - 0.95 * dk)
        for o in CEIL: o.data.energy = 70 * lv
        for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * max(0.03, lv)
        HOT.data.energy = 40 * lv
        GLOW.location = ym @ V((0, 0.35, 1.2))
        if KO <= t < MATA + 1.0:
            GLOW.data.color = (1.0, 0.85, 0.6); GLOW.data.energy = 160 * ramp(t, KO, 0.3)                 # 成仏しかけて、光る
        else:
            GLOW.data.color = (0.55, 0.7, 1.0); GLOW.data.energy = 25 + 90 * dk                            # 幽霊の青白い光（暗やみで目立つ）
        BG.inputs["Strength"].default_value = 1.0 - 0.7 * dk
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.55, 0.7, 1.0) if (dk or t < IRA) else (1.0, 0.8, 0.6)
        RIM.data.energy = 160 * (0.5 if dk else 1.0)
        KEY.data.energy = 2.2 * (1 - 0.85 * dk)
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(FIGHT_T, 0.5), (ONI + 0.8, 0.5), (TSUME + 0.4, 0.6), (KO, 0.8)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(IRA, IRA + 1.2), (ATTA, ATTA + 1.4)]
SPEED = [(MATA + 0.9, MATA + 1.6)]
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

