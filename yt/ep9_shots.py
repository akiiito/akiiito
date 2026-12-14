"""
yt/ep9_shots.py ― 長編 第9話の止め絵（コマ）の中身。render_ep9.py（Blender）と make_ep.py（EP=9）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  提灯お化け（choc）は少し浮いている。flame：out / weak / normal / bright（中の火の強さ＝紙の光り方とまわりの明かり）
  透明人間は体を描かない（帽子・サングラス・マスク・手ぶくろ）。hz は顔の高さ。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
CHOC0 = (1.62, 1.95)           # 提灯お化け（レイのレジの前）
TOMEI_C = (1.62, 1.8)          # 透明人間（第1幕：レイのレジの前）
TOMEI_W = (2.45, 1.5)          # 透明人間（提灯お化けが来てから、横で待つ）
COUNTER = (1.62, 2.4, 1.012)
ROAD = (1.5, -7.2)             # 外の夜道

def rei(face="cold", pose="idle", p=REI0, look=CHOC0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=CHOC0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def choc(face="base", pose="idle", p=CHOC0, look=REI0, flame="normal", **k): return dict(p=p, look=look, face=face, pose=pose, flame=flame, **k)
def tomei(p=TOMEI_W, look=REI0, hz=1.6, **k): return dict(p=p, look=look, hz=hz, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_choc", ("cu", "choc", REI0, 1.96, 0.3, 0.0, 30, 0.0), light="dim",
     rei=rei(), shin=shin("shock", "flail"), choc=choc("angrytalk", "proud", flame="bright"), tomei=tomei(look=CHOC0))
shot("s_rei_cu_choc", ("cu", "rei", CHOC0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_choc_cu_smug", ("cu", "choc", REI0, 1.67, 0.15, 0.0, 36, 0.0), choc=choc("smugtalk", "proud"))
shot("s_choc_cu", ("cu", "choc", REI0, 1.67, -0.12, 0.0, 36, 0.0), choc=choc("talk"))
shot("s_choc_shock", ("cu", "choc", REI0, 1.67, 0.1, 0.0, 36, 0.0), choc=choc("shocktalk", "panic"))
shot("s_choc_angry", ("cu", "choc", REI0, 1.67, -0.15, 0.0, 36, 0.0), light="dim", choc=choc("angrytalk", "slam", flame="bright", bow=8))
shot("s_choc_point", ("cu", "choc", REI0, 1.81, 0.2, 0.05, 34, 0.0), choc=choc("angrytalk", "point", look=(1.0, 3.0)))
shot("s_choc_panic", ("cu", "choc", REI0, 1.74, 0.12, 0.0, 36, 0.0), choc=choc("shocktalk", "panic", flame="weak"))
# ---------------------------------------------------------------- 第1幕：透明人間
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=TOMEI_C), shin=shin(look=REI0), tomei=tomei(p=TOMEI_C, look=REI0))
shot("s_door_tomei", ("xyz", (1.45, -2.6, 1.3), (1.5, -4.6, 1.15), 34), tomei=tomei(p=(1.5, -4.4), look=(1.5, 0), gloves="down"))
shot("s_tomei_enter", ("cu", "tomei", (1.6, -1.6), 0.9, 0.1, 0.0, 34, 0.0), tomei=tomei(p=(1.5, -3.5), look=(1.6, -1.6), gloves="down"))
shot("s_shin_cu", ("cu", "shin", CHOC0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_shin_shock", ("cu", "shin", CHOC0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail"))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=TOMEI_C), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
shot("s_tomei_cu", ("cu", "tomei", (1.3, 0.9), 0.75, -0.08, 0.0, 36, 0.0), rei=rei(look=TOMEI_C), tomei=tomei(p=TOMEI_C, look=(1.3, 0.9)))
shot("s_tomei_cu2", ("cu", "tomei", (1.3, 0.9), 0.75, 0.08, 0.0, 36, 0.0), rei=rei(look=TOMEI_C), tomei=tomei(p=TOMEI_C, look=(1.3, 0.9), gloves="hand"))
shot("s_tomei_sad", ("cu", "tomei", (1.3, 0.9), 0.75, 0.0, 0.0, 36, 0.0), light="dim", rei=rei(look=TOMEI_C), tomei=tomei(p=TOMEI_C, look=(1.3, 0.9), tears=2, nod=12))
shot("s_rei_cu", ("cu", "rei", TOMEI_C, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=TOMEI_C), shin=shin(look=TOMEI_C))
shot("s_tomei_wait", ("xyz", (1.0, 0.2, 1.55), (2.45, 1.6, 1.2), 32), rei=rei(look=TOMEI_W), shin=shin(look=TOMEI_W), tomei=tomei(look=(1.62, 2.6), nod=10))
# ---------------------------------------------------------------- 第2幕：提灯お化け
shot("s_door_choc", ("xyz", (1.45, -2.4, 1.35), (1.5, -4.6, 1.3), 32), choc=choc("smug", "proud", p=(1.5, -4.5), look=(1.5, 0), flame="bright"))
shot("s_choc_enter", ("cu", "choc", (1.6, -1.2), 1.89, 0.15, 0.0, 34, -0.05), choc=choc("angrytalk", "panic", p=(1.5, -3.4), look=(1.6, -1.2), flame="bright"))
shot("s_choc_full", ("xyz", (2.6, -1.4, 1.25), (1.5, -3.1, 1.15), 28), choc=choc("smug", "proud", p=(1.5, -3.1), look=(2.2, 0.0)), tomei=tomei(look=(1.5, -3.1)))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_choc_counter", ("xyz", (0.7, 1.05, 1.5), (1.75, 2.55, 1.15), 30), rei=rei(), shin=shin("shock"), choc=choc("talk", "point", look=(1.0, 3.0)), tomei=tomei(look=CHOC0))
shot("s_rei_stop", ("cu", "rei", (1.9, 2.0), 1.0, 0.1, 0.0, 36, -0.15), rei=rei("coldtalk", "stop", look=(1.9, 2.0)))
shot("s_rei_eyes", ("cu", "rei", CHOC0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
shot("s_choc_rack", ("cu", "choc", (2.9, 0.4), 1.89, 0.25, 0.05, 32, 0.0), light="dim", choc=choc("smugtalk", "point", p=(2.4, 1.1), look=(3.2, 0.6), flame="bright"))
shot("s_rei_ext", ("cu", "rei", CHOC0, 1.15, -0.2, 0.0, 34, -0.3), props={"ext": "rei:ext"}, rei=rei("cold", "ext"))
shot("s_rei_ext_cu", ("cu", "rei", CHOC0, 0.85, 0.15, 0.0, 40, -0.15), props={"ext": "rei:ext"}, rei=rei("coldtalk", "ext"))
# ---------------------------------------------------------------- ROUND 3
shot("s_choc_tomei", ("cu", "choc", (2.6, 1.0), 1.81, 0.2, 0.0, 34, 0.0), light="dim", choc=choc("smugtalk", "point", p=(2.0, 1.75), look=TOMEI_W, flame="bright"))
shot("s_tomei_cry", ("cu", "tomei", (2.0, 0.7), 0.75, 0.0, 0.0, 36, 0.0), light="dim", tomei=tomei(look=(2.0, 0.7), tears=4, nod=15))
shot("s_choc_gloat", ("cu", "choc", (1.6, 1.0), 1.67, 0.25, 0.05, 34, -0.02), light="curse", choc=choc("smugtalk", "proud", p=(2.0, 1.75), look=(1.6, 1.0), flame="bright"))
shot("s_shin_sad", ("cu", "shin", CHOC0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
shot("s_choc_flicker", ("cu", "choc", REI0, 1.59, -0.1, 0.0, 38, 0.0), light="dim", choc=choc("shock", flame="weak"))
# ---------------------------------------------------------------- FINAL
shot("s_choc_vs", ("cu", "choc", REI0, 1.67, 0.0, 0.0, 40, -0.02), light="curse", choc=choc("smug", "proud", flame="bright"))
shot("s_rei_vs", ("cu", "rei", CHOC0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_choc_stub", ("cu", "choc", REI0, 1.2, 0.1, -0.15, 40, -0.35), light="dim", props={"stub": "choc:chand"}, choc=choc("cry", "shy", flame="weak"))
shot("s_choc_cry", ("cu", "choc", REI0, 1.59, -0.1, 0.0, 38, 0.0), light="dim", choc=choc("crytalk", "shy", flame="weak"))
shot("s_memory_road", ("xyz", (2.6, -4.6, 1.1), (1.5, -7.4, 1.6), 30), light="dark", props={"street": (0.6, -7.6, 0, 0)},
     choc=choc("soft", "idle", p=(1.5, -7.6), look=(2.6, -4.6), flame="bright", z=0.9))
shot("s_rei_candle", ("cu", "rei", CHOC0, 1.0, -0.15, 0.0, 36, -0.2), props={"candle": "rei:give"}, rei=rei("cold", "give"))
shot("s_choc_lit", ("cu", "choc", REI0, 1.74, 0.1, 0.0, 36, 0.0), choc=choc("soft", "shy", flame="bright"))
shot("s_rei_point", ("cu", "rei", (1.0, 1.4), 1.0, 0.25, 0.0, 34, -0.15), rei=rei("coldtalk", "point", look=TOMEI_W))
shot("s_choc_bow", ("cu", "choc", (2.8, 1.0), 1.74, 0.0, 0.0, 36, 0.0), choc=choc("crytalk", "shy", p=(2.0, 1.7), look=TOMEI_W, flame="bright", bow=25))
shot("s_shin_cheer", ("cu", "shin", CHOC0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist"))
shot("s_choc_soft", ("cu", "choc", REI0, 1.67, 0.12, 0.0, 38, 0.0), choc=choc("soft", flame="bright"))
shot("s_choc_coins", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.4, 1.01), 50), props={"tray": COUNTER, "coins": (1.62, 2.4, 1.03)}, rei=rei(),
     choc=choc("soft", "shy", flame="bright"))
shot("s_pair", ("xyz", (0.9, 0.2, 1.6), (2.15, 1.65, 1.3), 30), rei=rei(look=(2.2, 1.6)),
     choc=choc("soft", "idle", p=(1.95, 1.75), look=TOMEI_W, flame="bright"), tomei=tomei(look=(1.95, 1.75), gloves="hand"))
# ---------------------------------------------------------------- 余韻：夜道
shot("s_street_walk", ("xyz", (2.9, -5.0, 1.2), (1.6, -7.3, 1.2), 30), light="dark", props={"street": (0.5, -8.2, 0, 0)},
     choc=choc("soft", "idle", p=(1.25, -7.2), look=(1.25, -12), flame="bright"), tomei=tomei(p=(1.8, -7.2), look=(1.8, -12)))
shot("s_street_cu", ("cu", "choc", (3.0, -6.0), 1.74, 0.2, 0.05, 36, 0.0), light="dark",
     choc=choc("soft", "idle", p=(1.25, -7.2), look=(1.8, -7.2), flame="bright"), tomei=tomei(p=(1.8, -7.2), look=(1.25, -7.2), gloves="wave"))
# ---------------------------------------------------------------- 後日談
shot("s_tomei_wave", ("cu", "tomei", (1.6, -1.6), 0.9, 0.0, 0.0, 34, 0.0), tomei=tomei(p=(1.5, -3.5), look=(1.6, -1.6), gloves="wave"))
shot("s_choc_later", ("cu", "choc", REI0, 1.74, 0.15, 0.0, 36, -0.05), choc=choc("blink", "shy"))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.3, 1.4), (1.5, -6.0, 1.3), 30), light="night", tall=dict(p=(1.5, -5.4), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
