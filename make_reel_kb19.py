"""
make_reel_kb19.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第19話「店内での通話は、ご遠慮ください」（メリーさん）
  1) --voice で声（kb19_voice.npy / kb19_lines.json）
  2) create_kb19.py → post_kb6.py --src frames_KB19 --dst frames_KB19_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep19.mp4（--ui なら音と字幕だけ）
  型：H 都市伝説の再解釈（メリーさんの電話を、店内通話のマナーで受け止める）。制作シートは kb_eps/ep19.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB19 as LINES0
from kb19_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "mary": (1878365379, 1878365379, 0.0, 1.1, 1.0),        # メリーさん：コハク（ねむたい）＝ささやくような人形の声
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "mary": (0, 0, 1.15, 0.1)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("メリー", "めりー"), ("駅", "えき"), ("お店", "おみせ"), ("前", "まえ"), ("後ろ", "うしろ"), ("お客様", "おきゃくさま"), ("店内", "てんない"),
             ("通話", "つうわ"), ("ご遠慮", "ごえんりょ"), ("充電", "じゅうでん"), ("切れ", "きれ"), ("電話", "でんわ"), ("1980円", "せんきゅうひゃくはちじゅうえん"),
             ("今", "いま")]
VOICE_NPY = os.path.join(HERE, "kb19_voice.npy"); LINES_JSON = os.path.join(HERE, "kb19_lines.json")
TEL_END = USHIRO - 0.1                                   # これより前のメリーさんの声は電話ごし

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: mary,{f},72,&H00FFD0E8,&H00FFD0E8,&H00602040,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：メリーさん（HP＝スマホの電池）× レイ
KO = BATT + 2.4                                              # お買い上げで K.O.
FIGHT = DENWA + 0.25                                         # ROUND 1 / FIGHT
HUD_END = TAG - 0.6                                          # 決め台詞の前に、戦いの画面を下げる
def hp_mary(t):
    h = 100.0
    if t >= TSUWA + 0.6: h = 100 - 60 * min(1.0, (t - TSUWA - 0.6) / 0.5)          # 接客技①：店内での通話は〜
    if t >= JUDEN + 0.4: h = 40 - 39 * min(1.0, (t - JUDEN - 0.4) / 0.6)           # 正体は電池：残り1%
    if t >= KO - 0.3: h = 1 - 1 * min(1.0, (t - KO + 0.3) / 0.3)                   # 接客技②：お買い上げ
    if t >= MATA + 0.2: h = 12 * min(1.0, (t - MATA - 0.2) / 1.2)                  # 充電中（スマホの12%）
    return h
def hp_rei(t):
    h = 100.0
    if t >= MAE + 0.5: h = 100 - 15 * min(1.0, (t - MAE - 0.5) / 0.3)              # 敵の技：接近
    if t >= USHIRO + 0.3: h = 85 - 50 * min(1.0, (t - USHIRO - 0.3) / 0.4)         # 敵の必殺技：背後
    return h

def build_ui(path, after=-1.0, battle_only=False):
    ev = []; B_ = [False]
    def E(t0, t1, style, text, layer=5):
        if battle_only and not B_[0]: return
        if t1 > t0 and t0 >= after - 1e-6: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    def para(x0, y0, x1, y1, k=14): return "m %d %d l %d %d l %d %d l %d %d" % (x0 + k, y0, x1 + k, y0, x1, y1, x0, y1)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    T = lambda x, y, fs, col, txt, t0, t1, layer=13, ex="", bord=5, oc="&H000000&": E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), layer)
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    def NOTE(x, y, txt, t0, t1, fs=40):
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def move(t0, t1, small, name, col):
        S(t0, t1, para(0, 300, 620, 410, 30), "&H000000&", "&H40&", 12, r"\move(-620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs%d\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(640 / max(1, len(name)))), col, name), 13)
    # ---- 冒頭の大見出し
    H1 = DENWA + 0.2
    S(0.0, H1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 56, "&HFFFFFF&", "深夜2時、", 0.0, H1, 11, "", 5)
    T(360, 200, 58, "&HF080FF&", "店の電話が鳴った", 0.0, H1, 11, "", 6, "&H400040&")
    SFXT(560, 420, 90, "&H30E0FF&", "プルルル", 0.0, 0.5, 8)
    NOTE(360, 1200, "※メリーさんまで：約2km（駅）", MERRY1 + 0.6, MERA - 0.05, 34)
    NOTE(360, 1200, "※深夜の電話も、マニュアルどおり", DENWA + 0.4, MAE - 0.05, 34)
    SFXT(560, 420, 90, "&H30E0FF&", "プルルル", MAE - 0.6, 0.5, 8)
    NOTE(360, 1200, "※メリーさんまで：30m（店の前）", MAE + 0.5, DOOR - 0.05, 34)
    SFXT(360, 600, 120, "&HFFFFFF&", "ウィーン", DOOR, 0.8, -6)
    NOTE(360, 1200, "※だれも、いません", DOOR + 0.6, USHIRO - 0.05, 38)
    SFXT(360, 330, 150, "&H3030FF&", "ゾクッ", USHIRO + 0.05, 0.7, -8)
    NOTE(360, 1200, "※メリーさんまで：0m", USHIRO + 0.6, OKYAKU - 0.05, 38)
    move(TSUWA, JUDEN + 0.2, "接客技①", "店内での通話は、ご遠慮ください", "&HFFC060&")
    NOTE(360, 1200, "※電池、残り1%", JUDEN + 0.5, BATT - 0.05, 38)
    NOTE(360, 1200, "※当店で販売中（税込）", BATT + 0.5, MATA - 0.05, 36)
    NOTE(360, 1200, "※電話番号、登録されました", MATA + 0.4, SHINAI - 0.05, 36)
    # ---- 接客バトル（ここから下の battle 区間は、戦いの画面）
    B_[0] = True
    def bar(name, x0, x1, y0, y1, hpf, t0, t1, col, right=False):
        t = t0; step = 1 / 24
        while t < t1:
            u = t + step; hk = max(0.0, hpf(t)); low = hk <= 30
            S(t, u, para(x0 - 4, y0 - 4, x1 + 4, y1 + 4), "&H101010&", "&H20&", 11)
            w = (x1 - x0) * hk / 100
            S(t, u, para(x1 - w, y0, x1, y1) if right else para(x0, y0, x0 + w, y1), ("&H3030F0&" if low and int(t * 6) % 2 else "&H2020C0&") if low else col, "&H00&", 12)
            t = u
    bar("", 210, 700, 70, 102, hp_mary, FIGHT, HUD_END, "&H30E070&")
    T(112, 86, 26, "&HFFD0F0&", "メリーさん", FIGHT, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "HP＝スマホの電池", FIGHT, HUD_END, 13, "", 2)
    bar("", 210, 560, 150, 172, hp_rei, FIGHT, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", FIGHT, HUD_END, 13, "", 3)
    # ROUND 1 → FIGHT
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT, FIGHT + 0.6, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT + 0.6, FIGHT + 1.4, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    # 敵の技（右から出る・ピンク）
    def emove(t0, t1, small, name):
        S(t0, t1, para(100, 470, 720, 580, 30), "&H300030&", "&H30&", 12, r"\move(620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an6\move(1020,495,690,495,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an6\move(1020,545,690,545,0,120)\fs%d\c&HF080FF&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(560 / max(1, len(name)))), name), 13)
    def flash(t0, col="&HFFFFFF&"):
        S(t0, t0 + 0.25, rect(0, 0, 720, 1280), col, "&H60&", 19, r"\fad(0,220)")
    def dmg(x, y, txt, t0, col="&H3030FF&"):
        T(x, y, 54, col, txt, t0, t0 + 0.8, 18, r"\move(%d,%d,%d,%d,0,800)\t(500,800,\alpha&HFF&)" % (x, y, x, y - 60), 5)
    emove(MAE + 0.3, DOOR - 0.1, "メリーさんの技", "接近：店の前にいるの")
    flash(MAE + 0.5); dmg(600, 200, "-15", MAE + 0.5)
    emove(USHIRO + 0.1, OKYAKU - 0.1, "メリーさんの必殺技", "背後：あなたの後ろにいるの")
    flash(USHIRO + 0.3, "&H4040FF&"); dmg(600, 200, "-50", USHIRO + 0.3)
    T(360, 700, 96, "&H30E0FF&", "COUNTER", OKYAKU + 0.1, OKYAKU + 0.9, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    flash(TSUWA + 0.6); dmg(560, 130, "-60", TSUWA + 0.6, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "1 HIT", TSUWA + 0.6, JUDEN, 17, pop + r"\i1", 5)
    T(600, 260, 44, "&H30E0FF&", "2 HIT", JUDEN + 0.4, BATT, 17, pop + r"\i1", 5)
    dmg(560, 130, "-39", JUDEN + 0.4, "&H30E0FF&")
    move(BATT + 0.2, KO - 0.05, "接客技②", "モバイルバッテリー、1980円", "&HFFC060&")
    T(600, 260, 44, "&H30E0FF&", "3 HIT", KO - 0.3, KO + 1.0, 17, pop + r"\i1", 5)
    flash(KO - 0.3)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    T(360, 790, 48, "&HFFFFFF&", "お買い上げ、ありがとうございます", KO + 0.15, KO + 1.0, 18, r"\fad(80,200)", 5)
    T(560, 125 + 85, 40, "&H60FF60&", "充電中…", MATA + 0.2, SHINAI, 17, r"\fad(100,100)", 4)
    T(360, 700, 72, "&HF080FF&", "CONTINUE?", MATA + 1.0, SHINAI, 17, pop + r"\i1", 6, "&H400040&")
    B_[0] = False
    # ---- 最後の着信（次回の引き）
    S(RING2, END, rect(110, 250, 610, 410), "&H202020&", "&H10&", 14, pop)
    T(360, 290, 30, "&HC0C0C0&", "着信", RING2, END, 15, pop, 0)
    T(360, 355, 62, "&H6060FF&", "きさらぎ駅", RING2, END, 15, pop, 3)
    SFXT(560, 470, 80, "&H30E0FF&", "プルルル", RING2, 0.5, 8)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1165, 32, "&H30E0FF&", "次の電話は、きさらぎ駅から", RING2 + 0.3, END, 16, r"\fad(200,0)", 3)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, ko_bell, door_chime, tick, beep = K11.tone, K11.sweep, K11.bigthud, K11.ko_bell, K11.door_chime, K11.tick, K11.beep

def bgm():
    beat = 60 / 84; t = 0.2; k = 0                                   # 冒頭：社長室の重い低音
    while t < TURN:
        add(B.piano(B.nf(["C2", "C2", "D#2", "D2"][k % 4]), 0.5, 0.5), t, 0.08)
        if k % 4 == 0: add(B.pad([B.nf("C2"), B.nf("F#2"), B.nf("C3")], beat * 4, 400), t, 0.08)
        t += beat; k += 1
    beat = 60 / 104; t = TENCHO + 0.2; k = 0                          # 店長の事情：とぼけた電子音
    lead = ["E5", "D5", "C5", "D5", "E5", "G5", "E5", "D5"]
    while t < OKOTOBA - 0.1:
        add(B.chip(B.nf(["C3", "A2", "F2", "G2"][(k // 4) % 4]), 0.2, 0.45), t, 0.07)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.16, 0.22), t, 0.045)
        t += beat; k += 1
    beat = 60 / 120; t = OKOTOBA; k = 0                               # お言葉ですが：緊張
    while t < KINSHI - 0.1:
        add(R.lp(R.kick(90, 45, 0.2, 0.06), 1000), t, 0.14)
        t += beat; k += 1
    beat = 60 / 76; t = HITODE; k = 0                                 # 人手なら、もういます〜：あたたかいピアノ
    prog = [["F2", "A3", "C4", "E4"], ["G2", "B3", "D4", "G4"], ["E2", "G3", "B3", "E4"], ["A2", "C4", "E4", "A4"]]
    while t < TAG - 0.4:
        ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch[:3]], beat * 4, 500), t, 0.07)
        add(B.piano(B.nf(ch[1 + k % 3]), 0.5, 0.5), t, 0.06)
        t += beat; k += 1

def build_sfx():
    bgm()
    add(K.whoosh(0.3), HONSHA, 0.3)
    add(K.whoosh(0.5), TURN, 0.45); add(bigthud(), TURN + 0.5, 0.45)
    add(K.whoosh(0.3), NAZE, 0.3)
    add(K11.plop(400), BAITO + 0.4, 0.35)
    add(K.whoosh(0.3), OKOTOBA + 0.2, 0.3)
    add(K.whoosh(0.3), KINSHI, 0.4); add(K.hit(1.8), KINSHI + 0.6, 0.5)
    add(K11.plop(300), JIBUN + 0.2, 0.35)
    for k in range(3): add(K11.plop(600 + 150 * k), HITODE + 0.5 + 0.4 * k, 0.3)

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, pinpon = K11.tone, K11.sweep, K11.bigthud, K11.pinpon

def ring(sec=1.2):
    """日本の電話の呼び出し音（プルルル）：2つの音を16Hzで切りかえる"""
    tt = R.tt(sec); sw = (np.sin(2 * np.pi * 16 * tt) > 0)
    y = np.where(sw, np.sin(2 * np.pi * 1300 * tt), np.sin(2 * np.pi * 1550 * tt)) * 0.35
    return y * np.minimum(1, np.minimum(tt / 0.01, (sec - tt) / 0.03))

def bgm():
    t = 0.0; k = 0                                                     # 冒頭〜後ろにいるの：低いうなり＋オルゴール（人形）
    mb = ["E5", "G5", "B5", "A5", "G5", "E5", "D#5", "E5"]
    while t < USHIRO - 0.2:
        if k % 8 == 0: add(B.pad([B.nf("E2"), B.nf("B2"), B.nf("F3")], 4.0, 350), t, 0.08)
        add(B.music_box(B.nf(mb[k % 8]) * (0.97 if t > MAE else 1.0), 1.2), t, 0.05)
        t += 0.6 if t < MAE else 0.45; k += 1
    beat = 60 / 104; t = TSUWA + 0.6; k = 0                            # 用件は充電：とぼけた電子音
    lead = ["C5", "E5", "G5", "E5", "F5", "D5", "B4", "D5"]
    while t < TAG - 1.3:
        add(B.chip(B.nf(["C3", "A2", "F2", "G2"][(k // 4) % 4]), 0.2, 0.45), t, 0.06)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.16, 0.22), t, 0.04)
        t += beat; k += 1
    add(B.chip(B.nf("C3"), 0.6, 0.45), t, 0.06); add(B.chip(B.nf("C5"), 0.5, 0.22), t, 0.04)   # 曲をとちゅうで切らず、ドで終わる

def build_sfx():
    bgm()
    for t0 in (0.0, MAE - 0.6):
        add(ring(0.5), t0, 0.5)
    add(K.whoosh(0.3), MERA, 0.3)
    add(pinpon(), DOOR, 0.55); add(K.whoosh(0.6), DOOR, 0.35)
    add(K.whoosh(0.3), DAREMO, 0.3)
    add(bigthud(), USHIRO, 0.6); add(K11.sweep(1800, 300, 0.6, 0.3), USHIRO, 0.25)
    add(K.whoosh(0.3), TSUWA, 0.4); add(K.hit(1.8), TSUWA + 0.6, 0.5)
    add(K11.plop(500), JUDEN + 0.4, 0.3)
    add(K11.beep(), BATT + 0.3, 0.3)
    add(K11.plop(700), MATA + 0.3, 0.3)
    # 接客バトルの音
    add(K.hit(1.2), FIGHT + 0.6, 0.45); add(K.whoosh(0.3), FIGHT + 0.5, 0.3)
    add(K.whoosh(0.3), MAE + 0.3, 0.3); add(K.hit(1.0), MAE + 0.5, 0.4)
    add(K.hit(1.6), USHIRO + 0.3, 0.45)
    add(K.whoosh(0.25), OKYAKU + 0.05, 0.35); add(K.hit(1.0), OKYAKU + 0.15, 0.35)
    add(K.hit(1.2), JUDEN + 0.4, 0.4)
    add(K.whoosh(0.3), BATT + 0.2, 0.35)
    add(K.hit(2.0), KO - 0.3, 0.55); add(bigthud(), KO, 0.5); add(K11.ko_bell(), KO, 0.35)
    for k in range(4): add(K11.plop(500 + 120 * k), MATA + 0.25 + 0.3 * k, 0.25)
    t = TSUWA + 0.6
    while t < KO - 0.3:                                                # 戦いのドラム（電子音の下に）
        add(R.lp(R.kick(110, 45, 0.25, 0.07), 1200), t, 0.22)
        t += 60 / 104 / 2 if t > BATT else 60 / 104

def telephone(voice):
    """TEL_END までのメリーさんの声を、電話ごしの音（帯域をしぼって少しひずませる）にする"""
    for st, en, _t, _s, _st, who in R.LINES:
        if who != "mary" or st >= TEL_END: continue
        a, b = R.n_(st - 0.05), min(len(voice), R.n_(en + 0.3))
        for ch in range(voice.shape[1]):
            seg = R.bp(voice[a:b, ch].copy(), 350, 3200)
            voice[a:b, ch] = np.tanh(seg * 2.2) / 2.2 * 1.6
    return voice

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = telephone(np.load(VOICE_NPY))
    last_end = max(l[1] for l in R.LINES)
    assert len(voice) >= R.n_(last_end + 0.1), "声のファイルが短い（%.2f秒 < 最後の台詞 %.2f秒）：--voice で作り直す" % (len(voice) / SR, last_end)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    add(ring(1.2), RING2, 0.5)                                 # 決め台詞のあとの着信（シリーズ共通の処理で消されないよう、後から足す）
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.8):] *= np.linspace(1, 0, R.n_(0.8))[:, None] ** 1.5           # 最後は0.8秒かけて小さくする（ブツ切りにしない）
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb19_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb19_ui.ass"); build_ui(ass)
    build_ui(os.path.join(HERE, "kb19_battle.ass"), battle_only=True)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep19.mp4")
    src = os.path.join(HERE, "frames_KB19_post" if os.path.isdir(os.path.join(HERE, "frames_KB19_post")) else "frames_KB19", "%04d.png")
    fc = "[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb19_ui.ass[v]"
    if os.environ.get("UI_RANGE"):   # その区間だけ描き直した（ほかは字幕入りの絵）
        a_, b_ = os.environ["UI_RANGE"].split("-")
        fc = "[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];[b]split[x][y];[x]ass=kb19_battle.ass[q];[y]ass=kb19_ui.ass[z];[q][z]overlay=enable='between(t,%s,%s)'[v]" % (a_, b_)
    elif os.environ.get("UI_FROM"):    # 前半が字幕入りの絵（作り直した後半だけに字幕をのせる）
        fc = "[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];[b]split[x][y];[y]ass=kb19_ui.ass[z];[x][z]overlay=enable='gte(t,%s)'[v]" % os.environ["UI_FROM"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.68:level=false,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)

def main():
    if "--voice" in sys.argv:
        R.build_voice()
        np.save(VOICE_NPY, R.MIX)
        json.dump([list(l) for l in R.LINES], open(LINES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", VOICE_NPY, LINES_JSON); return
    render_mp4()

if __name__ == "__main__":
    main()
