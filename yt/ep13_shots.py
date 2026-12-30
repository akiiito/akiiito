"""
yt/ep13_shots.py ― 長編 第13話の止め絵（コマ）の中身。render_ep13.py（Blender）と make_ep.py（EP=13）が読む。
  すねこすり（sune）：pose = idle／beg（立って、おねだり）／curl（まるくなる）。wet=True でびしょぬれ、False でふかふか。
  付喪神（tsuku＝予備レジ）は第12話のつづきで、カウンターの上（新しいレジのとなり）に座る。落ちたあとは床に横だおし。
  背の低いキャラ（すねこすり・付喪神）は、カウンターの内側からは見えないので、客の側から撮る。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
KAMA0 = (1.62, 1.95)
TSUKU_SIT = (1.5, 2.62, 0.6)
SHIN_F = (2.9, 0.9)              # シン（売り場で品出し）
SUNE_RUB = (2.78, 1.12)          # シンのすねにすりよる
SUNE_DOOR = (1.5, -1.75)
SUNE_F = (1.95, 1.35)            # FINAL：売り場の床
REI_F = (1.95, 0.75)             # FINAL：レイが売り場に出る
MAT_P = (1.5, -1.95, 0.0)

def rei(face="cold", pose="idle", p=REI0, look=KAMA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=KAMA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="soft", pose="idle", p=KAMA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsit(face="soft", **k): return dict(p=TSUKU_SIT[:2], z=TSUKU_SIT[2], look=(1.5, 1.0), face=face, pose="sit", label=True, **k)
def tfall(face="cry", **k): return dict(p=(1.35, 1.95), z=-0.66, tilt=88, look=(1.35, 0.5), face=face, pose="idle", label=True, drawer=True, **k)
def sune(face="base", pose="idle", p=SUNE_F, look=(1.9, 0.2), wet=True, **k): return dict(p=p, look=look, face=face, pose=pose, wet=wet, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_slip", ("xyz", (1.55, -1.7, 1.3), (2.82, 1.0, 0.8), 26), light="dim",
     shin=shin("shock", "flail", p=SHIN_F, look=(2.2, 0.2), tilt=-18), sune=sune("smugtalk", p=SUNE_RUB, look=(2.2, 0.2)))
shot("s_shin_slip", ("cu", "shin", (2.2, 0.2), 1.0, 0.15, 0.0, 36, 0.0), shin=shin("shock", "flail", p=SHIN_F, look=(2.2, 0.2), tilt=-15))
shot("s_rei_cu", ("cu", "rei", KAMA0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk"), shin=shin())
shot("s_sune_cu", ("cu", "sune", (1.9, 0.2), 0.75, 0.08, 0.12, 34, -0.1), sune=sune("shocktalk"))
# ---------------------------------------------------------------- 第1幕：雨の夜
shot("s_store_rain", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), light="night", rei=rei(look=(1.6, 0)), tsuku=tsit("blink"), shin=shin(p=SHIN_F, look=(3.5, 0.9)))
shot("s_tsuku_sit", ("cu", "tsuku", (1.5, 1.0), 1.3, -0.1, 0.05, 38, -0.05), tsuku=tsit("softtalk"))
shot("s_tsuku_shock", ("cu", "tsuku", (1.5, 1.0), 1.3, 0.1, 0.05, 38, -0.05), tsuku=tsit("shocktalk"))
shot("s_shin_cu", ("cu", "shin", KAMA0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_shin_shelf", ("cu", "shin", (2.3, 0.2), 1.1, -0.15, 0.0, 34, -0.05), shin=shin("talk", p=SHIN_F, look=(2.3, 0.2)))
shot("s_door_kama", ("xyz", (1.45, -2.4, 1.3), (1.5, -4.6, 1.0), 32), light="night", kama=kama("shock", "cry", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_kama_enter", ("cu", "kama", (1.6, -1.2), 0.95, 0.15, 0.0, 34, -0.1), kama=kama("shocktalk", "cry", p=(1.5, -3.4), look=(1.6, -1.2)))
shot("s_kama_cu", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), kama=kama("softtalk", "hold"))
shot("s_kama_shock", ("cu", "kama", REI0, 0.9, -0.1, -0.03, 38, 0.0), kama=kama("shocktalk", "hold"))
# ---------------------------------------------------------------- 第2幕：足もとの毛玉
shot("s_door_open", ("xyz", (1.45, -0.6, 1.4), (1.5, -3.0, 0.8), 30), light="dim")
shot("s_floor_sune", ("xyz", (1.5, -0.7, 0.45), (1.5, -1.75, 0.25), 30), light="dim", sune=sune("plead", p=SUNE_DOOR, look=(1.5, -0.7)))
shot("s_sune_door_cu", ("cu", "sune", (1.5, -0.7), 0.75, 0.0, 0.12, 34, -0.1), light="dim", sune=sune("pleadtalk", p=SUNE_DOOR, look=(1.5, -0.7)))
shot("s_sune_full", ("xyz", (2.4, -0.8, 0.8), (1.5, -1.75, 0.4), 30), light="dim", sune=sune("smug", "beg", p=SUNE_DOOR, look=(2.3, -0.9)))
shot("s_sune_beg", ("cu", "sune", (1.9, 0.2), 0.8, 0.1, 0.1, 34, -0.1), sune=sune("pleadtalk", "beg"))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_sune_rub", ("xyz", (1.6, -1.6, 1.25), (2.82, 1.05, 0.75), 26), shin=shin("shock", "flail", p=SHIN_F, look=(2.2, 0.2)), sune=sune("softtalk", p=SUNE_RUB, look=(2.95, 1.0)))
shot("s_shin_fall", ("xyz", (1.6, -1.6, 1.35), (2.85, 0.95, 0.85), 26), shin=shin("shock", "flail", p=SHIN_F, look=(2.2, 0.2), tilt=-35), sune=sune("smug", p=(2.55, 0.95), look=(2.2, 0.2)))
shot("s_sune_smug", ("cu", "sune", (1.9, 0.2), 0.8, -0.1, 0.12, 34, -0.1), sune=sune("smugtalk"))
shot("s_sune_angry", ("cu", "sune", (1.9, 0.2), 0.8, 0.1, 0.12, 34, -0.1), light="dim", sune=sune("angrytalk"))
shot("s_sune_shock", ("cu", "sune", (1.9, 0.2), 0.8, -0.08, 0.12, 34, -0.1), sune=sune("shocktalk"))
shot("s_rei_sign", ("cu", "rei", (2.7, 1.2), 1.7, 0.35, -0.1, 28, -0.6), props={"sign": (2.45, 1.45, 0.0, 200), "mop": "rei:R"},
     rei=rei("cold", "give", p=(2.2, 1.15), look=(2.7, 1.2)), sune=sune("shocktalk", p=(2.75, 1.0), look=(2.2, 1.15)))
shot("s_sune_basket", ("xyz", (1.65, 0.85, 0.75), (1.95, 1.45, 0.25), 32), props={"basket": (1.95, 1.45, 0.0, 10)},
     sune=sune("pleadtalk", "beg", p=(1.95, 1.45), z=0.02, scale=0.85, look=(1.65, 0.85)))
shot("s_shin_shock", ("cu", "shin", (2.3, 0.2), 1.0, 0.12, 0.0, 36, 0.0), shin=shin("shock", "flail", p=SHIN_F, look=(2.3, 0.2)))
shot("s_shin_sad", ("cu", "shin", KAMA0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
shot("s_shin_moved", ("cu", "shin", KAMA0, 0.95, 0.1, 0.0, 38, 0.0), rei=rei(), shin=shin("blushsmile", "fist"))
shot("s_shin_cheer", ("cu", "shin", (2.3, 0.2), 1.0, 0.1, 0.0, 36, -0.1), shin=shin("blushsmile", "fist", p=SHIN_F, look=(2.3, 0.2)))
# ---------------------------------------------------------------- ROUND 3：予備レジ
shot("s_sune_counter", ("xyz", (2.35, 1.15, 1.5), (1.7, 2.55, 1.2), 28), props={"regoff": False},
     tsuku=tsit("shock"), sune=sune("softtalk", p=(1.88, 2.48), z=1.012, look=(1.5, 2.62)))
shot("s_tsuku_fall", ("xyz", (1.9, 1.1, 0.9), (1.35, 1.95, 0.3), 32), light="dim", props={"floorc": (1.75, 1.75, 0.0)}, tsuku=tfall("crytalk"))
shot("s_coins_floor", ("xyz", (2.35, 0.95, 1.05), (1.6, 1.85, 0.2), 30), light="dim", props={"floorc": (1.75, 1.75, 0.0)}, tsuku=tfall("cry"))
shot("s_sune_gloat", ("cu", "sune", (1.9, 0.2), 0.75, 0.15, 0.2, 34, -0.05), light="curse", sune=sune("angrytalk", "beg"))
shot("s_rei_eyes", ("cu", "rei", KAMA0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_sune_vs", ("cu", "sune", (1.9, 0.2), 0.75, 0.0, 0.12, 36, -0.08), light="curse", sune=sune("angry", "beg"))
shot("s_rei_vs", ("cu", "rei", KAMA0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rei_floor", ("cu", "rei", SUNE_F, 1.0, 0.25, -0.25, 34, -0.3), rei=rei("coldtalk", p=REI_F, look=SUNE_F, bow=35))
shot("s_sune_wet", ("cu", "sune", REI_F, 0.6, 0.05, 0.08, 36, -0.1), sune=sune("plead", look=REI_F))
shot("s_sune_cry", ("cu", "sune", REI_F, 0.65, -0.08, 0.1, 36, -0.1), sune=sune("crytalk", look=REI_F))
shot("s_memory", ("xyz", (1.45, -2.6, 0.7), (1.5, -4.2, 0.25), 32), light="night", sune=sune("cry", p=(1.5, -4.2), look=(1.5, -2.6)))
shot("s_mat", ("cu", "rei", (1.5, -2.2), 1.7, 0.3, -0.1, 28, -0.7), props={"mat": MAT_P}, rei=rei("cold", "give", p=(1.5, -1.35), look=(1.5, -2.2), bow=30))
shot("s_sune_mat", ("xyz", (1.95, -1.1, 0.5), (1.5, -1.95, 0.15), 34), props={"mat": MAT_P}, sune=sune("blink", "curl", p=(1.5, -1.95), look=(1.9, -1.2)))
shot("s_sune_fluffy", ("xyz", (1.5, -1.0, 0.5), (1.5, -1.95, 0.3), 32), props={"mat": MAT_P}, sune=sune("softtalk", p=(1.5, -1.95), look=(1.5, -1.0), wet=False))
shot("s_sune_soft", ("cu", "sune", (1.9, 0.2), 0.8, -0.1, 0.12, 34, -0.1), sune=sune("softtalk", wet=False))
shot("s_sune_sorry", ("cu", "sune", (1.9, 0.2), 0.8, 0.1, 0.12, 34, -0.1), sune=sune("crytalk", "beg", wet=False))
shot("s_tsuku_floorcu", ("xyz", (1.65, 1.0, 0.85), (1.3, 1.95, 0.3), 30), props={"floorc": (1.75, 1.75, 0.0)}, tsuku=tfall("softtalk"),
     sune=sune("soft", p=(0.8, 1.8), look=(1.35, 1.95), wet=False))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_door_kama2", ("xyz", (1.5, -0.3, 1.45), (1.55, -2.0, 1.05), 28), props={"mat": MAT_P}, kama=kama("shocktalk", "cry", p=(1.55, -2.0), look=(1.5, -0.5)))
shot("s_sune_rubkama", ("xyz", (2.2, -0.9, 0.7), (1.55, -1.95, 0.45), 32), props={"mat": MAT_P},
     kama=kama("soft", "idle", p=(1.6, -2.05), look=(2.2, -0.9)), sune=sune("soft", p=(1.42, -1.85), look=(1.6, -2.05), wet=False))
shot("s_kama_soft", ("cu", "kama", (1.6, -0.6), 0.9, -0.1, -0.03, 38, 0.0), props={"mat": MAT_P}, kama=kama("softtalk", "idle", p=(1.6, -2.05), look=(1.6, -0.6)))
shot("s_sune_curl", ("xyz", (1.6, -0.9, 0.9), (1.5, -1.95, 0.1), 32), light="night", props={"mat": MAT_P}, sune=sune("blink", "curl", p=(1.5, -1.95), look=(1.6, -1.0), wet=False))
def azu(face="base", pose="count", p=(1.75, -1.75), look=(1.75, -0.6), **k): return dict(p=p, look=look, face=face, pose=pose, **k)
shot("s_door_azu", ("xyz", (1.6, -0.15, 1.45), (1.5, -2.0, 1.0), 28), props={"mat": MAT_P},
     kama=kama("soft", "idle", p=(1.3, -2.2), look=(1.6, -0.5)), azu=azu("smug"), sune=sune("soft", p=(1.55, -1.9), look=(1.6, -0.5), wet=False))
shot("s_azu_cu", ("cu", "azu", (1.75, -0.6), 0.9, 0.1, -0.03, 38, 0.0), props={"mat": MAT_P}, azu=azu("talk"))
shot("s_sune_rubazu", ("xyz", (2.3, -1.0, 0.7), (1.7, -1.8, 0.45), 32), props={"mat": MAT_P},
     azu=azu("smug", look=(2.3, -1.0)), sune=sune("softtalk", p=(1.55, -1.7), look=(1.75, -1.75), wet=False))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.2), (1.5, -5.0, 1.9), 32), light="night", tall=dict(p=(1.5, -5.2), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
