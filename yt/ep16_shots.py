"""
yt/ep16_shots.py ― 長編 第16話の止め絵（コマ）の中身。render_ep16.py（Blender）と make_ep.py（EP=16）が読む。
  雪ん子（yuki）：背は 0.95m・顔の高さ 0.78（カウンター 1.01 より低い）→ アップは客の側から、雪ん子に手前を向かせて撮る。
  大きな雪だるま（snowbig／店のベストつき snowvest）・小さな雪だるま（snowsmall）・冷凍ケース・クール便の箱・氷のかたまり・床の霜。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
Y0 = (2.05, 1.35)                # 雪ん子（売り場）
SNOW0 = (2.55, 1.45, 0.0)        # 大きな雪だるま（売り場）
SHIN_F = (2.75, 0.75)
FREEZER_P = (3.1, 0.2, 0.0, 90)
FRONT = (2.0, 0.2)
TSUKU_SIT = (1.5, 2.62, 0.6)

def rei(face="cold", pose="idle", p=REI0, look=Y0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN_F, look=Y0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="soft", pose="idle", p=(1.6, 1.9), look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsit(face="soft", **k): return dict(p=TSUKU_SIT[:2], z=TSUKU_SIT[2], look=(1.5, 1.0), face=face, pose="sit", label=True, **k)
def yk(face="base", pose="idle", p=Y0, look=FRONT, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def sune(face="blink", pose="curl", p=(1.5, -1.95), look=(1.6, -1.0), wet=False, **k): return dict(p=p, look=look, face=face, pose=pose, wet=wet, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)
YCU = lambda side=0.1, d=0.95: ("cu", "yuki", FRONT, d, side, 0.08, 34, -0.15)
SB = {"snowbig": SNOW0}
SNOWR = SNOW0 + (180,)          # 雪だるまの顔をカメラ（売り場の入り口がわ）へ

# ---------------------------------------------------------------- 冒頭
shot("s_hook_snow", ("xyz", (2.0, 0.95, 0.95), (1.65, -1.6, 0.85), 26), light="dim", props={"snowbig": (1.5, -1.55, 0.0), "mat": (1.5, -1.95, 0.0)},
     yuki=yk("angrytalk", "push", p=(1.95, -1.75), look=(1.5, -1.55)))
shot("s_shin_shock", ("cu", "shin", (2.2, 0.0), 1.0, 0.12, 0.0, 36, 0.0), shin=shin("shock", "flail", look=(2.2, 0.0)))
shot("s_shin_cu", ("cu", "shin", (2.2, 0.0), 1.0, -0.12, 0.0, 36, -0.05), shin=shin("talk", look=(2.2, 0.0)))
shot("s_shin_sad", ("cu", "shin", (2.2, 0.0), 1.0, 0.1, 0.0, 36, 0.0), light="dim", shin=shin("sad", look=(2.2, 0.0)))
shot("s_shin_cheer", ("cu", "shin", (2.2, 0.0), 1.0, 0.1, 0.0, 36, -0.1), shin=shin("blushsmile", "fist", look=(2.2, 0.0)))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.0), 1.0, 0.1, 0.0, 36, -0.05), shin=shin("blushsmile", "fist", look=(2.2, 0.0)))
# ---------------------------------------------------------------- 第1幕：雪の夜
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), light="night", rei=rei(look=(1.6, 0)), shin=shin(look=(3.5, 0.9)), tsuku=tsit("blink"))
shot("s_rei_cu", ("cu", "rei", (1.6, 1.2), 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk", look=(1.6, 1.2)))
shot("s_rei_cu_y", ("cu", "rei", Y0, 0.95, -0.1, -0.02, 42, -0.12), rei=rei("coldtalk"))
shot("s_tsuku_sit", ("cu", "tsuku", (1.5, 1.0), 1.3, -0.1, 0.05, 38, -0.05), tsuku=tsit("softtalk"))
shot("s_tsuku_shock", ("cu", "tsuku", (1.5, 1.0), 1.3, 0.1, 0.05, 38, -0.05), tsuku=tsit("shocktalk"))
shot("s_sune_mat", ("xyz", (1.6, -0.9, 0.9), (1.5, -1.95, 0.1), 32), light="night", props={"mat": (1.5, -1.95, 0.0)}, sune=sune())
shot("s_door_kama", ("xyz", (1.45, -0.3, 1.45), (1.55, -2.0, 1.05), 28), props={"mat": (1.5, -1.95, 0.0)}, kama=kama("shocktalk", "cry", p=(1.6, -2.15), look=(1.5, -0.3)))
shot("s_kama_cu", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), kama=kama("softtalk", "hold"))
shot("s_kama_shock", ("cu", "kama", (1.9, 0.3), 0.9, -0.1, -0.03, 38, 0.05), kama=kama("shocktalk", "hold", look=(1.9, 0.3)))
# ---------------------------------------------------------------- 第2幕：ころがってきた雪だるま
shot("s_door_open", ("xyz", (1.5, -0.2, 1.35), (1.5, -2.1, 0.8), 28), light="dim", props={"snowbig": (1.5, -2.1, 0.0), "mat": (1.5, -1.95, 0.0)})
shot("s_yuki_reveal", ("xyz", (1.6, -0.55, 0.95), (1.35, -1.85, 0.7), 30), light="dim", props={"snowbig": (1.55, -2.05, 0.0), "mat": (1.5, -1.95, 0.0)},
     yuki=yk("smug", "idle", p=(1.05, -1.9), look=(1.6, -0.55)))
shot("s_yuki_full", ("xyz", (1.05, -0.05, 0.72), (2.35, 1.4, 0.92), 26), props={"snowbig": SNOWR}, yuki=yk("smugtalk", "proud", look=(1.3, 0.3)))
shot("s_yuki_cu", YCU(0.1), props=dict(SB), yuki=yk("talk"))
shot("s_yuki_smug", YCU(-0.1), light="dim", props=dict(SB), yuki=yk("smugtalk", "proud"))
shot("s_yuki_angry", YCU(0.1), light="dim", props=dict(SB), yuki=yk("angrytalk", "point"))
shot("s_yuki_shock", YCU(-0.1), props=dict(SB), yuki=yk("shocktalk"))
shot("s_yuki_plead", YCU(0.1), props=dict(SB), yuki=yk("pleadtalk", "push"))
shot("s_snow_cu", ("xyz", (2.15, 0.75, 0.55), (2.55, 1.45, 0.35), 34), props=dict(SB))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_freezer", ("xyz", (2.25, -1.15, 1.0), (2.65, 0.3, 0.6), 26), props={"freezer": FREEZER_P, "snowbig": (2.5, 0.35, 0.0, 180)},
     yuki=yk("angrytalk", "push", p=(2.0, 0.45), look=(2.5, 0.35)))
shot("s_rei_floor", ("cu", "rei", (2.45, 0.3), 1.0, -0.2, -0.05, 36, -0.2), props={"freezer": FREEZER_P}, rei=rei("coldtalk", p=(2.9, -0.55), look=(2.45, 0.3)))
shot("s_snowvest", ("xyz", (1.2, 0.2, 0.75), (2.3, 1.4, 0.9), 26), props={"snowvest": SNOWR}, yuki=yk("smugtalk", "proud", p=(1.95, 1.3), look=(1.2, 0.2)))
shot("s_snowvest_cu", ("xyz", (2.2, 0.55, 1.3), (2.55, 1.45, 1.2), 30), props={"snowvest": SNOWR})
# ---------------------------------------------------------------- ROUND 3
shot("s_freeze", ("xyz", (1.9, 1.35, 1.35), (1.5, 2.6, 1.0), 30), light="curse", props={"iceblock": (1.5, 2.62, 1.012)}, tsuku=tsit("shock"),
     yuki=yk("angrytalk", "proud", p=(1.85, 1.85), look=(1.5, 2.6)))
shot("s_frost_floor", ("xyz", (1.0, -0.1, 0.8), (2.0, 1.4, 0.45), 26), light="curse", props={"frost": (2.0, 1.4, 0.0), "snowbig": SNOWR},
     yuki=yk("smug", "proud", look=(1.0, -0.1)))
shot("s_yuki_gloat", ("cu", "yuki", FRONT, 0.9, 0.15, 0.15, 32, -0.05), light="curse", props=dict(SB), yuki=yk("angrytalk", "proud"))
shot("s_rei_eyes", ("cu", "rei", Y0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- FINAL
shot("s_yuki_vs", YCU(0.0, 1.0), light="curse", props=dict(SB), yuki=yk("angry", "proud"))
shot("s_rei_vs", ("cu", "rei", Y0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_yuki_cry", YCU(-0.08, 0.85), props=dict(SB), yuki=yk("crytalk", "cry"))
shot("s_memory", ("xyz", (1.35, -2.6, 0.9), (1.5, -4.3, 0.7), 30), light="night", props={"snowbig": (1.75, -4.4, 0.0)}, yuki=yk("soft", "idle", p=(1.2, -4.3), look=(1.35, -2.6)))
shot("s_rei_floor2", ("cu", "rei", Y0, 1.0, 0.2, -0.25, 34, -0.3), rei=rei("coldtalk", p=(1.95, 0.6), look=Y0, bow=30))
shot("s_small", ("xyz", (1.3, 0.05, 0.75), (2.15, 1.3, 0.5), 26), props={"snowsmall": (2.3, 1.15, 0.0)}, yuki=yk("softtalk", "push", p=(2.0, 1.45), look=(1.9, 0.6)))
shot("s_coolbox", ("xyz", (1.7, 0.45, 0.95), (2.15, 1.6, 0.5), 28), props={"coolbox": (2.2, 1.55, 0.0, 180)}, yuki=yk("soft", "idle", p=(2.05, 1.95), look=(1.75, 0.55)))
shot("s_ice_off", ("xyz", (1.9, 1.35, 1.35), (1.5, 2.6, 1.0), 30), tsuku=tsit("softtalk"), yuki=yk("soft", "idle", p=(1.85, 1.85), look=(1.5, 2.6)))
shot("s_yuki_soft", YCU(0.1), props={"coolbox": (2.55, 1.6, 0.0)}, yuki=yk("softtalk"))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_summer", ("cu", "shin", (2.62, 1.6), 1.0, 0.1, 0.0, 36, 0.0), shin=shin("sad", p=SHIN0, look=(2.62, 1.6)))
shot("s_summer_box", ("xyz", (1.6, 1.4, 1.3), (1.6, 2.45, 1.2), 32), props={"snowsmall": (1.45, 2.45, 1.012), "coolbox": (1.9, 2.4, 1.012, 180)})
shot("s_snow_front", ("xyz", (1.4, -3.2, 0.7), (1.5, -2.55, 0.3), 32), light="night", props={"snowsmall": (1.5, -2.6, 0.0)})
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(p=SHIN0, look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.1), (1.5, -5.0, 0.9), 32), light="night", tall=dict(p=(1.5, -5.0), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
