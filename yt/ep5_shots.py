"""
yt/ep5_shots.py ― 長編 第5話の止め絵（コマ）の中身。render_ep5.py（Blender）と make_ep.py（EP=5）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  河童は頭の上にお皿があるので、アップは少し上を見る。お皿の水は dry=True で消える。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
KWT0 = (1.62, 1.95)            # 河太郎（レイのレジの前）
KWT_M = (1.35, 0.7)            # 河太郎（店に入ってすぐ）
KAP_C = (1.62, 1.85)           # 河童さん（第1幕：レイのレジの前）
KAP_W = (2.35, 1.55)           # 河童さん（河太郎が来てから、横で待つ）

def rei(face="cold", pose="idle", p=REI0, look=KWT0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=KWT0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kwt(face="base", pose="idle", p=KWT0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kap(face="base", pose="idle", p=KAP_W, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
PACK_C = (1.62, 2.38, 1.035)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_slam", ("cu", "kwt", REI0, 1.15, -0.25, 0.05, 30, 0.1), light="curse", props={"pack": PACK_C},
     rei=rei(), shin=shin("shock", "flail"), kwt=kwt("angrytalk", "slam", bow=12), kap=kap("shock"))
shot("s_kwt_cu_angry", ("cu", "kwt", REI0, 1.0, 0.12, 0.05, 38, 0.1), light="dim", kwt=kwt("angrytalk", "point"))
shot("s_rei_cu_kwt", ("cu", "rei", KWT0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_kwt_shock", ("cu", "kwt", REI0, 1.0, 0.1, 0.05, 38, 0.1), kwt=kwt("shocktalk"))
shot("s_kwt_angry", ("cu", "kwt", REI0, 1.0, -0.12, 0.05, 38, 0.1), light="dim", kwt=kwt("angrytalk", "slam", bow=8))
# ---------------------------------------------------------------- 第1幕：河童さん
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_rei_side", ("cu", "rei", (1.0, 2.1), 1.1, 0.0, 0.05, 36, -0.12), rei=rei(look=(1.6, 0)), shin=shin("talk", look=REI0))
shot("s_shin_talk", ("cu", "shin", (1.4, 2.4), 1.0, -0.1, 0.0, 38, -0.1), rei=rei(look=(1.6, 0)), shin=shin("talk", look=(1.9, 2.4)))
shot("s_door_kap", ("xyz", (1.45, -2.7, 1.2), (1.5, -4.6, 0.95), 34), kap=kap("smile", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_kap_enter", ("cu", "kap", (1.6, -1.6), 0.95, 0.1, 0.05, 34, 0.1), kap=kap("smiletalk", p=(1.5, -3.6), look=(1.6, -1.6), bow=15))
shot("s_shin_bow", ("cu", "shin", (2.1, 1.2), 1.1, 0.1, 0.05, 36, -0.15), rei=rei(look=KAP_C), shin=shin("smiletalk", look=(2.1, 1.2), bow=28))
shot("s_kap_bow", ("xyz", (0.5, 1.3, 1.3), (1.62, 1.85, 0.95), 30), props={"waterfx": "kap:plate", "puddle": (1.62, 1.5, 0.003)},
     rei=rei(look=KAP_C), kap=kap("blink", p=KAP_C, look=REI0, bow=40))
shot("s_kap_dizzy", ("cu", "kap", (1.3, 0.9), 0.8, -0.05, 0.05, 36, 0.1), rei=rei(look=KAP_C), kap=kap("dizzy", p=KAP_C, look=(1.3, 0.9), dry=True, tilt=8))
shot("s_rei_cu", ("cu", "rei", KAP_C, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=KAP_C), shin=shin(look=KAP_C))
shot("s_rei_bottle", ("xyz", (0.7, 2.0, 1.65), (1.6, 2.7, 1.35), 30), props={"bottle": "rei:pour"},
     rei=rei("base", "give", look=KAP_C), kap=kap("blink", p=KAP_C, look=REI0, bow=22))
shot("s_kap_cu", ("cu", "kap", (1.3, 0.9), 0.8, 0.08, 0.05, 36, 0.1), rei=rei(look=KAP_C), kap=kap("talk", p=KAP_C, look=(1.3, 0.9)))
shot("s_kap_hold", ("cu", "kap", (1.3, 0.9), 0.95, 0.1, 0.05, 36, -0.15), props={"pack": "kap:hold"}, rei=rei(look=KAP_C), kap=kap("talk", "hold", p=KAP_C, look=(1.3, 0.9)))
shot("s_shin_cu", ("cu", "shin", KWT0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_kap_smile", ("cu", "kap", (1.3, 0.9), 0.8, -0.08, 0.05, 36, 0.1), rei=rei(look=KAP_C), kap=kap("smiletalk", p=KAP_C, look=(1.3, 0.9)))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=KAP_C), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
# ---------------------------------------------------------------- 第2幕：河太郎
shot("s_door_kwt", ("xyz", (1.45, -2.4, 1.5), (1.5, -4.6, 1.35), 30), light="dim", kwt=kwt("angry", "fold", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_kwt_enter", ("cu", "kwt", (1.6, -1.2), 1.3, 0.2, 0.05, 30, 0.0), light="dim", kwt=kwt("angrytalk", "point", p=(1.5, -3.4), look=(1.6, -1.2)))
shot("s_kap_shock", ("cu", "kap", (2.0, 0.3), 0.8, 0.08, 0.05, 36, 0.1), kap=kap("shock", look=(2.0, 0.3)))
shot("s_kwt_full", ("xyz", (2.7, -1.2, 1.35), (1.5, -3.1, 1.2), 28), kwt=kwt("smug", "fold", p=(1.5, -3.1), look=(2.2, 0.0)))
shot("s_kwt_smug", ("cu", "kwt", (2.0, 1.6), 1.05, 0.12, 0.05, 36, 0.1), light="dim", kwt=kwt("smugtalk", "fold", p=KWT_M, look=(2.0, 1.6)))
shot("s_kwt_counter", ("xyz", (0.6, 1.0, 1.65), (1.75, 2.6, 1.2), 30), light="dim", props={"pack": PACK_C},
     rei=rei(), shin=shin("shock"), kwt=kwt("angrytalk", "slam", bow=10), kap=kap("shock", look=KWT0))
shot("s_clock", ("xyz", (-0.45, 2.7, 1.95), (-0.9, 4.42, 2.1), 42))
shot("s_kwt_fold", ("cu", "kwt", REI0, 1.05, 0.15, 0.05, 36, 0.1), kwt=kwt("smugtalk", "fold"))
shot("s_rei_bow", ("xyz", (0.6, 3.4, 1.5), (1.6, 3.0, 1.15), 30), rei=rei("blink", bow=38), kwt=kwt("smug", "fold"))
shot("s_pack_cu", ("xyz", (1.62, 2.0, 1.32), (1.62, 2.38, 1.02), 52), props={"pack": PACK_C})
# ---------------------------------------------------------------- ROUND 2
shot("s_kwt_point", ("cu", "kwt", SHIN0, 1.05, -0.12, 0.05, 36, 0.1), light="dim", kwt=kwt("angrytalk", "point", look=SHIN0))
shot("s_shin_shock", ("cu", "shin", KWT0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail"))
shot("s_shin_kneel", ("xyz", (3.45, 2.35, 1.6), (2.62, 3.3, 0.95), 30), light="dim", shin=shin("sad", z=-0.25, bow=35), kwt=kwt("angry", "point", look=SHIN0))
shot("s_rei_stop", ("xyz", (3.35, 2.3, 1.65), (2.35, 3.3, 1.15), 30), rei=rei("coldtalk", "stop", p=(2.15, 3.3), look=SHIN0), shin=shin("sad", z=-0.2, bow=25, look=(2.15, 3.3)))
# ---------------------------------------------------------------- ROUND 3
shot("s_kwt_phone", ("cu", "kwt", REI0, 1.05, -0.12, 0.05, 36, 0.05), light="dim", props={"phone": "kwt:phone"}, kwt=kwt("smugtalk", "phone"))
shot("s_kap_down", ("xyz", (2.0, 0.45, 1.35), (2.35, 1.55, 0.95), 32), light="dim", kap=kap("dizzy", z=-0.15, bow=30, tilt=12, look=(2.0, 0.4), dry=True),
     props={"puddle": (2.35, 1.4, 0.003)})
shot("s_kwt_paper", ("xyz", (1.35, 1.0, 1.65), (2.3, 2.5, 1.15), 30), light="dim", props={"paper": (2.62, 2.42, 1.012), "pen": (2.72, 2.42, 1.02, 30)},
     kwt=kwt("angrytalk", "slam", p=(2.5, 1.95), look=SHIN0, bow=10), shin=shin("shock", look=(2.5, 1.95)))
shot("s_shin_write", ("cu", "shin", (2.62, 1.6), 1.1, 0.1, 0.12, 34, -0.35), light="dim", props={"paper": (2.62, 2.75, 1.012), "pen": (2.7, 2.7, 1.03, 30)},
     shin=shin("sad", "wallet", look=(2.62, 1.6), bow=18))
shot("s_kwt_gloat", ("cu", "kwt", (1.9, 1.2), 1.0, 0.2, 0.1, 34, 0.08), light="curse", kwt=kwt("smugtalk", "fold", p=(2.5, 1.95), look=(1.9, 1.2)))
shot("s_shin_sad", ("cu", "shin", KWT0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
shot("s_rei_eyes", ("cu", "rei", KWT0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_kwt_vs", ("cu", "kwt", REI0, 1.0, 0.0, 0.05, 42, 0.1), light="curse", kwt=kwt("smug", "fold"))
shot("s_rei_vs", ("cu", "rei", KWT0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rei_manual", ("cu", "rei", KWT0, 1.0, -0.15, 0.0, 38, -0.25), props={"manual": "rei:book"}, rei=rei("coldtalk", "manual"))
shot("s_scroll_cu", ("xyz", (1.6, 1.85, 1.42), (1.6, 2.8, 1.33), 40), props={"scroll": "rei:give"}, rei=rei("cold", "give"))
shot("s_kwt_panic", ("cu", "kwt", REI0, 1.0, 0.12, 0.05, 38, 0.1), light="dim", kwt=kwt("shocktalk", "panic"))
shot("s_kwt_bow", ("xyz", (0.45, 1.35, 1.4), (1.62, 1.95, 1.05), 30), props={"waterfx": "kwt:plate", "puddle": (1.62, 1.55, 0.003)},
     rei=rei(), kwt=kwt("blink", bow=40))
shot("s_shin_cheer", ("cu", "shin", KWT0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist"))
shot("s_kwt_down", ("cu", "kwt", (1.2, 0.7), 1.0, 0.1, 0.1, 36, 0.05), props={"puddle": (1.62, 1.75, 0.003)},
     kwt=kwt("crytalk", p=(1.62, 1.75), look=(1.2, 0.7), z=-0.38, bow=12, dry=True))
shot("s_rei_paper", ("xyz", (2.3, 2.0, 1.95), (2.3, 3.3, 1.3), 30), props={"paper": "rei:give"},
     rei=rei("coldtalk", "give", p=(2.0, 3.3), look=SHIN0), shin=shin("blush", look=(2.0, 3.3)))
# ---------------------------------------------------------------- 余韻
shot("s_kap_give", ("xyz", (1.95, 2.2, 1.35), (1.9, 1.45, 0.95), 30), props={"bottle": "kap:hold", "puddle": (1.62, 1.75, 0.003)},
     kap=kap("smiletalk", "hold", p=(2.2, 1.35), look=(1.62, 1.75)), kwt=kwt("cry", p=(1.62, 1.75), look=(2.2, 1.35), z=-0.38, bow=8, dry=True))
shot("s_kwt_soft", ("cu", "kwt", (1.2, 0.7), 1.0, -0.1, 0.1, 36, 0.05), kwt=kwt("soft", p=(1.62, 1.75), look=(1.2, 0.7), z=-0.38))
shot("s_kwt_later", ("cu", "kwt", REI0, 1.35, 0.2, 0.0, 34, -0.1), props={"pack": PACK_C, "waterfx": "kwt:plate"}, kwt=kwt("blink", bow=22))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.4), (1.5, -6.0, 1.0), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
