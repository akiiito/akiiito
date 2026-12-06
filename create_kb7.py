"""
create_kb7.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第7話 出張編「消えるトイレットペーパー」（トイレの花子さん）
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb7.py [--stage light] [--samples 8] [--res 1.0] [--test 24,100,...]
  店（kb6_store：x=0付近）と、小学校の女子トイレ（kb7_toilet：x=+30）を同じシーンに建てて、カットで行き来する
  キャラの動きは2コマ打ち（1/12秒）、カメラ・物の飛び方・エフェクトは1コマ打ち
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST, kb7_toilet as TL
from kb7_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(END * FPS)
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB7" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb7_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB7
    LINES = [list(l) for l in KB7]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, d): return ease((t - a) / d)
def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)
def lerp(a, b, u): return a + (b - a) * u
def talking(who, t): return any(l[0] <= t <= l[1] - 0.05 for l in LINES if l[5] == who)
def mouth(who, t): return talking(who, t) and int(t * 12) % 3 != 2
def blink(t, ph): return (t * 10 + ph) % 41 < 1.2
def twos(t): return math.floor(t * 12 + 1e-6) / 12
def in_toilet(t): return TOILET - 1.0 <= t < TAG          # MAP（地図ワイプ）の間から、もうトイレを描く

# ================================================================ 店とトイレ
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
S = ST.build(A)
DOORS = S["DOORS"]
TLS = TL.build(A)
O = TL.O
CY = (TL.STALLS[2][0] + TL.STALLS[2][1]) / 2                 # 3番目の個室の中心 y
DOOR3 = TLS["DOORS"][2]

# ================================================================ 人物（レイ・新人・花子）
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
        if o.type in ("MESH", "CURVE"): o.hide_render = not on
def face_dir(o, p, d): o.location = p; o.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o

REI_POSES = {
    "idle": None,
    "eat": {"R": ((-0.18, 0.2, 1.15), (-0.05, 0.2, 1.42)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "think": {"R": ((-0.18, 0.18, 1.12), (-0.06, 0.16, 1.36)), "L": ((0.18, 0.16, 1.08), (0.04, 0.2, 1.1))},
    "bagup": {"R": ((-0.22, 0.14, 1.4), (-0.13, 0.3, 1.62)), "L": ((0.22, 0.14, 1.4), (0.13, 0.3, 1.62))},
    "show": {"R": ((-0.16, 0.26, 1.27), (-0.1, 0.5, 1.3)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=arms)
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "point": {"R": ((-0.2, 0.22, 1.3), (-0.2, 0.5, 1.36)), "L": None},
              "knock": {"R": ((-0.2, 0.2, 1.22), (-0.14, 0.4, 1.42)), "L": None}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    arms = {k: v for k, v in (arms or {}).items() if v}
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms or None)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
BUN = None
BUN_M = ST.cmat("bun7", (0.97, 0.94, 0.88), rim=0.3)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.055); BUN = bpy.context.object; BUN.name = "bun"; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(BUN_M); bpy.ops.object.shade_smooth(); AN.DYN_SCALE.add("bun")

# ---- 花子（おかっぱ・白いブラウス・赤いつりスカート・上ばき）。小学生なので少し小さく
HANA = {"blouse": (0.97, 0.97, 0.96), "blazer": (0.97, 0.97, 0.96), "skirt": (0.82, 0.1, 0.16), "ribbon": (0.82, 0.1, 0.16),
        "sock": (0.96, 0.96, 0.96), "shoe": (0.95, 0.95, 0.93)}
HANA_POSES = {"idle": None,
              "point": {"R": ((-0.2, 0.2, 1.22), (-0.2, 0.46, 1.3))},
              "hold": {"R": ((-0.17, 0.16, 1.05), (-0.05, 0.22, 1.12)), "L": ((0.17, 0.16, 1.05), (0.05, 0.22, 1.12))}}
def bob_hair(root, name, mat):
    """おかっぱ：まっすぐな前髪（眉の上で一直線）と、あごの高さで切りそろえた横・後ろ"""
    for o in list(root.children):
        if o.name.startswith((name + "_bang", name + "_side")): bpy.data.objects.remove(o, do_unlink=True)
    D = math.radians
    for a in range(-56, 57, 8):
        H.lock(name + "_bangx", mat, root, D(a * 0.3), D(80), D(a), D(24), w0=0.05, k0=1.14, k1=1.1, thick=0.007)
    for a in list(range(64, 297, 12)):
        H.lock(name + "_bobx", mat, root, D(a * 0.15 + (180 if a > 180 else 0) * 0.0), D(82), D(a), D(-32), w0=0.075, k0=1.15, k1=1.18,
               hang=0.02, out=0.05, curl=0.025, thick=0.008)
HANAKO = {}
for pn, arms in HANA_POSES.items():
    r_, _ = T.girl("hanako_" + pn, (0, 0, 0), hair=(0.05, 0.05, 0.08), face="hanako_", ponytail=False, arms=arms) if False else \
        T.girl("hanako_" + pn, (0, 0, 0), hair=(0.05, 0.05, 0.08), face="hanako", ponytail=False, arms=arms)
    recolor(r_, HANA)
    hm = [m for o in r_.children if o.name.startswith("hanako_" + pn + "_hair") for m in o.data.materials][0]
    bob_hair(r_, "hanako_" + pn, hm)
    # つりスカートのつり（肩ひも）
    sm = bpy.data.materials["hanako_" + pn + "_skirt"]
    for sx in (-1, 1):
        for sy, yy in ((1, 0.1), (-1, -0.1)):
            st = ST.bx("hanako_" + pn + "_strap", (0.08 * sx, yy, 1.07), (0.03, 0.012, 0.36), sm, rot=(math.radians(-8 * sy), 0, 0)); st.parent = r_
    r_.scale = (0.9, 0.9, 0.9)
    HANAKO[pn] = r_

# ================================================================ 小物
def tp_mesh():
    """トイレットペーパー1個（芯の穴あき。側面は模様、上下は白）"""
    me = bpy.data.meshes.new("tpm"); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    n = 24; ro, ri, h = 0.056, 0.021, 0.1
    rings = {}
    for key, r, z in (("ob", ro, 0), ("ot", ro, h), ("ib", ri, 0), ("it", ri, h)):
        rings[key] = [bm.verts.new((r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z - h / 2)) for j in range(n)]
    for j in range(n):
        k = (j + 1) % n
        f = bm.faces.new((rings["ob"][j], rings["ob"][k], rings["ot"][k], rings["ot"][j]))
        for lp, u in zip(f.loops, ((j / n, 0.02), ((j + 1) / n, 0.02), ((j + 1) / n, 0.98), (j / n, 0.98))): lp[uv].uv = u
        for a, b, flip in (("ot", "it", False), ("ib", "ob", False)):
            f = bm.faces.new((rings[a][j], rings[a][k], rings[b][k], rings[b][j]) if not flip else (rings[a][k], rings[a][j], rings[b][j], rings[b][k]))
            for lp in f.loops: lp[uv].uv = (0.5, 0.5)
        f = bm.faces.new((rings["it"][j], rings["it"][k], rings["ib"][k], rings["ib"][j]))
        for lp in f.loops: lp[uv].uv = (0.1, 0.1)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me
TPM = tp_mesh()
TP_MAT = ST.tmat("tp7", A("kb7_tp.png"), base=(0.97, 0.97, 0.98), shade=(0.74, 0.78, 0.92), rim=0.45)
TPM.materials.append(TP_MAT)
def tp_obj(name):
    o = bpy.data.objects.new(name, TPM); bpy.context.collection.objects.link(o); return o
NM = 14                                                     # 店で行進するロール
MARCH = [tp_obj("tpmarch%d" % i) for i in range(NM)]
LEFT = tp_obj("tpleft")                                     # 残った1ロール（ノック）
NT = 30                                                     # トイレのロール（雪崩→ピラミッド）
TROLL = [tp_obj("tptoilet%d" % i) for i in range(NT)]
HROLL = tp_obj("tphanako")                                  # 花子が持つ1ロール

# 店：トイレットペーパーの棚（右の壁ぞい）
SHX, SHY0, SHY1 = 3.75, -3.0, -1.4
shm = ST.cmat("tpshelf7", (0.88, 0.89, 0.88)); shl = ST.cmat("tpshl7", (0.8, 0.82, 0.84), gloss=0.25)
ST.bx("tpsh_back", (SHX + 0.2, (SHY0 + SHY1) / 2, 0.65), (0.04, SHY1 - SHY0, 1.3), shm, 0.006)
for z in (0.06, 0.5, 0.88, 1.22):
    ST.bx("tpsh_board", (SHX, (SHY0 + SHY1) / 2, z), (0.45, SHY1 - SHY0, 0.03), shl, 0.004)
for y in (SHY0, SHY1): ST.bx("tpsh_side", (SHX, y, 0.65), (0.45, 0.03, 1.3), shm, 0.006)
pack_m = ST.tmat("pack7", A("kb7_pack.png"), base=(0.85, 0.9, 1.0), rim=0.3)
for z in (0.075, 0.515):
    for k in range(5):
        p_ = ST.bx("tppack", (SHX - 0.02, SHY0 + 0.18 + k * 0.31, z + 0.2), (0.38, 0.28, 0.38), pack_m, 0.03); TL._uv_box_front(p_)
POP7 = ST.tmat("pop7", A("kb7_pop.png"), base=(1.0, 0.9, 0.2), rim=0.0); AN.set_spec(POP7, flat=True)
pp_ = ST.bx("tppop", (SHX - 0.24, (SHY0 + SHY1) / 2, 1.42), (0.02, 0.5, 0.31), POP7); TL._uv_box_front(pp_)
SHELF_SPOT = [V((SHX - 0.1 + 0.18 * (i % 2), SHY0 + 0.17 + 0.2 * (i // 2), 1.235 + 0.05)) for i in range(NM)]
LEFT_SPOT = V((SHX - 0.05, (SHY0 + SHY1) / 2, 0.895 + 0.05))
# 紙の切れはし（床に点々と、自動ドアの外まで）
SCRAP_M, _ = T.decal_mat("scrap7_m", A("kb7_scrap.png")); AN.set_spec(SCRAP_M, flat=True)
SCRAP3_M, _ = T.decal_mat("scrap73_m", A("kb7_scrap3.png")); AN.set_spec(SCRAP3_M, flat=True)
F1, DPT, OUTP = V((3.05, -2.55, 0)), V((1.5, -4.7, 0)), V((1.5, -7.8, 0))
SCRAPS = []
rr7 = random.Random(77)
for k in range(13):
    u = k / 12
    p = F1.lerp(DPT, u / 0.55) if u < 0.55 else DPT.lerp(OUTP, (u - 0.55) / 0.45)
    p = p + V((rr7.uniform(-0.12, 0.12), rr7.uniform(-0.1, 0.1), 0.004 + 0.0004 * k))
    bpy.ops.mesh.primitive_plane_add(size=1, location=p, rotation=(0, 0, rr7.uniform(0, 6.28) if k != 5 else 0.12)); o = bpy.context.object; o.name = "scrap"
    s_ = 0.2 if k != 5 else 0.24; o.scale = (s_, s_, 1); o.data.materials.append(SCRAP3_M if k == 5 else SCRAP_M); o.visible_shadow = False
    AN.NO_LINE.add("scrap"); AN.DYN_SCALE.add("scrap"); SCRAPS.append(o)
SC3 = SCRAPS[5].location.copy()
# 巻きつく紙（ミイラ）：らせんのカーブ。bevel_factor_end で巻いていく
def helix(name, r, z0, z1, turns, parent):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.04; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); n = int(turns * 16); sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * turns * i / n; z = z0 + (z1 - z0) * i / n; rr_ = r * (0.9 + 0.12 * math.sin(math.pi * i / n * 3))
        sp.points[i].co = (rr_ * math.cos(a), rr_ * 0.8 * math.sin(a), z, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); o.parent = parent
    cu.materials.append(TP_MAT); o.visible_shadow = False
    try: cu.bevel_factor_mapping_end = "SPLINE"
    except Exception: pass
    return o, cu
WRAPP = empty("wrap_piv")
WRAP, WRAP_CU = helix("wrap", 0.19, 0.78, 1.36, 8, WRAPP)
AN.NO_LINE.add("wrap")
# 花子の手からのびる紙テープ
def ribbon(name):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.022; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); sp.points.add(9); o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    cu.materials.append(TP_MAT); o.visible_shadow = False; AN.NO_LINE.add(name); return o, sp
STREAM, STREAM_SP = ribbon("stream")
# 個室の上からたれる紙（飾り：花子の部屋）
DRAPES = []
for k, (y_, l_) in enumerate(((CY - 0.35, 0.9), (CY + 0.05, 1.3), (CY + 0.38, 0.7))):
    cu = bpy.data.curves.new("drape%d" % k, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.02; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); sp.points.add(7)
    for i in range(8):
        s_ = i / 7
        if s_ < 0.3: x_, z_ = TL.STALL_X - 0.25 + s_ / 0.3 * 0.3, 1.9 + 0.05 * math.sin(math.pi * s_ / 0.3)
        else: x_, z_ = TL.STALL_X + 0.05 + 0.03 * math.sin(9 * s_), 1.9 - l_ * (s_ - 0.3) / 0.7
        sp.points[i].co = (O.x + x_, O.y + y_ + 0.02 * math.sin(7 * s_), z_, 1)
    o = bpy.data.objects.new("drape%d" % k, cu); bpy.context.collection.objects.link(o); cu.materials.append(TP_MAT); o.visible_shadow = False
    AN.NO_LINE.add("drape%d" % k); DRAPES.append(o)
# うず（流す）
VORTEX_M = ST.emat("vortex7", (0.45, 0.78, 1.0), 1.6)
VORTEX = empty("vortex")
for k in range(3):
    cu = bpy.data.curves.new("vtx%d" % k, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.012
    sp = cu.splines.new("POLY"); sp.points.add(39)
    for i in range(40):
        a = 2 * math.pi * (i / 40 * 2.2 + k / 3); r = 0.04 + 0.5 * i / 40
        sp.points[i].co = (r * math.cos(a), r * math.sin(a), 0.02 + 0.25 * (i / 40) ** 2, 1)
    o = bpy.data.objects.new("vtx%d" % k, cu); bpy.context.collection.objects.link(o); cu.materials.append(VORTEX_M); o.parent = VORTEX
    o.visible_shadow = False; AN.NO_LINE.add("vtx%d" % k)
# 定期便の段ボール（上があいている）
BOX = empty("box7")
box_m = ST.tmat("box7m", A("kb7_box.png"), base=(0.77, 0.59, 0.38), rim=0.2)
me = bpy.data.meshes.new("boxm"); bm_ = bmesh.new(); uvl = bm_.loops.layers.uv.new()
s_ = 0.5; hgt = 1.0
P_ = [V((x, y, z)) for z in (0, hgt) for y in (-s_, s_) for x in (-s_, s_)]
vs = [bm_.verts.new(p) for p in P_]
for idx in ((0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (2, 3, 1, 0)):
    f = bm_.faces.new([vs[i] for i in idx])
    for lp, u in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = u
bm_.normal_update(); bm_.to_mesh(me); bm_.free()
bo = bpy.data.objects.new("boxbody", me); bpy.context.collection.objects.link(bo); bo.parent = BOX; me.materials.append(box_m)
bo.modifiers.new("sol", "SOLIDIFY").thickness = 0.012
FLAPS = []
for k, (pos, rot) in enumerate((((0, s_, hgt), (0, 0, 0)), ((0, -s_, hgt), (0, 0, math.pi)), ((s_, 0, hgt), (0, 0, -math.pi / 2)), ((-s_, 0, hgt), (0, 0, math.pi / 2)))):
    pv = empty("flap%d" % k, BOX); pv.location = pos; pv.rotation_euler = rot
    fl = ST.bx("boxflap", (0, 0.24 if k < 2 else 0.24, 0), (1.0, 0.48, 0.012), box_m); fl.parent = pv; fl.location = (0, 0.24, 0)
    FLAPS.append(pv)
# 契約書（レイが見せる）
CT_M = ST.tmat("contract7", A("kb7_contract.png"), base=(0.98, 0.98, 0.96), rim=0.0); AN.set_spec(CT_M, flat=True)
CONTRACT = ST.bx("contract", (0, 0, 0), (0.21, 0.004, 0.3), CT_M); TL._uv_box_front(CONTRACT, axis="y")
for _d in CONTRACT.data.uv_layers.active.data: _d.uv = (1 - _d.uv[0], _d.uv[1])
stamp = ST.bx("stamp", (0, 0, 0), (0.001, 0.001, 0.001), CT_M); stamp.parent = CONTRACT

# ================================================================ ライト
LIGHT_RIG, SHADE_RIG = [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
STORE_L = []
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        o = light("AREA", "ceil", (x, y, ST.ZC - 0.1), float(arg("--fill", "70")), (0.9, 0.95, 1.0), LIGHT_RIG, 2.2); o.data.use_shadow = False; STORE_L.append(o)
KEY = light("SUN", "keysun", (0, 0, 6), float(arg("--sun", "2.2")), (1.0, 0.97, 0.92), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90)))
KEY.data.angle = math.radians(0.6)
o = light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG); o.data.use_shadow = False; STORE_L.append(o)
light("SUN", "nightfill", (0, -8, 3), 0.35, (0.45, 0.55, 1.0), LIGHT_RIG, rot=(math.radians(70), 0, math.radians(180)))
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
# トイレ：蛍光灯1本（ちらつく）、窓からの月あかり、うす暗い補助光
TUBE_L = light("AREA", "t_tube", TLS["LIGHT"], 90, (0.85, 0.95, 1.0), LIGHT_RIG, 1.2); TUBE_L.data.use_shadow = False
MOON_L = light("SPOT", "t_moon", (O.x + 0.6, O.y + TL.Y1 + 0.8, 2.2), 260, (0.55, 0.65, 1.0), LIGHT_RIG, rot=(math.radians(-70), 0, 0))
MOON_L.data.spot_size = 1.4; MOON_L.data.spot_blend = 0.8; MOON_L.data.use_shadow = False
T_FILL = light("AREA", "t_fill", (O.x + 0.6, O.y - 2.4, 2.3), 40, (0.6, 0.7, 1.0), LIGHT_RIG, 3.0); T_FILL.data.use_shadow = False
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
BLOB_REI, BLOB_SHIN, BLOB_HANA = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_hana", 0.42)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "hanako_", "tp", "bun", "contract", "stamp", "box")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "scrap",
     "t_floor", "t_ceilp", "t_wL", "t_wR", "t_wB", "t_wF", "t_win", "t_tubep", "t_wat", "t_mir"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "hanako_", "box", "contract")): return 0.0045
    if n.startswith(("tp",)): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
HANA_FACE = {pn: bpy.data.materials["hanako_%s_facemat" % pn] for pn in HANAKO}
TUBE_MAT = TLS["TUBE"].data.materials[0]

# ================================================================ 位置
NY, PY = V((0, -1, 0)), V((0, 1, 0))
def flat(a, b): d = b - a; d.z = 0; return d.normalized()
REI0 = V((1.6, 3.25, 0))
SHIN_ST = V((2.45, -1.3, 0))                                 # 店：棚の前で品出し中の新人
RT = O + V((0.95, -1.55, 0))                                 # トイレ：レイ
SHK = O + V((-0.42, CY, 0))                                  # トイレ：3番目のドアの前（ノック）
SH1 = O + V((0.45, CY - 0.35, 0))                            # 雪崩で押し出された先
BOWL = TLS["BOWL"]
HP = O + V((-0.32, CY - 0.95, 0))                            # 花子の立ち位置（2番目のドアの前に浮く）
HC_ = V((1.6, 1.95, 0))                                      # 翌日：レジの前の花子
PYR = O + V((0.95, -0.4, 0))                                 # 品出しピラミッドの場所

def hops(t, pts):
    if t <= pts[0][0]: return V(pts[0][1]), 0.0
    for (t0, p0, _), (t1, p1, h) in zip(pts, pts[1:]):
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0); p = V(p0).lerp(V(p1), u); p.z += 4 * h * u * (1 - u)
            sq = max(0.0, 1 - min(u, 1 - u) / 0.12) if (V(p0).z < 0.1 or V(p1).z < 0.1) else 0.0
            return p, sq
    return V(pts[-1][1]), 0.0

# ---- 店：ロールの行進（0秒目より前から始まっている。最後は END を引いてループ）
SPD, HOPL = 1.3, 0.3
PATH = [F1, DPT, OUTP]
PLEN = (DPT - F1).length + (OUTP - DPT).length
def along(d):
    a = (DPT - F1).length
    if d < a: return F1.lerp(DPT, d / a), flat(F1, DPT)
    return DPT.lerp(OUTP, min(1.0, (d - a) / (OUTP - DPT).length)), flat(DPT, OUTP)
def march(i, t):
    """返り値：行列、見えるか"""
    tt = t - END if t >= TAG_IN else t
    if TAG <= t < TAG_IN: tt = -5.0                          # 翌日：棚にもどっている
    s0 = -1.9 + 0.16 * i
    spot = SHELF_SPOT[i]
    if tt < s0: return Matrix.Translation(spot), True
    if tt < s0 + 0.38:                                       # 棚から床へピョン
        u = (tt - s0) / 0.38; p = spot.lerp(F1, u); p.z = lerp(spot.z, 0.05, u) + 0.35 * math.sin(math.pi * u)
        return Matrix.Translation(p) @ Matrix.Rotation(-1.2 * math.sin(math.pi * u), 4, "Y"), True
    d = (tt - s0 - 0.38) * SPD
    if d > PLEN or (CLUE1 - 0.3 <= t < TAG): return Matrix.Identity(4), False
    p, dr = along(d); ph = (d / HOPL) % 1.0
    p = p + V((0, 0, 0.05 + 0.13 * math.sin(math.pi * ph)))
    sq = max(0.0, 1 - min(ph, 1 - ph) / 0.15)
    tilt = 0.25 * math.sin(2 * math.pi * ph)
    return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-dr.x, dr.y), 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Diagonal((1 + 0.2 * sq, 1 + 0.2 * sq, 1 - 0.3 * sq, 1)), True
def left_roll(t):
    """手がかり③：残った1ロールが棚の背板を3回ノック"""
    p = LEFT_SPOT.copy(); tilt = 0.0
    for k in range(3):
        a = CLUE3 + 0.25 + 0.3 * k
        if a - 0.1 <= t < a + 0.12: tilt = 0.45 * math.sin(math.pi * (t - a + 0.1) / 0.22)
    return Matrix.Translation(p + V((0.03 * tilt, 0, 0))) @ Matrix.Rotation(tilt, 4, "Y")

# ---- トイレ：雪崩 → 散らばり → 品出しピラミッド
rt = random.Random(70)
T_IN, T_SC, T_PY, T_EU = [], [], [], []
for i in range(NT):
    T_IN.append(O + V((TL.STALL_X - 0.35 - 0.25 * rt.random(), CY + rt.uniform(-0.35, 0.35), 0.05 + 0.1 * rt.randint(0, 8))))
    T_SC.append(O + V((rt.uniform(-0.55, 1.25), CY + rt.uniform(-1.35, 0.4), 0.056)))
    T_EU.append(Euler((math.pi / 2, 0, rt.uniform(0, 6.28))))
for lay, n in enumerate((4, 3, 2, 1)):
    for gy in range(n):
        for gx in range(n):
            T_PY.append(PYR + V(((gx - (n - 1) / 2) * 0.12, (gy - (n - 1) / 2) * 0.12, 0.05 + 0.1 * lay)))
def troll(i, t):
    if t < BURST: return Matrix.Translation(T_IN[i]), False
    st = BURST + 0.02 * i
    sc_ = T_SC[i]
    if t < st + 0.55:
        u = clamp((t - st) / 0.55); p = T_IN[i].lerp(sc_, u); p.z = lerp(T_IN[i].z + 0.4, sc_.z, u) + 0.6 * math.sin(math.pi * u) * (1 - u)
        if u > 0.75: p.z = sc_.z + 0.12 * abs(math.sin(math.pi * (u - 0.75) / 0.25 * 2))
        e = Euler((8 * u + i, 5 * u, i));
        return Matrix.Translation(p) @ e.to_matrix().to_4x4(), True
    ps = st + 0.02 * i + (SHINADASHI - BURST) + 0.0
    ps = SHINADASHI + 0.15 + 0.018 * i
    if t < ps: return Matrix.Translation(sc_) @ T_EU[i].to_matrix().to_4x4(), True
    if t < ps + 0.32:
        u = ease((t - ps) / 0.32); p = sc_.lerp(T_PY[i], u); p.z += 0.5 * math.sin(math.pi * u)
        q = T_EU[i].to_quaternion().slerp(Euler((0, 0, 0)).to_quaternion(), u)
        return Matrix.Translation(p) @ q.to_matrix().to_4x4(), True
    return Matrix.Translation(T_PY[i]), True

# ---- 新人
def shin_state(t):
    """(行列, ポーズ, 見えるか)"""
    if t < TOILET - 1.0:
        p = SHIN_ST; d = flat(SHIN_ST, DPT) if t < CLUE1 else flat(SHIN_ST, DPT)
        pn = "flail" if t < MANUAL else ("point" if CLUE1 <= t < CLUE2 else "idle")
        hop = 0.06 * abs(math.sin(14 * t)) if t < MANUAL else 0.0
        return Matrix.Translation(p + V((0, 0, hop))) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z"), pn, True
    if t >= TAG_IN:
        d = flat(SHIN_ST, DPT); hop = 0.06 * abs(math.sin(14 * t))
        return Matrix.Translation(SHIN_ST + V((0, 0, hop))) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z"), "flail", True
    if t >= TAG: return Matrix.Identity(4), "idle", False
    nx = V((-1, 0, 0))
    if t < BURST:
        return Matrix.Translation(SHK) @ Matrix.Rotation(math.atan2(-nx.x, nx.y), 4, "Z"), "knock", True
    d = V((-1, 0.2, 0)).normalized()
    if t < MUMMY:
        u = ease((t - BURST) / 0.35); p = SHK.lerp(SH1, u)
        return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z") @ Matrix.Rotation(-0.35 * (1 - ramp(t, BURST + 0.4, 0.3)), 4, "X"), "flail", True
    if t < NAGASU + 0.15:
        a0 = math.atan2(-d.x, d.y); a1 = math.atan2(-0.8, -0.55) + 8 * math.pi      # 最後はカメラ（+x）を向いて止まる
        u = clamp((t - MUMMY) / 1.1); ang = a0 + (a1 - a0) * (1 - (1 - u) ** 2)
        hop = 0.08 * abs(math.sin(10 * (t - MUGU))) if MUGU <= t < SHINADASHI else 0.0
        return Matrix.Translation(SH1 + V((0, 0, hop))) @ Matrix.Rotation(ang, 4, "Z"), "idle", True
    # 流す：回りながら便器へ → 頭からスポン（脚だけ出る）
    t0 = NAGASU + 0.15; spin0 = math.atan2(-0.8, -0.55)
    door = O + V((TL.STALL_X - 0.1, CY, 0))
    if t < t0 + 0.55:
        u = (t - t0) / 0.55
        p = SH1.lerp(door, ease(min(1, u * 1.6))) if u < 0.625 else door.lerp(BOWL - V((0, 0, BOWL.z)), ease((u - 0.625) / 0.375))
        return Matrix.Translation(p) @ Matrix.Rotation(spin0 + 30 * u * u, 4, "Z"), "idle", True
    if t < t0 + 0.8:
        u = ease((t - t0 - 0.55) / 0.25)
        p = BOWL.lerp(BOWL + V((0, 0, 1.32)), u); p.z = lerp(0.0, BOWL.z + 0.46, u) + 0.5 * math.sin(math.pi * u)
        return Matrix.Translation(p) @ Matrix.Rotation(math.pi * u, 4, "Y") @ Matrix.Rotation(spin0 + 30, 4, "Z"), "flail", True
    kick = 0.12 * math.sin(16 * t)
    return Matrix.Translation(BOWL + V((0, 0, 0.86 - 0.42 + 0.02))) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Rotation(kick, 4, "X") @ Matrix.Rotation(spin0 + 30, 4, "Z") @ Matrix.Scale(0.92, 4), "flail", True
def shin_head(t):
    m, _, _ = shin_state(twos(t)); return m @ V((0, 0.0, 1.47))

# ---- レイ
def rei_state(t):
    """(位置, 向き, ポーズ)"""
    if t < TOILET - 1.0:
        pn = "eat" if t < MANUAL else ("think" if SUIRI <= t < MAP else "idle")
        return REI0, NY, pn
    if t >= TAG: return REI0, NY, "idle"
    d = flat(RT, O + V((TL.STALL_X, CY - 0.4, 0)))
    if t >= SHUCCHO - 0.4: return O + V((0.55, -0.35, 0)), V((1, -0.25, 0)).normalized(), "idle"
    if SHINADASHI <= t < SHINADASHI + 1.5: pn = "bagup"
    elif HISSATSU <= t < KO: pn = "show"
    else: pn = "idle"
    return RT, d, pn
def rei_mat(t):
    p, d, pn = rei_state(t); return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def rei_head(t): return rei_mat(twos(t)) @ V((0, 0, 1.44))

# ---- 花子
def hana_state(t):
    """(行列, ポーズ, 見えるか)"""
    if TAG <= t:
        d = PY; return Matrix.Translation(HC_) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z"), "hold", True
    if t < BURST + 0.25: return Matrix.Identity(4), "idle", False
    d = V((1, -0.1, 0)).normalized()
    if t < DROP:
        u = ease((t - BURST - 0.25) / 0.5); p0 = O + V((-0.5, CY, 0.6)); p = p0.lerp(HP + V((0, 0, 0.28)), u)
        p.z += 0.05 * math.sin(3 * t)
        pn = "point" if (TSUTSUNDE <= t < SHINADASHI or NAGASU <= t < HISSATSU) else "idle"
        return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z"), pn, True
    p = HP.copy(); pn = "hold" if t >= ARIGATO - 0.3 else "idle"
    wob = 0.08 * math.exp(-4 * max(0, t - KO)) * math.sin(20 * (t - DROP)) if t >= DROP else 0.0
    return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z") @ Matrix.Rotation(wob, 4, "Y"), pn, True
def hana_head(t): m, _, _ = hana_state(twos(t)); return m @ V((0, 0, 1.44 * 0.9))
def box_mat(t):
    if t < DROP - 0.3: return None
    if t < DROP:
        u = (t - DROP + 0.3) / 0.3; z = lerp(2.4, 0.0, u * u)
        return Matrix.Translation(HP + V((0, 0, z))) @ Matrix.Rotation(0.3 * (1 - u), 4, "Z")
    sq = math.exp(-6 * (t - DROP)) * math.sin(24 * (t - DROP))
    return Matrix.Translation(HP) @ Matrix.Diagonal((1 + 0.08 * sq, 1 + 0.08 * sq, 1 - 0.12 * sq, 1))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
def CK(t):
    """(カメラ位置, 注視点, 焦点距離, ショット名)"""
    if t < NIGERU or t >= TAG_IN:                                       # 行進（ループの頭）
        k = ramp(t, 0.0, 0.9) if t < NIGERU else 0.0
        return V((1.35, -4.7, 0.2)) + V((0.05, 0.15, 0.04)) * k, V((2.55, -3.0, 0.3)), 21, "hook"
    if t < MANUAL:
        return V((1.6, -4.0, 0.75)), SHIN_ST + V((0.1, 0, 1.05)), 20, "nigeru"
    if t < CLUE1:
        c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "manual"
    if t < CLUE2: return V((3.05, -1.55, 1.75)), V((1.55, -4.6, 0.25)), 18, "clue1"
    if t < CLUE3: return SC3 + V((0.02, 0.06, 0.42 - 0.08 * ramp(t, CLUE2, 1.5))), SC3, 30, "clue2"
    if t < SUIRI: return LEFT_SPOT + V((-0.75, 0.32, 0.12)), LEFT_SPOT + V((0, 0, 0.02)), 30, "clue3"
    if t < MAP:
        c = CU(rei_head(t), NY, 0.62, 0.05, -0.01, 40); return c[0], c[1], c[2], "suiri"
    if t < BURST:                                                       # 夜の女子トイレ（入口から）
        k = ramp(t, TOILET, 2.0)
        return O + V((1.35, -2.95, 1.65)).lerp(V((1.1, -2.2, 1.45)), k), O + V((-0.6, CY - 0.4, 1.0)), 17, "toilet"
    if t < KIRETETA: return O + V((1.35, CY - 0.85, 0.45)), O + V((-0.45, CY, 0.95)), 15, "burst"
    if t < VS:
        h = hana_head(t); return h + V((0.75, -0.12, -0.02)), h + V((0, 0, -0.04)), 30, "kireteta"
    if t < FIGHT: return O + V((1.5, CY - 1.6, 1.3)), O + V((-0.2, CY - 0.6, 0.9)), 16, "vs"
    if t < MUGU: return O + V((1.55, CY - 1.4, 1.25)), SH1 + V((-0.35, 0.0, 0.95)), 17, "mummy"
    if t < SHINADASHI:
        h = shin_head(t); return h + V((0.62, -0.25, 0.0)), h + V((0, 0, -0.08)), 26, "mugu"
    if t < NAGASU: return O + V((-0.1, -2.65, 1.25)), O + V((0.95, -0.45, 0.5)), 17, "shinadashi"
    if t < HISSATSU: return O + V((0.95, CY - 0.55, 1.35)), O + V((-1.2, CY, 0.55)), 17, "nagasu"
    if t < DROP:
        c = CU(rei_head(t), rei_state(t)[1], 1.0, -0.12, -0.25, 24); return c[0], c[1] + V((0, 0, -0.08)), c[2], "hissatsu"
    if t < RECEIPT: return HP + V((1.35, -0.45, 1.15)), HP + V((0, 0, 0.75)), 19, "drop"
    if t < ARIGATO: return O + V((1.65, -2.6, 1.6)), O + V((-0.2, CY - 0.8, 0.8)), 16, "receipt"
    if t < SHUCCHO:
        h = hana_head(t); return h + V((0.78, -0.18, 0.05)), h + V((0, 0, -0.1)), 28, "arigato"
    if t < TAG:
        h = rei_head(t); return O + V((1.6, -0.55, 1.42)), h.lerp(O + V((-1.4, CY, 0.9)), 0.45), 20, "shuccho"
    return V((0.95, 2.62, 1.55)), V((1.6, 1.95, 1.28)), 26, "tag"

def aim(o, p, look, up=None):
    o.location = p
    if up is None: o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler(); return
    f = (look - p).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
TOPDOWN = ("clue2",)
HITSTOP = [(BURST, 0.1), (KO, 0.15), (SUIRI, WAKATTA - SUIRI)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((BURST, 0.05, 0.5), (DROP, 0.06, 0.45), (NAGASU + 0.7, 0.02, 0.3), (SHINADASHI + 0.5, 0.015, 0.3)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    tt = t - END if t >= TAG_IN else t
    if -1.4 <= tt < 3.6: return ramp(tt, -1.4, 0.4) * (1 - ramp(tt, 3.2, 0.4))
    if CLUE1 - 0.2 <= t < CLUE2: return ramp(t, CLUE1 - 0.2, 0.4)
    return 0.0
def door3_angle(t):
    if t < BURST - 0.05:
        return -0.06 * abs(math.sin(40 * t)) if IRASSHAI + 0.4 <= t else 0.0           # ノックでゆれる・中から押されている
    return -math.radians(105) * (1 - math.exp(-14 * (t - BURST + 0.05))) + 0.15 * math.exp(-5 * (t - BURST)) * math.sin(25 * (t - BURST))
def flicker(t):
    """蛍光灯のちらつき（トイレ）"""
    if not in_toilet(t): return 1.0
    for a, d in ((TOILET + 0.3, 0.25), (TOILET + 1.2, 0.1), (BURST - 0.15, 0.2), (NAGASU, 0.15), (DROP - 0.4, 0.12)):
        if a <= t < a + d: return 0.25 if int((t - a) * 24) % 2 == 0 else 0.8
    return 1.0

def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look, V((0, 1, 0)) if shot in TOPDOWN else None); cam.data.lens = lens
    toilet = in_toilet(t)
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    DOOR3.rotation_euler = (0, 0, door3_angle(t))
    # ライトの切りかえ（店／トイレ）
    if STAGE == "light":
        for o in STORE_L: o.hide_render = toilet
        KEY.hide_render = toilet
        fl = flicker(t)
        TUBE_L.hide_render = not toilet; TUBE_L.data.energy = 90 * fl
        MOON_L.hide_render = not toilet; T_FILL.hide_render = not toilet
        BG.inputs["Strength"].default_value = 0.5 if toilet else 1.0
    # レイ
    rp, rd, rpose = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose; show(r_, on)
        if on: face_dir(r_, rp, rd)
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3) and not (SUIRI <= t < MAP): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    BUN.hide_render = rpose != "eat"
    if rpose == "eat": BUN.location = rei_mat(tc) @ V((-0.09, 0.2, 1.3))
    cv = HISSATSU <= t < KO + 0.3
    CONTRACT.hide_render = not cv; CONTRACT.children[0].hide_render = not cv
    if cv: CONTRACT.matrix_world = rei_mat(tc) @ Matrix.Translation(V((-0.1, 0.52, 1.36)))
    # 新人
    sm, spose, svis = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose and svis; show(r_, on)
        if on: r_.matrix_world = sm
    if not svis: pass
    elif t < MANUAL or t >= TAG_IN or (BURST <= t < TAG): e = "shock" if mouth("shin", t) else "shockc"
    elif talking("shin", t): e = "talk" if mouth("shin", t) else "base"
    else: e = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % e))
    # 紙ミイラ
    wv = MUMMY <= t < TAG and svis
    WRAP.hide_render = not wv
    if wv:
        WRAPP.matrix_world = sm
        WRAP_CU.bevel_factor_end = clamp((t - MUMMY) / 1.0)
    sv = MUMMY <= t < MUMMY + 1.05
    STREAM.hide_render = not sv
    if sv:
        a = hana_state(tc)[0] @ V((-0.2 * 0.9, 0.46 * 0.9, 1.3 * 0.9)); b = sm @ V((0, 0, 0.3 + 1.3 * clamp((t - MUMMY) / 1.0)))
        for i, pt in enumerate(STREAM_SP.points):
            u = i / 9; p = a.lerp(b, u) + V((0, 0, 0.12 * math.sin(math.pi * u) + 0.03 * math.sin(20 * t + 6 * u)))
            pt.co = (*p, 1)
    # 花子
    hm, hpose, hvis = hana_state(tc)
    for pn, r_ in HANAKO.items():
        on = pn == hpose and hvis; show(r_, on)
        if on: r_.matrix_world = hm @ Matrix.Scale(0.9, 4)
    if talking("hanako", t):
        he = ("blushtalk" if t >= ARIGATO else ("sadtalk" if t < VS else ("smiletalk" if t < SHINADASHI else "coldtalk")))
        if not mouth("hanako", t): he = he.replace("talk", "") or "base"
        if he == "smile": he = "smile"
    else:
        if t >= ARIGATO - 0.3: he = "blushsmile" if t >= TAG else "blush"
        elif t >= DROP: he = "shock"
        elif t >= VS: he = "cold"
        else: he = "sad"
        if he in ("cold", "sad") and blink(t, 2): he = "sadblink" if he == "sad" else "blink"
    set_face(HANA_FACE[hpose], A("face_hanako_%s.png" % he))
    # 段ボール
    bm = box_mat(t)
    show(BOX, bm is not None and toilet)
    if bm is not None:
        BOX.matrix_world = bm
        op = ramp(t, ARIGATO - 0.4, 0.35)
        for k, fp in enumerate(FLAPS):
            base = (0, 0, (0, math.pi, -math.pi / 2, math.pi / 2)[k])
            fp.rotation_euler = (math.radians(-100 * op) if k < 2 else 0, 0, base[2]) if k < 2 else (0, math.radians(100 * op) * (1 if k == 2 else -1), 0)
            if k >= 2: fp.rotation_euler = (0, 0, base[2]); fp.rotation_euler.rotate_axis("X", math.radians(-100 * op))
    # ロール
    for i, o in enumerate(MARCH):
        m, v = march(i, t); o.matrix_world = m; o.hide_render = not (v and not toilet)
    LEFT.matrix_world = left_roll(t); LEFT.hide_render = toilet
    for i, o in enumerate(TROLL):
        m, v = troll(i, t); o.matrix_world = m; o.hide_render = not (v and toilet)
    hr = t >= ARIGATO - 0.3 and hvis
    HROLL.hide_render = not hr
    if hr: HROLL.matrix_world = hm @ Matrix.Translation(V((0, 0.24 * 0.9, 1.12 * 0.9))) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    for o in SCRAPS: o.hide_render = toilet or t >= TAG
    for o in DRAPES: o.hide_render = not toilet
    # うず
    vv = NAGASU <= t < NAGASU + 1.2 and toilet
    show(VORTEX, vv)
    if vv:
        s_ = ramp(t, NAGASU, 0.25) * (1 - ramp(t, NAGASU + 0.9, 0.3))
        VORTEX.matrix_world = Matrix.Translation(O + V((0.1, CY - 0.15, 0.004))) @ Matrix.Rotation(-14 * t, 4, "Z") @ Matrix.Scale(max(0.01, s_) * 1.3, 4)
    # 蛍光灯のちらつき（光る管の明るさ）
    if STAGE == "light":
        try: [n for n in TUBE_MAT.node_tree.nodes if n.type == "EMISSION"][0].inputs[1].default_value = 4.0 * flicker(t)
        except Exception: pass
    # 丸影
    BLOB_REI.location = (rp.x, rp.y, 0.003)
    spos = sm.to_translation(); BLOB_SHIN.location = (spos.x, spos.y, 0.004); BLOB_SHIN.hide_render = not svis or t >= NAGASU + 0.6
    hpos = hm.to_translation(); BLOB_HANA.location = (hpos.x, hpos.y, 0.005); BLOB_HANA.hide_render = not hvis or (bm is not None and toilet)
    s_ = 0.42 * (1 - 0.4 * min(1, hpos.z / 0.3)); BLOB_HANA.scale = (s_, s_, 1)
    # ふちの光
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < RECEIPT
        RIM.data.color = (1.0, 0.4, 0.72) if fight else ((0.55, 0.7, 1.0) if toilet else (1.0, 0.72, 0.45))
        RIM.data.energy = 220 if fight else 120
    return shot

IMPS = [(BURST, 1.0), (VS, 0.6), (MUMMY, 0.5), (SHINADASHI + 0.5, 0.6), (NAGASU + 0.7, 0.6), (DROP, 1.0), (KO, 0.6), (CLUE2, 0.3), (CLUE3 + 0.25, 0.3)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(SUIRI, MAP), (BURST, BURST + 0.8), (HISSATSU, DROP), (KO, KO + 0.7), (KIRETETA, KIRETETA + 0.5)]
SPEED = [(MUMMY, MUMMY + 1.0), (NAGASU + 0.1, NAGASU + 0.9), (SHINADASHI + 0.15, SHINADASHI + 0.9)]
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
