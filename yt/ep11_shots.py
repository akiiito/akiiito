"""
yt/ep11_shots.py ― 長編 第11話の止め絵（コマ）の中身。render_ep11.py（Blender）と make_ep.py（EP=11）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  鎌鼬（kama）は小豆洗い（azu）の右となり。ケーキはレイのレジのカウンターの上。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
AZU0 = (1.62, 1.95)            # 小豆洗い（レイのレジの前）
KAMA0 = (2.3, 1.85)            # 鎌鼬（小豆洗いの右となり）
DOOR_IN = (1.5, -3.4)
COUNTER = (1.62, 2.4, 1.012)

def rei(face="cold", pose="idle", p=REI0, look=AZU0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=AZU0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def azu(face="base", pose="box", p=AZU0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="smug", pose="idle", p=KAMA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭：箱をひったくる
shot("s_hook_grab", ("xyz", (0.9, 1.0, 1.55), (1.95, 2.1, 1.15), 30), light="dim", props={"cbox": "kama:grab"},
     rei=rei(look=KAMA0), shin=shin("shock", "flail", look=KAMA0), azu=azu("shocktalk", "panic", look=KAMA0), kama=kama("smugtalk", "grab", p=(2.05, 1.75), look=(1.5, 1.2)))
shot("s_azu_shock", ("cu", "azu", REI0, 0.9, 0.1, -0.03, 38, 0.0), azu=azu("shocktalk", "box"))
shot("s_rei_cu_kama", ("cu", "rei", KAMA0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk", look=KAMA0), shin=shin(look=KAMA0))
shot("s_kama_shock", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.0), kama=kama("shocktalk", "hold"), props={"cbox": "kama:box"})
# ---------------------------------------------------------------- 第1幕：小豆洗いのケーキ
shot("s_store_xmas", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_door_azu", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.0), 32), azu=azu("soft", "idle", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_azu_enter", ("cu", "azu", (1.6, -1.2), 1.0, 0.15, 0.0, 34, -0.15), azu=azu("smugtalk", "idle", p=DOOR_IN, look=(1.6, -1.2)))
shot("s_shin_cu", ("cu", "shin", AZU0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_azu_cu", ("cu", "azu", REI0, 0.9, 0.12, -0.03, 38, 0.0), azu=azu("talk", "idle"))
shot("s_rei_cu", ("cu", "rei", AZU0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk"), shin=shin())
shot("s_azu_count", ("cu", "azu", REI0, 0.85, 0.15, 0.0, 36, -0.1), azu=azu("smugtalk", "count"))
shot("s_azu_smile", ("cu", "azu", REI0, 0.9, -0.1, -0.03, 38, 0.0), azu=azu("talk", "idle"))
shot("s_shin_moved", ("cu", "shin", AZU0, 0.95, 0.1, 0.0, 38, 0.0), rei=rei(), shin=shin("blushsmile", "fist"))
shot("s_azu_slip", ("cu", "azu", REI0, 1.0, 0.12, 0.0, 34, -0.2), azu=azu("smugtalk", "count"))
shot("s_azu_box", ("cu", "azu", REI0, 0.9, 0.12, -0.03, 38, 0.0), azu=azu("talk", "box"))
shot("s_rei_box", ("cu", "rei", AZU0, 1.5, -0.15, 0.0, 34, -0.5), props={"cbox": "rei:hold"}, rei=rei("cold", "give"))
# ---------------------------------------------------------------- 第2幕：鎌鼬
shot("s_door_kama", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.0), 32), light="dim", kama=kama("smug", "idle", p=(1.5, -4.5), look=(1.5, 0)), props={"cbox": COUNTER})
shot("s_kama_enter", ("cu", "kama", (1.6, -1.2), 0.95, 0.15, 0.0, 34, -0.1), light="dim", kama=kama("smugtalk", "slash", p=DOOR_IN, look=(1.6, -1.2)))
shot("s_kama_full", ("xyz", (2.7, -1.3, 1.15), (1.5, -3.1, 0.85), 28), light="dim", kama=kama("smug", "proud", p=(1.5, -3.1), look=(2.2, 0.0)))
shot("s_shin_shock", ("cu", "shin", KAMA0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail", look=KAMA0))
shot("s_kama_smug", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.0), light="dim", kama=kama("smugtalk", "proud"))
shot("s_kama_angry", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), light="dim", kama=kama("angrytalk", "slash"))
shot("s_kama_slash", ("cu", "kama", REI0, 1.15, 0.2, 0.05, 32, 0.0), light="curse", kama=kama("angrytalk", "slash"))
shot("s_slip_cut", ("cu", "kama", REI0, 0.9, -0.2, 0.05, 32, -0.05), light="curse", kama=kama("angrytalk", "slash"))
shot("s_kama_pen", ("cu", "kama", REI0, 0.85, 0.12, 0.05, 36, -0.15), light="dim", kama=kama("smugtalk", "hold", bow=15))
shot("s_rei_eyes", ("cu", "rei", KAMA0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei(look=KAMA0))
# ---------------------------------------------------------------- ROUND 3
shot("s_box_slash", ("xyz", (1.0, 1.0, 1.55), (1.85, 2.3, 1.15), 30), light="curse", props={"cbox": COUNTER},
     rei=rei(look=KAMA0), azu=azu("shock", "panic", look=KAMA0), kama=kama("angrytalk", "slash", p=(2.15, 2.0), look=(1.62, 2.4)))
shot("s_azu_cry", ("cu", "azu", REI0, 0.9, -0.1, -0.03, 38, 0.05), light="dim", props={"cbox": "azu:box"}, azu=azu("crytalk", "box", bow=18))
shot("s_kama_gloat", ("cu", "kama", (1.9, 1.0), 0.9, 0.2, 0.05, 36, -0.02), light="curse", kama=kama("smugtalk", "proud", look=(1.9, 1.0)))
shot("s_shin_sad", ("cu", "shin", AZU0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
# ---------------------------------------------------------------- FINAL
shot("s_kama_vs", ("cu", "kama", REI0, 0.9, 0.0, -0.03, 42, -0.02), light="curse", kama=kama("smug"))
shot("s_rei_vs", ("cu", "rei", KAMA0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei(look=KAMA0))
shot("s_rei_open", ("xyz", (1.62, 1.75, 1.55), (1.6, 2.9, 1.2), 34), props={"cbox": (1.6, 2.62, 1.012)}, rei=rei("coldtalk", "give"))
shot("s_cake_cut", ("xyz", (1.62, 2.0, 1.4), (1.62, 2.42, 1.06), 44), props={"cakecut": (1.62, 2.4, 1.012)})
shot("s_memory", ("xyz", (1.0, 0.8, 1.3), (2.3, 1.85, 1.0), 36), light="night", kama=kama("cry", "hold", bow=20, look=(2.3, 0.5)))
shot("s_kama_cry", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.05), kama=kama("crytalk", "cry"))
shot("s_azu_give", ("cu", "azu", KAMA0, 0.8, 0.1, -0.03, 38, -0.05), azu=azu("talk", "count", look=KAMA0))
shot("s_shin_cheer", ("cu", "shin", KAMA0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist", look=KAMA0))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_rei_plates", ("xyz", (1.68, 1.95, 1.5), (1.7, 2.6, 1.0), 34), props={"plates": (1.55, 2.55, 1.012), "cakecut": (1.92, 2.5, 1.012)}, rei=rei("cold", "give"))
shot("s_kama_eat", ("cu", "kama", REI0, 0.85, 0.1, -0.03, 38, -0.05), kama=kama("softtalk", "hold"))
shot("s_kama_soft", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.0), kama=kama("softtalk", "idle"))
shot("s_door_kama2", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.0), 32), kama=kama("soft", "idle", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_pair", ("xyz", (1.4, 3.0, 1.7), (1.95, 1.85, 1.2), 32), props={"tray": (1.75, 2.4, 1.012)},
     azu=azu("soft", "count", p=(1.5, 1.95), look=(1.65, 2.6), bow=22), kama=kama("soft", "hold", p=(2.0, 1.9), look=(1.8, 2.6), bow=20))
shot("s_kama_shin", ("xyz", (1.85, 2.05, 1.6), (2.62, 2.95, 1.3), 30), rei=rei(look=KAMA0), shin=shin("shock", "flail", look=(2.6, 2.5)), kama=kama("smugtalk", "grab", p=(2.6, 2.5), look=SHIN0))
shot("s_kama_serve", ("xyz", (1.15, 1.45, 1.55), (1.85, 2.3, 1.12), 32), props={"cakecut": (1.7, 2.42, 1.012), "plates": (1.95, 2.55, 1.012)},
     rei=rei(look=KAMA0), kama=kama("smugtalk", "slash", p=(2.15, 2.0), look=(1.75, 2.45)))
shot("s_river", ("xyz", (1.3, -5.2, 1.0), (1.5, -7.6, 0.85), 30), light="night", azu=azu("talk", "count", p=(1.3, -7.6), look=(1.5, -9.0), bow=15),
     kama=kama("soft", "hold", p=(1.8, -7.7), look=(1.5, -9.0), bow=10))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.2), (1.5, -6.0, 0.8), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
