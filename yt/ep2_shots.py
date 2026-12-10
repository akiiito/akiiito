"""
yt/ep2_shots.py ― 長編 第2話の止め絵（コマ）の中身。render_ep2.py（Blender）と make_ep.py（EP=2）が読む。
  書き方は ep1_shots.py と同じ。大入道は scale 1.68（頭が天井 2.8m にとどく）で、いつも少しかがむ（bow 16）。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
NY0 = (1.75, 1.75)              # 大入道（レジの前）
AMA0 = (0.75, 1.15)             # 天邪鬼（大入道を撮る位置）
REI_OUT = (2.55, 1.25)          # カウンターから出たレイ
SHIN_OUT = (2.75, 1.85)         # カウンターから出たシン
DOOR_IN = (1.5, -3.9)

def rei(face="cold", pose="idle", p=REI0, look=NY0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=NY0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def nyudo(face="base", pose="idle", p=NY0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def ama(face="base", pose="idle", p=AMA0, look=NY0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)

# ---------------------------------------------------------------- 冒頭
shot("s_hook_wide", ("xyz", (3.6, -0.7, 1.9), (1.3, 1.6, 1.75), 24),
     rei=rei(look=AMA0), shin=shin("shock", "flail", look=AMA0), nyudo=nyudo("cry", "hide", look=AMA0, bow=24), ama=ama("grintalk", "film"))
shot("s_nyudo_hide", ("cu", "nyudo", AMA0, 1.3, 0.2, -0.1, 34, -0.1),
     nyudo=nyudo("cry", "hide", look=AMA0, bow=24), ama=ama("grin", "film"))
shot("s_rei_cu_ama", ("cu", "rei", AMA0, 0.95, 0.1, -0.02, 42, -0.1),
     rei=rei(look=AMA0), shin=shin("shock", look=AMA0))
shot("s_ama_cu_film", ("cu", "ama", (1.6, 2.4), 0.95, -0.2, 0.05, 36, -0.05),
     ama=ama("angrytalk", "film", look=(1.6, 2.6)), rei=rei(look=AMA0))
# ---------------------------------------------------------------- 第1幕
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26),
     rei=rei(look=(1.6, 0)), shin=shin(look=REI0))
shot("s_shin_talk", ("cu", "shin", (1.4, 2.4), 1.0, -0.1, 0.0, 38, -0.1),
     rei=rei(look=(1.6, 0)), shin=shin("talk", look=(1.9, 2.4)))
shot("s_rei_side", ("cu", "rei", (1.0, 2.1), 1.1, 0.0, 0.05, 36, -0.12),
     rei=rei(look=(1.6, 0)), shin=shin("talk", look=REI0))
shot("s_door_big", ("xyz", (1.5, -1.2, 1.4), (1.5, -3.9, 2.0), 26),
     nyudo=nyudo("blink", p=(1.5, -3.9), look=(1.5, 0), bow=34))
shot("s_nyudo_bonk", ("xyz", (2.2, 2.4, 1.6), (1.55, 1.2, 2.4), 28),
     nyudo=nyudo("shock", p=(1.55, 1.2), look=(1.6, 3), bow=6))
shot("s_nyudo_bow", ("cu", "nyudo", REI0, 1.3, -0.15, -0.25, 32, -0.15),
     rei=rei(), nyudo=nyudo("blink", bow=34))
shot("s_shin_shock_up", ("cu", "shin", NY0, 0.9, 0.12, -0.12, 36, 0.1),
     rei=rei(), shin=shin("shock", "flail"), nyudo=nyudo())
shot("s_rei_bow2", ("xyz", (0.75, 2.6, 1.75), (1.55, 3.25, 1.15), 30),
     rei=rei("blink", bow=35), shin=shin("shock"), nyudo=nyudo())
shot("s_nyudo_cu", ("cu", "nyudo", REI0, 1.2, 0.15, -0.3, 34, 0.0),
     rei=rei(), shin=shin(), nyudo=nyudo("talk"))
shot("s_nyudo_sad", ("cu", "nyudo", (2.6, 2.6), 1.15, -0.1, -0.3, 34, 0.0),
     rei=rei(), shin=shin(), nyudo=nyudo("base", look=(2.0, 2.8)))
shot("s_shin_cu", ("cu", "shin", NY0, 0.95, -0.12, 0.0, 38, 0.05),
     rei=rei(), shin=shin("talk"), nyudo=nyudo())
shot("s_shin_moved", ("cu", "shin", NY0, 0.95, 0.1, 0.0, 38, 0.05),
     rei=rei(), shin=shin("blushsmile", "fist"), nyudo=nyudo())
shot("s_pudding_hand", ("cu", "nyudo", REI0, 0.75, 0.1, -0.55, 40, -2.1),
     props={"pud": "nyudo:hold", "spoon": None}, rei=rei(), nyudo=nyudo("shy", "hold", bow=24))
shot("s_nyudo_shy", ("cu", "nyudo", REI0, 1.25, -0.2, -0.3, 34, -0.2),
     props={"pud": "nyudo:hold"}, rei=rei(), shin=shin(), nyudo=nyudo("shy", "hold", bow=20))
shot("s_rei_cu", ("cu", "rei", NY0, 0.95, 0.1, -0.02, 42, -0.1),
     rei=rei(), shin=shin(), nyudo=nyudo())
# ---------------------------------------------------------------- 第2幕：配信者、来店
shot("s_door_ama", ("xyz", (1.45, -2.2, 1.55), (1.5, -5.0, 1.3), 30), light="dark",
     ama=ama("grin", "film", p=(1.5, -4.9), look=(1.5, 2.0)))
shot("s_ama_enter", ("cu", "ama", (1.6, 2.0), 1.4, 0.25, 0.0, 32, -0.2),
     ama=ama("grintalk", "film", p=(1.4, -1.8), look=(1.6, 2.0)), nyudo=nyudo())
shot("s_shin_shock2", ("cu", "shin", (1.5, -1.0), 0.95, 0.12, 0.0, 38, -0.08),
     rei=rei(look=(1.5, -1)), shin=shin("shock", "flail", look=(1.5, -1.0)), nyudo=nyudo())
shot("s_ama_full", ("xyz", (2.4, 1.2, 1.35), (1.2, -0.6, 1.0), 30),
     ama=ama("grin", "film", p=(1.2, -0.6), look=(1.6, 2.0)), nyudo=nyudo())
shot("s_ama_film_nyudo", ("xyz", (0.0, 0.1, 1.6), (1.6, 1.9, 2.0), 24),
     ama=ama("grintalk", "film", p=(0.7, 0.85), look=NY0), nyudo=nyudo("shock", "hide", look=(0.7, 0.85), bow=24), rei=rei(look=(0.7, 0.85)))
shot("s_ama_vs", ("cu", "ama", (1.6, 2.6), 0.9, 0.0, 0.0, 44, -0.06), light="dim",
     ama=ama("grin", "film", look=(1.6, 2.6)))
shot("s_rei_vs", ("cu", "rei", AMA0, 0.9, 0.0, -0.02, 44, -0.08),
     rei=rei(look=AMA0))
shot("s_ama_grin", ("cu", "ama", REI0, 0.9, 0.12, 0.02, 40, -0.05),
     ama=ama("grintalk", "point", look=REI0), rei=rei(look=AMA0))
shot("s_ama_shock", ("cu", "ama", REI0, 0.85, -0.1, 0.0, 42, -0.05),
     ama=ama("shocktalk", "idle", look=REI0, phone=True))
shot("s_ama_angry", ("cu", "ama", REI0, 0.95, 0.15, 0.05, 38, -0.05), light="dim",
     ama=ama("angrytalk", "point", look=REI0))
shot("s_ama_film_rei", ("xyz", (0.1, 1.6, 1.65), (1.6, 3.1, 1.4), 30),
     ama=ama("grintalk", "film", p=(0.75, 1.3), look=REI0), rei=rei(look=(0.75, 1.3)), shin=shin("shock", look=(0.75, 1.3)), nyudo=nyudo("base", p=(2.4, 1.5), look=(0.75, 1.3)))
shot("s_rei_cu_film", ("cu", "rei", (0.75, 1.3), 0.9, -0.1, -0.02, 42, -0.1),
     rei=rei(look=(0.75, 1.3)))
shot("s_ama_phone", ("cu", "ama", (1.4, 0.4), 0.85, 0.1, 0.05, 40, -0.1),
     ama=ama("talk", "phone", look=REI0))
shot("s_ama_shock_phone", ("cu", "ama", (1.4, 0.4), 0.8, -0.1, 0.05, 42, -0.08),
     ama=ama("shocktalk", "phone", look=REI0))
# ---------------------------------------------------------------- ROUND 3
shot("s_ama_point_nyudo", ("cu", "ama", (1.75, 0.6), 1.0, -0.2, 0.05, 36, -0.05), light="dim",
     ama=ama("grintalk", "point", look=NY0), nyudo=nyudo("shock", look=AMA0))
shot("s_ama_push", ("xyz", (2.9, 0.4, 1.7), (1.35, 1.6, 1.5), 28), light="dim",
     ama=ama("angry", "push", p=(1.2, 1.45), look=NY0), nyudo=nyudo("shock", "hold", look=(1.2, 1.45), bow=24), rei=rei(look=(1.2, 1.45)),
     props={"pud": (1.55, 1.55, 0.7, 60)})
shot("s_pudding_fall", ("xyz", (1.9, 1.15, 0.55), (1.6, 1.6, 0.0), 40), light="dim",
     props={"squash": (1.6, 1.6, 0.005)}, nyudo=nyudo("cry", "pick", z=-0.5, bow=30, look=(1.6, 1.5)))
shot("s_nyudo_kneel", ("cu", "nyudo", (2.6, 0.9), 1.2, 0.2, -0.1, 34, -0.2), light="dim",
     props={"squash": (1.6, 1.6, 0.005)}, nyudo=nyudo("cry", "pick", z=-0.75, bow=30, look=(1.6, 1.4)))
shot("s_nyudo_cry", ("xyz", (2.9, 0.9, 1.4), (1.8, 1.75, 1.2), 30), light="dim",
     props={"squash": (1.6, 1.6, 0.005)}, nyudo=nyudo("cry", "hide", z=-0.75, bow=50, look=(1.6, 1.4)))
shot("s_ama_gloat", ("cu", "ama", (1.75, 0.6), 0.9, 0.2, 0.08, 36, -0.04), light="curse",
     ama=ama("grintalk", "film", look=NY0))
shot("s_shin_angry", ("cu", "shin", AMA0, 0.95, 0.1, 0.0, 38, 0.0), light="dim",
     shin=shin("shock", "flail", p=SHIN_OUT, look=AMA0))
shot("s_ama_shove_shin", ("xyz", (1.3, 0.1, 1.55), (1.95, 1.6, 1.3), 30), light="dim",
     ama=ama("angrytalk", "push", p=(1.75, 1.25), look=SHIN_OUT), shin=shin("shock", "flail", p=(2.2, 1.65), look=(1.75, 1.25)))
shot("s_shin_down", ("cu", "shin", (1.6, 1.0), 0.9, 0.1, 0.1, 36, -0.1), light="dim",
     shin=shin("sad", p=(2.3, 1.7), z=-0.45, bow=10, look=(1.6, 1.0)))
shot("s_rei_eyes", ("cu", "rei", AMA0, 0.42, 0.0, 0.03, 60, 0.15), light="dim",
     rei=rei(look=AMA0))
# ---------------------------------------------------------------- FINAL
shot("s_rei_out", ("xyz", (0.3, 0.35, 1.35), (3.0, 2.0, 1.0), 30), light="dim",
     rei=rei(p=(3.75, 2.15), look=AMA0), ama=ama("grin", "film", look=(3.75, 2.15)))
shot("s_rei_face_ama", ("xyz", (1.65, -0.35, 1.5), (1.65, 1.2, 1.35), 30),
     rei=rei(p=REI_OUT, look=AMA0), ama=ama("grin", "film", look=REI_OUT))
shot("s_rei_cu_out", ("cu", "rei", AMA0, 0.9, -0.12, -0.02, 42, -0.1),
     rei=rei(p=REI_OUT, look=AMA0))
shot("s_rei_manual", ("cu", "rei", AMA0, 1.0, 0.15, 0.0, 38, -0.2),
     rei=rei(pose="manual", p=REI_OUT, look=AMA0), props={"manual": "rei:book"})
shot("s_cam_dome", ("xyz", (1.2, 1.2, 2.05), (0.9, 2.2, 2.7), 40))
shot("s_ama_pale", ("cu", "ama", REI_OUT, 0.85, 0.12, 0.0, 40, -0.06), light="curse",
     ama=ama("shocktalk", "panic", look=REI_OUT))
shot("s_rei_eyes_red", ("cu", "rei", AMA0, 0.42, 0.0, 0.03, 60, 0.15), light="curse",
     rei=rei(p=REI_OUT, look=AMA0))
shot("s_shin_cheer", ("cu", "shin", REI_OUT, 0.95, 0.1, 0.0, 38, -0.12),
     shin=shin("blushsmile", "fist", p=SHIN_OUT, look=REI_OUT))
shot("s_ama_run", ("xyz", (1.6, 1.2, 1.5), (1.5, -3.0, 1.2), 30),
     ama=ama("crytalk", "panic", p=(1.45, -1.8), look=(1.5, -5)))
shot("s_shin_end", ("cu", "shin", REI_OUT, 1.0, -0.15, 0.0, 38, -0.1),
     rei=rei(p=REI_OUT, look=(1.5, -1)), shin=shin("talk", p=SHIN_OUT, look=REI_OUT))
shot("s_rei_end", ("cu", "rei", SHIN_OUT, 1.05, 0.1, 0.0, 38, -0.1),
     rei=rei(p=REI_OUT, look=SHIN_OUT), shin=shin(p=SHIN_OUT, look=REI_OUT))
# ---------------------------------------------------------------- 余韻
shot("s_rei_give_pudding", ("xyz", (3.0, 0.7, 1.45), (2.0, 1.6, 1.0), 30),
     rei=rei("coldtalk", "give", p=(2.4, 1.25), look=(1.6, 1.6)), nyudo=nyudo("cry", "pick", z=-0.75, bow=10, look=(2.4, 1.25)),
     props={"pud": "rei:R"})
shot("s_nyudo_eat", ("cu", "nyudo", (2.4, 1.0), 1.1, 0.1, -0.1, 34, -0.15),
     nyudo=nyudo("eat", "hold", z=-0.75, bow=8, look=(2.4, 1.25)), props={"pud": "nyudo:hold"})
shot("s_tube_flicker", ("xyz", (1.9, 0.7, 1.6), (1.4, 2.4, 2.8), 30))
shot("s_nyudo_reach", ("xyz", (2.9, -0.2, 1.1), (1.5, 2.0, 2.2), 26),
     nyudo=nyudo("base", "reach", p=(1.5, 2.0), look=(1.5, 3.0), bow=0), rei=rei(p=REI_OUT, look=(1.5, 2.0)), shin=shin("shock", p=SHIN_OUT, look=(1.5, 2.0)))
shot("s_store_bright", ("xyz", (-0.4, -1.2, 2.2), (1.9, 2.2, 1.4), 26),
     nyudo=nyudo("smiletalk", "reach", p=(1.5, 2.0), look=(1.5, 3.0), bow=0), rei=rei(p=REI_OUT, look=(1.5, 2.0)), shin=shin("blushsmile", p=SHIN_OUT, look=(1.5, 2.0)))
shot("s_rei_soft", ("cu", "rei", (1.6, 1.8), 0.95, 0.1, 0.05, 40, -0.12),
     rei=rei(p=REI_OUT, look=(1.5, 2.0)))
shot("s_door_empty", ("xyz", (1.45, -2.2, 1.55), (1.5, -5.0, 1.3), 30))
shot("s_ama_notice", ("xyz", (1.45, -2.2, 1.55), (1.5, -5.0, 1.3), 30))
shot("s_nyudo_wave", ("xyz", (1.5, -1.1, 1.4), (1.5, -3.6, 1.9), 34),
     nyudo=nyudo("smiletalk", "wave", p=(1.5, -3.6), look=(1.5, 0), bow=30))
shot("s_rei_tag_pre", ("cu", "rei", (1.5, -1.0), 1.0, 0.1, 0.0, 40, -0.1),
     rei=rei(p=REI0, look=(1.5, -2)), shin=shin(look=REI0))
shot("s_shin_end2", ("cu", "shin", (1.6, 1.5), 1.0, -0.12, 0.0, 38, -0.1),
     rei=rei(p=REI0, look=(1.5, -2)), shin=shin("talk", look=REI0))
shot("s_ama_return", ("cu", "ama", (1.75, 1.0), 0.95, -0.1, 0.0, 38, -0.2),
     ama=ama("blink", "phone", p=(1.0, 1.4), look=NY0, phone=False), nyudo=nyudo("shy", p=NY0, look=(1.0, 1.4)), props={"pud": "ama:R"})
shot("s_rei_tag", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08),
     rei=rei(p=REI0, look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.6), (1.5, -6.0, 1.4), 30), light="night",
     tall=dict(p=(1.5, -6.1), look=(1.5, 0), scale=1.0))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
