"""
yt/ep3_shots.py ― 長編 第3話の止め絵（コマ）の中身。render_ep3.py（Blender）と make_ep.py（EP=3）が読む。
  第2話で学んだこと：アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
KIT0 = (1.62, 1.95)            # 化け狐（レイのレジの前）
KIT_S = (2.62, 1.98)           # 化け狐（シンのレジの前）
KOZO0 = (1.62, 1.75)            # 子だぬき（レイのレジの前・第1幕。カウンターに顔がかくれないよう少し下がる）
KOZO_W = (2.15, 1.55)           # 子だぬき（いなり寿司を待つ）
REI_OUT = (2.15, 1.05)         # カウンターから出たレイ（FINAL）

def rei(face="cold", pose="idle", p=REI0, look=KIT0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=KIT0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kit(face="base", pose="idle", p=KIT0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kozo(face="base", pose="idle", p=KOZO_W, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
COUNTER_TRAY = (1.62, 2.4, 1.012)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_slam", ("cu", "kit", REI0, 1.05, -0.25, 0.0, 30, 0.0), light="curse",
     props={"receipt": "kit:slam"}, rei=rei(), shin=shin("shock", "flail"), kit=kit("angrytalk", "slam", bow=12), kozo=kozo("shock"))
shot("s_kit_cu_money", ("cu", "kit", REI0, 0.85, 0.12, 0.0, 40, -0.05), light="dim",
     props={"bill": "kit:money"}, rei=rei(), kit=kit("angrytalk", "money"))
shot("s_rei_cu_kit", ("cu", "rei", KIT0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_kit_angry", ("cu", "kit", REI0, 0.85, -0.1, 0.0, 40, -0.05), light="dim", rei=rei(), kit=kit("angry", "point"))
# ---------------------------------------------------------------- 第1幕
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_rei_side", ("cu", "rei", (1.0, 2.1), 1.1, 0.0, 0.05, 36, -0.12), rei=rei(look=(1.6, 0)), shin=shin("talk", look=REI0))
shot("s_shin_talk", ("cu", "shin", (1.4, 2.4), 1.0, -0.1, 0.0, 38, -0.1), rei=rei(look=(1.6, 0)), shin=shin("talk", look=(1.9, 2.4)))
shot("s_door_kozo", ("xyz", (1.45, -2.2, 1.2), (1.5, -5.0, 0.9), 34), kozo=kozo("base", p=(1.5, -4.9), look=(1.5, 2.0)))
shot("s_kozo_enter", ("cu", "kozo", (1.6, 2.0), 1.1, 0.15, 0.25, 32, -0.25), kozo=kozo("smiletalk", "happy", p=(1.5, -1.5), look=(1.6, 2.0)))
shot("s_shin_shock", ("cu", "shin", KOZO0, 0.95, 0.12, 0.0, 38, -0.08), rei=rei(look=KOZO0), shin=shin("shock", "flail", look=KOZO0), kozo=kozo(p=KOZO0))
shot("s_kozo_tail", ("cu", "kozo", (1.3, 0.9), 0.85, 0.0, 0.05, 36, 0.0), rei=rei(look=KOZO0), kozo=kozo("shock", "cry", p=KOZO0, look=(1.3, 0.9)))   # 目を両手でかくす
shot("s_rei_cu", ("cu", "rei", KOZO0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=KOZO0), shin=shin(look=KOZO0))
shot("s_kozo_cu", ("cu", "kozo", (1.3, 0.9), 0.8, -0.1, 0.05, 36, 0.0), rei=rei(look=KOZO0), kozo=kozo("talk", p=KOZO0, look=(1.3, 0.9)))
shot("s_kozo_coins", ("cu", "kozo", (1.3, 0.9), 1.0, 0.12, 0.05, 36, -0.35), props={"coins": "kozo:hold"}, rei=rei(look=KOZO0), kozo=kozo("talk", "hold", p=KOZO0, look=(1.3, 0.9)))
shot("s_coins_tray", ("xyz", (1.62, 2.0, 1.35), (1.62, 2.4, 1.01), 50), props={"tray": COUNTER_TRAY, "coins": (1.62, 2.4, 1.03)}, rei=rei(look=KOZO0))
shot("s_shin_cu", ("cu", "shin", KOZO0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(look=KOZO0), shin=shin("talk", look=KOZO0), kozo=kozo(p=KOZO0))
shot("s_kozo_smile", ("cu", "kozo", (1.3, 0.9), 0.8, 0.1, 0.05, 36, 0.0), rei=rei(look=KOZO0), kozo=kozo("smile", p=KOZO0, look=(1.3, 0.9)))
shot("s_shin_moved", ("cu", "shin", KOZO0, 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=KOZO0), shin=shin("blushsmile", "fist", look=KOZO0), kozo=kozo(p=KOZO0))
shot("s_rei_count", ("cu", "rei", KOZO0, 1.0, -0.15, 0.0, 36, -0.35), props={"tray": (1.6, 2.75, 1.012), "coins": (1.6, 2.75, 1.03)},
     rei=rei("coldtalk", "give", look=KOZO0), kozo=kozo(p=KOZO0))
# ---------------------------------------------------------------- 第2幕：化け狐
shot("s_door_kit", ("xyz", (1.45, -2.2, 1.55), (1.5, -5.0, 1.3), 30), light="dim", kit=kit("smug", "fan", p=(1.5, -4.9), look=(1.5, 2.0)), props={"fan": "kit:fan"})
shot("s_kit_enter", ("cu", "kit", (1.6, 2.0), 1.3, 0.2, 0.0, 32, -0.2), kit=kit("talk", "fan", p=(1.5, -1.6), look=(1.6, 2.0)), props={"fan": "kit:fan"})
shot("s_kit_full", ("xyz", (2.5, 1.4, 1.35), (1.45, -0.3, 1.0), 30), kit=kit("smug", "fan", p=(1.45, -0.3), look=(1.6, 2.0)), props={"fan": "kit:fan"}, kozo=kozo("base", look=(1.45, -0.3)))
shot("s_kit_receipt", ("xyz", (0.6, 1.0, 1.6), (1.75, 2.6, 1.15), 30), props={"receipt": "kit:slam"},
     rei=rei(), shin=shin("shock"), kit=kit("talk", "slam", bow=10), kozo=kozo(look=KIT0))
shot("s_kit_shock", ("cu", "kit", REI0, 0.85, 0.1, 0.0, 40, -0.05), rei=rei(), kit=kit("shocktalk", "idle"))
shot("s_rei_tag", ("cu", "rei", KIT0, 1.0, -0.15, 0.0, 38, -0.2), rei=rei("coldtalk", "give"), kit=kit())
shot("s_kit_money", ("cu", "kit", REI0, 0.9, -0.15, 0.0, 38, -0.12), props={"bill": "kit:money"}, rei=rei(), kit=kit("smugtalk", "money"))
shot("s_rei_count2", ("cu", "rei", KIT0, 1.0, -0.15, 0.0, 36, -0.35), props={"tray": (1.6, 2.75, 1.012), "bill": (1.6, 2.75, 1.03)}, rei=rei("coldtalk", "give"), kit=kit())
shot("s_kit_fan", ("cu", "kit", REI0, 0.85, 0.12, 0.0, 40, -0.05), light="dim", props={"fan": "kit:fan"}, rei=rei(), kit=kit("smugtalk", "fan"))
shot("s_shin_dizzy", ("cu", "shin", KIT_S, 0.95, 0.1, 0.0, 38, 0.0), shin=shin("shock", "flail", look=KIT_S))
shot("s_nare_box", ("xyz", (0.3, 0.6, 1.9), (1.9, 2.8, 1.2), 28), light="dim", props={"fan": "kit:fan"},
     rei=rei(look=KOZO_W), shin=shin("shock", look=KIT_S), kit=kit("smug", "fan", p=KIT_S, look=SHIN0), kozo=kozo(look=REI0))
shot("s_rei_tray", ("xyz", (1.9, 2.05, 1.5), (1.6, 2.65, 1.05), 36), props={"tray": (1.6, 2.6, 1.012), "bill": (1.55, 2.6, 1.03), "coins": (1.68, 2.62, 1.03)},
     rei=rei("coldtalk", "give"), kit=kit("shock"))
# ---------------------------------------------------------------- ROUND 3
shot("s_kit_to_shin", ("cu", "kit", SHIN0, 0.85, -0.12, 0.0, 40, -0.05), light="dim", props={"fan": "kit:fan"}, kit=kit("smugtalk", "fan", p=KIT_S, look=SHIN0), shin=shin(look=KIT_S))
shot("s_shin_blush", ("cu", "shin", KIT_S, 0.95, -0.1, 0.0, 38, 0.0), shin=shin("blush", look=KIT_S))
shot("s_kit_shin_reg", ("xyz", (3.6, 1.2, 1.65), (2.4, 2.7, 1.2), 30), light="dim", props={"bill": "kit:money"},
     shin=shin("shock", "wallet", look=KIT_S), kit=kit("talk", "money", p=KIT_S, look=SHIN0), rei=rei(look=KOZO_W))
shot("s_kit_smug", ("cu", "kit", (2.0, 3.0), 0.85, 0.1, 0.0, 40, -0.05), light="dim", props={"fan": "kit:fan"}, kit=kit("smug", "fan", p=KIT_S, look=(2.2, 3.0)))
shot("s_kit_to_kozo", ("xyz", (2.35, 0.45, 1.3), (2.35, 1.7, 1.05), 30), light="dim", props={"coin100": "kit:money"},
     kit=kit("smugtalk", "money", p=(2.55, 1.85), look=KOZO_W), kozo=kozo("talk", "hold", look=(2.55, 1.85)))
shot("s_kozo_bill", ("cu", "kozo", (2.0, 1.0), 1.0, 0.12, 0.05, 36, -0.35), props={"coin100": "kozo:hold"}, kozo=kozo("smile", "hold", look=(2.0, 1.0)))
shot("s_kit_gloat", ("cu", "kit", (1.9, 1.2), 0.9, 0.2, 0.08, 36, -0.04), light="curse", props={"fan": "kit:fan"}, kit=kit("smugtalk", "fan", p=(2.55, 1.85), look=(2.0, 1.2)))
shot("s_shin_sad", ("cu", "shin", KIT_S, 0.95, 0.1, 0.0, 38, 0.0), light="dim", shin=shin("sad", look=KIT_S))
shot("s_rei_eyes", ("cu", "rei", KOZO_W, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei(look=KOZO_W))
# ---------------------------------------------------------------- FINAL
shot("s_kit_vs", ("cu", "kit", REI0, 0.9, 0.0, 0.0, 44, -0.06), light="curse", props={"fan": "kit:fan"}, kit=kit("smug", "fan"))
shot("s_rei_vs", ("cu", "rei", KIT0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rei_register", ("xyz", (2.3, 2.0, 1.9), (2.35, 3.2, 1.35), 32), rei=rei("coldtalk", "give", p=(2.3, 3.25), look=(2.62, 2.75)), shin=shin("shock", p=(3.0, 3.3), look=(2.62, 2.75)))
shot("s_kozo_shock", ("cu", "kozo", (1.6, 0.9), 1.0, 0.1, 0.05, 36, -0.3), props={"coin100": "kozo:hold"}, kozo=kozo("shock", "hold", look=(1.6, 0.9)))
shot("s_kit_panic", ("cu", "kit", REI0, 0.9, 0.12, 0.0, 38, -0.06), light="dim", kit=kit("shocktalk", "panic"))
shot("s_kit_tail", ("xyz", (2.9, 0.8, 1.3), (1.62, 1.9, 0.95), 30), light="dim", kit=kit("crytalk", "panic", tail=True), rei=rei())
shot("s_shin_cheer", ("cu", "shin", KIT_S, 0.95, 0.1, 0.0, 38, -0.12), shin=shin("blushsmile", "fist", look=KIT_S))
shot("s_kit_return", ("cu", "rei", KIT0, 1.0, -0.12, 0.0, 38, -0.12), rei=rei("coldtalk", "give"), kit=kit("cry", tail=True))
shot("s_kit_cry", ("cu", "kit", REI0, 0.9, -0.1, 0.0, 38, -0.06), kit=kit("crytalk", "panic", tail=True), props={"coins": (1.62, 2.4, 1.03)})
shot("s_kit_run", ("xyz", (1.6, 1.2, 1.5), (1.5, -3.0, 1.2), 30), kit=kit("crytalk", "panic", p=(1.45, -1.8), look=(1.5, -5), tail=True))
# ---------------------------------------------------------------- 余韻
shot("s_shin_bow", ("cu", "shin", (2.0, 1.9), 1.0, -0.1, -0.05, 38, -0.2), shin=shin("sad", look=(2.0, 2.2), bow=25))
shot("s_kozo_give", ("xyz", (1.2, 0.9, 1.25), (1.9, 1.95, 1.0), 30), props={"crane": "kozo:give"}, kozo=kozo("smiletalk", "give", p=(1.9, 1.75), look=REI0), rei=rei(look=(1.9, 1.75)))
shot("s_crane_cu", ("cu", "kozo", (1.5, 1.0), 0.95, 0.15, 0.0, 38, -0.35), props={"crane": "kozo:give"}, kozo=kozo("smile", "give", p=(1.9, 1.75), look=(1.5, 1.0)))
shot("s_kozo_sad", ("cu", "kozo", (1.5, 1.0), 0.8, -0.1, 0.05, 36, 0.0), kozo=kozo("sad", p=(1.9, 1.75), look=(1.5, 1.0)))
shot("s_rei_pocket", ("cu", "rei", (1.9, 1.95), 1.0, 0.12, 0.0, 36, -0.3), light="normal", props={"crane": "rei:give"}, rei=rei("base", "give", look=(1.9, 1.95)))
shot("s_kit_later", ("cu", "kit", REI0, 1.0, 0.15, 0.0, 36, -0.25), props={"coins": (1.62, 2.4, 1.03)}, kit=kit("blink", "slam", bow=15))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.6), (1.5, -6.0, 1.3), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
# ---------------------------------------------------------------- 2026-12-15 作り直し：防犯カメラ（木の葉のお札・光のペンをやめた）
shot("s_rei_cam", ("cu", "rei", KIT0, 0.95, -0.12, 0.0, 38, -0.12), rei=rei("coldtalk", "give"), kit=kit())
shot("s_rei_eyes2", ("cu", "rei", KIT0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
shot("s_cam_tag", ("xyz", (0.9, 2.0, 2.55), (1.7, 1.2, 0.9), 26), props={"inari": (1.45, 2.38, 1.03)},          # 天井のドームから見下ろす（カメラには、本当のすがたが映る）
     rei=rei(), kit=kit("smug", "point", tail=True), kozo=kozo(look=KIT0))
shot("s_cam_reg", ("xyz", (0.9, 2.0, 2.55), (2.6, 2.2, 0.95), 26), props={"bill": "kit:money"},
     shin=shin("shock", "wallet", look=KIT_S), kit=kit("smug", "money", p=KIT_S, look=SHIN0, tail=True), rei=rei(look=KOZO_W))
