"""
real_pov1.py ― 別軸の短尺実験「リアルな深夜コンビニPOV」第1案（2027-01-02 本人指示）
  本編（ブロック調）とは別。レジに立つ店員の目線（1.6m）。窓の外に巨大な顔（大首）が現れ、
  棚・窓枠・人の背丈の基準があるまま迫り、ガラスの寸前で止まる。最後は静かに離れる。
  0〜1秒 異常 / 2〜6秒 距離が縮む（加速） / 6〜10秒 緊張のピーク（寸前停止・目が動く・ガラスがくもる） / 10〜12秒 解放
  使い方：
    blender python real_pov1.py --still 0.8,5.0,8.5 [--res 0.5]   キーフレームの静止画（frames_RPOV1_key）
    blender python real_pov1.py [--res 1.0]                        本番（frames_RPOV1、すでにあるコマは飛ばす）
  素材はすべてこのスクリプトで作る（外部の素材・作品は使わない）。
"""
import os, sys, math, random
import bpy
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
RES = float(arg("--res", "1.0")); STILL = arg("--still"); SAMPLES = int(arg("--samples", "16"))
FPS = 24; DUR = 12.0; N = int(DUR * FPS)
random.seed(7)

# ---------------------------------------------------------------- 時間の設計
T_APPEAR = 0.35      # 顔が見える（遠く・暗がり）
# ブランコのように「ぐん、ぐん、ぐん」：予兆 → 第1段 → 第2段 → 第3段。動く時間も間も、だんだん短く（2027-01-02 本人指示）
STAGES = [(2.0, 1.2, 62.0, 40.0), (3.8, 0.85, 40.0, 21.0), (5.05, 0.55, 21.0, None)]   # (開始, 長さ, から, まで)
T_STOP = 5.6         # ガラスの寸前で止まる（第3段の終わり）
T_MOVE0 = 2.0
T_EYES = 7.2         # 目がこちらへ動く
T_FOG = 7.9          # ガラスがくもる（息）
T_BACK = 10.0        # 離れていく
Y_GLASS = 7.0
R_HEAD = 5.5         # 頭の高さ 約10m：窓（2.2m）よりずっと大きい
Y_FAR = 62.0
Y_NEAR = Y_GLASS + R_HEAD * 1.02 + 0.08
def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def surge(u):   # ぐん：出だしが速く、最後に少し行きすぎて戻る（慣性）
    u = min(1, max(0, u)); e = 1 - (1 - u) ** 3
    return e + 0.06 * math.sin(u * math.pi) * u
def head_y(t):
    y = Y_FAR
    for a, d, y0, y1 in STAGES:
        y1 = Y_NEAR if y1 is None else y1
        if t >= a: y = y0 + (y1 - y0) * surge((t - a) / d)
    if t < T_STOP: return y + 0.15 * math.sin(t * 2.1) * (1 - smooth((t - 1.0) / 4))   # 予兆：遠くでゆらり
    if t < T_BACK: return Y_NEAR + 0.02 * math.sin((t - T_STOP) * 1.3)   # ゆっくり呼吸
    return Y_NEAR + (Y_FAR * 0.7 - Y_NEAR) * smooth((t - T_BACK) / 2.0) ** 1.6
def head_z(t):
    return 0.85 + 0.1 * math.sin(t * 0.7)

# ---------------------------------------------------------------- シーン
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = SAMPLES
for k, v in (("use_shadows", True), ("use_raytracing", True), ("shadow_ray_count", 2), ("shadow_step_count", 8)):
    try: setattr(sc.eevee, k, v)
    except Exception: pass
try:
    sc.eevee.ray_tracing_options.resolution_scale = "2"; sc.eevee.ray_tracing_options.use_denoise = True
except Exception: pass
sc.render.resolution_x = int(1080 * RES); sc.render.resolution_y = int(1920 * RES); sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.6
sc.render.image_settings.file_format = "PNG"
wd = bpy.data.worlds.new("night"); sc.world = wd; wd.use_nodes = True
bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.004, 0.006, 0.012, 1); bg.inputs[1].default_value = 1.0

def mat(name, col, rough=0.5, metal=0.0, emit=None, es=0.0, trans=0.0, ior=1.45, bump=None, alpha=1.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = trans
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.6, 0.3, 0.2)
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    if bump:   # 細かい凹凸（ノイズ）
        nt = m.node_tree; tx = nt.nodes.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = bump[0]
        tx.inputs["Detail"].default_value = 8; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump[1]
        nt.links.new(tx.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); o.data.materials.append(m); return o
def sph(name, loc, r, m, seg=48, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=r, segments=seg, ring_count=seg // 2); o = bpy.context.object
    o.name = name; o.scale = scale; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

# 床：白いタイル（つや・目地）
fl = mat("floor", (0.78, 0.78, 0.76), 0.18)
nt = fl.node_tree; b = nt.nodes["Principled BSDF"]
ck = nt.nodes.new("ShaderNodeTexBrick"); ck.inputs["Scale"].default_value = 1.0; ck.inputs["Mortar Size"].default_value = 0.012
ck.inputs["Color1"].default_value = (0.8, 0.8, 0.78, 1); ck.inputs["Color2"].default_value = (0.74, 0.75, 0.74, 1); ck.inputs["Mortar"].default_value = (0.45, 0.45, 0.45, 1)
ck.offset = 0.0
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ck.inputs["Vector"]); nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
box("floor", (0, 3, -0.05), (12, 14, 0.1), fl)
box("ceil", (0, 3, 2.85), (12, 14, 0.1), mat("ceil", (0.7, 0.7, 0.68), 0.8, bump=(60, 0.05)))
wallm = mat("wall", (0.72, 0.73, 0.70), 0.7)
box("wall_back", (0, -1.2, 1.4), (12, 0.1, 2.8), wallm)
box("wall_l", (-4.6, 3, 1.4), (0.1, 14, 2.8), wallm); box("wall_r", (4.6, 3, 1.4), (0.1, 14, 2.8), wallm)
# 窓（ガラスの壁）と窓枠・腰壁・上の帯
glass = mat("glass", (0.6, 0.7, 0.7), 0.03, alpha=0.1, ior=1.5)   # EEVEE：うすいアルファ＋反射
fog = mat("glassfog", (0.85, 0.88, 0.9), 0.35, alpha=0.0); fog.blend_method = "BLEND" if hasattr(fog, "blend_method") else None
frame = mat("frame", (0.55, 0.56, 0.58), 0.35, metal=0.9)
box("kosi", (0, Y_GLASS, 0.18), (9.2, 0.2, 0.36), mat("kosi", (0.2, 0.22, 0.24), 0.5))
box("obi", (0, Y_GLASS, 2.7), (9.2, 0.22, 0.3), mat("obi", (0.15, 0.45, 0.32), 0.5))
g = box("glass", (0, Y_GLASS, 1.44), (9.2, 0.02, 2.18), glass); g.visible_shadow = False
for x in (-4.5, -3.0, -1.5, 0.0, 1.5, 3.0, 4.5):
    box("mull%.1f" % x, (x, Y_GLASS, 1.44), (0.07, 0.1, 2.2), frame)
box("rail", (0, Y_GLASS, 1.15), (9.2, 0.06, 0.05), frame)
# ガラスのくもり（息）：顔の口の前に丸いくもり。アルファで出す
fogo = sph("fog", (0, Y_GLASS + 0.02, 1.2), 0.45, fog, 32, (1.3, 0.02, 0.8)); fogo.visible_shadow = False
# 天井の蛍光灯（パネル＋エリアライト）
tube = mat("tube", (1, 1, 1), 0.3, emit=(0.92, 0.97, 1.0), es=9.0)
for y in (0.8, 2.8, 4.8):
    for x in (-2.4, 0.0, 2.4):
        box("tube", (x, y, 2.78), (1.2, 0.2, 0.04), tube)
        bpy.ops.object.light_add(type="AREA", location=(x, y, 2.74)); L = bpy.context.object
        L.data.energy = 30; L.data.size = 1.2; L.data.size_y = 0.25; L.data.shape = "RECTANGLE"; L.data.color = (0.88, 0.97, 1.0)
# レジ（手前）：カウンター・レジの画面・トレイ
ctop = mat("counter", (0.42, 0.3, 0.2), 0.32, bump=(300, 0.02))
box("counter", (0, 0.75, 0.95), (2.6, 0.7, 0.06), ctop)
box("counter_body", (0, 0.78, 0.46), (2.6, 0.64, 0.92), mat("cbody", (0.86, 0.86, 0.84), 0.5))
box("reg_base", (-0.5, 0.55, 1.05), (0.42, 0.38, 0.14), mat("regb", (0.08, 0.08, 0.09), 0.45))
scr = box("reg_screen", (-0.5, 0.48, 1.3), (0.38, 0.03, 0.28), mat("regs", (0.05, 0.06, 0.08), 0.2, emit=(0.18, 0.42, 0.65), es=1.2), rot=(math.radians(-12), 0, 0))
box("tray", (0.15, 0.72, 0.99), (0.32, 0.22, 0.02), mat("tray", (0.1, 0.35, 0.2), 0.5))
bpy.ops.object.light_add(type="POINT", location=(-0.6, 0.4, 1.9)); W = bpy.context.object; W.data.energy = 25; W.data.color = (1.0, 0.75, 0.5); W.data.shadow_soft_size = 0.6   # レジの暖色
# 棚（左右・人の背丈の基準）：商品の箱
pal = [(0.75, 0.15, 0.12), (0.95, 0.75, 0.15), (0.15, 0.4, 0.75), (0.9, 0.9, 0.88), (0.2, 0.6, 0.3), (0.85, 0.45, 0.15), (0.55, 0.2, 0.5)]
pm = [mat("prod%d" % i, c, 0.45) for i, c in enumerate(pal)]
shm = mat("shelf", (0.85, 0.86, 0.85), 0.4, metal=0.3)
for sx in (-3.2, 3.2):
    for sy0 in (2.0,):
        box("shelf_back", (sx + (0.25 if sx < 0 else -0.25), 3.9, 0.8), (0.05, 3.6, 1.6), shm)
        for h in (0.1, 0.5, 0.9, 1.3):
            box("shelf", (sx, 3.9, h), (0.5, 3.6, 0.03), shm)
            yy = 2.2
            while yy < 5.6:
                w = random.uniform(0.12, 0.22); hh = random.uniform(0.18, 0.32)
                box("p", (sx + random.uniform(-0.05, 0.05), yy, h + 0.015 + hh / 2), (0.24, w, hh), random.choice(pm))
                yy += w + 0.02
# 中央の低い棚（遠近の基準）
for mx in (-1.7, 1.7):
    for h in (0.1, 0.55, 1.0):
        box("mid", (mx, 3.4, h), (0.5, 2.0, 0.03), shm)
    box("mid_b", (mx, 3.4, 0.6), (0.05, 2.0, 1.2), shm)
# 外：駐車場・白線・街灯・遠い木
box("lot", (0, 30, -0.06), (80, 46, 0.1), mat("asph", (0.035, 0.035, 0.04), 0.75, bump=(80, 0.15)))
for x in (-6, -3, 0, 3, 6):
    box("line", (x, 12, -0.005), (0.1, 5, 0.01), mat("linew", (0.6, 0.6, 0.58), 0.6))
box("pole", (7, 18, 3), (0.15, 0.15, 6), frame)
bpy.ops.object.light_add(type="SPOT", location=(6.5, 18, 6)); S = bpy.context.object; S.data.energy = 900; S.data.spot_size = math.radians(70)
S.data.color = (1.0, 0.82, 0.55); S.rotation_euler = (0, math.radians(8), 0)
for i in range(9):
    sph("tree", (-20 + i * 5 + random.uniform(-1, 1), 60 + random.uniform(0, 8), 3 + random.uniform(0, 2)), 3.2, mat("tree%d" % i, (0.01, 0.015, 0.012), 0.9), 16)
# 店の外の明かり（店の光が外の床にもれる）
bpy.ops.object.light_add(type="AREA", location=(0, Y_GLASS + 0.3, 2.4)); O = bpy.context.object
O.data.energy = 700; O.data.size = 8; O.data.size_y = 0.5; O.data.shape = "RECTANGLE"; O.rotation_euler = (math.radians(-60), 0, 0); O.data.color = (0.85, 0.97, 1.0)

# ---------------------------------------------------------------- 巨大な顔（大首：この作品の元の設計）
skin = mat("skin", (0.36, 0.31, 0.28), 0.6, sss=0.12, bump=(18, 0.35))
hairm = mat("hair", (0.012, 0.012, 0.014), 0.6, bump=(40, 0.4))
eyew = mat("eyew", (0.2, 0.17, 0.15), 0.08)   # 白目を見せない：くぼんだ暗い目（濡れた反射だけ）
iris = mat("iris", (0.015, 0.012, 0.01), 0.03)
lipm = mat("lip", (0.5, 0.4, 0.37), 0.5, bump=(20, 0.2))
dark = mat("mouth", (0.01, 0.005, 0.005), 0.9)
HEAD = bpy.data.objects.new("HEAD", None); sc.collection.objects.link(HEAD)
def part(o): o.parent = HEAD; return o
R = R_HEAD
# 顔：1枚のつながった皮膚（高密度の球を、顔の形に押し出し・へこませる。貼り付けの球をやめる）
def sculpt_face():
    bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 0, 0), radius=R, segments=220, ring_count=140); o = bpy.context.object; o.name = "face"
    def g(u, v, cu, cv, su, sv): return math.exp(-(((u - cu) / su) ** 2 + ((v - cv) / sv) ** 2))
    for vt in o.data.vertices:
        p = vt.co.copy(); d = p.normalized(); u, v = d.x, d.z
        front = max(0.0, -d.y) ** 1.5
        h = 0.0
        h += 0.2 * g(u, v, 0, -0.02, 0.07, 0.17) + 0.08 * g(u, v, 0, -0.16, 0.11, 0.05)          # 鼻
        h -= 0.035 * (g(u, v, -0.055, -0.17, 0.025, 0.02) + g(u, v, 0.055, -0.17, 0.025, 0.02))   # 鼻の穴
        for sx in (-1, 1):
            h -= 0.17 * g(u, v, sx * 0.3, 0.15, 0.12, 0.085)                                     # 目のくぼみ
            h += 0.05 * g(u, v, sx * 0.38, -0.08, 0.13, 0.1)                                     # ほお骨
            h += 0.025 * g(u, v, sx * 0.3, 0.03, 0.1, 0.03)                                      # 下まぶたのたるみ
            h -= 0.03 * g(u, v, sx * 0.2, -0.3, 0.04, 0.14)                                      # ほうれい線
        h += 0.06 * g(u, v, 0, 0.3, 0.55, 0.05)                                                  # まゆの骨
        h -= 0.05 * g(u, v, 0, -0.4, 0.2, 0.018)                                                 # 口の線
        h += 0.03 * g(u, v, 0, -0.36, 0.17, 0.03) + 0.035 * g(u, v, 0, -0.45, 0.15, 0.035)      # くちびる
        h += 0.05 * g(u, v, 0, -0.66, 0.16, 0.08)                                                # あご
        h += 0.004 * math.sin(u * 90 + v * 13) * math.sin(v * 70) * (1 if v > 0.35 else 0.4)      # ひたいのしわ
        k = 0.82 + 0.18 * (1 - front)                                                            # 前は平ら（顔の面）
        vt.co = d * R * (k if d.y < 0 else 0.92) + d * R * h * front
    o.data.materials.append(skin); bpy.ops.object.shade_smooth(); return o
part(sculpt_face())
part(sph("hair", (0, 0.35 * R, 0.25 * R), R * 1.08, hairm, 48, (0.92, 0.85, 1.0)))
EYES = []
for sx in (-1, 1):
    e = part(sph("eye", (sx * 0.3 * R, -0.69 * R, 0.15 * R), R * 0.1, eyew, 32, (1.15, 0.8, 0.6)))
    piv = bpy.data.objects.new("eyepiv", None); sc.collection.objects.link(piv); piv.parent = HEAD; piv.location = (sx * 0.3 * R, -0.69 * R, 0.15 * R)
    ir = sph("iris", (0, -0.07 * R, 0), R * 0.05, iris, 32, (1, 0.2, 1)); ir.parent = piv
    EYES.append(piv)
# 顔を照らす光（店の光が、近づくほど当たる）
bpy.ops.object.light_add(type="AREA", location=(0, Y_GLASS + 0.2, 2.2)); FL = bpy.context.object   # 店の光：窓から外へ（遠いほど暗い＝物理の減衰）
FL.data.size = 8; FL.data.size_y = 1.5; FL.data.shape = "RECTANGLE"; FL.data.color = (0.85, 0.97, 1.0); FL.data.energy = 900
FL.rotation_euler = (math.radians(80), 0, 0)
bpy.ops.object.light_add(type="AREA", location=(0, 40, 30)); NM = bpy.context.object   # 夜空のうすい光（遠くでも輪郭だけ見える）
NM.data.size = 40; NM.data.energy = 6000;
bpy.ops.object.light_add(type="SPOT", location=(9, 30, 9)); ST_ = bpy.context.object; ST_.data.energy = 60000; ST_.data.spot_size = math.radians(25); ST_.data.color = (1.0, 0.8, 0.55); ST_.data.shadow_soft_size = 1.0   # 道の街灯（遠くの顔の横を照らす）
NM.data.color = (0.45, 0.55, 0.8); NM.rotation_euler = (math.radians(-160), 0, 0)

# カメラ：人の目の高さ 1.6m・レジの中・少し下向き
cam = bpy.data.cameras.new("cam"); C = bpy.data.objects.new("cam", cam); sc.collection.objects.link(C); sc.camera = C
cam.lens = 18; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24 * 1.0
C.location = (0.12, -0.35, 1.6)

def pose(t):
    y, z = head_y(t), head_z(t)
    ST_.rotation_euler = (V((0.05, y, z + 1)) - ST_.location).to_track_quat("-Z", "Y").to_euler()
    near = smooth((62.0 - y) / 45.0); HEAD.location = (0.05 + 1.65 * near, y, z - 0.35 * near)   # 近づくほど、片目が窓のまん中に
    vis = t >= T_APPEAR
    for o in HEAD.children_recursive: o.hide_render = not vis
    HEAD.rotation_euler = (math.radians(4), 0, math.radians(2.5 * math.sin(t * 0.5)))
    d = max(0.0, y - Y_GLASS)
    pass
    # 目：はじめは少し下（店の中）を見て、T_EYES でこちらへ。離れるときはそのまま
    k = smooth((t - T_EYES) / 0.5)
    for i, p in enumerate(EYES):
        p.rotation_euler = (math.radians(-6 * (1 - k) + 4 * k), 0, math.radians((8 if i == 0 else -8) * (1 - k) + (i * 2 - 1) * -3 * k))
    # ガラスのくもり（息）：ふわっと出て、ゆっくり消える
    f = smooth((t - T_FOG) / 0.6) * (1 - smooth((t - T_FOG - 1.2) / 1.4)) if t < T_BACK + 0.5 else 0
    fogo.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.55 * f
    fogo.hide_render = f < 0.01
    # カメラ：息をのむ。迫るあいだはわずかに後ろへ（体が固まる）、止まった瞬間はぴたっと止める
    back = 0.02 * smooth((t - 2.0) / 0.5) + 0.03 * smooth((t - 3.8) / 0.4) + 0.05 * smooth((t - 5.05) / 0.3); back *= (1 - smooth((t - T_BACK) / 1.5))   # 段ごとに、体がのけぞる * (1 - smooth((t - T_BACK) / 1.5))
    br = 0.004 * math.sin(t * 1.6) * (1 - 0.8 * smooth((t - 5.5) / 1.0)) * (0.2 + 0.8 * smooth((t - T_BACK) / 1.0) if t > 5.5 else 1)
    C.location = (0.12, -0.35 - back, 1.6 + br)
    look = V((0.0, 8.0, 1.25 - 0.06 * smooth((t - T_MOVE0) / 4.0)))
    C.rotation_euler = (look - C.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = 18 + 1.0 * smooth((t - 5.6) / 2.5) * (1 - smooth((t - T_BACK) / 2.0))

def render(t, path):
    pose(t); tmp = path.replace(".png", "_tmp.png"); sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp, path); print("frame", path, "t=%.2f" % t, flush=True)

if STILL:
    out = os.path.join(HERE, "frames_RPOV1_key"); os.makedirs(out, exist_ok=True)
    for s in STILL.split(","):
        render(float(s), os.path.join(out, "k_%05.2f.png" % float(s)))
else:
    out = os.path.join(HERE, "frames_RPOV1"); os.makedirs(out, exist_ok=True)
    for f in range(1, N + 1):
        p = os.path.join(out, "%04d.png" % f)
        if os.path.exists(p): continue
        render((f - 1) / FPS, p)
