"""
yt/ep6_shots.py ― 長編 第6話の止め絵（コマ）の中身。render_ep6.py（Blender）と make_ep.py（EP=6）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
NEKO0 = (1.62, 1.95)           # 猫又（レイのレジの前）
TAN0 = (1.62, 1.75)            # 子だぬき（第1幕：レイのレジの前）
TAN_W = (2.35, 1.5)            # 子だぬき（猫又が来てから、横で待つ）
NEKO_T = (1.95, 1.9)           # 猫又（子だぬきに近づく）
COUNTER = (1.62, 2.42, 1.012)

def rei(face="cold", pose="idle", p=REI0, look=NEKO0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=NEKO0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def neko(face="base", pose="idle", p=NEKO0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tan(face="base", pose="idle", p=TAN_W, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_slam", ("cu", "neko", REI0, 1.05, -0.25, 0.0, 30, 0.0), light="curse", props={"half": (1.62, 2.4, 1.01)},
     rei=rei(), shin=shin("shock", "flail"), neko=neko("angrytalk", "slam", bow=12), tan=tan("shock", look=NEKO0))
shot("s_neko_cu_angry", ("cu", "neko", REI0, 0.85, 0.12, 0.0, 40, -0.05), light="dim", neko=neko("angrytalk", "point"))
shot("s_rei_cu_neko", ("cu", "rei", NEKO0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_neko_shock", ("cu", "neko", REI0, 0.85, 0.1, 0.0, 40, -0.05), neko=neko("shocktalk"))
shot("s_neko_angry", ("cu", "neko", REI0, 0.85, -0.1, 0.0, 40, -0.05), light="dim", neko=neko("angrytalk", "slam", bow=8))
# ---------------------------------------------------------------- 第1幕：子だぬき
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=TAN0), shin=shin(look=REI0), tan=tan("smile", p=TAN0))
shot("s_tan_enter", ("cu", "tan", (1.6, -1.6), 1.1, 0.15, 0.25, 32, -0.25), tan=tan("smiletalk", "happy", p=(1.5, -3.6), look=(1.6, -1.6)))
shot("s_shin_cu", ("cu", "shin", NEKO0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_tan_cu", ("cu", "tan", (1.3, 0.9), 0.8, -0.1, 0.05, 36, 0.0), rei=rei(look=TAN0), tan=tan("talk", p=TAN0, look=(1.3, 0.9)))
shot("s_tan_coins", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.4, 1.01), 50), props={"tray": COUNTER, "coins": (1.62, 2.4, 1.03)}, rei=rei(look=TAN0))
shot("s_rei_count", ("cu", "rei", TAN0, 1.0, -0.15, 0.0, 36, -0.35), props={"tray": (1.6, 2.75, 1.012), "coins": (1.6, 2.75, 1.03)},
     rei=rei("coldtalk", "give", look=TAN0), tan=tan(p=TAN0))
shot("s_rei_cu", ("cu", "rei", TAN0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=TAN0), shin=shin(look=TAN0))
shot("s_tan_smile", ("cu", "tan", (1.3, 0.9), 0.8, 0.1, 0.05, 36, 0.0), rei=rei(look=TAN0), tan=tan("smile", p=TAN0, look=(1.3, 0.9)))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=TAN0), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
# ---------------------------------------------------------------- 第2幕：猫又
shot("s_door_neko", ("xyz", (1.45, -2.3, 1.5), (1.5, -4.6, 1.25), 30), light="dim", neko=neko("smug", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_neko_enter", ("cu", "neko", (1.6, -1.2), 1.1, 0.2, 0.0, 32, -0.1), light="dim", neko=neko("talk", p=(1.5, -3.4), look=(1.6, -1.2)))
shot("s_neko_full", ("xyz", (2.7, -1.2, 1.3), (1.5, -3.1, 0.95), 28), neko=neko("smug", p=(1.5, -3.1), look=(2.2, 0.0)), tan=tan("shock", look=(1.5, -3.1)))
shot("s_neko_cu", ("cu", "neko", REI0, 0.9, -0.1, 0.0, 40, -0.05), neko=neko("talk"))
shot("s_neko_hold", ("cu", "neko", REI0, 1.05, 0.15, 0.0, 36, -0.3), light="dim", props={"half": "neko:hold"}, neko=neko("smug", "hold"))
shot("s_neko_counter", ("xyz", (0.6, 1.0, 1.6), (1.75, 2.6, 1.15), 30), light="dim", props={"half": (1.62, 2.4, 1.01)},
     rei=rei(), shin=shin("shock"), neko=neko("angrytalk", "slam", bow=10), tan=tan("shock", look=NEKO0))
shot("s_rei_scale", ("cu", "rei", NEKO0, 1.0, -0.15, 0.0, 36, -0.35), props={"scale": (1.6, 2.7, 1.01), "half": (1.6, 2.71, 1.075)}, rei=rei("coldtalk", "give"))
shot("s_scale_cu", ("xyz", (1.62, 2.02, 1.35), (1.62, 2.5, 1.05), 46), props={"scale": (1.62, 2.5, 1.01), "half": (1.62, 2.51, 1.075)})
# ---------------------------------------------------------------- ROUND 2
shot("s_neko_cup", ("cu", "neko", REI0, 0.95, 0.12, 0.0, 38, -0.15), light="dim", props={"cup": "neko:hold"}, neko=neko("angrytalk", "hold"))
shot("s_shin_shock", ("cu", "shin", NEKO0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail"))
shot("s_rei_blow", ("cu", "rei", NEKO0, 0.85, 0.1, 0.0, 40, -0.15), props={"cup": "rei:give"}, rei=rei("blink", "give"))
# ---------------------------------------------------------------- ROUND 3
shot("s_neko_tan", ("xyz", (3.0, 1.95, 1.6), (2.1, 1.7, 1.32), 30), light="dim", props={"inari": "tan:thold"},
     neko=neko("smugtalk", p=NEKO_T, look=TAN_W), tan=tan("shock", "hold", look=NEKO_T))
shot("s_tan_hold", ("cu", "tan", (2.0, 0.6), 0.95, 0.1, 0.05, 36, -0.3), props={"inari": "tan:thold"}, tan=tan("shock", "hold", look=(2.0, 0.6)))
shot("s_neko_bite", ("cu", "neko", (1.6, 1.0), 0.9, 0.1, 0.0, 38, -0.05), light="dim", props={"inarih": "neko:hold"}, neko=neko("smug", "hold", p=NEKO_T, look=(1.6, 1.0)))
shot("s_neko_smug", ("cu", "neko", (1.6, 1.0), 0.9, -0.1, 0.0, 38, -0.05), light="dim", props={"inarih": "neko:hold"}, neko=neko("smugtalk", "hold", p=NEKO_T, look=(1.6, 1.0)))
shot("s_tan_cry", ("cu", "tan", (2.0, 0.6), 0.8, -0.05, 0.05, 36, 0.0), light="dim", tan=tan("crytalk", "cry", look=(2.0, 0.6)))
shot("s_neko_paw", ("xyz", (0.9, 1.15, 1.55), (1.75, 2.3, 1.15), 30), light="dim", props={"scratch": COUNTER},
     neko=neko("angrytalk", "paw", bow=12), rei=rei())
shot("s_neko_gloat", ("cu", "neko", (1.9, 1.2), 0.9, 0.2, 0.08, 36, -0.04), light="curse", neko=neko("smugtalk", "paw", look=(1.9, 1.2)))
shot("s_shin_sad", ("cu", "shin", NEKO0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
shot("s_rei_eyes", ("cu", "rei", NEKO0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_neko_vs", ("cu", "neko", REI0, 0.9, 0.0, 0.0, 44, -0.06), light="curse", neko=neko("smug", "paw"))
shot("s_rei_vs", ("cu", "rei", NEKO0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rei_slips", ("cu", "rei", NEKO0, 1.0, -0.15, 0.0, 36, -0.35), props={"slips": (1.6, 2.72, 1.012)}, rei=rei("coldtalk", "give"))
shot("s_slips_cu", ("xyz", (1.62, 2.05, 1.35), (1.62, 2.5, 1.03), 46), props={"slips": (1.62, 2.5, 1.012)})
shot("s_memory", ("xyz", (1.0, 1.7, 1.4), (1.62, 2.45, 1.02), 36), light="night",
     props={"bento": (1.5, 2.45, 1.01), "plate": (1.78, 2.42, 1.012), "hashi": (1.62, 2.3, 1.012)})
shot("s_neko_sad", ("cu", "neko", REI0, 0.85, -0.1, 0.0, 40, -0.05), neko=neko("sad"))
shot("s_rei_plate", ("xyz", (1.1, 1.6, 1.55), (1.62, 2.6, 1.15), 32), props={"plate": (1.78, 2.45, 1.012), "hashi": (1.6, 2.4, 1.012), "half": (1.45, 2.42, 1.01)},
     rei=rei("base", "give"), neko=neko("sad"))
shot("s_shin_cheer", ("cu", "shin", NEKO0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist"))
shot("s_neko_cry", ("cu", "neko", REI0, 0.9, -0.1, 0.0, 38, -0.06), neko=neko("crytalk", "cry"))
# ---------------------------------------------------------------- 余韻
shot("s_neko_give", ("xyz", (3.0, 1.95, 1.6), (2.1, 1.7, 1.3), 30), props={"inari": "neko:hold"},
     neko=neko("soft", "hold", p=NEKO_T, look=TAN_W), tan=tan("smile", "happy", look=NEKO_T))
shot("s_neko_soft", ("cu", "neko", REI0, 0.85, 0.1, 0.0, 40, -0.05), neko=neko("soft"))
shot("s_share", ("xyz", (1.55, 3.0, 1.6), (1.95, 1.85, 1.15), 30), props={"half": (1.92, 2.4, 1.01), "plate": (2.12, 2.4, 1.012), "hashi": (1.95, 2.3, 1.012)},
     neko=neko("soft", p=(1.72, 1.85), look=(1.9, 2.6)), tan=tan("smile", p=(2.17, 1.8), look=(2.0, 2.6)))
shot("s_neko_later", ("cu", "neko", REI0, 1.05, 0.15, 0.0, 36, -0.25), props={"bento": (1.62, 2.4, 1.01), "hashi": (1.8, 2.42, 1.012)}, neko=neko("soft", "slam", bow=10))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.2), (1.5, -6.0, 0.75), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
