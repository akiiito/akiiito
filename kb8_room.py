"""
kb8_room.py ― 第8話（出張編・社員旅行）の現場：温泉旅館の和室（夜）
  左の壁＝ふすま4枚（上にらんま、その向こうは廊下）、奥＝障子（月あかり）、右＝床の間と掛け軸、右手前＝小さい冷蔵庫
  まん中に布団2組、右に座卓（お茶とまんじゅう）、天井に四角い和風の照明
  build(A) → dict
"""
import bpy, math, random
from mathutils import Vector as V
import s2_world as W
import anime6 as AN
import kb6_store as ST
from kb7_toilet import _uv_box_front, usph

X0, X1, Y0, Y1, ZC = -2.3, 2.3, -2.8, 2.6, 2.4
FZ = 1.8                                   # ふすまの高さ
FR = V((2.03, -1.4, 0.0))                  # 冷蔵庫（扉は -x 向き）
SHOJI = (-1.2, 1.0, 0.45, 2.0)             # 障子の x0, x1, z0, z1
TABLE = V((1.05, 0.15, 0.0))


def build(A):
    R = {}; before = set(bpy.data.objects)
    wood = ST.cmat("w_wood", (0.55, 0.38, 0.24), shade=(0.38, 0.24, 0.18), gloss=0.25)
    dark = ST.cmat("w_dark", (0.32, 0.21, 0.14), shade=(0.2, 0.13, 0.1), gloss=0.2)
    plaster = ST.cmat("w_plaster", (0.86, 0.8, 0.66), shade=(0.62, 0.56, 0.56), rim=0.0)
    ceil = ST.cmat("w_ceil", (0.66, 0.5, 0.34), shade=(0.45, 0.32, 0.26), rim=0.0, t1=0.02, t0=0.0)
    # 床（たたみ：1枚 0.9×1.8 のくり返し）
    tat = ST.tmat("w_tatami", A("kb8_tatami.png"), base=(0.76, 0.76, 0.5), shade=(0.56, 0.58, 0.46), rim=0.0, t1=0.08)
    fl = ST.uvplane("w_floor", X0, X1, Y0, Y1, 0.0, tat, 0.9)
    for d in fl.data.uv_layers.active.data: d.uv = (d.uv[0], d.uv[1] * 0.5)
    ST.uvplane("w_ceilp", X0, X1, Y0, Y1, ZC, ceil, 1.0, rot=True)
    for k in range(-4, 5): ST.bx("w_ceilbar", (k * 0.5, (Y0 + Y1) / 2, ZC - 0.015), (0.03, Y1 - Y0, 0.03), dark)
    # 壁：奥（障子の窓）・右・手前
    for nm, p0, p1 in (("w_wB", (X1, Y1), (X0, Y1)), ("w_wR", (X1, Y0), (X1, Y1)), ("w_wF", (X0, Y0), (X1, Y0))):
        ST.wplane(nm, p0, p1, 0.0, ZC, plaster)
        ST.wplane(nm + "_sk", p0, p1, 0.0, 0.08, dark)
        ST.wplane(nm + "_ng", p0, p1, FZ, FZ + 0.07, wood)           # なげし
    # 左の壁：ふすま4枚＋らんま（その向こうに廊下）
    fm = ST.tmat("w_fusuma", A("kb8_fusuma.png"), base=(0.92, 0.88, 0.76), shade=(0.66, 0.62, 0.64), gloss=0.0)
    R["FUSUMA"] = []
    for k in range(4):
        y = -1.6 + 0.4 + k * 0.8
        o = ST.bx("w_fusuma%d" % k, (X0 + 0.03 + (0.03 if k % 2 else 0.0), y, FZ / 2), (0.03, 0.8, FZ), fm); _uv_box_front(o)
        R["FUSUMA"].append((o, o.location.copy()))
    ST.bx("w_kamoi", (X0 + 0.04, 0, FZ + 0.035), (0.08, 3.4, 0.07), wood)
    ST.bx("w_shiki", (X0 + 0.04, 0, 0.01), (0.08, 3.4, 0.02), wood)
    for y in (-1.7, 1.7): ST.bx("w_post", (X0 + 0.04, y, ZC / 2), (0.1, 0.1, ZC), wood)
    rmm = ST.tmat("w_ranma", A("kb8_ranma.png"), base=(0.4, 0.27, 0.17), gloss=0.1)
    rm = ST.bx("w_ranma", (X0 + 0.03, 0, (FZ + 0.07 + ZC) / 2), (0.03, 3.3, ZC - FZ - 0.07), rmm); _uv_box_front(rm)
    for (ya, yb) in ((Y0, -1.65), (1.65, Y1)): ST.wplane("w_wL", (X0, ya), (X0, yb), 0.0, ZC, plaster, flip=False)
    # 廊下（ふすまの向こう：うす暗い板の間）
    ST.uvplane("w_hall", X0 - 1.4, X0, -1.8, 1.8, 0.0, ST.cmat("w_hallf", (0.42, 0.28, 0.18), gloss=0.4), 1.0)
    ST.wplane("w_hallw", (X0 - 1.4, 1.8), (X0 - 1.4, -1.8), 0.0, ZC, ST.cmat("w_hallwm", (0.5, 0.42, 0.32)))
    ST.uvplane("w_hallc", X0 - 1.4, X0, -1.8, 1.8, ZC, ceil, 1.0, rot=True)
    R["HALL"] = V((X0 - 0.6, -0.4, 0.0))
    # 奥：障子（うしろから月あかりで光る）
    sj = ST.etex("w_shoji", A("kb8_shoji.png"), 1.0)
    x0, x1, z0, z1 = SHOJI
    o = W.box("w_shojip", ((x0 + x1) / 2, Y1 - 0.02, (z0 + z1) / 2), (x1 - x0, 0.02, z1 - z0), sj); _uv_box_front(o, axis="y"); o.visible_shadow = False
    R["SHOJI_MAT"] = sj
    # 右：床の間（一段高い板）と掛け軸
    ST.bx("w_toko", (X1 - 0.2, 1.4, 0.06), (0.4, 1.6, 0.12), wood, 0.01)
    jk = ST.tmat("w_jiku", A("kb8_jiku.png"), base=(0.9, 0.86, 0.76), rim=0.0); AN.set_spec(jk, flat=True)
    o = ST.bx("w_jikup", (X1 - 0.015, 1.4, 1.15), (0.01, 0.4, 1.2), jk); _uv_box_front(o)
    usph("w_vase", (X1 - 0.2, 1.85, 0.25), 0.1, (1, 1, 1.3), ST.cmat("w_vasec", (0.3, 0.42, 0.62), gloss=0.6))
    # 天井の照明（四角いあんどん型）
    lamp = ST.emat("w_lampm", (1.0, 0.82, 0.55), 1.2)
    ST.bx("w_lamp", (0, 0, ZC - 0.32), (0.55, 0.55, 0.22), lamp).visible_shadow = False
    for dx in (-0.28, 0.28):
        for dy in (-0.28, 0.28): ST.bx("w_lampf", (dx, dy, ZC - 0.32), (0.025, 0.025, 0.24), dark)
    W.cyl("w_cord", (0, 0, ZC - 0.1), 0.006, 0.2, dark)
    R["LAMP_MAT"] = lamp; R["LAMP"] = V((0, 0, ZC - 0.45))
    # 冷蔵庫（中は明るい。扉は蝶番で開く）
    wh = ST.cmat("w_fridge", (0.9, 0.9, 0.88), shade=(0.62, 0.64, 0.74), gloss=0.4)
    fx, fy = FR.x, FR.y
    ST.bx("w_frback", (fx + 0.22, fy, 0.43), (0.04, 0.5, 0.86), wh, 0.01)
    for dy in (-0.23, 0.23): ST.bx("w_frside", (fx, fy + dy, 0.43), (0.48, 0.04, 0.86), wh, 0.01)
    for z in (0.02, 0.84): ST.bx("w_frtb", (fx, fy, z), (0.48, 0.5, 0.04), wh, 0.01)
    inner = ST.emat("w_frin", (0.92, 0.96, 1.0), 1.2)
    ST.bx("w_frinner", (fx + 0.195, fy, 0.43), (0.005, 0.42, 0.78), inner).visible_shadow = False
    glass = ST.cmat("w_frshelf", (0.8, 0.88, 0.9), gloss=0.7)
    for z in (0.3, 0.57): ST.bx("w_frsh", (fx + 0.02, fy, z), (0.4, 0.42, 0.012), glass)
    piv = bpy.data.objects.new("w_frpiv", None); bpy.context.collection.objects.link(piv); piv.location = (fx - 0.24, fy - 0.25, 0.0)
    dr = ST.bx("w_frdoor", (0, 0, 0), (0.035, 0.5, 0.82), wh, 0.01); dr.parent = piv; dr.location = (0, 0.25, 0.43)
    hd = ST.bx("w_frhandle", (0, 0, 0), (0.03, 0.03, 0.2), ST.cmat("w_frh", (0.6, 0.6, 0.62), gloss=0.6)); hd.parent = piv; hd.location = (-0.03, 0.44, 0.6)
    R["FRDOOR"] = piv; R["FR_TOP"] = V((fx + 0.02, fy, 0.6)); R["FR_IN"] = V((fx, fy, 0.45))
    # 座卓（お茶・まんじゅう）
    tb = ST.cmat("w_table", (0.45, 0.25, 0.14), shade=(0.28, 0.15, 0.12), gloss=0.6, gpos=0.5)
    ST.bx("w_tabletop", (TABLE.x, TABLE.y, 0.33), (0.8, 1.2, 0.05), tb, 0.01)
    for dx in (-0.33, 0.33):
        for dy in (-0.52, 0.52): ST.bx("w_tableleg", (TABLE.x + dx, TABLE.y + dy, 0.155), (0.06, 0.06, 0.31), tb)
    cup = ST.cmat("w_cup", (0.36, 0.5, 0.42), gloss=0.4)
    for dy in (-0.3, 0.1): W.cyl("w_teacup", (TABLE.x - 0.15, TABLE.y + dy, 0.39), 0.04, 0.07, cup)
    W.cyl("w_teapot", (TABLE.x + 0.15, TABLE.y + 0.35, 0.42), 0.07, 0.12, ST.cmat("w_pot", (0.2, 0.2, 0.22), gloss=0.5))
    W.cyl("w_plate", (TABLE.x + 0.1, TABLE.y - 0.25, 0.36), 0.11, 0.012, ST.cmat("w_platec", (0.95, 0.95, 0.92)))
    man = ST.cmat("w_manju", (0.62, 0.38, 0.2), shade=(0.45, 0.24, 0.16), gloss=0.35)
    for k in range(3):
        o = usph("w_manju", (TABLE.x + 0.06 + 0.07 * (k % 2), TABLE.y - 0.25 + 0.06 * (k - 1), 0.385), 0.035, (1, 1, 0.6), man)
    # 布団2組（まくら付き）
    fu = ST.tmat("w_futon", A("kb8_futon.png"), base=(0.95, 0.95, 0.97), shade=(0.7, 0.74, 0.88), rim=0.3)
    R["FUTONS"] = [V((-0.75, 0.6, 0)), V((0.25, 0.9, 0))]
    for k, c in enumerate(R["FUTONS"]):
        ST.bx("w_futon", (c.x, c.y, 0.06), (0.95, 2.0, 0.12), fu, 0.05)
        ST.bx("w_kake", (c.x, c.y - 0.25 + (0.25 if k == 1 else 0.0), 0.16), (0.98, 1.2 if k == 0 else 1.5, 0.1), fu, 0.05)
        usph("w_pillow", (c.x, c.y + 0.82, 0.17), 0.12, (1.8, 1.0, 0.6), ST.cmat("w_pillowc", (0.95, 0.92, 0.86)))
    R["SET"] = set(bpy.data.objects) - before
    for o in R["SET"]:
        if o.type == "MESH" and o.name.startswith(("w_ceilp", "w_wF", "w_lamp", "w_shojip", "w_frinner", "w_hallc")): o.visible_shadow = False
    return R
