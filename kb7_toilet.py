"""
kb7_toilet.py ― 第7話（出張編）の現場：夜の小学校、3階の女子トイレ。店とは別の場所（x=+30）に建てる
  奥の壁に窓（月）、左に個室が3つ（3番目＝花子の部屋：ドアから紙がはみ出している）、右に手洗いと鏡、天井に蛍光灯1本（ちらつく）
  build(A) → dict（O: 原点, DOOR3: ドアのピボット, BOWL: 便器の口の位置, LIGHT: 蛍光灯の位置, SET: 作ったオブジェクト）
"""
import bpy, math, random
from mathutils import Vector as V
import s2_world as W
import anime6 as AN
import kb6_store as ST

O = V((30.0, 0.0, 0.0))
X0, X1, Y0, Y1, ZC = -2.0, 2.0, -3.2, 3.0, 2.6
STALL_X = -0.75                       # 個室の前面（ドアの面）
STALLS = [(-1.75, -0.75), (-0.75, 0.25), (0.25, 1.25)]   # 3つの個室の y の範囲（3番目がいちばん奥）


def build(A):
    rr = random.Random(7); R = {"O": O}
    before = set(bpy.data.objects)
    P = lambda x, y, z: (O.x + x, O.y + y, O.z + z)
    wall = ST.tmat("t_wall", A("kb7_wall.png"), base=(0.68, 0.84, 0.85), shade=(0.5, 0.62, 0.72), rim=0.0, t1=0.08)
    floor = ST.tmat("t_floor", A("kb7_floor.png"), base=(0.6, 0.6, 0.6), rim=0.0, t1=0.08)
    ceil = ST.cmat("t_ceil", (0.82, 0.83, 0.8), shade=(0.6, 0.62, 0.7), rim=0.0, t1=0.02, t0=0.0)
    upper = ST.cmat("t_upper", (0.9, 0.9, 0.86), shade=(0.66, 0.68, 0.76), rim=0.0)
    part = ST.cmat("t_part", (0.92, 0.6, 0.65), shade=(0.7, 0.42, 0.52), gloss=0.2)
    metal = ST.cmat("t_metal", (0.75, 0.77, 0.8), gloss=0.6)
    porc = ST.cmat("t_porc", (0.97, 0.97, 0.98), shade=(0.72, 0.78, 0.9), gloss=0.7, gpos=0.55, rim=0.3)
    # 床・天井・壁（腰から下はタイル、上は白いしっくい）
    ST.uvplane("t_floor", O.x + X0, O.x + X1, O.y + Y0, O.y + Y1, 0.0, floor, 1.0)
    ST.uvplane("t_ceilp", O.x + X0, O.x + X1, O.y + Y0, O.y + Y1, ZC, ceil, 1.0, rot=True)
    for nm, p0, p1 in (("t_wL", (X0, Y1), (X0, Y0)), ("t_wR", (X1, Y0), (X1, Y1)), ("t_wB", (X1, Y1), (X0, Y1)), ("t_wF", (X0, Y0), (X1, Y0))):
        a = (O.x + p0[0], O.y + p0[1]); b = (O.x + p1[0], O.y + p1[1])
        ST.wplane(nm, a, b, 0.0, 1.5, wall, tile=0.5)
        ST.wplane(nm + "_up", a, b, 1.5, ZC, upper)
        ST.wplane(nm + "_trim", a, b, 1.49, 1.53, ST.cmat("t_trim6", (0.5, 0.6, 0.62)))
    # 奥の窓（夜空と月）
    sky = ST.etex("t_sky", A("kb7_moon.png"), 1.0)
    o = W.box("t_win", P(0.6, Y1 - 0.01, 1.85), (1.3, 0.02, 0.9), sky); o.visible_shadow = False
    frm = ST.cmat("t_wfr", (0.86, 0.87, 0.84))
    for dz in (-0.45, 0.45): ST.bx("t_wfr", P(0.6, Y1 - 0.03, 1.85 + dz), (1.36, 0.06, 0.05), frm)
    for dx in (-0.65, 0.0, 0.65): ST.bx("t_wfr", P(0.6 + dx, Y1 - 0.03, 1.85), (0.05, 0.06, 0.95), frm)
    # 個室（仕切り板・前面の枠・ドア）
    TOPZ = 1.9
    for y in (-1.75, -0.75, 0.25, 1.25):
        ST.bx("t_partw", P((X0 + STALL_X) / 2, y, 0.15 + TOPZ / 2), (STALL_X - X0, 0.04, TOPZ - 0.15), part, 0.006)
        ST.bx("t_post", P(STALL_X, y, 0.15 + TOPZ / 2), (0.06, 0.07, TOPZ - 0.15), part, 0.006)
        ST.bx("t_foot", P(STALL_X, y, 0.075), (0.05, 0.05, 0.15), metal)
    ST.bx("t_rail", P(STALL_X, -0.25, TOPZ + 0.02), (0.05, 3.1, 0.04), metal)
    R["DOORS"] = []
    for k, (ya, yb) in enumerate(STALLS):
        dm = ST.tmat("t_door%d" % (k + 1), A("kb7_door%d.png" % (k + 1)), base=(0.92, 0.6, 0.65), shade=(0.7, 0.42, 0.52), gloss=0.15)
        piv = bpy.data.objects.new("t_dpiv%d" % k, None); bpy.context.collection.objects.link(piv); piv.location = P(STALL_X, ya + 0.04, 0)
        d = W.box("t_door%d" % k, (0, 0, 0), (0.035, yb - ya - 0.09, TOPZ - 0.2), dm); d.parent = piv; d.location = (0, (yb - ya - 0.09) / 2, 0.15 + (TOPZ - 0.2) / 2)
        _uv_box_front(d)
        hn = ST.bx("t_knob", (0, 0, 0), (0.05, 0.03, 0.03), metal); hn.parent = piv; hn.location = (0.04, yb - ya - 0.2, 0.95)
        R["DOORS"].append(piv)
    # 3番目：便器（洋式）と紙のホルダー
    cy = (STALLS[2][0] + STALLS[2][1]) / 2
    bowl_c = V(P(-1.55, cy, 0.0))
    usph("t_bowl", bowl_c + V((0.06, 0, 0.3)), 0.22, (1.15, 0.85, 0.55), porc)
    W.cyl("t_bowlbase", bowl_c + V((0.0, 0, 0.14)), 0.13, 0.28, porc)
    ring = _torus("t_seat", bowl_c + V((0.08, 0, 0.42)), 0.17, 0.035, porc, (1.15, 0.85, 1.0))
    water = ST.cmat("t_water", (0.55, 0.78, 0.95), gloss=0.8, gpos=0.5, rim=0.0)
    wt = W.cyl("t_wat", bowl_c + V((0.08, 0, 0.4)), 0.15, 0.01, water); wt.scale = (1.12, 0.8, 1); wt.visible_shadow = False
    ST.bx("t_tank", bowl_c + V((-0.27, 0, 0.72)), (0.18, 0.42, 0.42), porc, 0.03)
    ST.bx("t_holder", P(-1.2, STALLS[2][1] - 0.04, 0.7), (0.16, 0.04, 0.12), metal, 0.01)
    R["BOWL"] = bowl_c + V((0.08, 0, 0.42))
    # 手洗い（右の壁）と鏡
    for k, y in enumerate((-1.6, -0.4, 0.8)):
        ST.bx("t_sink", P(X1 - 0.25, y, 0.78), (0.45, 0.55, 0.14), porc, 0.04)
        ST.bx("t_sinkleg", P(X1 - 0.1, y, 0.4), (0.12, 0.2, 0.7), porc, 0.02)
        W.cyl("t_tap", P(X1 - 0.1, y, 0.95), 0.015, 0.16, metal)
    mir = ST.cmat("t_mirror", (0.62, 0.7, 0.78), gloss=0.9, gpos=0.45, rim=0.0)
    ST.bx("t_mir", P(X1 - 0.02, -0.4, 1.45), (0.02, 2.6, 0.6), mir)
    # 入口の上の「女子トイレ」表示（手前の壁）
    sg = ST.tmat("t_signm", A("kb7_sign.png"), base=(0.95, 0.95, 0.95), rim=0.0); AN.set_spec(sg, flat=True)
    s_ = ST.bx("t_sign", P(-1.0, Y0 + 0.02, 2.2), (0.6, 0.02, 0.3), sg); _uv_box_front(s_, axis="y")
    # 蛍光灯（1本だけ）
    hous = ST.cmat("t_hous", (0.85, 0.86, 0.86))
    ST.bx("t_hous", P(0.3, 0.0, ZC - 0.03), (0.2, 1.3, 0.06), hous, 0.008)
    tube = ST.emat("t_tube", (0.86, 0.95, 1.0), 4.0)
    tb = W.cyl("t_tubep", P(0.3, 0.0, ZC - 0.08), 0.025, 1.2, tube); tb.rotation_euler = (math.pi / 2, 0, 0); tb.visible_shadow = False
    R["LIGHT"] = V(P(0.3, 0.0, ZC - 0.15)); R["TUBE"] = tb
    # 掃除用具（すみに置く：生活感）
    ST.bx("t_bucket", P(X1 - 0.3, Y1 - 0.4, 0.15), (0.3, 0.3, 0.3), ST.cmat("t_buck", (0.25, 0.45, 0.8)), 0.04)
    W.cyl("t_mop", P(X1 - 0.5, Y1 - 0.25, 0.75), 0.015, 1.5, ST.cmat("t_mopc", (0.8, 0.7, 0.3)))
    R["SET"] = set(bpy.data.objects) - before
    for o in R["SET"]:
        if o.type == "MESH" and o.name.startswith(("t_ceilp", "t_wF", "t_hous", "t_win")): o.visible_shadow = False
    return R


def usph(name, loc, r, scale, m, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc); o = bpy.context.object; o.name = name
    o.scale = scale; bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def _torus(name, loc, R_, r, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, major_segments=32, minor_segments=10, location=loc); o = bpy.context.object
    o.name = name; o.scale = scale; bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def _uv_box_front(o, axis="x"):
    """箱の大きい面に画像全体を貼る（ドア・表示板用）"""
    me = o.data
    if not me.uv_layers: me.uv_layers.new()
    uv = me.uv_layers.active.data
    xs = [v.co for v in me.vertices]
    lo = V((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs))); hi = V((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            if axis == "x":
                u = (c.y - lo.y) / max(1e-6, hi.y - lo.y)
                if p.normal.x < 0: u = 1 - u
            else:
                u = (c.x - lo.x) / max(1e-6, hi.x - lo.x)
                if p.normal.y > 0: u = 1 - u
            uv[li].uv = (u, (c.z - lo.z) / max(1e-6, hi.z - lo.z))
