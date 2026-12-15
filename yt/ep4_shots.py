"""
yt/ep4_shots.py ― 長編 第4話の止め絵（コマ）の中身。render_ep4.py（Blender）と make_ep.py（EP=4）が読む。
  第2・3話で学んだこと：アップのカメラは「その人が向いている先」の側に置く（向こうに人がいると、頭がかぶる）。
  店の前（y = -5）がガラスで、外は雨。イートインは右の窓（x 2.8〜3.9）、傘立ては入口の左。
  2026-12-15 作り直し：悪役を唐傘から雨女（ame）に変えた（ショート第28話と被るため。yt/shorts_overlap.md）。cloud=False で頭の上の雨雲を消す。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
AME0 = (1.62, 1.95)            # 雨女（レジの前）
TERU_C = (1.62, 1.9)           # てるてる坊主（レジの前に浮かぶ）
TERU_H = (-0.3, -4.7)          # てるてる坊主（窓のそばにつるす）
AME_EAT = (3.38, -3.95)        # 雨女（イートインの3席の前）
AME_SLIM = (3.0, -3.95)        # ちぢこまった雨女（1席）
AME_F = (0.8, -3.8)            # 雨女（てるてる坊主の近く・FINAL）
REI_OUT = (1.4, -2.0)          # カウンターから出たレイ
SHIN_F = (0.2, -3.75)          # てるてる坊主をかばうシン

def rei(face="cold", pose="idle", p=REI0, look=AME0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=AME0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def ame(face="base", pose="idle", p=AME0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def teru(face="base", pose="dry", p=TERU_C, look=(1.4, 0.9), z=1.3, **k): return dict(p=p, look=look, face=face, pose=pose, z=z, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 最初の版から、そのまま（唐傘を外した）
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
shot("s_forgot_umb", ("xyz", (0.95, -3.55, 1.15), (0.3, -4.6, 0.65), 36))
shot("s_shin_wet", ("cu", "shin", (2.2, -1.6), 0.95, 0.12, 0.0, 38, -0.05), props={"drops": "shin:head"}, shin=shin("shock", "flail", p=(2.7, -3.0), look=(2.2, -1.6)))
shot("s_teru_fall", ("cu", "teru", (0.5, -2.5), 0.7, 0.0, 0.12, 34, 0.0), teru=teru("crytalk", "wet", p=(-0.2, -4.3), look=(0.5, -2.5), z=0.36))
shot("s_shin_protect", ("cu", "shin", (1.2, -2.6), 1.0, 0.1, 0.0, 36, -0.05), shin=shin("shock", "flail", p=SHIN_F, look=(1.2, -2.6)))
shot("s_shin_wet2", ("cu", "shin", (1.2, -2.6), 1.0, -0.1, 0.0, 36, -0.05), props={"drops": "shin:head"}, shin=shin("sad", p=SHIN_F, look=(1.2, -2.6)))
shot("s_shin_sad", ("cu", "shin", (1.2, -2.6), 0.95, 0.1, 0.0, 38, 0.0), light="dim", props={"drops": "shin:head"}, shin=shin("sad", p=SHIN_F, look=(1.2, -2.6)))
shot("s_rei_eyes", ("cu", "rei", (0.5, -3.5), 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei(look=(0.5, -3.5)))
shot("s_rei_vs", ("cu", "rei", AME_F, 0.9, 0.0, -0.02, 44, -0.08), rei=rei(p=REI_OUT, look=AME_F))
shot("s_lost_rack", ("xyz", (-0.35, 2.85, 1.45), (-1.2, 4.35, 0.75), 30), rei=rei(p=(0.3, 3.9), look=(-1.2, 4.3)))
shot("s_rei_lost", ("cu", "rei", (-0.4, 2.4), 1.0, 0.15, 0.0, 36, -0.1), rei=rei("coldtalk", p=(-0.65, 3.65), look=(-0.4, 2.4)))
shot("s_shin_cheer", ("cu", "shin", (1.5, -1.6), 0.95, 0.1, 0.0, 38, -0.12), props={"drops": "shin:head"}, shin=shin("blushsmile", "fist", p=(2.1, -2.6), look=(1.5, -1.6)))
shot("s_teru_dry", ("cu", "teru", REI_OUT, 0.62, 0.05, 0.03, 34, 0.0), teru=teru("smile", "dry", p=(0.3, -3.4), look=REI_OUT, z=1.2))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.6), (1.5, -6.0, 1.3), 30), light="night", tall=dict(p=(1.5, -6.1), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))

# ---------------------------------------------------------------- 雨女（2026-12-15）
shot("s_hook_door", ("xyz", (1.35, -2.3, 1.5), (1.5, -4.0, 1.5), 30), light="dim", ame=ame("angrytalk", "point", p=(1.5, -4.0), look=(1.4, -2.3)))
shot("s_ame_cu_angry", ("cu", "ame", REI0, 1.15, -0.15, 0.1, 36, 0.05), light="dim", ame=ame("angrytalk", "point"))
shot("s_rei_cu_ame", ("cu", "rei", AME0, 0.95, 0.1, -0.02, 42, -0.1), rei=rei(), shin=shin())
shot("s_ame_shock", ("cu", "ame", REI0, 0.95, 0.12, 0.0, 40, 0.0), ame=ame("shocktalk"))
shot("s_ame_angry", ("cu", "ame", REI0, 1.0, -0.15, 0.05, 38, 0.0), light="dim", ame=ame("angrytalk", "cross"))
shot("s_door_ame", ("xyz", (1.45, -2.2, 1.45), (1.5, -5.6, 1.45), 30), light="dim", ame=ame("base", p=(1.5, -5.7), look=(1.5, 0)))
shot("s_ame_enter", ("cu", "ame", (1.6, 0.0), 1.3, 0.2, 0.1, 32, 0.05), light="dim", ame=ame("angrytalk", "point", p=(1.5, -3.8), look=(1.6, 0.0)))
shot("s_ame_full", ("xyz", (2.7, -1.6, 1.4), (1.5, -3.4, 1.35), 28), ame=ame("smug", "cross", p=(1.5, -3.4), look=(2.0, 0.0)),
     teru=teru("shock", "wet", p=TERU_H, look=(1.5, -3.4), z=1.55, hang=True))
shot("s_shin_cu", ("cu", "shin", AME0, 0.95, -0.12, 0.0, 38, 0.0), rei=rei(), shin=shin("talk"))
shot("s_ame_counter", ("xyz", (0.6, 1.0, 1.7), (1.75, 2.6, 1.35), 30), light="dim", rei=rei(), shin=shin("shock"), ame=ame("angrytalk", "point"))
shot("s_ame_wide", ("xyz", (2.3, -2.1, 1.6), (3.38, -4.1, 1.3), 28), light="dim", ame=ame("angrytalk", "point", p=AME_EAT, look=(2.3, -2.1)))
shot("s_ame_wring", ("cu", "ame", (2.6, -2.6), 1.4, 0.2, 0.1, 32, -0.1), light="dim", props={"drops": (3.38, -3.75, 0.95)}, ame=ame("smug", "wring", p=AME_EAT, look=(2.6, -2.6), bow=10))
shot("s_ame_smug", ("cu", "ame", (2.6, -2.6), 1.0, 0.15, 0.05, 36, 0.0), light="dim", ame=ame("smugtalk", "cross", p=AME_EAT, look=(2.6, -2.6)))
shot("s_ame_slim", ("cu", "ame", (2.6, -2.6), 1.15, 0.1, 0.05, 36, -0.05), ame=ame("shocktalk", "cross", p=AME_SLIM, look=(2.6, -2.6), scale=0.92, bow=12))
shot("s_ame_see", ("cu", "ame", (1.6, -3.0), 1.0, 0.15, 0.05, 36, 0.0), light="dim", ame=ame("talk", "cross", p=AME_SLIM, look=(1.6, -3.0)))
shot("s_ame_dark", ("cu", "ame", (1.6, -3.0), 1.05, -0.1, 0.12, 36, 0.1), light="curse", ame=ame("angrytalk", "cross", p=AME_SLIM, look=(1.6, -3.0)))
shot("s_ame_splash", ("xyz", (-0.95, -3.85, 1.6), (0.7, -3.75, 1.45), 28), light="dim", props={"drops": (-0.3, -4.6, 1.5)},
     ame=ame("angrytalk", "point", p=AME_F, look=TERU_H), teru=teru("cry", "wet", p=TERU_H, look=(0.8, -3.8), z=1.55, hang=True))
shot("s_ame_gloat", ("cu", "ame", (1.4, -2.6), 1.35, 0.2, 0.15, 32, 0.1), light="curse", ame=ame("smugtalk", "point", p=AME_F, look=(1.4, -2.6)))
shot("s_ame_vs", ("cu", "ame", REI_OUT, 1.1, 0.0, 0.1, 40, 0.05), light="curse", ame=ame("smug", "cross", p=AME_F, look=REI_OUT))
shot("s_rei_phone", ("cu", "rei", AME_F, 1.1, -0.2, 0.0, 34, -0.25), props={"phone": "rei:give"}, rei=rei("coldtalk", "give", p=REI_OUT, look=AME_F))
shot("s_ame_shock2", ("cu", "ame", REI_OUT, 1.0, 0.1, 0.05, 38, 0.0), ame=ame("shocktalk", "cross", p=AME_F, look=REI_OUT))
shot("s_ame_cry", ("cu", "ame", REI_OUT, 0.95, -0.1, 0.0, 40, 0.0), ame=ame("crytalk", "cry", p=AME_F, look=REI_OUT))
shot("s_ame_soft", ("cu", "ame", REI_OUT, 1.0, 0.1, 0.05, 38, 0.0), ame=ame("soft", p=AME_F, look=REI_OUT))
shot("s_ame_teru_out", ("xyz", (1.45, -3.4, 1.4), (1.5, -6.3, 1.4), 30), light="night",
     ame=ame("soft", p=(1.5, -6.3), look=(1.45, -3.4)), teru=teru("smile", "dry", p=(1.66, -6.22), look=(1.45, -3.4), z=1.62))
shot("s_teru_wave", ("cu", "teru", (1.5, -3.5), 0.65, 0.0, 0.05, 34, 0.0), light="night",
     ame=ame("soft", p=(1.5, -6.3), look=(1.45, -3.4)), teru=teru("smiletalk", "dry", p=(1.5, -6.2), look=(1.5, -3.5), z=0.95))
shot("s_ame_later", ("cu", "ame", REI0, 1.15, 0.15, 0.0, 36, -0.15), props={"tray": (1.62, 2.4, 1.012), "coins": (1.62, 2.4, 1.03)}, ame=ame("soft"))
shot("s_teru_on_ame", ("xyz", (0.55, 0.15, 1.8), (1.65, 1.95, 1.7), 28), ame=ame("soft", look=(0.55, 0.15)),
     teru=teru("smiletalk", "dry", p=(1.78, 1.95), look=(0.55, 0.15), z=1.78))
shot("s_rei_eatin", ("xyz", (3.05, -2.95, 1.5), (2.3, -2.85, 1.38), 34), rei=rei("coldtalk", p=(2.3, -2.9), look=AME_EAT))
