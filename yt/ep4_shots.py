"""
yt/ep4_shots.py ― 長編 第4話の止め絵（コマ）の中身。render_ep4.py（Blender）と make_ep.py（EP=4）が読む。
  第2・3話で学んだこと：アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  店の前（y = -5）がガラスで、外は雨。イートインは右の窓（x 2.8〜3.9）、傘立ては入口の左。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
KASA0 = (1.62, 1.95)           # 唐傘（レジの前）
TERU_C = (1.62, 1.9)           # てるてる坊主（レジの前に浮かぶ）
TERU_H = (-0.3, -4.7)          # てるてる坊主（窓のそばにつるす）
KASA_EAT = (3.38, -3.95)       # 唐傘（イートインの3席の前）
KASA_SLIM = (3.0, -3.95)       # たたまれた唐傘（1席）
KASA_F = (0.8, -3.8)           # 唐傘（てるてる坊主の近く・FINAL）
REI_OUT = (1.4, -2.0)          # カウンターから出たレイ
SHIN_F = (0.2, -3.75)          # てるてる坊主をかばうシン

def rei(face="cold", pose="idle", p=REI0, look=KASA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=KASA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kasa(face="base", pose="idle", p=KASA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def teru(face="base", pose="dry", p=TERU_C, look=(1.4, 0.9), z=1.3, **k): return dict(p=p, look=look, face=face, pose=pose, z=z, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭（雨の入口）
shot("s_hook_door", ("xyz", (1.35, -2.3, 1.35), (1.5, -4.0, 1.2), 30), light="dim",
     kasa=kasa("angrytalk", "hop", p=(1.5, -4.0), look=(1.4, -2.3), tilt=-6))
shot("s_kasa_cu_angry", ("cu", "kasa", REI0, 1.73, -0.2, 0.0, 34, 0.0), light="dim", kasa=kasa("angrytalk", "hop"))
shot("s_rei_cu_kasa", ("cu", "rei", KASA0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_kasa_shock", ("cu", "kasa", REI0, 1.73, 0.12, 0.0, 36, 0.0), kasa=kasa("shocktalk"))
shot("s_kasa_angry", ("cu", "kasa", REI0, 1.73, -0.15, 0.0, 36, 0.0), light="dim", kasa=kasa("angrytalk", "hop", tilt=5))
# ---------------------------------------------------------------- 第1幕
shot("s_store_rain", ("xyz", (0.9, 1.4, 1.75), (2.0, -4.8, 1.25), 26), shin=shin("base", p=(2.1, -2.9), look=(1.5, -5)))
shot("s_rei_side", ("cu", "rei", (1.0, 2.1), 1.1, 0.0, 0.05, 36, -0.12), rei=rei(look=(1.6, 0)), shin=shin("talk", look=REI0))
shot("s_shin_talk", ("cu", "shin", (1.4, 2.4), 1.0, -0.1, 0.0, 38, -0.1), rei=rei(look=(1.6, 0)), shin=shin("talk", look=(1.9, 2.4)))
shot("s_door_teru", ("xyz", (1.45, -2.7, 1.15), (1.5, -4.6, 1.0), 34), teru=teru("sad", "wet", p=(1.5, -4.55), look=(1.5, 0), z=0.95))
shot("s_teru_enter", ("cu", "teru", (1.5, -2.0), 0.75, 0.1, 0.05, 34, 0.0), teru=teru("talk", "wet", p=(1.5, -3.9), look=(1.5, -2.0), z=1.1))
shot("s_shin_shock", ("cu", "shin", (2.3, 0.6), 0.95, 0.12, 0.0, 38, -0.05), rei=rei(look=TERU_C), shin=shin("shock", "flail", look=(2.3, 0.6)))
shot("s_teru_cu", ("cu", "teru", (1.4, 0.9), 0.62, -0.05, 0.03, 34, 0.0), rei=rei(look=TERU_C), teru=teru("sad", "wet"))
shot("s_rei_cu", ("cu", "rei", TERU_C, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(look=TERU_C), shin=shin(look=TERU_C))
shot("s_teru_brave", ("cu", "teru", (1.4, 0.9), 0.62, 0.06, 0.03, 34, 0.0), rei=rei(look=TERU_C), teru=teru("bravetalk", "wet"))
shot("s_teru_wipe", ("xyz", (2.0, -2.75, 0.75), (1.5, -3.6, 0.35), 32), props={"tissue": (1.5, -3.52, 0.02)},
     teru=teru("sad", "wet", p=(1.5, -3.6), look=(2.0, -2.75), z=0.42))
shot("s_shin_moved", ("cu", "shin", (2.2, 0.5), 0.95, 0.1, 0.0, 38, 0.0), rei=rei(look=TERU_C), shin=shin("blushsmile", "fist", look=(2.2, 0.5)))
shot("s_rei_hang", ("xyz", (0.3, -2.8, 1.6), (-0.1, -4.5, 1.4), 30), rei=rei("base", "give", p=(0.35, -4.45), look=TERU_H),
     teru=teru("smile", "wet", p=TERU_H, look=(0.9, -2.7), z=1.55, hang=True))
shot("s_teru_hang", ("cu", "teru", (0.4, -3.0), 0.62, 0.05, 0.02, 34, 0.0), teru=teru("smiletalk", "wet", p=TERU_H, look=(0.4, -3.0), z=1.55, hang=True))
# ---------------------------------------------------------------- 第2幕：唐傘
shot("s_door_kasa", ("xyz", (1.45, -2.2, 1.45), (1.5, -5.6, 1.3), 30), light="dim", kasa=kasa("base", p=(1.5, -5.7), look=(1.5, 0)))
shot("s_kasa_enter", ("cu", "kasa", (1.6, 0.0), 2.15, 0.2, 0.0, 30, -0.1), light="dim", kasa=kasa("angrytalk", "hop", p=(1.5, -3.8), look=(1.6, 0.0), tilt=-5))
shot("s_kasa_full", ("xyz", (2.7, -1.6, 1.2), (1.5, -3.4, 1.0), 28), kasa=kasa("smug", p=(1.5, -3.4), look=(2.0, 0.0)),
     teru=teru("shock", "wet", p=TERU_H, look=(1.5, -3.4), z=1.55, hang=True))
shot("s_shin_cu", ("cu", "shin", KASA0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"), kasa=kasa())
shot("s_kasa_counter", ("xyz", (0.6, 1.0, 1.6), (1.75, 2.6, 1.15), 30), light="dim", rei=rei(), shin=shin("shock"), kasa=kasa("angrytalk", "hop", tilt=8))
shot("s_forgot_umb", ("xyz", (0.95, -3.55, 1.15), (0.3, -4.6, 0.65), 36))
# ---------------------------------------------------------------- ROUND 2：イートイン
shot("s_kasa_wide", ("xyz", (2.3, -2.1, 1.55), (3.38, -4.1, 1.05), 28), light="dim", kasa=kasa("angrytalk", "wide", p=KASA_EAT, look=(2.3, -2.1)))
shot("s_shin_wet", ("cu", "shin", (2.2, -1.6), 0.95, 0.12, 0.0, 38, -0.05), props={"drops": "shin:head"}, shin=shin("shock", "flail", p=(2.7, -3.0), look=(2.2, -1.6)))
shot("s_rei_eatin", ("xyz", (3.05, -2.95, 1.5), (2.3, -2.85, 1.38), 34), rei=rei("coldtalk", p=(2.3, -2.9), look=KASA_EAT))
shot("s_kasa_smug", ("cu", "kasa", (2.6, -2.6), 2.06, 0.15, 0.0, 32, -0.05), light="dim", kasa=kasa("smugtalk", "wide", p=KASA_EAT, look=(2.6, -2.6)))
shot("s_kasa_slim", ("cu", "kasa", (2.6, -2.6), 1.65, 0.1, 0.0, 34, -0.05), kasa=kasa("shocktalk", "slim", p=KASA_SLIM, look=(2.6, -2.6)))
# ---------------------------------------------------------------- ROUND 3：てるてる坊主
shot("s_kasa_see", ("cu", "kasa", (1.6, -3.0), 1.65, 0.15, 0.0, 34, -0.05), light="dim", kasa=kasa("talk", "slim", p=KASA_SLIM, look=(1.6, -3.0)))
shot("s_kasa_dark", ("cu", "kasa", (1.6, -3.0), 1.48, -0.1, 0.0, 36, -0.02), light="curse", kasa=kasa("angrytalk", "slim", p=KASA_SLIM, look=(1.6, -3.0)))
shot("s_kasa_splash", ("xyz", (-0.95, -3.85, 1.55), (0.7, -3.75, 1.25), 28), light="dim",
     kasa=kasa("angrytalk", "wide", p=KASA_F, look=TERU_H, tilt=10), teru=teru("cry", "wet", p=TERU_H, look=(0.8, -3.8), z=1.55, hang=True))
shot("s_teru_fall", ("cu", "teru", (0.5, -2.5), 0.7, 0.0, 0.12, 34, 0.0), teru=teru("crytalk", "wet", p=(-0.2, -4.3), look=(0.5, -2.5), z=0.36))
shot("s_shin_protect", ("cu", "shin", (1.2, -2.6), 1.0, 0.1, 0.0, 36, -0.05), shin=shin("shock", "flail", p=SHIN_F, look=(1.2, -2.6)))
shot("s_shin_wet2", ("cu", "shin", (1.2, -2.6), 1.0, -0.1, 0.0, 36, -0.05), props={"drops": "shin:head"}, shin=shin("sad", p=SHIN_F, look=(1.2, -2.6)))
shot("s_kasa_gloat", ("cu", "kasa", (1.4, -2.6), 1.90, 0.2, 0.08, 32, -0.04), light="curse", kasa=kasa("smugtalk", "wide", p=KASA_F, look=(1.4, -2.6)))
shot("s_shin_sad", ("cu", "shin", (1.2, -2.6), 0.95, 0.1, 0.0, 38, 0.0), light="dim", props={"drops": "shin:head"}, shin=shin("sad", p=SHIN_F, look=(1.2, -2.6)))
shot("s_rei_eyes", ("cu", "rei", (0.5, -3.5), 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei(look=(0.5, -3.5)))
# ---------------------------------------------------------------- FINAL
shot("s_kasa_vs", ("cu", "kasa", REI_OUT, 1.90, 0.0, 0.0, 40, -0.06), light="curse", kasa=kasa("smug", "wide", p=KASA_F, look=REI_OUT))
shot("s_rei_vs", ("cu", "rei", KASA_F, 0.9, 0.0, -0.02, 44, -0.08), rei=rei(p=REI_OUT, look=KASA_F))
shot("s_rei_bag", ("cu", "rei", KASA_F, 1.2, -0.2, 0.0, 32, -0.25), props={"baghand": "rei:bag"}, rei=rei("coldtalk", "give", p=REI_OUT, look=KASA_F))
shot("s_kasa_shock2", ("cu", "kasa", REI_OUT, 1.90, 0.1, 0.0, 36, 0.0), kasa=kasa("shocktalk", "wide", p=KASA_F, look=REI_OUT))
shot("s_kasa_bagged", ("xyz", (0.2, -2.6, 1.4), (0.95, -3.65, 1.0), 30), kasa=kasa("shock", "slim", p=KASA_F, look=(0.3, -2.6), bag=True),
     rei=rei("cold", "give", p=(1.5, -3.3), look=KASA_F))
shot("s_kasa_bag_cu", ("cu", "kasa", REI_OUT, 1.40, 0.1, 0.0, 36, 0.0), kasa=kasa("shocktalk", "slim", p=KASA_F, look=REI_OUT, bag=True))
shot("s_lost_rack", ("xyz", (-0.35, 2.85, 1.45), (-1.2, 4.35, 0.75), 30), rei=rei(p=(0.3, 3.9), look=(-1.2, 4.3)))
shot("s_rei_lost", ("cu", "rei", (-0.4, 2.4), 1.0, 0.15, 0.0, 36, -0.1), rei=rei("coldtalk", p=(-0.65, 3.65), look=(-0.4, 2.4)))
shot("s_shin_cheer", ("cu", "shin", (1.5, -1.6), 0.95, 0.1, 0.0, 38, -0.12), props={"drops": "shin:head"}, shin=shin("blushsmile", "fist", p=(2.1, -2.6), look=(1.5, -1.6)))
shot("s_kasa_cry", ("cu", "kasa", REI_OUT, 1.57, -0.1, 0.0, 36, 0.0), kasa=kasa("crytalk", "slim", p=KASA_F, look=REI_OUT, bag=True))
# ---------------------------------------------------------------- 余韻
shot("s_rei_tape", ("xyz", (1.0, -2.3, 1.5), (1.1, -3.8, 1.2), 30), props={"tape": "rei:give"},
     rei=rei("base", "give", p=(1.45, -3.75), look=KASA_F), kasa=kasa("soft", p=KASA_F, look=(1.2, -2.5), tape=True))
shot("s_kasa_soft", ("cu", "kasa", REI_OUT, 1.73, 0.1, 0.0, 36, 0.0), kasa=kasa("soft", p=KASA_F, look=REI_OUT, tape=True))
shot("s_teru_dry", ("cu", "teru", REI_OUT, 0.62, 0.05, 0.03, 34, 0.0), teru=teru("smile", "dry", p=(0.3, -3.4), look=REI_OUT, z=1.2))
shot("s_kasa_teru_out", ("xyz", (1.45, -3.4, 1.3), (1.5, -6.3, 1.0), 30), light="night",
     kasa=kasa("soft", p=(1.5, -6.3), look=(1.45, -3.4), tape=True), teru=teru("smile", "dry", p=(1.5, -6.25), look=(1.45, -3.4), z=0.75))
shot("s_teru_wave", ("cu", "teru", (1.5, -3.5), 0.65, 0.0, 0.05, 34, 0.0), light="night",
     kasa=kasa("soft", p=(1.5, -6.3), look=(1.45, -3.4), tape=True), teru=teru("smiletalk", "dry", p=(1.5, -6.2), look=(1.5, -3.5), z=0.75))
shot("s_kasa_later", ("cu", "kasa", REI0, 1.90, 0.15, 0.0, 34, -0.15), props={"tray": (1.62, 2.4, 1.012), "coins": (1.62, 2.4, 1.03)},
     kasa=kasa("soft", tape=True))
shot("s_teru_on_kasa", ("xyz", (0.55, 0.15, 1.7), (1.62, 1.95, 1.55), 28), kasa=kasa("soft", tape=True, look=(0.55, 0.15)),
     teru=teru("smiletalk", "dry", p=KASA0, look=(0.55, 0.15), z=2.06))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.6), (1.5, -6.0, 1.3), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
