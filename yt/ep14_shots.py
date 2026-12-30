"""
yt/ep14_shots.py ― 長編 第14話の止め絵（コマ）の中身。render_ep14.py（Blender）と make_ep.py（EP=14）が読む。
  釣瓶落とし（tsurube）：大きな頭。z＝頭の中心の高さ。ロープは頭の上から天井（2.8m）まで自動でのびる。
  props の brope=(x, y, 下のはしの高さ) で、天井からたれる桶のロープ。hole で天井の穴。
  付喪神（予備レジ）・すねこすり・かまいたちは、前の話からの常連。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
TSU = (1.62, 2.05)               # 釣瓶落とし（レイのレジの前の、天井の下）
TSU_Z = 2.0                      # ぶらさがっている頭の中心の高さ
TSU_LOW_Z = 1.46                 # カウンターの上におりたとき（カウンターの上面 1.01）
HOLE = (1.62, 2.05, 2.79)
SHIN_F = (2.25, 1.55)             # シン（売り場の側で、手をのばす）
KAMA_F = (2.45, 1.5)
TSUKU_SIT = (2.15, 2.62, 0.6)    # 予備レジ（新しいレジのとなり：今回は右のレジ寄り）
COUNTER = (1.62, 2.4, 1.012)
FRONT = (1.6, 0.3)               # 釣瓶落としが顔を向ける先（客の側）

def rei(face="cold", pose="idle", p=REI0, look=TSU, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=TSU, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="soft", pose="idle", p=KAMA_F, look=TSU, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsit(face="soft", **k): return dict(p=TSUKU_SIT[:2], z=TSUKU_SIT[2], look=(2.15, 1.0), face=face, pose="sit", label=True, **k)
def tsu(face="base", z=TSU_Z, p=TSU, look=FRONT, **k): return dict(p=p, z=z, look=look, face=face, **k)
def sune(face="blink", pose="curl", p=(1.5, -1.95), look=(1.6, -1.0), wet=False, **k): return dict(p=p, look=look, face=face, pose=pose, wet=wet, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)
H = {"hole": HOLE}

# ---------------------------------------------------------------- 冒頭
shot("s_hook_hang", ("xyz", (0.95, 0.0, 1.25), (1.7, 2.1, 1.75), 26), light="dim", props=dict(H),
     rei=rei(), shin=shin("shock", "flail", p=SHIN_F), tsurube=tsu("angrytalk"))
shot("s_shin_reach", ("xyz", (1.4, 0.35, 1.0), (1.85, 1.75, 1.75), 28), props=dict(H), shin=shin("shock", "flail", p=SHIN_F), tsurube=tsu("smug"))
# ---------------------------------------------------------------- 第1幕：大みそかの夜
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), light="night", rei=rei(look=(1.6, 0)), shin=shin(p=SHIN_F, look=(3.0, 1.0)), tsuku=tsit("blink"))
shot("s_shin_cu", ("cu", "shin", (1.6, 0.3), 1.0, -0.12, 0.0, 36, -0.05), shin=shin("talk", p=SHIN_F, look=(1.6, 0.3)))
shot("s_shin_moved", ("cu", "shin", (1.6, 0.3), 1.0, 0.1, 0.0, 36, -0.05), shin=shin("blushsmile", "fist", p=SHIN_F, look=(1.6, 0.3)))
shot("s_shin_shock", ("cu", "shin", (1.6, 0.3), 1.0, 0.12, 0.0, 36, 0.0), shin=shin("shock", "flail", p=SHIN_F, look=(1.6, 0.3)))
shot("s_shin_sad", ("cu", "shin", (1.6, 0.3), 1.0, 0.1, 0.0, 36, 0.0), light="dim", shin=shin("sad", p=SHIN_F, look=(1.6, 0.3)))
shot("s_shin_cheer", ("cu", "shin", (1.6, 0.3), 1.0, 0.1, 0.0, 36, -0.1), shin=shin("blushsmile", "fist", p=SHIN_F, look=(1.6, 0.3)))
shot("s_soba_shelf", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.42, 1.03), 40), props={"soba": (1.62, 2.4, 1.012, 8)})
shot("s_rei_cu", ("cu", "rei", (1.6, 1.2), 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk", look=(1.6, 1.2)))
shot("s_rei_cu_up", ("cu", "rei", TSU, 0.95, -0.1, -0.12, 40, 0.15), props=dict(H), rei=rei("coldtalk"))
shot("s_tsuku_sit", ("cu", "tsuku", (2.15, 1.0), 1.3, -0.1, 0.05, 38, -0.05), tsuku=tsit("softtalk"))
shot("s_tsuku_shock", ("cu", "tsuku", (2.15, 1.0), 1.3, 0.1, 0.05, 38, -0.05), tsuku=tsit("shocktalk"))
shot("s_sune_mat", ("xyz", (1.6, -0.9, 0.9), (1.5, -1.95, 0.1), 32), light="night", props={"mat": (1.5, -1.95, 0.0)}, sune=sune())
shot("s_door_kama", ("xyz", (1.45, -0.3, 1.45), (1.55, -2.0, 1.05), 28), props={"mat": (1.5, -1.95, 0.0)}, kama=kama("softtalk", "proud", p=(1.6, -2.15), look=(1.5, -0.3)), sune=sune("soft", "idle", p=(1.3, -1.9), look=(1.6, -2.1)))
shot("s_kama_cu", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), kama=kama("softtalk", "hold", look=REI0))
shot("s_kama_shock", ("cu", "kama", (1.9, 0.3), 0.9, -0.1, -0.03, 38, 0.05), kama=kama("shocktalk", "hold", look=(1.9, 0.3)))
shot("s_kama_soft", ("cu", "kama", (1.9, 0.3), 0.9, 0.1, -0.03, 38, 0.0), kama=kama("softtalk", "idle", look=(1.9, 0.3)))
# ---------------------------------------------------------------- 第2幕：天井の物音
shot("s_ceiling", ("xyz", (1.3, 1.0, 1.5), (1.62, 2.05, 2.75), 30), light="dim")
shot("s_ceiling_hole", ("xyz", (1.3, 1.0, 1.5), (1.62, 2.05, 2.75), 30), light="dim", props=dict(H))
shot("s_hang_wide", ("xyz", (0.95, 0.0, 1.25), (1.7, 2.1, 1.75), 26), light="dim", props=dict(H), rei=rei(), shin=shin("shock", "flail", p=SHIN_F), tsurube=tsu("smug"))
shot("s_tsurube_full", ("xyz", (2.6, 0.6, 1.4), (1.62, 2.05, 2.05), 26), light="dim", props=dict(H), tsurube=tsu("smug", look=(2.6, 0.6)))
shot("s_tsurube_cu", ("cu", "tsurube", FRONT, 1.7, 0.1, -0.25, 32, 0.0), props=dict(H), tsurube=tsu("smugtalk"))
shot("s_tsurube_smug", ("cu", "tsurube", FRONT, 1.7, -0.15, -0.25, 32, 0.0), light="dim", props=dict(H), tsurube=tsu("smugtalk"))
shot("s_tsurube_shock", ("cu", "tsurube", FRONT, 1.7, 0.15, -0.25, 32, 0.0), props=dict(H), tsurube=tsu("shocktalk"))
shot("s_tsurube_angry", ("cu", "tsurube", FRONT, 1.7, -0.1, -0.25, 32, 0.0), light="dim", props=dict(H), tsurube=tsu("angrytalk"))
# ---------------------------------------------------------------- ROUND 2・3
shot("s_bucket_down", ("xyz", (1.25, 1.5, 1.6), (1.65, 2.35, 1.5), 30), props={"hole": HOLE, "bucket": (1.75, 2.4, 1.012), "brope": (1.75, 2.4, 1.31)},
     rei=rei(look=(1.75, 2.4)), tsurube=tsu("smug"))
shot("s_bucket_cu", ("xyz", (1.75, 1.7, 1.65), (1.75, 2.4, 1.1), 34), props={"bucket": (1.75, 2.4, 1.012), "brope": (1.75, 2.4, 1.31), "dropc": (1.75, 2.4, 1.03)})
shot("s_tsurube_drop", ("xyz", (1.1, 1.1, 1.3), (1.65, 2.35, 1.3), 30), light="curse", props={"hole": HOLE, "soba": (1.95, 2.35, 1.012, 40)},
     rei=rei("cold"), tsurube=tsu("angrytalk", z=TSU_LOW_Z, p=(1.62, 2.4)))
shot("s_shin_fall", ("xyz", (1.2, -0.6, 1.4), (2.25, 1.55, 1.0), 26), shin=shin("shock", "flail", p=SHIN_F, look=(1.6, 0.3), tilt=-25))
shot("s_tsurube_swing", ("cu", "tsurube", (2.1, 0.5), 1.8, 0.25, -0.3, 30, 0.05), light="curse", props=dict(H), tsurube=tsu("smugtalk", look=(2.1, 0.5), turn=15))
shot("s_rei_eyes", ("cu", "rei", TSU, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_tsurube_vs", ("cu", "tsurube", FRONT, 1.7, 0.0, -0.25, 34, 0.0), light="curse", props=dict(H), tsurube=tsu("smug"))
shot("s_rei_vs", ("cu", "rei", TSU, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rope_cu", ("xyz", (0.9, 1.0, 2.2), (1.62, 2.05, 2.55), 30), light="dim", props=dict(H), tsurube=tsu("scared"))
shot("s_tsurube_scared", ("cu", "tsurube", FRONT, 1.6, 0.1, -0.25, 32, 0.0), props=dict(H), tsurube=tsu("scaredtalk"))
shot("s_memory", ("xyz", (1.5, -3.0, 1.2), (1.5, -5.2, 1.9), 30), light="night", tsurube=tsu("cry", z=2.0, p=(1.5, -5.2), look=(1.5, -3.0)))
shot("s_pull", ("xyz", (0.85, -0.45, 1.5), (1.75, 1.8, 1.55), 26), props={"hole": HOLE, "brope": (1.95, 1.55, 1.2)},
     rei=rei("cold", "give", p=(1.55, 1.45), look=(1.95, 1.55)), shin=shin("shock", "fist", p=(1.95, 1.3), look=(1.95, 1.75)), kama=kama("smug", "grab", p=(2.3, 1.45), look=(1.95, 1.55)),
     tsurube=tsu("scared", z=1.95))
shot("s_tsurube_low", ("xyz", (1.3, 0.35, 1.6), (1.62, 2.4, 1.4), 30), props={"hole": HOLE}, rei=rei("cold"), tsurube=tsu("soft", z=TSU_LOW_Z, p=(1.62, 2.4)))
shot("s_tsurube_cry", ("cu", "tsurube", FRONT, 1.5, -0.1, 0.0, 32, 0.0), props={"hole": HOLE}, tsurube=tsu("crytalk", z=TSU_LOW_Z, p=(1.62, 2.4)))
shot("s_tsurube_soft", ("cu", "tsurube", FRONT, 1.5, 0.12, 0.0, 32, 0.0), props={"hole": HOLE, "soba": (2.0, 2.3, 1.012, 20)}, tsurube=tsu("softtalk", z=TSU_LOW_Z, p=(1.62, 2.4)))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_hang_soft", ("xyz", (0.95, 0.0, 1.25), (1.7, 2.1, 1.75), 26), props=dict(H), rei=rei(), shin=shin("blushsmile", "fist", p=SHIN_F), tsurube=tsu("softtalk"))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.2), (1.5, -5.0, 1.0), 32), light="night", tall=dict(p=(1.5, -5.2), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
