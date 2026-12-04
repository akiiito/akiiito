"""
make_reel_kb4.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第4話「マスクの客」（口裂け女）
  1) --voice で声（kb4_voice.npy / kb4_lines.json）
  2) create_kb4.py → post_kb2.py --src frames_KB4 --dst frames_KB4_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep4.mp4（--ui なら音と字幕だけ）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from kb_lines import KB4 as LINES0
from kb4_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),       # レイ（深夜バイトの先輩）：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),       # 新人くん：あわてる
    "kuchi": (1878365377, 1878365376, -0.04, 1.0, 1.3),    # 口裂け女（コハク あまあま／ノーマル）：あまく、ちょっとこわい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "kuchi": (0, 0, 1.2, 0.15)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("半額", "はんがく"), ("袋", "ぶくろ"), ("何者", "なにもの"), ("時給", "じきゅう"), ("お客様", "おきゃくさま"), ("足元", "あしもと"), ("天井", "てんじょう"), ("台車", "だいしゃ"), ("常連", "じょうれん"),
             ("前髪", "まえがみ"), ("ルール4", "るーるよん"), ("言ワレタ", "いわれた"), ("経費", "けいひ"), ("深夜", "しんや")]
VOICE_NPY = os.path.join(HERE, "kb4_voice.npy"); LINES_JSON = os.path.join(HERE, "kb4_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kuchi,{f},70,&H00C8C0FF,&H00C8C0FF,&H00200060,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---------------------------------------------------------------- HP（格ゲー）
def hp_kuchi(t):
    h = 100.0
    if t >= HIT: h -= 25
    for k in range(3):
        if t >= POMADE + 0.25 + 0.6 * k: h -= 10
    if t >= KO: h = max(0.0, 45 - 45 * (t - KO) / 0.2)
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
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):     # マンガの擬音
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    def NOTE(x, y, txt, t0, t1, fs=40):                                   # 状況の説明（黄色い札）：一度にひとつだけ
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    # ---- マニュアル（ルール4）
    S(0.0, SCISSORS, rect(40, 110, 680, 330), "&HF4F8FA&", "&H10&", 11, r"\fad(0,150)")
    S(0.0, SCISSORS, rect(40, 110, 680, 165), "&H2A7A1E&", "&H00&", 12, r"\fad(0,150)")
    T(360, 138, 34, "&HFFFFFF&", "深夜勤務マニュアル", 0.0, SCISSORS, 13, r"\fad(0,150)", 0)
    T(360, 200, 40, "&H303030&", "ルール4", 0.05, SCISSORS, 13, pop + r"\fad(0,150)", 0)
    T(360, 262, 28, "&H2020D0&", "マスクの客に「キレイ」と言ってはいけない", 0.25, SCISSORS, 13, pop + r"\fad(0,150)", 0)
    T(580, 345, 64, "&H2020F0&", "違反", VIOL, SCISSORS, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    T(600, 425, 34, "&H60FF60&", "AM 3:14", 0.0, SCISSORS, 13, r"\fad(0,150)", 3, "&H002000&")
    # ---- キレイ？ → 口が耳まで
    SFXT(470, 760, 110, "&H60F0FF&", "キラッ☆", KIREI + 0.4, 0.9, -8, "&H006070&")
    NOTE(360, 1180, "口が、耳まで", UNMASK + 0.3, SCISSORS, 44)
    SFXT(380, 640, 150, "&HE0E0E0&", "ジャキン", SCISSORS + 0.15, 0.8, -6)
    SFXT(360, 600, 150, "&HFFFFFF&", "チョキン", SNIP, 0.7, 8)
    NOTE(360, 1180, "※前髪、ぱっつん", SNIP + 0.6, RULE4, 40)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H4030A0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(480, 900, 58, "&HFFFFFF&", "異形　口裂け女", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H200050&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.45, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 84, "&HFFFFFF&", "ROUND 4", FIGHT, FIGHT + 0.55, 15, big + r"\i1", 7)
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT + 0.5, FIGHT + 1.0, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.4
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_kuchi(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(24, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(600, 130, 30, "&HFFFFFF&", "口裂け女", FIGHT, END_HP, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    # ---- 技の名前（一度にひとつ）
    def move(t0, t1, small, name, col, right=False):
        if not right:
            S(t0, t1, para(0, 300, 560, 410, 30), "&H000000&", "&H40&", 12, r"\move(-560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
        else:
            S(t0, t1, para(160, 300, 720, 410, 30), "&H000000&", "&H40&", 12, r"\move(560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an6\move(1000,325,690,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an6\move(1000,375,690,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    move(CHOKKIN, HIT + 0.6, "異形の技", "チョッキン", "&HC080FF&", True)
    move(POMADE, KIRAI + 0.8, "技①", "ポマード", "&H30D0FF&")
    move(ASK2, CANDY - 0.05, "異形の技", "ワタシ、キレイ？", "&HC080FF&", True)
    move(CANDY, OISHII + 0.8, "技②", "べっこうあめ", "&H40C0FF&")
    move(FUTSU, KO + 0.9, "必殺", "ふつう", "&HFFFFFF&")
    # ---- 戦いの説明（何が起きたか）
    NOTE(360, 980, "※しゃがんで、よけた", CUT - 0.1, HIT, 40)
    SFXT(380, 560, 170, "&H30D0FF&", "ゴンッ！", HIT, 0.9, 8, "&H0040A0&")
    NOTE(360, 980, "※切ったのは、看板のひも", HIT + 0.3, POMADE, 38)
    NOTE(360, 980, "※苦手なことば", POMADE + 0.5, ASK2, 40)
    for k in range(3): SFXT(560 - 120 * k, 560 + 70 * k, 90, "&H60FFFF&", "ポマード", POMADE + 0.25 + 0.6 * k, 0.55, -6 + 6 * k)
    SFXT(360, 640, 140, "&HFFFFFF&", "シュッ！", ASK2, 0.5, -6)
    NOTE(360, 1180, "※答えをまちがえると、チョッキン", ASK2 + 0.6, CANDY, 32)
    SFXT(360, 640, 140, "&H30D0FF&", "パクッ", CATCH, 0.7, 6)
    NOTE(360, 980, "※大好物", CATCH + 0.2, AGAIN, 44)
    T(360, 700, 200, "&HFFFFFF&", "ふつう", FUTSU + 0.6, KO + 0.1, 17, r"\fscx40\fscy40\t(0,200,\fscx100\fscy100)", 10, "&H000000&")
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, HAJIME, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1180, "※ほめても、けなしてもいない", KO + 0.4, RUNOUT, 34)
    SFXT(360, 700, 110, "&H9060FF&", "ルンルン♪", RUNOUT, 0.8, 6, "&H400040&")
    # ---- レシート
    R0 = REPAIR; R1 = RETURN
    S(R0, R1, rect(150, 110, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,450)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 160), ("ご来店ありがとうございます", 22, 205), ("3:24  レジ#2  担当 レイ", 22, 240),
            ("ポマード　　　×1　　¥980", 28, 300), ("べっこうあめ　×1　　¥108", 28, 342), ("つり看板修理　　 ¥3,000", 28, 384), ("前髪カット　　　　　 ¥0", 28, 422),
            ("――――――――――――", 24, 458), ("合計　¥4,088", 42, 505), ("お支払い　経費", 28, 560), ("ポイント　0pt", 22, 600)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,450)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    NOTE(360, 1180, "※カット、無料", SOROE + 0.4, KEKKOU, 40)
    # ---- 次の客
    T(360, 300, 40, "&HFFFFFF&", "AM 3:44", CHIME, ENDCARD, 13, pop, 4, "&H000000&")
    NOTE(360, 420, "ドアに、頭がつかえてる", CHIME + 0.5, ENDCARD, 34)
    # ---- エンドカード
    S(ENDCARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H60&", 15, r"\fad(400,0)")
    E(ENDCARD + 0.2, END, "count", r"{\an5\pos(360,175)\fs40\c&HFFFFFF&\3c&H000000&\bord4\fad(300,0)}深夜2時のコンビニ\N{\fs32\c&H60FF60&}―異形接客マニュアル―", 16)
    E(ENDCARD + 0.5, END, "count", r"{\an5\pos(360,300)\fs58\c&HFFFFFF&\3c&H000000&\bord5%s\fad(200,0)}次に来る客、決めて" % pop, 16)
    for k, (txt, col) in enumerate((("A　八尺様", "&H309060&"), ("B　人体模型", "&H2080B0&"), ("C　トイレの花子さん", "&H3030B0&"))):
        y0_ = 420 + k * 150
        S(ENDCARD + 1.0 + 0.2 * k, END, rect(30, y0_, 690, y0_ + 120), col, "&H00&", 16, r"\fad(150,0)")
        E(ENDCARD + 1.0 + 0.2 * k, END, "count", r"{\an4\pos(110,%d)\fs46\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}%s" % (y0_ + 60, txt), 17)
    E(ENDCARD + 1.8, END, "count", r"{\an5\pos(360,920)\fs44\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで一番多い客が来店", 17)
    E(ENDCARD + 2.3, END, "count", r"{\an5\pos(360,1010)\fs32\c&HDDDDDD&\3c&H000000&\bord3\fad(200,0)}次回　ルール5", 17)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [ENDCARD])
        if who == "rei" and "べっこう" in text: continue   # 技の名前は大きく出す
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
def shing(sec=0.6):                                                     # ジャキン（金属）
    tt = R.tt(sec); return sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / (0.25 / (1 + k))) / (1 + k) for k, f in enumerate([2400, 3610, 5170, 6890])) * 0.6 + R.hp(R.noise(sec), 4000) * R.dec(sec, 0.04) * 0.5
def snip():                                                             # チョキン
    return mx(R.hp(R.noise(0.05), 2500) * R.dec(0.05, 0.01) * 0.9, tone(3800, 0.12, 0.03) * 0.6, tone(5200, 0.08, 0.02) * 0.4)
def bonk(): return mx(R.lp(R.kick(160, 70, 0.3, 0.05), 2000) * 1.2, tone(520, 0.4, 0.12) * 0.4, tone(780, 0.3, 0.08) * 0.3)
def crunch(sec=0.3):
    tt = R.tt(sec); cr = (np.random.RandomState(9).rand(len(tt)) < 0.05).astype(float)
    return R.bp(R.noise(sec) * 0.3 + cr, 800, 5000) * R.dec(sec, 0.12) * 0.9
def step(): return mx(R.lp(R.noise(0.06), 1500) * R.dec(0.06, 0.015), 0.4 * tone(220, 0.06, 0.02))
def heel(): return mx(R.hp(R.noise(0.04), 1800) * R.dec(0.04, 0.008), 0.5 * tone(1100, 0.06, 0.015))
def twinkle():
    out = np.zeros(R.n_(1.2))
    for k, f in enumerate([2093, 2637, 3136, 4186]):
        c = tone(f, 0.6, 0.18); o = R.n_(0.07 * k); out[o:o + len(c)] += c[:len(out) - o]
    return out * 0.6
def door_chime():
    return tone(1319, 0.5, 0.25) * 0.7, tone(1047, 0.9, 0.4) * 0.7
def ko_bell():
    return sum(np.sin(2 * np.pi * f * R.tt(2.0)) * np.exp(-R.tt(2.0) / 0.8) / (1 + k) for k, f in enumerate([880.0, 1320.0, 2210.0]))

def bgm():
    add(hum(VS), 0.0, 0.04)
    add(B.pad([B.nf("C3"), B.nf("D#3"), B.nf("F#3")], SCISSORS - UNMASK, 600), UNMASK, 0.14)
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 160; t = FIGHT; k = 0
    lead = ["D5", "F5", "A5", "D6", "C6", "A5", "G5", "A5", "A#5", "A5", "G5", "F5", "E5", "F5", "G5", "A5"]
    prog = [("D2", ("D3", "F3", "A3")), ("A#1", ("A#2", "D3", "F3")), ("C2", ("C3", "E3", "G3")), ("A1", ("A2", "C#3", "E3"))]
    while t < KO - 0.05:
        if OISHII <= t < AGAIN or FUTSU <= t: t += beat; k += 1; continue
        lo, ch = prog[(k // 8) % 4]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo), 0.18, 0.5), t, 0.08)
        add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    for j, n in enumerate(["C5", "E5", "G5", "E5", "C5"]): add(B.chip(B.nf(n), 0.25, 0.3), OISHII + j * 0.22, 0.05)   # うっとり
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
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
    for k in range(6): add(heel(), 0.7 + k * 0.28, 0.35)
    add(G6.sparkle(1.0), KIREI + 0.4, 0.45)
    add(X.tinnitus(1.6, 5400), UNMASK, 0.05); add(R.bp(R.noise(0.3), 800, 4000) * R.dec(0.3, 0.1), UNMASK, 0.3)
    add(G6.buzzer(0.5), VIOL, 0.35); add(K.hit(1.2), VIOL, 0.5)
    add(shing(0.8), SCISSORS + 0.15, 0.6)
    add(K.whoosh(0.25), SNIP - 0.2, 0.5); add(snip(), SNIP, 0.9)
    for k in range(4): add(R.hp(R.noise(0.08), 3000) * R.dec(0.08, 0.03), SNIP + 0.15 + k * 0.1, 0.12)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.45, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.5, 0.9)
    add(shing(0.5), CHOKKIN + 0.1, 0.5); add(K.whoosh(0.4), CUT - 0.3, 0.6); add(snip(), CUT, 0.9)
    add(K.whoosh(0.3), HIT - 0.25, 0.4); add(bonk(), HIT, 1.0); add(G6.wood(0.5), HIT + 0.35, 0.5)
    for k in range(3): add(K.hit(1.0), POMADE + 0.25 + 0.6 * k, 0.5); add(G6.buzzer(0.2), POMADE + 0.3 + 0.6 * k, 0.15)
    add(K.whoosh(0.35), ASK2, 0.7); add(X.tinnitus(1.0, 5400), ASK2 + 0.3, 0.04)
    add(K.whoosh(0.3), THROW, 0.5); add(K.whoosh(0.45), THROW + 0.15, 0.5); add(crunch(), CATCH, 0.8)
    add(G6.heart(), OISHII, 0.5)
    add(K.whoosh(0.3), FUTSU + 0.6, 0.5)
    add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5); add(twinkle(), KO + 0.1, 0.6); add(G6.heart(), HAJIME, 0.6)
    for k in range(5): add(heel(), RUNOUT + k * 0.14, 0.45)
    a, b = door_chime(); add(a, RUNOUT + 0.4, 0.4); add(b, RUNOUT + 0.72, 0.4)
    a, b = door_chime(); add(a, RETURN, 0.5); add(b, RETURN + 0.32, 0.5)
    for k in range(4): add(snip(), SOROE + 0.2 + k * 0.25, 0.35)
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
    wav = os.path.join(HERE, "kb4_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb4_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep4.mp4")
    em = []
    for nm, ch in (("a", "👒"), ("b", "🦴"), ("c", "🚽"), ("down", "👇")):
        pth = os.path.join(HERE, "kb4_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = ENDCARD + 1.0
    fc = ("[0:v]vignette=PI/6,ass=kb4_ui.ass[v0];"
          "[2:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];[5:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e4];"
          "[v0][e1]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v3];[v3][e4]overlay=x=870:y=1665:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.2, T0 + 0.4, T0 + 0.8, 3 * (420 + 60) // 2 - 50, T0, 3 * (570 + 60) // 2 - 50, T0 + 0.2, 3 * (720 + 60) // 2 - 50, T0 + 0.4, T0 + 0.8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_KB4_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2], "-loop", "1", "-i", em[3],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow", "-maxrate", "9M", "-bufsize", "18M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "kuchi" and l[4] == "shout"]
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
