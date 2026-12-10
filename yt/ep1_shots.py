"""
yt/ep1_shots.py ― 長編 第1話の止め絵（コマ）の中身。render_ep1.py（Blender）と make_ep1.py（編集）の両方が読む。
  cam: ("cu", 人, 向きの目標, 距離, 横, 上, レンズ[, 注視点の上下[, 注視点の横]]) か ("xyz", カメラ位置, 注視点, レンズ)
  chars: rei / shin / binbo / tomei / tall → p(位置) look(向く先) pose face bow z scale …
  light: normal / dim / curse / dark / night
"""
P = {}
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
TOMEI0 = (1.75, 1.95)            # 透明人間（レジの前・先頭）
BIN_LINE = (1.62, 1.0)           # 貧乏神（列の後ろ）
BIN_FRONT = (1.55, 2.0)          # 貧乏神（割りこんで、レジの前）
DOOR_IN = (1.5, -3.9)

def rei(face="cold", pose="idle", p=REI0, look=TOMEI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=TOMEI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def binbo(face="base", pose="idle", p=BIN_LINE, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tomei(p=TOMEI0, look=REI0, **k): return dict(p=p, look=look, **k)
COINS = (1.62, 2.38, 1.012)      # カウンターの上の 10円玉

SHOTS = {}
def shot(name, cam, light="normal", props=None, coins=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, coins=coins, chars=chars)

# ---------------------------------------------------------------- 冒頭（フック）と、40分前
shot("s_hook_slam", ("cu", "binbo", REI0, 1.05, -0.25, 0.0, 30, 0.0), light="curse",
     rei=rei(look=BIN_FRONT), shin=shin("shock", "flail", look=BIN_FRONT), binbo=binbo("angrytalk", "slam", p=BIN_FRONT, bow=12))
shot("s_shin_fear", ("cu", "shin", BIN_FRONT, 0.95, 0.12, 0.0, 38, -0.08), light="curse",
     rei=rei(look=BIN_FRONT), shin=shin("shock", "flail", look=BIN_FRONT), binbo=binbo("angry", "slam", p=BIN_FRONT, bow=22))
shot("s_rei_cu_curse", ("cu", "rei", BIN_FRONT, 0.95, 0.08, -0.02, 42, -0.1), light="curse",
     rei=rei(look=BIN_FRONT), shin=shin("shock", "flail", look=BIN_FRONT), binbo=binbo("angry", "slam", p=BIN_FRONT, bow=22))
shot("s_binbo_shock_curse", ("cu", "binbo", REI0, 0.85, 0.12, 0.0, 40, -0.08), light="curse",
     rei=rei(look=BIN_FRONT), shin=shin("shock", "idle", look=BIN_FRONT), binbo=binbo("shock", "slam", p=BIN_FRONT, bow=22))
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26),
     rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_rei_side", ("cu", "rei", (1.0, 2.1), 1.1, 0.0, 0.05, 36, -0.12),
     rei=rei(look=(1.6, 0)), shin=shin("talk", look=REI0))
shot("s_shin_talk", ("cu", "shin", (1.4, 2.4), 1.0, -0.1, 0.0, 38, -0.1),
     rei=rei(look=(1.6, 0)), shin=shin("talk", look=(1.9, 2.4)))
shot("s_rei_cu", ("cu", "rei", TOMEI0, 0.95, 0.1, -0.02, 42, -0.1),
     rei=rei(), shin=shin(), tomei=tomei())
shot("s_rei_cu_noguest", ("cu", "rei", (1.6, 1.8), 0.95, -0.1, -0.02, 42, -0.1),
     rei=rei(look=(1.7, 0)), shin=shin(look=REI0))
shot("s_door_empty", ("xyz", (1.45, -2.2, 1.55), (1.5, -5.0, 1.3), 30))
shot("s_door_hat", ("xyz", (1.5, -2.2, 1.6), (1.5, -3.9, 1.5), 45),
     tomei=tomei(p=DOOR_IN, look=(1.6, 2.0)))
shot("s_counter_wide", ("xyz", (0.2, 0.6, 1.75), (2.0, 2.8, 1.3), 30),
     rei=rei(), shin=shin("shock", "flail"), tomei=tomei())
shot("s_rei_bow", ("xyz", (2.45, 2.75, 1.55), (1.6, 3.25, 1.15), 32),
     rei=rei("blink", bow=35), shin=shin("shock"), tomei=tomei())
shot("s_tomei_front", ("cu", "tomei", REI0, 1.05, -0.12, 0.02, 38, -0.12),
     rei=rei(), shin=shin(), tomei=tomei())
shot("s_tomei_front_ots", ("xyz", (1.35, 3.45, 1.62), (1.78, 1.95, 1.35), 34),
     rei=rei(), shin=shin(), tomei=tomei())
shot("s_shin_shock", ("cu", "shin", TOMEI0, 0.95, 0.12, 0.0, 38, -0.08),
     rei=rei(), shin=shin("shock", "flail"), tomei=tomei())
shot("s_shin_cu", ("cu", "shin", TOMEI0, 0.95, -0.12, 0.0, 38, -0.08),
     rei=rei(), shin=shin("talk"), tomei=tomei())
shot("s_shin_moved", ("cu", "shin", TOMEI0, 0.95, 0.1, 0.0, 38, -0.08),
     rei=rei(), shin=shin("blushsmile", "fist"), tomei=tomei())
shot("s_manual_rei", ("cu", "rei", TOMEI0, 1.1, -0.15, 0.0, 36, -0.2),
     props={"manual": "rei:both"}, rei=rei(pose="manual"), shin=shin(look=REI0), tomei=tomei())
shot("s_coins", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.4, 1.01), 50),
     coins=COINS, rei=rei(), tomei=tomei(nod=20))
shot("s_tomei_coins", ("xyz", (2.9, 1.5, 1.75), (1.7, 2.2, 1.42), 30),
     coins=COINS, rei=rei(), shin=shin(), tomei=tomei(nod=15))
shot("s_tomei_tears", ("cu", "tomei", REI0, 0.85, 0.1, 0.0, 40, -0.1),
     rei=rei(), shin=shin(), tomei=tomei(tears=2, nod=10))
shot("s_steamer", ("xyz", (3.05, 1.75, 1.45), (3.05, 2.6, 1.15), 40),
     rei=rei(look=(3.05, 2.6)), shin=shin(look=(3.05, 2.6)), tomei=tomei())
shot("s_tomei_relief", ("cu", "tomei", REI0, 1.0, -0.08, 0.0, 38, -0.1),
     coins=COINS, rei=rei(), shin=shin(), tomei=tomei(tears=0))
# ---------------------------------------------------------------- 自称・神様、来店
shot("s_door_dark", ("xyz", (1.45, -2.2, 1.55), (1.5, -5.0, 1.3), 30), light="dark",
     binbo=binbo("angry", "fan", p=(1.5, -4.9), look=(1.6, 2.0)))
shot("s_binbo_enter", ("cu", "binbo", (1.6, 2.0), 1.6, 0.25, 0.0, 32, -0.25), light="dim",
     binbo=binbo("angrytalk", "fan", p=(1.5, -2.6), look=(1.6, 2.0)), tomei=tomei())
shot("s_shin_shock2", ("cu", "shin", (1.5, -1.0), 0.95, 0.12, 0.0, 38, -0.08), light="dim",
     rei=rei(look=(1.5, -1)), shin=shin("shock", "flail", look=(1.5, -1.0)))
shot("s_binbo_full", ("xyz", (2.6, 1.6, 1.4), (1.55, -0.6, 1.05), 30), light="dim",
     binbo=binbo("angry", "idle", p=(1.55, -0.6), look=(1.6, 2.0)), tomei=tomei())
shot("s_binbo_push", ("xyz", (0.3, 1.0, 1.6), (1.7, 2.0, 1.25), 30), light="dim",
     rei=rei(look=BIN_FRONT), shin=shin("shock", look=BIN_FRONT),
     binbo=binbo("angry", "idle", p=(1.62, 1.55), look=REI0), tomei=tomei(p=(2.25, 1.75), hat=(1.95, 1.55, 90), look=(1.6, 1.6)))
shot("s_hat_floor", ("xyz", (1.65, 1.05, 0.45), (1.95, 1.55, 0.05), 40), light="dim",
     binbo=binbo("angry", p=BIN_FRONT), tomei=tomei(p=(2.25, 1.75), hat=(1.95, 1.55, 90), look=(1.95, 1.55), nod=40))
shot("s_binbo_counter", ("cu", "binbo", REI0, 1.15, 0.3, 0.0, 36, 0.0), light="dim",
     rei=rei(look=BIN_FRONT), shin=shin("shock", look=BIN_FRONT), binbo=binbo("angrytalk", "slam", p=BIN_FRONT, bow=20),
     tomei=tomei(p=(2.25, 1.75), hat=None, look=BIN_FRONT))
shot("s_binbo_cu", ("cu", "binbo", REI0, 0.85, 0.1, 0.0, 40, -0.08), light="dim",
     rei=rei(look=BIN_FRONT), binbo=binbo("angry", p=BIN_FRONT))
shot("s_binbo_cu_talk", ("cu", "binbo", REI0, 0.85, -0.1, 0.0, 40, -0.08), light="dim",
     rei=rei(look=BIN_FRONT), binbo=binbo("angrytalk", "point", p=BIN_FRONT))
shot("s_rei_vs", ("cu", "rei", BIN_FRONT, 0.9, 0.0, -0.02, 44, -0.08), light="dim",
     rei=rei(look=BIN_FRONT), binbo=binbo("angry", p=BIN_FRONT))
shot("s_binbo_vs", ("cu", "binbo", REI0, 0.9, 0.0, 0.0, 44, -0.06), light="curse",
     rei=rei(look=BIN_FRONT), binbo=binbo("angry", "fan", p=BIN_FRONT))
shot("s_rei_cu_b", ("cu", "rei", BIN_FRONT, 0.95, 0.1, -0.02, 42, -0.1), light="dim",
     rei=rei(look=BIN_FRONT), shin=shin("shock", look=BIN_FRONT), binbo=binbo("angry", p=BIN_FRONT))
shot("s_rei_point", ("xyz", (0.85, 1.75, 1.6), (1.55, 3.0, 1.3), 32), light="dim",
     rei=rei(pose="point", look=(1.25, 1.6)), shin=shin("shock", look=BIN_FRONT),
     binbo=binbo("angry", p=BIN_FRONT), tomei=tomei(p=(2.25, 1.75), hat=None, look=BIN_FRONT))
shot("s_hat_float", ("xyz", (1.5, 0.55, 1.5), (2.2, 1.8, 1.45), 34), light="dim",
     binbo=binbo("shock", p=BIN_FRONT, look=(2.25, 1.75)), tomei=tomei(p=(2.25, 1.75), look=BIN_FRONT, nod=-5))
shot("s_binbo_shock", ("cu", "binbo", (2.6, 1.2), 0.85, 0.12, 0.0, 40, -0.08), light="dim",
     binbo=binbo("shocktalk", p=BIN_FRONT, look=(2.25, 1.75)), tomei=tomei(p=(2.25, 1.75), look=BIN_FRONT))
shot("s_binbo_back", ("xyz", (0.35, 0.3, 1.7), (1.9, 2.4, 1.1), 28),
     rei=rei(), shin=shin("smile", look=BIN_LINE), binbo=binbo("angry", look=TOMEI0), tomei=tomei())
# ---------------------------------------------------------------- ROUND 2 お供え物・貧乏の呪い
shot("s_binbo_onigiri", ("cu", "binbo", REI0, 0.95, -0.15, 0.02, 38, -0.12),
     props={"onigiri": "binbo:both"}, rei=rei(look=BIN_LINE), binbo=binbo("grintalk", "hold"))
shot("s_shin_cu_line", ("cu", "shin", BIN_LINE, 0.95, -0.12, 0.0, 38, -0.08),
     rei=rei(look=BIN_LINE), shin=shin("shock", "flail", look=BIN_LINE), binbo=binbo(), tomei=tomei())
shot("s_binbo_cu_line", ("cu", "binbo", REI0, 0.85, 0.12, 0.0, 40, -0.08),
     props={"onigiri": "binbo:both"}, rei=rei(look=BIN_LINE), binbo=binbo("angrytalk", "hold"))
shot("s_rei_cu_line", ("cu", "rei", BIN_LINE, 1.0, -0.1, -0.02, 42, -0.1),
     rei=rei(look=BIN_LINE), shin=shin(look=BIN_LINE), binbo=binbo(), tomei=tomei())
shot("s_binbo_curse", ("cu", "binbo", REI0, 1.25, -0.3, 0.1, 30, -0.05), light="curse",
     rei=rei(look=BIN_LINE), binbo=binbo("angrytalk", "fan"))
shot("s_store_curse", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), light="curse",
     rei=rei(look=BIN_LINE), shin=shin("shock", "flail", look=BIN_LINE), binbo=binbo("grin", "fan"), tomei=tomei())
shot("s_shin_wallet", ("cu", "shin", BIN_LINE, 0.9, 0.1, 0.0, 38, -0.16), light="curse",
     props={"wallet": "shin:both"}, rei=rei(look=BIN_LINE), shin=shin("shock", "wallet", look=BIN_LINE), binbo=binbo("grin", "fan"))
shot("s_binbo_grin", ("cu", "binbo", REI0, 0.9, 0.15, 0.03, 38, -0.08), light="curse",
     rei=rei(look=BIN_LINE), binbo=binbo("grintalk", "fan"))
shot("s_rei_cu_curse_line", ("cu", "rei", BIN_LINE, 0.9, 0.1, -0.02, 44, -0.1), light="curse",
     rei=rei(look=BIN_LINE), binbo=binbo("grin", "fan"))
shot("s_binbo_shock_line", ("cu", "binbo", REI0, 0.85, -0.1, 0.0, 40, -0.08), light="curse",
     rei=rei(look=BIN_LINE), binbo=binbo("shock", "idle"))
shot("s_shin_cu_curse", ("cu", "shin", REI0, 0.9, 0.0, 0.0, 38, -0.08), light="curse",
     rei=rei(look=BIN_LINE), shin=shin("shock", "flail", look=REI0))
shot("s_binbo_coin", ("cu", "binbo", REI0, 0.8, -0.1, -0.05, 42, -0.2),
     props={"onigiri": "binbo:both"}, rei=rei(look=BIN_LINE), binbo=binbo("cry", "hold"))
# ---------------------------------------------------------------- ROUND 3 店長を出せ・土下座・口コミ
shot("s_binbo_rage", ("cu", "binbo", REI0, 1.0, 0.2, 0.05, 36, -0.1),
     rei=rei(look=BIN_LINE), binbo=binbo("angrytalk", "point"))
shot("s_binbo_point_shin", ("cu", "binbo", SHIN0, 1.0, -0.2, 0.05, 36, -0.1),
     rei=rei(look=BIN_LINE), shin=shin("shock", look=BIN_LINE), binbo=binbo("angrytalk", "point", look=SHIN0), tomei=tomei())
shot("s_shin_panic", ("cu", "shin", BIN_LINE, 0.9, 0.12, 0.0, 38, -0.08),
     rei=rei(look=BIN_LINE), shin=shin("sad", "idle", look=BIN_LINE), binbo=binbo("angry", look=SHIN0))
shot("s_shin_bow", ("xyz", (2.3, 1.7, 1.45), (2.15, 3.3, 1.05), 34),
     rei=rei(look=BIN_LINE, p=(1.45, 3.25)), shin=shin("sadblink", p=(2.15, 3.3), look=(2.15, 1.5), bow=55))
shot("s_rei_stop", ("xyz", (1.75, 1.75, 1.5), (1.85, 3.3, 1.15), 32),
     rei=rei(pose="stop", p=(1.6, 3.25), look=(1.7, 1.5)), shin=shin("sadblink", p=(2.15, 3.3), look=(2.15, 1.5), bow=50))
shot("s_rei_serious", ("cu", "rei", (1.75, 1.6), 0.6, 0.0, -0.03, 50, -0.02),
     rei=rei(pose="stop", p=(1.6, 3.25), look=(1.7, 1.5)))
shot("s_shin_lookup", ("xyz", (2.9, 2.6, 1.35), (2.15, 3.3, 1.2), 36),
     rei=rei(pose="stop", p=(1.6, 3.25), look=(1.7, 1.5)), shin=shin("blush", p=(2.15, 3.3), look=(2.15, 1.5), bow=30))
shot("s_binbo_phone", ("cu", "binbo", REI0, 0.9, -0.12, 0.02, 40, -0.1),
     rei=rei(look=BIN_LINE), binbo=binbo("angrytalk", "phone"))
shot("s_binbo_ko3", ("cu", "binbo", REI0, 1.1, 0.2, 0.0, 34, -0.15),
     rei=rei(look=BIN_LINE), binbo=binbo("cry", "idle", bow=30))
# ---------------------------------------------------------------- FINAL 肉まん
shot("s_bun_ready", ("xyz", (2.6, 1.7, 1.55), (1.7, 2.9, 1.3), 34),
     props={"bun": "rei:R"}, rei=rei("coldtalk", "give"), shin=shin(look=REI0), binbo=binbo(look=TOMEI0), tomei=tomei())
shot("s_binbo_grab", ("xyz", (2.4, 0.9, 1.55), (1.4, 1.6, 1.45), 32),
     props={"bun": "binbo:R"}, rei=rei(pose="give"), shin=shin("shock", "flail"), binbo=binbo("grintalk", "grab", p=(1.2, 1.25), look=REI0), tomei=tomei())
shot("s_binbo_bun", ("cu", "binbo", (2.4, 1.0), 0.9, 0.0, 0.05, 40, -0.02),
     props={"bun": "binbo:R"}, binbo=binbo("grin", "grab", p=(1.2, 1.25), look=(2.0, 2.4)), tomei=tomei())
shot("s_tomei_small", ("cu", "tomei", (2.4, 1.4), 0.8, -0.1, 0.05, 40, -0.12),
     binbo=binbo("grin", "grab", p=(1.2, 1.25), look=TOMEI0), tomei=tomei(look=(1.2, 1.25), nod=10))
shot("s_binbo_cruel", ("cu", "binbo", (2.2, 0.9), 0.85, 0.15, 0.05, 40, -0.04), light="dim",
     props={"bun": "binbo:R"}, binbo=binbo("grintalk", "grab", p=(1.2, 1.25), look=TOMEI0), tomei=tomei(look=(1.2, 1.25)))
shot("s_hat_down", ("cu", "tomei", (2.6, 1.3), 0.9, 0.0, -0.05, 40, -0.15), light="dim",
     tomei=tomei(look=(1.8, 2.8), nod=35, tears=3))
shot("s_rei_dark", ("cu", "rei", (1.2, 1.25), 0.55, 0.0, 0.08, 50, -0.05), light="dim",
     rei=rei(look=(1.2, 1.25)))
shot("s_rei_walk", ("xyz", (0.3, 0.4, 1.3), (3.0, 2.2, 1.0), 30), light="dim",
     rei=rei(p=(3.75, 2.2), look=(1.45, 1.4)), shin=shin("shock"), binbo=binbo("grin", "grab", p=(1.2, 1.25), look=(3.75, 2.2)), tomei=tomei(nod=30),
     props={"bun": "binbo:R"})
shot("s_rei_face_binbo", ("xyz", (1.85, 0.1, 1.5), (1.85, 1.4, 1.35), 30),
     rei=rei(p=(2.45, 1.45), look=(1.2, 1.25)), binbo=binbo("angry", "grab", p=(1.2, 1.25), look=(2.45, 1.45)), tomei=tomei(nod=20),
     props={"bun": "binbo:R"})
shot("s_rei_cu_out", ("cu", "rei", (1.2, 1.25), 0.9, -0.12, -0.02, 42, -0.1),
     rei=rei(p=(2.45, 1.45), look=(1.2, 1.25)), binbo=binbo("angry", "grab", p=(1.2, 1.25), look=(2.45, 1.45)), tomei=tomei(nod=20),
     props={"bun": "binbo:R"})
shot("s_binbo_rage_out", ("cu", "binbo", (2.45, 1.45), 0.85, 0.12, 0.0, 38, -0.06), light="curse",
     rei=rei(p=(2.45, 1.45), look=(1.2, 1.25)), binbo=binbo("angrytalk", "grab", p=(1.2, 1.25), look=(2.45, 1.45)),
     props={"bun": "binbo:R"})
shot("s_rei_manual_out", ("cu", "rei", (1.2, 1.25), 1.0, 0.15, 0.0, 38, -0.2),
     rei=rei(pose="manual", p=(2.45, 1.45), look=(1.2, 1.25)), binbo=binbo("shock", "grab", p=(1.2, 1.25), look=(2.45, 1.45)),
     props={"manual": "rei:both", "bun": "binbo:R"})
shot("s_rei_close_out", ("cu", "rei", (1.2, 1.25), 0.55, 0.0, 0.0, 50, 0.0),
     rei=rei(p=(2.45, 1.45), look=(1.2, 1.25)))
shot("s_rei_take", ("xyz", (1.5, 0.3, 1.45), (1.5, 1.3, 1.4), 30),
     rei=rei(pose="take", p=(1.75, 1.3), look=(1.2, 1.25)), binbo=binbo("shock", "grab", p=(1.2, 1.25), look=(1.75, 1.3)),
     props={"bun": "rei:take"})
shot("s_binbo_ko", ("cu", "binbo", (2.45, 1.45), 1.2, 0.3, 0.1, 32, -0.2), light="curse",
     binbo=binbo("crytalk", "idle", p=(1.2, 1.25), look=(2.45, 1.45), bow=-25))
shot("s_shin_cheer", ("cu", "shin", (2.45, 1.45), 0.95, 0.1, 0.0, 38, -0.12),
     rei=rei(p=(2.45, 1.45), look=(1.2, 1.25)), shin=shin("blushsmile", "fist", look=(2.45, 1.45)))
# ---------------------------------------------------------------- あと
shot("s_rei_hand_bun", ("xyz", (1.3, 0.6, 1.5), (2.1, 1.7, 1.3), 34),
     rei=rei("coldtalk", "give", p=(2.45, 1.45), look=TOMEI0), tomei=tomei(look=(2.45, 1.45)), props={"bun": "rei:R"},
     binbo=binbo("cry", p=(1.3, 1.2), z=-0.45, bow=15, look=(2.0, 1.5)))
shot("s_tomei_bun", ("cu", "tomei", (2.45, 1.45), 0.85, 0.1, 0.0, 40, 0.15),
     tomei=tomei(look=(2.45, 1.45), tears=4, nod=5, gloves="hand"), props={"bun": "tomei:hand"}, rei=rei(p=(2.45, 1.45), look=TOMEI0))
shot("s_binbo_floor", ("cu", "binbo", (2.2, 0.6), 1.2, 0.0, 0.1, 32, -0.15),
     binbo=binbo("cry", p=(1.3, 1.2), z=-0.45, bow=15, look=(2.2, 0.6)))
shot("s_binbo_floor_cu", ("cu", "binbo", (2.2, 0.6), 0.75, 0.1, 0.0, 40, -0.06),
     binbo=binbo("crytalk", p=(1.3, 1.2), z=-0.45, bow=15, look=(2.2, 0.6)))
shot("s_bun_half", ("xyz", (1.95, 0.3, 1.2), (1.6, 1.35, 0.85), 32),
     binbo=binbo("shock", p=(1.3, 1.2), z=-0.45, bow=5, look=(1.9, 1.5)),
     tomei=tomei(p=(1.9, 1.5), look=(1.3, 1.2), hz=1.2, nod=15, gloves="give"), props={"bunhalf0": "tomei:give"})
shot("s_binbo_surprised", ("cu", "binbo", (2.0, 0.7), 0.75, -0.1, 0.0, 40, -0.04),
     binbo=binbo("shocktalk", p=(1.3, 1.2), z=-0.45, bow=5, look=(1.9, 1.5)), tomei=tomei(p=(1.9, 1.5), look=(1.3, 1.2), hz=1.2))
shot("s_binbo_eat", ("cu", "binbo", (2.0, 0.7), 0.8, 0.1, 0.0, 40, -0.08),
     binbo=binbo("eat", "hold", p=(1.3, 1.2), z=-0.45, bow=5, look=(1.9, 1.5)), props={"bunhalf0": "binbo:both"},
     tomei=tomei(p=(1.9, 1.5), look=(1.3, 1.2), hz=1.2))
shot("s_rei_soft", ("cu", "rei", (1.3, 1.2), 0.95, 0.1, 0.05, 40, -0.12),
     rei=rei(p=(2.45, 1.45), look=(1.3, 1.2)), binbo=binbo("eat", "hold", p=(1.3, 1.2), z=-0.45, look=(2.45, 1.45)))
shot("s_binbo_flinch", ("cu", "binbo", (2.45, 1.45), 0.8, -0.1, 0.0, 40, -0.06),
     binbo=binbo("shocktalk", "hold", p=(1.3, 1.2), z=-0.45, look=(2.45, 1.45)), props={"bunhalf0": "binbo:both"})
shot("s_binbo_tear", ("cu", "binbo", (2.45, 1.45), 0.8, 0.1, 0.0, 40, -0.06),
     binbo=binbo("crytalk", "hold", p=(1.3, 1.2), z=-0.45, look=(2.45, 1.45)), props={"bunhalf0": "binbo:both"})
shot("s_door_leave", ("xyz", (1.55, -1.6, 1.5), (1.5, -4.2, 1.2), 34),
     binbo=binbo("base", p=(1.25, -3.6), look=(1.4, -6.0), bow=12), tomei=tomei(p=(1.85, -3.5), look=(1.6, -6.0), hz=1.62, gloves="hand"),
     props={"bunhalf1": "tomei:hand"})
shot("s_shin_end", ("cu", "shin", (1.9, 2.0), 1.0, -0.15, 0.0, 38, -0.1),
     rei=rei(p=REI0, look=(1.6, -1)), shin=shin("talk", look=(2.0, 2.3)))
shot("s_rei_end", ("cu", "rei", (1.0, 2.1), 1.05, 0.0, 0.05, 38, -0.1),
     rei=rei(p=REI0, look=(1.6, -1)), shin=shin(look=REI0))
shot("s_rei_tag", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08),
     rei=rei(p=REI0, look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 次の夜（予告）・エンドカード
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.6), (1.5, -6.0, 1.9), 28), light="night",
     tall=dict(p=(1.5, -6.1), look=(1.5, 0), scale=1.55))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
