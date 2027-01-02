"""
yt/ep17_shots.py ― 長編 第17話の止め絵（コマ）の中身。render_ep17.py（Blender）と make_ep.py（EP=17）が読む。
  山姥（yama）：pose = idle／slam（両手をカウンターへ）／knife（右手で包丁をかかげる）／sharpen（ひざをついて研ぐ・z を下げる）／proud／cry／give。
  knife=True で手に包丁。顔の高さ 1.42（カウンター 1.01 より上）→ アップはカウンターの内側から。
  小物：knives（新聞紙の上の小さな包丁12本）・whet（砥石）・broken（割れた砥石）・wrap（新聞紙で包んだ包丁）・kpack（店の包丁１本）・plate（休憩中の札）・pot（七草がゆ）・letter・spark・stone。
"""
REI0, SHIN0 = (1.6, 3.25), (2.62, 3.3)
YA0 = (1.62, 1.72)               # 山姥（レイのレジの前）
SHIN_F = (2.45, 1.6)
KNV = (1.62, 2.34, 1.012)        # 包丁12本（カウンターの上）
FRONT = (1.6, 0.3)
DOOR = (1.5, -1.35)              # 入り口の内側（ひざをついて研ぐ所）

def rei(face="cold", pose="idle", p=REI0, look=YA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def shin(face="base", pose="idle", p=SHIN0, look=YA0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def kama(face="soft", pose="idle", p=(2.4, 1.6), look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def tsit(face="soft", **k): return dict(p=(2.15, 2.62), z=0.6, look=(2.15, 1.0), face=face, pose="sit", label=True, **k)
def ya(face="base", pose="idle", p=YA0, look=REI0, **k): return dict(p=p, look=look, face=face, pose=pose, **k)
def sune(face="blink", pose="curl", p=(1.5, -1.95), look=(1.6, -1.0), wet=False, **k): return dict(p=p, look=look, face=face, pose=pose, wet=wet, **k)

SHOTS = {}
def shot(name, cam, light="normal", props=None, **chars):
    SHOTS[name] = dict(cam=cam, light=light, props=props or {}, chars=chars)
K = {"knives": KNV}
YCU = lambda side=0.1, d=1.25: ("cu", "yama", REI0, d, side, 0.02, 34, -0.15)        # カウンターの内側から
KNEEL = dict(p=DOOR, look=(1.5, 0.3), z=-0.45)                                     # 入り口でひざをつく

# ---------------------------------------------------------------- 冒頭（0〜10秒：包丁12本をカウンターにドン）
shot("s_hook_slam", ("xyz", (2.3, 2.85, 1.58), (1.68, 2.0, 1.22), 28), light="dim", props=dict(K), yama=ya("angrytalk", "slam"), shin=shin("shock", "flail", p=SHIN_F))
shot("s_knives_top", ("xyz", (1.62, 1.82, 1.5), (1.62, 2.34, 1.02), 32), props=dict(K))
shot("s_store_wide", ("xyz", (-0.6, -1.4, 2.25), (1.9, 2.9, 1.2), 26), light="dim", props=dict(K), rei=rei(), shin=shin(p=SHIN_F), yama=ya("grin", "knife", knife=True), tsuku=tsit("shock"))
shot("s_shin_cu", ("cu", "shin", FRONT, 1.0, -0.12, 0.0, 36, -0.05), shin=shin("talk", p=SHIN_F, look=FRONT))
shot("s_shin_moved", ("cu", "shin", FRONT, 1.0, 0.1, 0.0, 36, -0.05), shin=shin("blushsmile", "fist", p=SHIN_F, look=FRONT))
shot("s_shin_shock", ("cu", "shin", FRONT, 1.0, 0.12, 0.0, 36, 0.0), shin=shin("shock", "flail", p=SHIN_F, look=FRONT))
shot("s_shin_sad", ("cu", "shin", FRONT, 1.0, 0.1, 0.0, 36, 0.0), light="dim", shin=shin("sad", p=SHIN_F, look=FRONT))
shot("s_shin_cheer", ("cu", "shin", FRONT, 1.0, 0.1, 0.0, 36, -0.1), shin=shin("blushsmile", "fist", p=SHIN_F, look=FRONT))
shot("s_rei_cu", ("cu", "rei", (1.6, 1.2), 0.95, 0.1, -0.02, 42, -0.1), rei=rei("coldtalk", look=(1.6, 1.2)))
shot("s_rei_cu_ya", ("cu", "rei", YA0, 0.95, -0.1, -0.02, 42, -0.1), rei=rei("coldtalk"))
shot("s_tsuku_sit", ("cu", "tsuku", (2.15, 1.0), 1.3, -0.1, 0.05, 38, -0.05), tsuku=tsit("softtalk"))
shot("s_tsuku_shock", ("cu", "tsuku", (2.15, 1.0), 1.3, 0.1, 0.05, 38, -0.05), tsuku=tsit("shocktalk"))
shot("s_sune_mat", ("xyz", (1.6, -0.9, 0.9), (1.5, -1.95, 0.1), 32), light="night", props={"mat": (1.5, -1.95, 0.0)}, sune=sune())
shot("s_sune_scared", ("xyz", (1.6, -0.9, 0.9), (1.5, -1.95, 0.1), 32), light="dim", props={"mat": (1.5, -1.95, 0.0)}, sune=sune("shock", "idle"))
# ---------------------------------------------------------------- 山姥
shot("s_yama_full", ("xyz", (2.35, 3.0, 1.6), (1.62, 1.72, 1.0), 26), light="dim", props=dict(K), yama=ya("grin", "knife", knife=True))
shot("s_yama_cu", YCU(0.1), yama=ya("talk"))
shot("s_yama_grin", ("cu", "yama", REI0, 1.55, -0.15, 0.1, 32, 0.15), light="dim", yama=ya("grintalk", "knife", knife=True))
shot("s_yama_angry", YCU(0.12), light="dim", yama=ya("angrytalk", "slam"))
shot("s_yama_shock", YCU(-0.1), yama=ya("shocktalk"))
shot("s_yama_cry", YCU(-0.1), yama=ya("crytalk", "cry"))
shot("s_yama_soft", YCU(0.1), yama=ya("softtalk"))
shot("s_yama_gloat", ("xyz", (1.55, 0.35, 1.25), (1.5, -1.2, 0.5), 28), light="curse", props={"stone": (1.5, -0.95, 0.0), "spark": (1.5, -0.95, 0.05)}, yama=ya("grintalk", "sharpen", knife=True, **KNEEL))
shot("s_yama_vs", ("cu", "yama", REI0, 1.55, 0.0, 0.1, 32, 0.15), light="curse", yama=ya("angry", "knife", knife=True))
shot("s_rei_vs", ("cu", "rei", YA0, 0.9, 0.0, -0.02, 44, -0.08), rei=rei())
shot("s_rei_eyes", ("cu", "rei", YA0, 0.42, 0.0, 0.03, 60, 0.15), light="dim", rei=rei())
# ---------------------------------------------------------------- ROUND 1・2
shot("s_counter_rub", ("xyz", (2.65, 1.45, 1.55), (1.7, 2.05, 1.15), 28), light="dim", props={"spark": (1.62, 2.22, 0.98)}, yama=ya("grintalk", "slam", knife=True))
shot("s_rei_wrap", ("cu", "rei", YA0, 1.2, -0.15, -0.05, 36, -0.35), props={"wrap": "rei:give"}, rei=rei("coldtalk", "give"))
shot("s_wrap_cu", ("xyz", (1.62, 1.95, 1.3), (1.62, 2.34, 1.02), 38), props={"wrap": (1.62, 2.34, 1.012, 90)})
shot("s_kpack", ("xyz", (1.75, 1.55, 1.38), (1.75, 2.7, 1.22), 32), props={"kpack": (2.0, 2.3, 1.012, 180)}, rei=rei("coldtalk", look=(1.62, 1.5)))
# ---------------------------------------------------------------- ROUND 3（入り口でひざをついて研ぐ）
shot("s_sharpen_door", ("xyz", (2.3, 0.4, 1.35), (1.5, -1.2, 0.5), 28), light="curse", props={"stone": (1.5, -0.95, 0.0), "spark": (1.5, -0.95, 0.05), "mat": (1.5, -1.95, 0.0)},
     yama=ya("grintalk", "sharpen", knife=True, **KNEEL))
shot("s_sharpen_cu", ("xyz", (1.75, -0.45, 0.5), (1.5, -0.95, 0.1), 34), light="curse", props={"stone": (1.5, -0.95, 0.0), "spark": (1.5, -0.95, 0.05)},
     yama=ya("grin", "sharpen", knife=True, **KNEEL))
shot("s_door_kama", ("xyz", (1.5, 0.6, 1.5), (1.55, -1.6, 1.2), 28), light="dim", kama=kama("shocktalk", "idle", p=(1.9, -1.9), look=(1.5, -0.95)),
     props={"stone": (1.5, -0.95, 0.0)}, yama=ya("grin", "sharpen", knife=True, **KNEEL))
shot("s_kama_cu", ("cu", "kama", REI0, 0.9, 0.12, -0.03, 38, 0.0), kama=kama("softtalk", "idle"))
shot("s_kama_shock", ("cu", "kama", REI0, 0.9, -0.12, -0.03, 38, 0.0), kama=kama("shocktalk", "idle"))
shot("s_kama_slash", ("cu", "kama", REI0, 1.1, 0.12, -0.03, 34, 0.0), kama=kama("softtalk", "slash"))
# ---------------------------------------------------------------- FINAL
shot("s_memory", ("xyz", (1.4, -2.6, 1.35), (1.5, -4.1, 0.9), 28), light="night", props={"broken": (1.5, -3.78, 0.0)},
     yama=ya("cry", "sharpen", p=(1.5, -4.2), look=(1.5, -2.5), z=-0.45))
shot("s_broken_cu", ("xyz", (1.62, 1.95, 1.3), (1.62, 2.34, 1.02), 40), props={"broken": (1.62, 2.34, 1.012)})
shot("s_plate", ("xyz", (1.62, 1.95, 1.3), (1.62, 2.42, 1.08), 38), props={"plate": (1.62, 2.42, 1.012)})
shot("s_rei_whet", ("cu", "rei", YA0, 1.2, -0.15, -0.05, 36, -0.35), props={"whet": "rei:give", "plate": (1.35, 2.42, 1.012)}, rei=rei("coldtalk", "give"))
shot("s_whet_cu", ("xyz", (1.9, 2.2, 1.35), (1.6, 2.75, 1.03), 34), props={"whet": (1.6, 2.75, 1.012)})
shot("s_pair_sharpen", ("xyz", (2.6, 0.9, 1.9), (1.62, 2.6, 1.15), 28), props={"whet": (1.6, 2.75, 1.012), "plate": (1.3, 2.42, 1.012), "knives": (2.0, 2.3, 1.012)},
     rei=rei("cold", "sharpen", look=(1.6, 1.5)), yama=ya("soft", "give", knife=True, p=(1.62, 1.9), look=(2.4, 2.6)))
shot("s_pair_warm", ("xyz", (2.75, 1.2, 1.55), (1.7, 2.6, 1.2), 26), props={"whet": (1.6, 2.75, 1.012), "plate": (1.3, 2.42, 1.012)},
     rei=rei("cold", "sharpen", look=(1.6, 1.5)), yama=ya("softtalk", "give", knife=True, p=(1.62, 1.9), look=(2.4, 2.6)))
shot("s_yama_kpack", YCU(0.1, 1.5), props={"kpack": (1.95, 2.25, 1.012)}, yama=ya("softtalk", "idle"))
# ---------------------------------------------------------------- 後日談（1月7日の朝）
shot("s_dawn_pot", ("xyz", (1.62, 1.85, 1.38), (1.62, 2.4, 1.05), 36), props={"pot": (1.62, 2.42, 1.012), "letter": (2.0, 2.35, 1.013)})
shot("s_letter_cu", ("xyz", (2.0, 2.05, 1.3), (2.0, 2.35, 1.013), 40), props={"letter": (2.0, 2.35, 1.013), "pot": (1.62, 2.42, 1.012)})
shot("s_yama_morning", ("xyz", (1.55, 0.2, 1.45), (1.5, -1.4, 1.2), 30), yama=ya("softtalk", "idle", p=(1.5, -1.4), look=(1.55, 0.2)))
shot("s_pair_end", ("xyz", (2.55, 2.95, 1.65), (1.85, 1.75, 1.25), 28), props={"pot": (1.62, 2.42, 1.012)}, rei=rei("cold", look=(1.7, 1.7)),
     yama=ya("soft", "idle"), shin=shin("blushsmile", "fist", p=(2.35, 1.2), look=(1.62, 1.72)))
shot("s_rei_tag2", ("cu", "rei", (1.6, 1.5), 1.0, -0.1, -0.03, 42, -0.08), rei=rei(look=(1.6, -1)), shin=shin(look=REI0))
# ---------------------------------------------------------------- 予告・エンド
shot("s_next_sil", ("xyz", (1.45, -2.4, 1.0), (1.5, -5.0, 0.7), 32), light="night", tall=dict(p=(1.5, -5.0), look=(1.5, 0)))
shot("s_endcard", ("xyz", (1.9, -0.6, 1.6), (2.0, 3.0, 1.25), 28),
     rei=rei("blink", p=(1.6, 3.25), look=(1.6, 0), bow=30), shin=shin("blink", p=(2.62, 3.3), look=(2.6, 0), bow=30))
