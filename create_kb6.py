"""
create_kb6.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第6話「パーツの多い客」（人体模型）
  アニメ調・高画質（EEVEE）。工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト（anime6.py）
  python create_kb6.py [--stage light] [--samples 16] [--res 1.0] [--test 24,100,...]
  --stage model|base|tex|shade|light（ふつうは light。比較用にほかの工程でも同じ絵が描ける）
  キャラの動きは2コマ打ち（1/12秒）、カメラ・物の飛び方・エフェクトは1コマ打ち
"""
import os, sys, math, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from kb6_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
STAGE = arg("--stage", "light"); SAMPLES = int(arg("--samples", "8")); RS = float(arg("--res", "1.0"))
FPS = 24; N = int(END * FPS)
TEST = [int(x) for x in arg("--test", "").split(",") if x]
OUT = os.path.join(HERE, "frames_KB6" + (("_test_" + STAGE) if TEST else ("" if STAGE == "light" else "_" + STAGE)))
os.makedirs(OUT, exist_ok=True)
sc = W.reset(4, res=(int(1080 * RS), int(1920 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(HERE, "s3_assets", n)
LJ = os.path.join(HERE, "kb6_lines.json")
if os.path.exists(LJ): LINES = json.load(open(LJ, encoding="utf-8"))
else:
    from kb_lines import KB6
    LINES = [list(l) for l in KB6]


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
DOORS, TUBES = S["DOORS"], S["TUBES"]

# ================================================================ 人物（レイ・新人）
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

REI_POSES = {
    "idle": None,
    "eat": {"R": ((-0.18, 0.2, 1.15), (-0.05, 0.2, 1.42)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "bag": {"R": ((-0.18, 0.2, 1.05), (-0.12, 0.38, 1.0)), "L": ((0.18, 0.2, 1.05), (0.12, 0.38, 1.0))},
    "scan": {"R": ((-0.16, 0.26, 1.27), (-0.1, 0.5, 1.3)), "L": ((0.2, 0.1, 1.08), (0.1, 0.22, 1.12))},
    "bagup": {"R": ((-0.22, 0.14, 1.4), (-0.13, 0.3, 1.62)), "L": ((0.22, 0.14, 1.4), (0.13, 0.3, 1.62))},
}
REI = {}
for pn, arms in REI_POSES.items():
    r_, tx_ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=arms)
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None, "catch": {"R": ((-0.2, 0.16, 1.14), (-0.06, 0.34, 1.2)), "L": ((0.2, 0.16, 1.14), (0.06, 0.34, 1.2))},
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:                                       # ズボンを少し太く（上着の脚とかさなってチラつくので）
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]
BUN = None
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.055); BUN = bpy.context.object; BUN.name = "bun"; BUN.scale = (1, 1, 0.75)
BUN.data.materials.append(bpy.data.materials["bun6"]); bpy.ops.object.shade_smooth(); AN.DYN_SCALE.add("bun")

# ================================================================ 人体模型（パーツごとに分解できる）
skin_m = ST.cmat("jz_skin", (0.98, 0.85, 0.74), shade=(0.86, 0.64, 0.58), rim=0.3)
mus_m = ST.tmat("jz_muscle", A("kb6_muscle.png"), base=(0.78, 0.22, 0.24), gloss=0.35, gpos=0.6, shade=(0.55, 0.1, 0.18))
wood_m = ST.cmat("jz_wood", (0.42, 0.25, 0.14), gloss=0.3); metal_m = ST.cmat("jz_metal", (0.72, 0.74, 0.78), gloss=0.5)
cav_m = ST.cmat("jz_cavity", (0.38, 0.06, 0.1), rim=0.0); bone_m = ST.cmat("jz_bone", (0.97, 0.94, 0.84), rim=0.35)
org_m = {k: ST.tmat("jz_" + k, A("kb6_%s.png" % k), gloss=0.5, gpos=0.55) for k in ("heart", "lung", "liver", "stomach", "gut", "brain")}

def empty(name, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def put(o, parent, loc=None):
    o.parent = parent
    if loc is not None: o.location = loc
    return o
def usph(name, loc, r, scale, mats, parent, seg=32, split=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    o.scale = scale; bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): o.data.materials.append(m)
    if split:
        for p in o.data.polygons: p.material_index = 1 if p.center.x < 0 else 0
    return put(o, parent, loc)
def ucyl(name, a, b, r, m, parent, verts=20, r2=None):
    a, b = V(a), V(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2 if r2 else r * 0.9, depth=d.length, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.parent = parent
    o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o

JZ = empty("jz")
PARTS = {}     # 名前 → (ピボット, 正しい位置, まちがい位置)
def part(name, rest, wrong=None):
    p = empty("jz_" + name, JZ); PARTS[name] = [p, rest, wrong if wrong is not None else rest]; return p
TR = lambda x, y, z: Matrix.Translation(V((x, y, z)))
RY = lambda a: Matrix.Rotation(a, 4, "Y"); RZ = lambda a: Matrix.Rotation(a, 4, "Z"); RX = lambda a: Matrix.Rotation(a, 4, "X")
# 台座（いつも残る）
STAND = empty("jz_stand", JZ)
ucyl("jz_base", (0, 0, 0), (0, 0, 0.06), 0.24, wood_m, STAND, 40, 0.23)
ucyl("jz_pole", (0, -0.08, 0.06), (0, -0.08, 0.95), 0.018, metal_m, STAND, 12)
ucyl("jz_clamp", (0, -0.08, 0.9), (0, -0.02, 0.92), 0.03, metal_m, STAND, 12)
# 胴体（左＝肌、右＝筋肉）
p = part("torso", TR(0, 0, 0.95))
usph("jz_pelvis", (0, 0, 0.03), 0.14, (1.0, 0.75, 0.75), [skin_m, mus_m], p, split=True)
usph("jz_waist", (0, 0, 0.17), 0.12, (1.0, 0.75, 1.0), [skin_m, mus_m], p, split=True)
usph("jz_chest", (0, 0, 0.34), 0.16, (1.0, 0.72, 1.0), [skin_m, mus_m], p, split=True)
usph("jz_shoulders", (0, 0, 0.43), 0.12, (1.55, 0.7, 0.55), [skin_m, mus_m], p, split=True)
ucyl("jz_neck", (0, 0, 0.47), (0, 0, 0.55), 0.04, skin_m, p, 16)
usph("jz_cav", (0.0, 0.085, 0.24), 0.1, (0.95, 0.25, 1.55), cav_m, p)
# 頭（首がピボット）
HEADP = part("head", TR(0, 0, 1.45), TR(0, 0, 1.45 + 0.3) @ RY(math.pi))
hd = usph("jz_headm", (0, 0, 0.15), 0.122, (0.92, 0.96, 1.05), [skin_m, mus_m], HEADP, 48, split=True)
for v in hd.data.vertices:
    if v.co.z < 0:
        t_ = -v.co.z / 0.13; v.co.x *= 1 - 0.3 * t_ * t_; v.co.y *= 1 - 0.1 * t_ * t_
usph("jz_ear", (0.112, 0.0, 0.14), 0.03, (0.5, 1.0, 1.3), skin_m, HEADP, 12)
usph("jz_earm", (-0.112, 0.0, 0.14), 0.03, (0.5, 1.0, 1.3), mus_m, HEADP, 12)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.14, 0.145), rotation=(math.radians(90), 0, 0)); fp = bpy.context.object; fp.name = "jz_face"
fp.scale = (0.2, 0.15, 1); bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=16); bpy.ops.object.mode_set(mode="OBJECT")
fp.parent = HEADP
sw = fp.modifiers.new("wrap", "SHRINKWRAP"); sw.target = hd; sw.wrap_method = "PROJECT"; sw.use_negative_direction = True; sw.use_project_y = True; sw.offset = 0.0015
JZ_FACE, _ = T.decal_mat("jz_facemat", A("face_jinzo_smile.png")); fp.data.materials.append(JZ_FACE); fp.visible_shadow = False
BRAINP = part("brain", TR(-0.03, -0.01, 1.45 + 0.215), TR(0.0, 0.14, 0.95 + 0.35) @ RX(math.pi / 2))
usph("jz_brainm", (0, 0, 0), 0.1, (0.62, 0.95, 0.5), org_m["brain"], BRAINP, 24)
# うで（ピボット＝肩）と脚（ピボット＝股関節）。左＝肌、右＝筋肉
def arm(name, sx, m):
    p = part(name, TR(0.19 * sx, 0, 1.39), TR(0.09 * sx, 0, 0.93))
    usph(name + "_sh", (0, 0, 0), 0.05, (1, 1, 1), m, p, 16)
    ucyl(name + "_up", (0, 0, 0), (0.03 * sx, 0.01, -0.29), 0.045, m, p)
    usph(name + "_el", (0.03 * sx, 0.01, -0.29), 0.04, (1, 1, 1), m, p, 16)
    ucyl(name + "_lo", (0.03 * sx, 0.01, -0.29), (0.04 * sx, 0.05, -0.55), 0.038, m, p)
    usph(name + "_hand", (0.04 * sx, 0.06, -0.6), 0.045, (0.7, 0.9, 1.25), m, p, 16)
def leg(name, sx, m):
    p = part(name, TR(0.085 * sx, 0, 0.93), TR(0.2 * sx, 0, 1.39) @ RY(math.pi))
    usph(name + "_hip", (0, 0, 0), 0.07, (1, 1, 1), m, p, 16)
    ucyl(name + "_th", (0, 0, 0), (0, 0.01, -0.42), 0.066, m, p, 20, 0.05)
    usph(name + "_kn", (0, 0.01, -0.42), 0.052, (1, 1, 1), m, p, 16)
    ucyl(name + "_sh", (0, 0.01, -0.42), (0, 0, -0.8), 0.05, m, p, 20, 0.036)
    o = ST.bx(name + "_foot", (0, 0.06, -0.835), (0.09, 0.21, 0.06), m, 0.02); o.parent = p
arm("armL", 1, skin_m); arm("armR", -1, mus_m); leg("legL", 1, skin_m); leg("legR", -1, mus_m)
# 内臓（まちがい位置：上下が入れかわる）
def organ(name, loc, wloc, r, sc_, m, seg=24):
    p = part(name, TR(*loc), TR(*wloc)); usph("jz_" + name + "m", (0, 0, 0), r, sc_, m, p, seg); return p
organ("lungL", (0.09, 0.07, 1.3), (0.09, 0.07, 1.08), 0.06, (0.62, 0.45, 1.45), org_m["lung"])
organ("lungR", (-0.09, 0.07, 1.3), (-0.09, 0.07, 1.08), 0.06, (0.62, 0.45, 1.45), org_m["lung"])
organ("liver", (-0.05, 0.11, 1.13), (-0.05, 0.11, 1.3), 0.075, (1.1, 0.5, 0.6), org_m["liver"])
organ("stomach", (0.06, 0.11, 1.12), (0.06, 0.11, 1.3), 0.06, (1.0, 0.6, 0.8), org_m["stomach"])
GUT = part("gut", TR(0, 0.11, 1.0), TR(0, 0.11, 1.22))
bpy.ops.mesh.primitive_torus_add(major_radius=0.055, minor_radius=0.026, major_segments=24, minor_segments=10); g_ = bpy.context.object; g_.name = "jz_gutm"
g_.rotation_euler = (math.pi / 2, 0, 0); g_.data.materials.append(org_m["gut"]); bpy.ops.object.shade_smooth(); put(g_, GUT, (0, 0, 0))
usph("jz_gut2", (0, 0, 0), 0.03, (1, 0.8, 1), org_m["gut"], GUT, 16)
# 骨（おまけ。新人の上にのこる）
BONES = []
for k in range(8):
    b = empty("jz_bone%d" % k, JZ)
    if k < 5:
        ucyl("jz_bonec", (0, 0, -0.15), (0, 0, 0.15), 0.018, bone_m, b, 12, 0.018)
        for z in (-0.16, 0.16):
            for sx in (-1, 1): usph("jz_bonee", (0.017 * sx, 0, z), 0.026, (1, 1, 1), bone_m, b, 12)
    else:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.012, major_segments=28, minor_segments=8); r_ = bpy.context.object
        r_.name = "jz_rib"; r_.scale = (1, 0.65, 1); bpy.ops.object.transform_apply(scale=True); r_.data.materials.append(bone_m); bpy.ops.object.shade_smooth(); put(r_, b, (0, 0, 0))
    BONES.append(b)
# 心臓（主役。顔つき）
HEART = empty("heart")
for sx in (-1, 1): usph("heart_lobe", (0.035 * sx, 0, 0.025), 0.05, (1, 0.85, 1), org_m["heart"], HEART, 24)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.072, radius2=0.0, depth=0.1, location=(0, 0, 0), rotation=(math.pi, 0, 0)); c_ = bpy.context.object
c_.name = "heart_tip"; c_.scale = (1, 0.72, 1); bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); c_.data.materials.append(org_m["heart"]); put(c_, HEART, (0, 0, -0.035))
ucyl("heart_aorta", (0.0, -0.01, 0.05), (0.02, -0.01, 0.1), 0.017, org_m["heart"], HEART, 12)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.05, 0.005), rotation=(math.radians(90), 0, 0)); hf = bpy.context.object; hf.name = "heart_face"
hf.scale = (0.1, 0.075, 1); bpy.ops.object.transform_apply(scale=True); HF_M, _ = T.decal_mat("heart_facemat", A("face_heart_base.png"))
hf.data.materials.append(HF_M); hf.parent = HEART; hf.visible_shadow = False
HEART_REST = TR(0.05, 0.12, 1.3)
HEART.scale = (1.5, 1.5, 1.5)

# ================================================================ 小物：レジ袋・スキャナー・値札・軌跡
BAGO = empty("bag")
me = bpy.data.meshes.new("bagm"); bm_ = bmesh.new(); uvl = bm_.loops.layers.uv.new()
W_, D_, H_ = 0.17, 0.08, 0.36
def bv(x, y, z): return bm_.verts.new((x, y, z))
P_ = {k: bv(*c) for k, c in {"a": (-W_, -D_, 0), "b": (W_, -D_, 0), "c": (W_, D_, 0), "d": (-W_, D_, 0),
                              "e": (-W_ * 1.05, -D_ * 1.2, H_), "f": (W_ * 1.05, -D_ * 1.2, H_), "g": (W_ * 1.05, D_ * 1.2, H_), "h": (-W_ * 1.05, D_ * 1.2, H_)}.items()}
for idx, uvs in ((("a", "b", "f", "e"), ((0, 0), (1, 0), (1, 1), (0, 1))), (("c", "d", "h", "g"), ((0, 0), (1, 0), (1, 1), (0, 1))),
                 (("b", "c", "g", "f"), ((0, 0.8), (0.05, 0.8), (0.05, 0.95), (0, 0.95))), (("d", "a", "e", "h"), ((0, 0.8), (0.05, 0.8), (0.05, 0.95), (0, 0.95))),
                 (("d", "c", "b", "a"), ((0, 0.8), (0.05, 0.8), (0.05, 0.95), (0, 0.95)))):
    f_ = bm_.faces.new([P_[k] for k in idx])
    for lp, u in zip(f_.loops, uvs): lp[uvl].uv = u
bm_.normal_update(); bm_.to_mesh(me); bm_.free()
bag = bpy.data.objects.new("bagbody", me); bpy.context.collection.objects.link(bag); bag.parent = BAGO
bag_m = ST.tmat("bag6", A("kb6_bag.png"), base=(0.96, 0.97, 0.98), rim=0.45, shade=(0.74, 0.78, 0.9))
me.materials.append(bag_m)
s_ = bag.modifiers.new("sub", "SUBSURF"); s_.levels = s_.render_levels = 2
sd = bag.modifiers.new("sol", "SOLIDIFY"); sd.thickness = 0.004
for sx in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.008, major_segments=24, minor_segments=6); h_ = bpy.context.object
    h_.name = "baghandle"; h_.rotation_euler = (0, math.pi / 2, 0); h_.scale = (1, 1, 1.5); h_.data.materials.append(bag_m); put(h_, BAGO, (W_ * 0.6 * sx, 0, H_ + 0.02))
KNOT = usph("bagknot", (0, 0, H_ + 0.03), 0.035, (1.4, 1, 0.8), bag_m, BAGO, 16)
AN.DYN_SCALE.update({"bag", "bagknot"})
# バーコードスキャナー
SCN = empty("scanner")
scm = ST.cmat("scan6", (0.2, 0.22, 0.26), gloss=0.4)
ST.bx("scan_body", (0, 0.06, 0), (0.06, 0.15, 0.07), scm, 0.015).parent = SCN
ST.bx("scan_grip", (0, -0.0, -0.07), (0.045, 0.05, 0.12), scm, 0.012, rot=(math.radians(-15), 0, 0)).parent = SCN
w_ = ST.bx("scan_win", (0, 0.137, 0), (0.05, 0.004, 0.05), ST.emat("scanwin6", (1.0, 0.2, 0.2), 3.0)); w_.parent = SCN
for o in objs(SCN):
    if o is not SCN: o.location = o.location
BEAM = W.cyl("beam", (0, 0, 0), 1.0, 1.0, ST.emat("beam6", (1.0, 0.15, 0.15), 6.0), verts=8); BEAM.visible_shadow = False; AN.DYN_SCALE.add("beam"); AN.NO_LINE.add("beam")
# 値札
bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.pi / 2, 0, 0)); PTAG = bpy.context.object; PTAG.name = "tag"; PTAG.scale = (0.34, 0.2, 1)
tag_m, _ = T.decal_mat("tag6_mat", A("kb6_tag.png")); PTAG.data.materials.append(tag_m); PTAG.visible_shadow = False; AN.DYN_SCALE.add("tag")
AN.set_spec(tag_m, flat=True)
# 飛ぶ脚の軌跡（白い帯）
def trail(name, col):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.035; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(11); o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    m = ST.emat(name + "m", col, 2.5); cu.materials.append(m); o.visible_shadow = False; AN.NO_LINE.add(name)
    try: cu.taper_radius_mode = "MULTIPLY"
    except Exception: pass
    return o, sp
TRAILS = [trail("trailL", (0.9, 0.97, 1.0)), trail("trailR", (0.9, 0.97, 1.0))]

# ================================================================ ライト
LIGHT_RIG, SHADE_RIG = [], []
def light(kind, nm, loc, energy, col, rig, size=None, rot=None):
    l = bpy.data.lights.new(nm, kind); l.energy = energy; l.color = col
    if size is not None and kind == "AREA": l.size = size
    o = bpy.data.objects.new(nm, l); bpy.context.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    rig.append(o); return o
for x in (-2.0, 1.4):
    for y in (-3.0, -0.2, 2.6):
        o = light("AREA", "ceil", (x, y, ST.ZC - 0.1), float(arg("--fill", "70")), (0.9, 0.95, 1.0), LIGHT_RIG, 2.2); o.data.use_shadow = False
KEY = light("SUN", "keysun", (0, 0, 6), float(arg("--sun", "2.2")), (1.0, 0.97, 0.92), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90)))
KEY.data.angle = math.radians(0.6)
light("POINT", "hot", S["HOTLIGHT"], 40, (1.0, 0.62, 0.28), LIGHT_RIG).data.use_shadow = False
light("SUN", "nightfill", (0, -8, 3), 0.35, (0.45, 0.55, 1.0), LIGHT_RIG, rot=(math.radians(70), 0, math.radians(180)))
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
light("SUN", "key", (0, 0, 5), 3.0, (1.0, 1.0, 1.0), SHADE_RIG, rot=(math.radians(40), 0, math.radians(-30)))
if STAGE in ("model", "shade", "base", "tex"):
    for o in LIGHT_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.3, 0.3, 0.32, 1); BG.inputs["Strength"].default_value = 0.6
else:
    for o in SHADE_RIG: o.hide_render = True
    BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

# 足もとの丸い影（キャラは影を落とさない：セル塗りのにじみ防止。かわりにアニメ風の丸影）
def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOB_REI, BLOB_SHIN, BLOB_JZ, BLOB_BAG = blob("blob_rei", 0.5), blob("blob_shin", 0.5), blob("blob_jz", 0.6), blob("blob_bag", 0.4)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "jz_", "heart", "bag", "scan", "bun")): o.visible_shadow = False

# 天井・壁・空は太陽の影を落とさない（店の中に太陽光が入るように：キーライトとして使う）
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False

# ================================================================ 工程を適用（マテリアルの組みかえ・スケール焼きこみ・輪郭線）
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_", "jz_", "heart", "bag")): return 0.0045
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}

# ================================================================ 位置
JD = V((1.5, -4.3, 0)); JF = V((1.0, -1.9, 0)); JOUT = V((1.5, -6.3, 0))
S0 = V((0.3, -0.2, 0)); REI0 = V((1.6, 3.25, 0)); RF = V((1.15, 0.85, 0))
NY, PY = V((0, -1, 0)), V((0, 1, 0))
BAGFLOOR = V((1.5, 0.7, 0)); BAGKO = V((1.15, 0.25, 0)); DOOR = V((1.5, -5.6, 0))
HOP = 0.5
def flat(a, b): d = b - a; d.z = 0; return d.normalized()

def hops(t, pts):
    """はねる道すじ：pts=[(時刻, 位置, 山の高さ)]。返り値：位置, つぶれ具合(0〜1)"""
    if t <= pts[0][0]: return V(pts[0][1]), 0.0
    for (t0, p0, _), (t1, p1, h) in zip(pts, pts[1:]):
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0); p = V(p0).lerp(V(p1), u); p.z += 4 * h * u * (1 - u)
            sq = max(0.0, 1 - min(u, 1 - u) / 0.12) if (V(p0).z < 0.1 or V(p1).z < 0.1) else 0.0
            return p, sq
    return V(pts[-1][1]), 0.0

def jz_root(t):
    """人体模型の台座の位置と向き（台座ごとピョンピョンはねて移動）"""
    if t >= TAG_IN: t = t - END
    if t < 2.0:
        k = math.floor((t + 2.0) / HOP); u = ((t + 2.0) / HOP) % 1.0
        path = [JOUT, JD, JF]
        def at(s):            # s: -2〜2 の時刻での着地点
            if s <= 0: return JOUT.lerp(JD, (s + 2.0) / 2.0)
            return JD.lerp(JF, s / 2.0)
        a, b = at(-2.0 + k * HOP), at(-2.0 + (k + 1) * HOP)
        p = a.lerp(b, ease(u)); p.z = 0.2 * math.sin(math.pi * u)
        return p, PY, 0.15 * math.sin(math.pi * u) * (1 if k % 2 else -1)
    if t < BURST: return JF.copy(), PY, 0.0
    if t < SUCK + 0.9:
        w = 0.25 * math.exp(-3 * max(0, t - BURST)) * math.sin(18 * (t - BURST)) if t >= BURST else 0.0
        b_ = 0.0
        if REASM + 1.0 <= t < SUCK: b_ = 0.03 * abs(math.sin(6 * t))            # ゆらゆら
        p = JF.copy(); p.z = b_; return p, PY, w
    return JF.copy(), PY, 0.0

ORDER = ["head", "brain", "torso", "armL", "armR", "legL", "legR", "lungL", "lungR", "liver", "stomach", "gut"]
rnd = random.Random(66)
ORB = {k: (rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 0.95), rnd.uniform(0.45, 1.7), V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized())
       for k in ORDER + ["bone%d" % i for i in range(8)]}
PILE = {}
for i, k in enumerate(ORDER + ["bone%d" % i for i in range(8)]):
    PILE[k] = (V((S0.x + rnd.uniform(-0.32, 0.32), S0.y + 0.25 + rnd.uniform(0.0, 0.95), 0.2 + rnd.uniform(0.0, 0.22) + (0.12 if k.startswith("bone") else 0.0))),
               Euler((rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))))
CENTER = V((S0.x, S0.y, 1.0))

def root_mat(t):
    p, d, wob = jz_root(t)
    return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z") @ Matrix.Rotation(wob, 4, "X")

def suck_target(t):
    return bag_world(t) @ V((0, 0, H_ + 0.02))

def part_world(k, t, rest, wrong):
    """パーツの位置（ワールド行列）と、見えるかどうか"""
    R = root_mat(t)
    att = R @ (wrong if t >= REASM else rest)
    if t < BURST or t >= TAG_IN: return R @ rest, True
    a0, rad, hz, ax = ORB[k]
    # はじけて新人のまわりを回る
    def orbit(tt):
        ang = a0 + 7.0 * (tt - BURST)
        return CENTER + V((math.cos(ang) * rad, math.sin(ang) * rad, hz - 1.0 + 0.1 * math.sin(9 * tt + a0)))
    if t < RAIN:
        u = ramp(t, BURST, 0.25); p0 = (R @ rest).to_translation()
        p = p0.lerp(orbit(t), u)
        return Matrix.Translation(p) @ Euler((ax.x * (t - BURST) * 9, ax.y * (t - BURST) * 9, ax.z * (t - BURST) * 9)).to_matrix().to_4x4(), True
    pp, pr = PILE[k]
    dl = 0.03 * (hash(k) % 7)
    if t < RAIN + 0.35 + dl:                                           # ふってくる
        u = clamp((t - RAIN) / (0.35 + dl)); p0 = orbit(RAIN)
        p = p0.lerp(pp, u); p.z = lerp(p0.z, pp.z, u * u) + 0.35 * math.sin(math.pi * u) * (1 - u)
        e = Euler((lerp(ax.x * 7, pr.x, u), lerp(ax.y * 7, pr.y, u), lerp(ax.z * 7, pr.z, u)))
        return Matrix.Translation(p) @ e.to_matrix().to_4x4(), True
    pile_m = Matrix.Translation(pp) @ pr.to_matrix().to_4x4()
    if k.startswith("bone") or t < REASM: return pile_m, True
    # 組み立てなおし（磁石みたいに、まちがった場所へ）
    st = REASM + 0.06 * ORDER.index(k); dur = 0.45
    if t < st: return pile_m, True
    if t < st + dur:
        u = ease((t - st) / dur); p0 = pp; p1 = att.to_translation(); p = p0.lerp(p1, u); p.z += 0.5 * math.sin(math.pi * u)
        q = pr.to_quaternion().slerp(att.to_quaternion(), u)
        return Matrix.Translation(p) @ q.to_matrix().to_4x4(), True
    # 技ごとの動き
    if k in ("legL", "legR"):
        if t < PUNCH: return att, True
        sx = 1 if k == "legL" else -1
        return leg_fly(t, att, sx)
    if k == "head":
        return head_path(t, att)
    if t < SUCK: return att, True
    return suck(k, t, att)

def leg_fly(t, att, sx):
    """ロケットパンチ（脚）：回転しながら、ふくらんだ弧で袋へ"""
    p0 = att.to_translation(); end = BAG_T + 0.3
    if t >= end: return att, False
    u = clamp((t - PUNCH) / (end - PUNCH)); tgt = suck_target(t)
    side = V((0.55 * sx, 0, 0.25))
    p = p0.lerp(tgt, ease(u)) + side * math.sin(math.pi * u)
    s = 1.0 if t < BAG_T else max(0.05, 1 - (t - BAG_T) / 0.3)
    m = Matrix.Translation(p) @ Matrix.Rotation(16 * (t - PUNCH) * sx, 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Scale(s, 4)
    return m, True
BAG_T = BAG + 0.1

POP, LAND, ROLL_END = BOWL + 0.3, BOWL + 0.55, SCAN - 0.15
HEAD_FLOOR0 = V((JF.x, JF.y + 0.35, 0.12)); HEAD_FLOOR1 = V((1.08, 0.0, 0.12))
def head_raw(t, att):
    p0 = att.to_translation()
    if t < POP: return att
    if t < LAND:
        u = (t - POP) / (LAND - POP); p = p0.lerp(HEAD_FLOOR0, u); p.z = lerp(p0.z, HEAD_FLOOR0.z, u) + 0.45 * math.sin(math.pi * u)
        return Matrix.Translation(p) @ Matrix.Rotation(math.pi + 6 * u, 4, "X")
    if t < ROLL_END:
        u = (t - LAND) / (ROLL_END - LAND); p = HEAD_FLOOR0.lerp(HEAD_FLOOR1, u)
        ang = math.pi + 6 + (p - HEAD_FLOOR0).length / 0.12
        return Matrix.Translation(p) @ Matrix.Rotation(-ang, 4, "X")
    u = (t - ROLL_END) / 0.3; p = HEAD_FLOOR1.lerp(HEAD_FLOOR1 + V((0, 0.25, 0)), u); p.z = 0.12 + 0.55 * math.sin(math.pi * min(u, 0.5))
    ang = math.pi + 6 + (HEAD_FLOOR1 - HEAD_FLOOR0).length / 0.12 + 4 * u
    return Matrix.Translation(p) @ Matrix.Rotation(-ang, 4, "X")
def head_path(t, att):
    if t < BOWL + 0.3: return att, True
    if t < SCAN: return head_raw(t, att), True
    fz = head_raw(SCAN, att)                                           # 値段がつくと、止まる
    if t < SUCK:
        p = fz.to_translation(); u = ramp(t, SCAN + 0.25, 0.35)
        up = Matrix.Translation(p - V((0, 0, 0.12))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        q = fz.to_quaternion().slerp(up.to_quaternion(), u)
        jit = V((0.004 * math.sin(91 * t), 0, 0.004 * math.cos(77 * t))) if t < SCAN + 0.25 else V((0, 0, 0))
        pos = p.lerp(up.to_translation(), u) + jit
        return Matrix.Translation(pos) @ q.to_matrix().to_4x4(), True
    return suck("head", t, frozen_head(att))
def frozen_head(att):
    p = head_raw(SCAN, att).to_translation()
    return Matrix.Translation(p - V((0, 0, 0.12))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")

SUCK_ORDER = ["brain", "armL", "armR", "lungL", "lungR", "liver", "stomach", "gut", "head", "torso", "stand"]
def suck(k, t, att):
    st = SUCK + 0.07 * SUCK_ORDER.index(k); dur = 0.42
    if t < st: return att, True
    if t >= st + dur: return att, False
    u = (t - st) / dur; p0 = att.to_translation(); tgt = suck_target(t)
    p = p0.lerp(tgt, ease(u)); p.z += 0.3 * math.sin(math.pi * u)
    s = max(0.05, 1 - u * u)
    return Matrix.Translation(p) @ Matrix.Rotation(10 * u, 4, "Y") @ att.to_quaternion().to_matrix().to_4x4() @ Matrix.Scale(s, 4), True

# ---- 心臓
def heart_world(t):
    """心臓：0秒で胸からポロッ→3回はねて新人の手に。最後にぴょんと出ていく"""
    if t >= TAG_IN:
        tt = t - END
        if tt < -0.15: return root_mat(t) @ HEART_REST, True, 0.0
        t = tt
    if t < CATCH:
        chest = (root_mat(-0.15) @ HEART_REST).to_translation()
        pts = [(-0.15, chest, 0), (0.3, (1.35, -3.1, 0.07), 0.35), (0.58, (1.05, -1.95, 0.07), 0.55), (0.82, (0.72, -0.95, 0.07), 0.45),
               (CATCH, shin_hands(CATCH), 0.2)]
        p, sq = hops(t, pts)
        return Matrix.Translation(p) @ Matrix.Rotation(-0.6 + 5 * t, 4, "X") @ Matrix.Diagonal((1 + 0.3 * sq, 1 + 0.3 * sq, 1 - 0.4 * sq, 1)), True, sq
    LEAVE = BYE + 1.2
    if t < LEAVE:
        p = shin_hands(t); u = ramp(t, RAIN + 0.15, 0.22)
        if DOKI <= t < BYE + 1.0: p = p + V((0, 0, 0.22 * ease((t - DOKI) / 0.25) * (1 - ramp(t, BYE + 0.6, 0.4))))
        return Matrix.Translation(p) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(u * math.pi / 2, 4, "X"), True, 0.0
    h0 = shin_hands(LEAVE)
    pts = [(LEAVE, h0, 0), (LEAVE + 0.35, (0.75, -1.0, 0.07), 0.25), (LEAVE + 0.65, (1.15, -2.6, 0.07), 0.4), (LEAVE + 0.95, (1.45, -4.2, 0.07), 0.35),
           (LEAVE + 1.25, (1.5, -5.9, 0.07), 0.3)]
    if t > LEAVE + 1.25: return Matrix.Identity(4), False, 0.0
    p, sq = hops(t, pts)
    return Matrix.Translation(p) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Diagonal((1 + 0.3 * sq, 1 + 0.3 * sq, 1 - 0.4 * sq, 1)), True, sq

# ---- 新人
def shin_state(t):
    """(位置, 向き, ポーズ, 寝ているか)"""
    if t >= TAG: return S0, NY, "idle", False
    if t < CATCH - 0.15: return S0, NY, "idle", False
    if t < RAIN + 0.15: return S0, NY, "catch", False
    return S0, NY, "catch", True
def shin_fall(t):
    if t < RAIN + 0.15: return 0.0
    return -math.pi / 2 * ease((t - RAIN - 0.15) / 0.22)
def shin_mat(t):
    p, d, pn, lying = shin_state(t); lean = shin_fall(t)
    return Matrix.Translation(p + V((0, 0, 0.12 * ramp(t, RAIN + 0.15, 0.22)))) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z") @ Matrix.Rotation(-lean, 4, "X")
def shin_hands(t):
    return shin_mat(twos(t)) @ V((0, 0.36, 1.22))
def shin_head(t):
    return shin_mat(twos(t)) @ V((0, 0.0, 1.47))

# ---- レイ
def rei_state(t):
    """(位置, 向き, ポーズ)"""
    if t < VS: return REI0, NY, "eat"
    if t < FIGHT: return RF, flat(RF, JF), "idle"
    if t < BAG - 0.35: return RF, flat(RF, JF), "idle"
    if t < FUKURO + 1.3: return RF, flat(RF, JF), "bag"
    if t < HISSATSU: return RF, flat(RF, JF), "scan" if t >= SCAN - 0.4 else "idle"
    if t < KO + 0.2: return RF, flat(RF, JF), "bag"
    if t < SHINYA: return RF, flat(RF, JF) if t < BYE else flat(RF, DOOR), "idle"
    return REI0, NY, "eat"
def rei_mat(t):
    p, d, pn = rei_state(t); return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, "Z")
def rei_head(t): return rei_mat(twos(t)) @ V((0, 0, 1.44))

def bag_world(t):
    """袋の位置（ワールド行列、向きこみ）"""
    tt = twos(t); p, d, pn = rei_state(tt); R = rei_mat(tt)
    if t < FUKURO + 1.3:
        return R @ Matrix.Translation(V((0, 0.42, 0.72))) @ Matrix.Rotation(math.pi, 4, "Z")
    if t < HISSATSU:
        return Matrix.Translation(BAGFLOOR) @ Matrix.Rotation(math.atan2(-(JF - BAGFLOOR).x, (JF - BAGFLOOR).y) + math.pi, 4, "Z")
    if t < KO + 0.2:
        return R @ Matrix.Translation(V((0, 0.42, 0.72))) @ Matrix.Rotation(math.pi, 4, "Z")
    hand = R @ V((0, 0.42, 0.72))
    if t < BYE:
        pts = [(KO + 0.2, hand, 0), (KO + 0.55, BAGKO, 0.25), (KO + 0.85, BAGKO, 0.18)]
        p_, sq = hops(t, pts); return Matrix.Translation(p_) @ Matrix.Rotation(math.pi * 0.85, 4, "Z")
    # ぴょんぴょん帰る
    k = int((t - BYE) / 0.38); u = ((t - BYE) / 0.38) % 1
    a = BAGKO.lerp(DOOR, min(1, k / 5)); b = BAGKO.lerp(DOOR, min(1, (k + 1) / 5)); p_ = a.lerp(b, u); p_.z = 0.28 * math.sin(math.pi * u)
    return Matrix.Translation(p_) @ Matrix.Rotation(math.atan2(-(DOOR - BAGKO).x, (DOOR - BAGKO).y), 4, "Z")
def bag_scale(t):
    if t < SUCK: return 1.0
    if t < KO: return 1.0 + 1.0 * ease((t - SUCK) / (KO - SUCK)) + 0.08 * math.sin(30 * t)
    if t < KO + 0.25: return lerp(2.0, 0.8, ease((t - KO) / 0.25))
    return 1.0 + 0.2 * math.exp(-6 * (t - KO - 0.25)) * math.sin(25 * (t - KO - 0.25))

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def CU(h, d, dist=0.95, side=0.12, up=0.03, lens=30):
    d = V((d.x, d.y, 0)).normalized(); p = V((-d.y, d.x, 0))
    return h + d * dist + p * side + V((0, 0, up)), h + V((0, 0, -0.02)), lens
def CK(t):
    """(カメラ位置, 注視点, 焦点距離, ショット名)"""
    if t < CATCH or t >= TAG:                                          # 心臓がはねてくる／翌日
        if t >= TAG: lens = lerp(17, 70, ramp(t, END - 1.3, 1.25))
        else: lens = lerp(70, 17, ramp(t, 0.1, 0.6)) if t >= 0.1 else 70
        tgt = V((1.45, -4.1, 1.0)).lerp(V((1.0, -2.2, 0.75)), clamp((70 - lens) / 53))
        return V((0.85, 0.95, 0.42)), tgt, lens, "hook"
    if t < VIOL + 0.2: return V((0.62, -1.3, 1.32)), shin_head(t) + V((0, 0, -0.15)), 24, "catch"
    if t < BURST: return V((0.8, -0.72, 1.55)), (root_mat(t) @ V((0, 0, 1.45))), 34, "arigato"
    if t < IRANAI: return V((1.95, 0.95, 1.85)), V((0.35, -0.3, 0.95)), 16, "burst"
    if t < RULE6:
        h = shin_head(t); return h + V((0.04, 0.14, 1.0)), h + V((0, -0.22, 0)), 22, "iranai"
    if t < VS: c = CU(rei_head(t), NY, 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "rule6"
    if t < MACHIGAE: return V((2.05, -1.35, 1.2)), V((0.95, -1.55, 1.05)), 17, "reasm"
    if t < PUNCH:
        h = root_mat(t) @ V((0, 0, 1.6)); return h + V((0.1, 0.75, 0.02)), h, 28, "machigae"
    if t < BAG: return V((3.55, -0.55, 1.35)), V((1.05, -0.6, 1.1)), 16, "punch"
    if t < FUKURO: return V((1.85, -0.35, 1.05)), RF + V((-0.1, -0.2, 0.9)), 20, "bag"
    if t < BOWL: c = CU(rei_head(t), flat(RF, JF), 1.05, 0.15, -0.12, 26); return c[0], c[1] + V((0, 0, -0.12)), c[2], "fukuro"
    if t < SCAN:
        hp = part_world("head", t, PARTS["head"][1], PARTS["head"][2])[0].to_translation()
        return V((hp.x + 0.95, hp.y - 0.25, max(0.22, hp.z + 0.12))), hp, 18, "bowl"
    if t < NEDAN: return V((2.05, 0.55, 1.1)), V((1.1, 0.45, 0.85)), 16, "scan"
    if t < HISSATSU:
        hp = frozen_head(PARTS["head"][2]).to_translation() + V((0, 0, 0.14)); return hp + V((0.85, -0.1, 0.06)), hp + V((0, 0, 0.04)), 26, "nedan"
    if t < SUCK: c = CU(rei_head(t), flat(RF, JF), 1.1, -0.1, -0.45, 22); return c[0], c[1] + V((0, 0, 0.05)), c[2], "hissatsu"
    if t < KO: return V((2.5, -0.6, 1.1)), V((1.1, -0.45, 1.0)), 14, "suck"
    if t < RECEIPT: return V((1.75, -0.4, 0.55)), BAGKO + V((0, 0, 0.25)), 24, "ko"
    if t < KEIHI: return V((2.6, -0.6, 1.35)), RF + V((0, -0.2, 0.9)), 16, "receipt"
    if t < DOUSHIYO: c = CU(rei_head(t), flat(RF, JF), 0.95, 0.1, 0.0, 30); return c[0], c[1], c[2], "keihi"
    if t < DOKI:
        h = shin_head(t); return h + V((0.04, 0.12, 1.05)), h + V((0, -0.3, 0)), 22, "doushiyo"
    if t < BYE:
        h = heart_world(t)[0].to_translation(); return h + V((0.02, 0.12, 0.6)), h, 30, "doki"
    if t < SHINYA: return V((1.7, -0.6, 1.05)), V((1.45, -4.2, 0.55)), 17, "bye"
    c = CU(rei_head(t), NY, 0.95, -0.1, 0.0, 30); return c[0], c[1], c[2], "shinya"

def aim(o, p, look, up=None):
    o.location = p
    if up is None: o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler(); return
    f = (look - p).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
    o.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
TOPDOWN = ("iranai", "doushiyo", "doki")
HITSTOP = [(SCAN, 0.12), (KO, 0.15)]
def remap(t):
    for a, d in HITSTOP:
        if a <= t < a + d: return a
    return t
def shake(t):
    s = 0.0
    for a, g, d in ((BURST, 0.04, 0.4), (SCAN, 0.02, 0.2), (KO, 0.05, 0.4), (RAIN + 0.3, 0.03, 0.3)):
        if a <= t < a + d: s += g * (1 - (t - a) / d)
    return V((s * math.sin(t * 97), 0, s * math.cos(t * 83)))

# ================================================================ 1コマ
def door_open(t):
    tt = t - END if t >= TAG_IN else t
    if -1.6 <= tt < 3.0: return ramp(tt, -1.6, 0.4) * (1 - ramp(tt, 2.6, 0.4))
    if BYE + 0.8 <= t < SHINYA + 0.6: return ramp(t, BYE + 0.8, 0.35) * (1 - ramp(t, SHINYA, 0.5))
    return 0.0
def place(t_in):
    t = remap(t_in); tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t_in)
    aim(cam, cp, look, V((0, 1, 0)) if shot in TOPDOWN else None); cam.data.lens = lens
    for o, p0, d in DOORS: o.location = p0 + V((0.85 * d * door_open(t), 0, 1.15))
    # レイ
    rp, rd, rpose = rei_state(tc)
    for pn, r_ in REI.items():
        on = pn == rpose; show(r_, on)
        if on: face_dir(r_, rp, rd)
    if talking("rei", t): e = "coldtalk" if mouth("rei", t) else "cold"
    elif blink(t, 3): e = "blink"
    else: e = "cold"
    set_face(REI_FACE[rpose], A("face_toki_%s.png" % e))
    BUN.hide_render = rpose != "eat"
    if rpose == "eat":
        BUN.location = rei_mat(tc) @ V((-0.09, 0.2, 1.3)); bs = 0.85 if t > RULE6 + 1.0 else 1.0; BUN.scale = (bs, bs, 0.75 * bs)
    # 新人
    sp, sd, spose, lying = shin_state(tc)
    for pn, r_ in SHIN.items():
        on = pn == spose; show(r_, on)
        if on: r_.matrix_world = shin_mat(tc)
    if DOUSHIYO <= t < TAG: e = "sadtalk" if mouth("shin", t) else "sad"
    elif CATCH <= t < BURST: e = "smiletalk" if mouth("shin", t) else "smile"
    elif BURST <= t < TAG: e = "shock" if mouth("shin", t) else "shockc"
    else: e = "blink" if blink(t, 7) else "base"
    set_face(SHIN_FACE[spose], A("face_yota_%s.png" % e))
    # 人体模型
    R = root_mat(t); JZ.matrix_world = R
    sv = True; sm = R
    if SUCK <= t < TAG_IN:
        sm, sv = suck("stand", t, R)
    STAND.matrix_world = sm; show(STAND, sv)
    for k, (p, rest, wrong) in PARTS.items():
        m, vis = part_world(k, t, rest, wrong)
        p.matrix_world = m; show(p, vis and (t < KO + 0.5 or t >= TAG_IN))
    for i, b in enumerate(BONES):
        k = "bone%d" % i
        if t < BURST: show(b, False); continue
        m, vis = part_world(k, t, TR(0, 0.0, 1.1), TR(0, 0, 1.1))
        if t < BURST + 0.12: vis = False
        b.matrix_world = m; show(b, vis and t < TAG)
    if talking("jinzo", t):
        je = "shocktalk" if BOWL <= t < TAG else ("dizzytalk" if REASM <= t < PUNCH else ("blushtalk" if ARIGATO <= t < BURST else "talk"))
        if not mouth("jinzo", t): je = je.replace("talk", "") or "base"
    else:
        je = "smile" if t < ARIGATO or t >= TAG_IN else ("blush" if t < BURST else ("dizzy" if REASM <= t < PUNCH else ("shock" if t >= SCAN else "smile")))
        if je in ("smile",) and blink(t, 5): je = "blink"
    set_face(JZ_FACE, A("face_jinzo_%s.png" % (je or "base")))
    # 心臓
    hm, hv, sq = heart_world(t)
    pulse = 1.0
    if DOKI <= t < BYE: pulse = 1 + 0.22 * abs(math.sin((t - DOKI) * 9))
    HEART.matrix_world = hm @ Matrix.Scale(1.5 * pulse, 4); show(HEART, hv)
    set_face(HF_M, A("face_heart_%s.png" % ("blush" if DOKI <= t < BYE + 1.2 else "base")))
    # 袋
    bvis = BAG - 0.4 <= t < BYE + 2.0
    BAGO.matrix_world = bag_world(t) @ Matrix.Scale(bag_scale(t), 4); show(BAGO, bvis)
    KNOT.hide_render = not (bvis and t >= KO)
    # スキャナーと光線・値札
    svis = SCAN - 0.4 <= t < HISSATSU
    show(SCN, svis)
    if svis:
        SCN.matrix_world = rei_mat(tc) @ Matrix.Translation(V((-0.1, 0.5, 1.32))) @ Matrix.Rotation(math.radians(-25), 4, "X")
    BEAM.hide_render = not (SCAN - 0.05 <= t < SCAN + 0.45)
    if not BEAM.hide_render:
        a = SCN.matrix_world @ V((0, 0.14, 0)); b = frozen_head(PARTS["head"][2]).to_translation() + V((0, 0, 0.14))
        d = b - a; BEAM.location = (a + b) / 2; BEAM.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); BEAM.scale = (0.006, 0.006, d.length)
    tv = SCAN + 0.1 <= t < HISSATSU
    PTAG.hide_render = not tv
    if tv:
        hp = frozen_head(PARTS["head"][2]).to_translation() + V((0, 0, 0.14))
        s = min(1.0, (t - SCAN - 0.1) / 0.12) * (1 + 0.25 * math.exp(-8 * max(0, t - SCAN - 0.22)) * math.sin(30 * (t - SCAN)))
        if t >= SUCK + 0.3: s *= max(0.0, 1 - (t - SUCK - 0.3) / 0.3)
        PTAG.location = hp + V((0.02, -0.02, 0.27)); PTAG.rotation_euler = (math.pi / 2, 0, math.pi / 2); PTAG.scale = (0.34 * s, 0.2 * s, 1)
    # 脚の軌跡
    for (o, sp_), k in zip(TRAILS, ("legL", "legR")):
        on = PUNCH + 0.05 <= t < BAG_T + 0.3
        o.hide_render = not on
        if on:
            pv, rest, wrong = PARTS[k]
            for i, pt in enumerate(sp_.points):
                tt = max(PUNCH, t - i * 0.025); m, _ = part_world(k, tt, rest, wrong)
                pt.co = (*(m @ V((0, 0, -0.35))), 1); pt.radius = 1.0 - i / 12
    # 丸影
    BLOB_REI.location = (rp.x, rp.y, 0.003)
    BLOB_SHIN.location = (sp.x, sp.y + (0.75 if lying else 0.0), 0.004); BLOB_SHIN.scale = (0.5, 1.15 if lying else 0.5, 1)
    jr = root_mat(t).to_translation(); hgt = jr.z
    BLOB_JZ.location = (jr.x, jr.y, 0.005); s_ = 0.6 * (1 - 0.5 * min(1, hgt / 0.25)); BLOB_JZ.scale = (s_, s_, 1)
    BLOB_JZ.hide_render = not (t < SUCK + 0.6 or t >= TAG_IN)
    bw_ = bag_world(t).to_translation(); BLOB_BAG.location = (bw_.x, bw_.y, 0.006); BLOB_BAG.hide_render = not (bvis and bw_.z < 0.5)
    # ふちの光（ショットの主役の後ろから）
    if STAGE == "light":
        RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
        RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
        fight = FIGHT <= t < RECEIPT
        RIM.data.color = (1.0, 0.4, 0.72) if fight else (1.0, 0.72, 0.45); RIM.data.energy = 220 if fight else 120
    return shot

IMPS = [(BURST, 1.0), (RAIN + 0.3, 0.6), (VS, 0.6), (PUNCH, 0.7), (BAG + 0.2, 0.5), (BOWL + 0.3, 0.5), (SCAN, 1.0), (HISSATSU, 0.6), (SUCK, 0.8), (KO, 1.0), (DOKI, 0.5)]
def spike(t, a, g, d): return g * max(0.0, 1 - (t - a) / d) if t >= a else 0.0
FOCUS = [(BURST, BURST + 0.8), (SCAN, SCAN + 0.6), (HISSATSU, SUCK), (KO, KO + 0.7), (DOKI, DOKI + 0.6), (PUNCH, BAG)]
SPEED = [(BOWL + 0.55, SCAN), (SUCK, KO)]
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
    if TEST:
        print("PROJ t=%.2f shot=%s" % (t, shot))
    tmp = os.path.join(OUT, "%04d_tmp.png" % f)
    sc.render.filepath = tmp
    import time; t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    if not TEST and f + 1 <= N:
        json.dump(meta(f / FPS, shot), open(os.path.join(OUT, "%04d.json" % (f + 1)), "w"))
        nx = os.path.join(OUT, "%04d.png" % (f + 1)); shutil.copy(path, nx + ".cp"); os.replace(nx + ".cp", nx)
    print("frame %s t=%.2f %.1fs" % (path, t, time.time() - t0), flush=True)
