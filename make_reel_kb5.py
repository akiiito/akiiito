"""
make_reel_kb5.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第5話「背の高い客」（八尺様）
  1) --voice で声（kb5_voice.npy / kb5_lines.json）
  2) create_kb5.py → post_kb2.py --src frames_KB5 --dst frames_KB5_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep5.mp4（--ui なら音と字幕だけ）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from kb_lines import KB5 as LINES0
from kb5_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),       # レイ（深夜バイトの先輩）：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),       # 新人くん：あわてる
    "hachi": (1310138979, 1310138981, -0.02, 0.95, 1.1),   # 八尺様（阿井田 茂 Heavy／Shout）：見た目と声がぜんぜん合ってない
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "hachi": (0, 0, 1.3, 0.25)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("半額", "はんがく"), ("袋", "ぶくろ"), ("何者", "なにもの"), ("時給", "じきゅう"), ("お客様", "おきゃくさま"), ("足元", "あしもと"), ("天井", "てんじょう"), ("台車", "だいしゃ"), ("常連", "じょうれん"),
             ("ルール5", "るーるご"), ("目線", "めせん"), ("本日", "ほんじつ"), ("8倍", "ハチバイ"), ("経費", "けいひ"), ("深夜", "しんや"), ("帽子", "ぼうし")]
VOICE_NPY = os.path.join(HERE, "kb5_voice.npy"); LINES_JSON = os.path.join(HERE, "kb5_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: hachi,{f},78,&H00FFFFFF,&H00FFFFFF,&H00602020,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---------------------------------------------------------------- HP（格ゲー）
def hp_hachi(t):
    h = 100.0
    if t >= MESEN + 0.6: h -= 15
    if t >= HIT: h -= 30
    if t >= KO: h = max(0.0, 55 - 55 * (t - KO) / 0.2)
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
    # ---- 上の帯（ずっと出しておく：途中から見た人にも、何のシリーズの何話か分かる）
    for a_, b_ in ((0.0, VS), (KO + 1.4, END)):
        S(a_, b_, rect(0, 0, 720, 56), "&H101010&", "&H40&", 10)
        E(a_, b_, "count", r"{\an4\pos(18,28)\fs30\c&HFFFFFF&\bord0}深夜2時のコンビニ{\c&H60FF60&}　ルール5", 11)
    # ---- マニュアル（ルール5）：答えた瞬間に出す
    R0, R1 = ANSWER + 0.2, GRAB + 0.3
    S(R0, R1, rect(40, 120, 680, 340), "&HF4F8FA&", "&H10&", 11, pop + r"\fad(0,150)")
    S(R0, R1, rect(40, 120, 680, 175), "&H2A7A1E&", "&H00&", 12, pop + r"\fad(0,150)")
    T(360, 148, 34, "&HFFFFFF&", "深夜勤務マニュアル", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 210, 40, "&H303030&", "ルール5", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 275, 30, "&H2020D0&", "「ぽ」と聞こえても、返事をしてはいけない", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(580, 360, 70, "&H2020F0&", "違反", VIOL, R1, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    SFXT(560, 520, 120, "&HFFFFFF&", "ぬっ", HOOK + 0.05, 0.6, 8)
    SFXT(560, 520, 120, "&HFFFFFF&", "ぬっ", TAG_IN + 0.25, 0.6, 8)
    SFXT(360, 560, 130, "&H8060FF&", "♡♡♡", POPOPO + 0.2, 1.0, -6, "&H400040&")
    SFXT(360, 600, 130, "&HFFFFFF&", "ひょいっ", GRAB, 0.6, -6)
    NOTE(360, 1180, "※身長 240cm", GRAB + 0.5, RULE5, 48)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&HA0A0A0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(480, 900, 58, "&HFFFFFF&", "異形　八尺様", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H404040&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.35, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.6, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.4
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_hachi(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(24, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(600, 130, 30, "&HFFFFFF&", "八尺様", FIGHT, END_HP, 13, "", 3)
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
    move(LOOM, LADDER - 0.05, "異形の技", "上から目線", "&HE0E0E0&", True)
    move(LADDER, LUNGE - 0.05, "技①", "脚立", "&H30D0FF&")
    move(LUNGE, BAR - 0.02, "異形の技", "ぽぽぽ突進", "&HE0E0E0&", True)
    move(BAR, BOUSHI + 0.6, "技②", "高さ制限", "&H30E0FF&")
    move(POINT, KO + 0.9, "必殺", "ポイント8倍", "&H40C0FF&")
    # ---- 戦いの説明（何が起きたか）
    NOTE(360, 1180, "※新人は、たなに陳列された", FIGHT + 0.7, LADDER, 34)
    NOTE(360, 1180, "※接客の基本", MESEN + 0.4, LUNGE, 44)
    SFXT(380, 560, 170, "&H30D0FF&", "ゴンッ！", HIT, 0.9, 8, "&H0040A0&")
    NOTE(360, 1180, "※帽子がないと、おちつかない", BOUSHI + 0.4, POINT, 34)
    T(360, 700, 120, "&H30E0FF&", "ポイント8倍", POINT + 0.7, KO + 0.1, 17, r"\fscx40\fscy40\t(0,200,\fscx100\fscy100)", 9, "&H0040A0&")
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, KO + 1.6, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    SFXT(360, 860, 150, "&HFFFFFF&", "バターン", KO + 0.45, 0.8, -6)
    NOTE(360, 1180, "※8回 言った", PO8 + 1.2, RECEIPT, 44)
    # ---- レシート
    R0 = RECEIPT; R1 = OROSHITE
    S(R0, R1, rect(150, 110, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 160), ("ご来店ありがとうございます", 22, 205), ("2:31  レジ#2  担当 レイ", 22, 240),
            ("高さ制限バー　　¥12,800", 28, 300), ("帽子クリーニング　 ¥800", 28, 342), ("脚立　　　　　　 ¥0", 28, 384), ("ポイントカード発行　¥0", 28, 422),
            ("――――――――――――", 24, 458), ("合計　¥13,600", 42, 505), ("お支払い　経費", 28, 560), ("ポイント　8倍", 22, 600)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,400)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    NOTE(360, 1180, "※ポイントカード、作った", BYE + 0.5, SHINYA, 36)
    # ---- 翌日 → また来た（最初にもどる）
    T(360, 560, 90, "&HFFFFFF&", "翌日", TAG, TAG_IN, 15, pop + r"\fad(80,80)", 7)
    T(360, 670, 56, "&H60FF60&", "AM 2:00", TAG + 0.1, TAG_IN, 15, pop + r"\fad(80,80)", 5)
    # ---- 次の客（エンドカードをやめて、最後のカットに小さく重ねる）
    V0 = TAG_IN + 0.2
    S(V0, END, rect(40, 92, 680, 330), "&H101010&", "&H50&", 15, r"\fad(150,0)")
    E(V0, END, "count", r"{\an5\pos(360,128)\fs34\c&HFFFFFF&\bord3\fad(150,0)}次に来る客、コメントで決めて", 16)
    for k, (txt, col) in enumerate((("A　人体模型", "&H2080B0&"), ("B　トイレの花子さん", "&H3030B0&"), ("C　雪女", "&HB08030&"))):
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

def po_pop(): return mx(tone(880, 0.12, 0.04) * 0.6, tone(1320, 0.08, 0.03) * 0.3)
def ladder_clank(): return mx(R.hp(R.noise(0.12), 1500) * R.dec(0.12, 0.03) * 0.6, tone(1700, 0.25, 0.08) * 0.35, tone(2450, 0.2, 0.06) * 0.25)
def chain(sec=0.5):
    out = np.zeros(R.n_(sec))
    for k in range(8):
        c = mx(tone(3100 + 300 * (k % 3), 0.06, 0.015), R.hp(R.noise(0.03), 4000) * R.dec(0.03, 0.006)); o = R.n_(k * sec / 9); out[o:o + len(c)] += c[:len(out) - o]
    return out * 0.5
def thud(): return mx(R.lp(R.kick(90, 40, 0.5, 0.1), 900) * 1.3, R.lp(R.noise(0.4), 600) * R.dec(0.4, 0.12) * 0.6)

def bgm():
    add(hum(VS), 0.0, 0.04)
    add(B.pad([B.nf("C3"), B.nf("D#3"), B.nf("F#3")], 1.6, 600), HOOK, 0.12)
    add(B.pad([B.nf("C3"), B.nf("D#3"), B.nf("F#3")], 1.6, 600), TAG_IN, 0.12)
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 160; t = FIGHT; k = 0
    lead = ["E5", "G5", "B5", "E6", "D6", "B5", "A5", "B5", "C6", "B5", "A5", "G5", "F#5", "G5", "A5", "B5"]
    prog = [("E2", ("E3", "G3", "B3")), ("C2", ("C3", "E3", "G3")), ("D2", ("D3", "F#3", "A3")), ("B1", ("B2", "D#3", "F#3"))]
    while t < KO - 0.05:
        if MESEN <= t < LUNGE or POINT + 0.6 <= t: t += beat; k += 1; continue
        lo, ch = prog[(k // 8) % 4]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo), 0.18, 0.5), t, 0.08)
        add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    for j, n in enumerate(["G4", "C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.25, 0.3), MESEN + 0.3 + j * 0.2, 0.05)
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
    beat = 60 / 96; t = RECEIPT; k = 0
    prog = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    while t < TAG - 0.2:
        lo, ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.09)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.045)
        t += beat; k += 1
    B.lofi_drums(add, RECEIPT, TAG - 0.2, 96, 0.7)

def build_sfx():
    bgm()
    for t0 in (HOOK, TAG_IN + 0.2):
        add(X.tinnitus(1.2, 5400), t0, 0.04); add(R.lp(R.noise(0.6), 500) * R.dec(0.6, 0.25), t0, 0.35)
    add(G6.buzzer(0.5), VIOL, 0.35); add(K.hit(1.2), VIOL, 0.5)
    add(G6.heart(), POPOPO + 0.2, 0.5)
    add(K.whoosh(0.35), GRAB, 0.6); add(G6.slide(0.6), GRAB + 0.1, 0.25)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.35, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.3, 0.9)
    add(X.tinnitus(1.0, 4200), LOOM, 0.03); add(R.lp(R.noise(0.5), 400) * R.dec(0.5, 0.2), LOOM, 0.3)
    add(ladder_clank(), LADDER, 0.7)
    for k in range(3): add(step(), LADDER + 0.25 + 0.17 * k, 0.5)
    add(K.whoosh(0.4), LUNGE + 0.5, 0.6)
    add(chain(0.5), BAR, 0.6); add(ladder_clank(), BAR + 0.35, 0.5)
    add(K.whoosh(0.25), HIT - 0.2, 0.4); add(bonk(), HIT, 1.0); add(K.whoosh(0.4), HIT + 0.05, 0.4)
    add(K.whoosh(0.3), POINT + 0.6, 0.5); add(G6.sparkle(1.0), POINT + 0.7, 0.45)
    add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5); add(thud(), KO + 0.5, 1.0)
    for k in range(8): add(G6.heart(), PO8 + 0.25 * k, 0.25)
    a, b = door_chime(); add(a, BYE + 1.2, 0.4); add(b, BYE + 1.52, 0.4)
    add(K.hit(1.0), TAG, 0.35)


def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.04):] *= np.linspace(1, 0, R.n_(0.04))[:, None]           # ループするので、最後は切りっぱなし
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb5_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb5_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep5.mp4")
    em = []
    for nm, ch in (("a", "🦴"), ("b", "🚽"), ("c", "❄️")):
        pth = os.path.join(HERE, "kb5_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = TAG_IN + 0.2
    ys = [int((180 + 52 * k) * 1.5) - 30 for k in range(3)]
    fc = ("[0:v]ass=kb5_ui.ass[v0];"
          "[2:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.1, T0 + 0.2, ys[0], T0, ys[1], T0 + 0.1, ys[2], T0 + 0.2))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_KB5_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-maxrate", "14M", "-bufsize", "28M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "hachi" and l[4] == "shout"]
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
