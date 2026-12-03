"""
make_reel_kb2.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第2話「犬の客」
  1) --voice で声（kb2_voice.npy / kb2_lines.json）
  2) create_kb2.py → post_kb2.py --src frames_KB2 --dst frames_KB2_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep2.mp4（--ui なら音と字幕だけ）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from kb_lines import KB2 as LINES0
from kb2_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),       # レイ（深夜バイトの先輩）：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),       # 新人くん：あわてる
    "jinmen": (1310138979, 1310138981, -0.05, 0.95, 1.1),   # 人面犬（疲れた中年男性の声）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "jinmen": (0, 0, 1.2, 0.15)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("半額", "はんがく"), ("袋", "ぶくろ"), ("何者", "なにもの"), ("時給", "じきゅう"), ("お客様", "おきゃくさま")]
VOICE_NPY = os.path.join(HERE, "kb2_voice.npy"); LINES_JSON = os.path.join(HERE, "kb2_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: jinmen,{f},74,&H00F040C0,&H00F040C0,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---------------------------------------------------------------- HP（格ゲー）
POM_H = [POMADE + 0.9 * k + 0.5 for k in range(3)]
CRASH_T = POM_H[2] + 0.22
HITS100 = [BARRAGE + 2.35 * k / 99 for k in range(100)]
def hp_jinmen(t):
    h = 100.0 - 15 * sum(1 for x in POM_H if t >= x) - (10 if t >= CRASH_T else 0)
    if t >= BARRAGE: h -= 37 * sum(1 for x in HITS100 if t >= x) / 100
    if t >= PUNCH: h = max(0.0, 8 - 8 * (t - PUNCH) / 0.2)
    return h
CUTX = 180   # レイのHPバーが切られる位置


def build_ui(path):
    ev = []
    def E(t0, t1, style, text, layer=5):
        if t1 > t0: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    def para(x0, y0, x1, y1, k=14): return "m %d %d l %d %d l %d %d l %d %d" % (x0 + k, y0, x1 + k, y0, x1, y1, x0, y1)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    big = r"\fscx190\fscy190\t(0,110,\fscx100\fscy100)"
    T = lambda x, y, fs, col, txt, t0, t1, layer=13, ex="", bord=5, oc="&H000000&": E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), layer)
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):     # マンガの擬音
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    # ---- マニュアル（ルール2）
    S(0.0, MASK, rect(40, 110, 680, 330), "&HF4F8FA&", "&H10&", 11, r"\fad(0,150)")
    S(0.0, MASK, rect(40, 110, 680, 165), "&H2A7A1E&", "&H00&", 12, r"\fad(0,150)")
    T(360, 138, 34, "&HFFFFFF&", "深夜勤務マニュアル", 0.0, MASK, 13, r"\fad(0,150)", 0)
    T(360, 200, 40, "&H303030&", "ルール2", 0.05, MASK, 13, pop + r"\fad(0,150)", 0)
    T(360, 262, 31, "&H2020D0&", "犬の客に、話しかけてはいけない", 0.25, MASK, 13, pop + r"\fad(0,150)", 0)
    T(580, 345, 64, "&H2020F0&", "違反", ANSWER + 0.5, MASK, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    T(600, 425, 34, "&H60FF60&", "AM 3:03", 0.0, MASK, 13, r"\fad(0,150)", 3, "&H002000&")
    # ---- 擬音（とんでも物理）
    SFXT(360, 900, 110, "&HFFFFFF&", "グリンッ", ANSWER - 0.15, 0.6, -6)
    SFXT(360, 330, 110, "&HFFFFFF&", "ムキムキッ！", MASK + 0.25, 0.8, 6)
    T(520, 560, 52, "&H30E0FF&", "巨大化", SNIP - 0.9, SNIP - 0.1, 16, pop + r"\frz6", 5)
    SFXT(360, 600, 170, "&H30F0FF&", "ドッカーン！！", SNIP, 0.9, -10, "&H0000A0&")
    T(360, 820, 52, "&HFFFFFF&", "屋根ごと", SNIP + 0.35, TSUKKOMI, 17, pop, 5)
    SFXT(380, 760, 140, "&H2040FF&", "ドゴォ！", SORRY + 0.3, 0.8, 8, "&HFFFFFF&")
    T(560, 980, 34, "&HFFFFFF&", "※土下座です", SORRY + 0.5, VS, 16, pop, 4)
    SFXT(360, 560, 120, "&HFF80FF&", "ギュオオオオ", DASH + 0.4, 1.6, -4, "&H600060&")
    for k, (txt, fs) in enumerate((("ドン！", 130), ("ドドン！", 150), ("ドガシャアア！", 150))):
        SFXT(300 + 60 * k, 620 - 40 * k, fs, "&H30D0FF&", txt, POM_H[k], 0.75, -8 + 8 * k, "&H0040A0&")
    SFXT(330, 720, 120, "&HFFFFFF&", "ガブッ！", UICUT + 0.05, 0.7, -20)
    SFXT(260, 790, 130, "&H80FFFF&", "ピタッ", CANDY + 0.3, 0.9, 0)
    SFXT(360, 640, 170, "&H30E0FF&", "ドゴォォン！！", PUNCH, 1.0, -6, "&H0000C0&")
    SFXT(360, 980, 120, "&HFFFFFF&", "ガッシャーン！", RETURN + 0.55, 0.9, 4)
    T(540, 1140, 36, "&HFFFFFF&", "※元通り", RETURN + 0.8, BACK, 16, pop, 4)
    # ---- キラーン☆
    S(STAR, STAR + 0.7, "m 360 300 l 372 360 l 430 372 l 372 384 l 360 444 l 348 384 l 290 372 l 348 360", "&HFFFFFF&", "&H00&", 17,
      r"\org(360,372)\fscx10\fscy10\t(0,150,\fscx100\fscy100\frz45)\t(450,700,\fscx10\fscy10)")
    SFXT(470, 500, 100, "&H40F0FF&", "キラーン☆", STAR + 0.05, 0.9, 10, "&H006060&")
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H2020B0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(500, 900, 58, "&HFFFFFF&", "異形　人面犬", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H101040&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.45, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 84, "&HFFFFFF&", "ROUND 2", FIGHT, FIGHT + 0.55, 15, big + r"\i1", 7)
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT + 0.5, FIGHT + 1.1, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP バー（レイのバーは UIカットで切れて落ちる）
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.5
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_jinmen(t)
        x0 = 24 if t < UICUT + 0.05 else CUTX
        S(t, t1, para(x0 - 4, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(x0, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    # 切れ端が回りながら落ちる
    S(UICUT + 0.05, UICUT + 1.6, para(20, 66, CUTX, 106), "&H30E070&", "&H00&", 13,
      r"\org(100,86)\t(0,1500,\frz-70)\move(0,0,-40,1400,0,1500)")
    T(150, 175, 34, "&HFFFFFF&", "※UIです", UICUT + 0.3, UICUT + 2.2, 14, pop, 4)
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(600, 130, 30, "&HFFFFFF&", "人面犬", FIGHT, END_HP, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    # ---- 技の名前
    def move(t0, t1, small, name, col, right=False):
        if not right:
            S(t0, t1, para(0, 300, 560, 410, 30), "&H000000&", "&H40&", 12, r"\move(-560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
        else:
            S(t0, t1, para(160, 300, 720, 410, 30), "&H000000&", "&H40&", 12, r"\move(560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an6\move(1000,325,690,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an6\move(1000,375,690,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    move(DASH, DASH + 1.8, "異形の技", "時速100キロ", "&H8040FF&", True)
    move(POMADE, POMADE + 2.4, "技①", "おすわり三唱", "&H30D0FF&")
    move(UICUT - 0.2, UICUT + 1.2, "異形の技", "UIかじり", "&H3030FF&", True)
    move(ODEN, ODEN + 2.4, "技②", "おでん・百連串", "&H40C0FF&")
    move(UPPER, UPPER + 1.6, "必殺", "レジ・アッパー", "&HFFFFFF&")
    # ---- 巻きぞえ注意：DANGER（UIカット後）
    S(UICUT + 0.1, ODEN, rect(0, 0, 720, 1280), "&H0000C0&", "&HC0&", 10, r"\fad(150,150)")
    # ---- コンボ（100HIT）
    for k in range(0, 100, 2):
        h = HITS100[k]; t1 = HITS100[k + 2] if k + 2 < 100 else h + 1.2
        n = k + 2
        E(h, t1, "count", r"{\an6\pos(690,560)\fs%d\c&H30E0FF&\3c&H000000&\bord6\i1%s}%d{\fs40}HIT" % (100 if n < 100 else 140, big if n % 10 == 0 or n == 100 else "", n), 15)
    T(470, 680, 60, "&HFFFFFF&", "※全部おでん", BARRAGE + 1.0, RUSH, 15, pop, 5)
    # ---- べっこう飴（説明札）
    S(CANDY + 0.6, WA, rect(380, 470, 690, 660), "&H40F0FF&", "&H00&", 13, r"\fad(80,150)" + pop)
    S(CANDY + 0.6, WA, rect(380, 470, 690, 515), "&H1060D0&", "&H00&", 14, r"\fad(80,150)")
    T(535, 492, 30, "&HFFFFFF&", "ほねっこ", CANDY + 0.6, WA, 15, r"\fad(80,150)", 0)
    T(535, 560, 58, "&H101010&", "¥150", CANDY + 0.6, WA, 15, r"\fad(80,150)", 0)
    T(535, 625, 28, "&H1010A0&", "人面犬の大好物", CANDY + 0.6, WA, 15, r"\fad(80,150)", 0)
    # ---- K.O.
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 760, 200, "&H2020F0&", "K.O.", KO + 0.05, STAR - 0.1, 17, big + r"\i1\fad(0,200)", 10, "&HFFFFFF&")
    # ---- レシート（修理代）
    R0 = REPAIR; R1 = RETURN
    S(R0, R1, rect(150, 110, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,450)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 160), ("ご来店ありがとうございます", 22, 205), ("3:13  レジ#2  担当 レイ", 22, 240),
            ("ほねっこ　　　×1　　¥150", 28, 300), ("おすわり　　　×3　　　¥0", 28, 342), ("屋根　修理", 28, 384), ("　　　　　¥3,000,000", 28, 422),
            ("――――――――――――", 24, 458), ("合計　¥3,000,150", 42, 505), ("お支払い　経費", 28, 560), ("ポイント　0pt", 22, 600)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,450)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    # ---- 次の客
    T(360, 300, 40, "&HFFFFFF&", "AM 3:33", CHIME, ENDCARD, 13, pop, 4, "&H000000&")
    # ---- エンドカード
    S(ENDCARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H60&", 15, r"\fad(400,0)")
    E(ENDCARD + 0.2, END, "count", r"{\an5\pos(360,175)\fs40\c&HFFFFFF&\3c&H000000&\bord4\fad(300,0)}深夜2時のコンビニ\N{\fs32\c&H60FF60&}―異形接客マニュアル―", 16)
    E(ENDCARD + 0.5, END, "count", r"{\an5\pos(360,300)\fs58\c&HFFFFFF&\3c&H000000&\bord5%s\fad(200,0)}次に来る客、決めて" % pop, 16)
    for k, (txt, col) in enumerate((("A　口裂け女", "&H3030B0&"), ("B　のっぺらぼう", "&HB07040&"), ("C　テケテケ", "&H309060&"))):
        y0_ = 420 + k * 150
        S(ENDCARD + 1.0 + 0.2 * k, END, rect(30, y0_, 690, y0_ + 120), col, "&H00&", 16, r"\fad(150,0)")
        E(ENDCARD + 1.0 + 0.2 * k, END, "count", r"{\an4\pos(150,%d)\fs48\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}%s" % (y0_ + 60, txt), 17)
    E(ENDCARD + 1.8, END, "count", r"{\an5\pos(360,920)\fs44\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで一番多い客が来店", 17)
    E(ENDCARD + 2.3, END, "count", r"{\an5\pos(360,1010)\fs32\c&HDDDDDD&\3c&H000000&\bord3\fad(200,0)}次回　ルール3", 17)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [ENDCARD])
        if who == "rei" and any(w in text for w in ("おすわり", "おでん", "アッパー")): continue   # 技の名前は大きく出す
        if st_ < ENDCARD: E(st_, min(en, nxt), who, r"{\an5\pos(360,1080)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- 効果音
def mx(*a):
    out = np.zeros(max(len(x) for x in a))
    for x in a: out[:len(x)] += x
    return out
def tone(f, sec, tau=None):
    tt = R.tt(sec); return np.sin(2 * np.pi * f * tt) * (np.exp(-tt / tau) if tau else np.minimum(1, (sec - tt) / 0.02))
def sweep(f0, f1, sec, amp_tau=None):
    tt = R.tt(sec); f = f0 * (f1 / f0) ** (tt / sec); y = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return y * (np.exp(-tt / amp_tau) if amp_tau else np.minimum(1, np.minimum(tt / 0.02, (sec - tt) / 0.05)))
def hum(sec):
    tt = R.tt(sec); return (np.sin(2 * np.pi * 120 * tt) * 0.6 + 0.3 * np.sin(2 * np.pi * 240 * tt) + 0.1 * R.hp(R.noise(sec), 3000)) * 0.5
def snip():
    """シャキーン＋チョキン"""
    a = R.bp(R.noise(0.5), 3000, 12000) * R.dec(0.5, 0.15) * 0.6
    b = mx(tone(3520, 0.9, 0.35), 0.6 * tone(5270, 0.9, 0.25), 0.4 * tone(2637, 0.9, 0.5))
    return mx(a, 0.5 * b)
def wind(sec):
    n = R.noise(sec); tt = R.tt(sec); return R.bp(n, 300, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.0 * tt)) * np.minimum(1, np.minimum(tt / 0.2, (sec - tt) / 0.3))
def rocket(sec=1.2): return mx(0.5 * sweep(200, 1600, sec), R.bp(R.noise(sec), 800, 6000) * np.linspace(1, 0.2, R.n_(sec)) * 0.6)
def whistle_down(sec=0.6): return sweep(2400, 500, sec) * 0.5
def twinkle():
    out = np.zeros(R.n_(1.2))
    for k, f in enumerate([2093, 2637, 3136, 4186]):
        c = tone(f, 0.6, 0.18); o = R.n_(0.07 * k); out[o:o + len(c)] += c[:len(out) - o]
    return out * 0.6
def scratch(): return R.bp(R.noise(0.35), 400, 3000) * np.abs(np.sin(2 * np.pi * 6 * R.tt(0.35))) * 0.9
def tong_click():
    return mx(R.bp(R.noise(0.04), 2500, 9000) * R.dec(0.04, 0.008), 0.4 * tone(3100, 0.05, 0.01))
def door_chime():
    return tone(1319, 0.5, 0.25) * 0.7, tone(1047, 0.9, 0.4) * 0.7
def ko_bell():
    return sum(np.sin(2 * np.pi * f * R.tt(2.0)) * np.exp(-R.tt(2.0) / 0.8) / (1 + k) for k, f in enumerate([880.0, 1320.0, 2210.0]))

def bgm():
    beat = 60 / 84; prog = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    add(hum(VS), 0.0, 0.04)
    add(B.pad([B.nf("C3"), B.nf("C#3"), B.nf("G3")], SNIP - KIREI, 600), KIREI, 0.14)        # 不協和（ホラー）
    # ② VS → 戦い：速いピコピコ（160）。べっこう飴でレコードが止まる
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 160; t = FIGHT; k = 0
    lead = ["A4", "C5", "E5", "A5", "G5", "E5", "D5", "E5", "F5", "E5", "D5", "C5", "B4", "C5", "D5", "E5"]
    prog = [("A2", ("A3", "C4", "E4")), ("F2", ("F3", "A3", "C4")), ("G2", ("G3", "B3", "D4")), ("E2", ("E3", "G#3", "B3"))]
    while t < KO - 0.05:
        if CANDY + 0.3 <= t < UPPER: t += beat; k += 1; continue
        lo, ch = prog[(k // 8) % 4]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo), 0.18, 0.5), t, 0.08)
        add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    # べっこう飴の間：オルゴール
    t = CANDY + 0.5; k = 0
    for n in ["E5", "G5", "C6", "B5", "G5", "E5", "D5", "G5", "C6", "E6", "D6", "C6"]:
        add(B.chip(B.nf(n), 0.35, 0.2), t, 0.05); t += 0.27
    # ③ 勝ち：ファンファーレ → ゆるいローファイ
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), STAR + j * 0.16, 0.08)
    beat = 60 / 84; t = REPAIR; k = 0
    prog = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    while t < END - 0.3:
        lo, ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.09)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.045)
        t += beat; k += 1
    B.lofi_drums(add, REPAIR, CHIME, 84, 0.7)

def build_sfx():
    bgm()
    a, b = door_chime(); add(a, 0.0, 0.45); add(b, 0.32, 0.45)
    add(K.hit(1.0), 0.05, 0.3)
    add(X.tinnitus(1.6, 5400), KIREI, 0.04); add(G6.buzzer(0.5), ANSWER + 0.5, 0.35); add(K.hit(1.2), ANSWER + 0.5, 0.5)
    # マスクがロケット → ハサミ巨大化 → チョッキン
    add(K.whoosh(0.25), ANSWER - 0.2, 0.5)
    add(G6.roar(1.4, 70.0, 2), MASK + 0.2, 0.6); add(K.hit(1.0), MASK + 0.25, 0.6); add(G6.glitch_snd(0.4, 3), MASK + 0.3, 0.35)
    for k in range(6): add(K.hit(0.6), MASK + 0.6 + k * 0.2, 0.3, 0.3 * (-1) ** k)
    add(sweep(80, 400, SNIP - MASK - 0.8) * 0.5, MASK + 0.6, 0.35)
    add(rocket(1.2), SNIP, 0.7); add(K.boom_big(2.4), SNIP + 0.05, 0.8); add(X.braam(2.2, 40.0), SNIP + 0.1, 0.5)
    add(K.crumble(1.4, 30), SNIP + 0.4, 0.6); add(wind(3.0), SNIP + 0.3, 0.25)
    add(K.boom_big(1.6), SNIP + 1.9, 0.4)
    # 土下座
    add(K.whoosh(0.2), SORRY + 0.1, 0.5); add(K.hit(1.8), SORRY + 0.3, 0.9); add(K.crumble(0.6, 10), SORRY + 0.35, 0.5)
    # VS
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.45, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.5, 0.9)
    # 竜巻ダッシュ
    add(wind(POMADE - DASH), DASH + 0.2, 0.9); add(K.crumble(1.4, 40), DASH + 0.4, 0.5)
    for k in range(10): add(K.whoosh(0.18), DASH + 0.4 + k * 0.18, 0.35, 0.6 * math.sin(k))
    # ポマード ×3
    for k, h in enumerate(POM_H):
        add(K.whoosh(0.3), h - 0.35, 0.5); add(K.hit(1.4 + 0.4 * k), h, 0.8 + 0.1 * k)
    add(K.boom_big(1.8), CRASH_T, 0.8); add(K.crumble(1.6, 40), CRASH_T, 0.8)
    for k in range(8): add(G6.wood(0.4), CRASH_T + 0.05 + k * 0.06, 0.4, 0.5 * (-1) ** k)
    add(K.whoosh(0.3), KIRAI, 0.5); add(K.hit(1.0), KIRAI + 0.6, 0.5)
    # UIカット
    add(G6.roar(0.5, 110.0, 2), UICUT - 0.2, 0.5); add(K.hit(1.6), UICUT, 0.9); add(G6.glitch_snd(0.5, 5), UICUT + 0.1, 0.6); add(whistle_down(0.9), UICUT + 0.2, 0.35)
    # おでん百連串
    add(K.whoosh(0.3), ODEN + 0.2, 0.5)
    for k, h in enumerate(HITS100):
        if k % 2 == 0: add(K.hit(0.7 + 0.004 * k), h, 0.3, 0.4 * math.sin(k * 1.7))
        if k % 3 == 0: add(tong_click(), h, 0.25, -0.4 * math.sin(k))
    add(K.hit(2.2), HITS100[-1], 0.9)
    # 突進 → べっこう飴（レコードが止まる）
    add(G6.roar(1.2, 90.0, 2), RUSH, 0.6); add(scratch(), CANDY + 0.25, 0.8); add(G6.sparkle(1.4), CANDY + 0.35, 0.5)
    add(G6.heart(), WA, 0.6)
    # レジ・アッパー → 星
    add(sweep(60, 200, PUNCH - UPPER) * 0.5, UPPER + 0.1, 0.4)
    add(K.boom_big(2.4), PUNCH, 1.0); add(K.hit(2.4), PUNCH, 0.9); add(rocket(1.2), PUNCH + 0.05, 0.6)
    add(ko_bell(), KO, 0.5); add(twinkle(), STAR, 0.7)
    # 店が空から戻る
    add(whistle_down(0.6), RETURN, 0.6); add(K.boom_big(2.4), RETURN + 0.55, 1.0); add(K.crumble(1.2, 30), RETURN + 0.6, 0.6)
    add(G6.beep(880, 0.1), RETURN + 0.62, 0.3)
    # 次の客
    a, b = door_chime(); add(a, CHIME, 0.55); add(b, CHIME + 0.32, 0.55); add(X.braam(2.4, 28.0), CHIME + 0.6, 0.45)
    add(K.hit(1.2), ENDCARD, 0.5)


def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(1.2):] *= np.linspace(1, 0, R.n_(1.2))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb2_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb2_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep2.mp4")
    em = []
    for nm, ch in (("a", "😷"), ("b", "😶"), ("c", "✋"), ("down", "👇")):
        pth = os.path.join(HERE, "kb2_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = ENDCARD + 1.0
    fc = ("[0:v]vignette=PI/6,ass=kb2_ui.ass[v0];"
          "[2:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];[5:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e4];"
          "[v0][e1]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v3];[v3][e4]overlay=x=870:y=1665:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.2, T0 + 0.4, T0 + 0.8, 3 * (420 + 60) // 2 - 50, T0, 3 * (570 + 60) // 2 - 50, T0 + 0.2, 3 * (720 + 60) // 2 - 50, T0 + 0.4, T0 + 0.8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_KB2_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2], "-loop", "1", "-i", em[3],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow", "-maxrate", "9M", "-bufsize", "18M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "jinmen"]
        _add = R.add
        def add_fx(sig, t, gain=1.0, pan=0.0):
            if any(abs(t - m) < 0.6 for m in mon_t): sig = G6.mon_fx(sig)
            return _add(sig, t, gain, pan)
        R.add = add_fx
        R.build_voice()
        R.add = _add
        np.save(VOICE_NPY, R.MIX)
        json.dump([list(l) for l in R.LINES], open(LINES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", VOICE_NPY, LINES_JSON); return
    render_mp4()

if __name__ == "__main__":
    main()
