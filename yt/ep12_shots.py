"""
yt/ep12_shots.py ― 長編 第12話の止め絵（コマ）の中身。render_ep12.py（Blender）と make_ep.py（EP=12）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  付喪神（tsuku）＝古いレジ。顔は前の板の絵。drawer=True で引き出しが開く、label=True で「予備レジ」の札。
  新しいレジ＝左のレジ（x=1.05）。props の regoff=True で、その画面がまっ暗になる。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
KAMA0 = (1.62, 1.95)            # 鎌鼬（レイのレジの前の客）
TSUKU0 = (2.35, 1.85)           # 付喪神（鎌鼬の右となり）
TSUKU_SIT = (1.5, 2.62, 0.6)    # カウンターの上（新しいレジのとなり）に座る
NEWREG = (1.05, 2.8, 1.3)
COUNTER = (1.62, 2.4, 1.012)

def rei(face="cold", pose="idle", p=REI0, look=KAMA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=KAMA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="soft", pose="idle", p=KAMA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsuku(face="base", pose="idle", p=TSUKU0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsit(face="soft", **k): return tsuku(face, "sit", p=TSUKU_SIT[:2], z=TSUKU_SIT[2], look=(1.5, 1.0), **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_tsuku", ("xyz", (1.75, 0.85, 1.15), (2.3, 2.0, 0.95), 30), light="dim",
     rei=rei(look=TSUKU0), shin=shin("shock", "flail", look=TSUKU0), kama=kama("shock", "hold", look=TSUKU0), tsuku=tsuku("angrytalk", "point", look=(1.8, 0.9)))
shot("s_kama_shock", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.0), kama=kama("shocktalk", "hold"))
shot("s_rei_cu_tsuku", ("cu", "rei", TSUKU0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk", look=TSUKU0), shin=shin(look=TSUKU0))
shot("s_tsuku_shock", ("cu", "tsuku", (1.9, 0.9), 1.45, 0.1, 0.25, 32, -0.05), tsuku=tsuku("shocktalk", look=(1.9, 0.9)))
# ---------------------------------------------------------------- 第1幕：新しいレジ
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_newreg", ("xyz", (1.05, 2.05, 1.38), (1.05, 2.8, 1.28), 38))
shot("s_newreg_off", ("xyz", (1.05, 2.05, 1.38), (1.05, 2.8, 1.28), 38), light="dim", props={"regoff": True})
shot("s_shin_cu", ("cu", "shin", KAMA0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_rei_cu", ("cu", "rei", KAMA0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk"), shin=shin())
shot("s_shin_moved", ("cu", "shin", KAMA0, 0.95, 0.1, 0.0, 38, 0.0), rei=rei(), shin=shin("blushsmile", "fist"))
shot("s_shin_sad", ("cu", "shin", KAMA0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
shot("s_door_kama", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.0), 32), kama=kama("soft", "idle", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_kama_enter", ("cu", "kama", (1.6, -1.2), 0.95, 0.15, 0.0, 34, -0.1), kama=kama("softtalk", "proud", p=(1.5, -3.4), look=(1.6, -1.2)))
shot("s_kama_cu", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), kama=kama("softtalk", "hold"))
shot("s_kama_bags", ("xyz", (1.62, 1.85, 1.6), (1.65, 2.45, 1.02), 34), props={"bag": (1.55, 2.42, 1.11), "tray": (1.75, 2.4, 1.012), "coins": (1.75, 2.4, 1.03)})
# ---------------------------------------------------------------- 第2幕：倉庫の物音
shot("s_store_dim", ("xyz", (2.3, 1.75, 1.35), (3.3, 0.9, 0.65), 30), light="dim", tsuku=tsuku("smug", p=(3.3, 1.0), look=(2.4, 1.5)))
shot("s_tsuku_enter", ("cu", "tsuku", (2.2, 0.6), 1.3, 0.15, 0.25, 30, -0.1), light="dim", tsuku=tsuku("smug", p=(3.3, 0.9), look=(2.2, 0.6)))
shot("s_tsuku_full", ("xyz", (2.3, 0.4, 1.05), (3.2, 1.0, 0.6), 30), light="dim", tsuku=tsuku("smugtalk", "proud", p=(3.2, 1.0), look=(2.3, 0.4)))
shot("s_shin_shock", ("cu", "shin", TSUKU0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail", look=TSUKU0))
shot("s_tsuku_cu", ("cu", "tsuku", (1.9, 0.9), 1.45, 0.12, 0.25, 32, -0.05), tsuku=tsuku("smugtalk", look=(1.9, 0.9)))
shot("s_tsuku_smug", ("cu", "tsuku", (1.9, 0.9), 1.45, -0.12, 0.25, 32, -0.05), light="dim", tsuku=tsuku("smug", "proud", look=(1.9, 0.9)))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_tsuku_keys", ("xyz", (2.35, 1.35, 1.45), (2.35, 1.85, 0.98), 40), tsuku=tsuku("angrytalk", "grab"))
shot("s_tsuku_angry", ("cu", "tsuku", (1.9, 0.9), 1.45, 0.12, 0.25, 32, -0.05), light="dim", tsuku=tsuku("angrytalk", "point", look=(1.9, 0.9)))
shot("s_tsuku_shock2", ("cu", "tsuku", (1.9, 0.9), 1.45, -0.1, 0.25, 32, -0.05), tsuku=tsuku("shock", "cry", look=(1.9, 0.9)))
shot("s_rei_eyes", ("cu", "rei", TSUKU0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei(look=TSUKU0))
# ---------------------------------------------------------------- ROUND 3：コンセント
shot("s_tsuku_plug", ("xyz", (1.4, 1.1, 1.1), (2.3, 1.95, 0.7), 32), light="curse", props={"plug": "tsuku:tgrab"},
     kama=kama("shock", "hold", look=TSUKU0), tsuku=tsuku("angrytalk", "grab", look=(1.6, 1.0)))
shot("s_tsuku_gloat", ("cu", "tsuku", (1.9, 1.0), 0.95, 0.2, 0.1, 36, -0.05), light="curse", props={"plug": "tsuku:tgrab", "regoff": True},
     tsuku=tsuku("smugtalk", "grab", look=(1.9, 1.0)))
# ---------------------------------------------------------------- FINAL
shot("s_tsuku_vs", ("cu", "tsuku", (1.9, 0.9), 1.45, 0.0, 0.25, 32, -0.05), light="curse", tsuku=tsuku("smug", "proud", look=(1.9, 0.9)))
shot("s_rei_vs", ("cu", "rei", TSUKU0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei(look=TSUKU0))
shot("s_tsuku_sit", ("xyz", (1.55, 1.55, 1.5), (1.4, 2.7, 1.15), 32), props={"regoff": True, "bag": (1.8, 2.42, 1.11)},
     rei=rei("coldtalk", "give", look=TSUKU_SIT[:2]), tsuku=tsit("shock"))
shot("s_tsuku_type", ("xyz", (2.25, 1.85, 1.65), (1.5, 2.75, 1.15), 32), props={"regoff": True},
     rei=rei("cold", "give", look=TSUKU_SIT[:2]), tsuku=tsit("shock"))
shot("s_tsuku_drawer", ("xyz", (1.5, 1.6, 1.35), (1.5, 2.5, 1.05), 34), props={"regoff": True}, tsuku=tsit("softtalk", drawer=True))
shot("s_tsuku_sitcu", ("cu", "tsuku", (1.5, 1.0), 1.1, 0.1, 0.05, 38, -0.05), props={"regoff": True}, tsuku=tsit("crytalk", drawer=True))
shot("s_memory", ("xyz", (1.4, 1.75, 1.35), (1.5, 2.62, 1.0), 34), light="night", tsuku=tsit("blink"))
shot("s_tsuku_cry", ("cu", "tsuku", (1.9, 0.9), 1.45, -0.1, 0.25, 32, -0.05), tsuku=tsuku("crytalk", "cry", look=(1.9, 0.9)))
shot("s_tsuku_label", ("xyz", (2.25, 2.1, 1.35), (1.5, 2.62, 1.05), 34), props={"regoff": True}, tsuku=tsit("cry", label=True))
shot("s_shin_cheer", ("cu", "shin", TSUKU0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist", look=TSUKU0))
shot("s_tsuku_plugin", ("xyz", (1.4, 1.1, 1.1), (2.3, 1.95, 0.7), 32), props={"plug": "tsuku:tgrab"}, tsuku=tsuku("soft", "grab", look=(1.6, 1.0)))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_tsuku_soft", ("cu", "tsuku", (1.5, 1.0), 1.3, -0.1, 0.05, 38, -0.05), tsuku=tsit("softtalk", label=True))
shot("s_kama_soft", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.0), kama=kama("softtalk", "idle"))
shot("s_pair", ("xyz", (1.3, 1.6, 1.45), (1.3, 2.7, 1.2), 32), rei=rei(look=(1.6, 1.0)), tsuku=tsit("soft", label=True))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 0.7), (1.5, -5.0, 0.25), 32), light="night", tall=dict(p=(1.5, -5.0), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
