"""
yt/render_ep9.py ― YouTube 長編 第9話「この店、暗すぎる！」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep9.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep9] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep9_shots.py の SHOTS に書く
  ・第7話の render_ep7.py から、客（小豆洗い）を提灯お化けに入れかえた。透明人間（第1・7話）はそのまま。顔は第4話の「面にはる絵」の作り方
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
from ep9_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep9")); os.makedirs(OUT, exist_ok=True)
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
    "ext": {"R": ((-0.2, 0.2, 1.0), (-0.08, 0.34, 0.92)), "L": ((0.2, 0.22, 1.12), (0.06, 0.36, 1.22))},   # 消火器を、胸の前で持つ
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
def ellip_decal(name, m, r, kz, zc, th, ph):
    """たて長の球（半径 r・たての倍率 kz・中心の高さ zc）の前（+Y）にはる。左右 ±th 度・上下 ±ph 度"""
    def f(u, v):
        a = math.radians(-th + 2 * th * u); b = math.radians(-ph + 2 * ph * v); rr = r + 0.006
        return (rr * math.cos(b) * math.sin(a), rr * math.cos(b) * math.cos(a), zc + kz * rr * math.sin(b))
    return grid_decal(name, m, f)
def limb(name, a, b, r, m):
    a, b = V(a), V(b); d = b - a
    o = cyl(name, r, d.length, m, 10); o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o

# ---- 提灯お化け（ちょうちんおばけ）：古い紙の提灯。ひとつ目・横に裂けた口・長い舌（顔の絵）。細い手。足はなく、少し浮いている
#      中の火の強さ（flame：weak / normal / bright）で、紙の光り方が変わる
CPAPER = ST.emat("choc_paper", (1.0, 0.78, 0.45), 0.6); CRIB = mat("choc_rib", (0.28, 0.16, 0.1)); CCAP = mat("choc_cap", (0.08, 0.07, 0.07))
CHAND = mat("choc_hand", (0.95, 0.85, 0.65)); CTEAR = mat("choc_tear", (0.85, 0.6, 0.45))
BR, BK, BZ = 0.3, 1.32, 1.25                                           # 胴の半径・たての倍率・中心の高さ
CHOC_POSES = {"idle": ((-0.2, 0.1, 0.95), (0.2, 0.1, 0.95)),
              "point": ((-0.26, 0.42, 1.3), (0.22, 0.12, 0.95)),
              "slam": ((-0.16, 0.42, 1.0), (0.16, 0.42, 1.0)),
              "panic": ((-0.4, 0.05, 1.62), (0.4, 0.05, 1.62)),
              "proud": ((-0.36, 0.05, 1.35), (0.36, 0.05, 1.35)),         # 胸をはる（両手を横に）
              "shy": ((-0.1, 0.34, 0.98), (0.1, 0.34, 0.98))}             # 手を前でもじもじ
CHOC, CHOC_FACE = {}, {}
for pn, hands in CHOC_POSES.items():
    nm = "choc_" + pn; root = empty(nm)
    o = sph(nm + "_body", BR, CPAPER, (1, 1, BK)); o.parent = root; o.location = (0, 0, BZ)
    for k in range(7):                                                  # 竹の骨（横の輪）
        zz = BZ + BR * BK * (-0.84 + 0.28 * k); rr = BR * math.sqrt(max(0.0, 1 - ((zz - BZ) / (BR * BK)) ** 2)) + 0.004
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.006, major_segments=40, minor_segments=6); t = bpy.context.object
        t.name = nm + "_rib"; t.data.materials.append(CRIB); t.parent = root; t.location = (0, 0, zz)
    o = cyl(nm + "_top", 0.14, 0.07, CCAP, 24); o.parent = root; o.location = (0, 0, BZ + BR * BK - 0.01)
    o = cyl(nm + "_bot", 0.14, 0.07, CCAP, 24); o.parent = root; o.location = (0, 0, BZ - BR * BK + 0.01)
    o = cyl(nm + "_hook", 0.012, 0.12, CCAP, 8); o.parent = root; o.location = (0, 0, BZ + BR * BK + 0.07)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.008, rotation=(math.pi / 2, 0, 0)); t = bpy.context.object
    t.name = nm + "_ring"; t.data.materials.append(CCAP); t.parent = root; t.location = (0, 0, BZ + BR * BK + 0.15)
    for sd, hp in zip((-1, 1), hands):                                  # 細い手（胴の横から）
        sh = V((0.27 * sd, 0.0, 1.12))
        a = limb(nm + "_arm", sh, hp, 0.016, CHAND); a.parent = root
        o = sph(nm + "_hand", 0.04, CHAND, (1, 0.8, 1.1)); o.parent = root; o.location = hp
    fm, _ = T.decal_mat(nm + "_facem", AY("face_chochin_base.png")); dc = ellip_decal("dec_" + nm, fm, BR, BK, BZ + 0.02, 60, 36); dc.parent = root
    CHOC[pn], CHOC_FACE[pn] = root, fm

# ---- 透明人間（第1話の再登場）：体は描かない。帽子・サングラス・マスク・マフラー・白い手ぶくろ・なみだだけ
FACE = empty("prop_face")
hm = mat("hat_m", (0.12, 0.11, 0.13), gloss=0.2)
HAT = empty("prop_hat")
o = cyl("prop_hat_crown", 0.1, 0.12, hm); o.parent = HAT; o.location = (0, 0, 0.06)
o = cyl("prop_hat_brim", 0.17, 0.012, hm); o.parent = HAT; o.location = (0, 0, 0.0)
o = cyl("prop_hat_ribbon", 0.102, 0.025, mat("hat_rib", (0.5, 0.12, 0.12))); o.parent = HAT; o.location = (0, 0, 0.02)
GLS = empty("prop_glasses"); GLS.parent = FACE
gm = mat("gls_m", (0.03, 0.03, 0.04), gloss=0.9)
for sx in (-0.042, 0.042):
    o = sph("prop_gls_lens", 0.032, gm, (1.0, 0.35, 0.8)); o.parent = GLS; o.location = (sx, 0, 0)
o = ST.bx("prop_gls_bridge", (0, 0, 0), (0.03, 0.006, 0.006), gm); o.parent = GLS; o.location = (0, 0, 0.01)
MASK = empty("prop_mask"); MASK.parent = FACE
o = sph("prop_mask_body", 0.07, mat("mask_m", (0.97, 0.97, 0.98)), (1.15, 0.45, 0.75)); o.parent = MASK; o.location = (0, 0, 0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.026); SCARF = bpy.context.object; SCARF.name = "prop_scarf"
SCARF.data.materials.append(mat("scarf_m", (0.78, 0.25, 0.22))); bpy.ops.object.shade_smooth(); SCARF.parent = FACE
GLS.location = (0, 0.1, 0.02); MASK.location = (0, 0.105, -0.07); SCARF.location = (0, 0.0, -0.19)
GLOVES = [sph("prop_glove%d" % k, 0.045, mat("glove_m", (0.97, 0.97, 0.98)), (0.8, 1.1, 1.3)) for k in range(2)]
TEARM = mat("tear_m", (0.6, 0.85, 1.0), gloss=0.9)
TEARS = [sph("prop_tear%d" % k, 0.014, TEARM, (1, 1, 1.4)) for k in range(4)]


# ---- 小物：ろうそく（新しい1本・燃えつきそうな短い1本）・ろうそくの箱・消火器・トレー・10円玉
WAX = mat("wax_m", (0.98, 0.97, 0.92)); FLAMEM = ST.emat("flame_m", (1.0, 0.7, 0.25), 3.0)
CANDLE = empty("prop_candle")
o = cyl("prop_candle_body", 0.016, 0.16, WAX, 12); o.parent = CANDLE; o.location = (0, 0, 0.08)
o = cyl("prop_candle_wick", 0.002, 0.015, CCAP, 6); o.parent = CANDLE; o.location = (0, 0, 0.165)
CFLAME = sph("prop_candle_flame", 0.014, FLAMEM, (1, 1, 2.0)); CFLAME.parent = CANDLE; CFLAME.location = (0, 0, 0.19)
STUB = empty("prop_stub")                                                  # 燃えつきそうな、短いろうそく
o = cyl("prop_stub_body", 0.016, 0.025, mat("stub_m", (0.85, 0.82, 0.72)), 12); o.parent = STUB; o.location = (0, 0, 0.012)
o = cyl("prop_stub_drip", 0.03, 0.006, mat("stub_m", (0.85, 0.82, 0.72)), 14); o.parent = STUB; o.location = (0, 0, 0.003)
o = sph("prop_stub_flame", 0.007, FLAMEM, (1, 1, 1.6)); o.parent = STUB; o.location = (0, 0, 0.035)
CBOX = ST.bx("prop_cbox", (0, 0, 0), (0.1, 0.04, 0.2), mat("cbox_m", (0.98, 0.98, 0.96)), 0.004)       # ろうそくの箱
o = ST.bx("prop_cbox_label", (0, 0, 0), (0.08, 0.042, 0.07), mat("cbox_label", (0.75, 0.12, 0.12))); o.parent = CBOX; o.location = (0, 0, 0.03)
EXT = empty("prop_ext")                                                    # 消火器
o = cyl("prop_ext_body", 0.075, 0.45, mat("ext_m", (0.85, 0.1, 0.1), gloss=0.5), 20); o.parent = EXT; o.location = (0, 0, 0.225)
o = cyl("prop_ext_top", 0.035, 0.06, CCAP, 12); o.parent = EXT; o.location = (0, 0, 0.48)
o = ST.bx("prop_ext_lever", (0, 0, 0), (0.12, 0.02, 0.015), CCAP); o.parent = EXT; o.location = (0.03, 0, 0.52)
o = limb("prop_ext_hose", (0.0, 0.03, 0.49), (0.06, 0.1, 0.2), 0.012, CCAP); o.parent = EXT
o = ST.bx("prop_ext_label", (0, 0, 0), (0.1, 0.002, 0.12), mat("ext_label", (0.98, 0.95, 0.85))); o.parent = EXT; o.location = (0, 0.075, 0.25)
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
COINM = mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7)
COINS = [cyl("prop_coin%d" % k, 0.0115, 0.0035, COINM, 20) for k in range(11)]
CLOCK = empty("wallclock")
o = cyl("wallclock_face", 0.2, 0.03, mat("clock_face", (0.98, 0.98, 0.96)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0)
o = cyl("wallclock_rim", 0.215, 0.025, mat("clock_rim", (0.2, 0.2, 0.22)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0.008, 0)
o = ST.bx("wallclock_h", (0, 0, 0), (0.025, 0.01, 0.11), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0.035, -0.025, 0.03); o.rotation_euler = (0, math.radians(60), 0)
o = ST.bx("wallclock_m", (0, 0, 0), (0.018, 0.01, 0.16), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0, -0.03, 0.075)
CLOCK.location = (-0.9, 4.42, 2.1)
# ---- 外の夜道：電柱と、消えかけの街灯（帰り道のコマ）
STREET = empty("prop_street")
o = cyl("prop_street_pole", 0.09, 5.0, mat("spole_m", (0.45, 0.45, 0.48)), 12); o.parent = STREET; o.location = (0, 0, 2.5)
o = ST.bx("prop_street_arm", (0, 0, 0), (0.05, 0.6, 0.05), mat("spole_m2", (0.45, 0.45, 0.48))); o.parent = STREET; o.location = (0, 0.3, 4.4)
o = ST.bx("prop_street_lamp", (0, 0, 0), (0.12, 0.2, 0.05), mat("slamp_off", (0.35, 0.35, 0.38))); o.parent = STREET; o.location = (0, 0.58, 4.36)
# ---- 次回予告：うしろ姿の、髪の長い女の人。後ろ頭に、もうひとつの口（二口女のシルエット）。ショートでは未使用
TALL = empty("tall"); SIL = mat("sil_black", (0.02, 0.02, 0.03))
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.32, radius2=0.16, depth=1.3); o = bpy.context.object; o.name = "tall_body"
o.data.materials.append(SIL); o.parent = TALL; o.location = (0, 0, 0.65)
o = sph("tall_head", 0.13, SIL, (1, 1, 1.12)); o.parent = TALL; o.location = (0, 0, 1.5)
o = ST.bx("tall_hair", (0, 0, 0), (0.3, 0.08, 0.75), SIL, 0.03); o.parent = TALL; o.location = (0, -0.1, 1.16)
o = sph("tall_mouth", 0.07, mat("sil_mouth", (0.7, 0.08, 0.12)), (1.5, 0.4, 0.75)); o.parent = TALL; o.location = (0, -0.165, 1.45)
o = ST.bx("tall_teeth", (0, 0, 0), (0.12, 0.02, 0.018), mat("sil_teeth", (0.96, 0.94, 0.88))); o.parent = TALL; o.location = (0, -0.19, 1.48)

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
BLOBS = {k: blob("blob_" + k, {"choc": 0.3}.get(k, 0.45)) for k in ("rei", "shin", "choc")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "choc_", "dec_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS})

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "prop_beans_b", "prop_yen1", "prop_floorc", "prop_dropc", "prop_tear"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith("choc_"): return 0.0045
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
def paper(lv):
    """提灯の紙：中の火の強さで、光の色と強さを変える（AN.apply が素材を作りかえるので、apply のあとに作りなおす）"""
    col, st = {"out": ((0.42, 0.36, 0.3), 0.5), "weak": ((0.62, 0.46, 0.3), 0.75), "normal": ((1.0, 0.78, 0.45), 1.0), "bright": ((1.0, 0.84, 0.52), 1.3)}[lv]
    m = bpy.data.materials["choc_paper"]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = st
    nt.links.new(em.outputs[0], out.inputs["Surface"])
paper("normal")
for nmf in ("flame_m",):
    m = bpy.data.materials[nmf]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.75, 0.3, 1); em.inputs[1].default_value = 4.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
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

HEAD_Z = {"rei": 1.44, "shin": 1.57, "choc": 1.3, "tomei": 1.6, "tall": 1.5}   # モデルの中での頭の高さ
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
    if who == "tomei": return V((c["p"][0], c["p"][1], c.get("hz", 1.6)))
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
    c = STATE.get("choc")
    for pn, r_ in CHOC.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("z", 0.12)
            r_.matrix_world = char_M("choc", c); set_face(CHOC_FACE[pn], AY("face_chochin_%s.png" % c.get("face", "base")))
    paper(c.get("flame", "normal") if c else "normal")
    # 透明人間（第1話と同じ見せ方）
    c = STATE.get("tomei")
    for o in [FACE, HAT] + list(FACE.children_recursive) + list(HAT.children_recursive) + TEARS + GLOVES: o.hide_render = True
    if c:
        hp = V((c["p"][0], c["p"][1], c.get("hz", 1.6)))
        lk = c.get("look", (c["p"][0], c["p"][1] - 1))
        d = vec2(lk) - vec2(c["p"]); d = d.normalized() if d.length > 1e-4 else V((0, -1, 0))
        FM = Matrix.Translation(hp) @ rot_to(d) @ Matrix.Rotation(-math.radians(c.get("nod", 0)), 4, "X")
        for o in [FACE] + list(FACE.children_recursive): o.hide_render = False
        FACE.matrix_world = FM
        gl = c.get("gloves", "down")
        for k, g in enumerate(GLOVES):
            sd = -1 if k == 0 else 1
            g.hide_render = False
            if gl == "down": g.matrix_world = FM @ Matrix.Translation(V((0.22 * sd, 0.02, -0.72)))
            elif gl == "give": g.matrix_world = FM @ Matrix.Translation(V((0.12, 0.46, -0.42)) if k == 0 else V((0.22, 0.02, -0.72)))
            elif gl == "hand": g.matrix_world = FM @ Matrix.Translation(V((0.05 * sd, 0.28, -0.46)))
            elif gl == "wave": g.matrix_world = FM @ Matrix.Translation(V((0.3, 0.1, 0.15)) if k == 0 else V((-0.22, 0.02, -0.72)))
            elif gl == "count": g.matrix_world = FM @ Matrix.Translation(V((0.08 * sd, 0.4, -0.6)))
        hat = c.get("hat", "on")
        if hat:
            for o in [HAT] + list(HAT.children_recursive): o.hide_render = False
            if hat == "on": HAT.matrix_world = FM @ Matrix.Translation(V((0, -0.01, 0.1)))
            elif hat == "wave": HAT.matrix_world = FM @ Matrix.Translation(V((0.3, 0.1, 0.25))) @ Matrix.Rotation(math.radians(30), 4, "Y")
        for k in range(c.get("tears", 0)):
            TEARS[k].hide_render = False
            TEARS[k].matrix_world = FM @ Matrix.Translation(V((0.045 * (1 if k % 2 else -1), 0.1, -0.06 - 0.09 * (k // 2) - 0.03 * k)))
    # 小物
    def place_prop(o, where, rot=0):
        if where is None: show(o, False); return
        show(o, True)
        if isinstance(where, str):
            who, part = where.split(":")
            cc = STATE[who]; M = char_M(who, cc)
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.36, 1.18)), "give": V((0, 0.5, 1.3)), "slam": V((-0.12, 0.5, 0.99)), "chand": V((0, 0.36, 0.96)), "ext": V((0, 0.36, 0.72)), "inside": V((0, 0, 1.08))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    for o, key in ((CANDLE, "candle"), (STUB, "stub"), (CBOX, "cbox"), (EXT, "ext"), (TRAY, "tray"), (STREET, "street")):
        place_prop(o, pr.get(key))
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
        cp = h + d * dist + pp * side + V((0, 0, up)); look = h + V((0, 0, -0.03 + 0.3 * dz + (0.07 if who == "tomei" else 0.0)))   # 横長なので、頭を切らないよう下げすぎない（透明人間は帽子の分）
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
    bc = STATE.get("choc")
    if bc:                                                # 提灯の明かり（まわりを、だいだい色に照らす）
        GLOW.location = char_M("choc", bc) @ V((0, 0.55, 1.25))
        GLOW.data.color = (1.0, 0.6, 0.3)
        GLOW.data.energy = {"out": 0, "weak": 25, "normal": 80, "bright": 220}[bc.get("flame", "normal")] * (2.5 if mode in ("dark", "curse") else 1.0)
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
    for who in ("rei", "shin", "choc", "tomei", "tall"):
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
