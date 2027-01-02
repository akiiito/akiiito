"""
yt/render_ep17.py ― YouTube 長編 第17話「包丁を、研いでくれ！」の止め絵（1920x1080）を描く
  /tmp/bvenv/bin/python yt/render_ep17.py [--only s_a,s_b] [--res 1.0] [--samples 8] [--out yt/stills_ep17] [--force]
  ・コマの中身（カメラ・人物・小物・明かり）は yt/ep17_shots.py の SHOTS に書く
  ・第7話の render_ep7.py から：小豆洗いはそのまま（ケーキの箱を持つ box のポーズを足した）。透明人間のかわりに、鎌鼬（kama）を足した
  ・描いた絵の横に <名前>.json（人物の頭の画面上の位置）を書く → 吹き出しの位置合わせに使う
  ・EEVEE はときどき落ちるので、yt/run_stills.sh で「全部そろうまで再開」する
  ショート版のファイル（kb6_store.py・s3_toon.py・anime6.py・blk_hair.py・s3_assets）は読むだけで、書きかえない。
"""
import os, sys, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
from ep17_shots import SHOTS

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RS = float(arg("--res", "1.0")); SAMPLES = int(arg("--samples", "8"))
OUT = os.path.join(ROOT, arg("--out", "yt/stills_ep17")); os.makedirs(OUT, exist_ok=True)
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
    "sharpen": {"R": ((-0.16, 0.24, 1.06), (-0.05, 0.42, 1.04)), "L": ((0.16, 0.24, 1.06), (0.05, 0.44, 1.04))},   # 砥石で研ぐ（両手を前の下に）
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

# ---- 小豆洗い（あずきあらい）：小さなおじいさん。はげ頭・白いひげ・茶色の着物・ざる（小豆入り）を持つ
AC = {"blazer": (0.55, 0.42, 0.28), "pants": (0.35, 0.28, 0.2), "shirt": (0.92, 0.88, 0.78), "skin": (0.98, 0.84, 0.72)}
AZU_POSES = {"idle": {"R": ((-0.16, 0.24, 1.08), (-0.04, 0.36, 1.12)), "L": ((0.16, 0.24, 1.08), (0.04, 0.36, 1.12))},       # ざるを両手で
             "slam": {"R": ((-0.2, 0.26, 1.02), (-0.16, 0.46, 0.98)), "L": ((0.2, 0.26, 1.02), (0.16, 0.46, 0.98))},
             "point": {"R": ((-0.22, 0.24, 1.2), (-0.18, 0.52, 1.3)), "L": ((0.16, 0.24, 1.08), (0.04, 0.36, 1.12))},
             "count": {"R": ((-0.18, 0.28, 1.0), (-0.06, 0.48, 0.98)), "L": ((0.18, 0.28, 1.0), (0.06, 0.48, 0.98))},       # カウンターで豆を数える
             "panic": {"R": ((-0.26, 0.08, 1.35), (-0.14, 0.05, 1.58)), "L": ((0.26, 0.08, 1.35), (0.14, 0.05, 1.58))},
             "box": {"R": ((-0.18, 0.24, 1.1), (-0.12, 0.4, 1.12)), "L": ((0.18, 0.24, 1.1), (0.12, 0.4, 1.12))}}             # ケーキの箱を両手で
AZU = {}
BEARD = mat("azu_beard", (0.97, 0.97, 0.95)); ZARU = mat("azu_zaru", (0.78, 0.62, 0.35)); BEAN = mat("bean_m", (0.5, 0.1, 0.12), gloss=0.5)
for pn, arms in AZU_POSES.items():
    nm = "azu_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.9, 0.9, 0.88), face="yota", arms=arms)[0]; recolor(r_, AC, hair_gloss=False)
    for o in list(r_.children):
        if o.name.startswith((nm + "_hair", nm + "_tuft", nm + "_bang")): o.hide_render = True; o.name = "hidden_" + o.name   # はげ頭
    for sd in (-1, 1):                                                 # 横に少しだけ白い髪
        o = sph(nm + "_side", 0.035, BEARD, (0.6, 1.0, 0.8)); o.parent = r_; o.location = (0.15 * sd, -0.07, 1.56)
    o = sph(nm + "_beard", 0.05, BEARD, (1.0, 0.6, 1.4)); o.parent = r_; o.location = (0, 0.1, 1.3)
    if pn not in ("count", "panic", "slam", "box"):
        z = cyl(nm + "_zaru", 0.17, 0.06, ZARU, 24); z.parent = r_; z.location = (0, 0.38, 1.1)
        for k in range(14):
            o = sph(nm + "_bean", 0.018, BEAN, (1.2, 1, 0.8)); o.parent = r_; o.location = (0.11 * math.cos(k * 2.4) * (k % 3 + 1) / 3, 0.38 + 0.11 * math.sin(k * 2.4) * (k % 3 + 1) / 3, 1.135)
    AZU[pn] = r_

# ---- 鎌鼬（かまいたち）：すばしっこいイタチの若者。茶色の毛・小さな丸い耳・ふさふさのしっぽ・両手が鎌（三人兄弟の末っ子）
KMC = {"blazer": (0.72, 0.5, 0.28), "pants": (0.55, 0.36, 0.2), "shirt": (0.98, 0.92, 0.82), "skin": (0.82, 0.62, 0.4)}
KAMA_POSES = {"idle": {"R": ((-0.22, 0.06, 1.15), (-0.24, 0.1, 0.95)), "L": ((0.22, 0.06, 1.15), (0.24, 0.1, 0.95))},
              "slash": {"R": ((-0.26, 0.12, 1.4), (-0.36, 0.3, 1.65)), "L": ((0.24, 0.2, 1.2), (0.3, 0.5, 1.05))},           # 鎌をふりあげる
              "grab": {"R": ((-0.2, 0.26, 1.15), (-0.12, 0.5, 1.1)), "L": ((0.2, 0.26, 1.15), (0.12, 0.5, 1.1))},          # ひったくる
              "proud": {"R": ((-0.3, 0.06, 1.35), (-0.42, 0.1, 1.55)), "L": ((0.3, 0.06, 1.35), (0.42, 0.1, 1.55))},
              "cry": {"R": ((-0.2, 0.2, 1.3), (-0.07, 0.17, 1.55)), "L": ((0.2, 0.2, 1.3), (0.07, 0.17, 1.55))},
              "hold": {"R": ((-0.16, 0.24, 1.1), (-0.04, 0.36, 1.16)), "L": ((0.16, 0.24, 1.1), (0.04, 0.36, 1.16))}}
KAMA = {}
KFUR = mat("kama_fur", (0.62, 0.42, 0.22)); KFURL = mat("kama_furl", (0.95, 0.86, 0.7)); BLADE = mat("kama_blade", (0.85, 0.88, 0.95), gloss=0.9)
for pn, arms in KAMA_POSES.items():
    nm = "kama_" + pn
    r_ = T.boy(nm, (0, 0, 0), hair=(0.6, 0.4, 0.2), face="yota", arms=arms)[0]; recolor(r_, KMC, hair_gloss=False)
    for sd in (-1, 1):
        o = sph(nm + "_ear", 0.045, KFUR, (1.0, 0.55, 0.9)); o.parent = r_; o.location = (0.13 * sd, -0.02, 1.68)
        hand = V(arms["R" if sd < 0 else "L"][1])
        bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.02, major_segments=32, minor_segments=8); t = bpy.context.object   # 鎌（三日月の刃）
        bm = bmesh.new(); bm.from_mesh(t.data)                              # 輪の半分を消して、弓なりの刃にする
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.002], context="VERTS"); bm.to_mesh(t.data); bm.free()
        t.name = nm + "_blade"; t.data.materials.append(BLADE); t.parent = r_
        t.scale = (1.0, 1.0, 0.25); t.rotation_euler = (math.radians(90), 0, 0)                  # 刃は前を向いた面の中で「∩」の形
        t.location = hand + V((0.12 * sd, 0.03, 0.0))                                         # 刃の片はしが、手（にぎり）
    for k in range(6):                                                    # ふさふさのしっぽ（後ろで上を向く）
        o = sph(nm + "_tail", 0.08 - 0.004 * k, KFUR if k < 5 else KFURL, (1, 1, 1.1)); o.parent = r_; o.location = (0.03 * math.sin(k), -0.2 - 0.05 * k, 0.75 + 0.12 * k)
    KAMA[pn] = r_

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

# ---- 小物：あんぱん・乾燥小豆の袋・小豆の山（トレーの上）・10円玉（15枚）・１円玉の山・ちらばった10円玉・肉まん
COINM = mat("coin_m", (0.72, 0.45, 0.25), gloss=0.7); YEN1 = mat("yen1_m", (0.85, 0.86, 0.88), gloss=0.8)
COINS = [cyl("prop_coin%d" % k, 0.0115, 0.0035, COINM, 20) for k in range(15)]
ANPAN = sph("prop_anpan", 0.045, mat("anpan_m", (0.75, 0.45, 0.2), gloss=0.4), (1, 1, 0.45))
o = sph("prop_anpan_seed", 0.007, mat("anpan_seed", (0.15, 0.12, 0.1)), (1, 1, 0.5)); o.parent = ANPAN; o.location = (0, 0, 0.02)
BAG = ST.bx("prop_bag", (0, 0, 0), (0.13, 0.04, 0.2), mat("bag_m", (0.85, 0.9, 0.95), gloss=0.6), 0.01)          # 乾燥小豆の袋
o = ST.bx("prop_bag_beans", (0, 0, 0), (0.11, 0.042, 0.13), mat("bean_m2", (0.5, 0.1, 0.12))); o.parent = BAG; o.location = (0, 0, -0.03)
o = ST.bx("prop_bag_label", (0, 0, 0), (0.1, 0.044, 0.04), mat("bag_label", (0.95, 0.85, 0.3))); o.parent = BAG; o.location = (0, 0, 0.06)
BEANS = empty("prop_beans")                                              # トレーの上の小豆の山
rrb = __import__("random").Random(5)
for k in range(140):
    a = rrb.uniform(0, 6.28); r = 0.09 * math.sqrt(rrb.random())
    o = sph("prop_beans_b", 0.0075, BEAN, (1.25, 1, 0.8)); o.parent = BEANS; o.location = (r * math.cos(a) * 1.3, r * math.sin(a), 0.008 + 0.022 * (1 - r / 0.09) * rrb.random())
YEN1S = empty("prop_yen1s")                                              # １円玉の山
for k in range(60):
    a = rrb.uniform(0, 6.28); r = 0.07 * math.sqrt(rrb.random())
    o = cyl("prop_yen1", 0.01, 0.0025, YEN1, 14); o.parent = YEN1S; o.location = (r * math.cos(a), r * math.sin(a), 0.002 + 0.004 * (k % 6)); o.rotation_euler = (rrb.uniform(-0.3, 0.3), rrb.uniform(-0.3, 0.3), 0)
FLOORC = empty("prop_floorc")                                            # 床にちらばった10円玉（14枚）
for k in range(14):
    a = rrb.uniform(0, 6.28); r = 0.35 * math.sqrt(rrb.random())
    o = cyl("prop_floorc_c", 0.0115, 0.0035, COINM, 20); o.parent = FLOORC; o.location = (r * math.cos(a), r * math.sin(a), 0.002)
DROPC = cyl("prop_dropc", 0.0115, 0.0035, COINM, 20)                    # そでから落ちる１枚
TRAY = ST.bx("prop_tray", (0, 0, 0), (0.24, 0.16, 0.015), mat("tray_m", (0.2, 0.35, 0.7), gloss=0.3), 0.005)
BUN = empty("prop_bun")
o = sph("prop_bun_body", 0.055, mat("bunp_m", (0.98, 0.96, 0.9), rim=0.3), (1, 1, 0.78)); o.parent = BUN
o = cyl("prop_bun_paper", 0.05, 0.012, mat("bun_paper", (0.95, 0.93, 0.85)), 20); o.parent = BUN; o.location = (0, 0, -0.035)
CLOCK = empty("wallclock")
o = cyl("wallclock_face", 0.2, 0.03, mat("clock_face", (0.98, 0.98, 0.96)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0)
o = cyl("wallclock_rim", 0.215, 0.025, mat("clock_rim", (0.2, 0.2, 0.22)), 32); o.parent = CLOCK; o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0.008, 0)
o = ST.bx("wallclock_h", (0, 0, 0), (0.025, 0.01, 0.11), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0.035, -0.025, 0.03); o.rotation_euler = (0, math.radians(60), 0)
o = ST.bx("wallclock_m", (0, 0, 0), (0.018, 0.01, 0.16), mat("clock_hand", (0.1, 0.1, 0.1))); o.parent = CLOCK; o.location = (0, -0.03, 0.075)
CLOCK.location = (-0.9, 4.42, 2.1)
# ---- 小物：クリスマスケーキの箱（赤いリボン）・ケーキ（丸ごと／８等分に切れた）・予約票
CBOX = empty("prop_cbox")
o = ST.bx("prop_cbox_b", (0, 0, 0), (0.26, 0.26, 0.16), mat("cbox_m", (0.98, 0.97, 0.95)), 0.006); o.parent = CBOX; o.location = (0, 0, 0.08)
for rot in (0, 90):
    o = ST.bx("prop_cbox_rib", (0, 0, 0), (0.27, 0.03, 0.165), mat("cbox_rib", (0.85, 0.12, 0.15)), 0.002); o.parent = CBOX; o.location = (0, 0, 0.08); o.rotation_euler = (0, 0, math.radians(rot))
o = sph("prop_cbox_bow", 0.04, mat("cbox_rib", (0.85, 0.12, 0.15)), (1.4, 0.6, 0.6)); o.parent = CBOX; o.location = (0, 0, 0.17)
CREAM = mat("cake_cream", (0.99, 0.97, 0.92)); SPONGE = mat("cake_sponge", (0.95, 0.8, 0.5)); BERRY = mat("cake_berry", (0.9, 0.1, 0.15), gloss=0.6); ANKO = mat("cake_anko", (0.45, 0.15, 0.15))
def cake(name, cut):
    e = empty(name)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8; off = 0.025 if cut else 0.0
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.11, depth=0.08, end_fill_type="TRIFAN"); w = bpy.context.object; w.name = name + "_w"
        me = w.data
        for v in me.vertices:                                               # 円柱を、1/8 の扇形にちぢめる
            ang = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y)
            if r > 1e-4:
                t = (ang % (2 * math.pi)) / (2 * math.pi); aa = -math.pi / 8 + t * math.pi / 4
                v.co.x, v.co.y = r * math.cos(aa), r * math.sin(aa)
        w.data.materials.append(SPONGE); w.parent = e; w.rotation_euler = (0, 0, a); w.location = (off * math.cos(a), off * math.sin(a), 0.04)
        c = ST.bx(name + "_top", (0, 0, 0), (0.06, 0.03, 0.012), CREAM, 0.004); c.parent = e; c.location = ((0.06 + off) * math.cos(a), (0.06 + off) * math.sin(a), 0.085); c.rotation_euler = (0, 0, a)
        b = sph(name + "_berry", 0.014, BERRY, (1, 1, 1.2)); b.parent = e; b.location = ((0.075 + off) * math.cos(a), (0.075 + off) * math.sin(a), 0.1)
    o = sph(name + "_anko", 0.035, ANKO, (1, 1, 0.4)); o.parent = e; o.location = (0, 0, 0.088)               # まん中に、あずき
    return e
CAKE = cake("prop_cake", False); CAKECUT = cake("prop_cakecut", True)
PLATES = empty("prop_plates")                                             # 取り皿（７枚＋１）
for k in range(8):
    o = cyl("prop_plates_p", 0.05, 0.008, mat("plate_m", (0.97, 0.97, 0.95), gloss=0.5), 20); o.parent = PLATES; o.location = (0.12 * (k % 4) - 0.18, 0.12 * (k // 4) - 0.06, 0.004)

# ---- 付喪神（つくもがみ）：店で40年つかわれた、古いレジ。真ちゅう色の箱・キー・引き出し・横のハンドル・細い手足。顔は前の板にはる絵（face_tsuku_*.png）
def shell(name, verts, faces, uvs, m):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    o.visible_shadow = False; AN.NO_LINE.add(name); return o
def grid_decal(name, m, f, nu=4, nv=4):
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv; verts.append(tuple(f(u, v))); uvs.append((u, v))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    return shell(name, verts, faces, uvs, m)
def limb(name, a, b, r, m):
    a, b = V(a), V(b); d = b - a
    o = cyl(name, r, d.length, m, 10); o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o
TBODY = mat("tsuku_body", (0.86, 0.7, 0.4), gloss=0.5); TDARK = mat("tsuku_dark", (0.32, 0.24, 0.16)); TKEY = mat("tsuku_key", (0.96, 0.94, 0.88))
TKEYR = mat("tsuku_keyr", (0.85, 0.2, 0.18)); TLIMB = mat("tsuku_limb", (0.2, 0.18, 0.17)); TGLOVE = mat("tsuku_glove", (0.97, 0.96, 0.92))
SH = 0.85
TSUKU_POSES = {"idle": ((-0.38, 0.06, 0.48), (0.38, 0.06, 0.48)), "point": ((-0.36, 0.55, 1.0), (0.38, 0.06, 0.48)),
               "proud": ((-0.55, 0.0, 1.25), (0.55, 0.0, 1.25)), "grab": ((-0.16, 0.5, 0.62), (0.16, 0.5, 0.62)),
               "cry": ((-0.17, 0.36, 0.78), (0.17, 0.36, 0.78)), "sit": ((-0.38, 0.1, 0.55), (0.38, 0.1, 0.55))}
TSUKU, TSUKU_FACE, TSUKU_DRAWER, TSUKU_LABEL = {}, {}, {}, {}
for pn, (hr, hl) in TSUKU_POSES.items():
    nm = "tsuku_" + pn; r_ = empty(nm)
    o = ST.bx(nm + "_body", (0, 0, 0), (0.56, 0.44, 0.42), TBODY, 0.025); o.parent = r_; o.location = (0, 0, 0.72)
    o = ST.bx(nm + "_top", (0, 0, 0), (0.56, 0.3, 0.06), TBODY, 0.015); o.parent = r_; o.location = (0, -0.05, 0.95)
    for i in range(4):                                                          # 上のキー（4列×3行）
        for j in range(3):
            k = cyl(nm + "_key", 0.026, 0.03, TKEYR if (i == 3 and j == 0) else TKEY, 12); k.parent = r_; k.location = (-0.18 + 0.12 * i, -0.13 + 0.09 * j, 0.995)
    o = ST.bx(nm + "_disp", (0, 0, 0), (0.3, 0.06, 0.13), TDARK, 0.01); o.parent = r_; o.location = (0, -0.17, 1.06)       # 金額の窓（うしろの小さな塔）
    for i in range(4):
        o = ST.bx(nm + "_flag", (0, 0, 0), (0.05, 0.065, 0.07), TKEY, 0.004); o.parent = r_; o.location = (-0.09 + 0.06 * i, -0.17, 1.075)
    dr = ST.bx(nm + "_drawer", (0, 0, 0), (0.54, 0.4, 0.1), TDARK, 0.012); dr.parent = r_; dr.location = (0, 0.02, 0.46)  # 引き出し
    o = ST.bx(nm + "_knob", (0, 0, 0), (0.12, 0.03, 0.03), TKEY, 0.006); o.parent = dr; o.location = (0, 0.21, 0.0)
    for c_ in range(3):                                                         # 引き出しの中の、お札と小銭のしきり
        o = ST.bx(nm + "_tray", (0, 0, 0), (0.15, 0.34, 0.02), TKEY, 0.004); o.parent = dr; o.location = (-0.17 + 0.17 * c_, 0, 0.045)
    h = cyl(nm + "_crankax", 0.02, 0.08, TDARK, 10); h.parent = r_; h.location = (0.32, 0.05, 0.75); h.rotation_euler = (0, math.radians(90), 0)   # 横のハンドル
    o = ST.bx(nm + "_crank", (0, 0, 0), (0.02, 0.02, 0.16), TDARK, 0.004); o.parent = r_; o.location = (0.36, 0.05, 0.69)
    o = sph(nm + "_crankk", 0.025, TKEY); o.parent = r_; o.location = (0.36, 0.05, 0.61)
    fm, ftex = T.decal_mat(nm + "_facem", AY("face_tsuku_base.png"))
    dc = grid_decal("dec_" + nm, fm, lambda u, v: (0.26 - 0.52 * u, 0.223, 0.535 + 0.325 * v)); dc.parent = r_
    lm, _ = T.decal_mat(nm + "_labm", AY("label_yobi.png"))
    lb = grid_decal("dec_lab_" + nm, lm, lambda u, v: (-0.283, 0.17 - 0.34 * u, 0.62 + 0.13 * v)); lb.parent = r_
    for sd, hand in ((-1, hr), (1, hl)):
        a = limb(nm + "_arm", (0.29 * sd, 0.0, SH), hand, 0.016, TLIMB); a.parent = r_
        g = sph(nm + "_hand", 0.045, TGLOVE, (1, 1, 1.1)); g.parent = r_; g.location = hand
        if pn == "sit":
            a = limb(nm + "_leg", (0.15 * sd, 0.05, 0.42), (0.15 * sd, 0.42, 0.4), 0.02, TLIMB); a.parent = r_
            f = sph(nm + "_foot", 0.05, TDARK, (1, 1.4, 0.6)); f.parent = r_; f.location = (0.15 * sd, 0.45, 0.4)
        else:
            a = limb(nm + "_leg", (0.15 * sd, 0.0, 0.42), (0.17 * sd, 0.02, 0.03), 0.02, TLIMB); a.parent = r_
            f = sph(nm + "_foot", 0.05, TDARK, (1, 1.4, 0.6)); f.parent = r_; f.location = (0.17 * sd, 0.05, 0.03)
    TSUKU[pn], TSUKU_FACE[pn], TSUKU_DRAWER[pn], TSUKU_LABEL[pn] = r_, fm, dr, lb

# ---- 小物：電源プラグ（新しいレジのコード）
PLUG = empty("prop_plug")
o = ST.bx("prop_plug_b", (0, 0, 0), (0.05, 0.07, 0.035), mat("plug_m", (0.95, 0.95, 0.93)), 0.008); o.parent = PLUG
for sd in (-1, 1):
    o = ST.bx("prop_plug_pin", (0, 0, 0), (0.006, 0.03, 0.012), mat("pin_m", (0.85, 0.8, 0.5), gloss=0.8)); o.parent = PLUG; o.location = (0.012 * sd, 0.048, 0)
o = cyl("prop_plug_cord", 0.007, 0.5, mat("cord_m", (0.15, 0.15, 0.16)), 8); o.parent = PLUG; o.location = (0, -0.28, -0.05); o.rotation_euler = (math.radians(80), 0, 0)

# ---- すねこすり：雨の夜に、人の足（すね）にすりよる、小さな丸い毛の生き物。顔は頭の前にはる絵（face_sune_*.png）
#      wet=True：雨でびしょぬれ（毛が細く暗い・しずく）／wet=False：ふかふか（毛が明るく、まわりに毛玉）
SFURW = mat("sune_furw", (0.42, 0.33, 0.27)); SFURD = mat("sune_furd", (0.82, 0.66, 0.5)); SFURL = mat("sune_furl", (0.97, 0.9, 0.8))
SDROP = mat("sune_drop", (0.55, 0.78, 1.0), gloss=0.9); SEAR = mat("sune_ear", (0.95, 0.6, 0.62))
def face_sphere(name, m, r, c, th=58, ph=42):
    def f(u, v):
        a = math.radians(th - 2 * th * u); b_ = math.radians(-ph + 2 * ph * v)
        return (c[0] + r * math.cos(b_) * math.sin(a), c[1] + r * math.cos(b_) * math.cos(a), c[2] + r * math.sin(b_))
    return grid_decal(name, m, f, 12, 10)
SUNE_POSES = {"idle": dict(body=(0, 0, 0.2), bsc=(1.0, 1.1, 0.95), head=(0, 0.13, 0.43), paws=((-0.08, 0.16, 0.03), (0.08, 0.16, 0.03))),
              "beg": dict(body=(0, 0, 0.27), bsc=(0.85, 0.85, 1.3), head=(0, 0.06, 0.58), paws=((-0.08, 0.15, 0.42), (0.08, 0.15, 0.42))),
              "curl": dict(body=(0, 0, 0.12), bsc=(1.35, 1.35, 0.62), head=(0, 0.19, 0.2), paws=((-0.07, 0.3, 0.04), (0.07, 0.3, 0.04)))}
SUNE, SUNE_FACE = {}, {}
for pn, P in SUNE_POSES.items():
    for wet in (True, False):
        nm = "sune_%s_%s" % (pn, "w" if wet else "d"); r_ = empty(nm); fur = SFURW if wet else SFURD
        k = 0.92 if wet else 1.0
        o = sph(nm + "_body", 0.2 * k, fur, P["bsc"]); o.parent = r_; o.location = P["body"]
        o = sph(nm + "_belly", 0.12 * k, SFURL, (1.0, 0.5, 1.0)); o.parent = r_; o.location = (P["body"][0], P["body"][1] + 0.15 * k, P["body"][2])
        hc = V(P["head"]); hr = 0.16 * k
        o = sph(nm + "_head", hr, fur); o.parent = r_; o.location = hc
        for sd in (-1, 1):
            e = sph(nm + "_ear", 0.05, fur, (0.7, 0.45, 1.3)); e.parent = r_; e.location = hc + V((0.09 * sd, -0.02, 0.13)); e.rotation_euler = (0, math.radians(-18 * sd), 0)
            e = sph(nm + "_earin", 0.03, SEAR, (0.6, 0.3, 1.1)); e.parent = r_; e.location = hc + V((0.09 * sd, 0.0, 0.13)); e.rotation_euler = (0, math.radians(-18 * sd), 0)
        for p_ in P["paws"]:
            o = sph(nm + "_paw", 0.045, SFURL, (1, 1.2, 0.7)); o.parent = r_; o.location = p_
        for sd in (-1, 1):
            o = sph(nm + "_foot", 0.05, SFURL, (1, 1.3, 0.6)); o.parent = r_; o.location = (0.11 * sd, 0.02, 0.03)
        for t_ in range(6):                                                     # しっぽ（後ろで、くるんと上へ）
            o = sph(nm + "_tail", (0.06 if wet else 0.08) - 0.004 * t_, fur if t_ < 5 else SFURL); o.parent = r_
            o.location = (0.06 * math.sin(t_ * 0.7), -0.2 - 0.04 * t_ + 0.012 * t_ * t_, 0.1 + 0.07 * t_)
        if wet:
            for d_ in range(7):                                                  # しずく
                o = sph(nm + "_drop", 0.018, SDROP, (1, 1, 1.5)); o.parent = r_
                o.location = (0.22 * math.cos(d_ * 0.9), 0.1 * math.sin(d_ * 1.7), P["body"][2] + 0.25 - 0.06 * d_)
        else:
            rrs = __import__("random").Random(3)
            for d_ in range(22):                                                 # ふかふかの毛玉
                a_ = rrs.uniform(0, 6.28); b_ = rrs.uniform(-0.6, 0.9)
                o = sph(nm + "_fluff", rrs.uniform(0.05, 0.08), fur if d_ % 3 else SFURL); o.parent = r_
                o.location = (P["body"][0] + 0.2 * P["bsc"][0] * math.cos(b_) * math.cos(a_), P["body"][1] + 0.2 * P["bsc"][1] * math.cos(b_) * math.sin(a_), P["body"][2] + 0.2 * P["bsc"][2] * math.sin(b_))
        fm, _ = T.decal_mat(nm + "_facem", AY("face_sune_base.png"))
        dc = face_sphere("dec_" + nm, fm, hr + 0.004, hc); dc.parent = r_
        SUNE[(pn, wet)], SUNE_FACE[(pn, wet)] = r_, fm

# ---- 小物：足ふきマット・清掃中の立て札・モップ・買い物かご
MAT = empty("prop_mat")
o = ST.bx("prop_mat_b", (0, 0, 0), (0.8, 0.5, 0.025), mat("mat_m", (0.25, 0.45, 0.32)), 0.01); o.parent = MAT; o.location = (0, 0, 0.0125)
for k in range(5):
    o = ST.bx("prop_mat_s", (0, 0, 0), (0.7, 0.04, 0.03), mat("mat_s", (0.9, 0.85, 0.6)), 0.006); o.parent = MAT; o.location = (0, -0.18 + 0.09 * k, 0.016)
SIGN = empty("prop_sign")
sm = mat("sign_m", (1.0, 0.82, 0.15))
for sd in (-1, 1):
    o = ST.bx("prop_sign_p", (0, 0, 0), (0.34, 0.02, 0.6), sm, 0.008); o.parent = SIGN; o.location = (0, 0.09 * sd, 0.3); o.rotation_euler = (math.radians(-12 * sd), 0, 0)
lm2, _ = T.decal_mat("sign_decm", AY("sign_seiso.png"))
o = grid_decal("dec_sign", lm2, lambda u, v: (0.15 - 0.3 * u, 0.012, -0.26 + 0.52 * v)); o.parent = SIGN   # 前の板（+y）と同じ置き方
o.location = (0, 0.09, 0.3); o.rotation_euler = (math.radians(-12), 0, 0)
MOP = empty("prop_mop")                                                    # 原点＝にぎるところ（上）。柄は下へ
o = cyl("prop_mop_stick", 0.014, 1.2, mat("mop_stick", (0.75, 0.75, 0.78), gloss=0.6), 10); o.parent = MOP; o.location = (0, 0, -0.55)
o = ST.bx("prop_mop_head", (0, 0, 0), (0.4, 0.1, 0.05), mat("mop_head", (0.55, 0.58, 0.62)), 0.01); o.parent = MOP; o.location = (0, 0.02, -1.17)
for k in range(9):
    o = cyl("prop_mop_str", 0.012, 0.08, mat("mop_str", (0.92, 0.92, 0.9)), 6); o.parent = MOP; o.location = (-0.18 + 0.045 * k, 0.02, -1.22)
BASKET = empty("prop_basket")
bm2 = mat("basket_m", (0.85, 0.15, 0.18), gloss=0.3)
o = ST.bx("prop_basket_bot", (0, 0, 0), (0.46, 0.32, 0.02), bm2, 0.004); o.parent = BASKET; o.location = (0, 0, 0.01)
for (x_, y_, w_, d_) in ((0, 0.16, 0.46, 0.02), (0, -0.16, 0.46, 0.02), (0.23, 0, 0.02, 0.32), (-0.23, 0, 0.02, 0.32)):
    o = ST.bx("prop_basket_side", (0, 0, 0), (w_, d_, 0.22), bm2, 0.004); o.parent = BASKET; o.location = (x_, y_, 0.11)
o = ST.bx("prop_basket_handle", (0, 0, 0), (0.03, 0.3, 0.02), mat("basket_h", (0.2, 0.2, 0.22)), 0.004); o.parent = BASKET; o.location = (0, 0, 0.3)

# ---- 釣瓶落とし：天井からロープでぶらさがる、大きな頭。ぼさぼさの髪。顔は頭の前にはる絵（face_tsurube_*.png）。原点＝頭の中心
TSKIN = mat("tsurube_skin", (0.86, 0.66, 0.48)); THAIR = mat("tsurube_hair", (0.16, 0.13, 0.12)); TROPE = mat("tsurube_rope", (0.72, 0.6, 0.38))
TSURUBE = empty("tsurube_r"); TR = 0.42
o = sph("tsurube_head", TR, TSKIN, (1.0, 0.92, 1.05)); o.parent = TSURUBE
rrt = __import__("random").Random(7)
for k in range(26):                                                    # ぼさぼさの髪（上と、うしろ）
    a_ = rrt.uniform(0, 6.28); b_ = rrt.uniform(0.35, 1.45)
    if math.sin(a_) > 0.55 and b_ < 0.9: continue                          # 顔の前はあける
    d_ = V((math.cos(b_) * math.cos(a_), math.cos(b_) * math.sin(a_), math.sin(b_)))
    o = sph("tsurube_hairs", 0.11, THAIR, (0.7, 0.7, 1.7)); o.parent = TSURUBE; o.location = d_ * (TR * 1.0)
    o.rotation_euler = d_.to_track_quat("Z", "Y").to_euler()
for sd in (-1, 1):
    o = sph("tsurube_ear", 0.07, TSKIN, (0.5, 0.8, 1.1)); o.parent = TSURUBE; o.location = (TR * 0.98 * sd, 0.0, -0.02)
TSURUBE_FM, _ = T.decal_mat("tsurube_facem", AY("face_tsurube_base.png"))
dc = face_sphere("dec_tsurube", TSURUBE_FM, TR * 0.94 + 0.006, (0, 0, 0), 58, 46); dc.parent = TSURUBE
dc.scale = (1.0, 1.0, 1.05)
TROPE_O = cyl("tsurube_ropeo", 0.025, 1.0, TROPE, 10)                    # 頭の上から天井まで（stage でのばす）
HOLE = empty("prop_hole")                                                # 天井の穴（はずれた天井板）
bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "prop_hole_p"; o.scale = (0.6, 0.6, 1); o.data.materials.append(mat("hole_m", (0.03, 0.03, 0.04))); o.parent = HOLE
o = ST.bx("prop_hole_tile", (0, 0, 0), (0.6, 0.6, 0.02), mat("tile_m", (0.88, 0.88, 0.86)), 0.004); o.parent = HOLE; o.location = (0.35, 0.1, -0.35); o.rotation_euler = (math.radians(70), 0, math.radians(20))
# ---- 小物：木の桶（釣瓶）と、桶のロープ／年越しそば（冷蔵・１人前）
BUCKET = empty("prop_bucket")
bw = mat("bucket_m", (0.62, 0.42, 0.22)); bb = mat("bucket_band", (0.25, 0.22, 0.2), gloss=0.5)
o = cyl("prop_bucket_body", 0.13, 0.2, bw, 20); o.parent = BUCKET; o.location = (0, 0, 0.1)
for z_ in (0.04, 0.16):
    o = cyl("prop_bucket_band", 0.134, 0.02, bb, 20); o.parent = BUCKET; o.location = (0, 0, z_)
o = ST.bx("prop_bucket_bar", (0, 0, 0), (0.3, 0.03, 0.03), bw, 0.006); o.parent = BUCKET; o.location = (0, 0, 0.3)
for sd in (-1, 1):
    o = ST.bx("prop_bucket_arm", (0, 0, 0), (0.03, 0.03, 0.14), bw, 0.006); o.parent = BUCKET; o.location = (0.135 * sd, 0, 0.23)
BROPE = cyl("prop_brope", 0.012, 1.0, TROPE, 8)                           # 桶の取っ手から天井まで（stage でのばす）
SOBA = empty("prop_soba")
o = ST.bx("prop_soba_tray", (0, 0, 0), (0.2, 0.14, 0.035), mat("soba_tray", (0.12, 0.12, 0.14)), 0.006); o.parent = SOBA; o.location = (0, 0, 0.018)
o = ST.bx("prop_soba_noodle", (0, 0, 0), (0.15, 0.09, 0.03), mat("soba_n", (0.55, 0.48, 0.42)), 0.01); o.parent = SOBA; o.location = (0.015, 0, 0.04)
o = ST.bx("prop_soba_lid", (0, 0, 0), (0.205, 0.145, 0.03), clear_mat("soba_lid", (0.9, 0.95, 1.0), 0.25), 0.008); o.parent = SOBA; o.location = (0, 0, 0.05)
o = ST.bx("prop_soba_label", (0, 0, 0), (0.08, 0.05, 0.004), mat("soba_label", (0.85, 0.15, 0.15)), 0.002); o.parent = SOBA; o.location = (-0.05, 0.02, 0.067)
o = sph("prop_soba_ebi", 0.025, mat("soba_ebi", (0.95, 0.5, 0.25)), (1.8, 0.7, 0.6)); o.parent = SOBA; o.location = (0.03, -0.01, 0.06)

# ---- 一本だたら：一本足で、目がひとつの、山のかじ屋。白いひげ・はちまき・革の前かけ・わらじ。顔は体の前にはる絵（face_ippon_*.png）。原点＝足もと
ISKIN = mat("ippon_skin", (0.62, 0.38, 0.26)); IBAND = mat("ippon_band", (0.92, 0.92, 0.9)); IAPRON = mat("ippon_apron", (0.35, 0.22, 0.14))
ISTRAW = mat("ippon_straw", (0.85, 0.72, 0.42)); IGLASS = mat("ippon_glass", (0.15, 0.15, 0.18), gloss=0.8); ILENS = clear_mat("ippon_lens", (0.85, 0.95, 1.0), 0.18)
IPPON_POSES = {"idle": ((-0.5, 0.1, 0.85), (0.5, 0.1, 0.85)), "reach": ((-0.3, 0.65, 1.1), (0.5, 0.1, 0.85)), "proud": ((-0.62, 0.0, 1.65), (0.62, 0.0, 1.65)),
               "cry": ((-0.2, 0.48, 1.32), (0.2, 0.48, 1.32)), "hold": ((-0.18, 0.5, 1.0), (0.18, 0.5, 1.0))}
IPPON, IPPON_FACE, IPPON_GLS = {}, {}, {}
IC = V((0, 0, 1.25)); IR = 0.42
def glasses(nm, parent, loc):
    g = empty(nm); g.parent = parent; g.location = loc
    for sx in (0.0, 0.23):                                                  # 目は１つなので、左のレンズが目の前（右のレンズは、ほおの上）
        bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.01, major_segments=24); r = bpy.context.object
        r.name = nm + "_rim"; r.data.materials.append(IGLASS); r.parent = g; r.location = (sx, 0, 0); r.rotation_euler = (math.radians(90), 0, 0)
    o = ST.bx(nm + "_bridge", (0, 0, 0), (0.06, 0.01, 0.01), IGLASS); o.parent = g; o.location = (0.115, 0, 0.02)
    for sx, ex in ((-0.085, -0.33), (0.315, 0.4)):
        o = ST.bx(nm + "_temple", (0, 0, 0), (0.01, 0.3, 0.01), IGLASS); o.parent = g; o.location = (sx if sx < 0 else sx, -0.15, 0.0)
    return g
for pn, (hr, hl) in IPPON_POSES.items():
    nm = "ippon_" + pn; r_ = empty(nm)
    o = sph(nm + "_body", IR, ISKIN, (1.0, 1.0, 1.1)); o.parent = r_; o.location = IC
    bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.04, major_segments=32); t = bpy.context.object
    t.name = nm + "_band"; t.data.materials.append(IBAND); t.parent = r_; t.location = IC + V((0, 0, 0.3))
    for k in range(5):
        o = sph(nm + "_hair", 0.07, mat("ippon_hair", (0.95, 0.95, 0.93)), (0.7, 0.7, 1.4)); o.parent = r_; o.location = IC + V((0.08 * (k - 2), -0.05, 0.43))
    o = ST.bx(nm + "_apron", (0, 0, 0), (0.46, 0.06, 0.42), IAPRON, 0.02); o.parent = r_; o.location = (0, 0.25, 0.7)
    o = cyl(nm + "_leg", 0.09, 0.78, ISKIN, 12); o.parent = r_; o.location = (0, 0, 0.42)
    o = sph(nm + "_foot", 0.12, ISKIN, (1.0, 1.5, 0.55)); o.parent = r_; o.location = (0, 0.07, 0.07)
    o = ST.bx(nm + "_waraji", (0, 0, 0), (0.2, 0.36, 0.03), ISTRAW, 0.01); o.parent = r_; o.location = (0, 0.07, 0.015)
    for sd, hand in ((-1, hr), (1, hl)):
        a_ = limb(nm + "_arm", (0.38 * sd, 0.0, 1.25), hand, 0.05, ISKIN); a_.parent = r_
        g_ = sph(nm + "_hand", 0.075, ISKIN, (1, 1, 1.1)); g_.parent = r_; g_.location = hand
    fm, _ = T.decal_mat(nm + "_facem", AY("face_ippon_base.png"))
    dc = face_sphere("dec_" + nm, fm, IR + 0.006, IC, 52, 44); dc.parent = r_
    IPPON[pn], IPPON_FACE[pn], IPPON_GLS[pn] = r_, fm, glasses(nm + "_gls", r_, IC + V((0, IR + 0.05, 0.07)))

# ---- 小物：鏡餅・定規・老眼鏡（カウンターの上）・金づち・鉄の呼び鈴
KAGAMI = empty("prop_kagami")
o = ST.bx("prop_kagami_base", (0, 0, 0), (0.24, 0.24, 0.1), mat("kagami_wood", (0.85, 0.7, 0.45)), 0.008); o.parent = KAGAMI; o.location = (0, 0, 0.05)
o = sph("prop_kagami_m1", 0.11, mat("mochi_m", (0.98, 0.97, 0.94)), (1, 1, 0.5)); o.parent = KAGAMI; o.location = (0, 0, 0.14)
o = sph("prop_kagami_m2", 0.08, mat("mochi_m", (0.98, 0.97, 0.94)), (1, 1, 0.5)); o.parent = KAGAMI; o.location = (0, 0, 0.2)
o = sph("prop_kagami_orange", 0.045, mat("daidai_m", (0.98, 0.55, 0.1), gloss=0.4)); o.parent = KAGAMI; o.location = (0, 0, 0.26)
o = sph("prop_kagami_leaf", 0.03, mat("leaf_m", (0.2, 0.55, 0.25)), (1.4, 0.6, 0.3)); o.parent = KAGAMI; o.location = (0.03, 0, 0.3)
RULER = ST.bx("prop_ruler", (0, 0, 0), (0.6, 0.04, 0.006), mat("ruler_m", (0.97, 0.9, 0.35)), 0.002)
for k in range(13):
    o = ST.bx("prop_ruler_tick", (0, 0, 0), (0.004, 0.015 if k % 2 else 0.025, 0.002), mat("tick_m", (0.1, 0.1, 0.1))); o.parent = RULER; o.location = (-0.28 + 0.0467 * k, 0.012, 0.004)
GLS2 = empty("prop_glasses2"); _g = glasses("prop_glasses2_g", GLS2, V((0, 0, 0.02)))
HAMMER = empty("prop_hammer")
o = cyl("prop_hammer_h", 0.015, 0.35, mat("hammer_wood", (0.6, 0.42, 0.25)), 10); o.parent = HAMMER; o.location = (0, 0, 0.175)
o = ST.bx("prop_hammer_head", (0, 0, 0), (0.14, 0.05, 0.05), mat("hammer_iron", (0.3, 0.3, 0.32), gloss=0.6), 0.008); o.parent = HAMMER; o.location = (0, 0, 0.36)
BELL = empty("prop_bell")
o = sph("prop_bell_b", 0.06, mat("bell_iron", (0.22, 0.22, 0.24), gloss=0.7), (1, 1, 1.1)); o.parent = BELL; o.location = (0, 0, 0.06)
bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.007); o = bpy.context.object; o.name = "prop_bell_ring"; o.data.materials.append(mat("bell_iron", (0.22, 0.22, 0.24))); o.parent = BELL; o.location = (0, 0, 0.13); o.rotation_euler = (math.radians(90), 0, 0)
o = ST.bx("prop_bell_slit", (0, 0, 0), (0.08, 0.004, 0.01), mat("bell_slit", (0.02, 0.02, 0.02))); o.parent = BELL; o.location = (0, 0.06, 0.04)
o = ST.bx("prop_bell_cord", (0, 0, 0), (0.02, 0.02, 0.12), mat("bell_cord", (0.8, 0.15, 0.15))); o.parent = BELL; o.location = (0, 0, 0.2)

ORANGE = sph("prop_orange", 0.045, mat("daidai_m2", (0.98, 0.55, 0.1), gloss=0.4))                   # 床にころがった、鏡餅のみかん
# ---- 山姥：白い長い髪の、背中のまがったおばあさん。こげ茶の着物・わらの帯。顔は頭の前にはる絵（face_ymb_*.png）。原点＝足もと。顔の高さ 1.42
YKIM = mat("yama_kimono", (0.42, 0.22, 0.16)); YSKIN2 = mat("yama_skin", (0.9, 0.78, 0.64)); YHAIR = mat("yama_hair", (0.93, 0.93, 0.9)); YOBI = mat("yama_obi", (0.72, 0.6, 0.35))
KBL = mat("knife_blade", (0.58, 0.62, 0.68), gloss=0.9); KHD = mat("knife_handle", (0.55, 0.36, 0.2))
YAMA_POSES = {"idle": ((-0.24, 0.1, 0.95), (0.24, 0.1, 0.95)), "slam": ((-0.2, 0.5, 1.05), (0.2, 0.5, 1.05)), "knife": ((-0.3, 0.3, 1.55), (0.24, 0.1, 0.95)),
              "sharpen": ((-0.15, 0.45, 0.62), (0.12, 0.5, 0.6)), "proud": ((-0.36, 0.1, 1.6), (0.36, 0.1, 1.6)), "cry": ((-0.1, 0.24, 1.38), (0.1, 0.24, 1.38)),
              "give": ((-0.14, 0.42, 1.12), (0.14, 0.42, 1.12))}
YAMA, YAMA_FACE, YAMA_KNIFE = {}, {}, {}
YAHC = V((0, 0.06, 1.42)); YAHR = 0.17
def knife(name, s_=1.0, m_=None):
    e = empty(name)
    o = ST.bx(name + "_bl", (0, 0, 0), (0.045 * s_, 0.006, 0.17 * s_), m_ or KBL, 0.004); o.parent = e; o.location = (0, 0, 0.1 * s_)
    o = ST.bx(name + "_hd", (0, 0, 0), (0.03 * s_, 0.022, 0.1 * s_), KHD, 0.006); o.parent = e; o.location = (-0.006, 0, -0.04 * s_)
    return e
for pn, (hr, hl) in YAMA_POSES.items():
    nm = "yama_" + pn; r_ = empty(nm)
    bpy.ops.mesh.primitive_cone_add(radius1=0.3, radius2=0.17, depth=1.05, vertices=24); o = bpy.context.object
    o.name = nm + "_kimono"; o.data.materials.append(YKIM); o.parent = r_; o.location = (0, 0, 0.53)
    o = sph(nm + "_back", 0.2, YKIM, (1.05, 0.9, 0.9)); o.parent = r_; o.location = (0, -0.02, 1.13)          # まがった背中
    o = cyl(nm + "_obi", 0.205, 0.09, YOBI, 24); o.parent = r_; o.location = (0, 0, 0.82)
    o = sph(nm + "_head", YAHR, YSKIN2); o.parent = r_; o.location = YAHC
    o = sph(nm + "_hairtop", YAHR * 1.04, YHAIR, (1.02, 0.95, 0.85)); o.parent = r_; o.location = YAHC + V((0, -0.075, 0.05))
    for k in range(11):                                                     # ぼさぼさの長い白髪（うしろと横）
        a_ = math.radians(-100 + 20 * k)
        o = sph(nm + "_hair", 0.06, YHAIR, (0.7, 0.7, 3.6)); o.parent = r_
        o.location = YAHC + V((0.17 * math.sin(a_), -0.11 * math.cos(a_) - 0.07, -0.22)); o.rotation_euler = (math.radians(12) * math.cos(a_), math.radians(-14) * math.sin(a_), 0)
    for sd, hand in ((-1, hr), (1, hl)):
        a_ = limb(nm + "_arm", (0.2 * sd, 0.04, 1.18), hand, 0.045, YKIM); a_.parent = r_
        g_ = sph(nm + "_hand", 0.045, YSKIN2); g_.parent = r_; g_.location = hand
    kn = knife(nm + "_knife", 1.3); kn.parent = r_; kn.location = V(hr) + V((0, 0.02, 0.1))
    if pn == "sharpen": kn.location = V(hr) + V((0.08, 0.1, -0.02)); kn.rotation_euler = (math.radians(80), 0, math.radians(20))
    YAMA_KNIFE[pn] = kn
    fm, _ = T.decal_mat(nm + "_facem", AY("face_ymb_base.png"))
    dc = face_sphere("dec_" + nm, fm, YAHR + 0.004, YAHC, 56, 40); dc.parent = r_
    YAMA[pn], YAMA_FACE[pn] = r_, fm

# ---- 小物：新聞紙にならべた、小さな包丁12本（柄に名前）・砥石（レイの私物）・割れた砥石・包んだ包丁・店の包丁（１本）・「休憩中」の札・七草がゆの鍋と茶わん・手紙・火花
NEWS = mat("news_m", (0.86, 0.85, 0.8)); NEWSL = mat("news_l", (0.35, 0.35, 0.37)); TAGW = mat("knife_tag", (0.98, 0.97, 0.92))
KNIVES = empty("prop_knives")
o = ST.bx("prop_knives_news", (0, 0, 0), (0.62, 0.42, 0.004), NEWS); o.parent = KNIVES; o.location = (0, 0, 0.002)
for k in range(7):
    o = ST.bx("prop_knives_line", (0, 0, 0), (0.5, 0.012, 0.001), NEWSL); o.parent = KNIVES; o.location = (0, -0.17 + 0.055 * k, 0.0045)
for k in range(12):                                                         # 12本、扇のように
    kn = knife("prop_knives_k", 0.95); kn.parent = KNIVES
    x = -0.25 + 0.045 * k; kn.location = (x, 0.02 + 0.01 * (k % 2), 0.012); kn.rotation_euler = (math.radians(90), 0, math.radians(8 * (k - 5.5)))
    o = ST.bx("prop_knives_tag", (0, 0, 0), (0.024, 0.004, 0.03), TAGW); o.parent = kn; o.location = (-0.006, 0.013, -0.04)
WHET = empty("prop_whet")
o = ST.bx("prop_whet_cloth", (0, 0, 0), (0.32, 0.16, 0.006), mat("whet_cloth", (0.3, 0.45, 0.75))); o.parent = WHET; o.location = (0, 0, 0.003)
o = ST.bx("prop_whet_stone", (0, 0, 0), (0.21, 0.07, 0.03), mat("whet_stone", (0.55, 0.42, 0.34)), 0.004); o.parent = WHET; o.location = (0, 0, 0.021)
o = ST.bx("prop_whet_wet", (0, 0, 0), (0.18, 0.055, 0.001), clear_mat("whet_water", (0.7, 0.8, 0.95), 0.35)); o.parent = WHET; o.location = (0, 0, 0.037)
kn = knife("prop_whet_knife", 1.0); kn.parent = WHET; kn.location = (0.02, 0.0, 0.045); kn.rotation_euler = (math.radians(80), 0, math.radians(75))
BROKEN = empty("prop_broken")
for sd in (-1, 1):
    o = ST.bx("prop_broken_half", (0, 0, 0), (0.1, 0.07, 0.03), mat("whet_stone2", (0.45, 0.45, 0.48)), 0.004); o.parent = BROKEN
    o.location = (0.07 * sd, 0.01 * sd, 0.015); o.rotation_euler = (0, 0, math.radians(12 * sd))
WRAP = empty("prop_wrap")                                                   # 新聞紙で包んだ包丁
o = ST.bx("prop_wrap_p", (0, 0, 0), (0.08, 0.32, 0.03), NEWS, 0.01); o.parent = WRAP; o.location = (0, 0, 0.015)
o = ST.bx("prop_wrap_l", (0, 0, 0), (0.081, 0.012, 0.031), NEWSL); o.parent = WRAP; o.location = (0, 0.05, 0.015)
KPACK = empty("prop_kpack")                                                 # 売り場の包丁（１本・パック）
o = ST.bx("prop_kpack_card", (0, 0, 0), (0.12, 0.01, 0.34), mat("kpack_card", (0.95, 0.75, 0.15))); o.parent = KPACK; o.location = (0, 0, 0.17)
kn = knife("prop_kpack_k", 1.2); kn.parent = KPACK; kn.location = (0, 0.015, 0.15)
o = ST.bx("prop_kpack_band", (0, 0, 0), (0.121, 0.011, 0.05), mat("kpack_band", (0.85, 0.1, 0.12))); o.parent = KPACK; o.location = (0, 0.001, 0.31)
PLATE = empty("prop_plate")                                                 # 「休憩中」の札
bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "prop_plate_face"; o.scale = (0.2, 0.1, 1); o.rotation_euler = (math.radians(75), 0, 0)
pm_, _ = T.decal_mat("plate_m", AY("plate_kyukei.png")); o.data.materials.append(pm_); o.parent = PLATE; o.location = (0, -0.012, 0.055)
o = ST.bx("prop_plate_back", (0, 0, 0), (0.21, 0.01, 0.11), mat("plate_back", (0.2, 0.5, 0.3))); o.parent = PLATE; o.location = (0, 0.012, 0.054); o.rotation_euler = (math.radians(-15), 0, 0)
POT = empty("prop_pot")                                                     # 七草がゆの土鍋と、茶わん２つ
o = cyl("prop_pot_b", 0.14, 0.11, mat("pot_m", (0.35, 0.25, 0.2)), 28); o.parent = POT; o.location = (0, 0, 0.055)
o = cyl("prop_pot_kayu", 0.125, 0.01, mat("kayu_m", (0.97, 0.96, 0.9)), 28); o.parent = POT; o.location = (0, 0, 0.105)
rrk = __import__("random").Random(7)
for k in range(22):
    a_ = rrk.uniform(0, 6.28); r = 0.11 * math.sqrt(rrk.random())
    o = sph("prop_pot_herb", 0.012, mat("herb_m", (0.25, 0.62, 0.25))); o.parent = POT; o.location = (r * math.cos(a_), r * math.sin(a_), 0.11)
for sd in (-1, 1):
    o = cyl("prop_pot_bowl", 0.06, 0.05, mat("bowl_m", (0.96, 0.95, 0.92)), 20); o.parent = POT; o.location = (0.24 * sd, -0.05, 0.025)
    o = cyl("prop_pot_bk", 0.052, 0.006, mat("kayu_m2", (0.97, 0.96, 0.9)), 20); o.parent = POT; o.location = (0.24 * sd, -0.05, 0.05)
    o = sph("prop_pot_bh", 0.01, mat("herb_m2", (0.25, 0.62, 0.25))); o.parent = POT; o.location = (0.24 * sd, -0.05, 0.055)
LETTER = ST.bx("prop_letter", (0, 0, 0), (0.2, 0.14, 0.003), mat("letter_m", (0.99, 0.97, 0.9)))
SPARK = empty("prop_spark")                                                 # 研ぐときの火花
for k in range(14):
    o = sph("prop_spark_d", 0.012, mat("spark_m", (1.0, 0.85, 0.3)), (1, 1, 3)); o.parent = SPARK
    a_ = rrk.uniform(-1.2, 1.2); r = rrk.uniform(0.05, 0.3); o.location = (r * math.sin(a_), -r * math.cos(a_) * 0.4, 0.05 + r * 0.5); o.rotation_euler = (0, a_, 0)
STONE = ST.bx("prop_stone", (0, 0, 0), (0.6, 0.35, 0.05), mat("stone_m", (0.6, 0.6, 0.6)), 0.01)    # 入り口の敷石

# ---- 次回予告：八本足の、大きなクモの影（土蜘蛛のシルエット。ショート・長編とも未使用）
TALL = empty("tall"); SIL = mat("sil_black", (0.02, 0.02, 0.03))
o = sph("tall_body", 0.38, SIL, (1.0, 1.2, 0.8)); o.parent = TALL; o.location = (0, -0.2, 0.75)
o = sph("tall_head", 0.22, SIL); o.parent = TALL; o.location = (0, 0.3, 0.8)
for sd in (-1, 1):
    for k in range(4):
        a_ = limb("tall_leg", (0.2 * sd, 0.2 - 0.15 * k, 0.8), (0.75 * sd, 0.5 - 0.35 * k, 1.35), 0.03, SIL)
        b_ = limb("tall_leg2", (0.75 * sd, 0.5 - 0.35 * k, 1.35), (1.05 * sd, 0.6 - 0.45 * k, 0.0), 0.025, SIL); a_.parent = TALL; b_.parent = TALL
    for k in range(2):
        o = sph("tall_eye", 0.03, mat("sil_eye", (0.95, 0.3, 0.3))); o.parent = TALL; o.location = (0.06 * sd + 0.04 * k * sd, 0.5, 0.88 + 0.05 * k)
REGOFF = empty("prop_regoff")                                              # 新しいレジ（左のレジ）の画面を消す黒い板
bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = "prop_regoff_p"; o.scale = (0.33, 0.23, 1); o.data.materials.append(mat("regoff_m", (0.02, 0.02, 0.03))); o.parent = REGOFF
REGOFF.location = (1.05, 2.788, 1.335); REGOFF.rotation_euler = (math.radians(90 - 15), 0, 0)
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
BLOBS = {k: blob("blob_" + k, {"azu": 0.35, "kama": 0.35, "tsuku": 0.4, "sune": 0.3}.get(k, 0.45)) for k in ("rei", "shin", "azu", "kama", "tsuku", "sune")}
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("rei_", "shin_", "azu_", "kama_", "tall")): o.visible_shadow = False
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("ceil", "wL", "wR", "wB", "sky", "hous", "tube", "fronttop", "sign", "outside", "pole", "fridgebody")): o.visible_shadow = False
AN.DYN_SCALE.update({o.name for o in PROPS}); AN.DYN_SCALE.add("tsurube_ropeo")

# ================================================================ 工程を適用
AN.capture()
LINE_OBJS = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(
    ("floor", "ceil", "wL", "wR", "wB", "sky", "outside", "tube", "sign", "poster", "pline", "fridgeback", "blob", "hidden_", "prop_coin", "prop_beans_b", "prop_yen1", "prop_floorc", "prop_dropc", "prop_tear"))]
AN.bake_scale(LINE_OBJS)
def lw(o):
    n = o.name
    if n.startswith(("rei_", "shin_")): return 0.0045
    if n.startswith(("azu_", "kama_", "tsuku_", "sune_", "tsurube_", "ippon_", "yama_")): return 0.0045
    if n.startswith("tall"): return 0.0
    if n.startswith("prop_"): return 0.003
    if n.startswith(("shelfitems", "bottles", "cigs", "gtag", "grail")): return 0.0025
    return 0.006
AN.apply(STAGE, LINE_OBJS, by_name=lw)
AZU_FACE = {pn: bpy.data.materials["azu_%s_facemat" % pn] for pn in AZU}
KAMA_FACE = {pn: bpy.data.materials["kama_%s_facemat" % pn] for pn in KAMA}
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

HEAD_Z = {"rei": 1.44, "shin": 1.57, "azu": 1.57, "kama": 1.57, "tomei": 1.6, "tall": 1.6, "tsuku": 0.7, "sune": 0.43, "tsurube": 0.0, "ippon": 1.25, "yama": 1.42}   # モデルの中での頭の高さ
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
    hz = HEAD_Z[who] if who != "sune" else {"idle": 0.43, "beg": 0.58, "curl": 0.2}.get(c.get("pose", "idle"), 0.43)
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
    c = STATE.get("azu")
    for pn, r_ in AZU.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.82); c.setdefault("bow", 12)
            r_.matrix_world = char_M("azu", c); set_face(AZU_FACE[pn], AY("face_azuki_%s.png" % c.get("face", "base")))
    # 透明人間（第1話と同じ見せ方）
    c = STATE.get("kama")
    for pn, r_ in KAMA.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            c.setdefault("scale", 0.86)
            r_.matrix_world = char_M("kama", c); set_face(KAMA_FACE[pn], AY("face_kama_%s.png" % c.get("face", "base")))
    c = STATE.get("tsuku")
    for pn, r_ in TSUKU.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            r_.matrix_world = char_M("tsuku", c); set_face(TSUKU_FACE[pn], AY("face_tsuku_%s.png" % c.get("face", "base")))
            TSUKU_DRAWER[pn].location = (0, 0.02 + (0.2 if c.get("drawer") else 0.0), 0.46)
            TSUKU_LABEL[pn].hide_render = not c.get("label")
    c = STATE.get("sune")
    for key, r_ in SUNE.items():
        on = c is not None and (c.get("pose", "idle"), c.get("wet", True)) == key; show(r_, on)
        if on:
            r_.matrix_world = char_M("sune", c); set_face(SUNE_FACE[key], AY("face_sune_%s.png" % c.get("face", "base")))
    c = STATE.get("tsurube")
    show(TSURUBE, c is not None); TROPE_O.hide_render = c is None
    if c:
        TSURUBE.matrix_world = char_M("tsurube", c); set_face(TSURUBE_FM, AY("face_tsurube_%s.png" % c.get("face", "base")))
        top = c.get("z", 2.2) + TR * 1.05 * c.get("scale", 1.0); L_ = max(0.05, 2.8 - top)
        TROPE_O.location = (c["p"][0], c["p"][1], top + L_ / 2); TROPE_O.scale = (1, 1, L_); TROPE_O.rotation_euler = (0, 0, 0)
    c = STATE.get("ippon")
    for pn, r_ in IPPON.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on:
            r_.matrix_world = char_M("ippon", c); set_face(IPPON_FACE[pn], AY("face_ippon_%s.png" % c.get("face", "base")))
            for o in [IPPON_GLS[pn]] + list(IPPON_GLS[pn].children_recursive): o.hide_render = not c.get("glasses")
        else:
            for o in [IPPON_GLS[pn]] + list(IPPON_GLS[pn].children_recursive): o.hide_render = True
    c = STATE.get("yama")
    for pn, r_ in YAMA.items():
        on = c is not None and c.get("pose", "idle") == pn; show(r_, on)
        if on: r_.matrix_world = char_M("yama", c); set_face(YAMA_FACE[pn], AY("face_ymb_%s.png" % c.get("face", "base")))
        for o in [YAMA_KNIFE[pn]] + list(YAMA_KNIFE[pn].children_recursive): o.hide_render = not (on and c.get("knife"))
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
            loc = {"R": V((-0.13, 0.44, 1.32)), "hold": V((0, 0.36, 1.18)), "give": V((0, 0.5, 1.3)), "slam": V((-0.12, 0.5, 0.99)), "box": V((0, 0.46, 1.02)), "grab": V((0, 0.58, 1.0)), "tgrab": V((0, 0.56, 0.64)), "ihold": V((0, 0.55, 0.95))}[part]
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, "X")
        else:
            o.matrix_world = Matrix.Translation(V(where[:3])) @ Matrix.Rotation(math.radians(where[3] if len(where) > 3 else 0), 4, "Z")
    pr = sp.get("props", {})
    for o in [REGOFF] + list(REGOFF.children_recursive): o.hide_render = not pr.get("regoff")
    br = pr.get("brope")                                                  # 桶のロープ：(x, y, 下のはしの高さ)
    BROPE.hide_render = br is None
    if br: L_ = max(0.05, 2.8 - br[2]); BROPE.location = (br[0], br[1], br[2] + L_ / 2); BROPE.scale = (1, 1, L_)
    for o, key in ((ANPAN, "anpan"), (BAG, "bag"), (BEANS, "beans"), (YEN1S, "yen1s"), (FLOORC, "floorc"), (DROPC, "dropc"), (TRAY, "tray"), (CBOX, "cbox"), (CAKE, "cake"), (CAKECUT, "cakecut"), (PLATES, "plates"), (BUN, "bun"), (PLUG, "plug"), (MAT, "mat"), (SIGN, "sign"), (MOP, "mop"), (BASKET, "basket"), (BUCKET, "bucket"), (SOBA, "soba"), (HOLE, "hole"), (KAGAMI, "kagami"), (RULER, "ruler"), (GLS2, "glasses"), (HAMMER, "hammer"), (BELL, "bell"), (ORANGE, "orange"), (KNIVES, "knives"), (WHET, "whet"), (BROKEN, "broken"), (WRAP, "wrap"), (KPACK, "kpack"), (PLATE, "plate"), (POT, "pot"), (LETTER, "letter"), (SPARK, "spark"), (STONE, "stone")):
        place_prop(o, pr.get(key))
    cn = pr.get("coins")
    for k, o in enumerate(COINS):
        o.hide_render = cn is None
        if cn is not None: o.location = (cn[0] + 0.03 * (k // 5 - 1), cn[1], cn[2] + 0.004 * (k % 5) + 0.002)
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
    bk = "yama" if STATE.get("yama") else "ippon" if STATE.get("ippon") else "tsurube" if STATE.get("tsurube") else "sune" if STATE.get("sune") else "tsuku" if STATE.get("tsuku") else ("kama" if STATE.get("kama") else "azu"); bc = STATE.get(bk)
    if bc and mode in ("curse", "dark", "dim", "uv"):
        GLOW.location = char_M(bk, bc) @ V((0, 0.4, 1.3))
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
    for who in ("rei", "shin", "azu", "kama", "tomei", "tall", "yama"):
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
