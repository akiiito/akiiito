"""
yt/render_ep4.py ― YouTube 長編 第4話「雨がやむまで、帰らんぞ」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep4.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep4] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep4_shots.py の SHOTS に書く
  ・第3話の render_ep3.py から、客（唐傘・てるてる坊主）と小物・雨の日の店（雨・イートイン・傘立て・傘袋・お忘れ物の傘）を入れかえた
  ・描いた絵の横に <名前>.json（人物の頭の画面上の位置）を書く → 吹き出しの位置合わせに使う
  ・EEVEE はときどき落ちるので、yt/run_stills.sh で「全部そろうまで再開」する
  ショート版のファイル（kb6_store.py・s3_toon.py・anime6.py・blk_hair.py・s3_assets）は読むだけで、書きかえない。
"""
import os, sys, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from ep4_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep4")); os.makedirs(OUT, exist_ok=True)
ONLY = [x for x in arg("--only", "").split(",") if x]
FORCE = "--force" in sys.argv
STAGE = "light"
sc = W.reset(4, res=(int(1920 * RS), int(1080 * RS)))
AN.eevee(sc, SAMPLES)
V = Vector
A = lambda n: os.path.join(ROOT, "s3_assets", n)
AY = lambda n: os.path.join(HERE, "assets", n)

# ================================================================ 店（ショート版と同じ店）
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
    "give": HOLD,                                                                   # 両手で差し出す
    "point": {"R": ((-0.25, 0.16, 1.22), (-0.46, 0.4, 1.26))},                      # 右手で「あちらです」
    "stop": {"L": ((0.3, 0.12, 1.16), (0.52, 0.22, 1.02))},                         # 左手で、となりの肩を止める
    "manual": {"R": ((-0.17, 0.2, 1.08), (-0.07, 0.33, 1.2)), "L": ((0.17, 0.2, 1.08), (0.07, 0.33, 1.2))},   # マニュアルを開く
    "take": {"R": ((-0.2, 0.26, 1.3), (-0.12, 0.58, 1.32))},                        # すっと取り返す
}
REI = {}
for pn in REI_POSES:
    r_, _ = T.girl("rei_" + pn, (0, 0, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, arms=REI_POSES[pn])
    recolor(r_, UNI); H.upgrade(r_, "rei_" + pn, [m for o in r_.children if o.name.startswith("rei_" + pn + "_hair") for m in o.data.materials][0], seed=31)
    REI[pn] = r_
SHIN_POSES = {"idle": None,
              "flail": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))},
              "wallet": {"R": ((-0.2, 0.22, 1.12), (-0.08, 0.38, 1.18)), "L": ((0.2, 0.22, 1.12), (0.08, 0.38, 1.18))},
              "fist": {"R": ((-0.24, 0.16, 1.2), (-0.12, 0.22, 1.4)), "L": ((0.24, 0.16, 1.2), (0.12, 0.22, 1.4))}}
SHIN = {}
for pn, arms in SHIN_POSES.items():
    SHIN[pn] = T.boy("shin_" + pn, (0, 0, 0), hair=(0.42, 0.27, 0.16), face="yota", arms=arms)[0]; recolor(SHIN[pn], UNI)
    for o in SHIN[pn].children:
        if o.name.startswith("shin_" + pn + "_legs"): o.scale = (1.16, 1.16, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.17, radius2=0.155, depth=0.24, location=(0, 0, 0.86), end_fill_type="NOTHING")
    hem = bpy.context.object; hem.name = "shin_" + pn + "_hem"; hem.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    hem.data.materials.append(bpy.data.materials["shin_" + pn + "_blazer"]); hem.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; hem.parent = SHIN[pn]

def mat(name, col, **k): return ST.cmat(name, col, **k)
def cyl(name, r, h, m, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def sph(name, r, m, sc_=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12); o = bpy.context.object; o.name = name
    o.scale = sc_; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def empty(name):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); return e

def shell(name, verts, faces, uvs, m):
    """面に沿った顔（デカール）：頂点・面・UV から1つのメッシュを作る"""
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    o.visible_shadow = False; AN.NO_LINE.add(name); return o
def grid_decal(name, m, f, nu=14, nv=10):
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv; verts.append(tuple(f(u, v))); uvs.append((u, v))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    return shell(name, verts, faces, uvs, m)
def cone_decal(name, m, rb, zb, depth, z0, z1, th, off=0.012, rt=0.025):
    """円すい（rb：すその半径・rt：てっぺんの半径・zb：すその高さ・depth：高さ）の前（+Y）の面にはる。z0〜z1・左右 ±th 度"""
    def f(u, v):
        z = z0 + (z1 - z0) * v; r = rb - (rb - rt) * (z - zb) / depth + off; a = math.radians(-th + 2 * th * u)
        return (r * math.sin(a), r * math.cos(a), z)
    return grid_decal(name, m, f)
def sphere_decal(name, m, r, th, ph):
    def f(u, v):
        a = math.radians(-th + 2 * th * u); b = math.radians(-ph + 2 * ph * v); rr = r + 0.004
        return (rr * math.cos(b) * math.sin(a), rr * math.cos(b) * math.cos(a), rr * math.sin(b))
    return grid_decal(name, m, f)

# ---- 唐傘（からかさ）：置き忘れられて百年たった紙の傘。1つ目・長い舌・1本足（げた）。布に穴があいている
PAPER = mat("kasa_paper", (0.66, 0.22, 0.32)); RIB = mat("kasa_rib", (0.35, 0.2, 0.12)); LEGM = mat("kasa_leg", (1.0, 0.86, 0.76))
GETA = mat("kasa_geta", (0.55, 0.36, 0.2)); HOLEM = mat("kasa_hole", (0.08, 0.05, 0.07)); TAPEM = mat("kasa_tape", (0.92, 0.95, 1.0), gloss=0.8)
def clear_mat(name, col, alpha, m=None):
    """すける素材（傘袋）：うすい光と透明をまぜる。AN.apply が全部の素材を作りかえるので、apply のあとにもう一度よぶ"""
    m = m or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = 0.9
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m
BAGM = clear_mat("kasa_bag", (0.85, 0.93, 1.0), 0.28)
KASA_SHAPES = {"half": (0.44, 0.95, 0.8), "open": (0.8, 1.15, 0.45), "slim": (0.17, 0.72, 1.05)}   # すその半径・すその高さ・高さ
KASA_POSES = {"idle": "half", "hop": "half", "wide": "open", "slim": "slim"}
KASA, KASA_FACE, KASA_TAPE, KASA_BAG = {}, {}, {}, {}
for pn, shp in KASA_POSES.items():
    nm = "kasa_" + pn; root = empty(nm); rb, zb, dp = KASA_SHAPES[shp]
    o = ST.bx(nm + "_geta", (0, 0, 0), (0.12, 0.24, 0.04), GETA, 0.01); o.parent = root; o.location = (0, 0.02, 0.07)
    for yy in (-0.06, 0.1):
        o = ST.bx(nm + "_getaha", (0, 0, 0), (0.1, 0.03, 0.06), GETA); o.parent = root; o.location = (0, yy + 0.02, 0.03)
    o = cyl(nm + "_leg", 0.04, 0.5, LEGM, 12); o.parent = root; o.location = (0, 0, 0.36)
    o = sph(nm + "_foot", 0.05, LEGM, (0.9, 1.6, 0.6)); o.parent = root; o.location = (0, 0.04, 0.11)
    o = cyl(nm + "_handle", 0.022, zb - 0.55, RIB, 10); o.parent = root; o.location = (0, 0, 0.6 + (zb - 0.6) / 2)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=rb, radius2=0.025, depth=dp, end_fill_type="TRIFAN")
    o = bpy.context.object; o.name = nm + "_canopy"; o.data.materials.append(PAPER); o.parent = root; o.location = (0, 0, zb + dp / 2)
    o = cyl(nm + "_knob", 0.035, 0.08, RIB, 10); o.parent = root; o.location = (0, 0, zb + dp + 0.02)
    o = cyl(nm + "_rim", rb * 0.96, 0.02, RIB, 16); o.parent = root; o.location = (0, 0, zb + 0.005)   # 骨の輪
    tapes = []
    for k, (ang, hh) in enumerate(((130, 0.35), (205, 0.55), (250, 0.25), (95, 0.62), (160, 0.75))):   # 穴（横と後ろ）
        z = zb + dp * hh * 0.8; r = rb * (1 - (z - zb) / dp); a = math.radians(ang)
        o = sph(nm + "_hole", 0.045 if shp != "slim" else 0.03, HOLEM, (1, 0.35, 0.8)); o.parent = root
        o.location = (r * math.sin(a) * 0.99, r * math.cos(a) * 0.99, z); o.rotation_euler = (0, 0, -a)
        t = ST.bx(nm + "_tape", (0, 0, 0), (0.13 if shp != "slim" else 0.08, 0.012, 0.07), TAPEM, 0.004); t.parent = root
        t.location = (r * math.sin(a) * 1.02, r * math.cos(a) * 1.02, z); t.rotation_euler = (math.atan2(rb, dp), 0, -a)
        tapes.append(t)
    fm, _ = T.decal_mat(nm + "_facem", AY("face_kasa_base.png"))
    if shp == "half": cone_decal("dec_" + nm, fm, rb, zb, dp, zb + 0.08, zb + 0.56, 62)
    elif shp == "open": cone_decal("dec_" + nm, fm, rb, zb, dp, zb + 0.04, zb + 0.34, 46)
    else: cone_decal("dec_" + nm, fm, rb, zb, dp, zb + 0.12, zb + 0.62, 80)
    bpy.data.objects["dec_" + nm].parent = root
    bag = None
    if shp == "slim":                                                   # 傘袋（細長いビニール）
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.2, depth=1.3); bag = bpy.context.object; bag.name = nm + "_bag"
        bag.data.materials.append(BAGM); bpy.ops.object.shade_smooth(); bag.parent = root; bag.location = (0, 0, 1.1)
        o = ST.bx(nm + "_bagtie", (0, 0, 0), (0.14, 0.14, 0.03), mat("bag_tie", (0.95, 0.85, 0.3))); o.parent = root; o.location = (0, 0, 0.47)
    KASA[pn], KASA_FACE[pn], KASA_TAPE[pn], KASA_BAG[pn] = root, fm, tapes, bag

# ---- てるてる坊主：白い布の頭と、すそ。首に赤いひも。頭の上にひもの輪。ぬれると、灰色っぽく、重くたれる
TERU = {}; TERU_FACE = {}; TERU_STR = {}
CLOTH = mat("teru_cloth", (0.98, 0.98, 0.96)); WETC = mat("teru_wet", (0.72, 0.76, 0.84), gloss=0.6); TIE = mat("teru_tie", (0.9, 0.2, 0.25))
STRM = mat("teru_str", (0.9, 0.9, 0.85))
for pn, wet in (("dry", False), ("wet", True)):
    nm = "teru_" + pn; root = empty(nm); cm = WETC if wet else CLOTH
    o = sph(nm + "_head", 0.13, cm, (1, 1, 0.95)); o.parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.2 if not wet else 0.15, radius2=0.06, depth=0.22 if not wet else 0.3, end_fill_type="NOTHING")
    o = bpy.context.object; o.name = nm + "_skirt"; o.data.materials.append(cm); bpy.ops.object.shade_smooth(); o.parent = root
    o.location = (0, 0, -0.2 if not wet else -0.24); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.012); o = bpy.context.object; o.name = nm + "_tie"
    o.data.materials.append(TIE); o.parent = root; o.location = (0, 0, -0.1)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.007, rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.name = nm + "_loop"
    o.data.materials.append(STRM); o.parent = root; o.location = (0, 0, 0.16)
    s_ = cyl(nm + "_string", 0.005, 1.0, STRM, 6); s_.parent = root; s_.location = (0, 0, 0.69)   # つるす時だけ見せる
    if wet:
        for k in range(5):
            o = sph(nm + "_drop", 0.015, mat("drop_m", (0.6, 0.8, 1.0), gloss=0.9), (1, 1, 1.6)); o.parent = root
            o.location = (0.12 * math.cos(k * 1.3), 0.12 * math.sin(k * 1.3), -0.4 - 0.03 * (k % 2))
    fm, _ = T.decal_mat(nm + "_facem", AY("face_teru_base.png")); dc = sphere_decal("dec_" + nm, fm, 0.13, 55, 35); dc.parent = root
    TERU[pn], TERU_FACE[pn], TERU_STR[pn] = root, fm, s_

# ---- 雨女（あめおんな）：2026-12-15 作り直し。唐傘はショート第28話と被るので、悪役を雨女に変えた（yt/shorts_overlap.md）
#      長いぬれた黒髪・うす青の着物・青白い肌。頭の上に、いつも小さな雨雲（どこへ行っても雨がついてくる）
AME_C = {"blazer": (0.66, 0.75, 0.86), "skirt": (0.28, 0.34, 0.5), "ribbon": (0.42, 0.52, 0.74), "skin": (0.95, 0.93, 0.96)}
AME_POSES = {"idle": None,
             "point": {"R": ((-0.25, 0.16, 1.22), (-0.46, 0.4, 1.26))},
             "wring": {"R": ((-0.24, 0.1, 1.2), (-0.2, 0.12, 0.98)), "L": ((0.24, 0.1, 1.2), (0.18, 0.1, 1.0))},     # 髪をしぼる
             "cross": {"R": ((-0.2, 0.16, 1.12), (0.05, 0.22, 1.16)), "L": ((0.2, 0.16, 1.12), (-0.05, 0.24, 1.12))},  # 腕を組む
             "cry": {"R": ((-0.22, 0.2, 1.3), (-0.06, 0.2, 1.42)), "L": ((0.22, 0.2, 1.3), (0.06, 0.2, 1.42))},        # 顔をおおう
             "give": {"R": ((-0.18, 0.24, 1.2), (-0.1, 0.44, 1.3)), "L": ((0.18, 0.24, 1.2), (0.1, 0.44, 1.3))}}
AME, AME_CLOUD = {}, {}
WETHAIR = mat("ame_wethair", (0.05, 0.05, 0.09), gloss=0.8); CLOUDM = mat("ame_cloud", (0.5, 0.53, 0.62)); STREAK = mat("ame_streak", (0.6, 0.78, 1.0), gloss=0.9)
DRIPM = mat("ame_drip", (0.6, 0.8, 1.0), gloss=0.9)
for pn, arms in AME_POSES.items():
    nm = "ame_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.05, 0.05, 0.09), face="toki", ponytail=False, arms=arms); recolor(r_, AME_C)
    o = sph(nm + "_longhair", 0.135, WETHAIR, (1.0, 0.42, 2.5)); o.parent = r_; o.location = (0, -0.1, 1.15)
    for sd in (-1, 1):
        o = ST.bx(nm + "_strand", (0, 0, 0), (0.05, 0.06, 0.42), WETHAIR, 0.02); o.parent = r_; o.location = (0.155 * sd, 0.0, 1.26)
    for k in range(5):
        o = sph(nm + "_hdrip", 0.016, DRIPM, (1, 1, 1.6)); o.parent = r_; o.location = (-0.14 + 0.07 * k, -0.11, 0.74 - 0.03 * (k % 2))
    cl = []
    for k, (x, z, r) in enumerate(((-0.12, 2.02, 0.12), (0.02, 2.07, 0.15), (0.15, 2.01, 0.11))):
        o = sph(nm + "_cloud", r, CLOUDM, (1.2, 1.0, 0.75)); o.parent = r_; o.location = (x, 0.0, z); cl.append(o)
    for k in range(7):
        o = cyl(nm + "_streak", 0.004, 0.16, STREAK, 6); o.parent = r_; o.location = (-0.18 + 0.06 * k, 0.03 * (k % 3) - 0.03, 1.82 - 0.05 * (k % 2)); cl.append(o)
    AME[pn], AME_CLOUD[pn] = r_, cl

# ---- 小物
VINYL = empty("prop_vinyl")                                          # 開いたビニール傘（後日談）
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.5, radius2=0.02, depth=0.3); o = bpy.context.object; o.name = "prop_vinyl_c"
o.data.materials.append(mat("vinyl_m", (0.88, 0.94, 1.0), gloss=0.9)); o.parent = VINYL; o.location = (0, 0, 0.95)
o = cyl("prop_vinyl_h", 0.012, 0.85, mat("vinyl_h", (0.95, 0.95, 0.95)), 8); o.parent = VINYL; o.location = (0, 0, 0.42)
TAPE = empty("prop_tape")
bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.013); o = bpy.context.object; o.name = "prop_tape_roll"
o.data.materials.append(TAPEM); o.parent = TAPE; o.rotation_euler = (math.pi / 2, 0, 0)
PHONE = ST.bx("prop_phone", (0, 0, 0), (0.07, 0.008, 0.14), mat("phone_m", (0.08, 0.08, 0.1), gloss=0.6), 0.008)     # 雨雲レーダーのスマホ（2026-12-15）
o = ST.bx("prop_phone_scr", (0, 0, 0), (0.06, 0.004, 0.12), ST.emat("phone_scr", (0.6, 0.8, 1.0), 1.2)); o.parent = PHONE; o.location = (0, 0.004, 0)
BAGHAND = ST.bx("prop_baghand", (0, 0, 0), (0.09, 0.01, 0.3), BAGM, 0.004)        # 手に持った傘袋
DROPS = empty("prop_drops")                                           # ずぶぬれの水しずく（頭のまわり）
for k in range(9):
    a = k * 0.7; o = sph("prop_drop", 0.022, mat("drop_m2", (0.55, 0.78, 1.0), gloss=0.9), (1, 1, 1.5)); o.parent = DROPS
    o.location = (0.2 * math.cos(a), 0.12 * math.sin(a) + 0.02, -0.1 - 0.05 * (k % 3))
TISSUE = sph("prop_tissue", 0.04, mat("tissue_m", (0.98, 0.98, 0.98)), (1.2, 1.0, 0.6))
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
COINS = []
for k in range(12):
    o = cyl("prop_coin%d" % k, 0.0115, 0.0035, mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7), 20); COINS.append(o)
MANUAL = empty("prop_manual")                                         # お忘れ物ノート（開いた帳面）
for sx in (-1, 1):
    o = ST.bx("prop_manual_c", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.2, 0.3, 0.6)), 0.002); o.parent = MANUAL; o.location = (0.062 * sx, 0, 0); o.rotation_euler = (0, math.radians(12 * sx), 0)
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
# ---- 店の雨の日のしつらえ：雨・イートイン・傘立て・ビニール傘の売り場・傘袋のスタンド・お忘れ物の傘立て
def rain_sheet():
    rr = __import__("random").Random(4); verts, faces = [], []
    for k in range(900):
        x = rr.uniform(-4.0, 4.0); y = rr.uniform(-9.5, -5.25); z = rr.uniform(0.0, 3.4); L_ = rr.uniform(0.25, 0.5); w = 0.006
        n = len(verts); verts += [(x - w, y, z), (x + w, y, z), (x + w + 0.03, y, z + L_), (x - w + 0.03, y, z + L_)]; faces.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new("rain"); me.from_pydata(verts, [], faces); o = bpy.data.objects.new("rain", me); bpy.context.collection.objects.link(o)
    me.materials.append(ST.emat("rain_m", (0.7, 0.8, 1.0), 1.6)); o.visible_shadow = False; return o
RAIN = rain_sheet()
WOOD = mat("eat_top", (0.78, 0.6, 0.42)); STEEL = mat("eat_leg", (0.45, 0.46, 0.5), gloss=0.5)
o = ST.bx("eatin_top", (3.35, -4.68, 0.92), (1.25, 0.42, 0.04), WOOD, 0.01)
for x in (2.8, 3.9): ST.bx("eatin_leg", (x, -4.7, 0.46), (0.05, 0.3, 0.9), STEEL)
STOOLS = [(3.0, -4.22), (3.38, -4.22), (3.76, -4.22)]
for k, (x, y) in enumerate(STOOLS):
    o = cyl("eatin_seat", 0.16, 0.06, mat("eat_seat", (0.2, 0.5, 0.32)), 20); o.location = (x, y, 0.66)
    o = cyl("eatin_post", 0.03, 0.62, STEEL, 10); o.location = (x, y, 0.32)
STAND = (0.3, -4.6)                                                   # 傘立て（お客様用）：忘れ物の紺の傘が1本
o = cyl("ustand", 0.15, 0.48, mat("ustand_m", (0.55, 0.57, 0.6), gloss=0.4), 20); o.location = (STAND[0], STAND[1], 0.24)
def closed_umb(name, col, loc, tilt=(0, 0)):
    e = empty(name)
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.07, radius2=0.012, depth=0.62); c = bpy.context.object; c.name = name + "_c"
    c.data.materials.append(mat(name + "_m", col)); c.parent = e; c.location = (0, 0, 0.5); c.rotation_euler = (math.pi, 0, 0)
    h = cyl(name + "_h", 0.012, 0.2, mat("umb_handle", (0.3, 0.22, 0.15)), 8); h.parent = e; h.location = (0, 0, 0.9)
    e.location = loc; e.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), 0); return e
FORGOT = closed_umb("forgot_umb", (0.12, 0.16, 0.38), (STAND[0], STAND[1], 0.08), (8, -6))
SALE = (0.25, -3.85)                                                  # ビニール傘の売り場（500円）
o = ST.bx("salebin", (SALE[0], SALE[1], 0.3), (0.36, 0.26, 0.6), mat("salebin_m", (0.95, 0.95, 0.95)), 0.01)
for k in range(5):
    closed_umb("sale_umb%d" % k, (0.88, 0.94, 1.0), (SALE[0] - 0.12 + 0.06 * k, SALE[1] + 0.03 * (k % 2), 0.15), (6 * (k % 3 - 1), 5 * (k - 2)))
o = ST.bx("saletag", (SALE[0], SALE[1] - 0.135, 0.52), (0.26, 0.01, 0.14), mat("saletag_m", (1.0, 0.85, 0.15)), 0.003)
BAGST = (2.55, -4.55)                                                 # 傘袋のスタンド
o = ST.bx("bagstand", (BAGST[0], BAGST[1], 0.5), (0.22, 0.14, 1.0), mat("bagst_m", (0.25, 0.5, 0.75)), 0.01)
o = ST.bx("bagstand_bags", (BAGST[0], BAGST[1] - 0.08, 0.95), (0.16, 0.03, 0.2), BAGM, 0.004)
LOST = (-1.2, 4.3)                                                    # お忘れ物の傘（店の奥の棚）。日付の札がついている
o = ST.bx("lostrack", (LOST[0], LOST[1], 0.08), (1.3, 0.32, 0.12), mat("lostrack_m", (0.5, 0.36, 0.25)), 0.01)
o = ST.bx("lostrail", (LOST[0], LOST[1] + 0.1, 0.95), (1.3, 0.04, 0.04), mat("lostrail_m", (0.5, 0.36, 0.25)), 0.005)
rr4 = __import__("random").Random(9)
for k in range(13):
    col = [(0.12, 0.16, 0.38), (0.88, 0.94, 1.0), (0.85, 0.3, 0.35), (0.2, 0.5, 0.3), (0.95, 0.8, 0.2), (0.4, 0.4, 0.45)][k % 6]
    u = closed_umb("lost_umb%d" % k, col, (LOST[0] - 0.58 + 0.095 * k, LOST[1] + 0.04, 0.1), (rr4.uniform(-6, 2), rr4.uniform(-5, 5)))
    t = ST.bx("losttag%d" % k, (0, 0, 0), (0.05, 0.005, 0.07), mat("losttag_m", (1.0, 1.0, 0.96)), 0.002); t.parent = u; t.location = (0, -0.075, 0.72)
# ---- 次回予告：頭にお皿のある客（河童のシルエット）
TALL = empty("tall")
o = sph("tall_body", 0.32, mat("sil_black", (0.02, 0.02, 0.03)), (1.0, 0.8, 1.5)); o.parent = TALL; o.location = (0, 0, 0.75)
o = sph("tall_head", 0.22, mat("sil_black", (0.02, 0.02, 0.03)), (1, 1, 0.95)); o.parent = TALL; o.location = (0, 0, 1.45)
o = cyl("tall_plate", 0.17, 0.03, mat("sil_plate", (0.35, 0.45, 0.4)), 20); o.parent = TALL; o.location = (0, 0, 1.66)
o = sph("tall_beak", 0.08, mat("sil_black", (0.02, 0.02, 0.03)), (1.2, 1.2, 0.5)); o.parent = TALL; o.location = (0, 0.21, 1.4)
for sd in (-1, 1):
    o = sph("tall_eye", 0.035, mat("sil_eye", (0.9, 0.85, 0.3)), (1, 0.4, 1)); o.parent = TALL; o.location = (0.08 * sd, 0.2, 1.5)

PROPS = [o for o in bpy.data.objects if o.name.startswith("prop_")]
for o in PROPS:
    if o.type == "MESH": o.visible_shadow = False

# ================================================================ ライト（第23話と同じ組み方）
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
GLOW = light("POINT", "glow", (0, 0, 1), 0, (0.55, 0.4, 0.8), LIGHT_RIG); GLOW.data.use_shadow = False; GLOW.data.shadow_soft_size = 0.4
KEY = light("SUN", "keysun", (0, 0, 6), 2.2, (0.92, 0.96, 1.0), LIGHT_RIG, rot=(math.radians(32), 0, math.radians(90))); KEY.data.angle = math.radians(0.6)
RIM = light("SPOT", "rim", (0, 0, 3), 0, (1.0, 0.7, 0.45), LIGHT_RIG); RIM.data.spot_size = 1.0; RIM.data.spot_blend = 0.5; RIM.data.use_shadow = False
for o in SHADE_RIG: o.hide_render = True
BG.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1); BG.inputs["Strength"].default_value = 1.0

def blob(name, r):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.scale = (r, r, 1)
    m, _ = T.decal_mat(name + "_m", A("kb6_blob.png")); AN.set_spec(m, flat=True); o.data.materials.append(m); o.visible_shadow = False
    AN.NO_LINE.add(name); AN.DYN_SCALE.add(name); return o
BLOBS = {k: blob("blob_" + k, {"kasa": 0.4, "teru": 0.18}.get(k, 0.45)) for k in ("rei", "shin", "kasa", "teru", "ame")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "kasa_", "teru_", "ame_", "tall", "dec_", "lost_", "sale_", "forgot")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "dec_", "rain", "kasa_bag", "prop_baghand", "prop_vinyl_c"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("kasa_", "teru_")): return 0.006
    if n.startswith("ame_"): return 0.0045 if "_cloud" in n or "_streak" not in n else 0.0
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
clear_mat("kasa_bag", (0.85, 0.93, 1.0), 0.28, BAGM)
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
AME_FACE = {pn: bpy.data.materials["ame_%s_facemat" % pn] for pn in AME}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()

HEAD_Z = {"rei": 1.44, "shin": 1.57, "ame": 1.44, "kasa": 1.25, "teru": 0.0, "tall": 1.44}   # モデルの中での頭の高さ
def vec2(p): return V((p[0], p[1], 0))
def char_M(who, c):
    p = vec2(c["p"]); lk = c.get("look", (p.x, p.y - 1))
    if isinstance(lk, str): lk = STATE[lk]["p"]
    d = vec2(lk) - p; d = d.normalized() if d.length > 1e-4 else V((0, -1, 0))
    if "turn" in c: d = Matrix.Rotation(math.radians(c["turn"]), 3, "Z") @ d
    z = c.get("z", 0.0); s_ = c.get("scale", 1.0)
    bow = math.radians(c.get("bow", 0.0)); hip = 0.95 * s_
    M = Matrix.Translation(p + V((0, 0, z))) @ rot_to(d) @ Matrix.Translation(V((0, 0, hip))) @ Matrix.Rotation(-bow, 4, "X") @ Matrix.Translation(V((0, 0, -hip)))
    if c.get("tilt"): M = M @ Matrix.Translation(V((0, 0, hip))) @ Matrix.Rotation(math.radians(c["tilt"]), 4, "Y") @ Matrix.Translation(V((0, 0, -hip)))
    return M @ Matrix.Diagonal(V((s_, s_, s_, 1)))
def head_world(who):
    c = STATE.get(who)
    if not c: return None
    M = char_M(who, c)
    hz = {"half": 1.27, "open": 1.34, "slim": 1.09}[KASA_POSES[c.get("pose", "idle")]] if who == "kasa" else HEAD_Z[who]
    return M @ V((0, 0, hz))

STATE = {}
def stage(sp):
    global STATE
    STATE = sp.get("chars", {})
    for o, p0, d in DOORS: o.location = p0 + V((0, 0, 1.15))
    # レイ
    c = STATE.get("rei")
    for pn, r_ in REI.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on: r_.matrix_world = char_M("rei", c); set_face(REI_FACE[pn], A("face_toki_%s.png" % c.get("face", "cold")))
    c = STATE.get("shin")
    for pn, r_ in SHIN.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on: r_.matrix_world = char_M("shin", c); set_face(SHIN_FACE[pn], A("face_yota_%s.png" % c.get("face", "base")))
    c = STATE.get("kasa")
    for pn, r_ in KASA.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            r_.matrix_world = char_M("kasa", c); set_face(KASA_FACE[pn], AY("face_kasa_%s.png" % c.get("face", "base")))
            for t in KASA_TAPE[pn]: t.hide_render = not c.get("tape", False)
            if KASA_BAG[pn] is not None:
                for o in [KASA_BAG[pn]] + [x for x in objs(r_) if x.name.startswith("kasa_%s_bagtie" % pn)]: o.hide_render = not c.get("bag", False)
    c = STATE.get("ame")
    for pn, r_ in AME.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            r_.matrix_world = char_M("ame", c); set_face(AME_FACE[pn], AY("face_ame_%s.png" % c.get("face", "base")))
            for o in AME_CLOUD[pn]: o.hide_render = not c.get("cloud", True)
    c = STATE.get("teru")
    for pn, r_ in TERU.items():
        on = c is not None and c.get("pose", "dry") == pn; show(r_, on)
        if on:
            c.setdefault("z", 1.2)
            r_.matrix_world = char_M("teru", c); set_face(TERU_FACE[pn], AY("face_teru_%s.png" % c.get("face", "base")))
            TERU_STR[pn].hide_render = not c.get("hang", False)
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.33, 1.23)), "give": V((0, 0.5, 1.3)), "book": V((0, 0.36, 1.24)),
                   "under": V((0, 0.12, -0.42)), "head": V((0, 0.0, 1.66)), "bag": V((-0.2, 0.42, 1.08))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    place_prop(VINYL, pr.get("vinyl"))
    place_prop(TAPE, pr.get("tape"))
    place_prop(BAGHAND, pr.get("baghand"))
    place_prop(PHONE, pr.get("phone"))
    place_prop(TISSUE, pr.get("tissue"))
    place_prop(DROPS, pr.get("drops"))
    place_prop(TRAY, pr.get("tray"))
    place_prop(MANUAL, pr.get("manual"), -50)
    cn = pr.get("coins")
    for k, o in enumerate(COINS):
        o.hide_render = cn is None
        if cn is not None: o.location = (cn[0] + 0.03 * (k // 4 - 1), cn[1], cn[2] + 0.004 * (k % 4) + 0.002)
    c = STATE.get("tall")
    show(TALL, c is not None)
    if c: TALL.matrix_world = char_M("tall", c)
    # 丸影
    for k, o in BLOBS.items():
        cc = STATE.get(k); o.hide_render = cc is None or cc.get("z", 0) < -0.05
        if cc: o.location = (cc["p"][0], cc["p"][1], 0.003)
    # カメラ
    cm = sp["cam"]
    if cm[0] == "cu":                                     # ("cu", 人, 向き(人→カメラの方向の目標), 距離, 横, 上, レンズ, 注視点の上下)
        _, who, tgt, dist, side, up, lens = cm[:7]; dz = cm[7] if len(cm) > 7 else 0.0
        h = head_world(who)
        t_ = STATE[tgt]["p"] if isinstance(tgt, str) else tgt
        d = vec2(t_) - V((h.x, h.y, 0)); d = d.normalized(); pp = V((-d.y, d.x, 0))
        cp = h + d * dist + pp * side + V((0, 0, up)); look = h + V((0, 0, -0.03 + 0.3 * dz ))   # 横長なので、頭を切らないよう下げすぎない（透明人間は帽子の分）
        if len(cm) > 8: look = look + pp * cm[8]
    else:
        _, cp, look, lens = cm; cp, look = V(cp), V(look)
    aim(cam, cp, look); cam.data.lens = lens
    # 明かり
    mode = sp.get("light", "normal")
    lv = {"normal": 1.0, "dim": 0.35, "curse": 0.3, "dark": 0.08, "night": 0.6, "uv": 0.2}[mode]
    for o in CEIL: o.data.energy = 70 * lv
    for nd in TUBE_EM: nd.inputs[1].default_value = 3.0 * max(0.05, lv)
    HOT.data.energy = 40 * max(lv, 0.3)
    bk = "ame" if STATE.get("ame") else "kasa"; bc = STATE.get(bk)
    if bc and mode in ("curse", "dark", "dim", "uv"):
        GLOW.location = char_M(bk, bc) @ V((0, 0.6, 1.3))
        GLOW.data.color = (0.55, 0.42, 0.75); GLOW.data.energy = {"curse": 260, "dark": 200}.get(mode, 60)
    else: GLOW.data.energy = 0
    BG.inputs["Strength"].default_value = {"dark": 0.3, "curse": 0.5}.get(mode, 1.0)
    RIM.location = look + (look - cp).normalized() * 1.6 + V((0, 0, 0.9))
    RIM.rotation_euler = (look - RIM.location).to_track_quat("-Z", "Y").to_euler()
    RIM.data.color = (0.7, 0.55, 1.0) if mode in ("curse", "dark", "uv") else (1.0, 0.8, 0.6)
    RIM.data.energy = 160 * (0.6 if mode in ("curse", "dark") else 1.0)
    KEY.data.energy = 2.2 * {"dim": 0.5, "curse": 0.35, "dark": 0.15}.get(mode, 1.0)
    KEY.data.color = (0.8, 0.7, 1.0) if mode in ("curse", "uv") else (0.92, 0.96, 1.0)
    dv = look - cp; dv.z = 0; dv = dv.normalized() if dv.length > 1e-4 else V((0, 1, 0))
    dv = Matrix.Rotation(math.radians(30), 3, "Z") @ dv
    KEY.rotation_euler = (dv * 0.85 + V((0, 0, -0.5))).to_track_quat("-Z", "Y").to_euler()

def meta(sp):
    out = {"chars": {}, "imp": 0.0, "focus": False, "speed": False}
    bpy.context.view_layer.update()
    for who in ("rei", "shin", "kasa", "ame", "teru", "tall"):
        h = head_world(who)
        if h is None: continue
        v = world_to_camera_view(sc, cam, h)
        out["chars"][who] = {"x": round(v.x, 4), "y": round(1 - v.y, 4), "z": round(v.z, 3)}
    return out

names = ONLY or list(SHOTS)
for nm in names:
    path = os.path.join(OUT, nm + ".png")
    if os.path.exists(path) and not FORCE: continue
    sp = SHOTS[nm]
    stage(sp)
    json.dump(meta(sp), open(os.path.join(OUT, nm + ".json"), "w"))
    tmp = os.path.join(OUT, nm + "_tmp.png")
    sc.render.filepath = tmp
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    print("still %s %.1fs" % (nm, time.time() - t0), flush=True)
print("ALL_STILLS_DONE")
