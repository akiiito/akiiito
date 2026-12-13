"""
yt/ep7_shots.py ― 長編 第7話の止め絵（コマ）の中身。render_ep7.py（Blender）と make_ep.py（EP=7）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  透明人間は体を描かない（帽子・サングラス・マスク・手ぶくろ）。hz は顔の高さ。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
AZU0 = (1.62, 1.95)            # 小豆洗い（レイのレジの前）
TOMEI_C = (1.62, 1.8)          # 透明人間（第1幕：レイのレジの前）
TOMEI_W = (2.4, 1.55)          # 透明人間（小豆洗いが来てから、横で待つ）
COUNTER = (1.62, 2.4, 1.012)

def rei(face="cold", pose="idle", p=REI0, look=AZU0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=AZU0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def azu(face="base", pose="idle", p=AZU0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tomei(p=TOMEI_W, look=REI0, hz=1.6, **k): return dict(p=p, look=look, hz=hz, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_slam", ("cu", "azu", REI0, 1.05, -0.25, 0.0, 30, 0.0), light="curse", props={"anpan": (1.62, 2.38, 1.04)},
     rei=rei(), shin=shin("shock", "flail"), azu=azu("angrytalk", "slam", bow=18), tomei=tomei(look=AZU0))
shot("s_azu_cu_angry", ("cu", "azu", REI0, 0.9, 0.12, -0.03, 38, 0.0), light="dim", azu=azu("angrytalk", "point"))
shot("s_rei_cu_azu", ("cu", "rei", AZU0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_azu_shock", ("cu", "azu", REI0, 0.9, 0.1, -0.03, 38, 0.0), azu=azu("shocktalk"))
shot("s_azu_angry", ("cu", "azu", REI0, 0.9, -0.12, -0.03, 38, 0.0), light="dim", azu=azu("angrytalk", "slam", bow=16))
# ---------------------------------------------------------------- 第1幕：透明人間
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=TOMEI_C), shin=shin(look=REI0), tomei=tomei(p=TOMEI_C, look=REI0))
shot("s_tomei_enter", ("cu", "tomei", (1.6, -1.6), 0.9, 0.1, 0.0, 34, 0.0), tomei=tomei(p=(1.5, -3.5), look=(1.6, -1.6), gloves="down"))
shot("s_shin_cu", ("cu", "shin", AZU0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_tomei_cu", ("cu", "tomei", (1.3, 0.9), 0.75, -0.08, 0.0, 36, 0.0), rei=rei(look=TOMEI_C), tomei=tomei(p=TOMEI_C, look=(1.3, 0.9), tears=2))
shot("s_tomei_coins", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.4, 1.01), 50), props={"tray": COUNTER, "coins": (1.62, 2.4, 1.03)}, rei=rei(look=TOMEI_C),
     tomei=tomei(p=TOMEI_C, look=REI0, gloves="down"))
shot("s_rei_count", ("cu", "rei", TOMEI_C, 1.0, -0.15, 0.0, 36, -0.35), props={"tray": (1.6, 2.75, 1.012), "coins": (1.6, 2.75, 1.03)},
     rei=rei("coldtalk", "give", look=TOMEI_C))
shot("s_rei_cu", ("cu", "rei", TOMEI_C, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=TOMEI_C), shin=shin(look=TOMEI_C))
shot("s_tomei_cu2", ("cu", "tomei", (1.3, 0.9), 0.75, 0.08, 0.0, 36, 0.0), rei=rei(look=TOMEI_C), tomei=tomei(p=TOMEI_C, look=(1.3, 0.9), tears=4, gloves="hand"))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=TOMEI_C), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
# ---------------------------------------------------------------- 第2幕：小豆洗い
shot("s_door_azu", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.0), 32), light="dim", azu=azu("smug", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_azu_enter", ("cu", "azu", (1.6, -1.2), 1.0, 0.15, 0.0, 34, -0.15), light="dim", azu=azu("smugtalk", p=(1.5, -3.4), look=(1.6, -1.2)))
shot("s_azu_full", ("xyz", (2.6, -1.4, 1.15), (1.5, -3.1, 0.8), 28), azu=azu("count", p=(1.5, -3.1), look=(2.2, 0.0)), tomei=tomei(look=(1.5, -3.1)))
shot("s_azu_count_cu", ("cu", "azu", REI0, 0.85, 0.12, -0.03, 38, -0.05), light="dim", azu=azu("count"))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_azu_counter", ("xyz", (0.7, 1.05, 1.5), (1.75, 2.55, 1.05), 30), light="dim", props={"anpan": (1.62, 2.38, 1.04)},
     rei=rei(), shin=shin("shock"), azu=azu("angrytalk", "slam", bow=18), tomei=tomei(look=AZU0))
shot("s_rei_anpan", ("cu", "rei", AZU0, 1.0, -0.15, 0.0, 36, -0.3), props={"anpan": "rei:give"}, rei=rei("coldtalk", "give"))
shot("s_azu_yen1", ("cu", "azu", REI0, 1.05, 0.12, 0.0, 34, -0.3), light="dim", props={"yen1s": COUNTER}, azu=azu("angrytalk", "slam", bow=16))
shot("s_shin_shock", ("cu", "shin", AZU0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail"))
shot("s_azu_smug", ("cu", "azu", REI0, 0.9, -0.1, -0.03, 38, 0.0), light="dim", azu=azu("smugtalk"))
# ---------------------------------------------------------------- ROUND 3
shot("s_azu_tomei", ("cu", "azu", (1.3, 0.9), 0.9, 0.1, -0.03, 38, -0.05), light="dim", props={"tray": COUNTER, "coins": (1.62, 2.4, 1.03)},
     azu=azu("smugtalk", look=(1.3, 0.9)))
shot("s_azu_scatter", ("xyz", (1.0, 1.0, 1.5), (1.8, 2.2, 1.05), 30), light="dim", props={"tray": COUNTER, "floorc": (1.95, 1.65, 0.0)},
     azu=azu("angry", "idle", p=(1.75, 1.95), bow=28), tomei=tomei(look=(1.75, 1.95), hz=1.55))
shot("s_coins_floor", ("xyz", (2.0, 1.1, 0.75), (1.95, 1.65, 0.0), 36), light="dim", props={"floorc": (1.95, 1.65, 0.0)},
     azu=azu("smugtalk", "point", p=(1.6, 2.0), look=(1.95, 1.4)))
shot("s_tomei_cry", ("cu", "tomei", (2.0, 0.7), 0.75, 0.0, 0.0, 36, 0.0), light="dim", tomei=tomei(look=(2.0, 0.7), tears=4, nod=15))
shot("s_azu_gloat", ("cu", "azu", (1.9, 1.2), 0.9, 0.2, 0.05, 36, -0.02), light="curse", azu=azu("smugtalk", "point", look=(1.9, 1.2)))
shot("s_shin_sad", ("cu", "shin", AZU0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
shot("s_rei_eyes", ("cu", "rei", AZU0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_azu_vs", ("cu", "azu", REI0, 0.9, 0.0, -0.03, 42, -0.02), light="curse", azu=azu("smug"))
shot("s_rei_vs", ("cu", "rei", AZU0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rei_bag", ("cu", "rei", AZU0, 1.0, -0.15, 0.0, 36, -0.3), props={"bag": "rei:give"}, rei=rei("coldtalk", "give"))
shot("s_beans_cu", ("xyz", (1.62, 2.02, 1.35), (1.62, 2.45, 1.03), 46), props={"tray": COUNTER, "beans": (1.62, 2.4, 1.02), "bag": (1.85, 2.5, 1.1)})
shot("s_azu_count", ("cu", "azu", REI0, 0.85, 0.15, 0.05, 36, -0.3), props={"tray": COUNTER, "beans": (1.62, 2.4, 1.02)}, azu=azu("count", "count", bow=28))
shot("s_coin_drop", ("xyz", (1.25, 1.95, 1.3), (1.65, 2.4, 1.05), 40), props={"tray": COUNTER, "beans": (1.62, 2.4, 1.02), "dropc": (1.48, 2.32, 1.12, 40)},
     azu=azu("count", "count", bow=28))
shot("s_shin_cheer", ("cu", "shin", AZU0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist"))
shot("s_azu_cry", ("cu", "azu", REI0, 0.9, -0.1, -0.03, 38, 0.0), azu=azu("crytalk"))
shot("s_river", ("xyz", (1.3, -5.2, 1.0), (1.5, -7.6, 0.85), 30), light="night", azu=azu("blink", p=(1.5, -7.6), look=(1.6, -9.0), bow=25))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_azu_soft", ("cu", "azu", REI0, 0.9, 0.1, -0.03, 38, 0.0), azu=azu("soft"))
shot("s_count2", ("xyz", (1.55, 3.0, 1.55), (1.7, 1.9, 1.3), 28), props={"tray": (1.68, 2.4, 1.012), "beans": (1.68, 2.4, 1.02)},
     azu=azu("count", "count", p=(1.45, 1.95), look=(1.6, 2.6), bow=22), tomei=tomei(p=(1.9, 1.85), look=(1.75, 2.6), hz=1.5, gloves="count", nod=20))
shot("s_azu_later", ("cu", "azu", REI0, 1.0, 0.15, -0.03, 36, -0.2), props={"anpan": (1.62, 2.38, 1.04)}, azu=azu("soft"))
shot("s_tomei_wave", ("cu", "tomei", (1.6, -1.6), 0.9, 0.0, 0.0, 34, 0.0), tomei=tomei(p=(1.5, -3.5), look=(1.6, -1.6), gloves="wave"))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.2), (1.5, -6.0, 0.8), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
