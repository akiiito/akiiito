"""
make_reel_kb9.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第9話 出張編「凍るおでん」（雪女）＋秘密結社「百鬼夜行」
  1) --voice で声（kb9_voice.npy / kb9_lines.json）
  2) create_kb9.py → post_kb6.py --src frames_KB9 --dst frames_KB9_post（アニメ用の仕上げ：ブルーム＋輪郭のシャープ）で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep9.mp4（--ui なら音と字幕だけ）
  とんでも物理が起きるたびに「当店の物理法則」の札を出す（第9話は 其の六）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6  # noqa
from kb_lines import KB9 as LINES0
from kb9_timing import *
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "yuki": (345585728, 345585728, 0.02, 0.92, 0.9),       # 雪女（るな）：つめたく、すずしい
    "boss": (1310138979, 1310138979, -0.08, 0.85, 1.0),     # ボス（阿井田 茂 Heavy）：ひくく、おもい
    "tengu": (593129376, 593129376, -0.02, 1.0, 1.2),      # 幹部（蒼月ハヤテ）：いやみっぽく
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "yuki": (0, 0, 1.15, 0.2), "boss": (0, 0, 1.2, 0.35), "tengu": (0, 0, 1.15, 0.3)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("深夜", "しんや"), ("四天王", "してんのう"), ("最弱", "さいじゃく"), ("名刺", "めいし"), ("吹雪", "ふぶき"),
             ("店内", "てんない"), ("雪山", "ゆきやま"), ("雪女", "ゆきおんな"), ("熱々", "あつあつ"), ("温め", "あたため"), ("出張", "しゅっちょう"), ("2時", "ニジ")]
VOICE_NPY = os.path.join(HERE, "kb9_voice.npy"); LINES_JSON = os.path.join(HERE, "kb9_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: yuki,{f},70,&H00FFF0C8,&H00FFF0C8,&H00603010,&H00000000,-1,0,0,0,100,100,3,0,1,8,0,5,16,16,0,1\n"
    "Style: boss,{f},72,&H004848FF,&H004848FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: tengu,{f},68,&H00FFA0D8,&H00FFA0D8,&H00300020,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_yuki(t):
    h = 100.0
    if t >= CHIN: h -= 30 * min(1.0, (t - CHIN) / 0.4)                    # チン！ 氷がとける
    if t >= HISSATSU + 0.6: h = max(0.0, 70 - 70 * (t - HISSATSU - 0.6) / (KO - HISSATSU - 0.6))
    return h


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
    TL_ = lambda x, y, fs, col, txt, t0, t1, layer=13, ex="", bord=5, oc="&H000000&": E(t0, t1, "count", r"{\an4\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), layer)
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    def NOTE(x, y, txt, t0, t1, fs=40):
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def LAW(n, txt, t0, t1):
        y = 1215; fs = 40; w = int(fs * 0.95 * (len(txt) + 4)) + 40
        bounce = r"\fscx150\fscy60\t(0,80,\fscx85\fscy125)\t(80,170,\fscx105\fscy95)\t(170,240,\fscx100\fscy100)\fad(0,150)"
        S(t0, t1, rect(360 - w // 2, y - 64, 360 - w // 2 + 260, y - 30), "&H1818C0&", "&H00&", 15, r"\fad(0,150)")
        T(360 - w // 2 + 130, y - 47, 24, "&HFFFFFF&", "当店の物理法則", t0, t1, 16, r"\fad(0,150)", 0)
        S(t0, t1, rect(360 - w // 2, y - 30, 360 + w // 2, y + 34), "&HFFFFFF&", "&H00&", 15, r"\fad(0,150)")
        T(360, y + 2, fs, "&H1818C0&", "其の%s　{\\c&H101010&}%s" % (n, txt), t0, t1, 16, bounce, 0)
    # ---- 上の帯
    for a_, b_, sub in ((0.0, MAP, "（店内）"), (SNOW, VS, "（雪山）"), (KO + 1.4, ORG, "（雪山）")):
        S(a_, b_, rect(0, 0, 720, 56), "&H101010&", "&H40&", 10)
        E(a_, b_, "count", r"{\an4\pos(18,28)\fs30\c&HFFFFFF&\bord0}深夜2時のコンビニ{\c&H40C0FF&}　出張編{\c&HFFE0B0&}%s" % sub, 11)
    S(LAIR, END, rect(0, 0, 720, 56), "&H100020&", "&H20&", 10, r"\fad(200,0)")
    E(LAIR, END, "count", r"{\an4\pos(18,28)\fs30\c&H4848FF&\bord0\fad(200,0)}秘密結社　百鬼夜行{\c&HC0C0C0&}　―　アジト（場所不明）", 11)
    # ---- 事件
    S(0.0, MANUAL - 0.1, rect(30, 80, 690, 196), "&H101010&", "&H30&", 11, r"\fad(0,150)")
    S(0.0, MANUAL - 0.1, rect(30, 80, 170, 196), "&H2020D0&", "&H00&", 12, r"\fad(0,150)")
    T(100, 138, 50, "&HFFFFFF&", "事件", 0.0, MANUAL - 0.1, 13, r"\fad(0,150)", 0)
    TL_(190, 112, 30, "&HFFFFFF&", "深夜2時、店の中に吹雪", 0.0, MANUAL - 0.1, 13, r"\fad(0,150)", 0)
    TL_(190, 160, 40, "&HFFE0A0&", "おでんが、凍る", 0.0, MANUAL - 0.1, 13, pop + r"\fad(0,150)", 3)
    SFXT(470, 620, 110, "&HFFF0D0&", "カチコチ", 0.2, 0.7, -6, "&H603010&")
    for k in range(2): SFXT((220, 500)[k], (430, 880)[k], 90, "&HFFFFFF&", "ヒュオォ", 0.9 + 0.8 * k, 0.6, (6, -6)[k])
    NOTE(360, 1200, "※店内、氷点下", MANUAL + 0.4, CLUE1 - 0.05, 40)
    # ---- 手がかり
    CL = [(CLUE1 + 0.2, "① 凍った足あとが、外まで"), (CLUE2 + 0.3, "② 氷の名刺「四天王」")]
    S(CLUE1 + 0.2, MAP, rect(20, 76, 520, 128 + 46 * 2), "&H101010&", "&H50&", 11, r"\fad(80,120)")
    TL_(36, 100, 28, "&H40E0FF&", "手がかり", CLUE1 + 0.2, MAP, 13, r"\fad(80,120)", 2)
    for k, (t0, txt) in enumerate(CL):
        TL_(36, 146 + 46 * k, 32, "&HFFFFFF&", txt, t0, MAP, 13, r"\move(-300,%d,36,%d,0,150)\fad(0,120)" % (146 + 46 * k, 146 + 46 * k), 3)
        SFXT(600, 320, 90, "&H40E0FF&", "！", t0, 0.5, 8)
    SFXT(380, 420, 150, "&HFFFFFF&", "ガーン", CLUE3 + 0.35, 0.8, -6, "&H600000&")
    # ---- 地図ワイプ（コンビニ → 雪山）
    M0, M1 = MAP, SNOW + 0.1
    S(M0, M1, rect(0, 0, 720, 1280), "&H502818&", "&H00&", 14, r"\move(-720,0,0,0,0,160)")
    S(M0, M1, "m 360 200 l 560 520 l 160 520", "&HF0F0F0&", "&H00&", 15, r"\move(-720,0,0,0,0,160)")
    S(M0, M1, "m 470 300 l 640 560 l 300 560", "&HD8D8E8&", "&H00&", 15, r"\move(-720,0,0,0,0,160)")
    T(400, 610, 54, "&HFFFFFF&", "雪山", M0 + 0.15, M1, 16, pop, 5, "&H402010&")
    S(M0, M1, rect(230, 960, 490, 1060), "&H30A040&", "&H00&", 15, r"\move(-720,0,0,0,0,160)")
    T(360, 1010, 40, "&HFFFFFF&", "コンビニ", M0 + 0.15, M1, 16, "", 4, "&H103010&")
    for k in range(9):
        y_ = 940 - 36 * k; x_ = 360 + int(40 * math.sin(k * 0.9))
        S(M0 + 0.2 + 0.05 * k, M1, rect(x_ - 6, y_ - 6, x_ + 6, y_ + 6), "&H40E0FF&", "&H00&", 16)
    T(560, 820, 80, "&H2080F0&", "出張", M0 + 0.55, M1, 17, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)", 6, "&HFFFFFF&")
    SFXT(360, 720, 130, "&HFFFFFF&", "ビュオォォ", SNOW + 0.3, 0.9, -6, "&H603010&")
    NOTE(360, 1200, "※犯人：雪女（四天王）", YUKI + 0.9, VS, 40)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&HE0A060&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(470, 900, 58, "&HFFFFFF&", "四天王　雪女", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H603010&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.35, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.6, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.0
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_yuki(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(24, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&HFFE0A0&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(570, 130, 30, "&HFFFFFF&", "雪女", FIGHT, END_HP, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    def move(t0, t1, small, name, col, right=False):
        if not right:
            S(t0, t1, para(0, 300, 560, 410, 30), "&H000000&", "&H40&", 12, r"\move(-560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
        else:
            S(t0, t1, para(160, 300, 720, 410, 30), "&H000000&", "&H40&", 12, r"\move(560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an6\move(1000,325,690,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an6\move(1000,375,690,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    move(FUBUKI, FREEZE + 0.6, "異形の技", "ふぶき", "&HFFE0A0&", True)
    move(ATATAME, CHIN - 0.05, "技①", "温めますか？", "&H30D0FF&")
    move(HISSATSU, MELT - 0.05, "必殺", "おでん、熱々です", "&H40A0FF&")
    SFXT(360, 640, 140, "&HFFFFFF&", "ビュオオオ", FUBUKI + 0.15, 0.8, -6, "&H603010&")
    SFXT(380, 600, 170, "&HFFF0C0&", "カチーン", FREEZE, 0.8, 8, "&H804010&")
    NOTE(360, 1200, "※新人が、凍った", FREEZE + 0.4, ATATAME, 40)
    LAW("六", "温めますか、で何でも温まる", ATATAME + 0.3, HISSATSU - 0.05)
    SFXT(380, 560, 200, "&H30D0FF&", "チン！", CHIN, 0.8, 8, "&H0040A0&")
    SFXT(330, 820, 120, "&HFFFFFF&", "ほかほか", CHIN + 0.5, 0.8, -6)
    SFXT(380, 700, 140, "&H40A0FF&", "ジュワ〜", MELT + 0.05, 0.8, -6, "&H002060&")
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, KO + 1.5, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※とけて、ちっちゃくなった", KO + 1.0, SHITENNO, 40)
    SFXT(380, 420, 150, "&HFFFFFF&", "ガーン", SHITENNO + 0.1, 0.8, -6, "&H600000&")
    # ---- 組織図（絵は kb9_org.png を ffmpeg で重ねる）
    SFXT(430, 740, 150, "&H3030F0&", "バン", ORG + 0.9, 0.6, -10, "&HFFFFFF&")
    NOTE(360, 1200, "※これまでの客も、組織の…！？", ORG + 1.8, LAIR - 0.15, 38)
    # ---- アジト
    SFXT(360, 480, 140, "&H3030F0&", "ギラッ", BOSS2 + 1.0, 0.7, -6, "&HFFFFFF&")
    S(TSUZUKU, END, rect(0, 0, 720, 1280), "&H000000&", "&H70&", 14, r"\fad(200,0)")
    T(360, 640, 150, "&HFFFFFF&", "つづく", TSUZUKU, END, 15, big + r"\fad(150,0)", 9, "&H0000A0&")
    V0 = TSUZUKU + 0.3
    S(V0, END, rect(40, 92, 680, 330), "&H101010&", "&H50&", 15, r"\fad(150,0)")
    E(V0, END, "count", r"{\an5\pos(360,128)\fs34\c&HFFFFFF&\bord3\fad(150,0)}次に来る四天王、コメントで予想して", 16)
    for k, (txt, col) in enumerate(VOTE):
        y_ = 180 + k * 52
        S(V0 + 0.1 * k, END, rect(70, y_ - 22, 650, y_ + 22), col, "&H10&", 16, r"\fad(150,0)")
        E(V0 + 0.1 * k, END, "count", r"{\an4\pos(130,%d)\fs34\c&HFFFFFF&\3c&H303030&\bord3\fad(150,0)}%s" % (y_, txt), 17)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        E(st_, min(en, nxt), who, r"{\an5\pos(360,1080)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

VOTE = (("A　鬼（金棒もち）", "&H3030A0&"), ("B　天狗（いやみ）", "&H802060&"), ("C　九尾（しっぽ9本）", "&H2080C0&"))
VOTE_EMOJI = ("👹", "👺", "🦊")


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
def boing(f0=180, sec=0.4):                                             # ボヨン（ゴムまり）
    tt = R.tt(sec); f = f0 * (1 + 0.6 * np.exp(-tt / 0.05)) * (1 + 0.12 * np.sin(2 * np.pi * 14 * tt))
    return mx(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.14), 0.6 * R.lp(R.kick(120, 50, 0.15, 0.04), 600))
def clack(): return mx(R.hp(R.noise(0.05), 1200) * R.dec(0.05, 0.012) * 0.8, tone(900, 0.08, 0.02) * 0.5, tone(1400, 0.06, 0.015) * 0.3)
def bones(sec=0.8, n=22, seed=6):                                       # ガラガラ（骨）
    rng = np.random.default_rng(seed); out = np.zeros(R.n_(sec))
    for k in range(n):
        o = int(rng.uniform(0, sec - 0.1) * SR); c = clack() * rng.uniform(0.3, 1.0); out[o:o + len(c)] += c[:len(out) - o]
    return out
def magnet(): return mx(sweep(300, 1600, 0.12, 0.08) * 0.4, clack() * 1.2)
def chiin(): return mx(tone(1568, 1.4, 0.6) * 0.6, tone(2350, 1.0, 0.4) * 0.3, tone(3920, 0.6, 0.2) * 0.15)   # ちーん
def rocket(sec=0.7):
    tt = R.tt(sec); return R.bp(R.noise(sec), 300, 3000) * np.minimum(1, tt / 0.05) * np.exp(-tt / 0.4) * 1.2 + sweep(200, 900, sec, 0.3) * 0.3
def gulp(): return mx(sweep(500, 140, 0.18, 0.08) * 0.8, R.lp(R.kick(140, 60, 0.12, 0.04), 800) * 0.6)       # スポン
def roll(sec):
    tt = R.tt(sec); return R.lp(R.noise(sec), 300) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * tt)) * np.minimum(1, np.minimum(tt / 0.05, (sec - tt) / 0.1))
def beep(): return mx(tone(2700, 0.14) * 0.6, tone(5400, 0.14) * 0.1)                                        # ピッ
def tape_stop(sec=0.5): return sweep(600, 40, sec) * 0.5                                                      # 止まる
def suction(sec):
    tt = R.tt(sec); return R.bp(R.noise(sec), 250, 2500) * np.minimum(1, tt / 0.15) * np.minimum(1, (sec - tt) / 0.1) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * tt))
def knot(): return mx(sweep(900, 2400, 0.12, 0.05) * 0.6, R.hp(R.noise(0.08), 3000) * R.dec(0.08, 0.02) * 0.5)  # キュッ
def printer(sec=0.8):
    tt = R.tt(sec); return R.bp(R.noise(sec), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * tt))) * 0.4 * np.minimum(1, (sec - tt) / 0.05)
def door_chime(): return tone(1319, 0.5, 0.25) * 0.7, tone(1047, 0.9, 0.4) * 0.7
def ko_bell(): return sum(np.sin(2 * np.pi * f * R.tt(2.0)) * np.exp(-R.tt(2.0) / 0.8) / (1 + k) for k, f in enumerate([880.0, 1320.0, 2210.0]))
def twinkle():
    out = np.zeros(R.n_(1.2))
    for k, f in enumerate([2093, 2637, 3136, 4186]):
        c = tone(f, 0.6, 0.18); o = R.n_(0.07 * k); out[o:o + len(c)] += c[:len(out) - o]
    return out * 0.6
def plop(f=900): return mx(sweep(f, f * 0.6, 0.08, 0.03) * 0.6, R.lp(R.kick(160, 80, 0.06, 0.02), 1200) * 0.4)     # ぴょこ
def knock(): return mx(R.lp(R.kick(180, 110, 0.1, 0.025), 1500) * 1.1, R.bp(R.noise(0.05), 400, 2500) * R.dec(0.05, 0.01) * 0.5)
def pinpon(): return mx(tone(1568, 0.25, 0.12) * 0.6, np.concatenate([np.zeros(R.n_(0.12)), tone(1976, 0.4, 0.18) * 0.6]))
def tick(): return R.hp(R.noise(0.02), 3000) * R.dec(0.02, 0.004) * 0.8 + tone(2400, 0.02, 0.004) * 0.3
def drip(): return sweep(1400, 2600, 0.05, 0.02) * 0.5
def flush(sec=1.3):
    tt = R.tt(sec); env = np.minimum(1, tt / 0.08) * np.exp(-tt / 0.6)
    return (R.bp(R.noise(sec), 200, 3500) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * tt)) + sweep(700, 120, sec) * 0.3) * env
def rustle(sec):
    tt = R.tt(sec); return R.bp(R.noise(sec), 1500, 7000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * tt))) * np.minimum(1, (sec - tt) / 0.1)
def softthud(): return mx(R.lp(R.kick(110, 60, 0.12, 0.04), 700) * 0.8, R.bp(R.noise(0.06), 300, 2000) * R.dec(0.06, 0.015) * 0.3)
def bigthud(): return mx(R.lp(R.kick(70, 32, 0.6, 0.14), 700) * 1.5, R.lp(R.noise(0.5), 500) * R.dec(0.5, 0.15) * 0.7)
def flick_buzz(sec): tt = R.tt(sec); return (np.sign(np.sin(2 * np.pi * 120 * tt)) * 0.3 + R.hp(R.noise(sec), 4000) * 0.2) * (np.random.RandomState(3).rand(len(tt)) < 0.6)

def stretch(sec):                                                        # ニョーン（首がのびる）
    tt = R.tt(sec); f = 180 * (4.0 ** (tt / sec)) * (1 + 0.04 * np.sin(2 * np.pi * 6 * tt))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, tt / 0.05) * np.minimum(1, (sec - tt) / 0.1) * 0.6
def retract(sec):                                                        # シュルルル（メジャーが巻きもどる）
    tt = R.tt(sec); return (R.bp(R.noise(sec), 1500, 7000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (30 + 90 * tt / sec) * tt))) * 0.6
                            + sweep(300, 1800, sec) * 0.2) * np.minimum(1, tt / 0.03)
def pingpong(): return mx(tone(1800, 0.06, 0.012) * 0.7, R.hp(R.noise(0.03), 2500) * R.dec(0.03, 0.006) * 0.6)
def snap(): return mx(R.hp(R.noise(0.06), 1500) * R.dec(0.06, 0.01) * 1.2, R.lp(R.kick(200, 90, 0.12, 0.03), 1500))
def slide(sec): tt = R.tt(sec); return R.bp(R.noise(sec), 400, 2500) * np.minimum(1, tt / 0.05) * np.minimum(1, (sec - tt) / 0.1) * 0.6
def koto(note, dur=0.9):                                                 # 琴っぽい（はじいてすぐ減る）
    f = B.nf(note); tt = R.tt(dur)
    return (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt) + 0.2 * np.sin(6 * np.pi * f * tt)) * np.exp(-tt / 0.25) * 0.5

def wind(sec, seed=4):                                                  # ヒュオオ（吹雪）
    tt = R.tt(sec); n = np.random.RandomState(seed).randn(len(tt))
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * tt) * np.sin(2 * np.pi * 0.23 * tt + 1)
    env = np.minimum(1, tt / 0.3) * np.minimum(1, (sec - tt) / 0.4)
    return (R.bp(n, 300, 1400) * 0.7 + R.bp(n, 900, 2600) * 0.3 * lfo) * lfo * env
def ice(): return mx(tone(3136, 0.9, 0.35) * 0.4, tone(4186, 0.7, 0.25) * 0.3, tone(5274, 0.5, 0.15) * 0.2,
                     R.hp(R.noise(0.12), 2500) * R.dec(0.12, 0.03) * 0.9)                           # カチーン
def crack(n=6, seed=2):                                                  # ピキピキ
    rr = np.random.RandomState(seed); out = np.zeros(R.n_(0.6))
    for k in range(n):
        x = R.hp(R.noise(0.02), 2000) * R.dec(0.02, 0.004) * rr.uniform(0.5, 1.0); i = R.n_(rr.uniform(0, 0.55)); out[i:i + len(x)] += x[: len(out) - i]
    return out
def sizzle(sec):                                                          # ジュワ〜
    tt = R.tt(sec); return R.hp(R.noise(sec), 2500) * (0.5 + 0.5 * np.random.RandomState(9).rand(len(tt)) ** 4) * np.minimum(1, tt / 0.05) * np.exp(-tt / (sec * 0.6))

def bgm():
    # 事件〜手がかり：とぼけた探偵ピチカート（冬っぽく鈴）
    beat = 60 / 128; t = 0.0; k = 0
    lo = ["E2", "B1", "C2", "B1"]; mel = ["E5", "G5", "B5", None, "A5", "G5", "E5", None, "E5", "G5", "D6", "B5", "A5", None, "B5", None]
    while t < MAP - 0.1:
        if k % 2 == 0: add(B.chip(B.nf(lo[(k // 4) % 4]), 0.15, 0.5), t, 0.07)
        if mel[k % 16]: add(B.music_box(B.nf(mel[k % 16]) , 0.8), t, 0.06, 0.15 * (-1) ** k)
        if k % 2 == 1: add(R.hp(R.noise(0.04), 5000) * R.dec(0.04, 0.012), t, 0.05)        # 鈴
        t += beat; k += 1
    # 雪山：さむい、ひろい
    add(B.pad([B.nf("E3"), B.nf("B3"), B.nf("F#4")], VS - MAP, 900), MAP, 0.1)
    for k, n in enumerate(["B5", "E6", "F#6", "B6", "E6"]): add(B.music_box(B.nf(n), 1.4), YUKI + 0.35 * k, 0.07)
    add(X.braam(2.0, 41.2), VS, 0.5)
    beat = 60 / 170; t = FIGHT; k = 0
    lead = ["E5", "G5", "B5", "E6", "D6", "B5", "A5", "B5", "C6", "B5", "A5", "G5", "F#5", "G5", "A5", "B5"]
    prog = ["E2", "C2", "D2", "B1"]
    while t < KO - 0.05:
        lo_ = prog[(k // 8) % 4]
        if not (FREEZE <= t < FREEZE + 0.5):
            add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
            if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
            add(B.chip(B.nf(lo_), 0.18, 0.5), t, 0.08)
            add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
    # 最弱… → 組織図 → アジト：不穏
    add(B.pad([B.nf("E3"), B.nf("G3"), B.nf("B3")], SHITENNO - SAIJAKU, 700), SAIJAKU, 0.07)
    add(X.braam(2.4, 36.7), ORG, 0.55)
    beat = 60 / 76; t = ORG; k = 0
    while t < END - 0.05:
        if k % 4 == 0: add(B.pad([B.nf(n) for n in (("A1", "E2", "A#2") if t >= LAIR else ("A2", "E3", "A#3"))], beat * 4.2, 500), t, 0.12)
        if k % 2 == 0: add(R.lp(R.kick(60, 34, 0.6, 0.2), 500), t, 0.35)              # ドゥン…（心臓）
        if k % 2 == 1 and t >= LAIR: add(R.lp(R.kick(60, 34, 0.4, 0.15), 500), t - beat * 0.35, 0.2)
        t += beat; k += 1
    for k, n in enumerate(["A3", "A#3", "E4", "A4"]): add(B.piano(B.nf(n), 1.6, 0.6), LAIR + 0.1 + 0.5 * k, 0.05)
    add(X.braam(2.0, 32.7), BOSS2 + 1.0, 0.5)

def build_sfx():
    bgm()
    add(wind(MANUAL + 0.5), 0.0, 0.35); add(ice(), 0.2, 0.4); add(crack(), 0.5, 0.5)
    add(K.whoosh(0.3), MANUAL + 0.2, 0.4)
    for t0 in (CLUE1 + 0.2, CLUE2 + 0.3): add(pinpon(), t0, 0.35)
    add(ice() * 0.5, CLUE2 + 0.05, 0.3)
    add(K.hit(1.4), CLUE3 + 0.35, 0.6)
    add(K.whoosh(0.4), MAP, 0.5); add(K.hit(1.0), MAP + 0.55, 0.4)
    add(wind(VS - SNOW, 7), SNOW, 0.5)
    add(X.tinnitus(1.0, 5200), YUKI, 0.03)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.35, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.3, 0.9)
    add(wind(ATATAME - FUBUKI, 11) * 1.6, FUBUKI, 0.8)
    add(ice(), FREEZE, 1.0); add(K.hit(1.8), FREEZE, 0.8); add(crack(10, 5), FREEZE + 0.1, 0.6)
    add(beep(), ATATAME + 0.9, 0.4); add(hum(CHIN - ATATAME - 1.0), ATATAME + 1.0, 0.25)       # レンジ
    add(chiin(), CHIN, 0.9); add(K.hit(1.2), CHIN, 0.5); add(sizzle(1.2), CHIN + 0.1, 0.4)
    add(K.whoosh(0.3), HISSATSU + 0.1, 0.5); add(K.hit(1.2), HISSATSU + 0.4, 0.5)
    add(sizzle(KO - MELT + 0.6), MELT, 0.7)
    add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5)
    add(plop(1200), SAIJAKU - 0.3, 0.5)
    add(K.hit(1.4), SHITENNO + 0.1, 0.6)
    add(K.hit(2.0), ORG + 0.9, 0.8); add(X.tinnitus(1.2, 3800), ORG + 1.8, 0.03)
    add(K.whoosh(0.5), LAIR - 0.3, 0.4)
    add(X.tinnitus(1.0, 6000), BOSS2 + 1.0, 0.04)
    add(K.hit(1.8), TSUZUKU, 0.8)


def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.04):] *= np.linspace(1, 0, R.n_(0.04))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb9_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb9_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep9.mp4")
    em = []
    for nm, ch in zip("abc", VOTE_EMOJI):
        pth = os.path.join(HERE, "kb9_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = TSUZUKU + 0.3
    ys = [int((180 + 52 * k) * 1.5) - 30 for k in range(3)]
    fc = ("[5:v]format=rgba,fade=in:st=%.2f:d=0.25:alpha=1,fade=out:st=%.2f:d=0.25:alpha=1[org];"
          "[0:v][org]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[v00];[v00]ass=kb9_ui.ass[v0];" % (ORG, LAIR - 0.3, ORG, LAIR) +
          "[2:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.1, T0 + 0.2, ys[0], T0, ys[1], T0 + 0.1, ys[2], T0 + 0.2))
    src = os.path.join(HERE, "frames_KB9_post" if os.path.isdir(os.path.join(HERE, "frames_KB9_post")) else "frames_KB9", "%04d.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb9_org.png"),
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.75:level=false,aresample=48000",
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
