"""
make_reel_kb11.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第11話 来店編「レイが、ふたり」（四天王・九尾）
  1) --voice で声（kb11_voice.npy / kb11_lines.json）
  2) create_kb11.py → post_kb6.py --src frames_KB11 --dst frames_KB11_post（アニメ用の仕上げ：ブルーム＋輪郭のシャープ）で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep11.mp4（--ui なら音と字幕だけ）
  とんでも物理が起きるたびに「当店の物理法則」の札を出す（第11話は 其の八）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6  # noqa
from kb_lines import KB11 as LINES0
from kb11_timing import *
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "kyubi": (1878365377, 1878365377, 0.03, 0.95, 1.1),    # 九尾（コハク あまあま）：あまく、あやしく
    "boss": (1310138979, 1310138979, -0.08, 0.85, 1.0),     # ボス（阿井田 茂 Heavy）：ひくく、おもい
    "fake": (1878365377, 1878365377, -0.01, 1.0, 0.9),     # ニセのレイ（九尾が化けている）：あまさが、もれる
    "oni": (1368642337, 1368642337, -0.1, 0.85, 1.0),       # 鬼（M2 怒り）：ひくく、ぶっきらぼう
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "kyubi": (0, 0, 1.15, 0.3), "boss": (0, 0, 1.2, 0.35), "fake": (0, 0, 1.1, 0.1), "oni": (0, 0, 1.2, 0.35)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("深夜", "しんや"), ("四天王", "してんのう"), ("最弱", "さいじゃく"), ("名刺", "めいし"), ("吹雪", "ふぶき"),
             ("先輩", "せんぱい"), ("本物", "ほんもの"), ("時給", "じきゅう"), ("九尾", "きゅうび"), ("2時", "ニジ")]
VOICE_NPY = os.path.join(HERE, "kb11_voice.npy"); LINES_JSON = os.path.join(HERE, "kb11_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kyubi,{f},70,&H00FFF0C8,&H00FFF0C8,&H00603010,&H00000000,-1,0,0,0,100,100,3,0,1,8,0,5,16,16,0,1\n"
    "Style: boss,{f},72,&H004848FF,&H004848FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: fake,{f},66,&H00E0D0FF,&H00E0D0FF,&H00503060,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: oni,{f},76,&H0040C0FF,&H0040C0FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_rei(t):
    h = 100.0
    if t >= CHIN: h = 100 - 45 * min(1.0, (t - CHIN) / 0.5)                 # 温めかえされた
    if t >= GOCHIN: h = 55 - 49 * min(1.0, (t - GOCHIN) / 0.6)              # 頭ゴチン → のこり6
    return h
def hp_fake(t):
    h = 100.0
    if t >= GOCHIN: h = 100 - 12 * min(1.0, (t - GOCHIN) / 0.6)
    if t >= JIKYU: h = 88 - 18 * min(1.0, (t - JIKYU) / 0.6)                # 「時給、下げますよ」で動揺
    if t >= PI: h = max(0.0, 70 - 70 * (t - PI) / (KO - PI))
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
    def star(cx, cy, r, t0, t1, col="&H40FFFF&"):
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5; rr_ = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rr_ * math.cos(a), cy + rr_ * math.sin(a)))
        S(t0, t1, "m %d %d " % pts[0] + " ".join("l %d %d" % p for p in pts[1:]), col, "&H00&", 17, r"\fad(0,150)")
    # ---- 上の帯
    for a_, b_ in ((0.0, VS), (KO + 1.4, ORG)):
        S(a_, b_, rect(0, 0, 720, 56), "&H101010&", "&H40&", 10)
        E(a_, b_, "count", r"{\an4\pos(18,28)\fs30\c&HFFFFFF&\bord0}深夜2時のコンビニ{\c&H60FF60&}　来店編{\c&HB0E0FF&}（店内）", 11)
    S(LAIR, END, rect(0, 0, 720, 56), "&H100020&", "&H20&", 10, r"\fad(200,0)")
    E(LAIR, END, "count", r"{\an4\pos(18,28)\fs30\c&H4848FF&\bord0\fad(200,0)}秘密結社　百鬼夜行{\c&HC0C0C0&}　―　アジト（場所不明）", 11)
    # ---- 事件
    S(0.0, REI1 - 0.1, rect(30, 80, 690, 196), "&H101010&", "&H30&", 11, r"\fad(0,150)")
    S(0.0, REI1 - 0.1, rect(30, 80, 170, 196), "&H2020D0&", "&H00&", 12, r"\fad(0,150)")
    T(100, 138, 50, "&HFFFFFF&", "事件", 0.0, REI1 - 0.1, 13, r"\fad(0,150)", 0)
    TL_(190, 112, 30, "&HFFFFFF&", "深夜2時、自動ドアが開いた", 0.0, REI1 - 0.1, 13, r"\fad(0,150)", 0)
    TL_(190, 160, 40, "&H40E0FF&", "先輩が、来店した", 0.0, REI1 - 0.1, 13, pop + r"\fad(0,150)", 3)
    SFXT(500, 700, 110, "&HFFFFFF&", "ウィーン", 0.1, 0.8, 6)
    NOTE(360, 1200, "※本物の先輩は、レジの中", REI1 + 0.3, VS - 0.05, 40)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H30A040&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(470, 900, 58, "&HFFFFFF&", "深夜バイト　レイ？", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.35, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.6, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.0
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hr = hp_rei(t); hk = hp_fake(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        blinkred = hr < 30 and int(t * 6) % 2 == 0
        S(t, t1, para(340 - (340 - 24) * hr / 100, y0, 340, y1), ("&H3030F0&" if not blinkred else "&H8080FF&") if hr < 30 else "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30E070&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(570, 130, 30, "&HFFFFFF&", "レイ？", FIGHT, DORON + 0.1, 13, "", 3)
    T(570, 130, 30, "&HFFFFFF&", "九尾", DORON + 0.1, END_HP, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    T(200, 170, 56, "&H3030FF&", "ピンチ！", PINCH, SHUFFLE, 14, r"\fscx200\fscy200\t(0,120,\fscx100\fscy100)\i1\t(0,400,\alpha&H00&)", 6, "&HFFFFFF&")
    def move(t0, t1, small, name, col, right=False):
        if not right:
            S(t0, t1, para(0, 300, 560, 410, 30), "&H000000&", "&H40&", 12, r"\move(-560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
        else:
            S(t0, t1, para(160, 300, 720, 410, 30), "&H000000&", "&H40&", 12, r"\move(560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an6\move(1000,325,690,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an6\move(1000,375,690,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    move(ATATAME, MIRROR1 - 0.05, "技①", "…温めますか？", "&H30D0FF&")
    move(MIRROR1, CHIN, "異形の技", "まねっこ", "&HC0A0FF&", True)
    SFXT(380, 560, 170, "&H30F0FF&", "チン！", CHIN, 0.8, -8, "&H004080&")
    NOTE(360, 1200, "※はね返された", CHIN + 0.3, OJIGI, 40)
    move(OJIGI, GOCHIN, "技②", "…ありがとうございました", "&H30D0FF&")
    SFXT(360, 520, 190, "&HFFFFFF&", "ゴチン", GOCHIN, 0.9, 8, "&H101060&")
    for k, (x, y) in enumerate(((250, 420), (470, 400), (360, 340))): star(x, y, 34, GOCHIN + 0.1 + 0.05 * k, GOCHIN + 0.9)
    NOTE(360, 1200, "※レイ、はじめてのピンチ", PINCH + 0.2, SHUFFLE, 40)
    # ---- どっちが本物？
    SFXT(360, 640, 140, "&HFFFFFF&", "シュシュシュ", SHUFFLE + 0.2, 1.2, -6, "&H404040&")
    Q0, Q1 = SETTLE + 0.2, BARE
    S(Q0, Q1, rect(60, 170, 660, 330), "&H101010&", "&H40&", 14, r"\fad(150,100)")
    T(360, 215, 54, "&H30E0FF&", "どっちが本物？", Q0, Q1, 15, pop + r"\fad(150,100)", 5)
    T(360, 285, 38, "&HFFFFFF&", "A 左　／　B 右　（コメントで）", Q0 + 0.2, Q1, 15, r"\fad(150,100)", 3)
    SFXT(300, 520, 120, "&HC0A0FF&", "♡", EHEHE + 0.1, 1.0, -10, "&H603080&")
    SFXT(380, 560, 130, "&HFFFFFF&", "ビシッ", BARE + 0.1, 0.6, -6)
    # ---- 必殺：バーコード
    move(SCAN, PI, "必殺", "バーコードで、読む", "&H40A0FF&")
    SFXT(380, 500, 200, "&H3030FF&", "ピッ", PI, 0.7, -6, "&HFFFFFF&")
    R0 = PI + 0.15
    S(R0, DORON + 0.6, rect(110, 420, 610, 600), "&H202020&", "&H00&", 15, pop)
    S(R0, DORON + 0.6, rect(124, 434, 596, 586), "&H50A050&", "&H00&", 15, pop)
    T(360, 478, 46, "&H102010&", "九尾の狐（四天王）", R0, DORON + 0.6, 16, pop, 0)
    T(360, 545, 50, "&H102010&", "¥0", R0, DORON + 0.6, 16, pop, 0)
    LAW("八", "バーコードは、ウソをつかない", PI + 0.3, TSUYOI + 0.6)
    SFXT(360, 760, 200, "&HFFFFFF&", "ドロン", DORON, 0.9, 8, "&H404040&")
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, KO + 1.5, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※雪女・天狗より、強かった", TSUYOI + 0.7, ATO, 40)
    NOTE(360, 1200, "※汗は、かいてる", PINCHJA + 0.6, ORG, 40)
    # ---- 組織図（絵は kb11_org.png を ffmpeg で重ねる）：九尾に撃破のハンコ
    st0 = ORG + 0.7
    E(st0, LAIR - 0.3, "count", r"{\an5\pos(620,723)\fs66\c&H2828E6&\bord0\frz15\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,200)}撃破", 16)
    E(st0, LAIR - 0.3, "shape", r"{\an7\pos(620,723)\p1\1c&H2828E6&\1a&H00&\bord0\shad0\fscx300\fscy300\t(0,120,\fscx125\fscy125)\fad(0,200)}" + "m 0 -62 b 34 -62 62 -34 62 0 b 62 34 34 62 0 62 b -34 62 -62 34 -62 0 b -62 -34 -34 -62 0 -62 m 0 -54 b -30 -54 -54 -30 -54 0 b -54 30 -30 54 0 54 b 30 54 54 30 54 0 b 54 -30 30 -54 0 -54{\\p0}", 16)
    NOTE(360, 1200, "※のこる四天王、あと1人", ORG + 1.2, LAIR - 0.15, 38)
    # ---- アジト
    SFXT(380, 560, 170, "&H40C0FF&", "ドン", ONI + 0.5, 0.7, 6, "&H000000&")
    SFXT(360, 900, 110, "&HFFFFFF&", "ゴゴゴゴ", ONI + 0.6, 1.4, -4, "&H202020&")
    SFXT(380, 420, 140, "&H60FF60&", "キラッ", CARD + 0.1, 0.7, -6, "&H004000&")
    NOTE(360, 1200, "※ポイント、満タン", CARD + 0.6, TSUZUKU, 40)
    S(TSUZUKU, END, rect(0, 0, 720, 1280), "&H000000&", "&H70&", 14, r"\fad(200,0)")
    T(360, 640, 150, "&HFFFFFF&", "つづく", TSUZUKU, END, 15, big + r"\fad(150,0)", 9, "&H0000A0&")
    V0 = TSUZUKU + 0.3
    S(V0, END, rect(40, 92, 680, 330), "&H101010&", "&H50&", 15, r"\fad(150,0)")
    E(V0, END, "count", r"{\an5\pos(360,128)\fs34\c&HFFFFFF&\bord3\fad(150,0)}次に来店するのは？　コメントで", 16)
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

VOTE = (("A　鬼（さいごの四天王）", "&H303090&"), ("B　首領（ポイントを使いに）", "&H202060&"), ("C　両方", "&H306090&"))
VOTE_EMOJI = ("👹", "👑", "💥")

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

def flap(): return mx(R.bp(R.noise(0.12), 300, 1800) * R.dec(0.12, 0.04) * 1.0, R.lp(R.kick(120, 70, 0.1, 0.03), 900) * 0.4)   # バサッ
def gust(sec, seed=4): return wind(sec, seed) * 1.4
def boing_up(sec=1.2): return mx(sweep(200, 900, sec, sec * 0.8) * 0.4, sweep(300, 1350, sec, sec * 0.8) * 0.2)   # ニョキーン
def pokin(): return mx(R.hp(R.noise(0.05), 2500) * R.dec(0.05, 0.008) * 1.4, tone(2200, 0.15, 0.05) * 0.5, R.lp(R.kick(300, 120, 0.1, 0.02), 2000) * 0.8)

def chin_ding(): return mx(tone(2093, 1.2, 0.5) * 0.7, tone(4186, 0.6, 0.2) * 0.2)                          # 電子レンジのチン
def doron(): return mx(R.lp(R.noise(0.6), 900) * R.dec(0.6, 0.18) * 1.4, sweep(300, 90, 0.4, 0.2) * 0.6, R.lp(R.kick(90, 40, 0.3, 0.08), 600))
def sparkle(): return twinkle() * 0.8


def bgm():
    # 来店〜にらみあい：とぼけたピチカート
    beat = 60 / 120; t = 0.0; k = 0
    lo = ["C2", "G1", "A1", "E1"]; mel = ["E5", "G5", "C6", None, "B5", "G5", "E5", None, "F5", "A5", "C6", "A5", "G5", None, None, None]
    while t < VS - 0.1:
        if k % 2 == 0: add(B.chip(B.nf(lo[(k // 4) % 4]), 0.15, 0.5), t, 0.07)
        if mel[k % 16]: add(B.chip(B.nf(mel[k % 16]), 0.12, 0.3), t, 0.05, 0.15 * (-1) ** k)
        t += beat; k += 1
    add(X.braam(2.0, 36.7), VS, 0.5)
    # たたかい（いつもの）
    beat = 60 / 172; t = FIGHT; k = 0
    lead = ["E5", "G5", "B5", "E6", "D6", "B5", "A5", "B5", "C6", "B5", "A5", "G5", "F#5", "G5", "A5", "B5"]
    prog = ["E2", "C2", "D2", "B1"]
    while t < PINCH - 0.3:
        if not (GOCHIN - 0.3 <= t < GOCHIN + 0.3):
            add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
            if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
            add(B.chip(B.nf(prog[(k // 8) % 4]), 0.18, 0.5), t, 0.08)
            add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    # ピンチ：短調で、せかす
    beat = 60 / 150; t = PINCH; k = 0
    pl = ["E5", "D#5", "E5", "F5", "E5", "D#5", "E5", "B4"]
    while t < SETTLE:
        add(R.lp(R.kick(80, 40, 0.3, 0.08), 900), t, 0.22 if k % 2 == 0 else 0.1)
        add(B.chip(B.nf("E2" if (k // 8) % 2 == 0 else "F2"), 0.16, 0.5), t, 0.09)
        add(B.chip(B.nf(pl[k % 8]), 0.16, 0.25), t, 0.05)
        t += beat; k += 1
    # どっちが本物？：時計のチクタク
    t = SETTLE; k = 0
    while t < SCAN - 0.1:
        add(tick(), t, 0.25 if k % 2 == 0 else 0.15)
        if k % 4 == 0: add(B.pad([B.nf("E3"), B.nf("G3"), B.nf("B3")], 2.0, 700), t, 0.05)
        t += 0.5; k += 1
    # 必殺〜K.O.
    add(X.braam(1.4, 41.2), SCAN, 0.35)
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
    # そのあと：ゆるい
    for k, n in enumerate(["A4", "G4", "F4", "E4"]): add(B.piano(B.nf(n), 1.4, 0.6), TSUYOI + 0.3 + 0.6 * k, 0.05)
    for k, n in enumerate(["C5", "E5", "G5", "E5", "D5", "C5"]): add(B.chip(B.nf(n), 0.25, 0.3), ATO + 0.2 + 0.45 * k, 0.05)
    # 組織図 → アジト：不穏
    add(X.braam(2.4, 36.7), ORG, 0.5)
    beat = 60 / 76; t = ORG; k = 0
    while t < END - 0.05:
        if k % 4 == 0: add(B.pad([B.nf(n) for n in (("A1", "E2", "A#2") if t >= LAIR else ("A2", "E3", "A#3"))], beat * 4.2, 500), t, 0.12)
        if k % 2 == 0: add(R.lp(R.kick(60, 34, 0.6, 0.2), 500), t, 0.35)
        if k % 2 == 1 and t >= LAIR: add(R.lp(R.kick(60, 34, 0.4, 0.15), 500), t - beat * 0.35, 0.2)
        t += beat; k += 1
    for k, n in enumerate(["A3", "A#3", "E4", "A4"]): add(B.piano(B.nf(n), 1.6, 0.6), LAIR + 0.1 + 0.5 * k, 0.05)
    for k, n in enumerate(["E5", "C5"]): add(B.chip(B.nf(n), 0.4, 0.3), CARD + 0.1 + 0.25 * k, 0.07)
    add(X.braam(2.0, 32.7), TSUZUKU - 0.2, 0.5)

def build_sfx():
    bgm()
    d1, d2 = door_chime(); add(d1, 0.1, 0.4); add(d2, 0.35, 0.4)
    add(slide(0.5), 0.05, 0.3); add(slide(0.5), 1.5, 0.25)
    for k in range(8): add(softthud(), 0.3 + 0.32 * k, 0.12)
    add(K.hit(1.2), NIGERU, 0.4)
    add(sparkle(), FAKE1 + 0.9, 0.25)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.35, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.3, 0.9)
    add(K.whoosh(0.3), ATATAME, 0.4); add(K.whoosh(0.3), MIRROR1, 0.4)
    add(hum(0.9), CHIN - 0.9, 0.2); add(chin_ding(), CHIN, 0.7); add(sizzle(1.0), CHIN + 0.1, 0.3)
    add(K.whoosh(0.5), OJIGI + 0.9, 0.4)
    add(bigthud(), GOCHIN, 1.0); add(K.hit(2.2), GOCHIN, 0.8); add(twinkle(), GOCHIN + 0.15, 0.4)
    add(X.braam(1.2, 30.9), PINCH, 0.35)
    for k in range(10): add(K.whoosh(0.15), SHUFFLE + 0.2 * k, 0.3, 0.4 * (-1) ** k)
    add(K.hit(1.2), SETTLE, 0.5)
    add(plop(1100), PEEK, 0.2)
    add(sparkle(), EHEHE + 0.1, 0.4)
    add(K.hit(1.6), BARE + 0.1, 0.5)
    add(K.whoosh(0.3), SCAN, 0.4)
    add(beep(), PI, 1.0); add(K.hit(1.2), PI, 0.4)
    add(printer(0.6), PI + 0.2, 0.3)
    add(doron(), DORON, 1.0); add(K.hit(2.0), DORON, 0.6)
    add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5)
    add(K.hit(2.0), ORG + 0.7, 0.8)
    add(K.whoosh(0.5), LAIR - 0.3, 0.4)
    add(bigthud(), ONI + 0.5, 1.2); add(R.lp(R.noise(1.5), 200) * R.dec(1.5, 0.6), ONI + 0.6, 0.6)
    add(X.tinnitus(1.0, 6000), CARD, 0.04)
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
    wav = os.path.join(HERE, "kb11_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb11_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep11.mp4")
    em = []
    for nm, ch in zip("abc", VOTE_EMOJI):
        pth = os.path.join(HERE, "kb11_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = TSUZUKU + 0.3
    ys = [int((180 + 52 * k) * 1.5) - 30 for k in range(3)]
    fc = ("[5:v]format=rgba,fade=in:st=%.2f:d=0.25:alpha=1,fade=out:st=%.2f:d=0.25:alpha=1[org];"
          "[0:v][org]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[v00];[v00]ass=kb11_ui.ass[v0];" % (ORG, LAIR - 0.3, ORG, LAIR) +
          "[2:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.1, T0 + 0.2, ys[0], T0, ys[1], T0 + 0.1, ys[2], T0 + 0.2))
    src = os.path.join(HERE, "frames_KB11_post" if os.path.isdir(os.path.join(HERE, "frames_KB11_post")) else "frames_KB11", "%04d.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb11_org.png"),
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
