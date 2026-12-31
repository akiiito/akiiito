"""
yt/ep15_shots.py ― 長編 第15話の止め絵（コマ）の中身。render_ep15.py（Blender）と make_ep.py（EP=15）が読む。
  一本だたら（ippon）：pose = idle／reach（右手をのばす）／proud／cry／hold。glasses=True で老眼鏡。原点＝足もと。顔の高さ 1.25。
  鏡餅はレイのレジの前のカウンター。kagami_orange=False のときは、みかんだけ床（orange）。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
IP0 = (1.62, 1.72)               # 一本だたら（レイのレジの前）
SHIN_F = (2.45, 1.6)
KAGAMI = (1.62, 2.42, 1.012)
COUNTER = (1.62, 2.4, 1.012)
FRONT = (1.6, 0.3)

def rei(face="cold", pose="idle", p=REI0, look=IP0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=IP0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="soft", pose="idle", p=(2.4, 1.6), look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsit(face="soft", **k): return dict(p=(2.15, 2.62), z=0.6, look=(2.15, 1.0), face=face, pose="sit", label=True, **k)
def ip(face="base", pose="idle", p=IP0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def sune(face="blink", pose="curl", p=(1.5, -1.95), look=(1.6, -1.0), wet=False, **k): return dict(p=p, look=look, face=face, pose=pose, wet=wet, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)
K = {"kagami": KAGAMI}
IPCU = lambda side=0.1, d=2.0: ("cu", "ippon", REI0, d, side, 0.05, 30, -0.15)      # カウンターの内側から（顔 1.25 はカウンター 1.01 より上）

# ---------------------------------------------------------------- 冒頭
shot("s_hook_reach", ("xyz", (2.55, 2.85, 1.55), (1.7, 2.0, 1.15), 30), light="dim", props=dict(K), ippon=ip("angrytalk", "reach"), shin=shin("shock", "flail", p=SHIN_F))
shot("s_reach_miss", ("xyz", (2.4, 2.2, 1.2), (1.62, 2.35, 1.05), 34), light="dim", props=dict(K), ippon=ip("squint", "reach", p=(1.62, 1.6)))
# ---------------------------------------------------------------- 第1幕：お正月の夜
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), light="night", props=dict(K), rei=rei(look=(1.6, 0)), shin=shin(p=SHIN_F, look=(3.0, 1.0)), tsuku=tsit("blink"))
shot("s_kagami_cu", ("xyz", (1.62, 1.95, 1.3), (1.62, 2.42, 1.12), 38), props=dict(K))
shot("s_shin_cu", ("cu", "shin", FRONT, 1.0, -0.12, 0.0, 36, -0.05), shin=shin("talk", p=SHIN_F, look=FRONT))
shot("s_shin_moved", ("cu", "shin", FRONT, 1.0, 0.1, 0.0, 36, -0.05), shin=shin("blushsmile", "fist", p=SHIN_F, look=FRONT))
shot("s_shin_shock", ("cu", "shin", FRONT, 1.0, 0.12, 0.0, 36, 0.0), shin=shin("shock", "flail", p=SHIN_F, look=FRONT))
shot("s_shin_sad", ("cu", "shin", FRONT, 1.0, 0.1, 0.0, 36, 0.0), light="dim", shin=shin("sad", p=SHIN_F, look=FRONT))
shot("s_shin_cheer", ("cu", "shin", FRONT, 1.0, 0.1, 0.0, 36, -0.1), shin=shin("blushsmile", "fist", p=SHIN_F, look=FRONT))
shot("s_rei_cu", ("cu", "rei", (1.6, 1.2), 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk", look=(1.6, 1.2)))
shot("s_rei_cu_ip", ("cu", "rei", IP0, 0.95, -0.1, -0.02, 42, -0.1), rei=rei("coldtalk"))
shot("s_tsuku_sit", ("cu", "tsuku", (2.15, 1.0), 1.3, -0.1, 0.05, 38, -0.05), tsuku=tsit("softtalk"))
shot("s_tsuku_shock", ("cu", "tsuku", (2.15, 1.0), 1.3, 0.1, 0.05, 38, -0.05), tsuku=tsit("shocktalk"))
shot("s_sune_mat", ("xyz", (1.6, -0.9, 0.9), (1.5, -1.95, 0.1), 32), light="night", props={"mat": (1.5, -1.95, 0.0)}, sune=sune())
shot("s_kama_cu", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), kama=kama("softtalk", "hold"))
# ---------------------------------------------------------------- 第2幕：ドン、ドン
shot("s_door_ippon", ("xyz", (1.45, -0.3, 1.5), (1.55, -2.2, 1.15), 28), light="dim", props={"mat": (1.5, -1.95, 0.0)}, ippon=ip("squint", p=(1.6, -2.35), look=(1.5, -0.3), z=0.15))
shot("s_ippon_full", ("xyz", (2.7, -0.2, 1.3), (1.6, -1.4, 1.0), 28), ippon=ip("smug", "proud", p=(1.6, -1.4), look=(2.7, -0.2)))
shot("s_ippon_cu", IPCU(0.1), ippon=ip("talk"))
shot("s_ippon_smug", IPCU(-0.12), light="dim", ippon=ip("smugtalk", "proud"))
shot("s_ippon_angry", IPCU(0.12), light="dim", ippon=ip("angrytalk", "reach"))
shot("s_ippon_shock", IPCU(-0.1), ippon=ip("shocktalk"))
shot("s_ippon_squint", IPCU(0.08), ippon=ip("squinttalk", "reach"))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_ruler", ("xyz", (1.25, 1.9, 1.6), (1.6, 2.6, 1.15), 30), props={"kagami": KAGAMI, "ruler": (1.62, 2.28, 1.015, 0)}, rei=rei("cold", "give"))
shot("s_ruler_cu", ("xyz", (1.3, 1.95, 1.3), (1.62, 2.28, 1.015), 40), props={"kagami": KAGAMI, "ruler": (1.62, 2.28, 1.015, 0)})
shot("s_tray", ("xyz", (2.35, 2.05, 1.45), (1.65, 2.3, 1.0), 32), props={"kagami": KAGAMI, "tray": (1.7, 2.32, 1.012), "coins": (1.7, 2.32, 1.03)}, ippon=ip("squint", "reach"))
shot("s_coins_floor", ("xyz", (2.1, 1.1, 0.8), (1.75, 1.85, 0.0), 34), light="dim", props={"floorc": (1.75, 1.95, 0.0)}, ippon=ip("shock", "reach"))
# ---------------------------------------------------------------- ROUND 3
shot("s_ippon_hop", ("xyz", (2.45, 2.95, 1.65), (1.65, 1.75, 1.45), 28), light="curse", props=dict(K), rei=rei("cold"), ippon=ip("angrytalk", "proud", z=0.25, look=(2.0, 2.5)))
shot("s_orange_floor", ("xyz", (2.0, 1.4, 0.7), (1.85, 2.0, 0.05), 34), light="dim", props={"orange": (1.85, 2.0, 0.045)}, ippon=ip("smug", p=(1.5, 1.7)))
shot("s_ippon_gloat", ("cu", "ippon", REI0, 1.5, 0.2, 0.15, 32, -0.05), light="curse", ippon=ip("smugtalk", "proud"))
shot("s_rei_eyes", ("cu", "rei", IP0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_ippon_vs", IPCU(0.0, 2.0), light="curse", ippon=ip("angry", "proud"))
shot("s_rei_vs", ("cu", "rei", IP0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_memory", ("xyz", (1.4, -2.4, 1.3), (1.5, -4.2, 1.05), 30), light="night", props={"hammer": "ippon:ihold"}, ippon=ip("cry", "hold", p=(1.5, -4.2), look=(1.5, -2.4)))
shot("s_rei_glasses", ("cu", "rei", IP0, 1.2, -0.15, -0.05, 36, -0.35), props={"glasses": "rei:give"}, rei=rei("coldtalk", "give"))
shot("s_ippon_glasses", IPCU(0.1), ippon=ip("shocktalk", glasses=True))
shot("s_reach_ok", ("xyz", (2.4, 2.2, 1.2), (1.62, 2.35, 1.05), 34), props=dict(K), ippon=ip("soft", "reach", glasses=True))
shot("s_ippon_cry", IPCU(-0.1), ippon=ip("crytalk", "cry", glasses=True))
shot("s_ippon_soft", IPCU(0.1), ippon=ip("softtalk", glasses=True))
shot("s_ippon_hold", IPCU(0.1), props={"orange": "ippon:ihold"}, ippon=ip("softtalk", "hold", glasses=True))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_kagami_open", ("xyz", (2.35, 2.95, 1.6), (1.65, 2.1, 1.15), 30), props={"kagami": KAGAMI, "hammer": "ippon:ihold"}, rei=rei("cold"), ippon=ip("smug", "hold", glasses=True))
shot("s_bell", ("xyz", (1.62, 1.95, 1.3), (1.62, 2.42, 1.1), 38), props={"bell": (1.62, 2.42, 1.012)})
shot("s_pair", ("xyz", (2.55, 2.95, 1.65), (1.85, 1.75, 1.25), 28), props=dict(K), rei=rei("cold", look=(1.7, 1.7)), ippon=ip("soft", glasses=True), shin=shin("blushsmile", "fist", p=SHIN_F))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 0.9), (1.5, -5.0, 0.55), 32), light="night", tall=dict(p=(1.5, -5.0), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
