"""
yt/ep8_shots.py ― 長編 第8話の止め絵（コマ）の中身。render_ep8.py（Blender）と make_ep.py（EP=8）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
YAMA0 = (1.62, 1.95)           # 山彦（レイのレジの前）
KAP_C = (1.62, 1.85)           # 河童さん（第1幕：レイのレジの前）
KAP_W = (2.35, 1.55)           # 河童さん（山彦が来てから、横で待つ）
YAMA_T = (2.0, 1.75)           # 山彦（河童さんに近づく）
PACK_C = (1.62, 2.38, 1.035)

def rei(face="cold", pose="idle", p=REI0, look=YAMA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=YAMA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def yama(face="base", pose="idle", p=YAMA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kap(face="base", pose="idle", p=KAP_W, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_cup", ("cu", "yama", REI0, 1.1, -0.25, 0.0, 30, 0.0), light="curse", rei=rei(), shin=shin("shock", "flail"), yama=yama("smugtalk", "cup"), kap=kap("shock", look=YAMA0))
shot("s_rei_cu_yama", ("cu", "rei", YAMA0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_yama_cu_smug", ("cu", "yama", REI0, 0.9, 0.12, 0.0, 38, 0.0), light="dim", yama=yama("smugtalk", "cup"))
shot("s_yama_cu", ("cu", "yama", REI0, 0.9, -0.1, 0.0, 38, 0.0), yama=yama("talk"))
shot("s_yama_shock", ("cu", "yama", REI0, 0.9, 0.1, 0.0, 38, 0.0), yama=yama("shocktalk", "panic"))
shot("s_yama_angry", ("cu", "yama", REI0, 0.9, -0.12, 0.0, 38, 0.0), light="dim", yama=yama("angrytalk", "slam", bow=10))
shot("s_yama_whisper", ("cu", "yama", REI0, 0.85, 0.1, 0.0, 40, 0.0), yama=yama("whisper", "ear"))
shot("s_yama_panic", ("cu", "yama", REI0, 0.9, 0.12, 0.0, 38, 0.0), light="dim", yama=yama("shocktalk", "panic"))
# ---------------------------------------------------------------- 第1幕：河童さん
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_door_kap", ("xyz", (1.45, -2.7, 1.2), (1.5, -4.6, 0.95), 34), kap=kap("smile", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_kap_enter", ("cu", "kap", (1.6, -1.6), 0.95, 0.1, 0.05, 34, 0.1), kap=kap("smiletalk", p=(1.5, -3.6), look=(1.6, -1.6), bow=10))
shot("s_shin_cu", ("cu", "shin", YAMA0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_kap_cu", ("cu", "kap", (1.3, 0.9), 0.8, 0.08, 0.05, 36, 0.1), rei=rei(look=KAP_C), kap=kap("talk", p=KAP_C, look=(1.3, 0.9)))
shot("s_kap_hold", ("cu", "kap", (1.3, 0.9), 0.95, 0.1, 0.05, 36, -0.15), props={"pack": "kap:hold"}, rei=rei(look=KAP_C), kap=kap("talk", "hold", p=KAP_C, look=(1.3, 0.9)))
shot("s_rei_cu", ("cu", "rei", KAP_C, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=KAP_C), shin=shin(look=KAP_C))
shot("s_kap_smile", ("cu", "kap", (1.3, 0.9), 0.8, -0.08, 0.05, 36, 0.1), rei=rei(look=KAP_C), kap=kap("smiletalk", p=KAP_C, look=(1.3, 0.9)))
shot("s_shin_shock", ("cu", "shin", YAMA0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail"))
shot("s_kap_note", ("cu", "kap", (1.3, 0.9), 0.95, 0.08, 0.05, 36, -0.1), props={"note": "kap:hold"}, rei=rei(look=KAP_C), kap=kap("talk", "hold", p=KAP_C, look=(1.3, 0.9)))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=KAP_C), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
# ---------------------------------------------------------------- 第2幕：山彦
shot("s_door_yama", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.05), 32), light="dim", yama=yama("smug", "cup", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_yama_enter", ("cu", "yama", (1.6, -1.2), 1.05, 0.15, 0.0, 34, -0.05), light="dim", yama=yama("smugtalk", "cup", p=(1.5, -3.4), look=(1.6, -1.2)))
shot("s_yama_full", ("xyz", (2.6, -1.4, 1.2), (1.5, -3.1, 0.9), 28), yama=yama("smug", p=(1.5, -3.1), look=(2.2, 0.0)), kap=kap("shock", look=(1.5, -3.1)))
shot("s_yama_counter", ("xyz", (0.7, 1.05, 1.5), (1.75, 2.55, 1.1), 30), light="dim", rei=rei(), shin=shin("shock"), yama=yama("talk", "point"), kap=kap("base", look=YAMA0))
shot("s_rei_card", ("cu", "rei", YAMA0, 1.0, -0.15, 0.0, 36, -0.2), props={"card": "rei:show"}, rei=rei("cold", "give"))
shot("s_rei_eyes", ("cu", "rei", YAMA0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- ROUND 2
shot("s_yama_point", ("cu", "yama", SHIN0, 0.95, -0.12, 0.0, 36, 0.0), light="dim", yama=yama("angrytalk", "point", look=SHIN0))
shot("s_shin_bow", ("cu", "shin", (2.3, 1.4), 1.1, 0.1, 0.05, 36, -0.15), shin=shin("shock", look=(2.3, 1.4), bow=28))
shot("s_shin_dizzy", ("cu", "shin", (2.3, 1.4), 1.05, -0.1, 0.05, 36, -0.1), light="dim", shin=shin("shock", "flail", look=(2.3, 1.4), bow=15))
shot("s_rei_stop", ("cu", "rei", (1.9, 2.0), 1.0, 0.1, 0.0, 36, -0.15), rei=rei("coldtalk", "stop", look=(1.9, 2.0)))
shot("s_rei_whisper", ("cu", "rei", YAMA0, 0.75, 0.1, 0.0, 44, -0.05), light="dim", rei=rei("blink"))
# ---------------------------------------------------------------- ROUND 3
shot("s_yama_kap", ("xyz", (1.75, 2.15, 1.5), (2.2, 1.6, 1.15), 30), light="dim", yama=yama("smugtalk", "point", p=YAMA_T, look=KAP_W), kap=kap("shock", look=YAMA_T))
shot("s_kap_sad", ("cu", "kap", (2.0, 0.6), 0.8, 0.05, 0.05, 36, 0.1), light="dim", kap=kap("sad", look=(2.0, 0.6)))
shot("s_kap_bow", ("xyz", (1.7, 1.3, 1.3), (2.35, 1.55, 0.95), 30), light="dim", props={"waterfx": "kap:plate", "puddle": (2.35, 1.2, 0.003)}, kap=kap("cry", look=YAMA_T, bow=40),
     yama=yama("smug", "cup", p=YAMA_T, look=KAP_W))
shot("s_kap_cry", ("cu", "kap", (2.0, 0.6), 0.8, -0.05, 0.05, 36, 0.1), light="dim", props={"note": "kap:hold"}, kap=kap("crytalk", "hold", look=(2.0, 0.6), dry=True))
shot("s_yama_gloat", ("cu", "yama", (1.6, 1.0), 0.9, 0.2, 0.05, 36, -0.02), light="curse", yama=yama("smugtalk", "cup", p=YAMA_T, look=(1.6, 1.0)))
shot("s_shin_sad", ("cu", "shin", YAMA0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
# ---------------------------------------------------------------- FINAL
shot("s_yama_vs", ("cu", "yama", REI0, 0.9, 0.0, 0.0, 42, -0.02), light="curse", yama=yama("smug", "cup"))
shot("s_rei_vs", ("cu", "rei", YAMA0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_shin_cheer", ("cu", "shin", YAMA0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist"))
shot("s_yama_cry", ("cu", "yama", REI0, 0.9, -0.1, 0.0, 38, 0.0), yama=yama("crytalk"))
shot("s_mountain", ("xyz", (1.3, -5.2, 1.0), (1.5, -7.6, 0.85), 30), light="night", yama=yama("cry", p=(1.5, -7.6), look=(1.6, -9.0)))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_rei_bottle", ("xyz", (0.7, 2.0, 1.65), (1.6, 2.7, 1.35), 30), props={"bottle": "rei:pour"}, rei=rei("base", "give", look=KAP_C), kap=kap("blink", p=KAP_C, look=REI0, bow=22, dry=True))
shot("s_yama_soft", ("cu", "yama", REI0, 0.9, 0.1, 0.0, 38, 0.0), yama=yama("soft"))
shot("s_practice", ("xyz", (1.4, 3.2, 1.95), (1.95, 1.8, 1.2), 30), props={"note": "kap:hold"},
     kap=kap("smiletalk", "hold", p=(2.2, 1.75), look=(1.75, 1.95)), yama=yama("soft", p=(1.7, 1.95), look=(2.2, 1.75)))
shot("s_yama_later", ("cu", "yama", REI0, 1.0, 0.15, 0.0, 36, -0.05), yama=yama("blink"))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.5), (1.5, -6.0, 1.35), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
