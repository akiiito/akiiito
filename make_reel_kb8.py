"""
make_reel_kb8.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第8話 出張編「のぼるコーヒー牛乳」（ろくろ首）
  1) --voice で声（kb8_voice.npy / kb8_lines.json）
  2) create_kb8.py → post_kb6.py --src frames_KB8 --dst frames_KB8_post（アニメ用の仕上げ：ブルーム＋輪郭のシャープ）で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep8.mp4（--ui なら音と字幕だけ）
  とんでも物理が起きるたびに「当店の物理法則」の札を出す（第8話は 其の五）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6  # noqa
from kb_lines import KB8 as LINES0
from kb8_timing import *
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "roku": (376644064, 376644064, -0.04, 0.88, 1.1),      # ろくろ首の仲居（桜音）：ていねいで、少しこわい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "roku": (0, 0, 1.15, 0.22)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("経費", "けいひ"), ("深夜", "しんや"), ("犯人", "はんにん"), ("社員旅行", "しゃいんりょこう"), ("出張", "しゅっちょう"),
             ("冷蔵庫", "れいぞうこ"), ("上の段", "うえのだん"), ("空っぽ", "からっぽ"), ("髪", "かみ"), ("障子", "しょうじ"), ("首", "くび"), ("影", "かげ"),
             ("追加", "ついか"), ("浴衣", "ゆかた"), ("卓球", "たっきゅう"), ("10時", "ジュウジ"), ("一本", "イッポン"), ("牛乳", "ぎゅうにゅう")]
VOICE_NPY = os.path.join(HERE, "kb8_voice.npy"); LINES_JSON = os.path.join(HERE, "kb8_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: roku,{f},72,&H00F0D0FF,&H00F0D0FF,&H00400040,&H00000000,-1,0,0,0,100,100,3,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_roku(t):
    h = 100.0
    if t >= SMASH + 0.15: h -= 35 * min(1.0, (t - SMASH - 0.15) / 1.35)      # 卓球でカコココーン
    if t >= SNAP: h = max(0.0, 65 - 65 * (t - SNAP) / (KO - SNAP))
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
    # ---- 上の帯（ずっと）
    for a_, b_ in ((0.0, VS), (KO + 1.4, END)):
        S(a_, b_, rect(0, 0, 720, 56), "&H101010&", "&H40&", 10)
        E(a_, b_, "count", r"{\an4\pos(18,28)\fs30\c&HFFFFFF&\bord0}深夜2時のコンビニ{\c&H40C0FF&}　出張編{\c&HB0E0FF&}（社員旅行）", 11)
    # ---- 事件
    S(0.0, MANUAL - 0.1, rect(30, 80, 690, 196), "&H101010&", "&H30&", 11, r"\fad(0,150)")
    S(0.0, MANUAL - 0.1, rect(30, 80, 170, 196), "&H2020D0&", "&H00&", 12, r"\fad(0,150)")
    T(100, 138, 50, "&HFFFFFF&", "事件", 0.0, MANUAL - 0.1, 13, r"\fad(0,150)", 0)
    TL_(190, 112, 30, "&HFFFFFF&", "社員旅行の旅館で、毎晩", 0.0, MANUAL - 0.1, 13, r"\fad(0,150)", 0)
    TL_(190, 160, 40, "&H40E0FF&", "コーヒー牛乳が消える", 0.0, MANUAL - 0.1, 13, pop + r"\fad(0,150)", 3)
    for k in range(3): SFXT((470, 520, 470)[k], (760, 620, 480)[k], 90, "&HFFFFFF&", "ふわ…", 0.1 + 0.3 * k, 0.5, (-6, 6, -6)[k])
    # ---- 福引の特賞（社員旅行）
    R0, R1 = MANUAL + 0.25, CLUE1 - 0.05
    S(R0, R1, rect(40, 110, 680, 360), "&HF4F8FA&", "&H10&", 11, pop + r"\fad(0,150)")
    S(R0, R1, rect(40, 110, 680, 165), "&H2020C0&", "&H00&", 12, pop + r"\fad(0,150)")
    T(360, 138, 34, "&HFFFFFF&", "商店街の福引　特賞", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 206, 44, "&H303030&", "温泉旅館　社員旅行", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 270, 30, "&H2020D0&", "※ただし、異形対応つき", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 318, 26, "&H606060&", "（深夜勤務マニュアル　ルール0）", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(580, 380, 70, "&H2080F0&", "出張", MANUAL + 1.0, R1, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    # ---- 手がかり
    CL = [(CLUE1 + 0.2, "① 冷蔵庫の、上の段だけ空っぽ"), (CLUE2 + 0.3, "② らんまに、長い黒髪"), (CLUE3 + 0.3, "③ 障子に、首の長い影")]
    CL_END = CALL
    S(CLUE1 + 0.2, CL_END, rect(20, 76, 520, 128 + 46 * 3), "&H101010&", "&H50&", 11, r"\fad(80,120)")
    TL_(36, 100, 28, "&H40E0FF&", "手がかり", CLUE1 + 0.2, CL_END, 13, r"\fad(80,120)", 2)
    for k, (t0, txt) in enumerate(CL):
        TL_(36, 146 + 46 * k, 32, "&HFFFFFF&", txt, t0, CL_END, 13, r"\move(-300,%d,36,%d,0,150)\fad(0,120)" % (146 + 46 * k, 146 + 46 * k), 3)
        SFXT(600, 320, 90, "&H40E0FF&", "！", t0, 0.5, 8)
    SFXT(360, 560, 130, "&HFFFFFF&", "ニョーン", CLUE3 + 0.35, 0.8, -6)
    # ---- 推理タイム（画面が止まる）
    S(SUIRI, WAKATTA, rect(0, 0, 720, 1280), "&H000000&", "&H70&", 10, r"\fad(100,0)")
    T(360, 470, 96, "&H40E0FF&", "推理タイム", SUIRI, WAKATTA, 14, big + r"\i1", 8, "&H000060&")
    T(360, 570, 40, "&HFFFFFF&", "犯人わかった人、コメントで", SUIRI + 0.2, WAKATTA, 14, pop, 4)
    for k in range(3): T(360, 680, 120, "&HFFFFFF&", str(3 - k), SUIRI + 0.1 + 0.33 * k, SUIRI + 0.1 + 0.33 * (k + 1), 15, big, 7)
    # ---- 呼び出し → 犯人
    SFXT(380, 560, 120, "&HFFFFFF&", "スーッ", FUSUMA, 0.6, -6)
    SFXT(360, 300, 170, "&H30D0FF&", "ニョーーン", NOBI + 0.05, 1.0, -8, "&H0040A0&")
    NOTE(360, 1200, "※犯人：ろくろ首（仲居さん）", NOBI + 0.4, VS, 40)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H6020A0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(470, 900, 58, "&HFFFFFF&", "異形　ろくろ首", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H400040&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.35, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.6, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.0
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_roku(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(24, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(570, 130, 30, "&HFFFFFF&", "ろくろ首", FIGHT, END_HP, 13, "", 3)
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
    move(GURU, TAKKYU - 0.05, "異形の技", "首ぐるぐる", "&HC0A0FF&", True)
    move(TAKKYU, KARAMA - 0.05, "技①", "温泉卓球", "&H30D0FF&")
    move(HISSATSU, KO - 0.1, "必殺", "チェックアウト", "&H40C0FF&")
    SFXT(360, 640, 140, "&HFFFFFF&", "グルグル", GURU + 0.2, 0.9, -6)
    NOTE(360, 1200, "※新人が、巻かれた", MUGU + 0.2, TAKKYU, 40)
    LAW("五", "浴衣を着ると、卓球がうまくなる", TAKKYU + 0.3, KARAMA - 0.05)
    SFXT(380, 560, 160, "&H30D0FF&", "スパーン", SMASH, 0.6, 8, "&H0040A0&")
    for k, (x, y, tx) in enumerate(((560, 760, "カコ"), (200, 520, "コ"), (520, 380, "コ"), (240, 860, "ーン"))):
        SFXT(x, y, 120, "&HFFFFFF&", tx, SMASH + 0.15 + 1.35 * (k + 1) / 5, 0.5, (-8, 8, -6, 6)[k])
    NOTE(360, 1200, "※首が、からまった", KARAMA + 0.2, HISSATSU, 40)
    SFXT(360, 600, 150, "&HFFFFFF&", "シュルルルッ", SNAP, 0.6, -6)
    SFXT(380, 760, 170, "&H30D0FF&", "パチン", KO - 0.05, 0.7, 8, "&H0040A0&")
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, KO + 1.5, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    # ---- レシート
    R0 = RECEIPT; R1 = ARIGATO
    S(R0, R1, rect(150, 110, 570, 690), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 160), ("出張サービス（社員旅行）", 22, 205), ("2:58  出張  担当 レイ", 22, 240),
            ("コーヒー牛乳　　×30", 26, 296), ("　　　　　　　　¥4,800", 28, 336), ("卓球の球　　　　 ¥60", 28, 378), ("首のストレッチ　 無料", 28, 420),
            ("――――――――――――", 24, 456), ("合計　¥4,860", 42, 503), ("お支払い　経費", 28, 558), ("物理法則　適用 1件", 22, 600), ("チェックアウト　10:00", 20, 640)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,400)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    NOTE(360, 1200, "※新人の首も、ちょっとのびた", SHUCCHO + 0.2, TAG, 40)
    # ---- その夜
    T(360, 560, 90, "&HFFFFFF&", "その夜", TAG, TAG + 0.8, 15, pop + r"\fad(80,80)", 7)
    T(360, 670, 56, "&H60FF60&", "AM 2:00", TAG + 0.1, TAG + 0.8, 15, pop + r"\fad(80,80)", 5)
    NOTE(360, 1200, "※コーヒー牛乳は、まだのぼる", TAG_IN + 0.1, END, 40)
    V0 = TAG_IN + 0.2
    S(V0, END, rect(40, 92, 680, 330), "&H101010&", "&H50&", 15, r"\fad(150,0)")
    E(V0, END, "count", r"{\an5\pos(360,128)\fs34\c&HFFFFFF&\bord3\fad(150,0)}次の出張先、コメントで決めて", 16)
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

VOTE = (("A　雪女", "&HB08030&"), ("B　ドッペルゲンガー", "&H308030&"), ("C　河童", "&H309060&"))
VOTE_EMOJI = ("❄️", "👥", "🥒")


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

def bgm():
    # 事件〜手がかり：とぼけた探偵ピチカート（和風の音階）
    beat = 60 / 128; t = 0.0; k = 0
    lo = ["D2", "A1", "C2", "A1"]; mel = ["D5", "F5", "G5", None, "A5", "G5", "F5", None, "D5", "F5", "C6", "A5", "G5", None, "A5", None]
    while t < SUIRI - 0.1:
        if k % 2 == 0: add(B.chip(B.nf(lo[(k // 4) % 4]), 0.15, 0.5), t, 0.07)
        if mel[k % 16]: add(koto(mel[k % 16]), t, 0.06, 0.15 * (-1) ** k)
        if k % 4 == 2: add(R.hp(R.noise(0.05), 3000) * R.dec(0.05, 0.01), t, 0.05)
        t += beat; k += 1
    add(B.pad([B.nf("D2"), B.nf("A2")], CALL - SUIRI, 500), SUIRI, 0.12)
    for k in range(int((WAKATTA - SUIRI) / 0.25)): add(tick(), SUIRI + 0.25 * k, 0.35)
    # 呼び出し〜登場：不気味な琴
    for k, n in enumerate(["D4", "D#4", "A4", "D5", "D#5", "A4", "D4"]): add(koto(n, 1.2), CALL + 0.3 * k + 0.4, 0.09)
    add(B.pad([B.nf("D3"), B.nf("D#3"), B.nf("A3")], VS - FUSUMA, 700), FUSUMA, 0.1)
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 168; t = FIGHT; k = 0
    lead = ["D5", "F5", "A5", "D6", "C6", "A5", "G5", "A5", "A#5", "A5", "G5", "F5", "E5", "F5", "G5", "A5"]
    prog = ["D2", "A#1", "C2", "A1"]
    while t < KO - 0.05:
        lo_ = prog[(k // 8) % 4]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo_), 0.18, 0.5), t, 0.08)
        add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
    beat = 60 / 96; t = RECEIPT; k = 0
    prog2 = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    while t < TAG - 0.2:
        lo_, ch = prog2[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.09)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.045)
        t += beat; k += 1
    B.lofi_drums(add, RECEIPT, TAG - 0.2, 96, 0.7)
    add(B.pad([B.nf("D3"), B.nf("A3")], END - TAG, 700), TAG, 0.08)
    beat = 60 / 128; t = TAG_IN + 0.1; k = 0
    while t < END - 0.05:
        if k % 2 == 0: add(B.chip(B.nf(["D2", "A1"][(k // 4) % 2]), 0.15, 0.5), t, 0.07)
        t += beat; k += 1

def build_sfx():
    bgm()
    add(stretch(1.2) * 0.4, 0.0, 0.25)                                     # ふわ〜
    add(stretch(1.0) * 0.4, TAG_IN + 0.3, 0.25)
    add(K.whoosh(0.3), MANUAL + 0.2, 0.4); add(K.hit(1.2), MANUAL + 1.0, 0.45)
    for t0 in (CLUE1 + 0.2, CLUE2 + 0.3, CLUE3 + 0.3): add(pinpon(), t0, 0.35)
    add(stretch(0.7), CLUE3 + 0.35, 0.35)
    add(K.hit(1.6), SUIRI, 0.6); add(X.tinnitus(1.0, 4800), SUIRI, 0.03)
    add(slide(0.35), FUSUMA, 0.6)
    add(stretch(0.9), NOBI, 0.7); add(K.hit(1.4), NOBI + 0.6, 0.5)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.35, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.3, 0.9)
    for k in range(6): add(K.whoosh(0.22), GURU + 0.2 * k, 0.4, 0.4 * (-1) ** k)
    add(knot(), GURU + 1.3, 0.6)
    for k in range(3): add(pingpong(), TAKKYU + 0.6 + 0.3 * k, 0.5)
    add(K.hit(2.0), SMASH + 0.15, 1.0); add(pingpong(), SMASH, 0.9)
    for k in range(1, 5): add(clack(), SMASH + 0.15 + 1.35 * k / 5, 0.9, 0.5 * (-1) ** k); add(boing(220 + 40 * k, 0.3), SMASH + 0.15 + 1.35 * k / 5, 0.4)
    add(X.tinnitus(0.6, 3000), KARAMA, 0.02)
    add(K.whoosh(0.3), HISSATSU + 0.1, 0.5); add(K.hit(1.2), HISSATSU + 0.4, 0.5)
    add(retract(KO - SNAP), SNAP, 0.9); add(snap(), KO - 0.02, 1.0)
    add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5)
    add(printer(0.8), RECEIPT, 0.5)
    add(twinkle(), ARIGATO, 0.35)
    add(stretch(0.5), SHUCCHO + 0.1, 0.25)
    add(slide(0.3), TAG + 0.15, 0.4)


def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.04):] *= np.linspace(1, 0, R.n_(0.04))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb8_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb8_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep8.mp4")
    em = []
    for nm, ch in zip("abc", VOTE_EMOJI):
        pth = os.path.join(HERE, "kb8_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = TAG_IN + 0.2
    ys = [int((180 + 52 * k) * 1.5) - 30 for k in range(3)]
    fc = ("[0:v]ass=kb8_ui.ass[v0];"
          "[2:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.1, T0 + 0.2, ys[0], T0, ys[1], T0 + 0.1, ys[2], T0 + 0.2))
    src = os.path.join(HERE, "frames_KB8_post" if os.path.isdir(os.path.join(HERE, "frames_KB8_post")) else "frames_KB8", "%04d.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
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
