"""
yt/render_ep10.py ― YouTube 長編 第10話「からあげ、ぜんぶ、よこせ！」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep10.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep10] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep10_shots.py の SHOTS に書く
  ・第6話の render_ep6.py（作り直し版）から、客（川獺）を二口女に入れかえた。一つ目小僧（第3・6話）はそのまま
  ・うしろの口は、後ろ頭にはる絵（back_futa_*.png）。futa の back= で表情、tendril=True で髪がのびる、tied=True でヘアゴム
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
from ep10_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep10")); os.makedirs(OUT, exist_ok=True)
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

def clear_mat(name, col, alpha, m=None):
    m = m or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = 0.9
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    return m

def shell(name, verts, faces, uvs, m):
    """面に沿った絵（デカール）：頂点・面・UV から1つのメッシュを作る"""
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
def back_decal(name, m, r, zc, th, ph):
    """後ろ頭（-Y）にはる。後ろから見て、絵の右が見る人の右になるように x を反転"""
    def f(u, v):
        a = math.radians(-th + 2 * th * u); b = math.radians(-ph + 2 * ph * v)
        return (r * math.cos(b) * math.sin(a), -r * math.cos(b) * math.cos(a), zc + r * math.sin(b))
    return grid_decal(name, m, f)
def limb(name, a, b, r, m):
    a, b = V(a), V(b); d = b - a
    o = cyl(name, r, d.length, m, 10); o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o

# ---- 二口女（ふたくちおんな）：いそがしい会社員。灰色のスーツ・長い黒髪。後ろ頭に、もうひとつの大きな口（うしろの口＝ずっとがまんしてきた空腹）
#      tendril：髪がのびて、物をつかむ（うしろの口に運ぶ）　tied：ヘアゴムで髪をまとめると、うしろの口がふさがる
FC = {"blazer": (0.33, 0.34, 0.4), "skirt": (0.22, 0.23, 0.3), "shirt": (0.96, 0.96, 0.97), "ribbon": (0.55, 0.22, 0.28), "skin": (1.0, 0.9, 0.85)}
FUTA_POSES = {"idle": None,
              "point": {"R": ((-0.22, 0.24, 1.2), (-0.18, 0.52, 1.3))},
              "hold": {"R": ((-0.16, 0.24, 1.1), (-0.04, 0.36, 1.16)), "L": ((0.16, 0.24, 1.1), (0.04, 0.36, 1.16))},
              "cry": {"R": ((-0.2, 0.2, 1.3), (-0.07, 0.17, 1.55)), "L": ((0.2, 0.2, 1.3), (0.07, 0.17, 1.55))},
              "eat": {"R": ((-0.18, 0.24, 1.22), (-0.04, 0.24, 1.4)), "L": ((0.16, 0.24, 1.1), (0.04, 0.36, 1.12))},      # おにぎりを口へ
              "stop": {"R": ((-0.24, 0.08, 1.38), (-0.16, -0.06, 1.5)), "L": ((0.24, 0.08, 1.38), (0.16, -0.06, 1.5))}}    # 後ろ頭を両手でおさえる
FUTA, FUTA_BACK, FUTA_TEND, FUTA_TIE = {}, {}, {}, {}
HAIRF = mat("futa_hair", (0.06, 0.05, 0.08), gloss=0.5); TIEM = mat("futa_tie", (0.85, 0.2, 0.3), gloss=0.5)
for pn, arms in FUTA_POSES.items():
    nm = "futa_" + pn
    r_, _ = T.girl(nm, (0, 0, 0), hair=(0.06, 0.05, 0.08), face="toki", ponytail=False, arms=arms); recolor(r_, FC, hair_gloss=False)
    o = sph(nm + "_longhair", 0.13, HAIRF, (1.15, 0.45, 2.1)); o.parent = r_; o.location = (0, -0.1, 1.08)      # 背中にたれる長い髪（口より下）
    bm, _ = T.decal_mat(nm + "_backm", AY("back_futa_grin.png")); dc = back_decal("dec_" + nm, bm, 0.175, 1.47, 52, 36); dc.parent = r_
    tend = []
    pts = [V((0.0, -0.16, 1.42)), V((0.12, -0.14, 1.6)), V((0.26, 0.0, 1.62)), V((0.38, 0.2, 1.48)), V((0.45, 0.4, 1.3)), V((0.5, 0.58, 1.15))]   # 右（+x）のホットケースへ
    for k in range(len(pts) - 1):
        t = limb(nm + "_tendril", pts[k], pts[k + 1], 0.03 - 0.004 * k, HAIRF); t.parent = r_; tend.append(t)
    o = sph(nm + "_tendrilend", 0.04, HAIRF, (1.2, 1.2, 0.8)); o.parent = r_; o.location = pts[-1]; tend.append(o)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.014); t = bpy.context.object; t.name = nm + "_tie"
    t.data.materials.append(TIEM); t.parent = r_; t.location = (0, -0.16, 1.36); t.rotation_euler = (math.radians(70), 0, 0)
    FUTA[pn], FUTA_BACK[pn], FUTA_TEND[pn], FUTA_TIE[pn] = r_, bm, tend, t
# ---- 一つ目小僧（第3話の再登場）：小さい・つるつるの頭・紺の着物・顔のまん中に大きな目がひとつ（2026-12-15：子だぬきから変えた）
KC = {"blazer": (0.24, 0.32, 0.6), "pants": (0.2, 0.26, 0.48), "shirt": (0.98, 0.97, 0.92), "skin": (1.0, 0.88, 0.78)}
KOZO_POSES = {"idle": None,
             "hold": {"R": ((-0.16, 0.2, 1.1), (-0.04, 0.3, 1.2)), "L": ((0.16, 0.2, 1.1), (0.04, 0.3, 1.2))},
             "cry": {"R": ((-0.2, 0.2, 1.3), (-0.07, 0.17, 1.55)), "L": ((0.2, 0.2, 1.3), (0.07, 0.17, 1.55))},
             "happy": {"R": ((-0.3, 0.08, 1.42), (-0.38, 0.12, 1.72)), "L": ((0.3, 0.08, 1.42), (0.38, 0.12, 1.72))}}
KOZO = {}
SASH = mat("kozo_obi", (0.85, 0.75, 0.35))
for pn, arms in KOZO_POSES.items():
    nm = "kozo_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(1.0, 0.88, 0.78), face="yota", arms=arms)[0]; recolor(r_, KC, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_hair", nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name   # つるつるの頭
    o = cyl(nm + "_obi", 0.16, 0.06, SASH, 24); o.parent = r_; o.location = (0, 0.0, 1.0); o.scale = (1.0, 0.75, 1.0)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.24, radius2=0.155, depth=0.75, location=(0, 0, 0.6), end_fill_type="NOTHING")   # 着物のすそ（足をかくす）
    o = bpy.context.object; o.name = nm + "_kimono"; o.scale = (1.0, 0.8, 1.0); bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[nm + "_blazer"]); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.006; o.parent = r_
    KOZO[pn] = r_
# ---- 小物：焼き魚弁当（ふた・魚・ごはん）・半分食べた弁当・はかり・返品の伝票の束・いなり寿司・お箸・小皿・お金
def bento(name, half=False):
    e = empty(name)
    o = ST.bx(name + "_box", (0, 0, 0), (0.24, 0.17, 0.04), mat("bento_box", (0.15, 0.15, 0.17)), 0.006); o.parent = e; o.location = (0, 0, 0.02)
    o = ST.bx(name + "_rice", (0, 0, 0), (0.1 if not half else 0.05, 0.15, 0.02), mat("bento_rice", (0.98, 0.98, 0.95))); o.parent = e; o.location = (-0.055 if not half else -0.08, 0, 0.042)
    f = sph(name + "_fish", 0.04, mat("bento_fish", (0.85, 0.55, 0.3)), (1.3 if not half else 0.65, 0.7, 0.35)); f.parent = e; f.location = (0.06 if not half else 0.03, 0.02, 0.045)
    if half:
        b = ST.bx(name + "_bones", (0, 0, 0), (0.08, 0.006, 0.006), mat("bento_bone", (0.95, 0.93, 0.88))); b.parent = e; b.location = (0.08, -0.02, 0.046)
    return e
BENTO = bento("prop_bento"); HALF = bento("prop_half", True)
SCALE = empty("prop_scale")                                              # はかり（デジタル表示）
o = ST.bx("prop_scale_body", (0, 0, 0), (0.26, 0.22, 0.05), mat("scale_m", (0.85, 0.86, 0.88), gloss=0.4), 0.01); o.parent = SCALE; o.location = (0, 0, 0.025)
o = ST.bx("prop_scale_plate", (0, 0, 0), (0.24, 0.18, 0.01), mat("scale_pl", (0.75, 0.76, 0.8), gloss=0.7), 0.004); o.parent = SCALE; o.location = (0, 0.01, 0.055)
o = ST.bx("prop_scale_disp", (0, 0, 0), (0.12, 0.012, 0.035), ST.emat("scale_disp", (0.4, 1.0, 0.6), 2.0), 0.002); o.parent = SCALE; o.location = (0, -0.112, 0.03)
SLIPS = empty("prop_slips")                                              # 返品の伝票の束
for k in range(14):
    o = ST.bx("prop_slip", (0, 0, 0), (0.1, 0.15, 0.003), mat("slip_m", (1.0, 0.97, 0.9) if k % 2 else (1.0, 0.9, 0.9))); o.parent = SLIPS
    o.location = (0.004 * math.sin(k), 0.003 * math.cos(k * 1.7), 0.0035 * k); o.rotation_euler = (0, 0, math.radians(5 * math.sin(k * 2.3)))
def inari(name):
    e = empty(name)
    o = sph(name + "_body", 0.045, mat("inari_m", (0.72, 0.45, 0.18), gloss=0.3), (1.3, 0.8, 0.7)); o.parent = e; o.location = (0, 0, 0.03)
    return e
INARI = inari("prop_inari"); INARIH = empty("prop_inarih")                # 半分かじられたいなり寿司
o = sph("prop_inarih_body", 0.045, mat("inari_m", (0.72, 0.45, 0.18), gloss=0.3), (0.65, 0.8, 0.7)); o.parent = INARIH; o.location = (0.03, 0, 0.03)
HASHI = empty("prop_hashi")                                              # お箸２膳
for k in range(4):
    o = cyl("prop_hashi_s", 0.004, 0.2, mat("hashi_m", (0.9, 0.82, 0.62)), 6); o.parent = HASHI
    o.rotation_euler = (0, math.pi / 2, 0); o.location = (0, -0.03 + 0.02 * k + (0.02 if k > 1 else 0), 0.005)
PLATE = cyl("prop_plate", 0.07, 0.012, mat("plate_m", (0.97, 0.97, 0.95), gloss=0.5), 24)    # 小皿
CUP = empty("prop_cup")                                                  # お茶（紙コップ）
o = cyl("prop_cup_b", 0.035, 0.09, mat("cup_m", (0.98, 0.96, 0.92)), 16); o.parent = CUP; o.location = (0, 0, 0.045)
o = cyl("prop_cup_t", 0.032, 0.005, mat("tea_m", (0.55, 0.7, 0.3)), 16); o.parent = CUP; o.location = (0, 0, 0.085)
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
COINS = []
for k in range(12):
    o = cyl("prop_coin%d" % k, 0.0115, 0.0035, mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7), 20); COINS.append(o)
ONI = empty("prop_oni")                                                    # おにぎり（三角・のり）
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.055, radius2=0.012, depth=0.035); o = bpy.context.object; o.name = "prop_oni_rice"
o.data.materials.append(mat("oni_rice", (0.98, 0.98, 0.96))); o.parent = ONI; o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0, 0.05)
o = ST.bx("prop_oni_nori", (0, 0, 0), (0.04, 0.04, 0.03), mat("oni_nori", (0.1, 0.14, 0.1))); o.parent = ONI; o.location = (0, 0, 0.022)
ONI2 = ONI.copy(); bpy.context.collection.objects.link(ONI2); ONI2.name = "prop_oni2"
for ch in ONI.children:
    c2 = ch.copy(); bpy.context.collection.objects.link(c2); c2.parent = ONI2; c2.name = ch.name + "_b"
KARA = empty("prop_kara")                                                  # からあげ（紙のカップ）
o = cyl("prop_kara_cup", 0.045, 0.07, mat("kara_cup", (0.95, 0.85, 0.35)), 16); o.parent = KARA; o.location = (0, 0, 0.035)
for k in range(5):
    o = sph("prop_kara_ball", 0.022, mat("kara_m", (0.72, 0.42, 0.15), gloss=0.3), (1, 1, 0.85)); o.parent = KARA; o.location = (0.02 * math.cos(k * 1.3), 0.02 * math.sin(k * 1.3), 0.075 + 0.01 * (k % 2))
SOUP = empty("prop_soup")                                                  # みそ汁（カップ・湯気）
o = cyl("prop_soup_cup", 0.045, 0.07, mat("soup_cup", (0.75, 0.2, 0.15)), 16); o.parent = SOUP; o.location = (0, 0, 0.035)
o = cyl("prop_soup_top", 0.042, 0.004, mat("soup_m", (0.75, 0.55, 0.3)), 16); o.parent = SOUP; o.location = (0, 0, 0.068)
TIEP = empty("prop_tie")                                                   # 売り物のヘアゴム
bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.008); o = bpy.context.object; o.name = "prop_tie_ring"; o.data.materials.append(TIEM); o.parent = TIEP
MANUAL = empty("prop_manual")
for sx in (-1, 1):
    o = ST.bx("prop_manual_c", (0, 0, 0), (0.12, 0.17, 0.012), mat("manual_cov", (0.16, 0.5, 0.3)), 0.002); o.parent = MANUAL; o.location = (0.062 * sx, 0, 0); o.rotation_euler = (0, math.radians(12 * sx), 0)
    o = ST.bx("prop_manual_pg", (0, 0, 0), (0.11, 0.16, 0.006), mat("manual_pg", (0.98, 0.97, 0.92))); o.parent = MANUAL; o.location = (0.06 * sx, 0, 0.009); o.rotation_euler = (0, math.radians(12 * sx), 0)
SCRATCH = empty("prop_scratch")                                          # カウンターのひっかき傷（３本）
for k in range(3):
    o = ST.bx("prop_scratch_l", (0, 0, 0), (0.012, 0.22, 0.002), mat("scratch_m", (0.4, 0.25, 0.15))); o.parent = SCRATCH; o.location = (0.035 * (k - 1), 0, 0); o.rotation_euler = (0, 0, math.radians(12))
CLOCK = empty("wallclock")
o = cyl("wallclock_face", 0.2, 0.03, mat("clock_face", (0.98, 0.98, 0.96)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0)
o = cyl("wallclock_rim", 0.215, 0.025, mat("clock_rim", (0.2, 0.2, 0.22)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0.008, 0)
o = ST.bx("wallclock_h", (0, 0, 0), (0.025, 0.01, 0.11), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0.035, -0.025, 0.03); o.rotation_euler = (0, math.radians(60), 0)
o = ST.bx("wallclock_m", (0, 0, 0), (0.018, 0.01, 0.16), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0, -0.03, 0.075)
CLOCK.location = (-0.9, 4.42, 2.1)
# ---- 次回予告：両手が鎌の、小さなイタチ。まわりに風のうず（鎌鼬のシルエット。ショートでは未使用）
TALL = empty("tall"); SIL = mat("sil_black", (0.02, 0.02, 0.03))
o = sph("tall_body", 0.22, SIL, (0.8, 0.75, 1.3)); o.parent = TALL; o.location = (0, 0, 0.55)
o = sph("tall_head", 0.16, SIL, (1, 1.1, 0.95)); o.parent = TALL; o.location = (0, 0.05, 0.98)
for sd in (-1, 1):
    o = sph("tall_ear", 0.05, SIL, (1, 0.5, 1)); o.parent = TALL; o.location = (0.11 * sd, 0, 1.12)
    o = sph("tall_eye", 0.025, mat("sil_eye", (0.95, 0.9, 0.6)), (1.3, 0.4, 0.8)); o.parent = TALL; o.location = (0.06 * sd, 0.19, 1.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.018, major_segments=24); t = bpy.context.object; t.name = "tall_sickle"
    t.data.materials.append(SIL); t.parent = TALL; t.location = (0.28 * sd, 0.1, 0.75); t.rotation_euler = (0, math.radians(90), 0); t.scale = (1, 1, 0.5)
for k in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.45 + 0.12 * k, minor_radius=0.01, major_segments=40); t = bpy.context.object; t.name = "tall_eyewind"
    t.data.materials.append(mat("sil_wind", (0.55, 0.65, 0.75))); t.parent = TALL; t.location = (0, 0, 0.35 + 0.3 * k); t.rotation_euler = (math.radians(8 * (k - 1)), 0, 0)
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
BLOBS = {k: blob("blob_" + k, {"kozo": 0.3}.get(k, 0.45)) for k in ("rei", "shin", "futa", "kozo")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "futa_", "kozo_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "prop_hashi", "prop_scratch"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith("futa_"): return 0.0045
    if n.startswith("kozo_"): return 0.006
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
FUTA_FACE = {pn: bpy.data.materials["futa_%s_facemat" % pn] for pn in FUTA}
KOZO_FACE = {pn: bpy.data.materials["kozo_%s_facemat" % pn] for pn in KOZO}
def face_node(m): return [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
def set_face(m, path):
    try: face_node(m).image = bpy.data.images.load(path, check_existing=True)
    except IndexError: pass
REI_FACE = {pn: bpy.data.materials["rei_%s_facemat" % pn] for pn in REI}
SHIN_FACE = {pn: bpy.data.materials["shin_%s_facemat" % pn] for pn in SHIN}
TUBE_EM = [n for n in bpy.data.materials["tube6"].node_tree.nodes if n.type == "EMISSION"]

# ================================================================ カメラ
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 200
def aim(o, p, look):
    o.location = p; o.rotation_euler = (look - p).to_track_quat("-Z", "Y").to_euler()

HEAD_Z = {"rei": 1.44, "shin": 1.57, "futa": 1.44, "kozo": 1.57, "tall": 0.95}   # モデルの中での頭の高さ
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
    hz = HEAD_Z[who]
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
    for key, RIG, FACE, fname in (("futa", FUTA, FUTA_FACE, "futa"), ("kozo", KOZO, KOZO_FACE, "kozo")):
        c = STATE.get(key)
        for pn, r_ in RIG.items():
            on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
            if on:
                if key == "kozo": c.setdefault("scale", 0.74)
                r_.matrix_world = char_M(key, c); set_face(FACE[pn], AY("face_%s_%s.png" % (fname, c.get("face", "base"))))
                if key == "futa":                                  # うしろの口の絵・のびる髪・ヘアゴム
                    tied = c.get("tied", False)
                    set_face(FUTA_BACK[pn], AY("back_futa_%s.png" % c.get("back", "tied" if tied else "grin")))
                    for o in FUTA_TEND[pn]: o.hide_render = not c.get("tendril", False)
                    FUTA_TIE[pn].hide_render = not tied
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.36, 1.18)), "give": V((0, 0.5, 1.3)), "book": V((0, 0.36, 1.24)),
                   "slam": V((-0.12, 0.5, 0.99)), "thold": V((0, 0.33, 1.23)),
                   "mouth": V((-0.04, 0.26, 1.4)), "tend": V((0.5, 0.6, 1.12))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    for o, key in ((BENTO, "bento"), (HALF, "half"), (SCALE, "scale"), (SLIPS, "slips"), (INARI, "inari"), (INARIH, "inarih"), (HASHI, "hashi"),
                   (PLATE, "plate"), (TRAY, "tray"), (SCRATCH, "scratch"), (CUP, "cup"), (ONI, "oni"), (ONI2, "oni2"), (KARA, "kara"), (SOUP, "soup"), (TIEP, "tie")):
        place_prop(o, pr.get(key))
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
    bc = STATE.get("futa")
    if bc and mode in ("curse", "dark", "dim", "uv"):
        GLOW.location = char_M("futa", bc) @ V((0, 0.4, 1.3))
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
    for who in ("rei", "shin", "futa", "kozo", "tall"):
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
