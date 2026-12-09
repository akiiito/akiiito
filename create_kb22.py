"""
create_kb22.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第22話「見えない客」（透明人間）
  python create_kb22.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...] [--cam x,y,z,lx,ly,lz,lens]
  型E 禁止事項。自動ドアがひとりでに開く → 新人「風かな」（あいさつしない）→ ボトルが浮く・レジが勝手にピッ・肩ポン（敵の技）
  → レイだけ、だれもいない所へ「いらっしゃいませ」（接客技④）→ 声「ぼくが、見えるんですか？」→ なみだのしずく
  → 「ポイントカード、お作りしますか」（接客技⑤）→ K.O. → 「お顔写真を」→ 帽子・サングラス・マスクが宙に → 「顔、ないです！」→ 決め台詞。
  透明人間の体は描かない。浮く小物（ボトル・カード・なみだ・帽子・サングラス・マスク）だけで見せる。小物に文字は入れない（第21話の反省）。
"""
import os, sys, math, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb22_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(round(RENDER_END * FPS))
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB22" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb22_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB22 as KB21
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
# ---- 小物（透明人間が持つ・身につける）。文字は入れない
def mat(name, col, **k): return ST.cmat(name, col, **k)
def cyl(name, r, h, m, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def sph(name, r, m, sc_=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12); o = bpy.context.object; o.name = name
    o.scale = sc_; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def empty(name):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); return e
# ボトル（コーラ：赤い本体・白い帯・赤いキャップ）
BOTTLE = empty("prop_bottle")
for o in (cyl("prop_bottle_body", 0.034, 0.2, mat("bottle_red", (0.85, 0.12, 0.1), gloss=0.6)),):
    o.parent = BOTTLE; o.location = (0, 0, 0.1)
o = cyl("prop_bottle_band", 0.0355, 0.06, mat("bottle_band", (0.96, 0.96, 0.96))); o.parent = BOTTLE; o.location = (0, 0, 0.11)
o = cyl("prop_bottle_neck", 0.016, 0.05, mat("bottle_neck", (0.85, 0.12, 0.1), gloss=0.6)); o.parent = BOTTLE; o.location = (0, 0, 0.225)
o = cyl("prop_bottle_cap", 0.017, 0.018, mat("bottle_cap", (0.95, 0.95, 0.95))); o.parent = BOTTLE; o.location = (0, 0, 0.255)
# ポイントカード（青いカード・黄色い帯）
CARD = ST.bx("prop_card", (0, 0, 0), (0.13, 0.082, 0.004), mat("card_blue", (0.15, 0.35, 0.85), gloss=0.4), 0.001)
o = ST.bx("prop_card_band", (0, 0, 0), (0.13, 0.018, 0.0045), mat("card_band", (1.0, 0.82, 0.15))); o.parent = CARD; o.location = (0, 0.022, 0)
# 顔セット：帽子（中折れ帽）・サングラス・マスク
FACE = empty("prop_face")
hm = mat("hat_m", (0.12, 0.11, 0.13), gloss=0.2)
HAT = empty("prop_hat"); HAT.parent = FACE
o = cyl("prop_hat_crown", 0.1, 0.12, hm); o.parent = HAT; o.location = (0, 0, 0.06)
o = cyl("prop_hat_brim", 0.17, 0.012, hm); o.parent = HAT; o.location = (0, 0, 0.0)
o = cyl("prop_hat_ribbon", 0.102, 0.025, mat("hat_rib", (0.5, 0.12, 0.12))); o.parent = HAT; o.location = (0, 0, 0.02)
GLS = empty("prop_glasses"); GLS.parent = FACE
gm = mat("gls_m", (0.03, 0.03, 0.04), gloss=0.9)
for sx in (-0.042, 0.042):
    o = sph("prop_gls_lens", 0.032, gm, (1.0, 0.35, 0.8)); o.parent = GLS; o.location = (sx, 0, 0)
o = ST.bx("prop_gls_bridge", (0, 0, 0), (0.03, 0.006, 0.006), gm); o.parent = GLS; o.location = (0, 0, 0.01)
for sx in (-0.075, 0.075):
    o = ST.bx("prop_gls_arm", (0, 0, 0), (0.004, 0.14, 0.006), gm); o.parent = GLS; o.location = (sx, -0.07, 0.01)
MASK = empty("prop_mask"); MASK.parent = FACE
o = sph("prop_mask_body", 0.07, mat("mask_m", (0.97, 0.97, 0.98)), (1.15, 0.45, 0.75)); o.parent = MASK; o.location = (0, 0, 0)
for sx in (-0.085, 0.085):
    o = ST.bx("prop_mask_strap", (0, 0, 0), (0.004, 0.12, 0.004), mat("mask_strap", (0.95, 0.95, 0.95))); o.parent = MASK; o.location = (sx, -0.06, 0.01)
# なみだのしずく（3つ）
TEARM = mat("tear_m", (0.6, 0.85, 1.0), gloss=0.9)
TEARS = [sph("prop_tear%d" % k, 0.012, TEARM, (1, 1, 1.4)) for k in range(3)]
PUDDLE = cyl("prop_puddle", 0.03, 0.002, TEARM)
PROPS = [o for o in bpy.data.objects if o.name.startswith("prop_")]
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
BLOB_REI, BLOB_SHIN = blob("blob_rei", 0.5), blob("blob_shin", 0.5)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_tear", "prop_puddle"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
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

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))                                     # レジの中
SHIN0 = V((2.62, 3.3, 0))                                    # となりのレジ
TOMEI0 = V((1.9, 1.95, 0))                                   # 見えない客（カウンターの前）
TOMEI_H = V((1.9, 2.0, 1.58))                                # 見えない客の顔の高さ
BOT0 = V((-0.43, 0.62, 0.85))                                # たなのボトル（ゴンドラの端）
BOT_SCAN = V((1.7, 2.45, 1.14))                              # レジのスキャナーの上（宙に浮いてとまる）
BOT_FALL = V((1.75, 2.42, 0.985))                            # 落ちて、カウンターに横たわる
TEAR_Z1 = 0.985
def bow_amt(t):                                              # レイのおじぎ（いらっしゃいませ・お似合いです）
    return max(ramp(t, IRA, 0.25) * (1 - ramp(t, IRA + 1.1, 0.35)), 0.45 * ramp(t, NIAI, 0.25) * (1 - ramp(t, NIAI + 0.8, 0.3)))
def rei_state(t):
    pn = "give" if (POINT - 0.1 <= t < TSUKU + 0.2) else "idle"
    look = flat(REI0, TOMEI0)
    if t < IRA - 0.3: look = NY.lerp(flat(REI0, BOT_SCAN), 0.5).normalized()
    if t >= TAG: look = flat(REI0, TOMEI0).lerp(NY, 0.4).normalized()
    b = bow_amt(t) * math.radians(38)
    M = Matrix.Translation(REI0) @ rot_to(look) @ Matrix.Translation(V((0, 0, 0.95))) @ Matrix.Rotation(-b, 4, "X") @ Matrix.Translation(V((0, 0, -0.95)))
    return M, pn, True
def shin_state(t):
    pn = "flail" if (UKU <= t < IRA + 0.3 or KAO <= t < KAO + 1.6) else "idle"
    hop = 0.0
    if KATA <= t < KATA + 0.6: hop = 0.22 * math.sin(math.pi * (t - KATA) / 0.6)                  # 肩ポンで、とび上がる
    elif pn == "flail": hop = 0.05 * abs(math.sin(10 * t))
    look = flat(SHIN0, TOMEI0)
    if UKU <= t < PI: look = flat(SHIN0, bottle_pos(t))
    if t < UKU: look = NY.lerp(flat(SHIN0, V((1.5, -5.0, 0))), 0.5).normalized()
    if t >= TAG: look = flat(SHIN0, REI0).lerp(NY, 0.5).normalized()
    return Matrix.Translation(SHIN0 + V((0, 0, hop))) @ rot_to(look), pn, True
def bottle_pos(t):
    if t < FLOAT: return BOT0
    if t < FLOAT + 0.5: return BOT0 + V((0, 0, 0.3 * ease((t - FLOAT) / 0.5)))
    if t < PI + 0.2:                                          # 見えない手で運ばれる（歩くゆれ）
        u = ease((t - FLOAT - 0.5) / (PI + 0.2 - FLOAT - 0.5)); a = BOT0 + V((0, 0, 0.3)); p = a.lerp(BOT_SCAN, u)
        return p + V((0, 0, 0.025 * math.sin(t * 11) * (1 - u)))
    if t < IRA + 0.6: return BOT_SCAN + V((0, 0, 0.01 * math.sin(t * 5)))
    if t < IRA + 0.85:                                        # おじぎに驚いて、手をはなす
        u = (t - IRA - 0.6) / 0.25; return BOT_SCAN.lerp(BOT_FALL + V((0, 0, 0.034)), u * u)
    return BOT_FALL + V((0, 0, 0.034))
def bottle_M(t):
    p = bottle_pos(t)
    if t >= IRA + 0.85: return Matrix.Translation(p) @ Matrix.Rotation(math.radians(30), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Translation(V((0, 0, -0.13)))
    tilt = 0.0
    if FLOAT + 0.5 <= t < PI + 0.2: tilt = 0.12 * math.sin(t * 5.5)
    if PI <= t < PI + 0.6: tilt = math.radians(-35) * math.sin(math.pi * (t - PI) / 0.6)            # スキャナーにかざす
    return Matrix.Translation(p) @ Matrix.Rotation(tilt, 4, "X")
CARD_HAND = V((1.75, 2.62, 1.2))
def card_M(t, rm):
    if t < POINT - 0.1: return None
    if t < TSUKU + 0.1: return rm @ Matrix.Translation(V((0, 0.44, 1.22))) @ Matrix.Rotation(math.radians(-60), 4, "X")
    u = ease((t - TSUKU - 0.1) / 0.4); p = CARD_HAND.lerp(TOMEI_H + V((0.14, 0.12, -0.22)), u)   # 見えない手が受けとる
    p = p + V((0, 0, 0.012 * math.sin(t * 23) * (1 - ramp(t, SHASHIN, 0.5))))                 # うれしくて、ふるえる
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(-70), 4, "X")
def face_set(t):
    """帽子・サングラス・マスク：たなから飛んできて、顔の高さでとまる"""
    bob = V((0, 0, 0.012 * math.sin(t * 2.4)))
    out = {}
    for k, (o, off, src) in enumerate(((MASK, V((0, 0.06, -0.06)), V((-0.43, -1.4, 1.0))), (GLS, V((0, 0.075, 0.03)), V((-0.43, -0.6, 1.2))),
                                        (HAT, V((0, 0.0, 0.12)), V((-0.43, 0.2, 1.4))))):
        t0 = WEAR + 0.12 * k
        if t < t0: out[o] = None; continue
        u = ease((t - t0) / 0.45); dst = TOMEI_H + off + bob
        mid = src.lerp(dst, 0.5) + V((0, 0, 0.5))
        p = (src.lerp(mid, u)).lerp(mid.lerp(dst, u), u)
        spin = (1 - u) * 6.0
        out[o] = Matrix.Translation(p) @ Matrix.Rotation(math.pi + spin, 4, "Z")            # 正面（-Y 側）をレジに向ける
    return out
def tear_pos(t, k):
    t0 = HAJI + 0.45 + 0.55 * k + (0.0 if k < 2 else 0.0)
    if k == 2: t0 = TSUKU + 0.3
    if t < t0 or t > t0 + 0.6: return None
    u = (t - t0) / 0.45
    if u > 1: return None
    x = TOMEI_H + V((0.03 * (k - 1), 0.25, -0.12))
    return V((x.x, x.y, lerp(x.z, TEAR_Z1 + 0.012, u * u)))
def head(m, h=1.44): return m @ V((0, 0, h))
def rei_head(t): return head(rei_state(twos(t))[0])
def shin_head(t): return head(shin_state(twos(t))[0], 1.57)

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
CAMO = [float(x) for x in arg("--cam", "").split(",") if x]
OPEN_CAM = (V((1.3, 1.7, 1.55)), V((1.5, -5.0, 1.05)), 24)                     # カウンターの前から入口：ドアがひとりでに開く（シンは声だけ）
FLOAT_CAM = (V((2.5, 2.35, 1.6)), V((0.4, 1.0, 1.05)), 22)                     # レジから、たなの方：ボトルが浮いて近づいてくる
SCAN_CAM = (V((1.95, 1.15, 1.42)), V((1.85, 2.9, 1.2)), 24)                   # 客の側から：宙のボトルとレジ（レイ・シン）
SIDE_CAM = (V((0.25, 2.0, 1.38)), V((1.75, 2.85, 1.12)), 26)                   # 横から：おじぎするレイと、だれもいない客の場所
OTS_CAM = (V((1.05, 3.55, 1.85)), V((1.95, 2.0, 1.2)), 24)                     # レイの肩ごし（高め）に、だれもいない客の場所
WEAR_CAM = (V((1.8, 3.05, 1.55)), V((1.9, 2.0, 1.48)), 27)                    # レジの中から：宙に浮く顔セット
REQ_CAM = (V((1.15, 0.75, 2.05)), V((2.1, 3.1, 1.25)), 20)                    # 客の側・高め：宙の顔セットと、レジの2人
def CK(t):
    if CAMO: return V(CAMO[0:3]), V(CAMO[3:6]), CAMO[6], "camtest"
    if t < FLOAT - 0.1: return OPEN_CAM + ("open",)
    if t < PI - 0.1: return V((2.05, 2.15, 1.45)), bottle_pos(t).lerp(V((1.0, 1.6, 1.1)), 0.35), 30, "float"   # 浮くボトルを追う
    if t < KATA - 0.1: return SCAN_CAM + ("scan",)
    if t < IRA - 0.1:
        c = CU(shin_head(t), flat(SHIN0, TOMEI0), 0.95, 0.1, -0.03, 28); return c[0], c[1], c[2], "kata"
    if t < MIE - 0.1: return SIDE_CAM + ("ira",)
    if t < DOA - 0.1: return OTS_CAM + ("mie",)
    if t < HAJI - 0.1:
        c = CU(rei_head(t), flat(REI0, TOMEI0), 0.8, 0.05, -0.04, 30); return c[0], c[1], c[2], "doa"
    if t < POINT - 0.1: return OTS_CAM + ("haji",)
    if t < TSUKU - 0.1:
        c = CU(rei_head(t), flat(REI0, TOMEI0), 0.95, -0.08, -0.08, 28); return c[0], c[1] + V((0, 0, -0.12)), c[2], "point"
    if t < SHASHIN - 0.1: return OTS_CAM + ("tsuku",)
    if t < WEAR - 0.1:
        c = CU(rei_head(t), flat(REI0, TOMEI0), 0.8, 0.08, -0.04, 30); return c[0], c[1], c[2], "shashin"
    if t < KAO - 0.1: return WEAR_CAM + ("wear",)
    if t < NIAI - 0.1:
        c = CU(shin_head(t), flat(SHIN0, TOMEI0).lerp(NY, 0.5), 0.9, 0.12, -0.03, 28); return c[0], c[1], c[2], "kao"
    if t < TAG - 0.1: return SIDE_CAM + ("niai",)
    if t < REQ - 0.05:
        u = ramp(t, TAG, REQ - TAG); c = CU(rei_head(t), flat(REI0, TOMEI0).lerp(NY, 0.4), lerp(1.15, 1.0, u), -0.1, -0.05, 28)
        return c[0], c[1] + V((0, 0, -0.06)), c[2], "tagline"
    return REQ_CAM + ("req",)

def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()
def shake(t):
    s = 0.0
    for a, g, d in ((KATA + 0.05, 0.03, 0.4), (IRA + 0.85, 0.012, 0.25), (KO, 0.02, 0.4)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))
def door_open(t): return ramp(t, 0.0, 0.5) * (1 - ramp(t, 1.6, 0.6))

# ================================================================ 1コマ
def place(t):
    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    aim(cam, cp, look); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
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
    # 浮く小物（2コマ打ち：tc）
    BOTTLE.matrix_world = bottle_M(tc)
    cm = card_M(tc, rm)
    for o in [CARD] + list(CARD.children): o.hide_render = cm is None
    if cm is not None: CARD.matrix_world = cm
    fs = face_set(tc)
    for o, M in fs.items():
        for c in o.children: c.hide_render = M is None
        if M is not None: o.matrix_world = M
    for k, o in enumerate(TEARS):
        p = tear_pos(tc, k); o.hide_render = p is None
        if p is not None: o.location = p
    PUDDLE.hide_render = tc < HAJI + 0.9
    PUDDLE.location = (TOMEI_H.x, TOMEI_H.y + 0.25, TEAR_Z1 + 0.002); PUDDLE.scale = (1 + 0.6 * ramp(tc, TSUKU + 0.75, 0.3),) * 2 + (1,)
    # 丸影
    rp = rm.to_translation(); BLOB_REI.location = (REI0.x, REI0.y, 0.003)
    BLOB_SHIN.location = (SHIN0.x, SHIN0.y, 0.004)
    if STAGE == "light":
        fl = 0.3 if (KATA <= t < KATA + 0.35 and int(t * 14) % 2) else 1.0                      # 肩ポンで蛍光灯がまたたく
        for o in CEIL: o.data.energy = 70 * fl
        for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * (0.4 if fl < 1 else 1.0)
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        RIM.data.color = (0.6, 0.75, 1.0) if t < MIE else (1.0, 0.8, 0.6)
        RIM.data.energy = 160
        dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else PY
        dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
        KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()
    return shot

IMPS = [(KATA + 0.05, 0.8), (IRA + 0.6, 0.5), (KO, 0.8), (WEAR + 0.5, 0.3)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(IRA, IRA + 1.2), (HAJI, HAJI + 2.0)]
SPEED = [(WEAR, WEAR + 0.6)]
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
