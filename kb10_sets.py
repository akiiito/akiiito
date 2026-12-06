"""
kb10_sets.py ― 第10話の現場：夜の山頂（大岩・鳥居・松・雲海・大きな月）
  山頂は O2 = (60,0,0)。アジトは kb9_sets.lair をそのまま使う（O3 = (90,0,0)）
"""
import bpy, math, random
from mathutils import Vector as V
import s2_world as W
import anime6 as AN
import kb6_store as ST
from kb7_toilet import usph, _uv_box_front

O2 = V((60.0, 0.0, 0.0))
K = O2 + V((0.0, 2.7, 0.0))              # 天狗岩


def summit(A):
    R = {}; before = set(bpy.data.objects); rr = random.Random(101)
    gm = ST.tmat("m_ground", A("kb10_ground.png"), base=(0.62, 0.7, 0.6), shade=(0.3, 0.36, 0.42), rim=0.0, t1=0.06)
    ST.uvplane("m_ground", O2.x - 11, O2.x + 11, O2.y - 12, O2.y + 10, 0.0, gm, 3.0)
    sky = ST.etex("m_skym", A("kb10_sky.png"), 1.0)
    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):                     # 四方の空（雲海つき）
        size = (80, 0.1, 40) if dx == 0 else (0.1, 80, 40)
        o = W.box("m_sky", O2 + V((22 * dx, 22 * dy, 10)), size, sky); o.visible_shadow = False
        _uv_box_front(o, axis="y" if dx == 0 else "x")
    # 雲海（地面のふちの向こう、すこし下）
    cl = ST.cmat("m_cloud", (0.78, 0.8, 0.95), shade=(0.5, 0.52, 0.75), rim=0.3)
    for k in range(26):
        a = rr.uniform(0, 2 * math.pi); r = rr.uniform(11, 16)
        p = O2 + V((r * math.cos(a), max(-14.0, r * math.sin(a)), rr.uniform(-1.2, -0.3)))
        usph("m_cloud", p, rr.uniform(1.6, 3.2), (1.6, 1.0, 0.45), cl, 16)
    rock = ST.cmat("m_rock", (0.5, 0.5, 0.52), shade=(0.26, 0.26, 0.34), rim=0.2)
    usph("m_bigrock", K + V((0, 0, 0.05)), 1.0, (1.2, 1.0, 0.95), rock, 28)          # 天狗岩（上は z≈1.0）
    for k in range(10):
        p = O2 + V((rr.uniform(-7, 7), rr.uniform(-3, 8), -0.1))
        if abs(p.x - O2.x) < 2.0 and p.y - O2.y < 4.5: continue
        usph("m_rock", p, rr.uniform(0.25, 0.6), (1.3, 1.0, 0.7), rock, 14)
    pine = ST.cmat("m_pine", (0.14, 0.3, 0.24), shade=(0.06, 0.13, 0.18), rim=0.2)
    trunk = ST.cmat("m_trunk", (0.35, 0.22, 0.14))
    for k in range(12):
        x = rr.choice([-1, 1]) * rr.uniform(3.2, 8); y = rr.uniform(1.0, 8.5)
        p = O2 + V((x, y, 0)); s = rr.uniform(0.9, 1.6)
        W.cyl("m_trunk", p + V((0, 0, 0.5 * s)), 0.09 * s, 1.0 * s, trunk)
        for j in range(3):                                                   # 平たい松（山の上の、風に強い松）
            usph("m_pine", p + V((0.2 * (j - 1) * s, 0, (1.0 + 0.4 * j) * s)), (0.8 - 0.18 * j) * s, (1.3, 1.0, 0.38), pine, 14)
    # 鳥居（赤）
    red = ST.cmat("m_torii", (0.85, 0.18, 0.12), shade=(0.5, 0.08, 0.1), rim=0.2)
    blk = ST.cmat("m_toriik", (0.1, 0.08, 0.08))
    TP = O2 + V((-2.6, 4.6, 0))
    for sx in (-1, 1): W.cyl("m_toriip", TP + V((0.9 * sx, 0, 1.25)), 0.1, 2.5, red)
    ST.bx("m_toriik", TP + V((0, 0, 2.62)), (2.6, 0.24, 0.14), blk)
    ST.bx("m_toriib", TP + V((0, 0, 2.45)), (2.3, 0.2, 0.18), red)
    ST.bx("m_toriin", TP + V((0, 0, 2.05)), (2.0, 0.14, 0.12), red)
    # しめ縄（大岩）
    W.cyl("m_shime", K + V((0, 0, 0.62)), 1.14, 0.06, ST.cmat("m_shimem", (0.88, 0.8, 0.55))).scale = (1.03, 0.98, 1.0)
    R["K"] = K
    R["SET"] = set(bpy.data.objects) - before
    return R
