"""
kb9_sets.py ― 第9話の現場：夜の雪山（かまくら・針葉樹・遠くの山なみ）と、秘密結社「百鬼夜行」のアジト
  雪山は O2 = (60,0,0)、アジトは O3 = (90,0,0)。店（kb6_store）は原点
"""
import bpy, math, random
from mathutils import Vector as V
import s2_world as W
import anime6 as AN
import kb6_store as ST
from kb7_toilet import usph

O2 = V((60.0, 0.0, 0.0)); O3 = V((90.0, 0.0, 0.0))
K = O2 + V((0.0, 2.7, 0.0))              # かまくら


def snow(A):
    R = {}; before = set(bpy.data.objects); rr = random.Random(91)
    sn = ST.tmat("s_snow", A("kb9_snow.png"), base=(0.93, 0.95, 1.0), shade=(0.62, 0.7, 0.92), rim=0.0, t1=0.06)
    ST.uvplane("s_ground", O2.x - 25, O2.x + 25, O2.y - 12, O2.y + 25, 0.0, sn, 3.0)
    snm = ST.cmat("s_snowm", (0.94, 0.96, 1.0), shade=(0.64, 0.72, 0.94), rim=0.2)
    for k in range(9):                                                  # 雪のもりあがり
        p = O2 + V((rr.uniform(-7, 7), rr.uniform(1, 12), -0.25))
        if abs(p.x - O2.x) < 2.2 and p.y - O2.y < 5: continue
        usph("s_mound", p, rr.uniform(0.8, 1.8), (1.6, 1.0, 0.45), snm, 20)
    sky = ST.etex("s_skym", A("kb9_sky.png"), 1.0)
    o = W.box("s_sky", O2 + V((0, 22, 7)), (60, 0.1, 22), sky); o.visible_shadow = False
    from kb7_toilet import _uv_box_front; _uv_box_front(o, axis="y")
    pine = ST.cmat("s_pine", (0.12, 0.34, 0.28), shade=(0.06, 0.16, 0.2), rim=0.2)
    trunk = ST.cmat("s_trunk", (0.35, 0.22, 0.14))
    for k in range(16):
        x = rr.uniform(-9, 9); y = rr.uniform(2.5, 14)
        if abs(x) < 2.5 and y < 6: x += 3.5 * (1 if x >= 0 else -1)
        p = O2 + V((x, y, 0)); s = rr.uniform(0.8, 1.6)
        W.cyl("s_trunk", p + V((0, 0, 0.3 * s)), 0.08 * s, 0.6 * s, trunk)
        for j in range(3):
            bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=(0.9 - 0.22 * j) * s, radius2=0.0, depth=1.0 * s, location=p + V((0, 0, (0.75 + 0.55 * j) * s)))
            c = bpy.context.object; c.name = "s_pine"; c.data.materials.append(pine)
            bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=(0.5 - 0.12 * j) * s, radius2=0.0, depth=0.45 * s, location=p + V((0, 0, (1.02 + 0.55 * j) * s)))
            c = bpy.context.object; c.name = "s_pinecap"; c.data.materials.append(snm)
    # かまくら（入口は -y 向き。中はだいだい色にあかるい）
    km = usph("s_kamakura", K, 1.15, (1.0, 1.0, 0.85), snm, 40)
    inner = ST.emat("s_kin", (1.0, 0.62, 0.3), 1.6)
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=0.42, fill_type="NGON", location=K + V((0, -1.12, 0.42)), rotation=(math.pi / 2, 0, 0))
    e = bpy.context.object; e.name = "s_kentr"; e.scale = (1.0, 1.25, 1.0); e.data.materials.append(inner); e.visible_shadow = False
    bpy.ops.mesh.primitive_torus_add(major_radius=0.44, minor_radius=0.06, location=K + V((0, -1.1, 0.42)), rotation=(math.pi / 2, 0, 0))
    r_ = bpy.context.object; r_.name = "s_krim"; r_.scale = (1.0, 1.25, 1.0); r_.data.materials.append(snm)
    R["K"] = K
    R["SET"] = set(bpy.data.objects) - before
    return R


def lair(A):
    R = {}; before = set(bpy.data.objects)
    fl = ST.cmat("l_floor", (0.07, 0.05, 0.09), shade=(0.03, 0.02, 0.05), gloss=0.7, gpos=0.5, rim=0.0)
    ST.uvplane("l_floor", O3.x - 8, O3.x + 8, O3.y - 8, O3.y + 4, 0.0, fl, 1.0)
    wl = ST.cmat("l_wall", (0.16, 0.08, 0.14), shade=(0.07, 0.03, 0.07), rim=0.0)
    ST.wplane("l_wall", (O3.x + 8, O3.y + 3.2), (O3.x - 8, O3.y + 3.2), 0.0, 6.0, wl)
    for k in range(-3, 4):                                              # 柱
        ST.bx("l_pillar", O3 + V((k * 1.6, 3.0, 3.0)), (0.35, 0.35, 6.0), ST.cmat("l_pil", (0.12, 0.06, 0.1), gloss=0.3))
    emb = ST.etex("l_emb", A("kb9_emblem.png"), 2.0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=O3 + V((0, 3.1, 3.1)), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object
    o.name = "l_emblem"; o.scale = (2.2, 2.2, 1); o.data.materials.append(emb); o.visible_shadow = False
    try: emb.blend_method = "BLEND"
    except Exception: pass
    red = ST.cmat("l_dais", (0.4, 0.06, 0.1), shade=(0.2, 0.02, 0.06), gloss=0.4)
    ST.bx("l_dais", O3 + V((0, 1.9, 0.2)), (2.6, 1.4, 0.4), red, 0.02)
    ST.bx("l_dais2", O3 + V((0, 1.55, 0.1)), (3.2, 1.4, 0.2), red, 0.02)
    ST.bx("l_throne", O3 + V((0, 2.45, 1.3)), (1.2, 0.3, 2.2), ST.cmat("l_thr", (0.2, 0.05, 0.08), gloss=0.5), 0.03)
    # 雪女のいた場所：水たまりと氷のかけら
    pud = ST.cmat("l_pud", (0.45, 0.62, 0.85), gloss=0.9, gpos=0.5, rim=0.0)
    W.cyl("l_puddle", O3 + V((0.75, 0.2, 0.005)), 0.45, 0.01, pud).scale = (1.0, 0.7, 1.0)
    R["SLOTS"] = {"oni": O3 + V((-2.1, 0.7, 0)), "tengu": O3 + V((-0.8, 0.2, 0)), "kyubi": O3 + V((2.1, 0.7, 0)), "boss": O3 + V((0, 1.95, 0.4))}
    R["SET"] = set(bpy.data.objects) - before
    return R
