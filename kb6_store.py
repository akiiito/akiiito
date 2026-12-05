"""
kb6_store.py ― 第6話の店（作りなおし）。モデル化の精度を上げる：面取り、棚の値札レール、商品はアトラス貼りの1メッシュ、
  天井の照明器具、床・天井のタイル、レジまわり（中華まんスチーマー）、壁のポスター「当店の物理法則」
  build(A) を呼ぶと店ができる。返り値に、場面づくりで使うもの（ドア、ライトなど）をまとめる
"""
import bpy, bmesh, math, random
from mathutils import Vector as V
import s2_world as W
import anime6 as AN

X0, X1, Y0, Y1, ZC = -4.0, 4.0, -5.0, 4.6, 2.8
CELL = 1 / 8


def _img(path):
    return bpy.data.images.load(path, check_existing=True)


def tmat(name, path, base=None, **spec):
    """画像テクスチャのマテリアル（工程 base では base 色、tex 以降は画像）"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = _img(path); nt.links.new(tx.outputs[0], b.inputs["Base Color"])
    AN.set_spec(m, kind="solid", tex=tx.image, **({"base": base} if base else {}), **spec)
    return m


def cmat(name, col, **spec):
    m = W.mat(name, AN.lin(col), 0.5); AN.set_spec(m, kind="solid", base=col, **spec); return m


def emat(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*AN.lin(col), 1); e.inputs[1].default_value = s
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    AN.set_spec(m, kind="emit", base=col, strength=s); return m


def etex(name, path, s=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = _img(path)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = s; nt.links.new(tx.outputs[0], e.inputs[0])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    AN.set_spec(m, kind="emit_tex", tex=tx.image, strength=s); return m


def bx(name, loc, size, m, bevel=0.0, parent=None, rot=(0, 0, 0)):
    o = W.box(name, loc, size, m, rot=rot)
    if bevel:
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = "ANGLE"
        try: bv.harden_normals = False
        except Exception: pass
    if parent: o.parent = parent
    return o


def uvplane(name, x0, x1, y0, y1, z, m, tile, rot=None):
    """床・天井：ワールド座標でUVを貼る（tile[m] ごとにくり返し）"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    vs = [bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    f = bm.faces.new(vs if rot is None else vs[::-1])
    for lp in f.loops: lp[uv].uv = (lp.vert.co.x / tile, lp.vert.co.y / tile)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    return o


def wplane(name, p0, p1, z0, z1, m, tile=None, flip=False):
    """壁（p0→p1 の線分を、z0〜z1 まで立てる）"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    a, b = V((*p0, 0)), V((*p1, 0)); L = (b - a).length
    vs = [bm.verts.new((a.x, a.y, z0)), bm.verts.new((b.x, b.y, z0)), bm.verts.new((b.x, b.y, z1)), bm.verts.new((a.x, a.y, z1))]
    f = bm.faces.new(vs[::-1] if flip else vs)
    for lp in f.loops:
        d = (V((lp.vert.co.x, lp.vert.co.y, 0)) - a).length
        lp[uv].uv = ((d / tile, lp.vert.co.z / tile) if tile else (d / L, (lp.vert.co.z - z0) / (z1 - z0)))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    return o


def products(name, items, m):
    """商品をまとめて1メッシュに。items: (中心, 大きさ(x,y,z), 正面の向き 'x+'/'x-'/'y-'/'y+', アトラス番号, 形 'box'/'cyl')"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    for c, s, face, k, shape in items:
        cu, cv = (k % 8) * CELL, 1 - (k // 8 + 1) * CELL
        side = (cu + 0.01, cv + CELL - 0.02)                                  # 側面：マスの角の色
        if shape == "cyl":
            n = 12; r = s[0] / 2; h = s[2]; ring0, ring1 = [], []
            for j in range(n + 1):
                a = 2 * math.pi * j / n
                ring0.append(bm.verts.new((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] - h / 2)))
                ring1.append(bm.verts.new((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + h / 2)))
            for j in range(n):
                f = bm.faces.new((ring0[j], ring0[j + 1], ring1[j + 1], ring1[j]))
                for lp, (uu, vv) in zip(f.loops, ((j / n, 0), ((j + 1) / n, 0), ((j + 1) / n, 1), (j / n, 1))):
                    lp[uv].uv = (cu + uu * 2 % 1 * CELL, cv + vv * CELL)
            cap = bm.verts.new((c[0], c[1], c[2] + h / 2 + 0.012)); capv = [bm.verts.new((v.co.x, v.co.y, v.co.z)) for v in ring1[:n]]
            for j in range(n):
                f = bm.faces.new((capv[j], capv[(j + 1) % n], cap))
                for lp in f.loops: lp[uv].uv = side
            continue
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        P = [V((c[0] + sx * hx, c[1] + sy * hy, c[2] + sz * hz)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        vs = [bm.verts.new(p) for p in P]
        F = {"x-": (2, 0, 4, 6), "x+": (1, 3, 7, 5), "y-": (0, 1, 5, 4), "y+": (3, 2, 6, 7), "z-": (2, 3, 1, 0), "z+": (4, 5, 7, 6)}
        for key, idx in F.items():
            f = bm.faces.new([vs[i] for i in idx])
            if key == face:
                for lp, (uu, vv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = (cu + uu * CELL, cv + vv * CELL)
            else:
                for lp in f.loops: lp[uv].uv = side
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    return o


def build(A):
    rr = random.Random(6); R = {}
    atlas = tmat("atlas", A("kb6_atlas.png"), base=(0.75, 0.5, 0.4), rim=0.25)
    # ---- 床・天井・壁
    uvplane("floor", X0, X1, Y0, Y1, 0.0, tmat("floor6", A("kb6_floor.png"), base=(0.79, 0.8, 0.81), rim=0.0, t1=0.1), 1.0)
    uvplane("ceil", X0, X1, Y0, Y1, ZC, tmat("ceil6", A("kb6_ceil.png"), base=(0.87, 0.87, 0.88), shade=(0.8, 0.81, 0.85), rim=0.0, t1=0.02, t0=0.0), 0.6, rot=True)
    wall = cmat("wall6", (0.86, 0.88, 0.86), rim=0.0); band = cmat("band6", (0.18, 0.58, 0.32), rim=0.0); orange = cmat("orange6", (0.95, 0.5, 0.15), rim=0.0)
    base_m = cmat("baseboard", (0.32, 0.34, 0.36), rim=0.0)
    for nm, p0, p1 in (("wL", (X0, Y0), (X0, Y1)), ("wR", (X1, Y1), (X1, Y0)), ("wB", (X0, Y1), (X1, Y1))):
        wplane(nm, p0, p1, 0.0, ZC, wall)
        wplane(nm + "_band", p0, p1, 2.25, 2.4, band, flip=False).location = (0, 0, 0)
        wplane(nm + "_band2", p0, p1, 2.42, 2.47, orange)
        wplane(nm + "_base", p0, p1, 0.0, 0.1, base_m)
    for o in [o for o in bpy.data.objects if o.name.startswith(("wL", "wR", "wB"))]:            # 壁の色帯は少し手前に
        n = {"wL": V((0.004, 0, 0)), "wR": V((-0.004, 0, 0)), "wB": V((0, -0.004, 0))}[o.name[:2]]
        if "_" in o.name: o.location = n
    # ---- 正面：ガラス、自動ドア、外の夜
    gl = W.glass(); fr_m = cmat("frame6", (0.66, 0.68, 0.7), gloss=0.3)
    bx("frontlow", (0, Y0, 0.25), (X1 - X0, 0.12, 0.5), cmat("frontlow6", (0.18, 0.55, 0.3)), 0.01)
    bx("fronttop", (0, Y0, ZC - 0.2), (X1 - X0, 0.14, 0.4), fr_m, 0.01)
    for x in (-4.0, -2.0, 0.6, 2.4, 4.0): bx("mull", (x, Y0, ZC / 2), (0.07, 0.14, ZC), fr_m, 0.01)
    for xa, xb in ((-4.0, -2.0), (-2.0, 0.6), (2.4, 4.0)):
        b_ = W.box("win", ((xa + xb) / 2, Y0, 1.4), (xb - xa, 0.02, 1.8), gl); b_.visible_shadow = False
    DOORS = []
    for k, (x, d) in enumerate(((1.05, -1), (1.95, 1))):
        o = W.box("door%d" % k, (x, Y0 + 0.02, 1.15), (0.9, 0.03, 2.3), gl); o.visible_shadow = False
        for z in (0.04, 2.26): bx("doorfr", (0, 0, z - 1.15), (0.9, 0.05, 0.06), fr_m, parent=o).location = (0, 0, z - 1.15)
        for sx in (-0.42, 0.42): bx("doorfr", (sx, 0, 0), (0.05, 0.05, 2.3), fr_m, parent=o).location = (sx, 0, 0)
        DOORS.append((o, V((x, Y0 + 0.02, 0.0)), d))
    R["DOORS"] = DOORS
    sign = etex("sign6", A("kb_sign.png"), 1.2)
    o = bpy.data.objects.new("sign", bpy.data.meshes.new("sign")); bpy.context.collection.objects.link(o)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.5, Y0 + 0.08, ZC - 0.2), rotation=(math.pi / 2, 0, math.pi)); s_ = bpy.context.object
    s_.scale = (2.2, 0.36, 1); s_.data.materials.append(sign)
    bx("outside", (0, Y0 - 4.0, -0.02), (16, 8, 0.02), cmat("asphalt6", (0.16, 0.17, 0.22), rim=0.0))
    for x in (-3.0, 3.5):
        W.cyl("pole", (x, Y0 - 4.0, 1.8), 0.05, 3.6, cmat("pole6", (0.3, 0.32, 0.36)))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(x, Y0 - 4.0, 3.6)); bpy.context.object.data.materials.append(emat("lamp6", (1.0, 0.78, 0.5), 8))
    for k in range(6):                                                 # 駐車場の白線
        bx("pline", (-3.0 + k * 1.4, Y0 - 3.2, 0.0), (0.08, 2.6, 0.004), cmat("pline6", (0.85, 0.85, 0.8), rim=0.0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=60, segments=32, ring_count=16, location=(0, 0, 0)); sky = bpy.context.object; sky.name = "sky"
    sky.data.materials.append(emat("sky6", (0.05, 0.07, 0.2), 1.0)); sky.visible_shadow = False
    try: sky.visible_diffuse = False
    except Exception: pass
    AN.NO_LINE.add("sky")
    # ---- 天井の照明器具（枠＋光る乳白カバー）
    tube = emat("tube6", (0.96, 0.98, 1.0), 3.0); hous = cmat("hous6", (0.9, 0.9, 0.92), rim=0.0)
    TUBES = []
    for x in (-2.8, -1.0, 0.8, 2.6):
        for y in (-3.6, -1.6, 0.4, 2.4, 4.0):
            bx("hous", (x, y, ZC - 0.03), (0.32, 1.28, 0.06), hous, 0.008)
            o = W.box("tube", (x, y, ZC - 0.062), (0.26, 1.2, 0.01), tube); o.visible_shadow = False; TUBES.append(o)
    R["TUBES"] = TUBES
    # ---- レジカウンター
    ctr = cmat("ctr6", (0.94, 0.94, 0.92)); top = cmat("ctrtop6", (0.62, 0.47, 0.33), gloss=0.15)
    green = cmat("green6", (0.16, 0.56, 0.3))
    bx("counter", (1.9, 2.6, 0.48), (3.4, 0.7, 0.96), ctr, 0.015)
    bx("ctrtop", (1.9, 2.6, 0.985), (3.5, 0.8, 0.05), top, 0.012)
    bx("ctrstripe", (1.9, 2.243, 0.78), (3.4, 0.02, 0.12), green)
    bx("ctrstripe2", (1.9, 2.243, 0.69), (3.4, 0.02, 0.03), orange)
    regm = cmat("reg6", (0.2, 0.21, 0.24), gloss=0.2)
    for x in (1.05, 2.1):
        bx("reg", (x, 2.75, 1.07), (0.42, 0.36, 0.12), regm, 0.012)
        bx("regneck", (x, 2.86, 1.2), (0.06, 0.06, 0.18), regm)
        sc_ = bx("regscrb", (x, 2.82, 1.33), (0.36, 0.04, 0.26), regm, 0.01, rot=(math.radians(-15), 0, 0))
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 2.795, 1.335), rotation=(math.radians(90 - 15), 0, 0)); s_ = bpy.context.object
        s_.scale = (0.32, 0.22, 1); s_.data.materials.append(etex("regscr6", A("kb6_regscr.png"), 1.1))
        bx("printer", (x + 0.27, 2.75, 1.06), (0.12, 0.16, 0.1), regm, 0.01)
    # 中華まんスチーマー（ガラスの箱、肉まん、のぼり）
    hs = W.box("steamer", (3.05, 2.6, 1.22), (0.66, 0.46, 0.42), gl); hs.visible_shadow = False
    bx("steambase", (3.05, 2.6, 1.03), (0.7, 0.5, 0.05), cmat("steamb6", (0.75, 0.76, 0.78), gloss=0.3), 0.01)
    bx("steamtop", (3.05, 2.6, 1.45), (0.7, 0.5, 0.05), green, 0.01)
    bun_m = cmat("bun6", (0.98, 0.96, 0.9), rim=0.3)
    for k in range(8):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.055, location=(2.82 + (k % 4) * 0.15, 2.5 + (k // 4) * 0.18, 1.1))
        o = bpy.context.object; o.scale = (1, 1, 0.75); o.data.materials.append(bun_m); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_plane_add(size=1, location=(3.05, 2.34, 1.36), rotation=(math.pi / 2, 0, 0)); s_ = bpy.context.object
    s_.scale = (0.5, 0.12, 1); s_.data.materials.append(etex("steam6", A("kb6_steam.png"), 0.9))
    R["HOTLIGHT"] = (3.05, 2.6, 1.3)
    # レジ奥のたな（小箱）＋ポスター
    bx("backshelf", (1.9, 4.45, 1.6), (3.6, 0.25, 1.4), cmat("bsh6", (0.36, 0.37, 0.4)), 0.01)
    items = []
    for row in range(4):
        for k in range(24):
            if 1.55 < 0.25 + k * 0.14 < 2.35 and row >= 2: continue      # ポスターの場所
            items.append(((0.25 + k * 0.14, 4.3, 1.05 + row * 0.33), (0.11, 0.05, 0.16), "y-", rr.randrange(64), "box"))
    products("cigs", items, atlas)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.95, 4.29, 1.98), rotation=(math.pi / 2, 0, 0)); s_ = bpy.context.object
    s_.scale = (0.52, 0.73, 1); s_.data.materials.append(tmat("poster6", A("kb6_poster.png"), base=(0.95, 0.9, 0.8), rim=0.0, emit=0.15))
    s_.name = "poster"
    # 左の壁にも同じポスター（店に入ってすぐ見える）
    bpy.ops.mesh.primitive_plane_add(size=1, location=(X0 + 0.01, -4.2, 1.6), rotation=(math.pi / 2, 0, math.pi / 2)); s_ = bpy.context.object
    s_.scale = (0.5, 0.7, 1); s_.data.materials.append(bpy.data.materials["poster6"]); s_.name = "poster2"
    # ---- 冷蔵ケース（左の壁）
    fr_in = emat("fridgein6", (0.88, 0.96, 1.0), 1.4)
    W.box("fridgeback", (X0 + 0.12, -0.5, 1.15), (0.06, 6.0, 2.3), fr_in)
    bx("fridgebody", (X0 + 0.45, -0.5, 2.42), (0.75, 6.1, 0.36), ctr, 0.01)
    bx("fridgekick", (X0 + 0.45, -0.5, 0.06), (0.75, 6.1, 0.12), base_m)
    items = []
    for k in range(5):
        bx("fshelf", (X0 + 0.45, -0.5, 0.14 + k * 0.45), (0.62, 6.0, 0.02), cmat("fsh6", (0.82, 0.84, 0.86), gloss=0.3))
        for y in range(28):
            items.append(((X0 + 0.42, -3.4 + y * 0.21, 0.29 + k * 0.45), (0.085, 0.085, 0.26), "x+", rr.randrange(64), "cyl"))
    products("bottles", items, atlas)
    for y in range(7):
        o = W.box("fdoor", (X0 + 0.83, -3.5 + 0.43 + y * 0.857, 1.15), (0.03, 0.84, 2.2), gl); o.visible_shadow = False
        bx("fhandle", (X0 + 0.86, -3.5 + 0.78 + y * 0.857, 1.15), (0.03, 0.03, 0.5), fr_m)
    # ---- ゴンドラ（商品だな）2列：本体・たな板・値札レール・商品
    gond = cmat("gond6", (0.88, 0.89, 0.88)); shelf = cmat("gsh6", (0.8, 0.82, 0.84), gloss=0.25); rail = cmat("rail6", (0.97, 0.97, 0.95), rim=0.0)
    ptag = cmat("ptag6", (1.0, 0.85, 0.2), rim=0.0)
    items = []
    SHELF_Y0, SHELF_Y1 = -3.3, 0.9
    for gx in (-0.75, -2.35):
        bx("gond", (gx, -1.2, 0.75), (0.42, 4.2, 1.5), gond, 0.01)
        bx("gondtop", (gx, -1.2, 1.515), (0.64, 4.3, 0.035), green, 0.01)
        for e_ in (SHELF_Y0 - 0.02, SHELF_Y1 + 0.02):
            bx("gondend", (gx, e_, 0.75), (0.66, 0.04, 1.5), gond, 0.008)
        for side in (-1, 1):
            bx("gkick", (gx + side * 0.3, -1.2, 0.06), (0.06, 4.2, 0.12), base_m)
            for tier in range(4):
                z = 0.14 + tier * 0.35
                bx("gsh", (gx + side * 0.32, -1.2, z), (0.2, 4.2, 0.02), shelf, 0.004)
                bx("grail", (gx + side * 0.43, -1.2, z - 0.015), (0.008, 4.2, 0.04), rail)
                for py in [SHELF_Y0 + 0.2 + j * 0.45 for j in range(9)]:
                    bx("gtag", (gx + side * 0.436, py, z - 0.015), (0.004, 0.07, 0.03), ptag)
                y = SHELF_Y0 + 0.05
                while y < SHELF_Y1 - 0.15:
                    w = rr.choice([0.12, 0.16, 0.2]); h = rr.choice([0.14, 0.2, 0.26])
                    shp = "cyl" if rr.random() < 0.25 else "box"
                    items.append(((gx + side * 0.32, y + w / 2, z + 0.012 + h / 2), (0.14 if shp == "box" else w * 0.9, w, h), "x+" if side > 0 else "x-", rr.randrange(64), shp))
                    y += w + 0.015
    products("shelfitems", items, atlas)
    # ---- 雑誌ラック（窓ぎわ）
    for k in range(6):
        bx("mag", (-3.5 + k * 0.42, Y0 + 0.35, 0.8), (0.34, 0.03, 0.46), None, rot=(math.radians(-12), 0, 0))
    for o in [o for o in bpy.data.objects if o.name.startswith("mag")]:
        o.data.materials.clear(); o.data.materials.append(PALM(rr))
    R["STORE"] = set(bpy.data.objects)
    return R


_PAL = None
def PALM(rr):
    global _PAL
    if _PAL is None:
        _PAL = [cmat("magc%d" % i, c, rim=0.0) for i, c in enumerate(((0.9, 0.3, 0.3), (0.3, 0.5, 0.9), (0.95, 0.8, 0.2), (0.3, 0.75, 0.45), (0.85, 0.45, 0.75)))]
    return rr.choice(_PAL)
