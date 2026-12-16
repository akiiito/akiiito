"""
yt/ep10_shots.py ― 長編 第10話の止め絵（コマ）の中身。render_ep10.py（Blender）と make_ep.py（EP=10）が読む。
  アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  二口女（futa）：back= うしろの口の絵（grin / smug / shout / chew / shock / sleep / tied）・tendril=True で髪がのびる・tied=True でヘアゴム
  うしろの口のアップは、カメラを二口女の「後ろ」に置く（cu の向きの目標を、二口女の後ろ側にする）
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
FUTA0 = (1.62, 1.95)           # 二口女（レイのレジの前）
FUTA_H = (2.55, 1.95)          # 二口女（シンのレジの前・ホットケースのそば）
HOTC = (3.05, 2.55, 1.15)      # ホットケース（からあげ）
KOZO0 = (1.62, 1.75)           # 一つ目小僧（第1幕：レイのレジの前）
KOZO_W = (2.25, 1.35)          # 一つ目小僧（二口女が来てから）
BEHIND = (1.62, 0.2)           # 二口女の後ろ（うしろの口のアップのカメラの向き）
COUNTER = (1.62, 2.42, 1.012)

def rei(face="cold", pose="idle", p=REI0, look=FUTA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=FUTA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def futa(face="base", pose="idle", p=FUTA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kozo(face="base", pose="idle", p=KOZO_W, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭（うしろの口）
shot("s_hook_back", ("cu", "futa", BEHIND, 0.85, 0.22, 0.05, 32, 0.05), light="dim",
     rei=rei(), shin=shin("shock", "flail"), futa=futa("shock", back="shout"), kozo=kozo("shock", look=FUTA0))
shot("s_ushi_cu", ("cu", "futa", BEHIND, 0.62, -0.1, 0.04, 40, 0.06), light="dim", futa=futa("shock", back="grin"))
shot("s_ushi_shock", ("cu", "futa", BEHIND, 0.62, 0.1, 0.04, 40, 0.06), futa=futa("shock", back="shock"))
shot("s_ushi_chew", ("cu", "futa", BEHIND, 0.62, -0.1, 0.04, 40, 0.06), light="dim", props={"kara": "futa:tend"}, futa=futa("cry", "stop", back="chew", tendril=True))
shot("s_ushi_tied", ("cu", "futa", BEHIND, 0.62, 0.1, 0.04, 40, 0.06), futa=futa("base", tied=True))
shot("s_ushi_sleep", ("cu", "futa", BEHIND, 0.62, 0.0, 0.04, 40, 0.06), futa=futa("eat", "eat", back="sleep"))
shot("s_ushi_soft", ("cu", "futa", BEHIND, 0.62, 0.1, 0.04, 40, 0.06), futa=futa("smile", back="smug"))
shot("s_ushi_gloat", ("cu", "futa", (2.0, 0.5), 0.75, 0.2, 0.08, 36, 0.08), light="curse", props={"oni": "futa:tend"},
     futa=futa("cry", "stop", p=FUTA_H, look=SHIN0, back="smug", tendril=True))
shot("s_ushi_vs", ("cu", "futa", BEHIND, 0.7, 0.0, 0.04, 40, 0.04), light="curse", futa=futa("sad", back="grin"))
# ---------------------------------------------------------------- 前の口（二口女の顔）
shot("s_futa_cu", ("cu", "futa", REI0, 0.9, -0.12, 0.0, 40, -0.05), futa=futa("talk"))
shot("s_futa_cu_shock", ("cu", "futa", REI0, 0.9, 0.12, 0.0, 40, -0.05), light="dim", futa=futa("shocktalk", "stop"))
shot("s_futa_stop", ("cu", "futa", REI0, 0.95, 0.1, 0.0, 38, -0.05), light="dim", futa=futa("crytalk", "stop", tendril=True))
shot("s_futa_cry", ("cu", "futa", REI0, 0.9, -0.1, 0.0, 40, -0.05), futa=futa("crytalk", "cry"))
shot("s_futa_sad", ("cu", "futa", REI0, 0.9, 0.1, 0.0, 40, -0.05), futa=futa("sadtalk"))
shot("s_futa_eat", ("cu", "futa", REI0, 0.9, 0.1, 0.0, 40, -0.05), props={"oni": "futa:mouth"}, futa=futa("eat", "eat", back="sleep"))
shot("s_futa_smile", ("cu", "futa", REI0, 0.9, -0.1, 0.0, 40, -0.05), props={"oni": "futa:hold"}, futa=futa("smiletalk", "hold", look=KOZO_W, back="sleep"))
shot("s_futa_later", ("cu", "futa", REI0, 0.95, 0.15, 0.0, 38, -0.1), futa=futa("smiletalk", tied=True))
# ---------------------------------------------------------------- 第1幕：一つ目小僧
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=KOZO0), shin=shin(look=REI0), kozo=kozo("smile", p=KOZO0))
shot("s_door_kozo", ("xyz", (1.45, -2.2, 1.2), (1.5, -5.0, 0.9), 34), kozo=kozo("base", p=(1.5, -4.9), look=(1.5, 2.0)))
shot("s_kozo_enter", ("cu", "kozo", (1.6, -1.6), 1.1, 0.15, 0.25, 32, -0.25), kozo=kozo("smiletalk", "happy", p=(1.5, -3.6), look=(1.6, -1.6)))
shot("s_shin_cu", ("cu", "shin", FUTA0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_kozo_cu", ("cu", "kozo", (1.3, 0.9), 0.8, -0.1, 0.05, 36, 0.0), rei=rei(look=KOZO0), kozo=kozo("talk", p=KOZO0, look=(1.3, 0.9)))
shot("s_kozo_coins", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.4, 1.01), 50), props={"tray": COUNTER, "coins": (1.62, 2.4, 1.03)}, rei=rei(look=KOZO0))
shot("s_rei_count", ("cu", "rei", KOZO0, 1.0, -0.15, 0.0, 36, -0.35), props={"tray": (1.6, 2.75, 1.012), "coins": (1.6, 2.75, 1.03)},
     rei=rei("coldtalk", "give", look=KOZO0), kozo=kozo(p=KOZO0))
shot("s_rei_cu", ("cu", "rei", KOZO0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=KOZO0), shin=shin(look=KOZO0))
shot("s_kozo_smile", ("cu", "kozo", (1.3, 0.9), 0.8, 0.1, 0.05, 36, 0.0), props={"oni": "kozo:hold"}, rei=rei(look=KOZO0), kozo=kozo("smiletalk", "hold", p=KOZO0, look=(1.3, 0.9)))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=KOZO0), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
# ---------------------------------------------------------------- 第2幕：二口女
shot("s_door_futa", ("xyz", (1.45, -2.3, 1.5), (1.5, -4.6, 1.3), 30), light="dim", futa=futa("base", p=(1.5, -4.5), look=(1.5, 0)))
shot("s_futa_enter", ("cu", "futa", (1.6, -1.2), 0.95, 0.12, 0.0, 36, -0.05), futa=futa("talk", p=(1.5, -3.2), look=(1.6, -1.2)))
shot("s_rei_cu_futa", ("cu", "rei", FUTA0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_futa_full", ("xyz", (1.3, 0.2, 1.6), (1.62, 1.95, 1.35), 30), light="dim", rei=rei(), futa=futa("base", back="grin"))
shot("s_shin_shock", ("cu", "shin", FUTA0, 0.95, 0.12, 0.0, 38, 0.0), shin=shin("shock", "flail"))
# ---------------------------------------------------------------- ROUND 1・2
shot("s_ushi_counter", ("xyz", (0.9, 0.3, 1.7), (1.75, 2.6, 1.3), 30), light="dim", rei=rei(), shin=shin("shock"), futa=futa("shocktalk", "stop", back="shout"))
shot("s_tendril", ("xyz", (2.4, 0.4, 1.55), (2.85, 2.3, 1.25), 30), light="dim", props={"kara": "futa:tend"},
     shin=shin("shock", "flail", look=FUTA_H), futa=futa("shocktalk", "stop", p=FUTA_H, look=SHIN0, back="grin", tendril=True))
shot("s_rei_eyes", ("cu", "rei", FUTA0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
shot("s_rei_tie", ("cu", "rei", FUTA0, 1.0, -0.15, 0.0, 36, -0.25), props={"tie": "rei:give"}, rei=rei("cold", "give"))
shot("s_futa_tied", ("cu", "futa", BEHIND, 0.75, 0.12, 0.04, 38, 0.04), futa=futa("shock", tied=True))
# ---------------------------------------------------------------- ROUND 3
shot("s_kozo_back", ("cu", "kozo", (1.4, 0.4), 0.95, 0.1, 0.15, 34, -0.2), kozo=kozo("talk", "happy", look=(1.4, 0.4)))
shot("s_tendril2", ("xyz", (1.3, 0.4, 1.5), (2.0, 1.55, 1.2), 30), light="dim", props={"oni": "futa:tend"},
     futa=futa("crytalk", "stop", look=KOZO_W, turn=-60, back="grin", tendril=True), kozo=kozo("shock", "hold", look=FUTA0))
shot("s_kozo_cry", ("cu", "kozo", (1.6, 0.6), 0.85, 0.0, 0.05, 36, 0.0), light="dim", kozo=kozo("crytalk", "cry", look=(1.6, 0.6)))
shot("s_shin_sad", ("cu", "shin", FUTA0, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad"))
# ---------------------------------------------------------------- FINAL
shot("s_rei_vs", ("cu", "rei", FUTA0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_memory", ("xyz", (1.0, 1.7, 1.4), (1.62, 2.45, 1.02), 36), light="night",
     props={"bento": (1.5, 2.45, 1.01), "cup": (1.85, 2.42, 1.012), "hashi": (1.62, 2.3, 1.012)})
shot("s_rei_oni", ("cu", "rei", FUTA0, 1.0, -0.15, 0.0, 34, -0.3), props={"oni": (1.55, 2.4, 1.012), "soup": (1.72, 2.4, 1.012)}, rei=rei("cold", "give"))
shot("s_shin_cheer", ("cu", "shin", FUTA0, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist"))
# ---------------------------------------------------------------- 余韻・後日談
shot("s_futa_buy", ("xyz", (1.0, 0.9, 1.55), (1.7, 2.05, 1.25), 30), props={"oni": (1.55, 2.4, 1.012), "oni2": (1.7, 2.4, 1.012)},
     rei=rei(), futa=futa("smile", back="sleep"), kozo=kozo("smile", look=FUTA0))
shot("s_share", ("xyz", (1.55, 3.0, 1.6), (1.95, 1.85, 1.15), 30), props={"oni": "futa:mouth", "oni2": "kozo:hold"},
     futa=futa("eat", "eat", p=(1.75, 1.9), back="sleep"), kozo=kozo("smiletalk", "hold", p=(2.2, 1.85), look=(1.75, 1.9)))
shot("s_pair", ("xyz", (1.4, 3.0, 1.7), (1.95, 1.85, 1.2), 32), props={"oni": "futa:hold", "oni2": "kozo:hold"},
     futa=futa("smile", "hold", p=(1.75, 1.9), tied=True), kozo=kozo("smile", "hold", p=(2.2, 1.85), look=(1.75, 1.9)))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.2), (1.5, -6.0, 0.8), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
